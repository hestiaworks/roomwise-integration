"""A wall-switch button: each press of it becomes its click's outcome. Pure module.

Settings `{device_id, topic, button, clicks}` ("Top left"; `topic` when the switch's device
isn't known yet; `clicks` — what each click does, `{do, targets}` / `{do: "step", light}`,
for the live line only). A press arrives as `Input("button")` with
`data = {device_id, topic, button, click}` (from `zigbee.py`, through the coordinator); the
lane's `button` trigger fires through `matches` — on the device, or on the action topic when
the trigger has no device — and the click (`single`, `double`, `long`) runs the row's branch
of that name. Memory keeps the last press for the page.

`label_of` turns a Zigbee2MQTT action into (button label, click); it lives here, free of Home
Assistant, so the importer can name the old blueprint's buttons the same way.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from ..model import Trigger
from . import register
from .base import Ctx, Input, Outcome, Result

CLICKS = ("single", "double", "long")
_CLICK_WORDS = {"single": "single", "double": "double", "hold": "long", "long": "long"}
_SIDES = {"left": "left", "right": "right", "center": "center", "middle": "middle", "both": "both"}


def label_of(payload: str) -> tuple[str, str]:
    """A Zigbee2MQTT action as (button label, click): `single_left_down` → ("Bottom left", "single")."""
    words = [w for w in payload.strip().lower().split("_") if w]
    if not words:
        return "Button", ""
    click = _CLICK_WORDS.get(words[0], words[0])
    rest = words[1:]
    side = next((_SIDES[w] for w in rest if w in _SIDES), None)
    row = "Bottom" if "down" in rest else "Top"
    if side is None:
        if "down" in rest or "up" in rest:
            return row, click
        if rest:
            return " ".join(rest).capitalize(), click
        return "Button", click
    return f"{row} {side}", click


def _same_switch(device_id: str | None, topic: str | None, data: Mapping) -> bool:
    """The press came from this switch: its device, or (no device known) its action topic."""
    if device_id and data.get("device_id") == device_id:
        return True
    return bool(topic) and data.get("topic") == topic


def _is_mine(settings: Mapping, data: Mapping) -> bool:
    if settings.get("button") and settings["button"] != data.get("button"):
        return False
    if not settings.get("device_id") and not settings.get("topic"):
        return True
    return _same_switch(settings.get("device_id"), settings.get("topic"), data)


def _name(ctx: Ctx, entity: str) -> str:
    return ctx.names.get(entity) or entity


def _now_is(ctx: Ctx, entity: str) -> str:
    """"Staircase LED off" / "Staircase LED 10 %" / "Fan on": the light as it is now."""
    r = ctx.states.get(entity)
    if r is None:
        return _name(ctx, entity)
    b = r.attrs.get("brightness")
    if r.state == "on" and isinstance(b, (int, float)):
        return f"{_name(ctx, entity)} {round(b * 100 / 255)} %"
    return f"{_name(ctx, entity)} {r.state}"


def _did(click: Mapping, ctx: Ctx) -> str:
    """What the click did, for the live line ("" when it does nothing)."""
    do = click.get("do")
    if do == "step":
        return _now_is(ctx, click["light"]) if click.get("light") else ""
    targets = list(click.get("targets") or ())
    if not do or not targets:
        return ""
    if do == "toggle":
        return ", ".join(_now_is(ctx, t) for t in targets)
    return f"{', '.join(_name(ctx, t) for t in targets)} {do}"


class _Button:
    kind = "button"
    outcomes = CLICKS

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset()

    def matches(self, settings: Mapping, memory: Mapping, trigger: Trigger, inp: Input, ctx: Ctx) -> bool:
        """A `button` trigger fires on a press of its switch's button (and click, when it names one)."""
        if trigger.kind != "button" or inp.kind != "button":
            return False
        d = inp.data
        return (_same_switch(trigger.device_id, trigger.topic, d) and d.get("button") == trigger.button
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
        sub = f"{memory.get('button')}, {memory.get('click')}"
        did = _did((settings.get("clicks") or {}).get(memory.get("click")) or {}, ctx)
        return {"live": f"Last press {at:%H:%M}", "live_sub": f"{sub} → {did}" if did else sub}


Button = register(_Button())
