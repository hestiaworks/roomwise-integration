"""Fix wave after the 0.3 whole-branch review: state-machine blocks across restarts, edits and options."""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest

from custom_components.roomwise import electricity, recipes, runtime_of
from custom_components.roomwise.blocks.base import Input, Reading

from .blockfiles import CYCLE_STATES
from .test_block_machine import (  # noqa: F401  (fixtures)
    CYCLE_BLOCK, POWER, _in_my_blocks, _seed, _washer, activity_sentences, machine, machine_state, mem, minutes,
    restart_after, rw_machine,
)
from .blockbooks import rw_hall_using_lfaw, ws_call  # noqa: F401  (fixture)
from .blocktest import T0
from .conftest import fire_time, set_state, start as start_rw


async def restart_with_edit(hass, freezer, hours, text) -> None:
    entry = runtime_of(hass).entry
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    _in_my_blocks(hass, text)
    freezer.tick(timedelta(hours=hours))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_blocks_i1_a_timer_left_as_it_was_stays_left_on_the_next_restart(hass, rw_machine, freezer):
    await restart_after(hass, freezer, hours=3)
    assert machine_state(hass=hass) == "finished"
    await restart_after(hass, freezer, hours=0.01)
    assert machine_state(hass=hass) == "finished"
    assert runtime_of(hass).runtime.runs["washer"].timers == {}


def test_blocks_i1_a_left_for_hold_is_forgotten():
    memory = {"state": "idle", "since": T0.isoformat(), "vars": {}, "held": {"idle.0": T0.isoformat()}}
    after = CYCLE_BLOCK.left(memory, "for.idle.0")
    assert after["held"] == {} and memory["held"] == {"idle.0": T0.isoformat()}


async def test_blocks_i2_a_block_edited_while_down_still_waits_for_catch_up(hass, rw_machine, freezer, monkeypatch):
    orig = electricity.Electricity.async_start

    async def start_yields(self):
        await asyncio.sleep(0)  # stands in for any awaited I/O at start
        await asyncio.sleep(0)
        return await orig(self)
    monkeypatch.setattr(electricity.Electricity, "async_start", start_yields)
    await restart_with_edit(hass, freezer, 3, CYCLE_STATES + "# a comment\n")
    assert "Left as it was: Washer after timer" in activity_sentences(hass)
    assert machine_state(hass=hass) == "finished"


def test_blocks_i3_options_leaving_out_a_state_are_refused_at_the_check():
    from custom_components.roomwise.recipes.blockfile import parse_block

    narrow = CYCLE_STATES.replace("options: [idle, running, finished]", "options: [idle, running]")
    block, problems = parse_block(narrow, "cycle_states", {})
    assert block is None
    assert [p.text for p in problems] == ["“finished” isn’t in options:. Add it, or the helper can’t show it."]
    assert parse_block(CYCLE_STATES, "cycle_states", {})[0] is not None


def test_blocks_i3_a_helper_that_cannot_show_its_state_stops_nothing_else():
    """An older file whose options: leave a state out is already in the cache: the write that raises is caught."""
    from custom_components.roomwise import helpers

    boom = {"n": 0}

    class Bad:
        hass = object()
        entity_id = "sensor.washer_state"
        platform = object()

        def async_write_ha_state(self):
            boom["n"] += 1
            raise ValueError("not in the list of options")

    class Good(Bad):
        entity_id = "sensor.other"

        def async_write_ha_state(self):
            boom["n"] += 10

    hub = helpers.HelperHub.__new__(helpers.HelperHub)
    hub._unwritable = set()
    hub._entities = {("x", "a"): Bad(), ("x", "b"): Good()}
    hub._write_states()
    assert boom["n"] == 11


DOOR = machine("""\
block: door
name: Door
kind: states
inputs:
  door: {type: sensor, label: Door}
start: shut
states:
  shut:
    on:
      - {when: {sensor: $door, to: "on"}, for: 5 min, go: open_long}
  open_long:
    on:
      - {when: {sensor: $door, to: "off"}, go: shut}
""", "door")


def _ctx(now, **states):
    from custom_components.roomwise.blocks.base import Ctx
    from custom_components.roomwise.house import HouseSettings
    return Ctx(now, "day", {k.replace("__", "."): Reading(v) for k, v in states.items()}, HouseSettings(), {})


@pytest.mark.parametrize("reading", [None, "unavailable"])
def test_blocks_m1_a_to_hold_survives_a_sensor_that_is_not_back_yet(reading):
    memory = {"state": "shut", "since": T0.isoformat(), "vars": {}, "held": {"shut.0": T0.isoformat()}}
    states = {} if reading is None else {"binary_sensor__door": reading}
    res = DOOR.step({"door": "binary_sensor.door"}, memory, Input("start"), _ctx(T0 + minutes(4), **states))
    assert res.memory["held"] == {"shut.0": T0.isoformat()}
    assert [(t.name, t.at) for t in res.timers] == [("for.shut.0", T0 + minutes(5))]
    back = Input("state", entity="binary_sensor.door", old=Reading("unavailable"), new=Reading("on"))
    res2 = DOOR.step({"door": "binary_sensor.door"}, res.memory, back, _ctx(T0 + minutes(4), binary_sensor__door="on"))
    assert res2.memory["held"] == {"shut.0": T0.isoformat()}


def test_blocks_m1_a_hold_ends_when_the_sensor_really_goes_off():
    memory = {"state": "shut", "since": T0.isoformat(), "vars": {}, "held": {"shut.0": T0.isoformat()}}
    off = Input("state", entity="binary_sensor.door", old=Reading("on"), new=Reading("off"))
    res = DOOR.step({"door": "binary_sensor.door"}, memory, off, _ctx(T0 + minutes(2), binary_sensor__door="off"))
    assert res.memory["held"] == {}


TICK = machine("""\
block: tick
name: Tick
kind: states
inputs:
  m: {type: minutes, default: 0, label: M}
start: a
states:
  a: {after: {in: $m, go: b}}
  b: {after: {in: $m, go: a}}
""", "tick")


def test_blocks_m2_two_zero_time_after_ways_stop_after_ten():
    memory = {"state": "a", "since": T0.isoformat(), "vars": {}, "held": {}}
    runaway = ""
    for _ in range(30):
        res = TICK.step({}, memory, Input("timer", timer="after"), _ctx(T0))
        memory, runaway = res.memory, res.runaway
        if runaway:
            break
    assert runaway and "Roomwise stopped it" in runaway


async def test_blocks_m3_a_deferred_block_edit_is_tried_again_at_every_check(hass, rw_machine, monkeypatch):
    co = runtime_of(hass).coordinator
    tried = []

    async def taken():
        tried.append(1)
        return False
    monkeypatch.setattr(co, "_take_incoming_blocks", taken)
    await co.async_check_recipes()
    assert tried == []
    co.block_book.incoming["cycle_states"] = co.block_book.files()["cycle_states"]
    await co.async_check_recipes()
    assert tried == [1]


def test_blocks_m4_a_new_version_is_tried_on_own_steps_that_run_the_block():
    from custom_components.roomwise.block_book import BlockBook
    from custom_components.roomwise.model import Row
    from custom_components.roomwise.recipes.blockfile import parse_block

    block = parse_block(CYCLE_STATES, "cycle_states", {})[0]
    fine = Row("w.cycle", "block", block="cycle_states", settings={"power": POWER})
    assert BlockBook._own_steps_problem(block, (fine,)) is None
    lacking = Row("w.cycle", "block", block="cycle_states", settings={})
    assert "needs “power”" in BlockBook._own_steps_problem(block, (lacking,)).text
    gone = Row("w.cycle", "block", block="cycle_states", settings={"power": POWER},
               branches={"vanished": (Row("w.x", "then"),)})
    assert "“vanished” isn’t one of this block’s outputs" in BlockBook._own_steps_problem(block, (gone,)).text
    nested = Row("o", "block", block="direction", branches={"up": (lacking,)})
    assert BlockBook._own_steps_problem(block, (nested,)) is not None


async def test_blocks_row_says_what_it_does_then_who_uses_it(hass, hass_ws_client, rw_hall_using_lfaw):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    mine = {x["id"]: x for x in r["mine"]}["light_for_a_while"]
    assert mine["sub"] == "Pick a light on, off after 1 min · used by 1 recipe"


async def test_page_1_a_block_run_only_by_own_steps_cannot_be_removed(hass, hass_ws_client, rw_hall_using_lfaw):
    from custom_components.roomwise.block_book import BlockInUse
    from custom_components.roomwise.model import Automation, Row

    co = rw_hall_using_lfaw.co
    own = Automation("own", "Porch own steps", enabled=False, rows=(Row("o.lit", "block", block="light_for_a_while"),))
    co.config.automations["own"] = own
    assert co.block_book.users("light_for_a_while") == ["Hall light", "Porch own steps"]
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/blocks"})
    mine = {x["id"]: x for x in r["mine"]}["light_for_a_while"]
    assert mine["used_by"]["own"] == ["Porch own steps"]
    ask = await ws_call(hass, hass_ws_client, {"type": "roomwise/block/remove", "block_id": "light_for_a_while", "confirm": False})
    assert "Porch own steps" in ask["refusal"]
    with pytest.raises(BlockInUse):
        await co.block_book.async_remove("light_for_a_while")


async def test_n2_a_block_edit_that_waits_is_not_a_change(hass, rw_machine, monkeypatch):
    co = runtime_of(hass).coordinator
    co.block_book.incoming["cycle_states"] = co.block_book.files()["cycle_states"]
    waited = []

    async def waits(bid, new):
        waited.append(bid)
        return False
    monkeypatch.setattr(co, "_take_one_incoming_block", waits)
    assert await co._take_incoming_blocks() is False and waited == ["cycle_states"]

    async def takes(bid, new):
        return True
    monkeypatch.setattr(co, "_take_one_incoming_block", takes)
    assert await co._take_incoming_blocks() is True


def test_n3_a_block_only_own_steps_run_says_who():
    from custom_components.roomwise.websocket import _block_used_words

    base = {"recipes": [], "blocks": [], "automations": []}
    assert _block_used_words({**base, "own": ["Landing light"]}) == "used by Landing light"
    assert _block_used_words({**base, "own": ["A", "B"]}) == "used by A and B"
    assert _block_used_words({**base, "own": []}) == "not used yet"
    assert _block_used_words({**base, "recipes": ["R"], "own": ["A"]}) == "used by 1 recipe"
