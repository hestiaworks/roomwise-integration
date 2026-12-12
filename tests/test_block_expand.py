"""Recipes use blocks as steps: a block built from steps is expanded where its step stands
(`recipes/expand.py`); a state machine is one block row; blocks' `makes:` join the recipe's."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.roomwise import recipes
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.recipes.blockfile import parse_block
from custom_components.roomwise.recipes.compile import build_rows, template_rows
from custom_components.roomwise.recipes.expand import expand
from custom_components.roomwise.recipes.fileformat import parse

from .blockfiles import CYCLE_STATES, LIGHT_FOR_A_WHILE

INNER = """\
block: inner_b
name: Inner
kind: steps
inputs:
  lights: {type: lights, label: Lights}
  level:  {type: percent, default: house.brightness.night, label: Level}
outputs: [done]
steps:
  - {id: "on", then: {light_on: $lights, brightness: $level}}
  - {id: done, give: done}
"""

OUTER = """\
block: outer_b
name: Outer
kind: steps
inputs:
  lights: {type: lights, label: Lights}
outputs: []
steps:
  - {id: in, block: inner_b, with: {lights: $lights}}
"""

HALL_USES_LFAW = """\
recipe: hall
name: Hall light
inputs:
  sensor:  {type: motion sensor, label: Sensor}
  lights:  {type: lights, default: [], label: Lights}
  targets: {type: notify targets, default: [], label: Tell}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - id: hall.lit
    block: light_for_a_while
    with: {lights: $lights}
    branches:
      done:
        - {id: hall.after, then: {notify: $targets, message: Lit}}
"""

USES_CYCLE_STATES = """\
recipe: washer
name: Washer
inputs:
  power:   {type: sensor, label: Power}
  targets: {type: notify targets, default: [notify.phone], label: Tell}
steps:
  - id: washer.cycle
    block: cycle_states
    with: {power: $power}
    branches:
      started:  [{id: washer.started, then: {notify: $targets, message: "Started {started_at}"}}]
      finished: [{id: washer.finished, then: {notify: $targets, message: Done}}]
"""

USES_OUTER = """\
recipe: porch
name: Porch
inputs:
  sensor: {type: motion sensor, label: Sensor}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: porch.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: outer, block: outer_b, with: {lights: $lights}}
"""

FORM = {"sensor": "binary_sensor.hall", "lights": ["light.a"]}


def _block(text: str, bid: str, known=None):
    b, probs = parse_block(text, bid, known or {})
    assert b is not None, probs
    return b


@pytest.fixture(autouse=True)
def file_blocks():
    inner = _block(INNER, "inner_b")
    files = {"light_for_a_while": _block(LIGHT_FOR_A_WHILE, "light_for_a_while"),
             "cycle_states": _block(CYCLE_STATES, "cycle_states"), "inner_b": inner,
             "outer_b": _block(OUTER, "outer_b", {"inner_b": inner})}
    recipes.use_blocks(files)
    yield files
    recipes.use_blocks({})


def recipe(text: str):
    r, probs = parse(text, text.split("\n", 1)[0].removeprefix("recipe: "))
    assert r is not None, probs
    return r


def walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from walk(sub)


def ids(rows) -> list[str]:
    return [r.id for r in walk(rows)]


def rows_by_id(text: str, form=None, house=None) -> dict:
    return {r.id: r for r in walk(build_rows(recipe(text), form or {}, house or HouseSettings()))}


def recipe_with(with_: dict) -> str:
    flow = "{" + ", ".join(f"{k}: {v}" for k, v in with_.items()) + "}"
    return HALL_USES_LFAW.replace("with: {lights: $lights}", f"with: {flow}")


def makes_of_rows(text: str):
    return [r for r in build_rows(recipe(text), {"power": "sensor.washer_power"}, HouseSettings(), name="Washer")
            if r.kind == "makes"]


def test_block_step_expands_with_prefixed_ids():
    rows = build_rows(recipe(HALL_USES_LFAW), FORM, HouseSettings())
    assert [r.id for r in walk(rows)] == ["hall.when", "hall.lit.on", "hall.lit.off", "hall.after"]


def test_give_brings_the_recipes_branch():
    assert rows_by_id(HALL_USES_LFAW)["hall.after"].action.kind == "notify"


def test_with_and_defaults():
    rows = rows_by_id(HALL_USES_LFAW, {"lights": ["light.a"]})
    assert rows["hall.lit.off"].action.after_s == 60
    assert rows["hall.lit.on"].action.targets == ("light.a",) and rows["hall.lit.on"].settings == {"holds": True}
    assert rows_by_id(recipe_with({"lights": "$lights", "for_s": 30}), FORM)["hall.lit.off"].action.after_s == 30


def test_missing_and_unknown_with_problems():
    assert parse(recipe_with(with_={}), "hall")[1][0].text == "Lights for a while needs “lights” (in with:)."
    p = parse(recipe_with(with_={"light": "$lights"}), "hall")[1][0]
    assert (p.text, p.suggestion) == ("Lights for a while has no setting “light”. Did you mean lights?", "lights")


def test_branches_are_the_blocks_outputs():
    text = HALL_USES_LFAW.replace("      done:\n", "      finish:\n")
    p = parse(text, "hall")[1][0]
    assert (p.text, p.suggestion) == ("Lights for a while has no “finish” — it gives done.", None)


def test_a_missing_branch_drops_the_give():
    text = HALL_USES_LFAW.split("    branches:")[0]
    assert ids(build_rows(recipe(text), FORM, HouseSettings())) == ["hall.when", "hall.lit.on", "hall.lit.off"]


def test_only_if_on_the_step_keeps_all_of_it():
    text = HALL_USES_LFAW.replace("    block: light_for_a_while\n", "    block: light_for_a_while\n    only_if: $lights\n")
    assert ids(build_rows(recipe(text), {"sensor": "binary_sensor.hall"}, HouseSettings())) == ["hall.when"]
    assert len(ids(build_rows(recipe(text), FORM, HouseSettings()))) == 4


def test_block_makes_join_the_recipe():
    made = makes_of_rows(USES_CYCLE_STATES)
    assert {m.settings["key"] for m in made} == {"state"}
    s = made[0].settings
    assert (s["block"], s["value"], s["name"], s["id"]) == ("washer.cycle", "state", "Washer cycle", "sensor.washer_state")


def test_the_recipes_own_makes_wins():
    text = USES_CYCLE_STATES + ("makes:\n  state: {block: washer.cycle, value: state, name: Mine, id: sensor.mine}\n")
    assert [m.settings["name"] for m in makes_of_rows(text)] == ["Mine"]


def test_the_same_helper_from_two_steps_is_a_problem():
    text = USES_CYCLE_STATES.replace("steps:\n", "steps:\n  - {id: washer.other, block: cycle_states, with: {power: $power}}\n")
    p = parse(text, "washer")[1][0]
    assert p.text == ("“state” comes from two steps: washer.other and washer.cycle. "
                      "Name one in the recipe’s makes:.")
    fixed = text + "makes:\n  state: {block: washer.cycle, value: state, name: Mine, id: sensor.mine}\n"
    assert parse(fixed, "washer")[0] is not None


def test_nested_step_blocks_expand():
    rows = build_rows(recipe(USES_OUTER), FORM, HouseSettings())
    assert "outer.in.on" in ids(rows)


def test_a_house_default_stays_house_linked():
    house = replace(HouseSettings(), brightness={**HouseSettings().brightness, "night": 7})
    rows = {r.id: r for r in build_rows(recipe(USES_OUTER), FORM, house)}
    assert rows["outer.in.on"].action.brightness == 7
    rows = {r.id: r for r in build_rows(recipe(USES_OUTER), FORM, HouseSettings())}
    assert rows["outer.in.on"].action.brightness == HouseSettings().brightness["night"]


def test_states_block_is_one_block_row():
    r = rows_by_id(USES_CYCLE_STATES, {"power": "sensor.washer_power"})["washer.cycle"]
    assert (r.kind, r.block) == ("block", "cycle_states") and set(r.branches) == {"started", "finished"}
    assert r.settings == {"power": "sensor.washer_power"}


def test_template_rows_expand_too():
    rows = template_rows(recipe(HALL_USES_LFAW))
    assert ids(rows) == ["hall.when", "hall.lit.on", "hall.lit.off", "hall.after"]
    assert {r.id: r for r in rows}["hall.lit.on"].action.targets == ("$lights",)


def test_expand_leaves_other_steps_alone(file_blocks):
    steps = ({"id": "a", "when": [{"sensor": "$s", "to": "on"}]}, {"id": "b", "block": "direction"})
    assert expand(steps, file_blocks) == steps


def test_a_recipe_reads_again_once_its_block_is_there():
    recipes.use_blocks({})
    r, probs = parse(HALL_USES_LFAW, "hall")
    assert r is None and probs[0].retry and probs[0].text.startswith("There is no “light_for_a_while” block")


def test_the_recipe_file_completes_file_blocks():
    from custom_components.roomwise.recipes.fileformat import complete
    found = {s.text: s.detail for s in complete("steps:\n  - {id: x, block: li", 2, len("  - {id: x, block: li"))}
    assert found["light_for_a_while"] == "gives done" and list(found)[0] == "light_for_a_while"
