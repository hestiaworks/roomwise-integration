"""The After Home Assistant starts recipe: once Home Assistant has started, wait, then do one thing. Pure module.

Form: `wait_min` (5) — how long after the start; `action` — `{kind, params}`: `addon_restart`
with `params.addon` (the add-on's slug), or any other action kind with its `targets` and
`params`. Only Home Assistant's own start counts, never a Roomwise reload (the coordinator sends
`ha_start` only then).

Rows: `ha_start.when` (Home Assistant starts, `wait_min` later) and `ha_start.do`.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..house import HouseSettings
from ..model import Action, Row, Trigger
from ..sentence import C, P, Part, W, num, placeholder
from . import Field, RecipeDef, register

ID = "ha_start"
WHEN, DO = "ha_start.when", "ha_start.do"
WAIT_MIN = 5

FIELDS = (
    Field("wait_min", "number", WAIT_MIN),
    Field("action", "action", None),
)


def _wait(form: Mapping) -> float:
    v = form.get("wait_min")
    return WAIT_MIN if v is None else v


def action_of(spec: Mapping | None) -> Action | None:
    """The form's action as a row action: an add-on restart names its add-on as the target."""
    if not spec or not spec.get("kind"):
        return None
    params = dict(spec.get("params") or {})
    if spec["kind"] == "addon_restart":
        addon = params.pop("addon", None)
        return Action("addon_restart", (str(addon),) if addon else (), params=params)
    return Action(str(spec["kind"]), tuple(spec.get("targets") or ()), params=params)


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    wait = _wait(form)
    rows = [Row(WHEN, "when", triggers=(Trigger("ha_start", wait_min=wait or None),))]
    action = action_of(form.get("action"))
    if action is not None:
        rows.append(Row(DO, "then", action=action))
    return tuple(rows)


# --- Words ---------------------------------------------------------------------

def _does(form: Mapping, names: Mapping[str, str]) -> str:
    action = action_of(form.get("action"))
    if action is None:
        return "nothing yet"
    targets = ", ".join(names.get(t) or t for t in action.targets)
    verb = "restart" if action.kind == "addon_restart" else action.kind.replace("_", " ")
    return f"{verb} {targets}".strip()


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"Home Assistant starts → wait *5 min* → restart abcd1234_zigbee2mqtt"."""
    return f"Home Assistant starts → wait *{num(_wait(form), 'min')}* → {_does(form, names)}"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    return [W("Home Assistant starts → wait"), C(num(_wait(form), "min"), "num"), W("→"),
            C(_does(form, names), "lt") if action_of(form.get("action")) is not None else placeholder("action")]


def tile() -> list[Part]:
    return [W("Home Assistant starts → wait"), C(num(WAIT_MIN, "min"), "num"), W("→"), P("do something")]


RECIPE = register(RecipeDef(ID, "After Home Assistant starts", 1, FIELDS, build, describe, line, tile))
