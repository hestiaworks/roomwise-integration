"""The websocket API the sidebar page calls: every command admin-only, under `roomwise/`.
Made-up ids and names throughout."""

from dataclasses import replace
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import gentle_rooms
from custom_components.roomwise.model import Action, Automation, RecipeLink, Row, Trigger, row_to_dict
from custom_components.roomwise.moving import async_enable
from custom_components.roomwise.recipes import new_from_recipe, rows_of

from .blocktest import T0
from .conftest import TZ_NAME, config_storage, start
from .stairs import v3
from .test_gentle_curtains import (  # noqa: F401 - fixtures
    ENTRY_ID,
    GC,
    GENTLE,
    OLD,
    _start as gentle_start,
    gentle_auto,
    gentle_cover_entry,
    rw_gentle_import,
)
from .test_moving import PANTRY, PANTRY_A, _house as pantry_house
from .test_zigbee import IEEE, TOPIC, rw_switch, z2m_switch  # noqa: F401 - fixtures

HOUSE_DICT = HouseSettings().to_dict()
PERIODS = ("day", "evening", "night")


async def recv(ws) -> dict:
    return await ws.receive_json(timeout=5)


async def ask(ws, msg: dict) -> dict:
    await ws.send_json_auto_id(msg)
    return await recv(ws)


def motion(name: str, sensor: str, light: str, enabled: bool = True) -> Automation:
    a = new_from_recipe("motion_light", None, {
        "sensors": [sensor], "lights": {p: {"regular": [light], "dimmable": []} for p in PERIODS}}, name)
    return replace(a, enabled=enabled)


@pytest.fixture
async def rw_two_motion_lights(hass, hass_storage, freezer):
    config_storage(hass_storage, motion("Toilet light", "binary_sensor.toilet", "light.a"),
                   motion("Hallway light", "binary_sensor.hallway", "light.b"))
    freezer.move_to(T0)
    for sensor in ("binary_sensor.toilet", "binary_sensor.hallway"):
        hass.states.async_set(sensor, "off")
    return await start(hass)


@pytest.fixture
async def rw_with_old(hass, hass_storage, freezer):
    config_storage(hass_storage, PANTRY_A)
    freezer.move_to(T0)
    pantry_house(hass)
    return await start(hass)


STAIRS_FORM_0_2 = {"bottom": "binary_sensor.stairs_bottom", "top": "binary_sensor.stairs_top", "lights": ["light.a"]}
STAIRS = replace(new_from_recipe("staircase", None, v3(STAIRS_FORM_0_2), "Staircase"), enabled=True)


@pytest.fixture
async def rw_stairs(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_stairs_v2(hass, hass_storage, freezer, monkeypatch):
    """0.2's Library staircase (its night level a house-linked setting of its own), and STAIRS made from it."""
    from custom_components.roomwise.recipes import LIBRARY

    from .test_recipe_golden_0_2 import STAIRS_V2_FILE
    monkeypatch.setitem(LIBRARY, "staircase", STAIRS_V2_FILE)
    a = replace(STAIRS, recipe=RecipeLink("staircase", 2, {
        **{i.key: None if str(i.default).startswith("house.") else i.default for i in STAIRS_V2_FILE.inputs},
        **STAIRS_FORM_0_2}))
    config_storage(hass_storage, a)
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_gentle(hass, hass_storage, freezer):
    return await gentle_start(hass, hass_storage, freezer, gentle_auto())


# --- the brief's tests -----------------------------------------------------------------------

async def test_enable_with_old_on_returns_names(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/enable", "automation_id": PANTRY, "turn_old_off": False})
    assert r["success"] is False and r["error"]["code"] == "old_on" and "Pantry Light" in r["error"]["message"]
    assert r["error"]["names"] == ["Pantry Light"]


async def test_save_returns_plain_word_errors(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/house/save", "house": {**HOUSE_DICT, "steps": [50]}})
    assert r["result"] == {"errors": {"steps": "2 to 6 steps."}}


async def test_non_admin_refused(hass, rw, hass_ws_client, hass_read_only_access_token):
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    r = await ask(ws, {"type": "roomwise/house/get"})
    assert r["success"] is False and r["error"]["code"] == "unauthorized"


async def test_subscribe_pushes_on_change(hass, rw, freezer, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "roomwise/subscribe"})
    assert (await recv(ws))["success"] is True
    first = await recv(ws)
    await rw.coordinator.async_set_house(replace(rw.config.house, off_after_s=90))
    second = await recv(ws)
    assert first["type"] == second["type"] == "event" and second["event"] != first["event"]


async def test_edit_steps_keeps_others(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/edit_steps", "automation_id": "toilet_light"})
    assert r["success"] is True
    assert rw_two_motion_lights.config.automations["toilet_light"].recipe is None
    assert rw_two_motion_lights.config.automations["hallway_light"].recipe.id == "motion_light"


# --- subscribe ---------------------------------------------------------------------------------

async def test_subscribe_first_event_is_the_page_data(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/subscribe"})
    first = await recv(ws)
    assert first["event"]["areas"][0]["cards"][0]["id"] == "echo_auto"
    assert first["event"]["house"]["off_after_s"] == 60


async def test_subscribe_closes_on_unload(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/subscribe"})
    await recv(ws)
    assert await hass.config_entries.async_unload(rw.entry.entry_id)
    r = await recv(ws)
    assert r["type"] == "event" and r["event"] == {"closed": True}   # the page hears it (final review, page I5)
    r = await recv(ws)
    assert r["success"] is False and r["error"]["code"] == "closed"


async def test_not_loaded(hass, rw, hass_ws_client):
    assert await hass.config_entries.async_unload(rw.entry.entry_id)
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/house/get"})
    assert r["success"] is False and r["error"]["code"] == "not_loaded"


# --- one automation ----------------------------------------------------------------------------

async def test_get_returns_the_detail(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/get", "automation_id": "toilet_light"})
    assert r["result"]["id"] == "toilet_light" and r["result"]["name"] == "Toilet light"
    r = await ask(ws, {"type": "roomwise/automation/get", "automation_id": "nope"})
    assert r["success"] is False and r["error"]["code"] == "not_found"


async def test_save_form_name_and_overrides(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "name": "WC light",
                       "form": {"off_after_s": 120}, "overrides": {"pause_s": 30, "guard": None}})
    assert r["result"] == {"ok": True}
    a = rw_two_motion_lights.config.automations["toilet_light"]
    assert a.name == "WC light" and a.recipe.form["off_after_s"] == 120
    assert a.recipe.form["sensors"] == ["binary_sensor.toilet"]   # the rest of the form kept
    assert dict(a.overrides) == {"pause_s": 30}


async def test_save_refuses_bad_overrides_and_name(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "name": " ",
                       "overrides": {"pause_s": -1}})
    assert r["result"] == {"errors": {"name": "Give it a name.", "pause_s": "Can't be less than zero."}}
    assert rw_two_motion_lights.config.automations["toilet_light"].name == "Toilet light"


async def test_saving_rows_makes_own_copy(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    rows = rows_of(rw_two_motion_lights.config.automations["toilet_light"], rw_two_motion_lights.config.house)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "rows": [row_to_dict(x) for x in rows]})
    assert r["result"] == {"ok": True}
    a = rw_two_motion_lights.config.automations["toilet_light"]
    assert a.recipe is None and a.made_from == "motion_light"
    assert rw_two_motion_lights.config.automations["hallway_light"].recipe.id == "motion_light"


async def test_saving_rows_with_a_problem_names_the_row(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    rows = [Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.gone", to="on"),)),
            Row("t", "then", action=Action("light_on", ("light.a",)))]
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "rows": [row_to_dict(x) for x in rows]})
    assert list(r["result"]["errors"]) == ["w"]
    assert rw_two_motion_lights.config.automations["toilet_light"].recipe is not None


async def test_saving_a_wall_switch_checks_its_steps(hass, rw, hass_ws_client):
    sw = new_from_recipe("wall_switch", None, {}, "Office switch")
    await rw.coordinator.async_put_automation(sw)
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": sw.id, "form": {"steps": [50]}})
    assert r["result"] == {"errors": {"steps": "2 to 6 steps."}}
    assert rw.config.automations[sw.id].recipe.form["steps"] is None


async def test_quick_sets_one_value_at_once(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/quick", "automation_id": "toilet_light", "field": "brightness.night", "value": 15})
    assert r["result"] == {"ok": True}
    # the night only, kept as its own setting: day and evening still follow Settings (I3)
    a = rw_two_motion_lights.config.automations["toilet_light"]
    assert a.recipe.form["brightness"] is None and dict(a.overrides) == {"brightness": {"night": 15}}


async def test_quick_in_minutes_stores_seconds(hass, rw, hass_ws_client):
    fan = new_from_recipe("fan", None, {"fan": "fan.bath", "light": "light.a"}, "Bath fan")
    await rw.coordinator.async_put_automation(replace(fan, enabled=True))
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/quick", "automation_id": fan.id, "field": "after_s", "value": 10})
    assert r["result"] == {"ok": True} and rw.config.automations[fan.id].recipe.form["after_s"] == 600
    r = await ask(ws, {"type": "roomwise/automation/quick", "automation_id": fan.id, "field": "fan", "value": 1})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_create_from_a_recipe(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    form = {"sensors": ["binary_sensor.pantry"], "lights": {p: {"regular": ["light.a"], "dimmable": []} for p in PERIODS}}
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "motion_light", "area_id": None,
                       "form": form, "name": "Echo"})
    assert r["result"] == {"id": "echo"}
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "motion_light", "area_id": None,
                       "form": form, "name": "Echo"})
    assert r["result"] == {"id": "echo_2"}
    a = rw.config.automations["echo_2"]
    assert a.enabled is False and a.recipe.id == "motion_light" and a.recipe.form["sensors"] == ["binary_sensor.pantry"]


async def test_create_refuses_a_bad_wall_switch(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "wall_switch", "area_id": None,
                       "form": {"steps": [10, 5]}, "name": "Switch"})
    assert r["result"] == {"errors": {"steps": "Each step brighter than the one before."}}
    assert "switch" not in rw.config.automations
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "nope", "area_id": None, "form": {}, "name": "X"})
    assert r["success"] is False and r["error"]["code"] == "not_found"


# --- Task 37: your own steps, the Steps editor's words, house values stay in overrides --------------

OWN_ROWS = [Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.toilet", to="on"),)),
            Row("t", "then", action=Action("light_on", ("light.a",)))]


async def test_create_your_own_steps(hass, rw_two_motion_lights, hass_ws_client):
    ar.async_get(hass).async_create("Toilet")
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/create", "rows": [row_to_dict(x) for x in OWN_ROWS],
                       "area_id": "toilet", "name": "Toilet own"})
    assert r["result"] == {"id": "toilet_own"}
    a = rw_two_motion_lights.config.automations["toilet_own"]
    assert (a.enabled, a.recipe, a.made_from, a.area_id) == (False, None, None, "toilet")
    assert [x.id for x in a.rows] == ["w", "t"] and a.rows[1].action.targets == ("light.a",)


async def test_create_your_own_steps_names_the_row_with_a_problem(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    rows = [row_to_dict(OWN_ROWS[1])]
    r = await ask(ws, {"type": "roomwise/automation/create", "rows": rows, "name": "Mine"})
    assert r["result"] == {"errors": {"t": "Start with WHEN: something has to happen first."}}
    assert "mine" not in rw_two_motion_lights.config.automations
    r = await ask(ws, {"type": "roomwise/automation/create", "name": "Mine"})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"
    r = await ask(ws, {"type": "roomwise/automation/create", "rows": [{"kind": "when"}], "name": "Mine"})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_steps_view_words_draft_rows(hass, rw_two_motion_lights, hass_ws_client):
    hass.states.async_set("light.a", "off", {"friendly_name": "Toilet LED"})
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/steps/view", "rows": [row_to_dict(x) for x in OWN_ROWS]})
    steps = r["result"]["steps"]
    assert [s["kw"] for s in steps] == ["WHEN", "THEN"]
    assert [p["text"] for p in steps[1]["parts"]] == ["Toilet LED", "on"]
    assert steps[1]["parts"][0]["edit"] == {"id": "t", "path": "action/targets", "kind": "entities", "role": "light"}
    r = await ask(ws, {"type": "roomwise/steps/view", "rows": [{"kind": "when"}]})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_saving_settings_keeps_house_values_in_overrides(hass, rw_stairs_v2, hass_ws_client):
    """The page shows a value the automation has in its overrides (night brightness) in its form;
    saving it back keeps it in the overrides only. (0.3: on 0.2's staircase, whose night level is a
    house-linked setting; version 3's lights carry their own levels.)"""
    rw_stairs = rw_stairs_v2
    a0 = rw_stairs.config.automations[STAIRS.id]
    await rw_stairs.coordinator.async_put_automation(replace(a0, overrides={"brightness": {"night": 5}}))
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id,
                       "form": {"night_pct": 5, "evening_pct": None, "window_s": 35},
                       "overrides": {"brightness": {"night": 5}}})
    assert r["result"] == {"ok": True}
    a = rw_stairs.config.automations[STAIRS.id]
    assert a.recipe.form["night_pct"] is None and a.recipe.form["window_s"] == 35
    assert dict(a.overrides) == {"brightness": {"night": 5}}
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id,
                       "form": {"night_pct": 7}, "overrides": {"brightness": {"night": 5}}})
    a = rw_stairs.config.automations[STAIRS.id]
    assert a.recipe.form["night_pct"] is None and dict(a.overrides) == {"brightness": {"night": 7}}
    # with no override, a value of its own goes in the form, as before
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id,
                       "form": {"evening_pct": 40}, "overrides": {"brightness": {"night": 7}}})
    a = rw_stairs.config.automations[STAIRS.id]
    assert a.recipe.form["evening_pct"] == 40 and dict(a.overrides) == {"brightness": {"night": 7}}


async def test_enable_turning_old_off_and_disable(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/enable", "automation_id": PANTRY, "turn_old_off": True})
    assert r["result"] == {"ok": True} and rw_with_old.config.automations[PANTRY].enabled
    assert hass.states.get("automation.pantry_light").state == "off"
    r = await ask(ws, {"type": "roomwise/automation/disable", "automation_id": PANTRY, "turn_old_on": True})
    assert r["result"] == {"ok": True} and not rw_with_old.config.automations[PANTRY].enabled
    assert hass.states.get("automation.pantry_light").state == "on"


async def test_delete_turns_nothing_off(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/automation/enable", "automation_id": PANTRY, "turn_old_off": True})
    hass.states.async_set("light.pantry_light", "on")
    r = await ask(ws, {"type": "roomwise/automation/delete", "automation_id": PANTRY})
    assert r["result"] == {"ok": True, "ids": []} and PANTRY not in rw_with_old.config.automations
    assert PANTRY not in rw_with_old.runtime.runs
    assert hass.states.get("automation.pantry_light").state == "off"   # the old one untouched
    assert hass.states.get("light.pantry_light").state == "on"


# --- gentle curtains: the carry-overs ----------------------------------------------------------

def _ids(hass):
    reg = er.async_get(hass)
    return (reg.async_get_entity_id("cover", "roomwise", f"roomwise_gentle_{GC}"),
            reg.async_get_entity_id("cover", "gentle_cover", ENTRY_ID))


async def test_delete_gives_the_ids_back_and_removes_its_cover(hass, rw_gentle_import, gentle_cover_entry, hass_ws_client):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (OLD, f"{OLD}_gentle_cover")
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/delete", "automation_id": GC})
    await hass.async_block_till_done()
    assert r["result"] == {"ok": True, "ids": []}
    assert _ids(hass) == (None, OLD) and rw_gentle_import.config.taken_ids == {}
    assert hass.states.get(GENTLE) is None
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is not None   # the old room untouched


async def test_uninstall_gives_the_ids_back(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    await hass.config_entries.async_remove(rw_gentle_import.entry.entry_id)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id("cover", "gentle_cover", ENTRY_ID) == OLD


async def test_saving_mid_move_stops_the_move_first(hass, rw_gentle, hass_ws_client):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    mem = rw_gentle.runtime.runs[GC].memory["gentle.move"]
    assert mem.get("plan")
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": GC, "form": {"open_min": 30}})
    assert r["result"] == {"ok": True}
    run = rw_gentle.runtime.runs[GC]
    assert not run.memory["gentle.move"].get("plan") and "gentle.move:next" not in run.timers
    assert rw_gentle.config.automations[GC].recipe.form["open_min"] == 30


def test_gentle_rooms_leaves_out_a_room_without_its_gentle_curtain():
    entries = [{"entry_id": "e1", "title": "Bedroom", "data": {"covers": ["cover.a"]}, "options": {"gentle_enabled": False}},
               {"entry_id": "e2", "title": "Office", "data": {"covers": ["cover.b"]}, "options": {}}]
    assert gentle_rooms(entries, lambda title, covers: None) == {"office": "e2"}


# --- house and lights --------------------------------------------------------------------------

async def test_house_get_and_save(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/house/get"})
    assert r["result"]["house"] == HOUSE_DICT and r["result"]["lights"] == {}
    r = await ask(ws, {"type": "roomwise/house/save", "house": {**HOUSE_DICT, "off_after_s": 90}})
    assert r["result"] == {"ok": True} and rw.config.house.off_after_s == 90


async def test_lights_save(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/lights/save", "entity": "light.a", "steps": [10, 50, 100],
                       "start_low": {"night": False}})
    assert r["result"] == {"ok": True}
    assert rw.config.lights["light.a"] == {"steps": [10, 50, 100], "start_low": {"night": False}}
    r = await ask(ws, {"type": "roomwise/lights/save", "entity": "light.a", "steps": [10]})
    assert r["result"] == {"errors": {"steps": "2 to 6 steps."}}
    r = await ask(ws, {"type": "roomwise/lights/save", "entity": "light.a", "steps": None, "start_low": None})
    assert r["result"] == {"ok": True} and "light.a" not in rw.config.lights


# --- recipes, activity, trips ------------------------------------------------------------------

async def test_recipes_are_tiles(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/recipes"})
    tiles = {t["id"]: t for t in r["result"]["tiles"]}
    assert tiles["motion_light"]["name"] == "Motion light" and tiles["motion_light"]["tile"]
    assert {"staircase", "wall_switch", "gentle_curtains", "fan"} <= set(tiles)
    # a New automation draft starts from each field's default; house-linked ones say which setting
    fields = {f["key"]: f for f in tiles["staircase"]["fields"]}
    assert fields["window_s"] == {"key": "window_s", "kind": "seconds", "default": 30, "house_key": None}
    # 0.3: the staircase's levels are in its lights by time of day; the motion light's times follow the house
    assert fields["down_lights"]["default"] == {} and "evening_pct" not in fields
    assert {f["key"]: f for f in tiles["motion_light"]["fields"]}["off_after_s"]["house_key"] == "off_after_s"


async def test_activity_days_and_foot(hass, rw, hass_ws_client):
    from custom_components.roomwise.activity import Entry

    rw.history.add(Entry(T0 - timedelta(minutes=5), "echo_auto", "House", "Light A turned on", "Echo", "x.", key=True))
    rw.history.add(Entry(T0 - timedelta(minutes=4), "echo_auto", "House", "Routine", "Echo", "y.", key=False))
    rw.history.add(Entry(T0 - timedelta(days=1), "echo_auto", "House", "Yesterday's", "Echo", "z.", key=True))
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/activity", "everything": False})
    days = r["result"]["days"]
    assert [d["day"] for d in days] == ["Today", "Yesterday"] and [x["what"] for x in days[0]["rows"]] == ["Light A turned on"]
    assert r["result"]["foot"] == "1 routine entry left out · Everything shows them."
    yesterday = (T0 - timedelta(days=1)).astimezone(ZoneInfo(TZ_NAME)).date().isoformat()
    r = await ask(ws, {"type": "roomwise/activity", "everything": True, "day": yesterday})
    assert [d["day"] for d in r["result"]["days"]] == ["Yesterday"]


async def test_trips(hass, rw_stairs, hass_ws_client):
    rw_stairs.history.add_trip(STAIRS.id, {"at": T0 - timedelta(hours=1), "dir": "up", "s": 6.0, "m": 1.2})
    rw_stairs.history.add_trip(STAIRS.id, {"at": T0 - timedelta(hours=2), "dir": "down", "s": 12.0})
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/trips", "automation_id": STAIRS.id, "hours": 24})
    res = r["result"]
    assert res["summary"] == "1 up, 1 down, 0 at one end only"
    assert len(res["dots"]) == 2 and len(res["rows"]) == 2
    assert res["calibration"].startswith("With 2.6 m at the bottom: no trip missed")


# --- pickers and switches ----------------------------------------------------------------------

async def test_candidates_by_role(hass, rw, hass_ws_client):
    ar.async_get(hass).async_create("Pantry")
    hass.states.async_set("binary_sensor.pantry_motion", "off", {"device_class": "motion", "friendly_name": "Pantry Motion"})
    hass.states.async_set("binary_sensor.door", "off", {"device_class": "door"})
    hass.states.async_set("sensor.bath_humidity", "50", {"device_class": "humidity"})
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/candidates", "role": "presence"})
    assert [e["entity_id"] for e in r["result"]["entities"]] == ["binary_sensor.pantry_motion"]
    assert r["result"]["entities"][0]["name"] == "Pantry Motion"
    assert {"area_id": "pantry", "name": "Pantry"} in r["result"]["areas"]
    r = await ask(ws, {"type": "roomwise/candidates", "role": "humidity"})
    assert [e["entity_id"] for e in r["result"]["entities"]] == ["sensor.bath_humidity"]
    r = await ask(ws, {"type": "roomwise/candidates", "role": "light"})
    assert [e["entity_id"] for e in r["result"]["entities"]] == ["light.a", "light.b"]
    r = await ask(ws, {"type": "roomwise/candidates", "role": "nope"})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_candidates_switches_are_z2m_devices(hass, rw_switch, z2m_switch, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/candidates", "role": "switch"})
    assert r["result"]["devices"] == [{"device_id": z2m_switch.id, "name": "Office Switch", "topic": TOPIC, "area": None}]


async def test_switch_buttons(hass, rw_switch, z2m_switch, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/switch/buttons", "device_id": z2m_switch.id})
    assert r["result"]["topic"] == TOPIC
    assert {"button": "Top left", "click": "single", "payload": "single_left", "label": "Top left, single"} in r["result"]["buttons"]


async def test_switch_listen_pushes_each_press(hass, rw_switch, z2m_switch, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/switch/listen", "device_id": z2m_switch.id})
    assert r["success"] is True
    async_fire_mqtt_message(hass, TOPIC, "double_left")
    await hass.async_block_till_done()
    ev = await recv(ws)
    assert ev["type"] == "event" and ev["event"]["button"] == "Top left" and ev["event"]["click"] == "double"
    assert ev["event"]["at"]


# --- the final review: nothing that can't run is stored (C1), quick bounds (M2) -------------------

async def test_save_refuses_a_wrong_typed_form_value_and_stores_nothing(hass, rw_stairs, hass_ws_client):
    """A cleared number box sends "": refused by its field, the stored form unchanged."""
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id, "form": {"off_after_s": "10"}})
    assert r["result"] == {"errors": {"off_after_s": "Has to be a number."}}
    assert rw_stairs.config.automations[STAIRS.id].recipe.form["off_after_s"] == 10
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id,
                       "form": {"lights": "light.a", "top": 5, "window_s": 0}})
    assert r["result"] == {"errors": {"lights": "Pick them from the list.", "top": "Pick one from the list.",
                                      "window_s": "Can't be less than 1."}}


async def test_save_drops_keys_the_recipe_has_not(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": STAIRS.id, "form": {"window_s": 35, "nope": 1}})
    assert r["result"] == {"ok": True}
    form = rw_stairs.config.automations[STAIRS.id].recipe.form
    assert form["window_s"] == 35 and "nope" not in form


async def test_create_refuses_a_wrong_typed_form_value(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "fan", "form": {"after_s": True}, "name": "Fan"})
    assert r["result"] == {"errors": {"after_s": "Has to be a number."}}
    assert "fan" not in rw.config.automations


BAD_PRESENCE = [{"id": "w", "kind": "when", "triggers": [{"kind": "state", "entity": "binary_sensor.toilet", "to": "on"}]},
                {"id": "p", "kind": "block", "block": "presence_light", "settings": {"sensors": 5}}]


async def test_rows_whose_block_can_not_run_are_refused(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "rows": BAD_PRESENCE})
    assert list(r["result"]["errors"]) == ["p"]
    assert r["result"]["errors"]["p"].startswith("This step can't run as set")
    assert rw_two_motion_lights.config.automations["toilet_light"].recipe is not None
    r = await ask(ws, {"type": "roomwise/automation/create", "rows": BAD_PRESENCE, "name": "Mine"})
    assert list(r["result"]["errors"]) == ["p"] and "mine" not in rw_two_motion_lights.config.automations


async def test_a_trigger_entity_that_is_a_list_is_a_row_error(hass, rw_two_motion_lights, hass_ws_client):
    ws = await hass_ws_client(hass)
    rows = [{"id": "w", "kind": "when", "triggers": [{"kind": "state", "entity": ["binary_sensor.toilet"], "to": "on"}]},
            {"id": "t", "kind": "then", "action": {"kind": "light_on", "targets": ["light.a"]}}]
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "toilet_light", "rows": rows})
    assert list(r["result"]["errors"]) == ["w"]


async def test_quick_refuses_true_zero_and_out_of_range(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    for field, value in (("window_s", True), ("window_s", 0), ("lights.night", 101)):  # 0.3: night_pct → lights.night
        r = await ask(ws, {"type": "roomwise/automation/quick", "automation_id": STAIRS.id, "field": field, "value": value})
        assert "errors" in r.get("result", {}) or r["success"] is False, (field, value)
    assert rw_stairs.config.automations[STAIRS.id].recipe.form["window_s"] == 30


async def test_trips_of_an_own_copy(hass, rw_stairs, hass_ws_client):
    """Final review I6: trips belong to the Direction block, so Edit steps keeps them."""
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/automation/edit_steps", "automation_id": STAIRS.id})
    rw_stairs.history.add_trip(STAIRS.id, {"at": T0 - timedelta(hours=1), "dir": "up", "s": 6.0, "m": 1.2})
    r = await ask(ws, {"type": "roomwise/trips", "automation_id": STAIRS.id, "hours": 24})
    assert r["result"]["summary"] == "1 up, 0 down, 0 at one end only"


# --- the final review: everything configurable (I8), uninstall (I9), Settings (M1, M3), history (M4) --

async def test_save_moves_the_room_and_what_it_replaces(hass, rw_with_old, hass_ws_client):
    ar.async_get(hass).async_create("Kitchen")
    hass.states.async_set("automation.fan_test", "off", {"friendly_name": "Fan test"})
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": PANTRY, "area_id": "kitchen",
                       "replaces": ["automation.pantry_light", "automation.fan_test"]})
    assert r["result"] == {"ok": True}
    a = rw_with_old.config.automations[PANTRY]
    assert a.area_id == "kitchen" and [x.name for x in a.replaces] == ["Pantry Light", "Fan test"]
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": PANTRY, "area_id": "attic",
                       "replaces": ["light.a"]})
    assert set(r["result"]["errors"]) == {"area_id", "replaces"}
    assert rw_with_old.config.automations[PANTRY].area_id == "kitchen"


async def test_a_replaced_old_one_still_on_is_refused_while_on(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/automation/enable", "automation_id": PANTRY, "turn_old_off": True})
    hass.states.async_set("automation.fan_test", "on", {"friendly_name": "Fan test"})
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": PANTRY,
                       "replaces": ["automation.pantry_light", "automation.fan_test"]})
    assert r["result"]["errors"]["replaces"].startswith("‘Fan test’ is still on")


async def test_create_with_what_it_replaces(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "fan", "name": "Fan",
                       "form": {"fan": "light.a"}, "replaces": ["automation.pantry_light"]})
    assert rw_with_old.config.automations[r["result"]["id"]].replaces[0].id == "automation.pantry_light"
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "fan", "name": "Fan", "area_id": "attic"})
    assert r["result"] == {"errors": {"area_id": "There is no such room in Home Assistant."}}


async def test_candidates_take_a_sensor_with_no_device_class(hass, rw, hass_ws_client):
    hass.states.async_set("binary_sensor.mmwave", "off")
    hass.states.async_set("binary_sensor.door", "off", {"device_class": "door"})
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/candidates", "role": "presence"})
    ids = [e["entity_id"] for e in r["result"]["entities"]]
    assert "binary_sensor.mmwave" in ids and "binary_sensor.door" not in ids


async def test_uninstall_removes_the_stores(hass, rw, hass_storage):
    await hass.config_entries.async_remove(rw.entry.entry_id)
    await hass.async_block_till_done()
    assert not {"roomwise", "roomwise.runtime", "roomwise.history"} & set(hass_storage)


async def test_house_save_keeps_what_it_does_not_name(hass, rw, hass_ws_client):
    await rw.coordinator.async_set_house(replace(rw.config.house, off_after_s=90))
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/house/save", "house": {"steps": [10, 50, 100]}})
    assert r["result"] == {"ok": True}
    assert rw.config.house.off_after_s == 90 and rw.config.house.steps == (10, 50, 100)
    r = await ask(ws, {"type": "roomwise/house/save", "house": {"silent_min": 0}})
    assert r["result"] == {"errors": {"silent_min": "At least 1 minute."}}


async def test_lights_save_takes_only_a_light(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    for entity in ("switch.a", "light.nope"):
        r = await ask(ws, {"type": "roomwise/lights/save", "entity": entity, "steps": [10, 50]})
        assert list(r["result"]["errors"]) == ["entity"]
    assert rw.config.lights == {}


async def test_trips_hours_are_bounded(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/trips", "automation_id": STAIRS.id, "hours": -1})
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_delete_forgets_its_history(hass, rw, hass_ws_client):
    from custom_components.roomwise.activity import Entry

    rw.history.add(Entry(T0 - timedelta(minutes=5), "echo_auto", "House", "Light A turned on", "Echo", "x.", key=True))
    rw.history.add_trip("echo_auto", {"at": T0 - timedelta(hours=1), "dir": "up"})
    ws = await hass_ws_client(hass)
    await ask(ws, {"type": "roomwise/automation/delete", "automation_id": "echo_auto"})
    assert rw.history.entries(T0 - timedelta(days=1), T0 + timedelta(days=1), "echo_auto") == []
    assert rw.history.trips("echo_auto", T0 - timedelta(days=1), T0 + timedelta(days=1)) == []


# --- My recipes ------------------------------------------------------------------------------

async def test_recipes_lists_mine_and_the_library(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipes"}))["result"]
    mine = {x["id"]: x for x in r["mine"]}
    assert mine["staircase"] == {"id": "staircase", "name": "Staircase", "sub": "used by 1 automation", "update": False,
                                 "used_by": [STAIRS.name], "own_steps": []}
    lib = {x["id"]: x for x in r["library"]}
    assert lib["staircase"]["added"] is True and lib["fan"]["added"] is False and lib["fan"]["sub"]
    assert {"staircase", "fan", "motion_light"} <= {t["id"] for t in r["tiles"]}


async def test_recipe_get_check_complete(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]
    assert r["file"] == "roomwise/recipes/staircase.yaml" and r["text"].startswith("recipe: staircase")
    assert r["problems"] == [] and r["used_by"] == [STAIRS.name] and r["update"] is None
    assert r["sections"][0]["key"] == "sensors" and "bottom" in r["sections"][0]["inputs"]
    assert r["inputs"][0]["key"] == "bottom" and r["template_steps"][0]["id"] == "stairs.when"
    assert "does" in r["words"]
    bad = (await ask(ws, {"type": "roomwise/recipe/check", "recipe_id": "staircase", "text": "recipe: staircase\ninputs: [oops"}))
    assert bad["result"]["problems"][0]["line"] == 2
    text = "recipe: x\nname: X\ninputs:\n  top: {type: motion sensor}\nsteps:\n  - id: x.1\n    when:\n      - {sensor: $t"
    sug = (await ask(ws, {"type": "roomwise/recipe/complete", "text": text, "line": 8, "col": len("      - {sensor: $t")}))
    assert [s["text"] for s in sug["result"]["suggestions"]][:1] == ["$top"]
    missing = await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "nope"})
    assert missing["error"]["code"] == "not_found"


async def test_recipe_get_gives_the_tabs_their_model(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]
    assert r["model"]["inputs"][0]["key"] == "bottom" and r["model"]["steps"][0]["id"] == "stairs.when"
    assert r["labels"]["down_lights"] == "Going down · Lights"
    block = next(s for s in r["steps"] if s["kw"] == "BLOCK")
    assert {"text": "The other sensor within", "cls": "chip ph"}.items() <= next(
        p for p in block["parts"] if p["cls"] == "chip ph").items()
    assert r["preview_of"] == STAIRS.name and any(p["cls"].startswith("chip") for p in r["preview"])


async def test_recipe_dump_writes_the_model_as_the_file_tab_shows_it(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    got = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]
    m = got["model"]
    m["inputs"].append({"key": "extra_s", "kind": "seconds", "default": 5, "label": "Extra", "section": "stairs"})
    r = (await ask(ws, {"type": "roomwise/recipe/dump", "recipe_id": "staircase", "model": m}))["result"]
    assert "  extra_s:" in r["text"] and r["problems"] == [] and r["model"]["inputs"][-1]["key"] == "extra_s"
    assert r["steps"] and r["sections"][1]["inputs"][-1] == "extra_s"
    # a Steps-tab edit, then the text checked: a setting that isn't one is a problem, not an error
    r = (await ask(ws, {"type": "roomwise/recipe/dump", "recipe_id": "staircase", "model": m,
                        "op": {"op": "set", "row_id": "stairs.direction", "path": "settings/window_s", "value": "$nope"}}))["result"]
    assert r["problems"] and r["model"]["steps"][3]["with"]["window_s"] == "$nope" and "steps" not in r
    r = (await ask(ws, {"type": "roomwise/recipe/dump", "recipe_id": "staircase", "model": m,
                        "op": {"op": "remove", "row_id": "nope"}}))["result"]
    assert r == {"errors": {"op": "That step isn’t in the recipe any more."}}


async def test_recipe_add_and_new(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    assert (await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": "fan"}))["result"] == {"id": "fan"}
    assert (await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": "fan"}))["result"] == {"id": "fan_2"}
    r = await ask(ws, {"type": "roomwise/recipe/new", "name": "Landing", "from_automation": STAIRS.id})
    assert r["result"] == {"id": "landing"} and rw_stairs.coordinator.book.mine["landing"].steps[0]["id"] == "stairs.when"
    assert (await ask(ws, {"type": "roomwise/recipe/new", "name": " "}))["result"] == {"errors": {"name": "Give it a name."}}


# --- editing a recipe reaches its automations -------------------------------------------------

async def ws_now(hass, hass_ws_client, hass_admin_user):
    """A client whose token is made at the (frozen) time now: these tests move the clock by hours."""
    from pytest_homeassistant_custom_component.common import CLIENT_ID

    refresh = await hass.auth.async_create_refresh_token(hass_admin_user, CLIENT_ID)
    return await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


def _without_down_branch(text: str) -> str:
    """The staircase file with no "down" branch (the kitchen light going down goes)."""
    lines = text.splitlines(keepends=True)
    start = next(i for i, x in enumerate(lines) if x.strip() == "down:")
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("one_end:"))
    return "".join(lines[:start] + lines[end:])


@pytest.fixture
async def rw_stairs_running(hass, hass_storage, freezer):
    """The e2e staircase at night, just after someone went down: the kitchen light on, held, its
    timed off pending."""
    from .test_e2e_staircase import _start as stairs_start, at_night, down_trip, staircase

    rt = await stairs_start(hass, hass_storage, freezer, staircase())
    at_night(freezer)
    await down_trip(hass, freezer)
    aid = next(iter(rt.config.automations))
    assert "act:light.kitchen_led" in rt.runtime.runs[aid].pending
    assert aid in rt.coordinator.holds.holders("light.kitchen_led")
    hass.data["roomwise_test_calls"].clear()
    return rt


async def test_dropped_row_cancels_timers_and_releases_holds(hass, hass_ws_client, hass_admin_user, rw_stairs_running):
    from .conftest import calls

    rt = rw_stairs_running
    aid = next(iter(rt.config.automations))
    text = _without_down_branch(rt.coordinator.book.texts["staircase"])
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "staircase", "text": text, "confirm": True})
    assert r["result"]["ok"] is True and r["result"]["changed"] == [aid]
    run = rt.runtime.runs[aid]
    assert "act:light.kitchen_led" not in run.pending and "act:light.staircase_led" in run.pending  # the stairs' off stays
    assert rt.coordinator.holds.holders("light.kitchen_led") == () and calls(hass, "light", "turn_off") == []
    assert aid in rt.coordinator.holds.holders("light.staircase_led")
    assert "down" not in rt.coordinator.rows_of(rt.config.automations[aid])[-1].branches


async def test_save_without_confirm_asks_first(hass, hass_ws_client, hass_admin_user, rw_stairs):
    book = rw_stairs.coordinator.book
    v1 = book.texts["staircase"]
    v2 = v1.replace("  window_s:", "  extra_s:          {type: seconds, default: 5, label: Extra, section: stairs}\n  window_s:", 1)
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "staircase", "text": v2, "confirm": False}))["result"]
    assert r["count"] == 1 and r["confirm"].startswith("Save Staircase?") and r["button"] == "Save and update 1 automation"
    assert book.path("staircase").read_text(encoding="utf-8") == v1
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "staircase", "text": v2, "confirm": True}))["result"]
    assert r["ok"] is True and book.path("staircase").read_text(encoding="utf-8") == v2
    assert rw_stairs.config.automations[STAIRS.id].recipe.form["extra_s"] == 5


async def test_save_with_a_problem_writes_nothing(hass, hass_ws_client, hass_admin_user, rw_stairs):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "staircase", "text": "recipe: staircase\nname: [",
                        "confirm": True}))["result"]
    assert r["problems"][0]["line"] == 2 and "ok" not in r


async def test_save_refused_while_a_power_cycle_it_drops_is_mid_way(hass, hass_ws_client, hass_admin_user, hass_storage, freezer):
    from .test_upgrade import load_fixture, saved_at

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1"))
    rt = await start(hass)
    rt.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"]["in_progress"] = True
    text = rt.coordinator.book.texts["recovery"]
    cut = text.index("  - id: recovery.block")
    without = text[:cut] + text[text.index("words:"):]
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "recovery", "text": without, "confirm": True})
    assert r["error"]["code"] == "busy" and r["error"]["message"].startswith("Boiler recovery is in the middle of a power-cycle")
    assert rt.coordinator.book.texts["recovery"] == text


async def test_a_hand_edit_waits_for_a_power_cycle(hass, hass_storage, freezer):
    import os

    from .test_upgrade import load_fixture, saved_at

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1"))
    rt = await start(hass)
    co = rt.coordinator
    rt.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"]["in_progress"] = True
    text = co.book.texts["recovery"]
    cut = text.index("  - id: recovery.block")
    path = co.book.path("recovery")
    path.write_text(text[:cut] + text[text.index("words:"):], encoding="utf-8")
    t = path.stat().st_mtime + 5
    os.utime(path, (t, t))
    await co.async_check_recipes()
    assert any(r.id == "recovery.block" for r in co.rows_of(rt.config.automations["fixture_boiler_recovery"]))
    rt.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"]["in_progress"] = False
    await co.async_check_recipes()
    assert not any(r.id == "recovery.block" for r in co.rows_of(rt.config.automations["fixture_boiler_recovery"]))


async def test_update_take_and_keep(hass, hass_ws_client, hass_admin_user, rw_stairs, monkeypatch):
    from custom_components.roomwise.recipes import LIBRARY
    from custom_components.roomwise.recipes.fileformat import parse

    lib = LIBRARY["staircase"]
    v2, _ = parse(lib.text.replace(f"version: {lib.version}", f"version: {lib.version + 1}"), "staircase")
    monkeypatch.setitem(LIBRARY, "staircase", v2)
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    assert {x["id"]: x["update"] for x in (await ask(ws, {"type": "roomwise/recipes"}))["result"]["mine"]}["staircase"]
    assert (await ask(ws, {"type": "roomwise/recipe/update", "recipe_id": "staircase", "take": False}))["result"] == {"ok": True}
    assert rw_stairs.coordinator.book.updates() == {}
    rw_stairs.config.dismissed_updates.clear()
    r = (await ask(ws, {"type": "roomwise/recipe/update", "recipe_id": "staircase", "take": True}))["result"]
    assert r["ok"] is True and rw_stairs.coordinator.book.mine["staircase"].from_ == ("staircase", lib.version + 1)
    assert rw_stairs.config.automations[STAIRS.id].recipe.version == lib.version + 1


@pytest.fixture
async def rw_two_stairs(hass, hass_storage, freezer):
    other = replace(STAIRS, id="landing", name="Landing")
    config_storage(hass_storage, STAIRS, other)
    freezer.move_to(T0)
    for sensor in ("binary_sensor.stairs_bottom", "binary_sensor.stairs_top"):
        hass.states.async_set(sensor, "off")
    return await start(hass)


async def test_make_setting_own_copy_leaves_recipe(hass, hass_ws_client, hass_admin_user, rw_two_stairs):
    book = rw_two_stairs.coordinator.book
    before = book.path("staircase").read_text(encoding="utf-8")
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    msg = {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when", "to": "own",
           "input": {"key": "top_max_m", "kind": "metres", "label": "Top sensor counts within"}}
    hass.states.async_set("sensor.stairs_top_distance", "1.0", {"device_class": "distance", "unit_of_measurement": "m"})
    # a distance limit needs its distance sensor: alone it is refused, and nothing changes
    r = await ask(ws, {**msg, "path": "triggers/1/within_m", "value": 1.5})
    assert list(r["result"]["errors"]) == ["stairs.when"] and rw_two_stairs.config.automations[STAIRS.id].recipe is not None
    assert (await ask(ws, {**msg, "path": "triggers/1/distance", "value": "sensor.stairs_top_distance"}))["result"] == {"ok": True}
    r = await ask(ws, {**msg, "path": "triggers/1/within_m", "value": 1.5})
    assert r["result"] == {"ok": True}
    a = rw_two_stairs.config.automations[STAIRS.id]
    assert a.recipe is None and a.made_from == "staircase" and a.rows[0].triggers[1].within_m == 1.5
    assert rw_two_stairs.config.automations["landing"].recipe is not None
    assert book.path("staircase").read_text(encoding="utf-8") == before


async def test_make_setting_in_the_recipe(hass, hass_ws_client, hass_admin_user, rw_two_stairs):
    book = rw_two_stairs.coordinator.book
    msg = {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when",
           "path": "triggers/0/to", "value": "on", "to": "recipe",
           "input": {"key": "bottom_to", "kind": "text", "label": "Bottom counts at", "section": "sensors"}}
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, msg))["result"]
    assert r["ok"] is True  # the other one's rows don't change (it gets "on" as its default): nothing to ask
    autos = rw_two_stairs.config.automations
    assert autos[STAIRS.id].recipe.form["bottom_to"] == "on" and autos["landing"].recipe.form["bottom_to"] == "on"
    assert "$bottom_to" in book.path("staircase").read_text(encoding="utf-8")
    r = (await ask(ws, msg))["result"]
    assert r["errors"]["input"].startswith("There’s already a setting")


async def test_make_setting_in_the_recipe_asks_when_others_change(hass, hass_ws_client, hass_admin_user, rw_two_stairs):
    msg = {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when",
           "path": "triggers/0/from_", "value": "unavailable", "to": "recipe",
           "input": {"key": "bottom_from", "kind": "text", "label": "Bottom counts from", "section": "sensors"}}
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, msg))["result"]
    assert r["count"] == 2 and "Landing" in r["confirm"]  # Landing's bottom trigger would change: asked first
    r = (await ask(ws, {**msg, "confirm": True}))["result"]
    autos = rw_two_stairs.config.automations
    assert r["ok"] is True and autos[STAIRS.id].recipe.form["bottom_from"] == "unavailable"
    assert rw_two_stairs.coordinator.rows_of(autos["landing"])[0].triggers[0].from_ == "unavailable"


# --- 0.2 Task 22: the File tab's editor --------------------------------------------------------

async def test_check_gives_line_and_suggestion(hass, rw_stairs, hass_ws_client):
    from .test_recipe_file import CANVAS_EDITOR_TEXT
    minuets_words = ("“minuets” isn’t a kind of setting. Did you mean minutes? "
                     "Kinds: seconds, minutes, metres, percent, lights, motion sensor, …")
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipe/check", "recipe_id": "staircase", "text": CANVAS_EDITOR_TEXT}))["result"]
    assert r["problems"][0] == {"line": 8, "text": minuets_words, "suggestion": "minutes", "severity": "error"}
    assert "model" not in r   # a file that doesn't read leaves the other tabs as they were


async def test_check_of_a_good_text_gives_the_tabs_its_model(hass, rw_stairs, hass_ws_client):
    ws = await hass_ws_client(hass)
    text = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]["text"]
    text = text.replace("name: Staircase", "name: Stairs", 1)
    r = (await ask(ws, {"type": "roomwise/recipe/check", "recipe_id": "staircase", "text": text}))["result"]
    assert r["problems"] == [] and r["model"]["name"] == "Stairs" and r["steps"]


# --- 0.2 Task 23: an input added to the recipe is "New" on Settings until the automation is saved ----

async def test_a_new_recipe_input_is_new_until_each_automation_is_saved(hass, hass_ws_client, hass_admin_user, rw_two_stairs):
    msg = {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when",
           "path": "triggers/0/to", "value": "on", "to": "recipe",
           "input": {"key": "bottom_to", "kind": "text", "label": "Bottom counts at", "section": "sensors"}}
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    assert (await ask(ws, msg))["result"]["ok"] is True
    config = rw_two_stairs.config
    assert config.new_inputs == {"landing": ["bottom_to"]}   # the one it was made from set it itself
    landing = config.automations["landing"]
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "landing", "name": landing.name,
                       "area_id": landing.area_id, "form": dict(landing.recipe.form)})
    assert r["result"] == {"ok": True} and config.new_inputs == {}


async def test_quick_sets_the_level_of_every_stair_light_that_night(hass, rw_stairs, hass_ws_client):
    """0.3: the staircase's "night" stepper is its lights' night level (lights by time of day)."""
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/quick", "automation_id": STAIRS.id, "field": "lights.night", "value": 15})
    assert r["result"] == {"ok": True}
    lights = rw_stairs.config.automations[STAIRS.id].recipe.form["lights"]
    assert lights["night"]["levels"] == {"light.a": 15} and "levels" not in lights["evening"]


def test_quick_changes_only_the_lights_at_the_shared_level():
    """0.3: a light with a level of its own that differs is left alone (a stale stepper never flattens it)."""
    from custom_components.roomwise.websocket import _quick_value
    a = replace(STAIRS, recipe=replace(STAIRS.recipe, form={**STAIRS.recipe.form, "lights": {
        "night": {"regular": [], "dimmable": ["light.a", "light.b", "light.c"], "levels": {"light.a": 30, "light.b": 60}}}}))
    new, err = _quick_value(a, {"unit": "%", "val": "30", "scale": 1}, "lights.night", 15)
    assert err is None
    # a (30) and c (no level of its own: follows the house, which the stepper showed as 30) change; b stays
    assert new.recipe.form["lights"]["night"]["levels"] == {"light.a": 15, "light.b": 60, "light.c": 15}


# --- 0.3: "Make an automation from it" survives a reload; zones renamed by id ---------------------

async def _recipes(ws) -> dict:
    r = await ask(ws, {"type": "roomwise/recipes"})
    return {x["id"]: x for x in r["result"]["library"]}


async def test_library_row_offers_make_after_reload(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    assert (await _recipes(ws))["watchdog"]["copy"] is None
    assert (await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": "watchdog"}))["result"]["id"] == "watchdog"
    assert (await _recipes(ws))["watchdog"]["copy"] == "watchdog"  # a new page reads it from the server
    r = await ask(ws, {"type": "roomwise/automation/create", "recipe": "watchdog", "area_id": None,
                       "form": {"entities": ["binary_sensor.fixture_door"]}, "name": "Door watch"})
    assert r["success"], r
    assert (await _recipes(ws))["watchdog"]["copy"] is None  # its copy is used now


async def test_the_newest_unused_copy_is_offered(hass, rw, hass_ws_client):
    ws = await hass_ws_client(hass)
    for _ in range(2):
        await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": "watchdog"})
    assert (await _recipes(ws))["watchdog"]["copy"] == "watchdog_2"


def _zones_tariff(*zones):
    from custom_components.roomwise.tariff_zones import Tariff
    return Tariff(True, zones, ("select.fixture_washer_monthly",))


@pytest.fixture
async def rw_two_zones(hass, hass_storage, freezer):
    """An enabled tariff of two zones (with ids) and an appliance that makes a monthly sensor per zone,
    so a rename takes helpers out and asks first."""
    from custom_components.roomwise.tariff_zones import Zone

    night = Zone("Night", 4.32, every_day=(("23:00", "07:00"),), id="z1")
    day = Zone("Day", 7.20, rest=True, id="z2")
    form = {"power": "sensor.fixture_plug_power", "energy": "sensor.fixture_plug_energy",
            "appliance_name": "Dryer", "monthly": True}
    config_storage(hass_storage, Automation("dryer", "Dryer", enabled=True, recipe=RecipeLink("appliance", 2, form)))
    hass_storage["roomwise"]["data"]["tariff"] = _zones_tariff(night, day).to_dict()
    hass.states.async_set("sensor.fixture_plug_power", "3")
    hass.states.async_set("sensor.fixture_plug_energy", "10.0")
    freezer.move_to(T0)
    rt = await start(hass)
    assert hass.states.get("sensor.dryer_monthly_night") is not None
    return rt, night.to_dict(), day.to_dict()


async def test_rename_and_reorder_never_asks_delete(hass, hass_ws_client, hass_admin_user, rw_two_zones):
    rt, night, day = rw_two_zones
    t = {**rt.config.tariff.to_dict(), "zones": [{**night, "name": "Cheap"}, {**day, "name": "Peak"}][::-1]}
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": t}))["result"]
    assert "Delete" not in r.get("confirm", "") and r.get("confirm", "").startswith("Rename the")
    assert "Rename the Night zone to Cheap?" in r["confirm"] and "Rename the Day zone to Peak?" in r["confirm"]


def test_renamed_zones_by_id_and_by_0_2_rule_without_ids():
    from custom_components.roomwise.tariff_zones import Zone
    from custom_components.roomwise.websocket import _renamed_zones

    a, b = Zone("Night", 4.0, every_day=(("23:00", "07:00"),), id="z1"), Zone("Day", 7.0, rest=True, id="z2")
    assert _renamed_zones((a, b), (replace(b, name="Peak"), replace(a, name="Cheap"))) == {"Night": "Cheap", "Day": "Peak"}
    assert _renamed_zones((a, b), (replace(b, name="Night"), replace(a, name="Day"))) == {"Night": "Day", "Day": "Night"}
    # a zone given a new id is a new zone, never the old one renamed
    assert _renamed_zones((a, b), (replace(a, name="Cheap", id="z3"), b)) == {}
    # no ids (0.2's page): the same place in a list of the same length, or the same hours
    a0, b0 = replace(a, id=""), replace(b, id="")
    assert _renamed_zones((a0, b0), (replace(a0, name="Cheap"), b0)) == {"Night": "Cheap"}


def test_zones_sent_without_ids_keep_the_ids_they_had():
    from custom_components.roomwise.tariff_zones import Zone
    from custom_components.roomwise.websocket import _renamed_zones, _zone_ids

    a, b = Zone("Night", 4.0, every_day=(("23:00", "07:00"),), id="z1"), Zone("Day", 7.0, rest=True, id="z2")
    after = (replace(a, name="Cheap", id=""), replace(b, id=""), Zone("Peak", 9.0, every_day=(("08:00", "09:00"),)))
    renamed = _renamed_zones((a, b), after)
    assert renamed == {"Night": "Cheap"}
    assert [z.id for z in _zone_ids((a, b), after, renamed)] == ["z1", "z2", "z3"]


# --- 0.3 Task 12: My blocks ------------------------------------------------------------------------

from .blockbooks import GOOD_TEXT as BLOCK_GOOD_TEXT  # noqa: E402
from .blockbooks import rw_books, rw_books_running_washer, ws_call, ws_error  # noqa: E402,F401 - fixtures

GO_RUNING_TEXT = BLOCK_GOOD_TEXT.replace("go: running,\n", "go: runing,\n", 1)
GO_RUNING_LINE = next(n for n, ln in enumerate(GO_RUNING_TEXT.splitlines(), 1) if "go: runing" in ln)


async def test_blocks_ws_lists_mine_and_library(hass, hass_ws_client, rw_books):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    assert {x["id"]: x["kind"] for x in r["library"]} == {"cycle_states": "states", "light_for_a_while": "steps"}
    assert r["mine"] == [] and not any(x["added"] for x in r["library"])
    subs = {x["id"]: x["sub"] for x in r["library"]}
    assert subs == {"cycle_states": "States idle, running and finished · gives started and finished",
                    "light_for_a_while": "Pick a light on, off after 1 min"}
    added = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/add", "block_id": "light_for_a_while"})
    assert added == {"id": "light_for_a_while"}
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    assert r["mine"] == [{"id": "light_for_a_while", "name": "Lights for a while", "kind": "steps",
                          "sub": "Pick a light on, off after 1 min · not used yet",
                          "used_by": {"recipes": [], "blocks": [], "automations": [], "own": []}, "update": False}]
    lib = {x["id"]: x for x in r["library"]}["light_for_a_while"]
    assert lib["added"] is True and lib["copy"] == "light_for_a_while"


async def test_blocks_ws_says_who_uses_a_block(hass, hass_ws_client, rw_books_running_washer):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    mine = {x["id"]: x for x in r["mine"]}["cycle_states"]
    assert mine["sub"] == "used by 1 recipe"
    assert mine["used_by"] == {"recipes": ["Washer cycle"], "blocks": [], "automations": ["Washer"], "own": []}
    assert {x["id"]: x["copy"] for x in r["library"]}["cycle_states"] is None


async def test_block_check_gives_line_and_suggestion(hass, hass_ws_client, rw_books):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/check", "block_id": "cycle_states",
                                             "text": GO_RUNING_TEXT})
    assert r["problems"][0]["suggestion"] == "running" and r["problems"][0]["line"] == GO_RUNING_LINE
    good = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/check", "block_id": "cycle_states",
                                                "text": BLOCK_GOOD_TEXT})
    assert good["problems"] == [] and [s["name"] for s in good["states"]] == ["idle", "running", "finished"]


async def test_block_get_gives_its_tabs(hass, hass_ws_client, rw_books_running_washer):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/get", "block_id": "cycle_states"})
    assert r["file"] == "roomwise/blocks/cycle_states.yaml" and r["text"] == BLOCK_GOOD_TEXT and r["problems"] == []
    assert r["kind"] == "states" and r["outputs"] == ["started", "finished"] and r["start"] == "idle"
    assert r["remember"] == {"started_at": None, "finished_at": None}
    states = {s["name"]: s for s in r["states"]}
    lines = BLOCK_GOOD_TEXT.splitlines()
    assert lines[states["finished"]["line"] - 1].strip() == "finished:" and states["idle"]["start"] is True
    assert states["finished"]["after"]["go"] == "idle" and states["running"]["ways"][0]["give"] == "finished"
    assert "go: finished" in lines[states["running"]["ways"][0]["line"] - 1]
    assert [i["key"] for i in r["inputs"]][:2] == ["power", "start_w"] and r["template_steps"] == []
    assert r["used_by"] == {"recipes": ["Washer cycle"], "blocks": [], "automations": ["Washer"], "own": []} and r["update"] is None
    missing = await ws_error(hass, hass_ws_client, {"type": "roomwise/block/get", "block_id": "nope"})
    assert missing["code"] == "not_found"


async def test_block_get_of_a_steps_block_gives_its_steps(hass, hass_ws_client, rw_books):
    await ws_call(hass, hass_ws_client, {"type": "roomwise/block/add", "block_id": "light_for_a_while"})
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/get", "block_id": "light_for_a_while"})
    assert r["kind"] == "steps" and r["states"] == [] and [s["id"] for s in r["template_steps"]] == ["on", "off"]
    # worded for the Steps tab, a give where the file has it
    assert [(s["kw"], s["ids"]) for s in r["steps"]] == [("THEN", ["on"]), ("THEN", ["off"]), ("gives", ["done"])]
    assert [(p["text"], p["cls"]) for p in r["steps"][2]["parts"]] == [("done", "chip")]
    assert r["labels"] == {"lights": "Lights", "for_s": "Off after"}


async def test_block_new_and_complete(hass, hass_ws_client, rw_books):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/new", "name": "Door chime", "kind": "states"})
    assert r == {"id": "door_chime"}
    assert rw_books.blocks.mine["door_chime"].start == "idle"
    empty = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/new", "name": " ", "kind": "steps"})
    assert empty == {"errors": {"name": "Give it a name."}}
    text = BLOCK_GOOD_TEXT.replace("go: idle}", "go: ")
    line = next(n for n, ln in enumerate(text.splitlines(), 1) if ln.rstrip().endswith("go:"))
    col = len(text.splitlines()[line - 1])
    sug = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/complete", "text": text, "line": line, "col": col})
    assert [s["text"] for s in sug["suggestions"]] == ["finished", "idle", "running"]
    nope = await ws_error(hass, hass_ws_client, {"type": "roomwise/block/add", "block_id": "nope"})
    assert nope["code"] == "not_found"


# --- 0.3.1: Tariff sync steps aside while the Electricity tariff is on ----------------------------

STEPS_ASIDE = "Replaced by Electricity tariff — delete it when you like"


@pytest.fixture
async def rw_sync(request, hass, hass_storage, freezer):
    """A Tariff sync automation and a tariff that is on (param True) or off (False)."""
    from custom_components.roomwise.tariff_zones import Zone

    sync = Automation("tariff_sync", "Tariff sync", enabled=False,
                      recipe=RecipeLink("tariff", 1, {"source": "binary_sensor.fixture_night", "selects": ["select.fixture_meter"]}))
    config_storage(hass_storage, sync)
    zones = (Zone("Night", 4.32, every_day=(("23:00", "07:00"),), id="z1"), Zone("Day", 7.2, rest=True, id="z2"))
    hass_storage["roomwise"]["data"]["tariff"] = replace(_zones_tariff(*zones), enabled=request.param, meters=("select.fixture_meter",)).to_dict()
    freezer.move_to(T0)
    return await start(hass)


async def _first_event(ws) -> dict:
    await ws.send_json_auto_id({"type": "roomwise/subscribe"})
    await recv(ws)  # the result
    return (await recv(ws))["event"]


@pytest.mark.parametrize("rw_sync", [True], indirect=True)
async def test_tariff_sync_is_hidden_while_the_tariff_is_on(hass, rw_sync, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipes"}))["result"]
    assert "tariff" not in {x["id"] for x in r["library"]} and "tariff" not in {t["id"] for t in r["tiles"]}
    assert {"watchdog", "ha_start"} <= {x["id"] for x in r["library"]}
    # the automation stays, says so on its row and on its screen, and nothing is deleted
    card = next(c for g in (await _first_event(ws))["areas"] for c in g["cards"] if c["id"] == "tariff_sync")
    assert card["replaced"] == STEPS_ASIDE
    detail = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "tariff_sync"}))["result"]
    assert detail["replaced"] == STEPS_ASIDE
    assert "tariff_sync" in rw_sync.config.automations


@pytest.mark.parametrize("rw_sync", [False], indirect=True)
async def test_tariff_sync_is_there_as_before_with_the_tariff_off(hass, rw_sync, hass_ws_client):
    ws = await hass_ws_client(hass)
    r = (await ask(ws, {"type": "roomwise/recipes"}))["result"]
    assert "tariff" in {x["id"] for x in r["library"]} and "tariff" in {t["id"] for t in r["tiles"]}
    card = next(c for g in (await _first_event(ws))["areas"] for c in g["cards"] if c["id"] == "tariff_sync")
    assert not card["replaced"]
    assert not (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "tariff_sync"}))["result"]["replaced"]


async def test_tariff_check_gives_overlaps_without_saving(hass, rw_two_zones, hass_ws_client):
    rt, night, day = rw_two_zones
    ws = await hass_ws_client(hass)
    peak = {"name": "Peak", "price": 9, "every_day": [["06:00", "08:00"]], "weekdays": [], "weekends": [], "rest": False}
    r = await ask(ws, {"type": "roomwise/tariff/check", "zones": [night, peak]})
    assert r["result"] == {"overlaps": ["Night and Peak both cover 06:00–07:00 on every day. Every minute belongs to one zone."]}
    assert [z.name for z in rt.config.tariff.zones] == ["Night", "Day"]
