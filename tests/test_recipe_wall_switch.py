"""The Wall switch recipe: its rows, its words and its steps."""

from dataclasses import replace

from custom_components.roomwise.blocks.button import Button
from custom_components.roomwise.blocks.steps import settings_for
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Trigger
from custom_components.roomwise.recipes import RECIPES, effective_form, new_from_recipe
from custom_components.roomwise.recipes.wall_switch import map as switch_map
from custom_components.roomwise.recipes.wall_switch import validate
from custom_components.roomwise.sentence import C, P, W

from .blocktest import T0, at, cmds, live, press_in, run, s

KITCHEN = ["light.kitchen_led", "light.kitchen_sink_led", "light.table_light", "light.ceiling_light"]
NOTHING = {"do": None, "targets": []}
STAIRCASE_SWITCH_FORM = {
    "devices": [{"device_id": "dev1", "topic": "zigbee2mqtt/Staircase Down Switch/action"}],
    "buttons": {
        "dev1|Top left": {"single": {"do": "off", "targets": KITCHEN}, "double": NOTHING},
        "dev1|Top right": {"single": NOTHING, "double": NOTHING},
        "dev1|Bottom left": {"single": {"do": "toggle", "targets": ["light.kitchen_led"]},
                             "double": {"do": "step", "light": "light.kitchen_led"}},
        "dev1|Bottom right": {"single": {"do": "toggle", "targets": ["light.staircase_led"]},
                              "double": {"do": "step", "light": "light.staircase_led"}},
    },
    "steps": None, "start_low": None, "lights": {},
}
NAMES = {
    "light.kitchen_led": "Kitchen LED", "light.kitchen_sink_led": "Kitchen Sink LED",
    "light.table_light": "Table Light", "light.ceiling_light": "Ceiling Light",
    "light.staircase_led": "Staircase LED", "dev1": "Staircase Down Switch",
    **{f"area:{e}": "Kitchen" for e in KITCHEN},
}
RECIPE = RECIPES["wall_switch"]


def _switch(form=STAIRCASE_SWITCH_FORM) -> Automation:
    """The recipe's rows as the automation runs them (the test runner reads `rows`)."""
    return Automation("staircase_switch", "Staircase switch", enabled=True, rows=RECIPE.build(form, HouseSettings()))


def test_line_as_drawn():
    assert RECIPES["wall_switch"].line(STAIRCASE_SWITCH_FORM, NAMES) == "*4 buttons* · Kitchen LED, Staircase LED, kitchen lights off"


def test_line_with_two_lights_names_them():
    form = {**STAIRCASE_SWITCH_FORM, "buttons": {"dev1|Top": {"single": {"do": "on", "targets": KITCHEN[:2]}}}}
    assert RECIPE.line(form, NAMES) == "*1 button* · Kitchen LED, Kitchen Sink LED on"


def test_line_with_lights_in_two_areas_names_them():
    names = {**NAMES, "area:light.ceiling_light": "Hallway"}
    assert RECIPE.line(STAIRCASE_SWITCH_FORM, names).endswith(
        "Staircase LED, Kitchen LED, Kitchen Sink LED, Table Light, Ceiling Light off")


def test_map_as_drawn():
    assert switch_map(STAIRCASE_SWITCH_FORM, NAMES) == [
        ("Top left", "Kitchen lights off"), ("Top right", "—"),
        ("Bottom left", "Kitchen LED · double: brightness"), ("Bottom right", "Staircase LED · double: brightness")]


def test_describe_and_tile():
    assert RECIPE.describe(STAIRCASE_SWITCH_FORM, NAMES) == [
        W("Each button of"), C("Staircase Down Switch", "sn"), W("→ toggle"), C("Kitchen LED", "lt"),
        C("Staircase LED", "lt"), W("· double click: brightness steps · top left: kitchen lights off")]
    assert RECIPE.tile() == [W("Each button of"), P("a switch"), W("→ toggle, on, off or brightness steps for"), P("lights")]


def test_describe_names_a_switch_by_its_topic():
    assert RECIPE.describe(STAIRCASE_SWITCH_FORM, {})[1] == C("Staircase Down Switch", "sn")


def test_one_lane_per_button_that_does_something():
    rows = RECIPE.build(STAIRCASE_SWITCH_FORM, HouseSettings())
    assert [r.id for r in rows] == ["switch.1.when", "switch.1.button", "switch.3.when", "switch.3.button",
                                    "switch.4.when", "switch.4.button"]
    when, block = rows[4], rows[5]
    assert when.triggers == (Trigger("button", device_id="dev1", topic="zigbee2mqtt/Staircase Down Switch/action",
                                     button="Bottom right"),)
    assert block.block == "button" and block.settings["button"] == "Bottom right"
    assert block.branches["single"][0].id == "switch.4.single"
    assert block.branches["single"][0].action == Action("toggle", ("light.staircase_led",))
    assert block.branches["double"][0].action == Action("step", ("light.staircase_led",))
    assert rows[1].branches["single"][0].action == Action("turn_off", tuple(KITCHEN))
    assert set(rows[1].branches) == {"single"}


def test_the_switchs_own_steps_ride_on_its_actions():
    form = {**STAIRCASE_SWITCH_FORM, "steps": [10, 60], "start_low": {"evening": True}}
    block = RECIPE.build(form, HouseSettings())[-1]
    assert block.branches["double"][0].action.params == {"steps": [10, 60], "start_low": {"evening": True}}
    assert block.branches["single"][0].action.params == {"steps": [10, 60], "start_low": {"evening": True}}


def test_a_press_runs_its_clicks_branch():
    r = run(_switch(), [press_in("Bottom right", "single", T0), press_in("Bottom right", "double", T0 + s(1)),
                        press_in("Top left", "single", T0 + s(2)), press_in("Top right", "single", T0 + s(3))])
    assert cmds(r) == [("toggle", ("light.staircase_led",), None), ("step", ("light.staircase_led",), None),
                       ("turn_off", tuple(KITCHEN), None)]
    assert not any(c.holds for c in r.commands)


def test_a_switch_known_only_by_its_topic_is_heard_by_topic():
    topic = "zigbee2mqtt/Staircase Down Switch/action"
    form = {**STAIRCASE_SWITCH_FORM, "devices": [{"device_id": None, "topic": topic}],
            "buttons": {f"{topic}|Bottom right": STAIRCASE_SWITCH_FORM["buttons"]["dev1|Bottom right"]}}
    feed = press_in("Bottom right", "single", T0, device_id=None)
    feed = replace(feed, inp=replace(feed.inp, data={**feed.inp.data, "topic": topic}))
    assert cmds(run(_switch(form), [feed])) == [("toggle", ("light.staircase_led",), None)]


def test_live_says_what_the_press_did():
    settings = RECIPE.build(STAIRCASE_SWITCH_FORM, HouseSettings())[-1].settings
    r = run(Button, [press_in("Bottom right", "single", at("00:31"))], settings=settings)
    assert live(r) == {"live": "Last press 00:31", "live_sub": "Bottom right, single → light.staircase_led"}


def test_effective_form_shows_the_house_steps():
    a = new_from_recipe("wall_switch", None, STAIRCASE_SWITCH_FORM, "Staircase switch")
    form = effective_form(a, HouseSettings())
    assert form["steps"] == [5, 25, 50, 75, 100] and form["start_low"] == {"evening": False, "night": True}


def test_validate_steps_two_to_six():
    assert validate({**STAIRCASE_SWITCH_FORM, "steps": [5]}) == {"steps": "2 to 6 steps."}
    assert validate({**STAIRCASE_SWITCH_FORM, "lights": {"light.kitchen_led": {"steps": [50, 10]}}}) == {
        "lights.light.kitchen_led.steps": "Each step brighter than the one before."}
    assert validate(STAIRCASE_SWITCH_FORM) == {}


def test_bad_or_empty_steps_fall_back_a_level():
    house = HouseSettings()
    assert settings_for("light.a", {"light.a": {"steps": []}}, {"steps": [10, 60]}, house)[0] == (10, 60)
    assert settings_for("light.a", {"light.a": {"steps": [5]}}, {}, house)[0] == house.steps


def test_line_says_a_light_once():
    """Final review (ledger 31–33): two buttons acting on the same light don't repeat it."""
    form = {**STAIRCASE_SWITCH_FORM, "buttons": {
        "dev1|Top": {"single": {"do": "on", "targets": ["light.staircase_led"]}},
        "dev1|Bottom": {"single": {"do": "on", "targets": ["light.staircase_led"]}}}}
    assert RECIPE.line(form, NAMES) == "*2 buttons* · Staircase LED on"
