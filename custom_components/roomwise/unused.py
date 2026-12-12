"""Settings › "No longer used": hand-made helpers the old automations needed and nothing uses any more.

Every helper an imported automation named is kept in `ConfigStore.helpers_seen` (`{entity id: {"why",
"olds": [the old automations' entity ids]}}`, written at import). One is listed once every old
automation that named it has been replaced and whatever replaced it is switched on — Roomwise
automations, or the Electricity tariff setting — and `usage.async_where_used` finds nothing else
using it (the replaced old automations themselves, switched off, don't count, nor the Roomwise
automations that replaced them where they only remember it — Recovery's power-cycle memory; one
whose own steps use it does count).

Roomwise's own helpers that no automation makes any more (a recipe file edited by hand dropped a
`makes:` entry: nobody could be asked then) are listed too, deleted with `roomwise/helper/remove`.

Roomwise never deletes one unasked. Each is listed with how Home Assistant deletes it, for the page to ask
(one confirm each) and then send Home Assistant's own command: `<domain>/delete` for a helper made
in the UI (`target_id`: its id there), `config_entries/delete` for one that is a config entry (a
template or a times-of-day helper; `target_id`: the entry), none for one defined in YAML.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import usage
from .model import Automation

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_DELETE = ("input_boolean", "counter", "input_number", "input_datetime", "timer")  # `<domain>/delete`
YAML_WORDS = "defined in YAML — remove it there"
ORPHAN_WORDS = "Made by Roomwise; its recipe no longer makes it"


def _replacers(co: RoomwiseCoordinator, old: str) -> tuple[list[Automation], list[bool]]:
    """The Roomwise automations that replaced this old automation, and whether each thing that
    replaced it (those, and the tariff setting) is on."""
    autos = [a for a in co.config.automations.values() if any(
        r.kind == "automation" and r.id == old for r in a.replaces)]
    on = [a.enabled for a in autos]
    tariff = co.config.tariff
    if any(r.kind == "automation" and r.id == old for r in tariff.replaces):
        on.append(tariff.enabled)
    return autos, on


def _how(hass: HomeAssistant, entity_id: str) -> tuple[bool, str | None, str | None]:
    """(deletable, the command, its target id)."""
    entry = er.async_get(hass).async_get(entity_id)
    state = hass.states.get(entity_id)
    if entry is not None and entry.config_entry_id:
        return True, "config_entry", entry.config_entry_id
    if state is not None and state.attributes.get("editable") is False:
        return False, None, None
    domain = entity_id.split(".", 1)[0]
    if entry is not None and entry.platform == domain and domain in _DELETE:
        return True, f"{domain}/delete", entry.unique_id
    return False, None, None


async def async_unused(hass: HomeAssistant, co: RoomwiseCoordinator) -> list[dict[str, Any]]:
    """`[{id, name, why, deletable, how, target_id}]`, by entity id."""
    out: list[dict[str, Any]] = []
    reg = er.async_get(hass)
    for eid, seen in sorted(co.config.helpers_seen.items()):
        olds = [str(o) for o in seen.get("olds") or ()]
        if not olds:
            continue
        replaced_by: list[Automation] = []
        moved = True
        for old in olds:
            autos, on = _replacers(co, old)
            replaced_by += autos
            moved = moved and bool(on) and all(on)
        if not moved:
            continue
        state = hass.states.get(eid)
        if state is None and reg.async_get(eid) is None:
            continue  # gone from Home Assistant already
        remembered = {f"Home Assistant automation “{usage.name_of(hass, o)}”" for o in olds}
        # the replacers only remember it, unless their own steps use it (an own-steps import copies them)
        remembered |= {f"Roomwise automation “{a.name}”" for a in replaced_by
                       if not usage.uses(co, a, eid, skip=usage.REMEMBER_ONLY)}
        if [u for u in await usage.async_where_used(hass, co, eid) if u not in remembered]:
            continue
        deletable, how, target = _how(hass, eid)
        why = str(seen.get("why") or "")
        if not deletable and how is None:
            why = f"{why} · {YAML_WORDS}" if why else YAML_WORDS
        out.append({"id": eid, "name": usage.name_of(hass, eid), "why": why, "deletable": deletable,
                    "how": how, "target_id": target})
    hub = getattr(co, "helpers", None)
    for e in hub.orphans() if hub is not None else ():
        if await usage.async_where_used(hass, co, e.entity_id):
            continue  # one still used anywhere is never listed
        out.append({"id": e.entity_id, "name": usage.name_of(hass, e.entity_id), "why": ORPHAN_WORDS, "deletable": True,
                    "how": "roomwise/helper/remove", "target_id": e.entity_id})
    return out
