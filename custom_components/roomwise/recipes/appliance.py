"""The Appliance finished recipe: tell someone when a washer or dryer starts and finishes. Pure module.

Form: `cycle_sensor` — the Appliance Cycle sensor (states idle / running / finished);
`appliance_name` — the name in the notice and its title; `emoji`, `currency`;
`notify_targets` — `notify.*` entities; `notify_start`, `notify_finish` — which notices.

Rows: `appliance.when` (the cycle sensor goes `idle` or `finished` → `running`, or
`running` → `finished`) and `appliance.cycle` (the Appliance block, which sends the
notice itself).
"""

from __future__ import annotations

from collections.abc import Mapping

from ..blocks.appliance import CURRENCY, EMOJI, STARTED_FROM
from ..house import HouseSettings
from ..model import Row, Trigger
from ..sentence import C, P, Part, W, placeholder
from . import Field, RecipeDef, register

ID = "appliance"
WHEN, CYCLE = "appliance.when", "appliance.cycle"

FIELDS = (
    Field("cycle_sensor", "entity", None),
    Field("appliance_name", "text", ""),
    Field("emoji", "text", EMOJI),
    Field("currency", "text", CURRENCY),
    Field("notify_targets", "entities", []),
    Field("notify_start", "bool", True),
    Field("notify_finish", "bool", True),
)


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    sensor = form.get("cycle_sensor")
    settings = {"sensor": sensor, "name": form.get("appliance_name") or name or None,
                "emoji": _v(form, "emoji"), "currency": _v(form, "currency"),
                "targets": list(form.get("notify_targets") or ()),
                "notify_start": form.get("notify_start") is not False,
                "notify_finish": form.get("notify_finish") is not False}
    return (
        Row(WHEN, "when", triggers=(
            Trigger("state", entity=sensor, from_=list(STARTED_FROM), to="running"),
            Trigger("state", entity=sensor, from_="running", to="finished"))),
        Row(CYCLE, "block", block="appliance_cycle", settings=settings),
    )


# --- Words ---------------------------------------------------------------------

def _who(form: Mapping, names: Mapping[str, str]) -> str:
    targets = [names.get(t) or t for t in form.get("notify_targets") or ()]
    return ", ".join(targets) or "someone"


def _when(form: Mapping) -> str:
    start, finish = form.get("notify_start") is not False, form.get("notify_finish") is not False
    return "starts and finishes" if start and finish else "starts" if start else "finishes"


def _tells(form: Mapping) -> str:
    finish = form.get("notify_finish") is not False
    return "time, energy and cost" if finish else "the time"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"Washing machine finishes → tell Phone time, energy and cost"."""
    name = form.get("appliance_name") or "The appliance"
    return f"{name} {_when(form)} → tell {_who(form, names)} {_tells(form)}"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    name = form.get("appliance_name") or names.get(form.get("cycle_sensor") or "") or "The appliance"
    who = C(_who(form, names), "lt") if form.get("notify_targets") else placeholder("notify")
    what = C(name, "sn") if form.get("appliance_name") or form.get("cycle_sensor") else placeholder("sensor")
    return [what, W(_when(form) + " → tell"), who, W(_tells(form))]


def tile() -> list[Part]:
    return [P("An appliance"), W("finishes → tell"), P("someone"), W("time, energy and cost")]


RECIPE = register(RecipeDef(ID, "Appliance finished", 1, FIELDS, build, describe, line, tile))
