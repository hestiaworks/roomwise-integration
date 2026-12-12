"""Editing a block updates its users (`recipes/apply.py`: `plan_block_change`, `block_confirm_text`;
the coordinator's `async_save_block` and `_apply_block`; `block/save`, `block/remove`, `block/update`)."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from custom_components.roomwise import recipes, runtime_of
from custom_components.roomwise.blocks.machine import migrate
from custom_components.roomwise.engine import RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation
from custom_components.roomwise.recipes.apply import (
    BlockChange, block_confirm_button, block_confirm_text, block_remove_refusal, plan_block_change)
from custom_components.roomwise.recipes.blockfile import parse_block
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse

from .blockbooks import (  # noqa: F401 - fixtures
    GOOD_TEXT, HALL, HALL_RECIPE, LFAW_V1_TEXT, PORCH, POWER, WASHER, WASHER_RECIPE, books, put, read, rw_books,
    rw_hall_and_porch, rw_hall_using_lfaw, write, ws_call, ws_error)
from .blocktest import T0
from .conftest import config_storage, start

NOW = T0


def block(text: str, bid: str):
    b, problems = parse_block(text, bid, {})
    assert b is not None, problems
    return b


LFAW_V2_TEXT = LFAW_V1_TEXT.replace(
    "  for_s:", "  level:  {type: percent, default: 60, label: Level}\n  for_s:").replace(
    "then: {light_on: $lights}", "then: {light_on: $lights, brightness: $level}")
LFAW_V1 = block(LFAW_V1_TEXT, "light_for_a_while")
LFAW_V2 = block(LFAW_V2_TEXT, "light_for_a_while")
LFAW_LIBRARY_V2 = block(recipes.BLOCK_LIBRARY["light_for_a_while"].text.replace("version: 1", "version: 2").replace(
    "  for_s:", "  level:  {type: percent, default: 60, label: Level}\n  for_s:").replace(
    "then: {light_on: $lights}", "then: {light_on: $lights, brightness: $level}"), "light_for_a_while")

CYCLE_V1_TEXT = GOOD_TEXT
CYCLE_WITHOUT_FINISHED_TEXT = GOOD_TEXT[:GOOD_TEXT.index("  finished:\n    on:")].replace(
    "go: finished,", "go: idle,") + GOOD_TEXT[GOOD_TEXT.index("makes:"):].replace(
    "options: [idle, running, finished]", "options: [idle, running]")
WITHOUT_FINISH_FOR_TEXT = GOOD_TEXT.replace("below: $idle_w}, for: $finish_min, go: finished,",
                                            "below: $idle_w}, go: finished,")
CYCLE_WITH_COUNT_0_TEXT = GOOD_TEXT.replace("remember: {started_at: null, finished_at: null}",
                                            "remember: {started_at: null, finished_at: null, count: 0}")
CYCLE_V1 = block(CYCLE_V1_TEXT, "cycle_states")
CYCLE_WITHOUT_FINISHED = block(CYCLE_WITHOUT_FINISHED_TEXT, "cycle_states")
CYCLE_WITH_COUNT_0 = block(CYCLE_WITH_COUNT_0_TEXT, "cycle_states")

with recipes.blocks_as({"light_for_a_while": LFAW_V1, "cycle_states": CYCLE_V1}):
    HALL_LIGHT = parse(HALL_RECIPE, "hall_light")[0]
    WASHER_FILE = parse(WASHER_RECIPE, "washer")[0]
RECIPES_WASHER = {"washer": WASHER_FILE}
NAMES = {"hall": "Hall", "porch": "Porch", "washer": "Washer", "recipe:hall_light": "Hall light",
         "recipe:porch_light": "Porch light", "recipe:washer": "Washer cycle"}


def mem(state: str, **vars_) -> dict:
    return {"state": state, "since": (T0 - timedelta(minutes=5)).isoformat(),
            "vars": {"started_at": None, "finished_at": None, **vars_}, "held": {}}


def run_in(state: str) -> RunState:
    return RunState(memory={"washer.cycle": mem(state)}, timers={}, pending={})


# --- Planning and words -----------------------------------------------------------------------

def test_confirm_names_recipes_and_automations():
    ch = plan_block_change(LFAW_V1, LFAW_V2, {"hall_light": HALL_LIGHT}, {"hall": HALL, "porch": PORCH}, {}, HouseSettings())
    assert block_confirm_text("Lights for a while", ch, NAMES) == (
        "Save Lights for a while? It changes 2 automations: Hall and Porch, through the recipe Hall light. "
        "Each keeps its settings.")
    assert block_confirm_button(ch) == "Save and update 2 automations"


def test_confirm_with_several_recipes_and_one_automation():
    ch = BlockChange(("hall_light", "porch_light"), ("hall",), (), ())
    assert block_confirm_text("Lights for a while", ch, NAMES) == (
        "Save Lights for a while? It changes 1 automation: Hall, through the recipes Hall light and Porch light. "
        "It keeps its settings.")
    assert block_confirm_button(ch) == "Save and update 1 automation"


def test_a_change_no_automation_feels_changes_nothing():
    comment_only = block(LFAW_V1_TEXT.replace("outputs: [done]", "outputs: [done]  # what it gives"), "light_for_a_while")
    ch = plan_block_change(LFAW_V1, comment_only, {"hall_light": HALL_LIGHT}, {"hall": HALL}, {}, HouseSettings())
    assert ch == BlockChange((), (), (), ())
    unused = plan_block_change(LFAW_V1, LFAW_V2, {}, {"hall": HALL}, {}, HouseSettings())
    assert unused.automations == ()


def test_removed_state_starts_again_at_start():
    m, line = migrate({"state": "finished", "since": T0.isoformat(), "vars": {}, "held": {}}, CYCLE_V1,
                      CYCLE_WITHOUT_FINISHED, NOW)
    assert m["state"] == "idle" and line == "Appliance cycle (states) changed: “finished” is gone, so it starts again at “idle”."


def test_confirm_names_the_reset():
    ch = plan_block_change(CYCLE_V1, CYCLE_WITHOUT_FINISHED, RECIPES_WASHER, {"washer": WASHER},
                           {"washer": run_in("finished")}, HouseSettings())
    assert ch.reset == (("washer", "finished", "idle"),) and ch.automations == ("washer",)
    assert block_confirm_text("Appliance cycle (states)", ch, NAMES).endswith(
        " Washer is in “finished”, which is gone; it starts again at “idle”.")


def test_a_changed_machine_changes_its_users_though_their_rows_dont():
    ch = plan_block_change(CYCLE_V1, CYCLE_WITH_COUNT_0, RECIPES_WASHER, {"washer": WASHER},
                           {"washer": run_in("running")}, HouseSettings())
    assert ch == BlockChange(("washer",), ("washer",), (), ())


def test_own_steps_running_the_machine_are_users_too():
    with recipes.blocks_as({"cycle_states": CYCLE_V1}):
        rows = build_rows(WASHER_FILE, {"power": POWER}, HouseSettings(), "Washer")
    own = Automation(id="own", name="Own washer", enabled=True, rows=rows)
    ch = plan_block_change(CYCLE_V1, CYCLE_WITHOUT_FINISHED, {}, {"own": own}, {"own": run_in("finished")}, HouseSettings())
    assert ch.automations == ("own",) and ch.recipes == () and ch.reset == (("own", "finished", "idle"),)
    assert block_confirm_text("Appliance cycle (states)", ch, {"own": "Own washer"}) == (
        "Save Appliance cycle (states)? It changes 1 automation: Own washer. It keeps its settings. "
        "Own washer is in “finished”, which is gone; it starts again at “idle”.")


def test_new_remember_key_takes_its_start_value():
    m, line = migrate(mem("running"), CYCLE_V1, CYCLE_WITH_COUNT_0, NOW)
    assert m["vars"]["count"] == 0 and m["state"] == "running" and line is None


def test_remove_refusal_words():
    assert block_remove_refusal("Lights for a while", []) is None
    assert block_remove_refusal("Lights for a while", ["Hall light"]) == "Used by Hall light — change those first."
    assert block_remove_refusal("Lights for a while", ["Hall light", "Porch light", "Stairs"]) == (
        "Used by Hall light, Porch light and Stairs — change those first.")


# --- Through Home Assistant ----------------------------------------------------------------

async def save_block(hass, hass_ws_client, bid: str, text: str, confirm: bool) -> dict:
    return await ws_call(hass, hass_ws_client, {"type": "roomwise/block/save", "block_id": bid, "text": text,
                                                "confirm": confirm})


def block_path(hass, bid: str):
    return runtime_of(hass).coordinator.block_book.path(bid)


def _seed_runtime(hass_storage, memory: dict, timers: dict) -> None:
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": {"washer": {"memory": {"washer.cycle": memory},
                            "timers": {k: t.isoformat() for k, t in timers.items()}, "pending": {}}},
        "holds": {}, "lights": {}, "last_seen": None, "clean_stop": True}}


@pytest.fixture
async def rw_washer_running(hass, hass_storage, freezer):
    """Washer running, its power below idle for a minute: the finish hold armed."""
    put(hass, "blocks", "cycle_states", GOOD_TEXT)
    put(hass, "recipes", "washer", WASHER_RECIPE)
    config_storage(hass_storage, WASHER)
    held = {**mem("running", started_at=(T0 - timedelta(minutes=30)).isoformat()),
            "held": {"running.0": (T0 - timedelta(minutes=1)).isoformat()}}
    _seed_runtime(hass_storage, held, {"washer.cycle:for.running.0": T0 + timedelta(minutes=2)})
    hass.states.async_set(POWER, "2", {"friendly_name": "Washer power"})
    freezer.move_to(T0)
    return books(await start(hass))


@pytest.fixture
async def rw_washer_finished(hass, hass_storage, freezer):
    put(hass, "blocks", "cycle_states", GOOD_TEXT)
    put(hass, "recipes", "washer", WASHER_RECIPE)
    config_storage(hass_storage, WASHER)
    _seed_runtime(hass_storage, mem("finished", finished_at=(T0 - timedelta(minutes=5)).isoformat()),
                  {"washer.cycle:after": T0 + timedelta(minutes=55)})
    hass.states.async_set(POWER, "0", {"friendly_name": "Washer power"})
    freezer.move_to(T0)
    return books(await start(hass))


def activity(hass) -> list[str]:
    rt = runtime_of(hass)
    return [e["sentence"] if isinstance(e, dict) else e.sentence
            for e in rt.history.entries(T0 - timedelta(days=1), T0 + timedelta(days=1))]


async def test_changed_transition_timer_is_cancelled(hass, hass_ws_client, rw_washer_running):
    assert any(k.endswith(":for.running.0") for k in rw_washer_running.runtime.runs["washer"].timers)
    r = await save_block(hass, hass_ws_client, "cycle_states", WITHOUT_FINISH_FOR_TEXT, confirm=True)
    assert r["ok"] and r["changed"] == ["washer"]
    run = rw_washer_running.runtime.runs["washer"]
    assert not any(k.endswith(":for.running.0") for k in run.timers)
    assert run.memory["washer.cycle"]["state"] == "running" and run.memory["washer.cycle"]["held"] == {}


async def test_removed_state_through_a_save_starts_again_with_one_line(hass, hass_ws_client, rw_washer_finished):
    ask = await save_block(hass, hass_ws_client, "cycle_states", CYCLE_WITHOUT_FINISHED_TEXT, confirm=False)
    assert ask["confirm"] == ("Save Appliance cycle (states)? It changes 1 automation: Washer, through the recipe "
                              "Washer cycle. It keeps its settings. Washer is in “finished”, which is gone; it "
                              "starts again at “idle”.")
    assert ask["button"] == "Save and update 1 automation" and ask["count"] == 1
    assert read(block_path(hass, "cycle_states")) == GOOD_TEXT
    r = await save_block(hass, hass_ws_client, "cycle_states", CYCLE_WITHOUT_FINISHED_TEXT, confirm=True)
    assert r["ok"]
    run = rw_washer_finished.runtime.runs["washer"]
    assert run.memory["washer.cycle"]["state"] == "idle"
    assert not any(k.startswith("washer.cycle:after") for k in run.timers)  # finished's after: is gone
    said = [s for s in activity(hass) if "is gone, so it starts again" in s]
    assert said == ["Appliance cycle (states) changed: “finished” is gone, so it starts again at “idle”."]


async def test_save_without_confirm_asks_first(hass, hass_ws_client, rw_hall_using_lfaw):
    r = await save_block(hass, hass_ws_client, "light_for_a_while", LFAW_V2_TEXT, confirm=False)
    assert r["confirm"].startswith("Save Lights for a while? It changes 1 automation")
    assert r["confirm"] == ("Save Lights for a while? It changes 1 automation: Hall, through the recipe Hall light. "
                            "It keeps its settings.")
    assert read(block_path(hass, "light_for_a_while")) == LFAW_V1_TEXT
    ok = await save_block(hass, hass_ws_client, "light_for_a_while", LFAW_V2_TEXT, confirm=True)
    assert ok["ok"] and ok["changed"] == ["hall"]
    co = rw_hall_using_lfaw.co
    rows = {r.id: r for r in co.rows_of(co.config.automations["hall"])}
    assert rows["hall.lit.on"].action.brightness == 60


async def test_save_names_both_automations(hass, hass_ws_client, rw_hall_and_porch):
    r = await save_block(hass, hass_ws_client, "light_for_a_while", LFAW_V2_TEXT, confirm=False)
    assert r["confirm"] == ("Save Lights for a while? It changes 2 automations: Hall and Porch, through the recipe "
                            "Hall light. Each keeps its settings.")
    assert r["button"] == "Save and update 2 automations"


async def test_a_block_nothing_uses_saves_without_asking(hass, hass_ws_client, rw_books):
    await ws_call(hass, hass_ws_client, {"type": "roomwise/block/add", "block_id": "light_for_a_while"})
    r = await save_block(hass, hass_ws_client, "light_for_a_while", LFAW_V2_TEXT, confirm=False)
    assert r["ok"] and r["changed"] == []
    assert read(block_path(hass, "light_for_a_while")) == LFAW_V2_TEXT


async def test_block_in_use_cannot_be_removed(hass, hass_ws_client, rw_hall_using_lfaw):
    ask = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/remove", "block_id": "light_for_a_while"})
    assert ask == {"confirm": "Remove ‘Lights for a while’ from My blocks? Its file is deleted. A Library block can be "
                              "added again.", "used": ["Hall light"],
                   "refusal": "Used by Hall light — change those first."}
    r = await ws_error(hass, hass_ws_client, {"type": "roomwise/block/remove", "block_id": "light_for_a_while",
                                              "confirm": True})
    assert r["message"] == "Used by Hall light — change those first." and r["code"] == "in_use"
    assert block_path(hass, "light_for_a_while").exists()


async def test_an_unused_block_is_removed(hass, hass_ws_client, rw_books):
    await ws_call(hass, hass_ws_client, {"type": "roomwise/block/new", "name": "Chime", "kind": "steps"})
    ask = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/remove", "block_id": "chime"})
    assert ask == {"confirm": "Remove ‘Chime’ from My blocks? Its file is deleted.", "used": [], "refusal": None}
    assert await ws_call(hass, hass_ws_client, {"type": "roomwise/block/remove", "block_id": "chime", "confirm": True}) \
        == {"ok": True}
    assert not block_path(hass, "chime").exists() and "chime" not in recipes.FILE_BLOCKS


@pytest.fixture
def block_library_v2(monkeypatch):
    monkeypatch.setitem(recipes.BLOCK_LIBRARY, "light_for_a_while", LFAW_LIBRARY_V2)


async def test_take_block_update_converts_users(hass, hass_ws_client, rw_hall_using_lfaw, block_library_v2):
    co = rw_hall_using_lfaw.co
    blocks_list = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    assert {x["id"]: x["update"] for x in blocks_list["mine"]} == {"light_for_a_while": True}
    ask = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/update", "block_id": "light_for_a_while",
                                               "take": True})
    assert ask["confirm"].startswith("Save Lights for a while? It changes 1 automation: Hall")
    await ws_call(hass, hass_ws_client, {"type": "roomwise/block/update", "block_id": "light_for_a_while",
                                         "take": True, "confirm": True})
    with recipes.blocks_as({"light_for_a_while": LFAW_LIBRARY_V2}):
        want = build_rows(HALL_LIGHT, HALL.recipe.form, HouseSettings(), "Hall")
    assert co.rows_of(co.config.automations["hall"]) == want
    assert co.block_book.mine["light_for_a_while"].from_ == ("light_for_a_while", 2)
    assert co.block_book.updates() == {}


async def test_keep_mine_passes_the_update_over(hass, hass_ws_client, rw_hall_using_lfaw, block_library_v2):
    await ws_call(hass, hass_ws_client, {"type": "roomwise/block/update", "block_id": "light_for_a_while", "take": False})
    co = rw_hall_using_lfaw.co
    assert co.block_book.updates() == {} and co.config.dismissed_block_updates == {"light_for_a_while": 2}
    assert read(block_path(hass, "light_for_a_while")) == LFAW_V1_TEXT


async def test_an_edit_on_disk_reaches_the_machine_too(hass, rw_washer_finished):
    write(block_path(hass, "cycle_states"), CYCLE_WITHOUT_FINISHED_TEXT)
    await rw_washer_finished.co.async_check_recipes()
    run = rw_washer_finished.runtime.runs["washer"]
    assert run.memory["washer.cycle"]["state"] == "idle"
    assert rw_washer_finished.blocks.mine["cycle_states"].text == CYCLE_WITHOUT_FINISHED_TEXT


async def test_a_broken_save_changes_nothing(hass, hass_ws_client, rw_washer_finished):
    r = await save_block(hass, hass_ws_client, "cycle_states", GOOD_TEXT.replace("go: idle}", "go: idel}"), confirm=True)
    assert r["problems"][0]["suggestion"] == "idle"
    assert read(block_path(hass, "cycle_states")) == GOOD_TEXT
    assert rw_washer_finished.runtime.runs["washer"].memory["washer.cycle"]["state"] == "finished"


async def test_a_dropped_power_cycle_mid_way_is_busy(hass, hass_ws_client, rw_hall_using_lfaw):
    co = rw_hall_using_lfaw.co
    run = co.runtime.runs.get("hall", RunState.empty())
    co.runtime.runs["hall"] = replace(run, memory={**run.memory, "hall.lit.off": {"in_progress": True}})
    dropping = LFAW_V1_TEXT.replace('  - {id: "off", then: {light_off: $lights, after: $for_s}, holds: true}\n', "")
    r = await ws_error(hass, hass_ws_client, {"type": "roomwise/block/save", "block_id": "light_for_a_while",
                                              "text": dropping, "confirm": True})
    assert r["code"] == "busy" and r["message"] == "Hall is in the middle of a power-cycle; save again when it has finished."
    assert read(block_path(hass, "light_for_a_while")) == LFAW_V1_TEXT
