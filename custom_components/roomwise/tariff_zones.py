"""Electricity tariff rules: zones and their times. Pure module.

A zone has a name, a price (a number, or a sensor's entity id for a changing price) and times:
spans `("23:00", "07:00")` for every day, or for weekdays and weekends separately; one zone may be
"the rest of the time" (`rest`). A span whose end is not after its start runs past midnight, and a
span belongs to the day type of the day it starts on (Friday's weekday night runs into Saturday
morning). Times are wall-clock times in the house's time zone, so the DST day has 23 or 25 hours.
Every minute of the week belongs to exactly one zone; `check` says where that isn't so, in the
page's words.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from typing import Any

from .blocks.base import Reading
from .model import Replaced

DAY = 1440  # minutes
WEEK = 7 * DAY
_CLOCK = re.compile(r"([01]\d|2[0-3]):([0-5]\d)|24:00")
ONE_ZONE = "Every minute belongs to one zone."
REST_FILLS = "Every minute belongs to one zone; “the rest of the time” fills gaps."
NAMES = "Each zone needs its own name."
ONE_REST = "Only one zone can be “the rest of the time”."

Span = tuple[str, str]


@dataclass(frozen=True)
class Zone:
    name: str
    price: float | str | None = None  # a number, or a price sensor's entity id
    every_day: tuple[Span, ...] = ()
    weekdays: tuple[Span, ...] = ()
    weekends: tuple[Span, ...] = ()
    rest: bool = False                # "the rest of the time"
    id: str = ""                      # "z1", "z2"…: kept through a rename and a reorder ("" before 0.3)

    def to_dict(self) -> dict[str, Any]:
        out = {"name": self.name, "price": self.price, "every_day": [list(s) for s in self.every_day],
               "weekdays": [list(s) for s in self.weekdays], "weekends": [list(s) for s in self.weekends],
               "rest": self.rest}
        if self.id:
            out["id"] = self.id
        return out

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> Zone:
        def spans(key: str) -> tuple[Span, ...]:
            return tuple((str(s[0]), str(s[1])) for s in d.get(key) or ())
        return cls(str(d.get("name") or ""), d.get("price"), spans("every_day"), spans("weekdays"),
                   spans("weekends"), bool(d.get("rest", False)), str(d.get("id") or ""))


_ZONE_ID = re.compile(r"z(\d+)")


def with_ids(zones: Iterable[Zone], taken: Iterable[str] = ()) -> tuple[Zone, ...]:
    """The zones, each without an id given the next one free: `z<max+1>` past every id there and
    every id in `taken` (a zone deleted keeps its id from being given to a new one in one save)."""
    zones = tuple(zones)
    nums = [int(m.group(1)) for i in (*taken, *(z.id for z in zones)) if (m := _ZONE_ID.fullmatch(i or ""))]
    n = max(nums, default=0)
    out = []
    for z in zones:
        if not z.id:
            n += 1
            z = replace(z, id=f"z{n}")
        out.append(z)
    return tuple(out)


@dataclass(frozen=True)
class Tariff:
    enabled: bool = False
    zones: tuple[Zone, ...] = ()
    meters: tuple[str, ...] = ()      # utility meters' tariff selects, set to the zone's name
    currency: str = "UAH"
    replaces: tuple[Replaced, ...] = ()
    paused_reason: str | None = None  # "old_on": switched off because an old one it replaces came back on

    def to_dict(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "zones": [z.to_dict() for z in self.zones], "meters": list(self.meters),
                "currency": self.currency,
                "replaces": [{"kind": r.kind, "id": r.id, "name": r.name} for r in self.replaces],
                "paused_reason": self.paused_reason}

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> Tariff:
        return cls(bool(d.get("enabled", False)), tuple(Zone.from_dict(z) for z in d.get("zones") or ()),
                   tuple(d.get("meters") or ()), str(d.get("currency") or "UAH"),
                   tuple(Replaced(r["kind"], r["id"], r["name"]) for r in d.get("replaces") or ()),
                   d.get("paused_reason"))


# --- Minutes ---------------------------------------------------------------------------------

def _minute(clock: str) -> int | None:
    if not isinstance(clock, str) or not _CLOCK.fullmatch(clock):
        return None
    h, m = clock.split(":")
    return int(h) * 60 + int(m)


def _spans_of(z: Zone, weekday: int) -> tuple[Span, ...]:
    """The zone's spans that start on a day (0 = Monday)."""
    return z.every_day + (z.weekends if weekday >= 5 else z.weekdays)


def _ranges(z: Zone, weekday: int) -> list[tuple[int, int]]:
    """The minutes of the week (from that day's midnight) the zone's spans starting that day cover."""
    out: list[tuple[int, int]] = []
    for s, e in _spans_of(z, weekday):
        start, end = _minute(s), _minute(e)
        if start is None or end is None:
            continue
        if end <= start:
            end += DAY
        out.append((weekday * DAY + start, weekday * DAY + end))
    return out


def _covering(zones: Iterable[Zone], weekday: int, minute: int) -> list[Zone]:
    """The zones whose spans cover this minute of the day (spans of that day and the day before)."""
    at = weekday * DAY + minute
    prev, wrap = (weekday - 1) % 7, WEEK if weekday == 0 else 0  # Monday's day before is last Sunday
    return [z for z in zones
            if any(a <= at < b for a, b in _ranges(z, weekday))
            or any(a <= at + wrap < b for a, b in _ranges(z, prev))]


def _rest(zones: Iterable[Zone]) -> Zone | None:
    return next((z for z in zones if z.rest), None)


def _local(now: datetime, tz: tzinfo) -> datetime:
    return now.astimezone(tz)


def zone_at(now: datetime, zones, tz: tzinfo) -> Zone | None:
    """The zone at this moment (the first one covering it; else "the rest of the time")."""
    t = _local(now, tz)
    found = _covering(zones, t.weekday(), t.hour * 60 + t.minute)
    return found[0] if found else _rest(zones)


# --- Edges ---------------------------------------------------------------------------------

def _at(day: date, minute: int, tz: tzinfo) -> datetime:
    """A wall-clock minute of a local day as an aware time (24:00 is the next day's midnight)."""
    day = day + timedelta(days=minute // DAY)
    minute %= DAY
    # in UTC: two times of one zone subtract as wall-clock times, which a DST day is not
    return datetime.combine(day, time(minute // 60, minute % 60), tzinfo=tz).astimezone(timezone.utc)


def _edges(day: date, zones) -> list[int]:
    """Minutes of the day where a zone may change: midnight and every span's start and end."""
    out = {0}
    for z in zones:
        for spans in (z.every_day, z.weekdays, z.weekends):
            for s, e in spans:
                out |= {m % DAY for m in (_minute(s), _minute(e)) if m is not None}
    return sorted(out)


def next_change(now: datetime, zones, tz: tzinfo) -> datetime | None:
    """When the zone next changes (None: it never does)."""
    if not zones:
        return None
    current = zone_at(now, zones, tz)
    start = _local(now, tz).date()
    for d in range(9):
        day = start + timedelta(days=d)
        for at in _candidates(day, zones, tz):
            if at > now and zone_at(at, zones, tz) != current:
                return at
    return None


def _candidates(day: date, zones, tz: tzinfo) -> list[datetime]:
    """The moments of a local day the zone may change at: each edge (both times it is read, on the
    day the clock goes back) and, on a DST day, the moment the clock jumps (an edge inside the
    skipped hour is passed then; one inside the repeated hour reads again after it)."""
    out: set[datetime] = set()
    for m in _edges(day, zones):
        out.add(_at(day, m, tz))
        d2, m2 = day + timedelta(days=m // DAY), m % DAY
        out.add(datetime.combine(d2, time(m2 // 60, m2 % 60), tzinfo=tz).replace(fold=1).astimezone(timezone.utc))
    begin, end = _at(day, 0, tz), _at(day, DAY, tz)
    if end - begin != timedelta(days=1):
        step, t = timedelta(minutes=15), begin
        while t < end:
            if (t + step).astimezone(tz).utcoffset() != t.astimezone(tz).utcoffset():
                out.add(t + step)
            t += step
    return sorted(out)


def bars(day: date, zones, tz: tzinfo) -> list[dict]:
    """The day as bars, `{"zone", "left", "width"}` in % of that day's real length (23, 24 or 25 h)."""
    begin, end = _at(day, 0, tz), _at(day, DAY, tz)
    length = (end - begin).total_seconds()
    cuts = sorted({_at(day, m, tz) for m in _edges(day, zones)} | {end})
    out: list[dict] = []
    for a, b in zip(cuts, cuts[1:]):
        if b <= a:
            continue
        z = zone_at(a, zones, tz)
        name = z.name if z is not None else None
        left = (a - begin).total_seconds() / length * 100
        width = (b - a).total_seconds() / length * 100
        if out and out[-1]["zone"] == name:
            out[-1]["width"] += width
        else:
            out.append({"zone": name, "left": left, "width": width})
    return out


# --- What the page says ------------------------------------------------------------------------

def _clock(minute: int) -> str:
    minute %= DAY
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _both(names: list[str]) -> str:
    if len(names) == 2:
        return f"{names[0]} and {names[1]} both"
    return ", ".join(names[:-1]) + f" and {names[-1]} all"


def check(zones) -> list[str]:
    """What is wrong with the zones, in the page's words ([]: every minute has one zone)."""
    return [words for _kind, words in _findings(zones)]


OVERLAP, GAP = "overlap", "gap"


def _findings(zones) -> list[tuple[str, str]]:
    """`check`'s words, each with what it is about: "overlap", "gap", or "" (names, rest, bad times)."""
    zones = tuple(zones)
    out: list[tuple[str, str]] = []
    names = [z.name.strip().casefold() for z in zones]
    if any(not n for n in names) or len(set(names)) != len(names):
        out.append(("", NAMES))
    if sum(1 for z in zones if z.rest) > 1:
        out.append(("", ONE_REST))
    for z in zones:
        if any(_minute(t) is None for spans in (z.every_day, z.weekdays, z.weekends) for s in spans for t in s):
            out.append(("", f"{z.name}: a time is written as 23:00."))
    if out:
        return out
    split = any(z.weekdays or z.weekends for z in zones)
    rest = _rest(zones) is not None
    week: list[tuple[int, ...]] = [()] * WEEK
    for i, z in enumerate(zones):
        for d in range(7):
            for a, b in _ranges(z, d):
                for m in range(a, b):
                    week[m % WEEK] = (*week[m % WEEK], i)

    def label(m: int) -> str:
        return "weekdays" if (m % WEEK) // DAY < 5 else "weekends"

    def key(m: int) -> tuple:
        who = week[m % WEEK]
        return who, (label(m) if split else "")

    # walk the week as a circle, from a minute where something changes
    first = next((m for m in range(WEEK) if key(m) != key(m - 1)), 0)
    said: list[tuple[str, str]] = []
    m = first
    while m < first + WEEK:
        k = key(m)
        n = m
        while n < first + WEEK and key(n) == k and n - m < DAY:
            n += 1
        who, kind = k
        when = f"{_clock(m)}–{_clock(n)} on {kind or 'every day'}"
        if len(who) > 1:
            said.append((OVERLAP, f"{_both([zones[i].name for i in who])} cover {when}. {ONE_ZONE}"))
        elif not who and not rest:
            said.append((GAP, f"Nothing covers {when}. {REST_FILLS}"))
        m = n
    return list(dict.fromkeys(said))


def overlaps(zones) -> list[str]:
    """The words of `check` that say two zones cover one minute (not gaps, names or bad times), so
    the zone editor can flag a time range on its row before anything is saved."""
    return [w for kind, w in _findings(zones) if kind == OVERLAP]


def zone_words(zone: Zone) -> str:
    """"every day 23:00–07:00", "every day, the rest of the time", "weekdays 08:00–11:00, 20:00–22:00
    · weekends 09:00–12:00"."""
    def spans(xs) -> str:
        return ", ".join(f"{s}–{e}" for s, e in xs)
    parts = []
    if zone.every_day:
        parts.append(f"every day {spans(zone.every_day)}")
    if zone.weekdays:
        parts.append(f"weekdays {spans(zone.weekdays)}")
    if zone.weekends:
        parts.append(f"weekends {spans(zone.weekends)}")
    if zone.rest:
        return " · ".join(parts + ["the rest of the time"]) if parts else "every day, the rest of the time"
    return " · ".join(parts)


def night_zone(zones) -> Zone | None:
    """With exactly two zones: the one named "night" (any case), else the cheaper (both priced as
    numbers); otherwise None (no `binary_sensor.night_tariff`)."""
    zones = tuple(zones)
    if len(zones) != 2:
        return None
    named = [z for z in zones if z.name.strip().casefold() == "night"]
    if len(named) == 1:
        return named[0]
    a, b = zones
    if not all(isinstance(z.price, (int, float)) and not isinstance(z.price, bool) for z in zones) or a.price == b.price:
        return None
    return a if a.price < b.price else b


def price_of(zone: Zone, states: Mapping[str, Reading]) -> float | None:
    """The zone's price now: its number, or its sensor's reading (None while it has none)."""
    if zone.price is None or isinstance(zone.price, bool):
        return None
    if isinstance(zone.price, (int, float)):
        return float(zone.price)
    reading = states.get(zone.price) if isinstance(zone.price, str) else None
    return reading.number() if reading is not None else None
