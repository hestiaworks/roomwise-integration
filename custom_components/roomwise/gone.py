"""A sensor that drops out keeps its last good reading for a while. Pure module.

A watched sensor (`DOMAINS`) going `unavailable` or `unknown` is held: `Ctx.states` keeps showing its last good
reading for `after` (Settings › Roomwise "A sensor counts as gone after", 10 min), and its change is
delivered only when the hold ends (`due`). A return within the hold is no change (unless it comes
back in another state: then that is the change, from the last good reading). A return after the
hold is delivered with `old` = the unavailable reading, so `unavailable → on` still never counts as
someone arriving (0.1's rule). `after = 0` is 0.1's behaviour: every change is delivered at once.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from .blocks.base import Reading

GONE = ("unavailable", "unknown")
DOMAINS = ("sensor", "binary_sensor")  # held: sensors only (a plug, light or cover is read as it is)


def _gone(r: Reading | None) -> bool:
    return r is not None and str(r.state).lower() in GONE


def _r_to(r: Reading | None) -> dict | None:
    if r is None:
        return None
    return {"state": r.state, "attrs": dict(r.attrs),
            "changed": r.changed.isoformat() if r.changed else None,
            "reported": r.reported.isoformat() if r.reported else None}


def _r_from(d: Mapping | None) -> Reading | None:
    if not d:
        return None
    t = lambda v: datetime.fromisoformat(v) if v else None  # noqa: E731
    return Reading(d.get("state"), dict(d.get("attrs") or {}), t(d.get("changed")), t(d.get("reported")))


class GoneHold:
    def __init__(self, after: timedelta) -> None:
        self.after = after
        self._last: dict[str, Reading] = {}     # what `Ctx.states` shows (the last delivered reading)
        self._old: dict[str, Reading] = {}      # the `old` of the last delivered change
        self._held: dict[str, tuple[datetime, Reading]] = {}  # entity → (gone since, its gone reading)

    def seen(self, entity: str, new: Reading, now: datetime, *, old: Reading | None = None) -> tuple[bool, Reading]:
        """A new reading of `entity`: (deliver its change now?, the reading `Ctx.states` shows).
        `old`: Home Assistant's reading before it (ignored while the entity is held)."""
        if old is not None and entity not in self._held:
            self._last[entity] = old  # Home Assistant's own last reading, unless it is held
        last = self._last.get(entity)
        if _gone(new):
            if entity in self._held:
                return False, last
            if self.after > timedelta(0) and last is not None and not _gone(last):
                self._held[entity] = (now, new)
                return False, last
            return self._deliver(entity, new)
        if self._held.pop(entity, None) is not None and last is not None and last.state == new.state:
            self._last[entity] = new  # back within the hold, as it was: no change
            return False, new
        return self._deliver(entity, new)

    def _deliver(self, entity: str, new: Reading) -> tuple[bool, Reading]:
        if (last := self._last.get(entity)) is not None:
            self._old[entity] = last
        else:
            self._old.pop(entity, None)
        self._last[entity] = new
        return True, new

    def due(self, now: datetime) -> list[str]:
        """Entities whose hold ended by `now`: their unavailable change is delivered now (`old` is
        the last good reading, `reading` the gone one)."""
        out = sorted(e for e, (since, _) in self._held.items() if since + self.after <= now)
        for e in out:
            _, gone = self._held.pop(e)
            self._deliver(e, gone)
        return out

    def next_due(self) -> datetime | None:
        return min((since + self.after for since, _ in self._held.values()), default=None)

    def held(self, entity: str) -> bool:
        return entity in self._held

    def reading(self, entity: str) -> Reading | None:
        """What `Ctx.states` shows for it (None: not seen yet)."""
        return self._last.get(entity)

    def old(self, entity: str) -> Reading | None:
        """The reading before its last delivered change."""
        return self._old.get(entity)

    def overlay(self) -> dict[str, Reading]:
        """The held entities' last good readings (what `Ctx.states` shows instead of unavailable)."""
        return {e: self._last[e] for e in self._held if e in self._last}

    def forget(self, entity: str) -> None:
        for book in (self._last, self._old, self._held):
            book.pop(entity, None)

    def to_dict(self) -> dict[str, Any]:
        return {"held": {e: {"since": since.isoformat(), "gone": _r_to(r), "last": _r_to(self._last.get(e))}
                         for e, (since, r) in self._held.items()}}

    @classmethod
    def from_dict(cls, d: Mapping, after: timedelta) -> GoneHold:
        """Only the holds are kept across a restart (what is not held is read again from Home Assistant)."""
        g = cls(after)
        for e, h in (d.get("held") or {}).items():
            gone, last = _r_from(h.get("gone")), _r_from(h.get("last"))
            if gone is None or last is None:
                continue
            g._held[e] = (datetime.fromisoformat(h["since"]), gone)
            g._last[e] = last
        return g
