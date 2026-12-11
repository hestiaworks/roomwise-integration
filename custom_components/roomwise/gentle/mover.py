"""The Home Assistant half of a gentle move: the service calls it sends, and the cover commands
it must hear about.

The block (`gentle/block.py`) plans and steps; this module turns its `set_cover_position`
commands into service calls and listens to `call_service` for cover commands, so a command
someone else sends (the interface, HomeKit, another automation, a person saying "close the
bedroom curtains") reaches the block as a `state` input carrying `data[COMMANDED]` — and the
move steps aside: fighting a person over the curtains is worse than not finishing. The caller
(the coordinator) filters out the commands of the automation itself by their context.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.const import ATTR_ENTITY_ID, EVENT_CALL_SERVICE
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, State, callback
from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids

from ..engine import EngineInput
from ..model import Action
from .block import COMMANDED, SET_POSITION, STOP

COVER = "cover"


def cover_unique_id(automation_id: str) -> str:
    """The unique id of a Gentle curtains automation's own cover entity."""
    return f"roomwise_gentle_{automation_id}"


def member_position(state: State | None) -> float | None:
    """A real curtain's reported position, or None when it has none."""
    if state is None:
        return None
    pos = state.attributes.get("current_position")
    return float(pos) if isinstance(pos, (int, float)) and not isinstance(pos, bool) else None


def services(act: Action) -> list[tuple[str, str, dict[str, Any]]]:
    """A block's `set_cover_position` command as one call: curtains that share a step get it in
    the same command and stay together."""
    if act.kind != SET_POSITION:
        return []
    return [(COVER, SET_POSITION, {ATTR_ENTITY_ID: list(act.targets), "position": int(act.params["position"])})]


def call_targets(hass: HomeAssistant, service_data: dict) -> set[str] | None:
    """The entities a service call reaches, or None for "all of them".

    The event carries the call's raw data, so a person saying "close the bedroom curtains"
    arrives as an area, not as the curtains' entity ids.
    """
    entity_ids = service_data.get(ATTR_ENTITY_ID)
    if entity_ids == "all":
        return None
    data = dict(service_data)
    if isinstance(entity_ids, str):
        data[ATTR_ENTITY_ID] = [part.strip() for part in entity_ids.split(",") if part.strip()]
    selected = async_extract_referenced_entity_ids(hass, TargetSelection(data))
    return selected.referenced | selected.indirectly_referenced


@callback
def watch_commands(
    hass: HomeAssistant, on_command: Callable[[set[str] | None, str, Context], None]
) -> CALLBACK_TYPE:
    """Tell `on_command(targets, service, context)` about every cover service call (targets None:
    every cover). Returns the unsubscribe."""

    @callback
    def heard(event: Event) -> None:
        if event.data.get("domain") != COVER:
            return
        targets = call_targets(hass, event.data.get("service_data") or {})
        on_command(targets, str(event.data.get("service") or ""), event.context)

    return hass.bus.async_listen(EVENT_CALL_SERVICE, heard)


def commanded(entity_id: str, service: str, by_hand: bool = True) -> EngineInput:
    """What the automation moving `entity_id` is told when someone else commands it."""
    return EngineInput("state", entity=entity_id, by_hand=by_hand, data={COMMANDED: service})


def stopped(entity_id: str, why: str) -> EngineInput:
    """What the automation moving `entity_id` is told when its move must end there (a step
    failed, a newer gentle move took the curtain): it stops, saying `why`."""
    return EngineInput("state", entity=entity_id, data={STOP: why})
