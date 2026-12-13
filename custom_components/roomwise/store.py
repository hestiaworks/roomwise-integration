"""Everything Roomwise remembers across restarts, in three Home Assistant stores.

- `roomwise`: house settings, per-light overrides, automations, imported ids,
  gentle-cover rooms, the entity ids a gentle cover took over. Saved at once on every change from the page.
- `roomwise.runtime`: block memory, timers and pending actions per automation,
  holds, light steps, `last_seen`, `clean_stop`. Saved a second after a change;
  at once (awaited) when a long timer is set or Home Assistant stops.
- `roomwise.history`: Activity (kept 14 days, or Settings › Roomwise's days) and trips (kept 30 days). Saved
  ten seconds after a change; flushed on stop.

All three are version 1 and are written on their first load, so they all exist after the
first start. `roomwise` is minor 2 since 0.2 (`migrate_1_1` spells out 1.1 → 1.2: `cover_ids`
become `taken_ids[automation_id]["cover"]`, a custom when row's `settings.within_m` moves to its
first trigger, `imported` becomes `{id: {"as", "at"}}`, and the new keys start at their defaults) and
minor 3 since 0.3 (`migrate_1_2`: the tariff's zones get ids, My blocks' keys start empty); the
other two stay minor 1.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .activity import Entry
from .engine import RunState
from .gone import GoneHold
from .holds import HoldBook
from .house import EngineSettings, HouseSettings
from .model import Automation, automation_from_dict, automation_to_dict
from .tariff_zones import Tariff, Zone, with_ids

STORE_VERSION = 1
STORE_MINOR_VERSION = 3  # `roomwise`; the runtime and history stores stay at 1
_MINOR = {"roomwise": STORE_MINOR_VERSION}
CONFIG_KEY = "roomwise"
RUNTIME_KEY = "roomwise.runtime"
HISTORY_KEY = "roomwise.history"
RUNTIME_SAVE_DELAY = 1
HISTORY_SAVE_DELAY = 10
ACTIVITY_KEEP = timedelta(days=14)
TRIPS_KEEP = timedelta(days=30)
_DATETIME_KEYS = ("at", "started", "ended")


async def async_remove_all(hass: HomeAssistant) -> None:
    """Uninstalled: the three stores go, so a later install starts afresh."""
    for key in (CONFIG_KEY, RUNTIME_KEY, HISTORY_KEY):
        await _RoomwiseStore(hass, key).async_remove()


class _RoomwiseStore(Store[dict[str, Any]]):
    """A store whose schema changes are spelled out here, never left to chance."""

    def __init__(self, hass: HomeAssistant, key: str) -> None:
        super().__init__(hass, STORE_VERSION, key, minor_version=_MINOR.get(key, 1))

    async def _async_migrate_func(self, old_major_version: int, old_minor_version: int, old_data: dict) -> dict:
        if old_major_version != STORE_VERSION:
            raise NotImplementedError(f"{self.key}: no migration from version {old_major_version}")
        if self.key == CONFIG_KEY:
            data = migrate_1_1(old_data) if old_minor_version < 2 else old_data
            return migrate_1_2(data) if old_minor_version < 3 else data
        return old_data  # other minor versions only ever add keys, which loading fills in


def _new_keys() -> dict[str, Any]:
    """What 0.2 adds to `roomwise`, at its defaults."""
    return {"engine": {}, "tariff": {}, "taken_ids": {}, "recipes_cache": {}, "recipes_added": False,
            "dismissed_updates": {}, "helpers_seen": {}, "appliance_entries": {}}


def migrate_1_1(data: dict) -> dict:
    """`roomwise` 1.1 (0.1) → 1.2 (0.2). Nothing is lost: a gentle cover's taken-over ids move to
    `taken_ids[automation_id]["cover"]`; an own-steps automation's WHEN row keeps its distance
    limit on its first trigger (0.2 keeps it per trigger); `imported` (a list of old ids) becomes
    `{id: {"as": None, "at": None}}` (0.2 records what each became, and when); the new keys start at
    their defaults."""
    out = deepcopy(dict(data))
    covers = out.pop("cover_ids", None) or {}
    taken = dict(out.get("taken_ids") or {})
    for aid, ids in covers.items():
        taken.setdefault(aid, {})["cover"] = dict(ids)
    for key, value in _new_keys().items():
        out.setdefault(key, value)
    out["taken_ids"] = taken
    out["imported"] = _imported(out.get("imported"))
    for a in (out.get("automations") or {}).values():
        for row in a.get("rows") or ():
            settings = row.get("settings") or {}
            if row.get("kind") != "when" or "within_m" not in settings or not row.get("triggers"):
                continue
            settings = dict(settings)
            row["triggers"][0]["within_m"] = settings.pop("within_m")
            if settings:
                row["settings"] = settings
            else:
                row.pop("settings", None)
    return out


def migrate_1_2(data: dict) -> dict:
    """`roomwise` 1.2 (0.2) → 1.3 (0.3). Each tariff zone gets an id, `z1`, `z2`… by its place (one
    that has an id keeps it), so a later rename or reorder is told from a delete; My blocks' text
    cache and their passed-over updates start empty."""
    out = deepcopy(dict(data))
    out.setdefault("blocks_cache", {})
    out.setdefault("dismissed_block_updates", {})
    tariff = out.get("tariff")
    if isinstance(tariff, Mapping) and isinstance(tariff.get("zones"), list):
        zones = [z for z in tariff["zones"] if isinstance(z, Mapping)]
        ids = [z.id for z in with_ids(Zone.from_dict(z) for z in zones)]
        out["tariff"] = {**tariff, "zones": [{**z, "id": i} for z, i in zip(zones, ids, strict=True)]}
    return out


def _imported(value: Any) -> dict[str, dict]:
    """`imported` as 0.2 keeps it: a 0.1 list of ids becomes `{id: {"as": None, "at": None}}`."""
    if isinstance(value, Mapping):
        return {str(k): {"as": (v or {}).get("as"), "at": (v or {}).get("at")} for k, v in value.items()}
    return {str(k): {"as": None, "at": None} for k in value or ()}


def _parse(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is not None and parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.UTC)
    return parsed


def _dump(rec: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v.isoformat() if isinstance(v, datetime) else v for k, v in rec.items()}


def _load(rec: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(rec)
    for key in _DATETIME_KEYS:
        if key in out and (parsed := _parse(out[key])) is not None:
            out[key] = parsed
    return out


class ConfigStore:
    def __init__(self, hass: HomeAssistant) -> None:
        self._store = _RoomwiseStore(hass, CONFIG_KEY)
        self.house = HouseSettings()
        self.lights: dict[str, dict] = {}
        self.automations: dict[str, Automation] = {}
        # old automation id (or gentle_cover entry id) → {"as": the automation it became, "at": iso}
        self.imported: dict[str, dict] = {}
        self.gentle_rooms: dict[str, str] = {}
        # automation id → {key: {"own": Roomwise's entity's own id, "old": the id it took over}}
        # (`takeover.py`); key "cover": a gentle cover's switch-over (0.1's `cover_ids`)
        self.taken_ids: dict[str, dict[str, dict[str, str]]] = {}
        self.engine = EngineSettings()  # Settings › Roomwise (pause all, catch-up, gone after, …)
        self.tariff = Tariff()  # the electricity tariff (a house setting; off until switched on)
        self.recipes_cache: dict[str, str] = {}  # recipe id → the last text of its file that compiled
        self.recipes_added = False  # the first start of 0.2 copied the used recipes to My recipes
        self.dismissed_updates: dict[str, int] = {}  # recipe id → the Library version "Keep mine" passed over
        self.helpers_seen: dict[str, dict] = {}
        self.new_inputs: dict[str, list[str]] = {}  # automation id → inputs its recipe gained since it was last saved
        self.appliance_entries: dict[str, str] = {}
        self.blocks_cache: dict[str, str] = {}  # block id → the last text of its file that compiled (0.3)
        self.dismissed_block_updates: dict[str, int] = {}  # block id → the Library version "Keep mine" passed over

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data is None:
            await self.async_save()
            return
        self.house = HouseSettings.from_dict(data.get("house") or {})
        self.lights = deepcopy(dict(data.get("lights") or {}))
        self.automations = {k: automation_from_dict(v) for k, v in (data.get("automations") or {}).items()}
        self.imported = _imported(data.get("imported"))
        self.gentle_rooms = dict(data.get("gentle_rooms") or {})
        self.taken_ids = {k: {kk: dict(vv) for kk, vv in v.items()} for k, v in (data.get("taken_ids") or {}).items()}
        self.engine = EngineSettings.from_dict(data.get("engine") or {})
        self.tariff = Tariff.from_dict(data.get("tariff") or {})
        if any(not z.id for z in self.tariff.zones):  # a store written by hand: ids by their place
            self.tariff = replace(self.tariff, zones=with_ids(self.tariff.zones))
        self.recipes_cache = dict(data.get("recipes_cache") or {})
        self.recipes_added = bool(data.get("recipes_added", False))
        self.dismissed_updates = dict(data.get("dismissed_updates") or {})
        self.helpers_seen = deepcopy(dict(data.get("helpers_seen") or {}))
        self.new_inputs = {k: list(v) for k, v in dict(data.get("new_inputs") or {}).items()}
        self.appliance_entries = dict(data.get("appliance_entries") or {})
        self.blocks_cache = dict(data.get("blocks_cache") or {})
        self.dismissed_block_updates = dict(data.get("dismissed_block_updates") or {})

    def _data(self) -> dict[str, Any]:
        return {
            "house": self.house.to_dict(),
            "lights": deepcopy(self.lights),
            "automations": {k: automation_to_dict(a) for k, a in self.automations.items()},
            "imported": {k: dict(v) for k, v in sorted(self.imported.items())},
            "gentle_rooms": dict(self.gentle_rooms),
            "taken_ids": {k: {kk: dict(vv) for kk, vv in v.items()} for k, v in self.taken_ids.items() if v},
            "engine": self.engine.to_dict(),
            "tariff": self.tariff.to_dict(),
            "recipes_cache": dict(self.recipes_cache),
            "recipes_added": self.recipes_added,
            "dismissed_updates": dict(self.dismissed_updates),
            "helpers_seen": deepcopy(self.helpers_seen),
            "new_inputs": {k: list(v) for k, v in self.new_inputs.items()},
            "appliance_entries": dict(self.appliance_entries),
            "blocks_cache": dict(self.blocks_cache),
            "dismissed_block_updates": dict(self.dismissed_block_updates),
        }

    async def async_save(self) -> None:
        await self._store.async_save(self._data())


class RuntimeStore:
    def __init__(self, hass: HomeAssistant) -> None:
        self._store = _RoomwiseStore(hass, RUNTIME_KEY)
        self.runs: dict[str, RunState] = {}
        self.holds = HoldBook()
        self.lights: dict[str, dict] = {}
        self.last_seen: datetime | None = None
        self.clean_stop = False
        self.gone = GoneHold(timedelta(minutes=EngineSettings().gone_after_min))  # sensors held while gone
        # per distance sensor used with a limit: {"episodes": presence-on count, "read": iso when it first
        # read non-zero while its presence sensor was on, or None} (0.3.2)
        self.distance_seen: dict[str, dict] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data is None:
            await self.async_save_now()
            return
        self.runs = {k: RunState.from_dict(v) for k, v in (data.get("runs") or {}).items()}
        self.holds = HoldBook.from_dict(data.get("holds") or {})
        self.lights = deepcopy(dict(data.get("lights") or {}))
        self.last_seen = _parse(data.get("last_seen"))
        self.clean_stop = bool(data.get("clean_stop", False))
        self.gone = GoneHold.from_dict(data.get("gone") or {}, self.gone.after)
        self.distance_seen = {k: {"episodes": int(v.get("episodes") or 0), "read": v.get("read")}
                              for k, v in (data.get("distance_seen") or {}).items() if isinstance(v, dict)}

    def _data(self) -> dict[str, Any]:
        return {
            "runs": {k: r.to_dict() for k, r in self.runs.items()},
            "holds": self.holds.to_dict(),
            "lights": deepcopy(self.lights),
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "clean_stop": self.clean_stop,
            "gone": self.gone.to_dict(),
            "distance_seen": deepcopy(self.distance_seen),
        }

    def save_soon(self) -> None:
        self._store.async_delay_save(self._data, RUNTIME_SAVE_DELAY)

    async def async_save_now(self) -> None:
        await self._store.async_save(self._data())


class HistoryStore:
    def __init__(self, hass: HomeAssistant) -> None:
        self._store = _RoomwiseStore(hass, HISTORY_KEY)
        self._activity: list[Entry] = []
        self._trips: dict[str, list[dict[str, Any]]] = {}
        self.keep = ACTIVITY_KEEP  # Settings › Roomwise "keep Activity for"

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data is None:
            await self.async_flush()
            return
        self._activity = [Entry.from_dict(e) for e in data.get("activity") or ()]
        self._trips = {k: [_load(t) for t in v] for k, v in (data.get("trips") or {}).items()}

    def _data(self) -> dict[str, Any]:
        return {
            "activity": [e.to_dict() for e in self._activity],
            "trips": {k: [_dump(t) for t in v] for k, v in self._trips.items()},
        }

    def _save_later(self) -> None:
        self._store.async_delay_save(self._data, HISTORY_SAVE_DELAY)

    async def async_flush(self) -> None:
        """Write now; for shutdown."""
        self._prune()
        await self._store.async_save(self._data())

    def set_keep(self, days: int) -> None:
        """Activity is kept this many days from now on (what is older goes now); trips stay 30 days."""
        self.keep = timedelta(days=days)
        if self._prune():
            self._save_later()

    def _prune(self) -> bool:
        """Entries older than `keep` (counted from now, or from the newest entry if that is later)
        dropped. True if any went."""
        if not self._activity:
            return False
        cutoff = max(dt_util.utcnow(), self._activity[-1].at) - self.keep
        kept = [e for e in self._activity if e.at >= cutoff]
        gone, self._activity = len(kept) != len(self._activity), kept
        return gone

    def add(self, entry: Entry) -> None:
        # Kept in time order: an entry may be dated back (a late timer's line).
        i = len(self._activity)
        while i and self._activity[i - 1].at > entry.at:
            i -= 1
        self._activity.insert(i, entry)
        self._prune()
        self._save_later()

    def entries(self, start: datetime, end: datetime, automation_id: str | None = None) -> list[Entry]:
        return [e for e in self._activity
                if start <= e.at < end and (automation_id is None or e.automation_id == automation_id)]

    def add_trip(self, automation_id: str, trip: Mapping[str, Any]) -> None:
        trips = [*self._trips.get(automation_id, ()), dict(trip)]
        cutoff = max(t["at"] for t in trips) - TRIPS_KEEP
        self._trips[automation_id] = [t for t in trips if t["at"] >= cutoff]
        self._save_later()

    def forget(self, automation_id: str) -> None:
        """A deleted automation's Activity and trips."""
        self._activity = [e for e in self._activity if e.automation_id != automation_id]
        self._trips.pop(automation_id, None)
        self._save_later()

    def trips(self, automation_id: str, start: datetime, end: datetime) -> list[dict]:
        return [dict(t) for t in self._trips.get(automation_id, ()) if start <= t["at"] < end]
