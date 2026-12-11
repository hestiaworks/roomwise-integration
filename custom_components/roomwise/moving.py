"""Moving over from the old automations: old and new never both act.

Switching a Roomwise automation on turns what it `replaces` off in the same step, and only
once each old one is seen off does the Roomwise one go on; anything failing leaves it off.
Switching it off lets go of its lights (turning nothing off) and, if asked, turns the old
ones back on. An old one turned on again while its replacement is on pauses the replacement.

Each `Replaced.kind` is one entry in `KINDS` (`"gentle_cover"` arrives with Task 27).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .activity import Entry
from .blocks.base import Link
from .model import Automation, Replaced
from .recipes import recovery

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_LOGGER = logging.getLogger(__name__)

OLD_ON = "old_on"
OLD_CYCLING = "The old automation is power-cycling the plug — try again in a minute"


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


KINDS: dict[str, _Kind] = {
    "automation": _Kind(_automation_is_on, _automation_turn),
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
    """Switch on; the old ones still on are turned off first (only when `turn_old_off`)."""
    a = _automation(coordinator, automation_id)
    olds = [(r, _kind(r)) for r in a.replaces]
    on = [(r, k) for r, k in olds if k.is_on(hass, r)]
    cycling = recovery.old_cycling(a, lambda e: (s.state if (s := hass.states.get(e)) is not None else None))
    if cycling and on:
        # turning the old one off now would end its run with the plug off
        raise HomeAssistantError(OLD_CYCLING)
    if on and not turn_old_off:
        raise OldStillOn([r.name for r, _ in on])
    for r, k in on:
        await k.turn(hass, coordinator, a, r, False)
        if k.is_on(hass, r):
            raise HomeAssistantError(f"‘{r.name}’ is still on, so {a.name} stays off")
        _LOGGER.info("%s: turned the old ‘%s’ off", a.name, r.name)
    # again now the old ones are off: one may have started a cycle in between, ended by the turn-off
    cycling = cycling or recovery.old_cycling(
        a, lambda e: (s.state if (s := hass.states.get(e)) is not None else None))
    if cycling:
        # the old one stopped mid-cycle: the plug may be off, so Roomwise takes over
        await coordinator.async_seed_memory(automation_id, recovery.BLOCK, {"in_progress": True})
    await coordinator.async_switch_on(automation_id)


async def async_disable(hass: HomeAssistant, coordinator: RoomwiseCoordinator, automation_id: str,
                        turn_old_on: bool) -> None:
    """Switch off: its lights are let go (nothing is turned off); then, if asked, the old ones on."""
    a = _automation(coordinator, automation_id)
    await coordinator.async_switch_off(automation_id)
    if not turn_old_on:
        return
    for r in a.replaces:
        await _kind(r).turn(hass, coordinator, a, r, True)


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
    sentence = (f"‘{r.name}’ was turned on again in Home Assistant. "
                f"{a.name} is paused so the two never run together.")
    _LOGGER.warning("%s", sentence)
    coordinator.history.add(Entry(
        dt_util.utcnow(), a.id, coordinator.area_name(a), f"{a.name} paused",
        f"‘{r.name}’ was turned on again", sentence,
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
    """Listens for old automations turning on; returns the unsubscribe."""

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

    return hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_automation)
