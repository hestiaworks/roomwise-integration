"""Brightness steps for a wall switch's double click, and each light's memory. Pure module.

A double click moves a dimmable light one step along its steps (2 to 6, house default
5 / 25 / 50 / 75 / 100) in the light's current direction; reaching the top turns the
direction down, reaching the bottom turns it up (the old `mqtt_multi_button_switch`
low / medium / full cycle, with any number of steps). A brightness within 1 % of a step
counts as that step (a light reports 50 % as 49 or 51). Below the lowest step going up
goes to the lowest step (the old blueprint went to medium — a plan decision).

Start low: turning a light on by its switch in a period whose `start_low` is on starts it
at the lowest step; otherwise (always by day) it comes on as it was.

Steps and start-low come from the light's own setting (`ConfigStore.lights`, shared by
every switch that controls it), else the switch's, else the house's; start-low is decided
per period at each level. Steps that are empty or fail the house's 2-to-6 check are skipped.

The memory — `{"step": pct | None, "up": bool}` per light in `RuntimeStore.lights` — is
shared by every switch that controls the light and survives a restart. An imported
`input_boolean.*_led_helper` seeds `up` with `step: None`.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, Sequence
from typing import Any

from ..house import HouseSettings, validate_house


def _up(current: int, steps: Sequence[int]) -> int | None:
    return next((s for s in steps if s > current + 1), None)


def _down(current: int, steps: Sequence[int]) -> int | None:
    return next((s for s in reversed(steps) if s < current - 1), None)


def next_step(current_pct: int, up: bool, steps: Sequence[int]) -> tuple[int, bool]:
    """The next step from `current_pct` and the direction after it."""
    ordered = sorted(steps)
    bottom, top = ordered[0], ordered[-1]
    going_up = up
    pct = (_up if going_up else _down)(current_pct, ordered)
    if pct is None:  # past the end: the neighbour back the other way
        going_up = not up
        pct = (_up if going_up else _down)(current_pct, ordered)
    if pct is None:  # steps 1 % apart (e.g. 5 / 6): both are "here"; take the far end
        going_up = up
        pct = top if going_up else bottom
    # reaching the top turns the direction down, reaching the bottom turns it up
    if pct == top:
        return pct, False
    if pct == bottom:
        return pct, True
    return pct, going_up


def turn_on_pct(period: str, start_low: Mapping[str, bool], steps: Sequence[int]) -> int | None:
    """The brightness a switch turns the light on at: the lowest step, or None (as it was)."""
    return min(steps) if start_low.get(period, False) else None


def settings_for(light: str, per_light: Mapping[str, Mapping], per_switch: Mapping,
                 house: HouseSettings) -> tuple[tuple[int, ...], Mapping[str, bool]]:
    """Steps and start-low for `light`: its own setting > the switch's > the house's.
    Steps left empty, or not 2 to 6 rising steps, fall through to the next level."""
    own = per_light.get(light) or {}
    steps: Sequence[int] = house.steps
    for level in (per_switch, own):
        if level.get("steps") and not validate_house({"steps": list(level["steps"])}):
            steps = level["steps"]
    start_low = {**house.start_low, **(per_switch.get("start_low") or {}), **(own.get("start_low") or {})}
    return tuple(int(s) for s in steps), start_low


class LightMemory:
    """Each light's step and direction, in `RuntimeStore.lights`."""

    @staticmethod
    def get(lights: Mapping[str, Any], entity: str) -> tuple[int | None, bool]:
        """(step %, going up); a light never pressed has no step and goes up."""
        entry = lights.get(entity) or {}
        step = entry.get("step")
        return (int(step) if step is not None else None), bool(entry.get("up", True))

    @staticmethod
    def put(lights: MutableMapping[str, Any], entity: str, step: int | None, up: bool) -> dict:
        """Remember `entity`'s step and direction in `lights`; returns the stored entry."""
        entry = {"step": step, "up": up}
        lights[entity] = entry
        return entry
