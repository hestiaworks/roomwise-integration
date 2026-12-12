"""Bringing old things into Roomwise, Home Assistant side (`importer` is the pure part).

- Import from Home Assistant at any time (`async_survey`, `async_import`): every automation in
  `automations.yaml` (and every Appliance Cycle entry) with what it becomes; the ones picked arrive
  switched off, each replacing its old one, which keeps running. Read only: the file and the old
  automations are left as they are; Roomwise never deletes from `automations.yaml`.
- The setup checkbox ("copy my existing automations", entry data `import_old`) is the shortcut for
  all of them, at every start (`async_import_old` = `async_import` of everything readable).
- `gentle_cover` rooms and `appliance_cycle` entries (the setup checkbox too), and an automation
  deleted with "import again".

An old automation is imported once: `ConfigStore.imported[ha_id] = {"as": automation id, "at": iso}`
(one Roomwise can't read is not kept, so a later version picks it up). The hand-made helpers an
imported automation names are kept in `ConfigStore.helpers_seen` (Settings' "No longer used").
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml

from . import importer, recipes, zigbee
from .engine import RunState
from .importer import Candidate, Imported
from .model import Automation, Replaced

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_LOGGER = logging.getLogger(__name__)

AUTOMATIONS_FILE = "automations.yaml"
HELPER_DOMAINS = ("input_boolean.", "counter.")
APPLIANCE = "appliance"


# --- reading Home Assistant ------------------------------------------------------------------

def _read_automations(path: str) -> list[dict]:
    """`automations.yaml` as a list of configs (none when the file is missing). In the executor."""
    if not os.path.isfile(path):
        return []
    data = load_yaml(path)
    return [c for c in data if isinstance(c, dict)] if isinstance(data, list) else []


async def _configs(co: RoomwiseCoordinator) -> list[dict] | None:
    path = co.hass.config.path(AUTOMATIONS_FILE)
    try:
        return await co.hass.async_add_executor_job(_read_automations, path)
    except HomeAssistantError as err:
        _LOGGER.warning("Could not read %s, nothing imported: %s", path, err)
        return None


def automation_entities(co: RoomwiseCoordinator) -> dict[str, str]:
    """Old automation id (the registry's unique id) → its entity id."""
    reg = er.async_get(co.hass)
    return {e.unique_id: e.entity_id for e in reg.entities.values()
            if e.domain == "automation" and e.platform == "automation"}


def _strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


def helper_states(co: RoomwiseCoordinator, configs: list) -> dict[str, str]:
    """Current states of the `input_boolean.*` / `counter.*` helpers the configs name."""
    out: dict[str, str] = {}
    for eid in _strings(configs):
        if eid.startswith(HELPER_DOMAINS) and (state := co.hass.states.get(eid)) is not None:
            out[eid] = state.state
    return out


def room_area(co: RoomwiseCoordinator, title: str, covers: list[str]) -> str | None:
    """A gentle_cover room's area: the area of its name, else the one its curtains are in."""
    area = ar.async_get(co.hass).async_get_area_by_name(title) if title else None
    return area.id if area is not None else co._area_of(covers)


def _area_name(co: RoomwiseCoordinator, area_id: str | None) -> str | None:
    area = ar.async_get(co.hass).async_get_area(area_id) if area_id else None
    return area.name if area is not None else None


def _imported_as(co: RoomwiseCoordinator) -> dict[str, tuple[str | None, datetime | None]]:
    """HA id → (the name of the Roomwise automation it became, when). One whose automation was
    deleted since (without "import again") can come in again."""
    out: dict[str, tuple[str | None, datetime | None]] = {}
    for ha_id, rec in co.config.imported.items():
        aid = rec.get("as")
        if aid is not None and aid not in co.config.automations:
            continue
        a = co.config.automations.get(aid) if aid else None
        at = dt_util.parse_datetime(rec["at"]) if rec.get("at") else None
        out[ha_id] = (a.name if a is not None else None, at)
    return out


def _record(co: RoomwiseCoordinator, ha_id: str, aid: str | None) -> None:
    co.config.imported[ha_id] = {"as": aid, "at": dt_util.utcnow().isoformat()}


def _unique_id(co: RoomwiseCoordinator, a: Automation) -> str:
    aid, n = a.id, 2
    while aid in co.config.automations:
        aid, n = f"{a.id}_{n}", n + 1
    return aid


# --- the helpers an old automation names ------------------------------------------------------

def backfill_seen(co: RoomwiseCoordinator, configs: list[dict]) -> bool:
    """Old automations imported before 0.2 kept no helpers: those their configs name are noted now,
    with the recipe of the automation that replaced each. True if anything was added."""
    entity_of = automation_entities(co)
    added = False
    for config in configs:
        old = entity_of.get(str(config.get("id", "")))
        if str(config.get("id", "")) not in co.config.imported or old is None:
            continue
        a = next((a for a in co.config.automations.values()
                  if any(r.kind == "automation" and r.id == old for r in a.replaces)), None)
        rid = a.recipe.id if a is not None and a.recipe is not None else "tariff" if any(
            r.id == old for r in co.config.tariff.replaces) else None
        for eid, why in importer.helpers_named(config, rid, str(config.get("alias") or "")).items():
            seen = co.config.helpers_seen.setdefault(eid, {"why": why, "olds": []})
            if old not in seen["olds"]:
                seen["olds"].append(old)
                added = True
    return added


def seen_helpers(co: RoomwiseCoordinator, config: dict, imp: Imported) -> None:
    """The hand-made helpers an imported automation names, kept with why (Settings' "No longer
    used" lists one once whatever replaced the old automation is on and nothing uses it)."""
    rid = imp.automation.recipe.id if imp.automation.recipe is not None else None
    for eid, why in importer.helpers_named(config, rid, imp.alias).items():
        seen = co.config.helpers_seen.setdefault(eid, {"why": why, "olds": []})
        if imp.entity_id and imp.entity_id not in seen["olds"]:
            seen["olds"].append(imp.entity_id)


# --- automations.yaml -----------------------------------------------------------------------

def _own(co: RoomwiseCoordinator, config: dict, entity_id: str | None) -> list[Imported]:
    """A plain automation Roomwise reads as your own steps (none if it can't)."""
    if not entity_id:
        return []
    rows = importer.own_steps(config, co._expand)
    if isinstance(rows, str):
        return []
    ha_id = str(config.get("id", ""))
    alias = str(config.get("alias") or ha_id)
    a = recipes.new_own(co._area_of(importer.own_targets(rows)), rows, importer._sentence_case(alias))
    a = replace(a, enabled=False, replaces=(Replaced("automation", entity_id, alias),))
    return [Imported(ha_id, entity_id, alias, a)]


async def async_import_automations(co: RoomwiseCoordinator, ha_ids: Iterable[str] | None) -> list[Imported]:
    """Old automations in `automations.yaml` (those named, or every one Roomwise can read), added
    switched off, each replacing its old one (which keeps running). Seeds go into the runtime store.
    Every one is imported once; one picked by name whose Roomwise automation was deleted since may
    come in again (at start it never does: the owner deleted it)."""
    configs = await _configs(co)
    if configs is None:
        return []
    if backfill_seen(co, configs):
        await co.config.async_save()
    wanted = set(ha_ids) if ha_ids is not None else None
    done = set(co.config.imported) if wanted is None else set(_imported_as(co))
    configs = [c for c in configs if str(c.get("id", "")) not in done
               and (wanted is None or str(c.get("id", "")) in wanted)]
    if not configs:
        return []
    entity_of, helpers = automation_entities(co), helper_states(co, configs)
    topics = await zigbee.async_topic_to_device(co.hass)
    found: list[Imported] = []
    for config in configs:
        # One at a time: an old automation in a shape Roomwise doesn't expect is skipped (and
        # not recorded, so it is tried again once fixed); the others still come in.
        try:
            these = importer.import_all([config], entity_of, co._area_of, co._expand,
                                        co.config.house, topics, helpers)
            these = these or _own(co, config, entity_of.get(str(config.get("id", ""))))
            found += these
            for imp in these:
                seen_helpers(co, config, imp)
        except Exception:  # noqa: BLE001 - a bad old automation must never stop Roomwise
            _LOGGER.exception("Could not import the old automation %s (%s); left as it is",
                              config.get("alias"), config.get("id"))
    new_ids: list[str] = []
    for imp in found:
        a = imp.automation
        aid = _unique_id(co, a)
        co.config.automations[aid] = replace(a, id=aid)
        new_ids.append(aid)
        _record(co, imp.ha_id, aid)
        for light, value in (imp.seed.get("lights") or {}).items():
            # a light another switch already set up keeps its step and direction
            co.runtime.lights.setdefault(light, dict(value))
        if memory := imp.seed.get("memory"):
            run = co.runtime.runs.get(aid, RunState.empty())
            co.runtime.runs[aid] = replace(run, memory={**run.memory, **{k: dict(v) for k, v in memory.items()}})
        _LOGGER.info("Imported %s as %s (switched off)%s", imp.alias, aid,
                     f"; inputs ignored: {', '.join(imp.ignored_inputs)}" if imp.ignored_inputs else "")
    # an imported Tariff sync: the tariff setting is offered what it copies (and its meters)
    co.electricity.offer_import(new_ids)
    if found:
        await co.config.async_save()
        await co.runtime.async_save_now()
    return found


async def async_import_old(co: RoomwiseCoordinator) -> list[Imported]:
    """The setup checkbox, at every start: every old automation Roomwise can read, added switched
    off — only if the owner asked for copies when adding Roomwise (`imports_on`)."""
    if not co.imports_on:
        return []
    return await async_import_automations(co, None)


# --- gentle_cover rooms ----------------------------------------------------------------------

async def async_import_gentle(co: RoomwiseCoordinator) -> list[Imported]:
    """The `gentle_cover` module's rooms (read only: their entries are left as they are).

    At every start the rooms are read again into `ConfigStore.gentle_rooms`; a room not seen
    before becomes a Gentle curtains automation, switched off, replacing its entry — only with
    `imports_on`; the rooms themselves are read either way (the page's room list needs them)."""
    area = lambda title, covers: room_area(co, title, covers)  # noqa: E731
    try:
        entries = [{"entry_id": e.entry_id, "title": e.title, "data": dict(e.data), "options": dict(e.options)}
                   for e in co.hass.config_entries.async_entries(importer.GENTLE_COVER)]
        rooms = importer.gentle_rooms(entries, area)
        replaced = {r.id for a in co.config.automations.values() for r in a.replaces
                    if r.kind == importer.GENTLE_COVER}
        new = [e for e in entries if e["entry_id"] not in co.config.imported and e["entry_id"] not in replaced]
        found = importer.gentle_cover_imports(new, area) if co.imports_on else []
    except Exception:  # noqa: BLE001 - a room Roomwise can't read must never stop Roomwise
        _LOGGER.exception("Could not read the gentle_cover rooms; nothing imported")
        return []
    changed = rooms != co.config.gentle_rooms
    co.config.gentle_rooms = rooms
    for imp in found:
        a = imp.automation
        aid = _unique_id(co, a)
        co.config.automations[aid] = replace(a, id=aid)
        _record(co, imp.ha_id, aid)
        _LOGGER.info("Imported %s as %s (switched off)", imp.alias, aid)
    if found or changed:
        await co.config.async_save()
    return found


# --- appliance_cycle entries -----------------------------------------------------------------

def _cycle_entries(co: RoomwiseCoordinator) -> list[dict]:
    reg = er.async_get(co.hass)
    out = []
    for e in co.hass.config_entries.async_entries(importer.APPLIANCE_CYCLE):
        sensor = next((x.entity_id for x in er.async_entries_for_config_entry(reg, e.entry_id)
                       if x.domain == "sensor" and x.platform == importer.APPLIANCE_CYCLE), None)
        out.append({"entry_id": e.entry_id, "title": e.title, "options": dict(e.options), "sensor": sensor})
    return out


def _cycles_done(co: RoomwiseCoordinator) -> set[str]:
    return set(co.config.appliance_entries) | {
        r.id for a in co.config.automations.values() for r in a.replaces if r.kind == importer.APPLIANCE_CYCLE}


async def async_import_appliance_cycles(co: RoomwiseCoordinator, entry_ids: Iterable[str] | None = None,
                                        ) -> tuple[list[Imported], dict[str, dict]]:
    """The `appliance_cycle` module's entries (read only: they are left as they are): at start only
    with `imports_on` (`entry_ids` None), or those picked on the Import list. An entry is imported
    once (`ConfigStore.appliance_entries`: entry id → the automation it went to): into the Appliance
    automation already reading its sensor (its form values and the entry added to what it replaces;
    one switched on keeps reading the old sensor until a switch-on takes it over), else as a new
    one, switched off. Returns what was made and what was merged."""
    if entry_ids is None and not co.imports_on:
        return [], {}
    wanted = set(entry_ids) if entry_ids is not None else None
    try:
        done = _cycles_done(co)
        entries = [e for e in _cycle_entries(co) if e["entry_id"] not in done
                   and (wanted is None or e["entry_id"] in wanted)]
        sensor_of = {e["entry_id"]: e["sensor"] for e in entries if e["sensor"]}
        found, updates = importer.appliance_cycle_imports(entries, co.config.automations, sensor_of, co._area_of)
    except Exception:  # noqa: BLE001 - an entry Roomwise can't read must never stop Roomwise
        _LOGGER.exception("Could not read the appliance_cycle entries; nothing imported")
        return [], {}
    for aid, change in updates.items():
        a = co.config.automations[aid]
        co.config.automations[aid] = replace(a, recipe=replace(a.recipe, form=change["form"]),
                                             replaces=tuple(change["replaces"]))
        for r in change["replaces"]:
            if r.kind == importer.APPLIANCE_CYCLE:
                co.config.appliance_entries.setdefault(r.id, aid)
        _LOGGER.info("Appliance Cycle settings copied into %s", a.name)
    for imp in found:
        a = imp.automation
        aid = _unique_id(co, a)
        co.config.automations[aid] = replace(a, id=aid)
        co.config.appliance_entries[imp.ha_id] = aid
        _LOGGER.info("Imported %s as %s (switched off)", imp.alias, aid)
    if found or updates:
        await co.config.async_save()
        co.notify()
    return found, updates


# --- a deleted automation's old ones, again ----------------------------------------------------

async def async_import_again(co: RoomwiseCoordinator, a: Automation) -> list[str]:
    """The old automations (and gentle_cover rooms) a deleted automation replaced, imported
    again at once, switched off. Returns the new automations' ids: none when the owner chose
    no copies when adding Roomwise."""
    if not co.imports_on:
        return []
    reg = er.async_get(co.hass)
    for r in a.replaces:
        entry = reg.async_get(r.id) if r.kind == "automation" else None
        co.config.imported.pop(entry.unique_id if entry is not None else r.id, None)
    before = set(co.config.automations)
    await async_import_old(co)
    await async_import_gentle(co)
    for r in a.replaces:
        if r.kind == importer.APPLIANCE_CYCLE:
            co.config.appliance_entries.pop(r.id, None)
    await async_import_appliance_cycles(co)
    await co.config.async_save()
    co.notify()
    return sorted(set(co.config.automations) - before)


# --- Import from Home Assistant at any time -------------------------------------------------------

async def async_survey(co: RoomwiseCoordinator) -> list[Candidate]:
    """Every automation in Home Assistant with what it becomes, then every Appliance Cycle entry
    ("becomes Appliance")."""
    configs = await _configs(co) or []
    topics = await zigbee.async_topic_to_device(co.hass)
    names = {s.entity_id: s.name for s in co.hass.states.async_all()}
    out = importer.survey(configs, automation_entities(co), co._area_of, co._expand, _imported_as(co),
                          house=co.config.house, topics=topics, helper_states=helper_states(co, configs),
                          area_name=lambda a: _area_name(co, a), names=names, tz=dt_util.get_default_time_zone())
    done = _cycles_done(co)
    for e in _cycle_entries(co):
        area = co._area_of([e["sensor"]]) if e["sensor"] else None
        if e["entry_id"] in done:
            aid = co.config.appliance_entries.get(e["entry_id"])
            a = co.config.automations.get(aid) if aid else None
            out.append(Candidate(e["entry_id"], e["sensor"] or "", e["title"], area, "already", APPLIANCE,
                                 importer.already_note(a.name if a is not None else None, None, None)))
        else:
            out.append(Candidate(e["entry_id"], e["sensor"] or "", e["title"], area, "recipe", APPLIANCE,
                                 importer._with_area("Appliance Cycle", _area_name(co, area))))
    return out


async def async_import(co: RoomwiseCoordinator, ha_ids: Iterable[str]) -> list[str]:
    """The picked ones (HA automation ids, Appliance Cycle entry ids) brought in, each switched off
    and replacing its old one, which keeps running. One already in Roomwise is not brought in
    twice. Returns the new automations' ids."""
    ids = list(dict.fromkeys(ha_ids))
    before = set(co.config.automations)
    entries = {e["entry_id"] for e in _cycle_entries(co)}
    await async_import_automations(co, [i for i in ids if i not in entries])
    if cycles := [i for i in ids if i in entries]:
        await async_import_appliance_cycles(co, cycles)
    co.notify()
    return sorted(set(co.config.automations) - before)


def is_entry(c: Candidate) -> bool:
    """An Appliance Cycle entry on the Import list (not an automation)."""
    return c.recipe == APPLIANCE and not c.entity_id.startswith("automation.")


async def async_preview(co: RoomwiseCoordinator, ha_ids: Iterable[str]) -> dict[str, Automation]:
    """What each of these would become (nothing is kept): HA id → the automation."""
    wanted = set(ha_ids)
    out: dict[str, Automation] = {}
    configs = [c for c in await _configs(co) or [] if str(c.get("id", "")) in wanted]
    entity_of, helpers = automation_entities(co), helper_states(co, configs)
    topics = await zigbee.async_topic_to_device(co.hass)
    for config in configs:
        try:
            these = importer.import_all([config], entity_of, co._area_of, co._expand, co.config.house, topics, helpers)
            these = these or _own(co, config, entity_of.get(str(config.get("id", ""))))
        except Exception:  # noqa: BLE001 - shown without a line
            continue
        for imp in these:
            out[imp.ha_id] = imp.automation
    entries = [e for e in _cycle_entries(co) if e["entry_id"] in wanted]
    if entries:
        sensor_of = {e["entry_id"]: e["sensor"] for e in entries if e["sensor"]}
        try:
            found, updates = importer.appliance_cycle_imports(entries, co.config.automations, sensor_of, co._area_of)
        except Exception:  # noqa: BLE001
            return out
        for imp in found:
            out[imp.ha_id] = imp.automation
        for aid, change in updates.items():
            a = co.config.automations[aid]
            for r in change["replaces"]:
                if r.kind == importer.APPLIANCE_CYCLE and r.id in wanted:
                    out[r.id] = replace(a, recipe=replace(a.recipe, form=change["form"]))
    return out
