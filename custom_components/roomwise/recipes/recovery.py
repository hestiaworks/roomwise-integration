"""The Power-cycle recovery recipe: a device stuck after a power glitch is power-cycled. Pure module.

Form (the old `power_cycle_recovery` blueprint's inputs, units in the keys; `in_progress_entity`
is the old automation's helper, kept so it is not switched on mid-cycle): `device_name`,
`plug_switch`, `power_sensor`, `voltage_sensor` (optional), `protection_power` (W, 0 = off),
`confirm_min`, `min_voltage`, `max_voltage`, `auto_recovery`, `off_s`, `settle_min`,
`max_attempts`, `reset_after_h`, `notify_targets`, `notify_recovered`.

Rows: `recovery.when` (the power sensor changes) and `recovery.block` (the Recovery block,
which watches the plug and voltage too and switches the plug itself).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import timedelta

from ..blocks.recovery import DEFAULTS, TRIES, TRY_EVERY
from ..house import HouseSettings
from ..model import Automation, Row, Trigger
from ..sentence import C, P, Part, W, placeholder
from . import Field, RecipeDef, register

ID = "recovery"
WHEN, BLOCK = "recovery.when", "recovery.block"

FIELDS = (
    Field("device_name", "text", ""),
    Field("plug_switch", "entity", None),
    Field("power_sensor", "entity", None),
    Field("voltage_sensor", "entity", None),
    Field("protection_power", "number", DEFAULTS["protection_power"]),
    Field("confirm_min", "number", DEFAULTS["confirm_min"]),
    Field("min_voltage", "number", DEFAULTS["min_voltage"]),
    Field("max_voltage", "number", DEFAULTS["max_voltage"]),
    Field("auto_recovery", "bool", DEFAULTS["auto_recovery"]),
    Field("off_s", "number", DEFAULTS["off_s"]),
    Field("settle_min", "number", DEFAULTS["settle_min"]),
    Field("max_attempts", "number", DEFAULTS["max_attempts"]),
    Field("reset_after_h", "number", DEFAULTS["reset_after_h"]),
    Field("notify_targets", "entities", []),
    Field("notify_recovered", "bool", DEFAULTS["notify_recovered"]),
    Field("in_progress_entity", "entity", None),  # the old automation's helper (imported ones)
)


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    settings = {f.key: _v(form, f.key) for f in FIELDS}
    settings["device_name"] = form.get("device_name") or name or None
    settings["notify_targets"] = list(form.get("notify_targets") or ())
    power = form.get("power_sensor")
    return (
        Row(WHEN, "when", triggers=(Trigger("state", entity=power),)),
        Row(BLOCK, "block", block="power_cycle", settings=settings),
    )


def old_cycling(a: Automation, state_of: Callable[[str], str | None]) -> bool:
    """An imported recovery whose old automation's in-progress helper is on: the old one is
    (or was, when it stopped) in the middle of a power-cycle."""
    helper = old_helper(a)
    return helper is not None and state_of(helper) == "on"


def old_helper(a: Automation) -> str | None:
    """The old automation's in-progress helper an imported recovery keeps, if any."""
    if a.recipe is None or a.recipe.id != ID:
        return None
    helper = a.recipe.form.get("in_progress_entity")
    return str(helper) if helper else None


def old_cycle_longest(a: Automation) -> timedelta:
    """The longest one run of the old automation keeps its helper on: its off window, 5 turn-ons
    30 s apart, a 2 min margin, and at least 10 min. A helper on for longer was left on by the
    old one's failure path (it never clears it), not by a run still going."""
    off_s = float(_v(a.recipe.form if a.recipe is not None else {}, "off_s"))
    return max(timedelta(seconds=off_s) + TRIES * TRY_EVERY + timedelta(minutes=2), timedelta(minutes=10))


# --- Words ---------------------------------------------------------------------

def _attempts(form: Mapping) -> str:
    n = int(_v(form, "max_attempts"))
    return f"{n} attempt{'s' if n != 1 else ''}"


def _plug(form: Mapping, names: Mapping[str, str]) -> str:
    plug = form.get("plug_switch") or ""
    return names.get(plug) or plug or "its plug"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"Boiler looks stuck → power-cycle Boiler plug, at most 3 attempts"."""
    name = form.get("device_name") or "The device"
    return f"{name} looks stuck → power-cycle {_plug(form, names)}, at most {_attempts(form)}"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    name = form.get("device_name") or names.get(form.get("power_sensor") or "") or "The device"
    plug = C(_plug(form, names), "lt") if form.get("plug_switch") else placeholder("switch")
    return [C(name, "sn"), W("looks stuck → power-cycle"), plug,
            W("at most"), C(_attempts(form), "num")]


def tile() -> list[Part]:
    return [P("A device"), W("looks stuck → power-cycle"), P("its plug"), W("at most"),
            C(f"{DEFAULTS['max_attempts']} attempts", "num")]


RECIPE = register(RecipeDef(ID, "Power-cycle recovery", 1, FIELDS, build, describe, line, tile))
