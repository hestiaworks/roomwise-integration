"""A wall-switch button: each press of it becomes its click's outcome. Pure module.

Settings `{device_id, button}` ("Top left"). A press arrives as `Input("button")` with
`data = {device_id, button, click}` (from `zigbee.py`, through the coordinator); the lane's
`button` trigger fires through `matches`, and the click (`single`, `double`, `long`) runs the
row's branch of that name. Memory keeps the last press for the page.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from ..model import Trigger
from . import register
from .base import Ctx, Input, Outcome, Result

CLICKS = ("single", "double", "long")


def _is_mine(settings: Mapping, data: Mapping) -> bool:
    return all(not settings.get(k) or settings[k] == data.get(k) for k in ("device_id", "button"))


class _Button:
    kind = "button"
    outcomes = CLICKS

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset()

    def matches(self, settings: Mapping, memory: Mapping, trigger: Trigger, inp: Input, ctx: Ctx) -> bool:
        """A `button` trigger fires on a press of its device's button (and click, when it names one)."""
        if trigger.kind != "button" or inp.kind != "button":
            return False
        d = inp.data
        return (d.get("device_id") == trigger.device_id and d.get("button") == trigger.button
                and (trigger.click is None or trigger.click == d.get("click")))

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        if inp.kind != "button" or not _is_mine(settings, inp.data):
            return Result(dict(memory))
        click = inp.data.get("click")
        if click not in CLICKS:
            return Result(dict(memory))
        pressed = {"at": ctx.now.isoformat(), "button": inp.data.get("button"), "click": click}
        return Result(pressed, outcomes=(Outcome(click),))

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        if not memory.get("at"):
            return {"live": "No press yet", "live_sub": str(settings.get("button") or "")}
        at = datetime.fromisoformat(memory["at"]).astimezone(ctx.tz)
        return {"live": f"Last press {at:%H:%M}", "live_sub": f"{memory.get('button')}, {memory.get('click')}"}


Button = register(_Button())
