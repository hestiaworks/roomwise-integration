"""Fix wave after the 0.3 whole-branch review: the card's steppers."""

from __future__ import annotations

import json
from pathlib import Path

from custom_components.roomwise import view
from custom_components.roomwise.model import automation_from_dict

STORE_0_2 = Path(__file__).parent / "fixtures" / "store_0_2" / "roomwise.json"


def test_recipes_3_a_version_2_staircase_keeps_0_2s_card_steppers():
    d = json.loads(STORE_0_2.read_text())["data"]["automations"]["fixture_stairs"]
    a = automation_from_dict(d)
    form = dict(a.recipe.form) | {"evening_pct": 30, "night_pct": 10, "down_night_pct": 40}
    assert isinstance(form["lights"], list)
    fields = [(q["field"], q["val"]) for q in view.quick(a, form, {})]
    assert fields[:2] == [("evening_pct", "30"), ("night_pct", "10")]
    assert fields[-1][0] == "window_s"
    if form.get("down_lights"):
        assert ("down_night_pct", "40") in fields


def test_recipes_5_a_staircase_with_day_lights_gets_a_day_stepper():
    from custom_components.roomwise.house import HouseSettings
    from custom_components.roomwise.model import Automation, RecipeLink

    lights = {"day": {"dimmable": ["light.s"], "levels": {"light.s": 20}},
              "evening": {"dimmable": ["light.s"], "levels": {"light.s": 30}},
              "night": {"dimmable": ["light.s"], "levels": {"light.s": 5}}}
    a = Automation("s", "Stairs", enabled=True, recipe=RecipeLink("staircase", 3, {}))
    got = [(q["field"], q["label"], q["val"]) for q in view.quick(a, {"lights": lights, "down_lights": {}, "window_s": 30}, {}, HouseSettings())]
    assert got[:3] == [("lights.day", "Stairs day", "20"), ("lights.evening", "evening", "30"), ("lights.night", "night", "5")]
