"""0.3.3: an automation with its own steps follows its recipe again; the recipe's lists tell followers from
own-steps automations. Made-up ids throughout."""

from dataclasses import replace

import pytest

from custom_components.roomwise.model import automation_from_dict, automation_to_dict
from custom_components.roomwise.recipes import edit_steps, new_from_recipe, rows_of

from .blocktest import local
from .conftest import config_storage, start
from .stairs import v3
from .test_websocket import ask

FORM = {"bottom": "binary_sensor.stairs_low", "top": "binary_sensor.stairs_high", "lights": ["light.a"]}


def stairs(name):
    return replace(new_from_recipe("staircase", None, v3(FORM), name), enabled=True)


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, stairs("Staircase"), stairs("Landing"))
    freezer.move_to(local(2026, 12, 11, 20, 0))
    for eid in (FORM["bottom"], FORM["top"], "binary_sensor.stairs_mid"):
        hass.states.async_set(eid, "off")
    return await start(hass)


async def own(rw, aid):
    co = rw.coordinator
    a = co.config.automations[aid]
    await co.async_put_automation(edit_steps(a, co.config.house), keep_switch=True)
    return co.config.automations[aid]


def test_stored_form_survives_the_store():
    a = edit_steps(stairs("Staircase"), __import__("custom_components.roomwise.house", fromlist=["x"]).HouseSettings())
    assert a.made_from == "staircase" and a.made_from_form == stairs("x").recipe.form and a.made_from_version == 3
    assert automation_from_dict(automation_to_dict(a)) == a
    assert "made_from_form" not in automation_to_dict(stairs("Plain"))


async def test_follow_again_restores_the_recipe_link(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    form = dict(rw.config.automations["staircase"].recipe.form)
    a = await own(rw, "staircase")
    assert a.recipe is None
    r = await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "staircase"})
    assert r["result"] == {"ok": True}, r
    a = rw.config.automations["staircase"]
    assert a.recipe.id == "staircase" and dict(a.recipe.form) == form and a.rows == ()
    assert a.made_from is None and a.made_from_form is None and a.made_from_version is None
    assert rows_of(a, rw.config.house)  # builds from the form again


async def test_follow_again_drops_own_changes(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    rows = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "staircase"}))["result"]["rows"]
    rows[0]["triggers"].append({"kind": "state", "entity": "binary_sensor.stairs_mid", "to": "on"})
    assert (await ask(ws, {"type": "roomwise/automation/save", "automation_id": "staircase", "rows": rows}))["result"] == {"ok": True}
    assert (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "staircase"}))["result"] == {"ok": True}
    built = rows_of(rw.config.automations["staircase"], rw.config.house)
    assert [t.entity for t in built[0].triggers] == [FORM["bottom"], FORM["top"]]


async def test_follow_needs_something_to_follow(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    r = await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "landing"})   # already follows
    assert r["success"] is False and r["error"]["code"] == "invalid_format"


async def test_made_own_before_0_3_3_has_no_stored_form(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    a = await own(rw, "staircase")
    await rw.coordinator.async_put_automation(replace(a, made_from_form=None, made_from_version=None), keep_switch=True)
    r = (await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "staircase"}))["result"]
    assert r["stored"] is False and r["recipe_id"] == "staircase"
    assert r["form"]["bottom"] == FORM["bottom"] and r["form"]["top"] == FORM["top"]    # read back from its steps
    assert r["form"]["window_s"] == 30                                                  # the default
    assert rw.config.automations["staircase"].recipe is None                            # nothing saved yet
    r = await ask(ws, {"type": "roomwise/automation/follow", "automation_id": "staircase", "form": {**r["form"], "lights": FORM["lights"] and v3(FORM)["lights"]}})
    assert r["result"] == {"ok": True}, r
    assert rw.config.automations["staircase"].recipe.id == "staircase"


async def test_used_by_lists_only_followers_and_own_steps_do_not_block_remove(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    await own(rw, "staircase")
    mine = {x["id"]: x for x in (await ask(ws, {"type": "roomwise/recipes"}))["result"]["mine"]}["staircase"]
    assert mine["used_by"] == ["Landing"] and mine["own_steps"] == ["Staircase"]
    got = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]
    assert got["used_by"] == ["Landing"] and got["own_steps"] == ["Staircase"]
    await own(rw, "landing")
    got = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]
    assert got["used_by"] == [] and got["own_steps"] == ["Landing", "Staircase"]
    r = await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "staircase", "confirm": True})
    assert r["result"] == {"ok": True}, r


async def test_detail_says_what_the_banner_needs(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    d = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "staircase"}))["result"]
    assert d["own_steps"] is None
    await own(rw, "staircase")
    d = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "staircase"}))["result"]
    assert d["own_steps"] == {"recipe_id": "staircase", "name": "Staircase", "can_follow": True, "stored": True}
    assert d["recipe_id"] is None and d["fields"] == [] and d["form"] == {}
