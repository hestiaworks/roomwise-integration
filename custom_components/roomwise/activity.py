"""Activity log: plain-word entries and the "why" chain behind each one. Pure."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .blocks.base import Link, LogLine
from .model import Automation

EVERYTHING_FOOT = "Everything, including time-of-day changes and ignored readings."


def old_back_on(old_name: str, name: str) -> tuple[str, str, str]:
    """An old automation turned on again, so its replacement is paused: the Activity line's
    what, why and sentence — the sentence is also the Problem's detail (one text for both)."""
    return (f"{name} paused", f"‘{old_name}’ was turned on again",
            f"‘{old_name}’ was turned on again in Home Assistant. {name} is paused so the two never run together.")


@dataclass(frozen=True)
class Entry:
    at: datetime
    automation_id: str | None
    area: str
    what: str
    why: str
    sentence: str
    chain: tuple[Link, ...] = ()
    key: bool = True

    def to_dict(self) -> dict:
        return {
            "at": self.at.isoformat(),
            "automation_id": self.automation_id,
            "area": self.area,
            "what": self.what,
            "why": self.why,
            "sentence": self.sentence,
            "chain": [{"cls": c.cls, "name": c.name, "sub": c.sub} for c in self.chain],
            "key": self.key,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Entry:
        return cls(
            at=datetime.fromisoformat(d["at"]),
            automation_id=d.get("automation_id"),
            area=d.get("area", ""),
            what=d["what"],
            why=d.get("why", ""),
            sentence=d.get("sentence", ""),
            chain=tuple(Link(c["cls"], c["name"], c.get("sub", "")) for c in d.get("chain") or ()),
            key=bool(d.get("key", True)),
        )


def entry_of(line: LogLine, automation: Automation, area_name: str) -> Entry:
    return Entry(line.at, automation.id, area_name, line.what, line.why,
                 line.sentence, tuple(line.chain), line.key)


def _shown(entries: list[Entry], everything: bool) -> list[Entry]:
    kept = entries if everything else [e for e in entries if e.key]
    return sorted(kept, key=lambda e: e.at, reverse=True)


def _row(e: Entry, tz) -> dict:
    return {
        "t": e.at.astimezone(tz).strftime("%H:%M"),
        "what": e.what,
        "why": e.why,
        "src": e.area,
        "sentence": e.sentence,
        "chain": [{"cls": c.cls, "name": c.name, "sub": c.sub} for c in e.chain],
    }


def _day_label(day, today) -> str:
    if day == today:
        return "Today"
    if day == today - timedelta(days=1):
        return "Yesterday"
    return f"{day:%a} {day.day} {day:%b}"


def days(entries: list[Entry], now: datetime, tz, everything: bool) -> list[dict]:
    today = now.astimezone(tz).date()
    groups: list[dict] = []
    last = None
    for e in _shown(entries, everything):
        day = e.at.astimezone(tz).date()
        if day != last:
            groups.append({"day": _day_label(day, today), "rows": []})
            last = day
        groups[-1]["rows"].append(_row(e, tz))
    return groups


def foot(entries: list[Entry], everything: bool) -> str:
    if everything:
        return EVERYTHING_FOOT
    n = sum(1 for e in entries if not e.key)
    if not n:
        return ""
    return f"{n} routine {'entry' if n == 1 else 'entries'} left out · Everything shows them."


def today_key(entries: list[Entry], now: datetime, tz, limit: int = 4) -> tuple[list[dict], str]:
    today = now.astimezone(tz).date()
    mine = [e for e in _shown(entries, False) if e.at.astimezone(tz).date() == today]
    rows = [_row(e, tz) for e in mine[:limit]]
    return rows, f"{len(rows)} of {len(mine)} today"
