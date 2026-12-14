"""A recipe edit reaching its automations; "Make it a setting" (`recipes/apply.py`)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.roomwise.engine import RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation, RecipeLink, Row, Trigger
from custom_components.roomwise.recipes.apply import (
    apply_change,
    blocked,
    confirm_button,
    confirm_text,
    make_setting,
    plan_change,
    set_row_value,
    upgrade_form,
)
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import Input, dump, parse

STAIRS_TEXT = """\
recipe: stairs
name: Staircase
version: 1
sections:
  sensors: {title: Sensors}
inputs:
  bottom:   {type: motion sensor, label: Bottom of the stairs, section: sensors}
  top:      {type: motion sensor, label: Top of the stairs, section: sensors}
  window_s: {type: seconds, default: 30, label: The other sensor within, section: sensors}
  lights:   {type: lights, default: [], label: Lights, section: sensors}
  down:     {type: lights, default: [], label: Going down, optional: true, section: sensors}
steps:
  - id: stairs.when
    when:
      - {sensor: $bottom, to: "on", from: "off"}
      - {sensor: $top, to: "on", from: "off"}
  - {id: stairs.then, then: {light_on: $lights}, holds: true}
  - id: stairs.direction
    block: direction
    with: {a: $bottom, b: $top, window_s: $window_s}
    branches:
      down:
        - {id: stairs.down, then: {light_on: $down, for: 180}, holds: true, only_if: $down}
"""


def _file(text: str):
    r, problems = parse(text, "stairs")
    assert r is not None, problems
    return r


STAIRS_V1 = _file(STAIRS_TEXT)
STAIRS_V2_WITH_TOP_MAX = _file(STAIRS_TEXT.replace("version: 1", "version: 2").replace(
    "  lights:", "  top_max_m: {type: metres, default: 1.5, label: Top sensor counts within, section: sensors}\n  lights:")
    .replace('{sensor: $top, to: "on", from: "off"}', '{sensor: $top, to: "on", from: "off", within: $top_max_m}'))
WITHOUT_DOWN = _file(STAIRS_TEXT.replace("""    branches:
      down:
        - {id: stairs.down, then: {light_on: $down, for: 180}, holds: true, only_if: $down}
""", ""))
V1_WINDOW_SECONDS = STAIRS_V1
V2_WINDOW_TEXT = _file(STAIRS_TEXT.replace("window_s: {type: seconds, default: 30,", 'window_s: {type: text, default: "30",'))

FORM = {"bottom": "binary_sensor.bottom", "top": "binary_sensor.top", "window_s": 45, "lights": ["light.stairs"],
        "down": ["light.below"]}
STAIRS_AUTO = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("stairs", 1, FORM))
AUTO_WITH_WINDOW_45 = STAIRS_AUTO
NAMES = {"staircase": "Staircase"}

RECOVERY_TEXT = """\
recipe: recovery
name: Power-cycle recovery
inputs:
  plug: {type: plug}
steps:
  - {id: recovery.when, when: [{entity: $plug}]}
  - {id: recovery.block, block: power_cycle, with: {plug_switch: $plug}}
"""
RECOVERY_V1 = _file(RECOVERY_TEXT.replace("recipe: recovery", "recipe: stairs"))
RECOVERY_WITHOUT_BLOCK = _file(RECOVERY_TEXT.replace("recipe: recovery", "recipe: stairs").replace(
    "  - {id: recovery.block, block: power_cycle, with: {plug_switch: $plug}}\n",
    "  - {id: recovery.then, then: {turn_on: $plug}}\n"))
BOILER = Automation("boiler", "Boiler plug", enabled=True, recipe=RecipeLink("stairs", 1, {"plug": "switch.plug"}))


def test_new_input_starts_at_default_and_keeps_the_rest():
    a2 = apply_change(STAIRS_V1, STAIRS_V2_WITH_TOP_MAX, STAIRS_AUTO)
    assert a2.recipe.form["top_max_m"] == 1.5 and a2.recipe.form["window_s"] == STAIRS_AUTO.recipe.form["window_s"]
    assert a2.recipe.version == 2 and a2.recipe.id == "stairs"


def test_removed_input_goes():
    v2 = _file(STAIRS_TEXT.replace("  down:     {type: lights, default: [], label: Going down, optional: true, section: sensors}\n", "")
               .replace("        - {id: stairs.down, then: {light_on: $down, for: 180}, holds: true, only_if: $down}\n",
                        "        - {id: stairs.down, then: {light_on: $lights, for: 180}, holds: true}\n"))
    assert "down" not in apply_change(STAIRS_V1, v2, STAIRS_AUTO).recipe.form


def test_confirm_words_as_drawn():
    ch = plan_change(STAIRS_V1, STAIRS_V2_WITH_TOP_MAX, {"staircase": STAIRS_AUTO}, HouseSettings())
    assert confirm_text("Staircase", ch, STAIRS_V2_WITH_TOP_MAX, NAMES) == (
        "Save Staircase? 1 automation uses it: Staircase. It gets the new setting at its default, 1.5 m, "
        "and keeps everything you set before.")
    assert confirm_button(ch) == "Save and update 1 automation"


def test_confirm_words_for_three():
    autos = {aid: replace(STAIRS_AUTO, id=aid, name=name) for aid, name in (("a", "A"), ("b", "B"), ("c", "C"))}
    ch = plan_change(STAIRS_V1, STAIRS_V2_WITH_TOP_MAX, autos, HouseSettings())
    assert confirm_text("Staircase", ch, STAIRS_V2_WITH_TOP_MAX, {k: a.name for k, a in autos.items()}) == (
        "Save Staircase? 3 automations use it: A, B and C. They get the new setting at its default, 1.5 m, "
        "and keep everything you set before.")
    assert confirm_button(ch) == "Save and update 3 automations"


def test_kind_change_resets_value():
    a2 = apply_change(V1_WINDOW_SECONDS, V2_WINDOW_TEXT, AUTO_WITH_WINDOW_45)
    assert a2.recipe.form["window_s"] == "30"
    ch = plan_change(V1_WINDOW_SECONDS, V2_WINDOW_TEXT, {"staircase": AUTO_WITH_WINDOW_45}, HouseSettings())
    assert ch.reset == ("window_s",)
    assert confirm_text("Staircase", ch, V2_WINDOW_TEXT, NAMES).endswith(
        "It keeps everything you set before. · The other sensor within goes back to 30: the old value doesn’t fit.")


def test_value_that_no_longer_fits_resets():
    v2 = _file(STAIRS_TEXT.replace("default: 30, label:", "default: 90, least: 60, label:"))
    assert apply_change(STAIRS_V1, v2, STAIRS_AUTO).recipe.form["window_s"] == 90  # 45 is below the least


def test_dropped_rows_are_named():
    ch = plan_change(STAIRS_V1, WITHOUT_DOWN, {"staircase": STAIRS_AUTO}, HouseSettings())
    assert ch.dropped_rows == ("stairs.down",) and ch.automations == ("staircase",)


def test_make_setting_replaces_literal_with_blank():
    v1 = _file(STAIRS_TEXT.replace('{sensor: $top, to: "on", from: "off"}', '{sensor: $top, to: "on", from: "off", within: 1.5, distance: sensor.top_m}'))
    r = make_setting(v1, "stairs.when", "triggers/1/within_m", 1.5,
                     Input("top_max_m", "metres", 1.5, "Top sensor counts within",
                           "Farther is someone walking past upstairs, not going down.", "sensors"))
    assert r.steps[0]["when"][1]["within"] == "$top_max_m" and r.inputs[-1].key == "top_max_m"
    again, problems = parse(r.text, "stairs")
    assert again is not None and again.steps == r.steps and again.inputs == r.inputs, problems


def test_make_setting_adds_the_option_the_popover_offers():
    with_distance = _file(STAIRS_TEXT.replace('{sensor: $top, to: "on", from: "off"}', '{sensor: $top, to: "on", from: "off", distance: sensor.top_m}'))
    r = make_setting(with_distance, "stairs.when", "triggers/1/within_m", 1.5,
                     Input("top_max_m", "metres", None, "Top sensor counts within", "", "sensors"))
    assert r.steps[0]["when"][1]["within"] == "$top_max_m" and r.inputs[-1].default == 1.5


def test_make_setting_in_a_branch_and_an_action():
    r = make_setting(STAIRS_V1, "stairs.down", "action/for_s", 180, Input("down_for_s", "seconds", None, "On for"))
    assert r.steps[2]["branches"]["down"][0]["then"]["for"] == "$down_for_s"
    assert STAIRS_V1.steps[2]["branches"]["down"][0]["then"]["for"] == 180  # the old file is left as it was


def test_make_setting_refuses_a_taken_key():
    with pytest.raises(ValueError, match="already a setting"):
        make_setting(STAIRS_V1, "stairs.when", "triggers/1/within_m", 1, Input("lights", "metres"))


def test_set_row_value_for_an_own_copy():
    rows = build_rows(STAIRS_V1, FORM, HouseSettings())
    out = set_row_value(rows, "stairs.when", "triggers/1/within_m", 1.5)
    assert out[0].triggers[1] == Trigger("state", entity="binary_sensor.top", to="on", from_="off", within_m=1.5)
    assert out[1:] == rows[1:]


def test_save_refused_mid_power_cycle():
    ch = plan_change(RECOVERY_V1, RECOVERY_WITHOUT_BLOCK, {"boiler": BOILER}, HouseSettings())
    runs = {"boiler": RunState({"recovery.block": {"in_progress": True}}, {}, {})}
    assert blocked(ch, runs, {"boiler": "Boiler plug"}).startswith("Boiler plug is in the middle")
    assert blocked(ch, {"boiler": RunState({"recovery.block": {"in_progress": False}}, {}, {})}) is None
    assert blocked(plan_change(RECOVERY_V1, RECOVERY_V1, {"boiler": BOILER}, HouseSettings()), runs) is None


def test_own_steps_automations_are_left_alone():
    own = Automation("own", "Own", rows=(Row("w", "when"),))
    assert apply_change(STAIRS_V1, STAIRS_V2_WITH_TOP_MAX, own) is own
    assert plan_change(STAIRS_V1, STAIRS_V2_WITH_TOP_MAX, {"own": own}, HouseSettings()).automations == ()


# --- 0.3: `upgrade:` — a staircase's light list becomes lights by time of day ------------------

STAIRS_V2_TEXT = """\
recipe: stairs
name: Staircase
version: 2
inputs:
  s:           {type: motion sensor, label: Sensor}
  lights:      {type: lights, default: [], label: Lights}
  evening_pct: {type: percent, default: house.brightness.evening, label: Evening · night, pair: night_pct}
  night_pct:   {type: percent, default: house.brightness.night}
  off_s:       {type: seconds, default: 10, label: Off after}
steps:
  - {id: stairs.when, when: [{sensor: $s, to: "on"}]}
  - {id: stairs.if, if: {period: [evening, night]}}
  - {id: stairs.then, then: {light_on: $lights, brightness: {evening: $evening_pct, night: $night_pct}}}
"""
STAIRS_V3_TEXT = """\
recipe: stairs
name: Staircase
version: 3
inputs:
  s:      {type: motion sensor, label: Sensor}
  lights: {type: lights by time of day, per_light: true, default: {}, label: Lights}
  off_s:  {type: seconds, default: 10, label: Off after}
steps:
  - {id: stairs.when, when: [{sensor: $s, to: "on"}]}
  - {id: stairs.if, if: {period: "$lights|periods:evening,night"}}
  - {id: stairs.then, then: {light_on: $lights}}
upgrade:
  2: {lights: "$lights|by_period:evening=evening_pct,night=night_pct"}
"""
STAIRS_V2 = _file(STAIRS_V2_TEXT)
STAIRS_V3 = _file(STAIRS_V3_TEXT)
STAIRS_V3_EDITED = _file(STAIRS_V3_TEXT.replace("default: 10, label: Off after", "default: 20, label: Off after"))
STAIRS_AUTO_V2 = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("stairs", 2, {
    "s": "binary_sensor.s", "lights": ["light.s"], "evening_pct": None, "night_pct": 5, "off_s": 10}))
LIT = {"day": {"regular": ["light.c"], "dimmable": []}, "night": {"dimmable": ["light.s"], "levels": {"light.s": 7}}}
STAIRS_AUTO_V3 = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("stairs", 3, {
    "s": "binary_sensor.s", "lights": LIT, "off_s": 10}))


def test_by_period_and_periods_value_filters():
    v = upgrade_form(STAIRS_V2, STAIRS_V3, {"lights": ["light.s"], "evening_pct": None, "night_pct": 5}, 2)["lights"]
    assert v == {"day": {"regular": [], "dimmable": []}, "evening": {"regular": [], "dimmable": ["light.s"]},
                 "night": {"regular": [], "dimmable": ["light.s"], "levels": {"light.s": 5}}}


def test_upgrade_runs_only_for_older_links():
    assert "evening_pct" not in apply_change(STAIRS_V2, STAIRS_V3, STAIRS_AUTO_V2).recipe.form
    assert apply_change(STAIRS_V3, STAIRS_V3_EDITED, STAIRS_AUTO_V3).recipe.form["lights"] == STAIRS_AUTO_V3.recipe.form["lights"]


def test_upgraded_rows_are_the_old_rows():
    house = HouseSettings()
    after = apply_change(STAIRS_V2, STAIRS_V3, STAIRS_AUTO_V2)
    assert after.recipe.version == 3
    assert build_rows(STAIRS_V3, after.recipe.form, house) == build_rows(STAIRS_V2, STAIRS_AUTO_V2.recipe.form, house)


def test_an_upgraded_setting_is_not_a_reset():
    change = plan_change(STAIRS_V2, STAIRS_V3, {"staircase": STAIRS_AUTO_V2}, HouseSettings())
    assert change.reset == () and change.removed == ("evening_pct", "night_pct")


def test_upgrade_names_settings_and_filters_it_has():
    bad = STAIRS_V3_TEXT.replace('{lights: "$lights|by_period:', '{light: "$lights|by_perod:')
    r, problems = parse(bad, "stairs")
    assert r is None and [p.text for p in problems] == [
        "There’s no setting “light”. Did you mean lights?", "There’s no value filter “by_perod”. Did you mean by_period?"]
    r, problems = parse(STAIRS_V3_TEXT.replace("  2: {", "  3: {"), "stairs")
    assert r is None and problems[0].text == "upgrade: names an older version, 1 to 2."


def test_upgrade_writes_back():
    again, _ = parse(dump(STAIRS_V3), "stairs")
    assert again.upgrade == STAIRS_V3.upgrade == {2: {"lights": "$lights|by_period:evening=evening_pct,night=night_pct"}}
    assert next(i for i in again.inputs if i.key == "lights").per_light


def test_make_setting_on_a_rise_window_is_not_a_distance_limit():
    """A rise trigger's `within` is a time window: making it a setting needs no distance sensor."""
    rise = _file(STAIRS_TEXT.replace('{sensor: $top, to: "on", from: "off"}', '{rise: sensor.humidity_x, by: 8, within: 600}'))
    r = make_setting(rise, "stairs.when", "triggers/1/within_s", 600,
                     Input("rise_within_s", "seconds", 600, "Within", "", "sensors"))
    assert r.steps[0]["when"][1]["within"] == "$rise_within_s"
