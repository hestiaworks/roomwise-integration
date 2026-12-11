"""Importing the old motion-light blueprint automations (made-up ids, scrubbed names)."""

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import Imported, import_all, motion_light_form
from custom_components.roomwise.model import Replaced
from custom_components.roomwise.periods import Start
from custom_components.roomwise.recipes import RECIPES

BLUEPRINT = "someone/motion_time_based_lights.yaml"

ENTRYWAY_INPUTS = {
    "motion_entities": ["binary_sensor.entryway_motion_sensor_presence"],
    "distance_sensors": ["sensor.entryway_motion_sensor_distance"],
    "occupancy_max_distance": 0,
    "occupied_delay": 0,
    "clear_delay": 15,
    "manual_off_enabled": False,
    "manual_off_reset_delay": 60,
    "day_schedule": {"active_choice": "Sunrise", "Fixed time": "07:00:00", "Sunrise": 0, "Sunset": 0},
    "evening_schedule": {"active_choice": "Sunset", "Fixed time": "18:00:00", "Sunrise": 0, "Sunset": 130},
    "night_schedule": {"active_choice": "Fixed time", "Fixed time": "23:00:00", "Sunrise": 0, "Sunset": 0},
    "day_regular_target": {"entity_id": "light.entryway_door_switch_left"},
    "night_dimmable_target": {"entity_id": ["light.entryway_led"]},
    "day_brightness_pct": 100,          # no dimmable light by day: not an override
    "evening_brightness_pct": 30,
    "night_brightness_pct": 10,
}

STAIRCASE_DOWN_INPUTS = {
    "motion_entities": ["binary_sensor.staircase_down_motion_presence"],
    "distance_sensors": ["sensor.staircase_down_motion_distance"],
    "occupancy_max_distance": 260,
    "distance_ranges": [{"name": "Stairs Step", "from": 100, "to": 200,
                         "evening_dimmable": ["light.staircase_led"], "day_regular": [], "day_dimmable": []}],
    "evening_dimmable_target": {"entity_id": ["light.staircase_led"]},
}

TOILET_LIGHT_CONFIG = {
    "id": "1000000000001",
    "alias": "Toilet Light",
    "mode": "single",
    "use_blueprint": {"path": BLUEPRINT, "input": {
        "motion_entities": ["binary_sensor.toilet_presence_sensor_presence"],
        "evening_dimmable_target": {"entity_id": ["light.toilet_led"]},
        "night_dimmable_target": {"device_id": ["dev_toilet_led"]},
    }},
}

AREAS = {"light.toilet_led": "toilet", "light.pantry_light": "pantry"}


def AREA_OF(lights):
    found = [AREAS[x] for x in lights if x in AREAS]
    return max(set(found), key=found.count) if found else None


def EXPAND(target):
    out = []
    for key in ("entity_id", "device_id"):
        v = target.get(key) or []
        for x in [v] if isinstance(v, str) else v:
            out.append({"dev_toilet_led": "light.toilet_led"}.get(x, x))
    return out


def test_import_entryway_light_parity():     # the house's Entryway Light inputs, ids made up
    form, over = motion_light_form(ENTRYWAY_INPUTS, HouseSettings())
    assert form["sensors"] == ["binary_sensor.entryway_motion_sensor_presence"]
    assert form["lights"]["day"] == {"regular": ["light.entryway_door_switch_left"], "dimmable": []}
    assert form["lights"]["night"] == {"regular": [], "dimmable": ["light.entryway_led"]}
    assert form["distance_sensors"] == ["sensor.entryway_motion_sensor_distance"] and form["max_distance_m"] is None
    assert over == {"off_after_s": 15, "pause": False, "evening": Start("sunset", offset_min=130).to_dict()}
    # on_after_s 0, evening 30 %, night 10 % equal the house defaults: not overrides


def test_import_staircase_down_light_ranges():
    form, _ = motion_light_form(STAIRCASE_DOWN_INPUTS, HouseSettings())
    assert form["ranges"] == [{"name": "Stairs Step", "from_m": 1.0, "to_m": 2.0, "lights": {"evening": {"regular": [], "dimmable": ["light.staircase_led"]}, "day": {"regular": [], "dimmable": []}}}]
    assert form["max_distance_m"] == 2.6


def test_import_differing_values_become_overrides():
    inputs = {**ENTRYWAY_INPUTS, "occupied_delay": 2, "manual_off_enabled": True, "manual_off_reset_delay": 90,
              "night_brightness_pct": 5, "evening_dimmable_target": {"entity_id": "light.entryway_led"}}
    _, over = motion_light_form(inputs, HouseSettings())
    assert over == {"on_after_s": 2, "off_after_s": 15, "pause_s": 90, "brightness": {"night": 5},
                    "evening": Start("sunset", offset_min=130).to_dict()}


def test_import_pause_lights():
    form, _ = motion_light_form(ENTRYWAY_INPUTS, HouseSettings())
    assert form["pause_lights"] is None                                   # none chosen: its own lights
    form, _ = motion_light_form({**ENTRYWAY_INPUTS, "manual_off_entities": ["light.entryway_led"]}, HouseSettings())
    assert form["pause_lights"] == ["light.entryway_led"]


def test_imported_form_builds_a_lane_for_every_sensor():
    form, _ = motion_light_form(ENTRYWAY_INPUTS, HouseSettings())
    when, _ = RECIPES["motion_light"].build(form, HouseSettings())
    assert [t.entity for t in when.triggers] == ["binary_sensor.entryway_motion_sensor_presence",
                                                 "sensor.entryway_motion_sensor_distance"]


def test_imported_automation_is_off_and_replaces_its_old_one():
    (imp,) = import_all([TOILET_LIGHT_CONFIG], {"1000000000001": "automation.toilet_light"}, AREA_OF, EXPAND, HouseSettings(), {}, {})
    assert imp.automation.enabled is False
    assert imp.automation.replaces == (Replaced("automation", "automation.toilet_light", "Toilet Light"),)
    assert imp.automation.name == "Toilet light" and imp.automation.area_id == "toilet" and imp.seed == {}


def test_import_all_expands_targets_and_links_the_recipe():
    (imp,) = import_all([TOILET_LIGHT_CONFIG], {"1000000000001": "automation.toilet_light"}, AREA_OF, EXPAND, HouseSettings(), {}, {})
    assert isinstance(imp, Imported)
    assert (imp.ha_id, imp.entity_id, imp.alias, imp.ignored_inputs) == ("1000000000001", "automation.toilet_light", "Toilet Light", ())
    assert imp.automation.recipe.id == "motion_light"
    assert imp.automation.recipe.form["lights"]["night"] == {"regular": [], "dimmable": ["light.toilet_led"]}
    assert imp.automation.overrides == BLUEPRINT_DEFAULT_OVERRIDES


# The blueprint's own defaults (what HA runs when an input is left out) that differ from the house.
BLUEPRINT_DEFAULT_OVERRIDES = {
    "on_after_s": 1, "pause": False, "pause_s": 300, "brightness": {"night": 5},
    "day": Start("fixed", "07:00").to_dict(), "evening": Start("fixed", "18:00").to_dict(),
}


def test_omitted_inputs_take_the_blueprint_defaults():
    inputs = {"motion_entities": ["binary_sensor.pantry_motion"],
              "day_dimmable_target": {"entity_id": ["light.pantry_led"]},
              "night_dimmable_target": {"entity_id": ["light.pantry_led"]}}
    _, over = motion_light_form(inputs, HouseSettings())
    assert over == {**BLUEPRINT_DEFAULT_OVERRIDES, "brightness": {"day": 100, "night": 5}}
    # clear_delay 60, night 23:00, evening 30 % equal the house; no max distance


def test_import_all_leaves_unrecognised_and_unknown_alone():
    raw = {"id": "1000000000002", "alias": "Something Else", "triggers": [], "actions": []}
    other = {"id": "1000000000003", "alias": "Other", "use_blueprint": {"path": "x/other.yaml", "input": {}}}
    no_entity = {**TOILET_LIGHT_CONFIG, "id": "1000000000004"}
    got = import_all([raw, other, no_entity], {"1000000000002": "automation.something_else",
                                               "1000000000003": "automation.other"}, AREA_OF, EXPAND, HouseSettings(), {}, {})
    assert got == []


def test_import_all_lists_ignored_inputs_and_keeps_names_unique():
    second = {**TOILET_LIGHT_CONFIG, "id": "1000000000005", "use_blueprint": {
        "path": BLUEPRINT, "input": {**TOILET_LIGHT_CONFIG["use_blueprint"]["input"], "grid_sensor": "sensor.x"}}}
    a, b = import_all([TOILET_LIGHT_CONFIG, second],
                      {"1000000000001": "automation.toilet_light", "1000000000005": "automation.toilet_light_2"},
                      AREA_OF, EXPAND, HouseSettings(), {}, {})
    assert a.ignored_inputs == () and b.ignored_inputs == ("grid_sensor",)
    assert a.automation.id != b.automation.id


def test_name_in_sentence_case_keeps_acronyms():
    cfg = {**TOILET_LIGHT_CONFIG, "alias": "Toilet LED Light"}
    (imp,) = import_all([cfg], {"1000000000001": "automation.toilet_light"}, AREA_OF, EXPAND, HouseSettings(), {}, {})
    assert imp.automation.name == "Toilet LED light"
