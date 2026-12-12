"""Lights by time of day with a level per light (0.3 Task 3): the two `light_on` shapes, the
engine's one command per level, pendings keeping `levels`, and the words' `periods` and `level`."""

from __future__ import annotations

import pytest

from custom_components.roomwise.blocks.base import Ctx, Pending
from custom_components.roomwise.engine import EngineInput, RunState, _for_period, handle as engine_handle
from custom_components.roomwise.house import HouseSettings, resolve
from custom_components.roomwise.model import Action, Automation, RecipeLink, row_from_dict, row_to_dict
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse
from custom_components.roomwise.recipes.filters import level, periods
from custom_components.roomwise.recipes.kinds import field_error

from .blocktest import T0, on

MINI_PL_TEXT = """\
recipe: mini_pl
name: Mini lights
inputs:
  s:      {type: motion sensor, label: Sensor}
  lights: {type: lights by time of day, per_light: true, default: {}, label: Lights}
steps:
  - {id: mini.when, when: [{sensor: $s, to: "on"}]}
  - {id: mini.then, then: {light_on: $lights}}
  - {id: mini.off, then: {light_off: $lights, after: 30}}
"""


def _file(text: str, rid: str):
    r, problems = parse(text, rid)
    assert r is not None, problems
    return r


MINI_PL = _file(MINI_PL_TEXT, "mini_pl")
RUN = RunState.empty()


def auto(r, form) -> tuple[Automation, tuple]:
    a = Automation("mini", "Mini", enabled=True, recipe=RecipeLink(r.id, r.version, {"s": "binary_sensor.s", **form}))
    return a, build_rows(r, a.recipe.form, HouseSettings())


def on_input(entity: str) -> EngineInput:
    return EngineInput("state", entity, None, on(T0))


def ctx(period: str) -> Ctx:
    return Ctx(T0, period, {}, HouseSettings(), {})


def handle(made, run, inp, c):
    a, rows = made
    return engine_handle(a, rows[:2], run, inp, c)


def test_uniform_value_builds_0_2_shape():
    v = {"day": {"regular": [], "dimmable": []}, "evening": {"dimmable": ["light.a", "light.b"], "levels": {"light.a": 30, "light.b": 30}},
         "night": {"dimmable": ["light.a", "light.b"], "levels": {"light.a": 5, "light.b": 5}}}
    a = build_rows(MINI_PL, {"lights": v}, HouseSettings())[1].action
    assert (a.targets, a.brightness, a.levels) == (("light.a", "light.b"), {"evening": 30, "night": 5}, {})


def test_missing_level_is_the_house_brightness():
    v = {"evening": {"dimmable": ["light.a"]}}
    assert build_rows(MINI_PL, {"lights": v}, resolve(HouseSettings(), {"brightness": {"evening": 40}}))[1].action.brightness == {"evening": 40}


def test_differing_levels_send_one_command_per_level():
    v = {"day": {"dimmable": ["light.a", "light.b"], "regular": ["light.c"], "levels": {"light.a": 30, "light.b": 60}}}
    eff = handle(auto(MINI_PL, {"lights": v}), RUN, on_input("binary_sensor.s"), ctx("day"))
    assert [(c.action.targets, c.action.brightness) for c in eff.commands] == [(("light.a",), 30), (("light.b",), 60), (("light.c",), None)]


def test_period_without_lights_sends_nothing():
    v = {"day": {"dimmable": []}, "night": {"dimmable": ["light.a"]}}
    assert handle(auto(MINI_PL, {"lights": v}), RUN, on_input("binary_sensor.s"), ctx("day")).commands == ()


def test_levels_survive_a_pending_round_trip():
    p = Pending("act:light.a", Action("light_on", ("light.a",), levels={"night": {"light.a": 5}}), T0, None, "why")
    assert RunState.from_dict(RunState({}, {}, {"act:light.a": p}).to_dict()).pending["act:light.a"] == p


# --- around the brief's tests ------------------------------------------------------------------

def test_per_light_rows_carry_levels_and_every_light():
    v = {"day": {"regular": ["light.c"], "dimmable": []},
         "evening": {"dimmable": ["light.a", "light.b"], "levels": {"light.a": 30}}}
    a = build_rows(MINI_PL, {"lights": v}, HouseSettings())[1].action
    assert (a.targets, a.brightness, a.levels) == (
        ("light.c", "light.a", "light.b"), None, {"day": {"light.c": None}, "evening": {"light.a": 30, "light.b": 30}})


def test_light_off_targets_every_light():
    v = {"day": {"regular": ["light.c"]}, "night": {"dimmable": ["light.a"], "levels": {"light.a": 5}}}
    a = build_rows(MINI_PL, {"lights": v}, HouseSettings())[2].action
    assert (a.kind, a.targets, a.levels, a.after_s) == ("light_off", ("light.c", "light.a"), {}, 30)


def test_levels_left_out_of_stored_rows_when_empty():
    row = build_rows(MINI_PL, {"lights": {"night": {"dimmable": ["light.a"]}}}, HouseSettings())[1]
    assert "levels" not in row_to_dict(row)["action"]
    mixed = build_rows(MINI_PL, {"lights": {"night": {"dimmable": ["light.a"], "regular": ["light.b"]}}}, HouseSettings())[1]
    assert row_from_dict(row_to_dict(mixed)) == mixed


def test_for_period_groups_by_level_in_order():
    act = Action("light_on", ("light.a", "light.b", "light.c"), for_s=60,
                 levels={"night": {"light.a": 5, "light.b": 20, "light.c": 5}})
    assert [(x.targets, x.brightness, x.for_s, x.levels) for x in _for_period(act, "night")] == [
        (("light.a", "light.c"), 5, 60, {}), (("light.b",), 20, 60, {})]
    assert _for_period(act, "day") == ()
    assert _for_period(Action("light_on", ("light.a",), brightness={"day": 9}), "day") == (Action("light_on", ("light.a",), brightness=9),)


def test_level_filter_words():
    assert level(TABLE, {}, {}, "evening") == "30" and level(TABLE_MIXED, {}, {}, "evening") == "20–30"
    assert level(TABLE, {}, {}, "day") is None


def test_periods_filter_falls_back():
    assert periods(TABLE, {}, {}) == ["evening", "night"]
    assert periods({}, {}, {}, "evening,night") == ["evening", "night"]
    assert periods({"day": {"regular": ["light.c"]}}, {}, {}, "evening,night") == ["day"]


@pytest.mark.parametrize("value, err", [
    ({"night": {"dimmable": ["light.a"], "levels": {"light.a": 5}}}, None),
    ({"night": {"dimmable": ["light.a"], "levels": {"light.a": 0}}}, "From 1 to 100 %."),
    ({"night": {"dimmable": ["light.a"], "levels": {"light.a": 101}}}, "From 1 to 100 %."),
    ({"night": {"dimmable": ["light.a"], "levels": {"light.a": "x"}}}, "From 1 to 100 %."),
])
def test_levels_are_1_to_100(value, err):
    assert field_error("period_lights", value) == err


TABLE = {"day": {"regular": [], "dimmable": []},
         "evening": {"regular": [], "dimmable": ["light.a", "light.b"], "levels": {"light.a": 30, "light.b": 30}},
         "night": {"regular": [], "dimmable": ["light.a"], "levels": {"light.a": 5}}}
TABLE_MIXED = {"evening": {"dimmable": ["light.a", "light.b"], "levels": {"light.a": 30, "light.b": 20}}}
