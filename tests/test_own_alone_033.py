"""0.3.3: one automation changed alone. The owner's case: two Staircase automations; on the first one's
Steps another motion sensor goes into the stairs' WHEN (or a new WHEN row is added). Only that automation
changes; My recipes' file is byte-identical; the other automation is unchanged; the first runs with the
new sensor. Made-up ids throughout."""

import copy
from dataclasses import replace

import pytest
import yaml

from custom_components.roomwise.model import automation_to_dict
from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import local
from .conftest import calls, config_storage, set_state, start
from .stairs import v3
from .test_websocket import ask

BOTTOM, TOP, EXTRA = "binary_sensor.stairs_low", "binary_sensor.stairs_high", "binary_sensor.stairs_middle"
FORM = {"bottom": BOTTOM, "top": TOP, "lights": ["light.a"]}


def stairs(name: str, **form):
    return replace(new_from_recipe("staircase", None, v3({**FORM, **form}), name), enabled=True)


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, stairs("Staircase"), stairs("Landing", lights=["light.b"]))
    freezer.move_to(local(2026, 12, 11, 20, 0))
    for eid in (BOTTOM, TOP, EXTRA):
        hass.states.async_set(eid, "off")
    return await start(hass)


async def rows_of_detail(ws, aid):
    return (await ask(ws, {"type": "roomwise/automation/get", "automation_id": aid}))["result"]["rows"]


def snapshot(rt):
    return {k: automation_to_dict(a) for k, a in rt.config.automations.items()}


async def check_alone(hass, rt, ws, aid, other, change):
    book = rt.coordinator.book
    recipe_file = book.path("staircase").read_bytes()
    before = snapshot(rt)
    rows = await rows_of_detail(ws, aid)
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": aid, "rows": change(copy.deepcopy(rows))})
    assert r["result"] == {"ok": True}, r
    after = snapshot(rt)
    assert after[other] == before[other]                       # the second automation: unchanged
    assert book.path("staircase").read_bytes() == recipe_file  # My recipes' file: byte-identical
    a = rt.config.automations[aid]
    assert a.recipe is None and a.made_from == "staircase"
    assert a.made_from_form == before[aid]["recipe"]["form"]   # what Follow again puts back
    await hass.async_block_till_done()


async def test_add_a_sensor_to_the_stairs_when(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)

    def change(rows):
        when = next(r for r in rows if r["id"] == "stairs.when")
        when["triggers"].append({"kind": "state", "entity": EXTRA, "to": "on", "from": "off"})
        return rows

    await check_alone(hass, rw, ws, "staircase", "landing", change)
    await set_state(hass, EXTRA, "on")
    assert [c["entity_id"] for c in calls(hass, "light", "turn_on")] == [["light.a"]]


async def test_add_a_new_when_row(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)

    def change(rows):
        return rows + [{"id": "step.1", "kind": "when", "triggers": [{"kind": "state", "entity": EXTRA, "to": "on"}]},
                       {"id": "step.2", "kind": "then", "action": {"kind": "light_on", "targets": ["light.c"]}}]

    hass.states.async_set("light.c", "off")
    await check_alone(hass, rw, ws, "staircase", "landing", change)
    await set_state(hass, EXTRA, "on")
    assert ["light.c"] in [c["entity_id"] for c in calls(hass, "light", "turn_on")]


async def test_the_rows_keep_their_by_time_rule_when_saved_from_the_page(hass, rw, hass_ws_client, hass_admin_user):
    """A recipe's light row sends nothing in a period it doesn't list; the page's copy of it must keep that."""
    ws = await hass_ws_client(hass)
    rows = await rows_of_detail(ws, "staircase")
    assert (await ask(ws, {"type": "roomwise/automation/save", "automation_id": "staircase", "rows": rows}))["result"] == {"ok": True}
    own = rw.config.automations["staircase"]
    then = next(r for r in own.rows if r.id == "stairs.then")
    assert then.action.levels and not then.action.by_time
    assert set(then.action.levels) <= {"evening", "night"}


async def test_the_same_through_the_yaml_tab(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    book = rw.coordinator.book
    recipe_file = book.path("staircase").read_bytes()
    before = snapshot(rw)
    plain = (await ask(ws, {"type": "roomwise/automation/dump", "automation_id": "staircase"}))["result"]["text"]
    assert "recipe: staircase" in plain and "stairs.when" not in plain
    text = (await ask(ws, {"type": "roomwise/automation/dump", "automation_id": "staircase", "steps": True}))["result"]["text"]
    doc = yaml.safe_load(text)
    next(r for r in doc["steps"] if r["id"] == "stairs.when")["triggers"].append({"kind": "state", "entity": EXTRA, "to": "on"})
    r = await ask(ws, {"type": "roomwise/automation/load", "automation_id": "staircase", "text": yaml.safe_dump(doc, sort_keys=False)})
    assert r["result"] == {"ok": True}, r
    a = rw.config.automations["staircase"]
    assert a.recipe is None and a.made_from == "staircase" and a.made_from_form["bottom"] == BOTTOM
    assert snapshot(rw)["landing"] == before["landing"] and book.path("staircase").read_bytes() == recipe_file
    await set_state(hass, EXTRA, "on")
    assert [c["entity_id"] for c in calls(hass, "light", "turn_on")] == [["light.a"]]
