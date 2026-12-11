"""Moving over from the old automations: old and new never both act.

Switching a Roomwise automation on turns what it `replaces` off in the same step, and only
once each old one is seen off does the Roomwise one go on; anything failing leaves it off.
Switching it off lets go of its lights (turning nothing off) and, if asked, turns the old
ones back on. An old one turned on again while its replacement is on pauses the replacement.

Each `Replaced.kind` is one entry in `KINDS`: an HA automation (on / off), or a room of the
`gentle_cover` module (its config entry enabled / disabled; Roomwise never removes it).

A room moved over keeps its entity id: once its entry is disabled, the old gentle cover's entity
id goes to Roomwise's gentle cover (the old one is parked at `<id>_gentle_cover`), so panels,
HomeKit and scenes still call the same cover. Turning the room back on — a rollback, switching
off with the old one on again, or a pause — gives the ids back first.

With several old ones, switching on is all or nothing: if one can't be turned off, those already
turned off are turned back on, and all are checked again right before Roomwise goes on.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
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
from .model import Automation, Replaced
from .recipes import recovery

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


def _registry_ids(hass: HomeAssistant, a: Automation, r: Replaced) -> tuple[str | None, str | None]:
    """(Roomwise's gentle cover, the old gentle cover): their entity ids now."""
    reg = er.async_get(hass)
    return (reg.async_get_entity_id("cover", DOMAIN, cover_unique_id(a.id)),
            reg.async_get_entity_id("cover", GENTLE_COVER, r.id))


async def _take_ids(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation, r: Replaced) -> None:
    """Roomwise's gentle cover takes the old one's entity id; the old one is parked beside it.
    A record left from before (a restart before the registry saved) is finished, not skipped."""
    own_now, old_now = _registry_ids(hass, a, r)
    if own_now is None or old_now is None:
        return
    ids = coordinator.config.cover_ids.get(a.id)
    if ids is None:
        # saved before renaming: a restart or a failure in between still knows what to give back
        ids = {"own": own_now, "old": old_now}
        coordinator.config.cover_ids[a.id] = ids
        await coordinator.config.async_save()
    reg = er.async_get(hass)
    parked = f"{ids['old']}{PARKED}"
    if old_now != parked:
        reg.async_update_entity(old_now, new_entity_id=parked)
    if own_now != ids["old"]:
        reg.async_update_entity(own_now, new_entity_id=ids["old"])
    _LOGGER.info("%s: its gentle cover is now %s (the old one is parked at %s)", a.name, ids["old"], parked)


async def _give_back_ids(hass: HomeAssistant, coordinator: RoomwiseCoordinator, a: Automation,
                         r: Replaced) -> None:
    """Roomwise's gentle cover back to its own entity id first, then the old one back to its id.
    Each step is tried (a failure is logged); the record is dropped only once both ids are back,
    so a give-back that failed can be tried again."""
    ids = coordinator.config.cover_ids.get(a.id)
    if ids is None:
        return
    reg = er.async_get(hass)
    for index, wanted in ((0, ids["own"]), (1, ids["old"])):
        current = _registry_ids(hass, a, r)[index]
        if current is None or current == wanted:
            continue
        try:
            reg.async_update_entity(current, new_entity_id=wanted)
        except Exception:  # noqa: BLE001 - the next rename is still tried
            _LOGGER.exception("%s: could not give %s back its entity id %s", a.name, current, wanted)
    own_now, old_now = _registry_ids(hass, a, r)
    if own_now in (None, ids["own"]) and old_now in (None, ids["old"]):
        coordinator.config.cover_ids.pop(a.id, None)
    await coordinator.config.async_save()
    if (notify := getattr(coordinator, "_notify", None)) is not None:
        notify()  # the page's Problems read the record: told once it is settled


GENTLE_COVER = "gentle_cover"

KINDS: dict[str, _Kind] = {
    "automation": _Kind(_automation_is_on, _automation_turn),
    GENTLE_COVER: _Kind(_entry_is_on, _entry_turn),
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
    """Every entity id this automation's gentle cover took over, given back (deleting it, or
    uninstalling Roomwise). `coordinator` needs only `config`. The record goes either way: nothing
    is left to try again later."""
    for r in a.replaces:
        if r.kind == GENTLE_COVER:
            await _give_back_ids(hass, coordinator, a, r)
    if (ids := coordinator.config.cover_ids.pop(a.id, None)) is not None:
        _LOGGER.warning("%s: its gentle cover could not give every entity id back", a.name)
        await coordinator.config.async_save()
        # the Problem that said so goes with the automation: a notification keeps it in sight
        parked = f"{ids['old']}{PARKED}"
        persistent_notification.async_create(
            hass, f"{a.name} could not give the old curtain its entity id back: it may still be {parked}. "
                  f"Rename it to {ids['old']} under Settings → Entities.",
            "Roomwise: a curtain kept the wrong entity id", f"roomwise_cover_ids_{a.id}")


async def async_delete(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str) -> None:
    """Delete: switched off if on (nothing turned off), forgotten, its gentle cover's entity ids
    given back and the cover itself removed. The old automations it replaces are left as they are."""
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


# --- The old one turned on again ---------------------------------------------------------

def _replacing(coordinator: RoomwiseCoordinator, kind: str, old_id: str) -> list[tuple[Automation, Replaced]]:
    """Enabled automations that replace this old one."""
    return [(a, r) for a in coordinator.config.automations.values() if a.enabled
            for r in a.replaces if (r.kind, r.id) == (kind, old_id)]


async def _pause(coordinator: RoomwiseCoordinator, a: Automation, r: Replaced) -> None:
    current = coordinator.config.automations.get(a.id)
    if current is None or not current.enabled:
        return
    await coordinator.async_switch_off(a.id, paused_reason=OLD_ON)
    if r.kind == GENTLE_COVER:  # the room is back: its gentle cover gets its entity id again
        await _give_back_ids(coordinator.hass, coordinator, a, r)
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
            if kind is not None and kind.is_on(hass, r):
                await _pause(coordinator, a, r)
                break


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
        if entry.domain != GENTLE_COVER or entry.disabled_by is not None or change is ConfigEntryChange.REMOVED:
            return
        for a, r in _replacing(coordinator, GENTLE_COVER, entry.entry_id):
            hass.async_create_task(_pause(coordinator, a, r))
        # a room enabled by hand after Roomwise's one was switched off: its ids go back too
        for a in list(coordinator.config.automations.values()):
            if a.enabled or a.id not in coordinator.config.cover_ids:
                continue
            for r in a.replaces:
                if (r.kind, r.id) == (GENTLE_COVER, entry.entry_id):
                    hass.async_create_task(_give_back_ids(hass, coordinator, a, r))

    unsubs = (hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_automation),
              async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _entry_changed))

    def unsubscribe() -> None:
        for unsub in unsubs:
            unsub()

    return unsubscribe
