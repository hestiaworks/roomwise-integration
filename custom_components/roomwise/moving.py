"""Moving over from the old automations: old and new never both act.

Switching a Roomwise automation on turns what it `replaces` off in the same step, and only
once each old one is seen off does the Roomwise one go on; anything failing leaves it off.
Switching it off lets go of its lights (turning nothing off) and, if asked, turns the old
ones back on. An old one turned on again while its replacement is on pauses the replacement.

Each `Replaced.kind` is one entry in `KINDS`: an HA automation (on / off), a room of the
`gentle_cover` module, or an entry of the `appliance_cycle` module (each a config entry enabled /
disabled; Roomwise never removes either module).

A room moved over keeps its entity id: once its entry is disabled, the old gentle cover's entity
id goes to Roomwise's gentle cover (the old one is parked at `<id>_gentle_cover`), so panels,
HomeKit and scenes still call the same cover. Turning the room back on — a rollback, switching
off with the old one on again, or a pause — gives the ids back first.

An Appliance Cycle entry moved over likewise gives its cycle sensor's entity id to the Appliance
automation's own cycle sensor (key `cycle`; the old one parked at `<id>_appliance_cycle`): the
entry's last state and attributes seed the cycle detector, so a cycle running now carries on, and
the automation detects its own cycle from then on (`own_cycle`). Giving the id back turns
`own_cycle` off again: it reads the entry's sensor. Until it detects its own cycle, an automation
only reads the entry's sensor, so the entry being on is no reason to pause it.

With several old ones, switching on is all or nothing: if one can't be turned off, those already
turned off are turned back on, and all are checked again right before Roomwise goes on.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from homeassistant.components import persistent_notification
from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryDisabler,
)
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from .activity import Entry, old_back_on
from .blocks.base import Link
from .const import DOMAIN
from .gentle.mover import cover_unique_id
from .helper_specs import unique_id as helper_unique_id
from .model import Automation, Replaced
from .blocks import appliance, recovery
from . import takeover

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_LOGGER = logging.getLogger(__name__)

OLD_ON = "old_on"
OLD_CYCLING = "The old automation is power-cycling the plug — try again in a minute"
MID_CYCLE = "The plug is mid power-cycle — try again once it is back on"


class OldStillOn(Exception):
    """Switching on was refused: these old ones are still on and were not to be turned off."""

    def __init__(self, names: list[str]) -> None:
        super().__init__(", ".join(names))
        self.names = names


# --- What each kind of old thing is -----------------------------------------------------

@dataclass(frozen=True)
class _Kind:
    is_on: Callable[[HomeAssistant, Replaced], bool]
    turn: Callable[[HomeAssistant, RoomwiseCoordinator, Automation, Replaced, bool], Awaitable[None]]


def _automation_is_on(hass: HomeAssistant, r: Replaced) -> bool:
    state = hass.states.get(r.id)
    return state is not None and state.state == "on"  # gone from Home Assistant: nothing to turn off


async def _automation_turn(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                           r: Replaced, on: bool) -> None:
    context = Context()
    coordinator.own.add(context.id, a.id)
    await hass.services.async_call("automation", "turn_on" if on else "turn_off", {"entity_id": [r.id]},
                                   blocking=True, context=context)


def _entry_is_on(hass: HomeAssistant, r: Replaced) -> bool:
    entry = hass.config_entries.async_get_entry(r.id)
    return entry is not None and entry.disabled_by is None  # removed: nothing to turn off


async def _entry_turn(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                      r: Replaced, on: bool) -> None:
    """A gentle_cover room disabled (its curtains stop moving: the entry unloads), then its gentle
    cover's entity id taken over; or the ids given back, then the room enabled again. A takeover
    that fails part way leaves the room as it was: ids given back, entry enabled, the error raised."""
    if on:
        await _give_back_ids(hass, coordinator, a, r)
    if hass.config_entries.async_get_entry(r.id) is None:
        return
    await hass.config_entries.async_set_disabled_by(r.id, None if on else ConfigEntryDisabler.USER)
    if on:
        return
    try:
        await _take_ids(hass, coordinator, a, r)
    except Exception:
        await _give_back_ids(hass, coordinator, a, r)
        try:
            await hass.config_entries.async_set_disabled_by(r.id, None)
        except Exception:  # noqa: BLE001 - the takeover's failure is the one raised
            _LOGGER.exception("%s: could not enable ‘%s’ again", a.name, r.name)
        raise


PARKED = "_gentle_cover"  # the old gentle cover's entity id while Roomwise's has taken it
COVER = "cover"  # the gentle cover's key in `ConfigStore.taken_ids[automation_id]`


async def _take_ids(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation, r: Replaced) -> None:
    """Roomwise's gentle cover takes the old one's entity id (`takeover.async_take`, key `cover`);
    the old one is parked beside it. A record left from before (a restart before the registry
    saved) is finished, not skipped."""
    reg = er.async_get(hass)
    own_now = reg.async_get_entity_id("cover", DOMAIN, cover_unique_id(a.id))
    old_now = reg.async_get_entity_id("cover", GENTLE_COVER, r.id)
    if own_now is None or old_now is None:
        return
    rec = coordinator.config.taken_ids.get(a.id, {}).get(COVER)
    await takeover.async_take(hass, coordinator, a.id, COVER, "cover", cover_unique_id(a.id),
                              rec["old"] if rec is not None else old_now)
    _LOGGER.info("%s: its gentle cover took the old one's entity id", a.name)


async def _give_back_ids(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                         r: Replaced) -> None:
    """Roomwise's gentle cover back to its own entity id first, then the old one back to its id
    (`takeover.async_give_back`): the record goes only once both ids are back."""
    await takeover.async_give_back(hass, coordinator, a.id, COVER)


GENTLE_COVER = "gentle_cover"
APPLIANCE_CYCLE = "appliance_cycle"
CYCLE = "cycle"  # the cycle sensor's key in `ConfigStore.taken_ids[automation_id]` (its `makes:` key too)
APPLIANCE_ROW = "appliance.cycle"  # the Appliance recipe's block row: the detector's memory is seeded there


def _cycle_sensor(hass: HomeAssistant, entry_id: str) -> str | None:
    """An Appliance Cycle entry's sensor, where it is now (at its id, or parked)."""
    reg = er.async_get(hass)
    return next((e.entity_id for e in er.async_entries_for_config_entry(reg, entry_id)
                 if e.domain == "sensor" and e.platform == APPLIANCE_CYCLE), None)


async def _set_own_cycle(coordinator: RoomwiseCoordinator, automation_id: str, on: bool) -> None:
    """The automation's form says whether it detects its own cycle (a save that keeps its switch)."""
    a = coordinator.config.automations.get(automation_id)
    if a is None or a.recipe is None or bool(a.recipe.form.get("own_cycle")) == on:
        return
    form = {**dict(a.recipe.form), "own_cycle": on}
    await coordinator.async_put_automation(replace(a, recipe=replace(a.recipe, form=form)), keep_switch=True)


async def _appliance_turn(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                          r: Replaced, on: bool) -> None:
    """Off: the entry's cycle read, the entry disabled, the detector seeded with that cycle, `own_cycle`
    on and the sensor's entity id taken over. On: the id given back, `own_cycle` off, the entry
    enabled. A takeover that fails part way leaves it as it was: id given back, `own_cycle` off,
    entry enabled, the error raised."""
    if on:
        await _give_back_cycle(hass, coordinator, a)
        if hass.config_entries.async_get_entry(r.id) is not None:
            await hass.config_entries.async_set_disabled_by(r.id, None)
        return
    if hass.config_entries.async_get_entry(r.id) is None:
        return
    old = _cycle_sensor(hass, r.id)
    state = hass.states.get(old) if old else None
    form = a.recipe.form if a.recipe is not None else {}
    energy = hass.states.get(form.get("energy") or "") if form.get("energy") else None
    try:
        energy_now = float(energy.state) if energy is not None else None
    except ValueError:
        energy_now = None
    seed = appliance.seed(state.state if state is not None else None,
                          dict(state.attributes) if state is not None else {}, energy_now)
    await hass.config_entries.async_set_disabled_by(r.id, ConfigEntryDisabler.USER)
    try:
        await coordinator.async_seed_memory(a.id, APPLIANCE_ROW, {"cycle": seed})
        await _set_own_cycle(coordinator, a.id, True)
        if old is not None:
            await _take_cycle(hass, coordinator, a, old)
    except Exception:
        await _give_back_cycle(hass, coordinator, a)
        try:
            await hass.config_entries.async_set_disabled_by(r.id, None)
        except Exception:  # noqa: BLE001 - the takeover's failure is the one raised
            _LOGGER.exception("%s: could not enable ‘%s’ again", a.name, r.name)
        raise


async def _take_cycle(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation, old_now: str) -> None:
    """Roomwise's cycle sensor takes the entry's sensor's entity id (key `cycle`). Its registry entry is
    made first if the helper isn't there yet (it gets its own id, then takes the old one)."""
    rec = coordinator.config.taken_ids.get(a.id, {}).get(CYCLE)
    old_id = rec["old"] if rec is not None else old_now
    uid = helper_unique_id(a.id, CYCLE)
    er.async_get(hass).async_get_or_create("sensor", DOMAIN, uid, suggested_object_id=old_id.split(".", 1)[1],
                                           config_entry=coordinator.entry)
    await takeover.async_take(hass, coordinator, a.id, CYCLE, "sensor", uid, old_id)
    _LOGGER.info("%s: its cycle sensor took %s", a.name, old_id)


async def _give_back_cycle(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation) -> None:
    await takeover.async_give_back(hass, coordinator, a.id, CYCLE)
    await _set_own_cycle(coordinator, a.id, False)


async def async_give_back_cycle(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation) -> None:
    """The helper hub's, before it removes a cycle sensor the owner confirmed removing: the id given
    back, `own_cycle` off, and the Appliance Cycle entry the takeover disabled enabled again, so the
    old sensor detects the cycle (the automation reads it)."""
    await _give_back_cycle(hass, coordinator, a)
    for r in a.replaces:
        entry = hass.config_entries.async_get_entry(r.id) if r.kind == APPLIANCE_CYCLE else None
        if entry is not None and entry.disabled_by is ConfigEntryDisabler.USER:
            await hass.config_entries.async_set_disabled_by(r.id, None)
            _LOGGER.info("%s: ‘%s’ is on again", a.name, r.name)


def _acts(a: Automation, r: Replaced) -> bool:
    """Whether the automation does what this old one does (an Appliance automation that only reads
    the entry's sensor doesn't: the two never both act)."""
    if r.kind == APPLIANCE_CYCLE:
        return a.recipe is not None and appliance.own_cycle(a.recipe.form)
    return True


def cycle_id(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation) -> str | None:
    """The entity id of the Appliance Cycle sensor this automation takes (or took) over."""
    rec = coordinator.config.taken_ids.get(a.id, {}).get(CYCLE)
    if rec is not None:
        return rec["old"]
    r = next((r for r in a.replaces if r.kind == APPLIANCE_CYCLE), None)
    return _cycle_sensor(hass, r.id) if r is not None else None


from .importer import switch_on_words  # noqa: E402 - pure: the page's view says the same words


KINDS: dict[str, _Kind] = {
    "automation": _Kind(_automation_is_on, _automation_turn),
    GENTLE_COVER: _Kind(_entry_is_on, _entry_turn),
    APPLIANCE_CYCLE: _Kind(_entry_is_on, _appliance_turn),
}


def _kind(r: Replaced) -> _Kind:
    kind = KINDS.get(r.kind)
    if kind is None:
        raise HomeAssistantError(f"Roomwise can't turn ‘{r.name}’ off yet")
    return kind


def _automation(coordinator: RoomwiseCoordinator, automation_id: str) -> Automation:
    a = coordinator.config.automations.get(automation_id)
    if a is None:
        raise HomeAssistantError(f"There is no automation {automation_id}")
    return a


# --- Switching on and off ---------------------------------------------------------------

async def async_enable(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str,
                       turn_old_off: bool) -> None:
    """Switch on; the old ones still on are turned off first (only when `turn_old_off`). One
    switch-on, switch-off or delete of an automation at a time."""
    async with coordinator.moving_lock(automation_id):
        await _enable(hass, coordinator, automation_id, turn_old_off)


async def _enable(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str,
                  turn_old_off: bool) -> None:
    a = _automation(coordinator, automation_id)
    _tariff_free(coordinator, a)
    olds = [(r, _kind(r)) for r in a.replaces]
    on = [(r, k) for r, k in olds if k.is_on(hass, r)]
    cycling = recovery.old_cycling(a, lambda e: (s.state if (s := hass.states.get(e)) is not None else None))
    if cycling and on:
        # turning the old one off now would end its run with the plug off
        raise HomeAssistantError(OLD_CYCLING)
    if on and not turn_old_off:
        raise OldStillOn([r.name for r, _ in on])
    turned: list[tuple[Replaced, _Kind]] = []
    try:
        for r, k in on:
            await k.turn(hass, coordinator, a, r, False)
            if k.is_on(hass, r):
                raise HomeAssistantError(f"‘{r.name}’ is still on, so {a.name} stays off")
            turned.append((r, k))
            _LOGGER.info("%s: turned the old ‘%s’ off", a.name, r.name)
        # again now the old ones are off: one may have started a cycle in between, ended by the turn-off
        cycling = cycling or recovery.old_cycling(
            a, lambda e: (s.state if (s := hass.states.get(e)) is not None else None))
        if cycling:
            # the old one stopped mid-cycle: the plug may be off, so Roomwise takes over
            await coordinator.async_seed_memory(automation_id, recovery.BLOCK, {"in_progress": True})
        # every old one, right before going on: one may have been turned on again meanwhile
        if again := [r for r, k in olds if k.is_on(hass, r)]:
            raise HomeAssistantError(f"‘{again[0].name}’ is on again, so {a.name} stays off")
    except Exception:
        await _back_on(hass, coordinator, a, turned)
        raise
    await coordinator.async_switch_on(automation_id)


def _tariff_free(coordinator: RoomwiseCoordinator, a: Automation) -> None:
    """A Tariff sync (0.1's recipe) that sets meters the Electricity tariff sets stays off while the
    tariff is on: the two would both drive them. The tariff is switched off first, then the sync."""
    from .electricity import TARIFF_RECIPE  # noqa: PLC0415 - electricity imports this module

    t = coordinator.config.tariff
    if a.recipe is None or a.recipe.id != TARIFF_RECIPE or not t.enabled:
        return
    if shared := sorted(set(t.meters) & set(a.recipe.form.get("selects") or ())):
        names = ", ".join(coordinator._name(m) for m in shared)  # noqa: SLF001 - its friendly names
        raise HomeAssistantError(
            f"The Electricity tariff sets {names}, so {a.name} stays off: switch the tariff off in "
            "Settings › Electricity tariff first")


async def _back_on(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                   turned: list[tuple[Replaced, _Kind]]) -> None:
    """Switching on failed part way: the old ones it had turned off go back on (each tried)."""
    for r, k in reversed(turned):
        try:
            await k.turn(hass, coordinator, a, r, True)
        except Exception:  # noqa: BLE001 - the first failure is the one raised
            _LOGGER.exception("%s: could not turn the old ‘%s’ back on", a.name, r.name)


async def async_disable(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str,
                        turn_old_on: bool) -> None:
    """Switch off: its lights are let go (nothing is turned off); then, if asked, the old ones on."""
    async with coordinator.moving_lock(automation_id):
        await _disable(hass, coordinator, automation_id, turn_old_on)


async def _disable(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str,
                   turn_old_on: bool) -> None:
    a = _automation(coordinator, automation_id)
    olds = [(r, _kind(r)) for r in a.replaces] if turn_old_on else []  # a kind it can't turn on: refused first
    await coordinator.async_switch_off(automation_id)
    failed: list[Exception] = []
    for r, k in olds:
        try:
            await k.turn(hass, coordinator, a, r, True)
        except Exception as err:  # noqa: BLE001 - every old one is tried; the first failure is raised
            _LOGGER.warning("%s: could not turn the old ‘%s’ on: %s", a.name, r.name, err)
            failed.append(err)
    if failed:
        raise failed[0]


async def async_give_back(hass: HomeAssistant, coordinator, a: Automation) -> None:
    """Every entity id this automation's entities took over, given back (deleting it, or
    uninstalling Roomwise). `coordinator` needs only `config`. The records go either way: nothing
    is left to try again later."""
    for key in list(coordinator.config.taken_ids.get(a.id, {})):
        await takeover.async_give_back(hass, coordinator, a.id, key)
    left = coordinator.config.taken_ids.pop(a.id, None)
    if not left:
        return
    await coordinator.config.async_save()
    for key, ids in left.items():
        _LOGGER.warning("%s: could not give %s its entity id back", a.name, ids["old"])
        # the Problem that said so goes with the automation: a notification keeps it in sight
        if key == COVER:
            persistent_notification.async_create(
                hass, f"{a.name} could not give the old curtain its entity id back: it may still be "
                      f"{ids['old']}{PARKED}. "
                      f"Rename it to {ids['old']} under Settings → Entities.",
                "Roomwise: a curtain kept the wrong entity id", f"roomwise_cover_ids_{a.id}")
        else:
            persistent_notification.async_create(
                hass, f"{a.name} could not give {ids['old']} back to the entity that had it. "
                      f"Rename it under Settings → Entities.",
                "Roomwise: an entity kept the wrong entity id", f"roomwise_taken_ids_{a.id}_{key}")


async def async_delete(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str) -> None:
    """Delete: switched off if on (nothing turned off), forgotten, the entity ids its entities took
    given back, its gentle cover and its helpers removed. The old automations it replaces are left as they are."""
    async with coordinator.moving_lock(automation_id):
        await _delete(hass, coordinator, automation_id)


async def _delete(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str) -> None:
    a = _automation(coordinator, automation_id)
    run = coordinator.runtime.runs.get(automation_id)
    # the memory itself, not the rows: a broken automation has no rows but may hold a plug off
    if run is not None and any(isinstance(m, Mapping) and m.get("in_progress") for m in run.memory.values()):
        # its plug is off: the automation (or, switched off, its plug watch) has to turn it back on
        raise HomeAssistantError(MID_CYCLE)
    await coordinator.async_remove_automation(automation_id)
    await async_give_back(hass, coordinator, a)
    reg = er.async_get(hass)
    if (own := reg.async_get_entity_id("cover", DOMAIN, cover_unique_id(a.id))) is not None:
        reg.async_remove(own)
    if (hub := getattr(coordinator, "helpers", None)) is not None:
        hub.async_remove(automation_id)  # its helpers out of the entity registry, with its device


# --- The old one turned on again ---------------------------------------------------------

def _replacing(coordinator: RoomwiseCoordinator, kind: str, old_id: str) -> list[tuple[Automation, Replaced]]:
    """Enabled automations that replace this old one."""
    return [(a, r) for a in coordinator.config.automations.values() if a.enabled
            for r in a.replaces if (r.kind, r.id) == (kind, old_id) and _acts(a, r)]


async def _pause(coordinator: RoomwiseCoordinator, a: Automation, r: Replaced) -> None:
    current = coordinator.config.automations.get(a.id)
    if current is None or not current.enabled:
        return
    await coordinator.async_switch_off(a.id, paused_reason=OLD_ON)
    if r.kind == GENTLE_COVER:  # the room is back: its gentle cover gets its entity id again
        await _give_back_ids(coordinator.hass, coordinator, a, r)
    if r.kind == APPLIANCE_CYCLE:  # the entry is back: its sensor gets its entity id, Roomwise reads it again
        await _give_back_cycle(coordinator.hass, coordinator, a)
    what, why, sentence = old_back_on(r.name, a.name)
    _LOGGER.warning("%s", sentence)
    coordinator.history.add(Entry(
        dt_util.utcnow(), a.id, coordinator.area_name(a), what, why, sentence,
        (Link("blk", r.name, "on again"), Link("blk", a.name, "paused")), key=True,
    ))


async def async_check_old(hass: HomeAssistant, coordinator: RoomwiseCoordinator) -> None:
    """At start: an enabled automation whose old one is on (turned on while Roomwise was not
    running) is paused before it acts."""
    for a in list(coordinator.config.automations.values()):
        if not a.enabled:
            continue
        for r in a.replaces:
            kind = KINDS.get(r.kind)
            if kind is not None and _acts(a, r) and kind.is_on(hass, r):
                await _pause(coordinator, a, r)
                break


_ENTRY_KEYS = {GENTLE_COVER: COVER, APPLIANCE_CYCLE: CYCLE}  # an old config entry's kind → its taken id's key


def watch_old(hass: HomeAssistant, coordinator: RoomwiseCoordinator) -> Callable[[], None]:
    """Listens for old automations turning on and gentle_cover rooms enabled again; returns the
    unsubscribe."""

    @callback
    def _is_automation(data: EventStateChangedData) -> bool:
        return data["entity_id"].startswith("automation.")

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or new.state != "on" or (old is not None and old.state == "on"):
            return
        for a, r in _replacing(coordinator, "automation", event.data["entity_id"]):
            hass.async_create_task(_pause(coordinator, a, r))

    @callback
    def _entry_changed(change: ConfigEntryChange, entry: ConfigEntry) -> None:
        # any change of an enabled room (its reload after enabling sends several) while its
        # replacement is on: the two would both move the curtains
        if entry.domain not in _ENTRY_KEYS or entry.disabled_by is not None or change is ConfigEntryChange.REMOVED:
            return
        for a, r in _replacing(coordinator, entry.domain, entry.entry_id):
            hass.async_create_task(_pause(coordinator, a, r))
        # a room (or appliance) enabled by hand after Roomwise's one was switched off: its ids go back too
        key = _ENTRY_KEYS[entry.domain]
        for a in list(coordinator.config.automations.values()):
            if a.enabled or key not in coordinator.config.taken_ids.get(a.id, {}):
                continue
            for r in a.replaces:
                if (r.kind, r.id) == (entry.domain, entry.entry_id):
                    give_back = _give_back_ids(hass, coordinator, a, r) if key == COVER else _give_back_cycle(hass, coordinator, a)
                    hass.async_create_task(give_back)

    unsubs = (hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_automation),
              async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _entry_changed))

    def unsubscribe() -> None:
        for unsub in unsubs:
            unsub()

    return unsubscribe
