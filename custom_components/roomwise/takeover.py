"""Taking over an old entity's id, and giving it back: never two entities on one id, never an id lost.

Roomwise's entity takes the old entity's id; the old one is parked beside it at
`<id>_<its platform>` (0.1's gentle cover: `cover.x_gentle_cover`). The record
`ConfigStore.taken_ids[automation_id][key] = {"own": Roomwise's entity's own id, "old": the id it
took}` is saved before anything is renamed, so a restart in between finishes the job
(`async_finish_pending`, at every start). While ids are being given back the record says so
(`"back": True`): a restart then finishes the give-back instead. The record goes only once both ids
are back where they were; a give-back that fails part way keeps it, to try again.

Both entities are found by where they can be, never by a remembered unique id: Roomwise's is the
`roomwise` entity at its own id or at the taken one; the old one is the other platform's entity at
the taken id or parked. An old entity with no registry entry (a YAML template) can't be renamed:
`async_take` says `"needs_removal"` and renames nothing; once the owner has removed it, taking
over again works.
"""

from __future__ import annotations

import logging
from typing import Literal

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

BACK = "back"  # the record's flag while its ids are being given back


def _record(co, automation_id: str, key: str) -> dict | None:
    return co.config.taken_ids.get(automation_id, {}).get(key)


def _own_now(reg: er.EntityRegistry, rec: dict) -> str | None:
    """Roomwise's entity: at its own id, or at the one it took."""
    for eid in (rec["old"], rec["own"]):
        e = reg.async_get(eid)
        if e is not None and e.platform == DOMAIN:
            return eid
    return None


def _old_now(reg: er.EntityRegistry, rec: dict) -> str | None:
    """The old entity: at its id, or parked at `<id>_<its platform>`."""
    e = reg.async_get(rec["old"])
    if e is not None and e.platform != DOMAIN:
        return rec["old"]
    prefix = f"{rec['old']}_"
    for e in reg.entities.values():
        if e.platform != DOMAIN and e.entity_id == f"{prefix}{e.platform}":
            return e.entity_id
    return None


def parked_id(entity_id: str, platform: str) -> str:
    return f"{entity_id}_{platform}"


def _finish_take(reg: er.EntityRegistry, rec: dict, platform: str | None = None) -> None:
    """The old one parked first, then Roomwise's renamed to the id it takes."""
    old_now = _old_now(reg, rec)
    if old_now is not None:
        e = reg.async_get(old_now)
        parked = parked_id(rec["old"], platform or e.platform)
        if old_now != parked:
            reg.async_update_entity(old_now, new_entity_id=parked)
    own_now = _own_now(reg, rec)
    if own_now is not None and own_now != rec["old"]:
        reg.async_update_entity(own_now, new_entity_id=rec["old"])


async def async_take(hass: HomeAssistant, co, automation_id: str, key: str, domain: str,
                     own_unique_id: str, old_entity_id: str) -> Literal["done", "needs_removal"]:
    """Roomwise's entity (`own_unique_id`) takes `old_entity_id`. A take left from before (a
    restart before the registry saved) is finished, not skipped. Failing part way, both ids are
    given back and the error is raised."""
    reg = er.async_get(hass)
    rec = _record(co, automation_id, key)
    platform = None
    if rec is None:
        own = reg.async_get_entity_id(domain, DOMAIN, own_unique_id)
        if own is None:
            raise HomeAssistantError(f"Roomwise's {old_entity_id} isn't in Home Assistant yet")
        old = reg.async_get(old_entity_id)
        if old is None and hass.states.get(old_entity_id) is not None:
            return "needs_removal"  # a YAML entity: only the owner can take it away
        if old is not None and old.platform == DOMAIN:
            return "done"  # already Roomwise's
        platform = old.platform if old is not None else None
        rec = {"own": own, "old": old_entity_id}
        # saved before renaming: a restart or a failure in between still knows what to give back
        co.config.taken_ids.setdefault(automation_id, {})[key] = rec
        await co.config.async_save()
    elif rec.pop(BACK, None):
        await co.config.async_save()
    try:
        _finish_take(reg, rec, platform)
    except Exception:
        await async_give_back(hass, co, automation_id, key)
        raise
    _LOGGER.info("Roomwise: %s is now Roomwise's (the old one is parked beside it)", rec["old"])
    return "done"


async def async_give_back(hass: HomeAssistant, co, automation_id: str, key: str) -> None:
    """Roomwise's entity back to its own id first, then the old one back to its id. Each step is
    tried (a failure is logged); the record goes only once both are back. `co` needs `config`."""
    rec = _record(co, automation_id, key)
    if rec is None:
        return
    if not rec.get(BACK):
        rec[BACK] = True
        await co.config.async_save()
    reg = er.async_get(hass)
    for find, wanted in ((_own_now, rec["own"]), (_old_now, rec["old"])):
        current = find(reg, rec)
        if current is None or current == wanted:
            continue
        try:
            reg.async_update_entity(current, new_entity_id=wanted)
        except Exception:  # noqa: BLE001 - the next rename is still tried
            _LOGGER.exception("Roomwise: could not give %s back its entity id %s", current, wanted)
    if _own_now(reg, rec) in (None, rec["own"]) and _old_now(reg, rec) in (None, rec["old"]):
        held = co.config.taken_ids.get(automation_id, {})
        held.pop(key, None)
        if not held:
            co.config.taken_ids.pop(automation_id, None)
    await co.config.async_save()
    if (notify := getattr(co, "_notify", None)) is not None:
        notify()  # the page's Problems read the record: told once it is settled


async def async_finish_pending(hass: HomeAssistant, co) -> None:
    """At start: every take or give-back a restart cut short is finished (each on its own)."""
    reg = er.async_get(hass)
    for aid, held in list(co.config.taken_ids.items()):
        for key, rec in list(held.items()):
            try:
                if rec.get(BACK):
                    await async_give_back(hass, co, aid, key)
                else:
                    _finish_take(reg, rec)
            except Exception:  # noqa: BLE001 - one record must never stop the others
                _LOGGER.exception("Roomwise: could not finish moving the entity id %s", rec.get("old"))
