"""Recipes framework and the Motion light recipe."""

from custom_components.roomwise.house import HouseSettings
from dataclasses import replace

from custom_components.roomwise.model import Automation, Row, Trigger, automation_from_dict, automation_to_dict
from custom_components.roomwise.recipes import (
    RECIPES, Field, RecipeDef, edit_steps, effective_form, new_from_recipe, recipe_note, rows_of,
)

NAMES = {
    "binary_sensor.toilet_presence_sensor_presence": "Toilet Presence",
    "binary_sensor.pantry_motion": "Pantry Motion",
    "light.toilet_led": "Toilet LED",
    "light.pantry_light": "Pantry Light",
}

_NONE = {"regular": [], "dimmable": []}
EVENING_NIGHT_TOILET_LED = {
    "day": _NONE,
    "evening": {"regular": [], "dimmable": ["light.toilet_led"]},
    "night": {"regular": [], "dimmable": ["light.toilet_led"]},
}
ALL_PERIODS_REGULAR_PANTRY = {p: {"regular": ["light.pantry_light"], "dimmable": []} for p in ("day", "evening", "night")}

TOILET_LIGHT = new_from_recipe("motion_light", "toilet", {
    "sensors": ["binary_sensor.toilet_presence_sensor_presence"], "lights": EVENING_NIGHT_TOILET_LED}, "Toilet light")
HALLWAY_LIGHT = new_from_recipe("motion_light", "hallway", {
    "sensors": ["binary_sensor.hallway_motion_sensor_presence"],
    "lights": {p: {"regular": [], "dimmable": ["light.hallway_led"]} for p in ("day", "evening", "night")}},
    "Hallway light")


def test_motion_light_line_as_drawn():
    a = new_from_recipe("motion_light", "toilet", {"sensors": ["binary_sensor.toilet_presence_sensor_presence"], "lights": EVENING_NIGHT_TOILET_LED}, "Toilet light")
    assert RECIPES["motion_light"].line(a.recipe.form, NAMES) == "Someone seen → Toilet LED by time of day · off after *60 s* empty"
    pantry = {"sensors": ["binary_sensor.pantry_motion"], "lights": ALL_PERIODS_REGULAR_PANTRY, "off_after_s": 20}
    assert RECIPES["motion_light"].line(pantry, NAMES) == "Someone seen → Pantry Light on · off after *20 s* empty"


def test_tile_as_drawn():
    assert [p.text for p in RECIPES["motion_light"].tile()] == ["While", "a sensor", "sees someone →", "lights", "by time of day · off after nobody for", "60 s"]


def test_describe_fills_the_tile():
    parts = RECIPES["motion_light"].describe(TOILET_LIGHT.recipe.form, NAMES)
    assert [(p.text, p.cls) for p in parts] == [
        ("While", "w"), ("Toilet Presence", "chip sn"), ("sees someone →", "w"), ("Toilet LED", "chip lt"),
        ("by time of day · off after nobody for", "w"), ("60 s", "chip num")]


def test_template_row_ids_stable():
    assert [r.id for r in rows_of(TOILET_LIGHT, HouseSettings())] == ["motion.when", "motion.presence"]


def test_build_every_sensor_and_distance_sensor_is_a_lane_trigger():
    form = {"sensors": ["binary_sensor.a", "binary_sensor.b"], "lights": EVENING_NIGHT_TOILET_LED,
            "distance_sensors": ["sensor.a_distance"], "max_distance_m": 2.5}
    when, block = RECIPES["motion_light"].build(form, HouseSettings())
    assert when.triggers == (Trigger("state", entity="binary_sensor.a", to="on"),
                             Trigger("state", entity="binary_sensor.b", to="on"),
                             Trigger("state", entity="sensor.a_distance"))
    assert block.kind == "block" and block.block == "presence_light"
    assert block.settings["sensors"] == ["binary_sensor.a", "binary_sensor.b"]
    assert block.settings["distance_sensors"] == ["sensor.a_distance"] and block.settings["max_distance_m"] == 2.5


def test_build_leaves_same_as_settings_values_to_the_house():
    (_, block) = rows_of(TOILET_LIGHT, HouseSettings())
    assert not {"on_after_s", "off_after_s", "brightness"} & set(block.settings)
    assert block.settings["pause_lights"] is None          # the automation's own lights
    own = new_from_recipe("motion_light", "toilet", {**TOILET_LIGHT.recipe.form, "off_after_s": 20}, "Toilet light")
    assert rows_of(own, HouseSettings())[1].settings["off_after_s"] == 20


def test_new_from_recipe():
    assert TOILET_LIGHT.id == "toilet_light" and TOILET_LIGHT.name == "Toilet light"
    assert TOILET_LIGHT.area_id == "toilet" and TOILET_LIGHT.enabled is False and TOILET_LIGHT.rows == ()
    assert TOILET_LIGHT.recipe.id == "motion_light" and TOILET_LIGHT.recipe.version == RECIPES["motion_light"].version
    form = TOILET_LIGHT.recipe.form
    assert form["distance_sensors"] == [] and form["max_distance_m"] is None and form["off_after_s"] is None


def test_recipe_linked_automation_stores_no_rows_and_rebuilds_them():
    d = automation_to_dict(TOILET_LIGHT)
    assert "rows" not in d
    assert rows_of(automation_from_dict(d), HouseSettings()) == rows_of(TOILET_LIGHT, HouseSettings())


def test_rows_of_custom_automation_is_its_rows():
    a = Automation("x", "X", rows=(Row("w", "when"),))
    assert rows_of(a, HouseSettings()) == a.rows


def test_edit_steps_makes_own_copy_only():
    a2 = edit_steps(TOILET_LIGHT, HouseSettings())
    assert a2.recipe is None and a2.made_from == "motion_light" and a2.rows == rows_of(TOILET_LIGHT, HouseSettings())
    assert TOILET_LIGHT.recipe is not None and HALLWAY_LIGHT.recipe is not None      # others untouched
    assert (a2.id, a2.name, a2.area_id, a2.overrides) == (TOILET_LIGHT.id, TOILET_LIGHT.name, TOILET_LIGHT.area_id, TOILET_LIGHT.overrides)
    assert edit_steps(a2, HouseSettings()) == a2


def test_recipe_note():
    assert recipe_note("motion_light") == (
        "Made from the Motion light recipe. Change a step and this becomes your own copy; "
        "the recipe and other automations made from it don’t change.")


def test_fields_and_house_keys():
    r = RECIPES["motion_light"]
    assert isinstance(r, RecipeDef) and r.id == "motion_light" and r.name == "Motion light"
    by_key = {f.key: f for f in r.fields}
    assert all(isinstance(f, Field) for f in r.fields)
    assert by_key["off_after_s"].house_key == "off_after_s" and by_key["off_after_s"].default is None
    assert by_key["sensors"].house_key is None


def test_effective_form_shows_overrides_and_the_house():
    imported = replace(TOILET_LIGHT, overrides={"off_after_s": 15})
    assert RECIPES["motion_light"].line(effective_form(imported, HouseSettings()), NAMES) == (
        "Someone seen → Toilet LED by time of day · off after *15 s* empty")
    house = HouseSettings(off_after_s=90, on_after_s=2)
    form = effective_form(TOILET_LIGHT, house)
    assert (form["off_after_s"], form["on_after_s"]) == (90, 2)
    assert form["brightness"] == {"day": 70, "evening": 30, "night": 10}
    assert TOILET_LIGHT.recipe.form["off_after_s"] is None                 # the stored form is untouched
    own = new_from_recipe("motion_light", "toilet", {**TOILET_LIGHT.recipe.form, "off_after_s": 20}, "Toilet light")
    assert effective_form(own, house)["off_after_s"] == 20                 # its own form value wins
    assert effective_form(Automation("x", "X"), house) == {}
