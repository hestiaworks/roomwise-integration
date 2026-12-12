"""The Tariff sync recipe: selects follow a tariff sensor. Pure module.

Parity with the old "Electricity Tariff Switch": whenever the source (a binary sensor) changes
to on or off — and, with `at_start`, when Home Assistant starts — every select is set to
`on_option` ("night") while it is on, `off_option` ("day") while it is off. A source without
a value (unavailable, unknown) sets nothing, as the old `has_value` condition did.

Form: `source`, `selects`, `on_option`, `off_option`, `at_start`.

Rows: one lane per value — `tariff.on.when` (the source turns on, or Home Assistant starts) →
`tariff.on.if` (the source is on) → `tariff.on.set`; and the same for off.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..house import HouseSettings
from ..model import Action, Condition, Row, Trigger
from ..sentence import C, P, Part, W, placeholder
from . import Field, RecipeDef, register

ID = "tariff"
ON_OPTION, OFF_OPTION = "night", "day"

FIELDS = (
    Field("source", "entity", None),
    Field("selects", "entities", []),
    Field("on_option", "text", ON_OPTION),
    Field("off_option", "text", OFF_OPTION),
    Field("at_start", "bool", True),
)


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    source = form.get("source")
    selects = tuple(form.get("selects") or ())
    rows: list[Row] = []
    for value, option in (("on", _v(form, "on_option")), ("off", _v(form, "off_option"))):
        triggers = [Trigger("state", entity=source, to=value)]
        if _v(form, "at_start"):
            triggers.append(Trigger("ha_start"))
        rows += [
            Row(f"tariff.{value}.when", "when", triggers=tuple(triggers)),
            Row(f"tariff.{value}.if", "if", condition=Condition("state", entity=source, is_=value)),
            Row(f"tariff.{value}.set", "then", action=Action("select", selects, params={"option": option})),
        ]
    return tuple(rows)


# --- Words ---------------------------------------------------------------------

def _source(form: Mapping, names: Mapping[str, str]) -> str:
    source = form.get("source") or ""
    return names.get(source) or source or "The tariff"


def _selects(form: Mapping, names: Mapping[str, str]) -> str:
    return ", ".join(names.get(s) or s for s in form.get("selects") or ()) or "the selects"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"Night tariff on → *night*, off → *day* · Washing machine monthly, Drying machine monthly"."""
    return (f"{_source(form, names)} on → *{_v(form, 'on_option')}*, off → *{_v(form, 'off_option')}*"
            f" · {_selects(form, names)}")


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    source = C(_source(form, names), "sn") if form.get("source") else placeholder("sensor")
    return [source, W("on →"), C(str(_v(form, "on_option")), "num"), W("off →"),
            C(str(_v(form, "off_option")), "num"), W("·"),
            C(_selects(form, names), "lt") if form.get("selects") else placeholder("select")]


def tile() -> list[Part]:
    return [P("A tariff"), W("on →"), C(ON_OPTION, "num"), W("off →"), C(OFF_OPTION, "num"), W("·"), P("selects")]


RECIPE = register(RecipeDef(ID, "Tariff sync", 1, FIELDS, build, describe, line, tile))
