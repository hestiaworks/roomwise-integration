"""Fix wave after the 0.3 whole-branch review: the engine and model findings."""

from __future__ import annotations

from custom_components.roomwise.blocks.base import Ctx
from custom_components.roomwise.engine import EngineInput, RunState, _for_period, handle
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Row, Trigger, row_from_dict, row_to_dict
from custom_components.roomwise.recipes.compile import build_rows

from .blocktest import T0, on
from .test_light_levels import MINI_PL


def test_recipes_1_hand_written_brightness_map_without_the_period_still_lights():
    # A 0.2 own-steps row: brightness for evening and night only. By day it was `light_on`, no brightness.
    act = Action("light_on", ("light.a",), brightness={"evening": 30, "night": 10})
    assert _for_period(act, "day") == (Action("light_on", ("light.a",), brightness=None),)
    assert _for_period(act, "evening")[0].brightness == 30


def test_recipes_1_row_edited_without_its_period_gate_still_lights_by_day():
    a = Automation("own", "Own", enabled=True)
    rows = (
        Row("w", "when", triggers=(Trigger("state", "binary_sensor.s", to="on"),)),
        Row("t", "then", action=Action("light_on", ("light.a",), brightness={"evening": 30, "night": 10})),
    )
    eff = handle(a, rows, RunState.empty(), EngineInput("state", "binary_sensor.s", None, on(T0)), Ctx(T0, "day", {}, HouseSettings(), {}))
    assert [(c.action.kind, c.action.targets, c.action.brightness) for c in eff.commands] == [("light_on", ("light.a",), None)]


def test_recipes_1_value_from_a_lights_by_time_of_day_input_still_sends_nothing_in_an_unlisted_period():
    v = {"evening": {"dimmable": ["light.a"], "levels": {"light.a": 30}}}
    rows = build_rows(MINI_PL, {"lights": v}, HouseSettings())
    act = rows[1].action
    assert _for_period(act, "day") == ()
    assert _for_period(act, "evening")[0].brightness == 30


def test_recipes_1_the_marker_stays_out_of_stored_rows():
    v = {"evening": {"dimmable": ["light.a"], "levels": {"light.a": 30}}}
    row = build_rows(MINI_PL, {"lights": v}, HouseSettings())[1]
    assert "by_time" not in row_to_dict(row)["action"] and row_to_dict(row_from_dict(row_to_dict(row))) == row_to_dict(row)
