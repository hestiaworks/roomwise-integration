"""Periods of the day: day, evening, night. Pure module, no Home Assistant."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from typing import Literal

PERIODS = ("day", "evening", "night")
_UTC = timezone.utc


@dataclass(frozen=True)
class Start:
    kind: Literal["fixed", "sunrise", "sunset"]
    time: str = "00:00"
    offset_min: int = 0

    def to_dict(self) -> dict:
        return {"kind": self.kind, "time": self.time, "offset_min": self.offset_min}

    @classmethod
    def from_dict(cls, d: Mapping) -> Start:
        return cls(d["kind"], d.get("time", "00:00"), int(d.get("offset_min", 0)))

    @classmethod
    def from_blueprint(cls, d: Mapping) -> Start:
        choice = str(d.get("active_choice", "Fixed time")).lower()
        if choice == "sunrise":
            return cls("sunrise", offset_min=int(d.get("Sunrise", 0) or 0))
        if choice == "sunset":
            return cls("sunset", offset_min=int(d.get("Sunset", 0) or 0))
        return cls("fixed", str(d.get("Fixed time", "00:00"))[:5])


@dataclass(frozen=True)
class Sun:
    sunrise: datetime
    sunset: datetime


@dataclass(frozen=True)
class Span:
    period: str
    start: datetime
    end: datetime


def _wall(day: date, hhmm: str, tz: tzinfo) -> datetime:
    """Local wall time on a date as a UTC instant: first occurrence if repeated,
    first valid instant after it if it does not exist."""
    h, m = (int(x) for x in hhmm.split(":")[:2])
    naive = datetime.combine(day, time(h, m))
    first = naive.replace(tzinfo=tz, fold=0).astimezone(_UTC)
    if first.astimezone(tz).replace(tzinfo=None) == naive:
        return first
    # In a gap: walk from the earlier reading to the later until the offset flips.
    cur = naive.replace(tzinfo=tz, fold=1).astimezone(_UTC)
    while cur < first and cur.astimezone(tz).replace(tzinfo=None) < naive:
        cur += timedelta(minutes=1)
    return cur


def _resolve(start: Start, day: date, sun: Sun, tz: tzinfo, shift_days: int = 0) -> datetime:
    if start.kind == "fixed":
        return _wall(day + timedelta(days=shift_days), start.time, tz)
    base = sun.sunrise if start.kind == "sunrise" else sun.sunset
    base = base.astimezone(tz)
    moved = datetime.combine(base.date() + timedelta(days=shift_days), base.time())
    return moved.replace(tzinfo=tz, fold=base.fold).astimezone(_UTC) + timedelta(minutes=start.offset_min)


def period_starts(day: date, starts: Mapping[str, Start], sun: Sun, tz: tzinfo) -> dict[str, datetime]:
    """Start instants (UTC) of the cycle that begins at day start on `day`."""
    d0 = _resolve(starts["day"], day, sun, tz)
    out = {"day": d0}
    for name in ("evening", "night"):
        t = _resolve(starts[name], day, sun, tz)
        if t < d0:
            t = _resolve(starts[name], day, sun, tz, shift_days=1)
        out[name] = t
    out["evening"] = min(out["evening"], out["night"])
    return out


def _changes(now: datetime, starts, sun_for, tz) -> list[tuple[datetime, str]]:
    """All cycle starts from the cycles of the days around `now`, sorted; on a tie the
    later period (in PERIODS order) wins."""
    today = now.astimezone(tz).date()
    items: list[tuple[datetime, int, str]] = []
    for k in (-2, -1, 0, 1, 2):
        day = today + timedelta(days=k)
        for name, t in period_starts(day, starts, sun_for(day), tz).items():
            items.append((t, PERIODS.index(name), name))
    items.sort()
    return [(t, n) for t, _, n in items]


def period_at(now: datetime, starts, sun_for: Callable[[date], Sun], tz: tzinfo) -> str:
    now = now.astimezone(_UTC)
    current = None
    for t, name in _changes(now, starts, sun_for, tz):
        if t <= now:
            current = name
        else:
            break
    return current  # type: ignore[return-value]


def next_change(now: datetime, starts, sun_for, tz) -> datetime:
    now = now.astimezone(_UTC)
    cur = period_at(now, starts, sun_for, tz)
    for t, name in _changes(now, starts, sun_for, tz):
        if t > now and name != cur:
            return t
    raise ValueError("no further period change")  # pragma: no cover


def day_line(now: datetime, starts, sun_for, tz) -> list[Span]:
    """Spans covering the local calendar day of `now`, midnight to midnight (UTC instants)."""
    local = now.astimezone(tz)
    lo = _wall(local.date(), "00:00", tz)
    hi = _wall(local.date() + timedelta(days=1), "00:00", tz)
    spans: list[Span] = []
    cursor, name = lo, period_at(lo, starts, sun_for, tz)
    for t, n in _changes(now, starts, sun_for, tz):
        if t <= cursor or n == name:
            continue
        if t >= hi:
            break
        spans.append(Span(name, cursor, t))
        cursor, name = t, n
    spans.append(Span(name, cursor, hi))
    return spans
