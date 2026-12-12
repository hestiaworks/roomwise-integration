"""The compiler: recipe files and forms into 0.1's rows."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.roomwise import recipes
from custom_components.roomwise.house import HouseSettings, resolve
from custom_components.roomwise.model import Action, Row, row_to_dict
from custom_components.roomwise.recipes import RECIPES, LIBRARY, Field, load_library, use
from custom_components.roomwise.recipes.compile import blanks, build_rows, fields_of, template_rows, to_def
from custom_components.roomwise.recipes.fileformat import parse

GOLDEN = json.loads((Path(__file__).parent / "golden" / "recipes_0_1.json").read_text())


def recipe(text: str, rid: str):
    r, probs = parse(text, rid)
    assert r is not None and probs == [], probs
    return r


MINI = recipe("""\
recipe: mini
name: Mini
inputs:
  sensor:    {type: motion sensor}
  light:     {type: light}
  extra:     {type: lights, default: [], optional: true}
  pct:       {type: percent, default: house.brightness.evening}
  night_pct: {type: percent, default: house.brightness.night}
  off_s:     {type: seconds, default: 60}
steps:
  - id: mini.when
    when:
      - {sensor: $sensor, to: "on"}
  - {id: mini.then, then: {light_on: $light, brightness: {evening: $pct, night: $night_pct}}, holds: true}
  - {id: mini.extra, then: {light_on: $extra}, only_if: $extra}
words:
  does: "While {sensor} sees someone → {light} on · off after {off_s}[ · also {extra}]"
  line: "Someone seen → {light} · off after *{off_s}*[ · also *{extra|names}*]"
""", "mini")

FORM = {"sensor": "binary_sensor.a", "light": "light.hall_led", "extra": [], "pct": 30, "off_s": 60}

MINI_SWITCH = recipe("""\
recipe: mini_switch
name: Mini switch
inputs:
  devices:   {type: switches, default: []}
  buttons:   {type: buttons, default: {}}
  steps:     {type: brightness steps, default: house.steps}
  start_low: {type: start low, default: house.start_low}
  lights:    {type: light settings, default: {}}
steps:
  - {id: switch.buttons, buttons: $buttons, with: {devices: $devices, steps: $steps, start_low: $start_low}}
""", "mini_switch")

CASE = next(i for i, c in enumerate(GOLDEN["wall_switch"]["cases"]) if c["rows"])
SWITCH_FORM = GOLDEN["wall_switch"]["cases"][CASE]["form"]


def rows_dicts(rows) -> list[dict]:
    return [row_to_dict(r) for r in rows]


# --- The plan's tests ---------------------------------------------------------------------------

def test_dollar_and_only_if():
    rows = build_rows(MINI, {"sensor": "binary_sensor.a", "light": "light.a", "extra": []}, HouseSettings())
    assert [r.id for r in rows] == ["mini.when", "mini.then"]          # mini.extra left out: empty
    assert rows[1].action.targets == ("light.a",)


def test_house_linked_none_resolves():
    rows = build_rows(MINI, {**FORM, "pct": None}, resolve(HouseSettings(), {"brightness": {"night": 5}}))
    assert rows[1].action.brightness == {"evening": 30, "night": 5}


def test_blanks_map_paths_to_inputs():
    assert blanks(MINI)["mini.then"] == {"action/targets": "light", "action/brightness/evening": "pct",
                                         "action/brightness/night": "night_pct"}


def test_buttons_step_expands_like_0_1():
    assert rows_dicts(build_rows(MINI_SWITCH, SWITCH_FORM, HouseSettings())) == GOLDEN["wall_switch"]["cases"][CASE]["rows"]


# --- More ---------------------------------------------------------------------------------------

def test_rows_are_0_1_rows():
    rows = build_rows(MINI, {**FORM, "extra": ["light.b"]}, HouseSettings())
    assert rows[1] == Row("mini.then", "then", action=Action("light_on", ("light.hall_led",), {"evening": 30, "night": 10}),
                          settings={"holds": True})
    assert rows[2].action.targets == ("light.b",) and rows[0].triggers[0].to == "on"


def test_trigger_list_is_one_trigger_each_and_within_goes_to_the_when_row():
    r = recipe("""\
recipe: t
name: T
inputs:
  sensors:  {type: sensors, default: []}
  distance: {type: sensor}
  max_m:    {type: metres, default: 2.6}
  hum:      {type: sensor}
steps:
  - id: t.when
    when:
      - {sensor: $sensors, to: "on", from: "off", for: 5, within: $max_m, distance: $distance}
      - {rise: $hum, by: 8, within: 600}
      - {time: "07:30"}
      - {ha_start: true, wait_min: 5}
  - {id: t.if, if: {state: $hum, is: "on"}}
  - {id: t.then, then: {select: $sensors, option: night}}
""", "t")
    rows = build_rows(r, {"sensors": ["binary_sensor.a", "binary_sensor.b"], "distance": "sensor.d", "hum": "sensor.h"},
                      HouseSettings())
    when = row_to_dict(rows[0])
    assert when["triggers"] == [
        {"kind": "state", "entity": "binary_sensor.a", "to": "on", "from": "off", "for_s": 5},
        {"kind": "state", "entity": "binary_sensor.b", "to": "on", "from": "off", "for_s": 5},
        {"kind": "rise", "entity": "sensor.h", "by": 8, "within_s": 600},
        {"kind": "time", "at": "07:30"},
        {"kind": "ha_start", "wait_min": 5}]
    assert when["settings"] == {"within_m": 2.6}
    assert row_to_dict(rows[1])["condition"] == {"kind": "state", "entity": "sensor.h", "is": "on"}
    assert rows[2].action == Action("select", ("binary_sensor.a", "binary_sensor.b"), params={"option": "night"})
    # no distance sensor: the limit doesn't apply
    rows = build_rows(r, {"sensors": ["binary_sensor.a"], "hum": "sensor.h"}, HouseSettings())
    assert rows[0].settings == {}


def test_block_branches_and_empty_branch_left_out():
    r = recipe("""\
recipe: d
name: D
inputs:
  a: {type: motion sensor}
  b: {type: motion sensor}
  lights: {type: lights, default: []}
  down_lights: {type: lights, default: []}
steps:
  - {id: d.when, when: [{sensor: $a, only_if: $a}, {sensor: $b, only_if: $b}]}
  - id: d.direction
    block: direction
    with: {a: $a, b: $b, window_s: 30}
    branches:
      up: [{id: d.up, then: {light_off: $lights, after: 10}, holds: true}]
      down: [{id: d.down, then: {light_on: $down_lights, for: 180}, only_if: $down_lights}]
""", "d")
    rows = build_rows(r, {"a": "binary_sensor.a", "lights": ["light.s"]}, HouseSettings())
    assert [t.entity for t in rows[0].triggers] == ["binary_sensor.a"]
    assert rows[1].settings == {"a": "binary_sensor.a", "b": None, "window_s": 30}
    assert list(rows[1].branches) == ["up"]
    assert rows[1].branches["up"][0].action == Action("light_off", ("light.s",), after_s=10)


def test_template_rows_keep_blanks_and_everything():
    rows = template_rows(MINI)
    assert [r.id for r in rows] == ["mini.when", "mini.then", "mini.extra"]
    assert rows[1].action.targets == ("$light",) and rows[1].action.brightness == {"evening": "$pct", "night": "$night_pct"}
    assert blanks(MINI)["mini.when"] == {"triggers/0/entity": "sensor"}


def test_fields_of_gives_0_1_fields():
    assert fields_of(MINI) == (
        Field("sensor", "entity", None), Field("light", "entity", None), Field("extra", "entities", []),
        Field("pct", "percent", None, house_key="brightness.evening"),
        Field("night_pct", "percent", None, house_key="brightness.night"), Field("off_s", "seconds", 60))
    assert fields_of(MINI_SWITCH)[2] == Field("steps", "steps", None, house_key="steps")


def test_to_def_is_a_recipe_def():
    d = to_def(MINI)
    assert (d.id, d.name, d.version, d.file) == ("mini", "Mini", 1, MINI)
    assert d.build(FORM, HouseSettings()) == build_rows(MINI, FORM, HouseSettings())
    assert d.line(FORM, {"light.hall_led": "Hall LED"}) == "Someone seen → Hall LED · off after *60 s*"


def test_library_is_empty_until_the_files_come_and_use_swaps_recipes(tmp_path):
    assert LIBRARY == {} and load_library(tmp_path) == {}
    (tmp_path / "mini.yaml").write_text(MINI.text)
    assert load_library(tmp_path) == {"mini": MINI}
    (tmp_path / "bad.yaml").write_text("recipe: bad\nname: Bad\nsteps: []\n")
    with pytest.raises(ValueError, match="bad.yaml, line 3"):
        load_library(tmp_path)
    before = dict(RECIPES)
    try:
        use({"mini": MINI})
        assert list(RECIPES) == ["mini"] and RECIPES["mini"].file is MINI
        assert recipes.new_from_recipe("mini", None, {}, "Hall").recipe.form["off_s"] == 60
    finally:
        RECIPES.clear()
        RECIPES.update(before)
