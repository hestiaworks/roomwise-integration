"""0.3.3 fix wave: the review's I1-I4 and M1-M8, one test each (or two). Made-up ids throughout."""

import json
from dataclasses import replace

import pytest
import yaml

from custom_components.roomwise import automation_yaml as ay
from custom_components.roomwise import recipes, view
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import (
    Action, Automation, Known, Row, Trigger, row_from_dict, row_to_dict, validate_rows)
from custom_components.roomwise.recipes import edit_steps, new_from_recipe
from custom_components.roomwise.recipes.apply import make_setting, read_back
from custom_components.roomwise.recipes.compile import to_def
from custom_components.roomwise.recipes.fileformat import Input, parse

from .blocktest import local
from .conftest import config_storage, start
from .stairs import v3
from .test_websocket import _first_event, ask, motion
from .test_yaml_033 import OWN
from .test_recipe_apply import STAIRS_TEXT

BOTTOM, TOP = "binary_sensor.stairs_low", "binary_sensor.stairs_high"
FORM = {"bottom": BOTTOM, "top": TOP, "lights": ["light.a"]}


def stairs(name, **form):
    return replace(new_from_recipe("staircase", None, v3({**FORM, **form}), name), enabled=True)


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, stairs("Staircase", off_after_s=45), stairs("Landing"), motion("Toilet light", "binary_sensor.toilet", "light.a"))
    freezer.move_to(local(2026, 12, 11, 20, 0))
    for eid in (BOTTOM, TOP, "binary_sensor.toilet", "binary_sensor.other"):
        hass.states.async_set(eid, "off")
    return await start(hass)


async def own(rw, aid):
    co = rw.coordinator
    await co.async_put_automation(edit_steps(co.config.automations[aid], co.config.house), keep_switch=True)
    return co.config.automations[aid]


async def dump(ws, aid, **kw):
    return (await ask(ws, {"type": "roomwise/automation/dump", "automation_id": aid, **kw}))["result"]


async def load(ws, aid, text, **kw):
    return (await ask(ws, {"type": "roomwise/automation/load", "automation_id": aid, "text": text, **kw}))["result"]


# --- I1: Follow again at an older stored version upgrades what the new file reads from the old keys ----------

async def test_i1_follow_again_after_the_file_moved_on(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    a = await own(rw, "staircase")
    assert a.made_from_version == 3 and a.made_from_form["off_after_s"] == 45
    text = recipes.LIBRARY["staircase"].text.replace("off_after_s", "leave_s").replace("version: 3", "version: 4", 1)
    f4, problems = parse(text + '  3:\n    leave_s: "$off_after_s"\n', "staircase")
    assert f4 is not None and f4.version == 4, problems
    co.book.mine["staircase"] = f4
    recipes.RECIPES["staircase"] = to_def(f4)
    assert (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "staircase"}))["result"] == {"ok": True}
    got = rw.config.automations["staircase"]
    assert got.recipe.version == 4 and got.recipe.form["leave_s"] == 45 and "off_after_s" not in got.recipe.form


# --- I2: an own-steps staircase keeps its Trips tab and its trip count ---------------------------------------

async def test_i2_has_trips_follows_the_steps_not_the_recipe_id(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    detail = lambda aid: ask(ws, {"type": "roomwise/automation/get", "automation_id": aid})  # noqa: E731
    assert (await detail("staircase"))["result"]["has_trips"] is True
    assert (await detail("toilet_light"))["result"]["has_trips"] is False
    await own(rw, "staircase")
    assert (await detail("staircase"))["result"]["has_trips"] is True
    cards = {c["id"]: c for g in (await _first_event(ws))["areas"] for c in g["cards"]}
    assert cards["staircase"]["has_trips"] is True and cards["toilet_light"]["has_trips"] is False


# --- I3: YAML cannot rename or drop the block a helper reads --------------------------------------------------

def _rows(docs):
    return tuple(row_from_dict(d) for d in docs)


def _renamed(docs, old, new):
    out = json.loads(json.dumps(docs))
    for d in out:
        if d["id"] == old:
            d["id"] = new
    return out


def _check(old_docs, new_docs):
    old = _rows(old_docs)
    got = ay.parse(ay.dump(None, None, _rows(new_docs)), follows=None)
    assert got.problems == []
    return ay.protected(old, got.rows, got)


def test_i3_a_block_may_not_be_renamed():
    found = _check(OWN, _renamed(OWN, "own.block", "cycle"))
    assert found and all("own.block" in p.text and p.line > 1 for p in found)
    assert any("memory" in p.text for p in found)


def test_i3_a_block_a_helper_reads_may_not_be_removed():
    found = _check(OWN, [d for d in OWN if d["kind"] != "block"])
    assert found and "own.block" in found[0].text


def test_i3_a_block_may_not_become_another_kind():
    other = json.loads(json.dumps(OWN))
    next(d for d in other if d["id"] == "own.block")["block"] = "presence_light"
    (p,) = _check(OWN, other)
    assert "own.block" in p.text and "different kind" in p.text and p.row_id == "makes.mark"
    assert _check(OWN, OWN) == []


# --- I4: a distance limit made a setting needs its distance sensor ------------------------------------------

def test_i4_a_limit_made_a_setting_keeps_its_distance_sensor():
    with_limit = STAIRS_TEXT.replace('{sensor: $top, to: "on", from: "off"}', '{sensor: $top, to: "on", from: "off", within: 1.5}')
    r, _ = parse(with_limit, "stairs")
    with pytest.raises(ValueError, match="distance sensor"):
        make_setting(r, "stairs.when", "triggers/1/within_m", 1.5, Input("top_max_m", "metres", 1.5, "Counts within"))
    with_both = with_limit.replace("within: 1.5}", "within: 1.5, distance: sensor.top_m}")
    r, _ = parse(with_both, "stairs")
    out = make_setting(r, "stairs.when", "triggers/1/within_m", 1.5, Input("top_max_m", "metres", 1.5, "Counts within"))
    assert out.steps[0]["when"][1]["within"] == "$top_max_m"


# --- M1: hand-typed YAML keeps its words -----------------------------------------------------------------------

def test_m1_on_off_and_times_stay_text():
    text = ("steps:\n- id: w\n  kind: when\n  triggers:\n  - {kind: time, at: 23:00}\n"
            "- id: t\n  kind: then\n  action: {kind: notify, targets: [notify.x], params: {message: on, mode: no}}\n"
            "- id: b\n  kind: block\n  block: direction\n  settings: {note: off}\n")
    got = ay.parse(text, follows=None)
    assert got.problems == [], got.problems
    assert got.rows[0].triggers[0].at == "23:00"
    assert got.rows[1].action.params == {"message": "on", "mode": "no"} and got.rows[2].settings == {"note": "off"}
    form = ay.parse("recipe: r\nform: {a: on, b: 1, c: 1.5, d: true}\n", follows="r")
    assert form.form == {"a": "on", "b": 1, "c": 1.5, "d": True}


def test_m1_a_single_target_and_a_number_id_are_refused_at_their_line():
    got = ay.parse("steps:\n- id: t\n  kind: then\n  action: {kind: light_on, targets: light.a}\n", follows=None)
    assert [(p.line, "list" in p.text) for p in got.problems] == [(4, True)]
    got = ay.parse("steps:\n- id: 1\n  kind: when\n", follows=None)
    assert got.problems and got.problems[0].line == 2 and "text" in got.problems[0].text


# --- M2, M3, M4: the YAML form starts from the stored form; one save, one kind of change; stale text ---------

async def test_m2_a_key_left_out_keeps_its_stored_value(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    doc = yaml.safe_load((await dump(ws, "toilet_light"))["text"])
    del doc["form"]["sensors"]
    assert await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False)) == {"ok": True}
    assert rw.config.automations["toilet_light"].recipe.form["sensors"] == ["binary_sensor.toilet"]


async def test_m2_overrides_are_shown(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    a = rw.config.automations["toilet_light"]
    await rw.coordinator.async_put_automation(replace(a, overrides={"brightness": {"night": 7}}), keep_switch=True)
    text = (await dump(ws, "toilet_light"))["text"]
    assert any(x.startswith("#") and "night" in x and "7" in x for x in text.splitlines())
    assert "overrides" not in yaml.safe_load(text)


async def test_m3_settings_and_steps_are_not_changed_in_one_save(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    before = rw.config.automations["toilet_light"]
    doc = yaml.safe_load((await dump(ws, "toilet_light", steps=True))["text"])
    doc["form"]["off_after_s"] = 120
    doc["steps"][0]["triggers"].append({"kind": "state", "entity": "binary_sensor.other", "to": "on"})
    got = await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False))
    assert got["problems"] and "settings" in got["problems"][0]["text"].lower() and got["problems"][0]["line"] > 1
    assert rw.config.automations["toilet_light"] == before


async def test_m4_text_read_before_a_change_is_refused(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    first = await dump(ws, "toilet_light")
    assert first["rev"]
    other = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "form": {"off_after_s": 90}})
    assert other["result"] == {"ok": True}
    doc = yaml.safe_load(first["text"])
    doc["form"]["off_after_s"] = 150
    got = await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False), rev=first["rev"])
    assert "changed since" in got["problems"][0]["text"] and rw.config.automations["toilet_light"].recipe.form["off_after_s"] == 90
    now = await dump(ws, "toilet_light")
    assert await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False), rev=now["rev"]) == {"ok": True}
    assert rw.config.automations["toilet_light"].recipe.form["off_after_s"] == 150
    assert await load(ws, "toilet_light", yaml.safe_dump(doc, sort_keys=False)) == {"ok": True}    # no rev: as before


# --- M5: a stored bad row ------------------------------------------------------------------------------------

PRESENCE, ENERGY, DIST, LIGHT = "binary_sensor.hall_presence", "sensor.dryer_energy", "sensor.hall_distance", "light.a"


def odd(enabled):
    rows = (Row("w", "when", triggers=(Trigger("state", entity=ENERGY, to="on", for_s=5, within_m=1.5),)),
            Row("t", "then", action=Action("light_on", (LIGHT,))))
    return Automation("odd", "Odd", enabled=enabled, rows=rows)


@pytest.fixture
async def rw_odd(hass, hass_storage, freezer):
    config_storage(hass_storage, odd(False), replace(odd(True), id="odd_on", name="Odd on"))
    freezer.move_to(local(2026, 12, 11, 20, 0))
    hass.states.async_set(PRESENCE, "off", {"device_class": "motion"})
    hass.states.async_set(ENERGY, "0", {"device_class": "energy", "unit_of_measurement": "kWh"})
    hass.states.async_set(DIST, "1.0", {"device_class": "distance", "unit_of_measurement": "m"})
    hass.states.async_set(LIGHT, "off")
    hass.states.async_set("light.b", "off")
    return await start(hass)


async def test_m5_other_rows_stay_editable(hass, rw_odd, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    rows = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "odd"}))["result"]["rows"]
    rows[1]["action"]["targets"] = ["light.b"]
    assert (await ask(ws, {"type": "roomwise/automation/save", "automation_id": "odd", "rows": rows}))["result"] == {"ok": True}
    assert rw_odd.config.automations["odd"].rows[1].action.targets == ("light.b",)
    # the bad row itself, still bad, is refused; changed so it can run, it saves
    rows[0]["triggers"][0]["for_s"] = 9
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "odd", "rows": rows})
    assert list(r["result"]["errors"]) == ["w"]
    rows[0]["triggers"][0].pop("within_m")
    assert (await ask(ws, {"type": "roomwise/automation/save", "automation_id": "odd", "rows": rows}))["result"] == {"ok": True}


async def test_m5_yaml_edits_of_other_rows_too(hass, rw_odd, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    doc = yaml.safe_load((await dump(ws, "odd"))["text"])
    doc["steps"][1]["action"]["targets"] = ["light.b"]
    assert await load(ws, "odd", yaml.safe_dump(doc, sort_keys=False)) == {"ok": True}


async def test_m5_problems_list_the_row_while_the_automation_is_off(hass, rw_odd, hass_ws_client, hass_admin_user):
    problems = rw_odd.coordinator.data["problems"]
    mine = [p for p in problems if p["automation_id"] == "odd" and "distance sensor" in p["detail"]]
    assert mine and mine[0]["severity"] == "info"
    on = [p for p in problems if p["automation_id"] == "odd_on" and "distance sensor" in p["detail"]]
    assert on and on[0]["severity"] == "warning"


# --- M6: a trigger with no sensor; M7: a trigger whose entity is a list -----------------------------------------

def test_m6_a_state_trigger_needs_its_sensor():
    rows = (Row("w", "when", triggers=(Trigger("state", to="on"),)), Row("t", "then", action=Action("light_on", (LIGHT,))))
    got = [p.text for p in validate_rows(rows, Known(entities=frozenset({LIGHT}), needs_sensor=True))]
    assert got == ["A trigger needs its sensor."]


def test_m7_a_list_entity_is_a_line_not_an_error():
    rows = (Row("w", "when", triggers=(Trigger("state", entity=["binary_sensor.a"], to="on", within_m=1.5, distance=DIST),)),
            Row("t", "then", action=Action("light_on", (LIGHT,))))
    known = Known(entities=frozenset({LIGHT, DIST}), can_see=lambda e: e.startswith("binary_sensor."))
    got = [p.text for p in validate_rows(rows, known)]
    assert got and all("Pick an entity" in t for t in got)


# --- M8: an older Follow reads the lights back from the steps -------------------------------------------------

async def test_m8_the_lights_come_back_from_the_steps(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    want = v3({**FORM, "lights": ["light.a", "light.rail"], "evening_pct": 33, "night_pct": 7})["lights"]
    a = co.config.automations["landing"]
    await co.async_put_automation(replace(a, recipe=replace(a.recipe, form={**a.recipe.form, "lights": want})), keep_switch=True)
    a = await own(rw, "landing")
    await co.async_put_automation(replace(a, made_from_form=None, made_from_version=None), keep_switch=True)
    r = (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing"}))["result"]
    assert r["stored"] is False and r["missing"] == []
    assert r["form"]["lights"] == want
    again = await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing", "form": r["form"]})
    assert again["result"] == {"ok": True}
    assert dict(rw.config.automations["landing"].recipe.form["lights"]) == want


async def test_m8_house_levels_stay_the_houses(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    house = co.config.house
    a = co.config.automations["landing"]
    assert a.recipe.form["lights"]["evening"].get("levels") in (None, {})        # "Same as Settings"
    a = await own(rw, "landing")
    await co.async_put_automation(replace(a, made_from_form=None, made_from_version=None), keep_switch=True)
    r = (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing"}))["result"]
    assert not r["form"]["lights"]["evening"].get("levels")                       # the house's 30 % is not an own value
    assert house.brightness["evening"] == 30


async def test_m8_what_cannot_be_read_is_named_and_holds_the_save(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    a = await own(rw, "landing")
    rows = tuple(r for r in a.rows if r.id != "stairs.then")
    await co.async_put_automation(replace(a, rows=rows, made_from_form=None, made_from_version=None), keep_switch=True)
    r = (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing"}))["result"]
    assert r["missing"] == ["lights"]
    sent = await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing", "form": r["form"]})
    assert list(sent["result"]["errors"]) == ["lights"]
    assert rw.config.automations["landing"].recipe is None


async def test_m8_a_regular_light_and_a_level_of_its_own_come_back(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    co = rw.coordinator
    want = {"day": {"regular": [], "dimmable": []},
            "evening": {"regular": ["light.rail"], "dimmable": ["light.a", "light.b"], "levels": {"light.a": 20}},
            "night": {"regular": [], "dimmable": ["light.a"], "levels": {"light.a": 5}}}
    a = co.config.automations["landing"]
    await co.async_put_automation(replace(a, recipe=replace(a.recipe, form={**a.recipe.form, "lights": want})), keep_switch=True)
    a = await own(rw, "landing")
    await co.async_put_automation(replace(a, made_from_form=None, made_from_version=None), keep_switch=True)
    r = (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing"}))["result"]
    assert r["form"]["lights"] == want and r["missing"] == []


async def test_m6_the_save_refuses_a_trigger_with_no_sensor(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    rows = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "staircase"}))["result"]["rows"]
    next(r for r in rows if r["id"] == "stairs.when")["triggers"].append({"kind": "state", "to": "on", "from": "off"})
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "staircase", "rows": rows})
    assert r["result"]["errors"] == {"stairs.when": "A trigger needs its sensor."}
    assert rw.config.automations["staircase"].recipe is not None
