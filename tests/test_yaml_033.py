"""0.3.3: every automation as YAML. Dump then load changes nothing, for an automation of every Library recipe
and for one with its own steps (a block, a MAKES row, WHEN, IF, THEN, branches); a mistake comes back with
its line and nothing is saved; a MAKES row is written by Roomwise and is protected. Made-up ids throughout."""

import json
import random
from dataclasses import replace

import pytest
import yaml

from custom_components.roomwise import automation_yaml as ay
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Row, row_from_dict, row_to_dict
from custom_components.roomwise.recipes import LIBRARY, edit_steps, new_from_recipe, rows_of

from .blocktest import local
from .conftest import config_storage, start
from .formgen import random_form
from .test_websocket import ask

HOUSE = HouseSettings()
plain = lambda v: json.loads(json.dumps(v))  # noqa: E731


@pytest.mark.parametrize("rid", sorted(LIBRARY))
def test_every_library_recipe_round_trips(rid):
    tried = 0
    for seed in range(12):
        a = new_from_recipe(rid, None, random_form(LIBRARY[rid], random.Random(seed)), "Made up")
        try:
            built = rows_of(a, HOUSE)
        except Exception:  # noqa: BLE001 - an empty made-up form some recipes can't build
            continue
        tried += 1
        text = ay.dump(rid, a.recipe.form, built)
        got = ay.parse(text, follows=rid)
        assert got.problems == [], (seed, got.problems)
        assert got.form == plain(dict(a.recipe.form))                              # the form: identical
        assert [row_to_dict(r) for r in got.rows] == plain([row_to_dict(r) for r in built])   # the steps: identical
        assert ay.protected(built, got.rows, got) == []
    assert tried >= 3


OWN = [
    {"id": "own.when", "kind": "when", "triggers": [{"kind": "state", "entity": "binary_sensor.low", "to": "on", "from": "off", "within_m": 2.0, "distance": "sensor.low_m"},
                                                      {"kind": "time", "at": "07:30"}]},
    {"id": "own.if", "kind": "if", "condition": {"kind": "period", "periods": ["evening", "night"]}},
    {"id": "own.if2", "kind": "if", "condition": {"kind": "numeric", "entity": "sensor.low_m", "above": 0.5}},
    {"id": "own.then", "kind": "then", "action": {"kind": "light_on", "targets": ["light.a", "light.b"], "levels": {"night": {"light.a": 10, "light.b": None}}}},
    {"id": "own.block", "kind": "block", "block": "direction", "settings": {"a": "binary_sensor.low", "b": "binary_sensor.high", "window_s": 30},
     "branches": {"up": [{"id": "own.up", "kind": "then", "action": {"kind": "light_off", "targets": ["light.a"], "after_s": 10}}],
                  "down": [{"id": "own.down", "kind": "if", "condition": {"kind": "state", "entity": "binary_sensor.high", "is": "on"}}],
                  "one_end": []}},
    {"id": "makes.mark", "kind": "makes", "settings": {"domain": "sensor", "key": "mark", "name": "Stairs mark", "id": "sensor.stairs_mark",
                                                          "block": "own.block", "value": "state"}},
]


def test_own_steps_round_trip_through_the_text():
    rows = tuple(row_from_dict(d) for d in OWN)
    text = ay.dump(None, None, rows)
    got = ay.parse(text, follows=None)
    assert got.problems == [] and got.rows == rows
    assert [row_to_dict(r) for r in got.rows] == OWN
    assert ay.protected(rows, got.rows, got) == []


def test_an_unquoted_on_is_the_word_on():
    got = ay.parse("steps:\n- id: w\n  kind: when\n  triggers:\n  - {kind: state, entity: sensor.a, to: on, from: off}\n", follows=None)
    assert got.problems == [] and got.rows[0].triggers[0].to == "on" and got.rows[0].triggers[0].from_ == "off"


@pytest.mark.parametrize("text, line, words", [
    ("steps: [\n", 2, "can’t be read"),
    ("steps:\n- id: w\n  kind: when\n  triggers:\n  - {kind: state, entty: sensor.a}\n", 5, "“entty” is not something a trigger has"),
    ("steps:\n- id: w\n  kind: when\n  colour: red\n", 4, "“colour” is not something a step has"),
    ("steps:\n- kind: when\n", 2, "needs an id and a kind"),
    ("steps:\n- id: w\n  kind: when\n  triggers: nope\n", 4, "“triggers” is a list"),
    ("steps: {}\n", 1, "“steps” is a list"),
    ("recipe: x\nsteps: []\n", 1, "“recipe” is not something an automation has"),
    ("- a\n", 1, "list of settings"),
])
def test_a_mistake_names_its_line(text, line, words):
    got = ay.parse(text, follows=None)
    assert got.rows is None and got.problems
    first = got.problems[0]
    assert (first.line, words in first.text) == (line, True), got.problems


def test_a_recipe_automation_cannot_name_another_recipe():
    got = ay.parse("recipe: fan\nform: {}\n", follows="staircase")
    assert got.problems[0].line == 1 and "follows staircase" in got.problems[0].text


def test_makes_rows_are_protected():
    old = tuple(row_from_dict(d) for d in OWN)
    text = ay.dump(None, None, old)
    changed = yaml.safe_load(text)
    next(r for r in changed["steps"] if r["id"] == "makes.mark")["settings"]["id"] = "sensor.other"
    got = ay.parse(yaml.safe_dump(changed, sort_keys=False), follows=None)
    (p,) = ay.protected(old, got.rows, got)
    assert "can’t be changed" in p.text and p.line > 1
    gone = ay.parse(yaml.safe_dump({"steps": [d for d in OWN if d["kind"] != "makes"]}, sort_keys=False), follows=None)
    (p,) = ay.protected(old, gone.rows, gone)
    assert "can’t be removed" in p.text
    extra = ay.parse(yaml.safe_dump({"steps": OWN + [{"id": "makes.new", "kind": "makes", "settings": {"id": "sensor.n"}}]}, sort_keys=False), follows=None)
    (p,) = ay.protected(old, extra.rows, extra)
    assert "can’t be added" in p.text


# --- through the websocket -------------------------------------------------------------------------

@pytest.fixture
async def rw(hass, hass_storage, freezer):
    from .test_websocket import motion
    config_storage(hass_storage, motion("Toilet light", "binary_sensor.toilet", "light.a"))
    freezer.move_to(local(2026, 12, 11, 20, 0))
    for eid in ("binary_sensor.toilet", "binary_sensor.other", "binary_sensor.low", "binary_sensor.high"):
        hass.states.async_set(eid, "off")
    return await start(hass)


async def dump(ws, aid, **kw):
    return (await ask(ws, {"type": "roomwise/automation/dump", "automation_id": aid, **kw}))["result"]["text"]


async def load(ws, aid, text, **kw):
    return (await ask(ws, {"type": "roomwise/automation/load", "automation_id": aid, "text": text, **kw}))["result"]


async def test_the_form_in_yaml_is_the_settings_form(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    text = await dump(ws, "toilet_light")
    doc = yaml.safe_load(text)
    assert doc["recipe"] == "motion_light" and doc["form"]["sensors"] == ["binary_sensor.toilet"] and "steps" not in doc
    assert await load(ws, "toilet_light", text) == {"ok": True}            # nothing changed: still linked
    a = rw.config.automations["toilet_light"]
    assert a.recipe is not None and a.made_from is None
    doc["form"]["off_after_s"] = 120
    assert await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False)) == {"ok": True}
    a = rw.config.automations["toilet_light"]
    assert a.recipe.form["off_after_s"] == 120 and a.recipe.form["sensors"] == ["binary_sensor.toilet"]
    # the same as the Settings form's save
    other = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "form": {"off_after_s": 90}})
    assert other["result"] == {"ok": True} and rw.config.automations["toilet_light"].recipe.form["off_after_s"] == 90


async def test_a_form_mistake_names_its_line_and_saves_nothing(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    before = rw.config.automations["toilet_light"]
    text = await dump(ws, "toilet_light")
    lines = text.splitlines()
    n = next(i for i, x in enumerate(lines, 1) if x.startswith("  off_after_s"))
    bad = text.replace(lines[n - 1], "  off_after_s: -5") + "  colour: red\n"
    got = await load(ws, "toilet_light", bad)
    where = {p["line"]: p["text"] for p in got["problems"]}
    assert n in where, where
    assert any("no setting “colour”" in t for t in where.values())
    assert rw.config.automations["toilet_light"] == before
    assert await load(ws, "toilet_light", bad, dry=True) == got                 # dry: the same answer


async def test_a_dry_load_saves_nothing(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    doc = yaml.safe_load(await dump(ws, "toilet_light"))
    doc["form"]["off_after_s"] = 77
    assert await load(ws, "toilet_light", yaml.safe_dump(doc), dry=True) == {"problems": []}
    assert rw.config.automations["toilet_light"].recipe.form["off_after_s"] != 77


async def test_own_steps_in_yaml_and_back(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    await co.async_put_automation(edit_steps(co.config.automations["toilet_light"], co.config.house), keep_switch=True)
    text = await dump(ws, "toilet_light")
    assert text.startswith("# This automation’s own steps. Made from Motion light.") and "recipe:" not in text
    assert await load(ws, "toilet_light", text) == {"ok": True}
    a = rw.config.automations["toilet_light"]
    assert a.recipe is None and a.made_from == "motion_light"
    doc = yaml.safe_load(text)
    doc["steps"][0]["triggers"].append({"kind": "state", "entity": "binary_sensor.other", "to": "on"})
    assert await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False)) == {"ok": True}
    assert len(rw.config.automations["toilet_light"].rows[0].triggers) == 2
    doc["steps"] = []
    got = await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False))
    assert got["problems"] and len(rw.config.automations["toilet_light"].rows[0].triggers) == 2
    got = await load(ws, "toilet_light", "recipe: motion_light\nform: {}\n")
    assert "only steps" in got["problems"][0]["text"].lower() or "steps" in got["problems"][0]["text"]
