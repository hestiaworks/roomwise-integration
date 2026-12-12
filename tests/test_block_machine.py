"""State-machine blocks run (`blocks/machine.py`): memory, events, `for:` holds, `after:` timers,
conditions, actions, words, restarts, runaways — and through Home Assistant, catch-up."""

from __future__ import annotations

import copy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from custom_components.roomwise import blocks, catch_up, engine, recipes, runtime_of
from custom_components.roomwise.blocks.base import Ctx, Input, Reading
from custom_components.roomwise.blocks.machine import MAX_TRANSITIONS, MachineBlock, migrate
from custom_components.roomwise.engine import EngineInput, RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation
from custom_components.roomwise.problems import runaway
from custom_components.roomwise.recipes.blockfile import parse_block
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse

from .blockfiles import CYCLE_STATES, CYCLE_STATES_OFF_AFTER, LIGHT_FOR_A_WHILE
from .blocktest import T0, TZ, UTC
from .conftest import DAY, calls, config_storage
from .conftest import start as start_rw

POWER = "sensor.washer_power"
SETTINGS = {"power": POWER}
NAMES = {POWER: "Washer plug power", "light.a": "Light A"}


def minutes(n: float) -> timedelta:
    return timedelta(minutes=n)


def machine(text: str, bid: str) -> MachineBlock:
    b, probs = parse_block(text, bid, {})
    assert b is not None, probs
    return MachineBlock(b)


CYCLE = machine(CYCLE_STATES, "cycle_states")
CYCLE_BLOCK = CYCLE

WITH_DO = machine("""\
block: with_do
name: With do
kind: states
inputs:
  switch: {type: sensor, label: Switch}
  lights: {type: lights, label: Lights}
start: idle
states:
  idle:
    on:
      - {when: {sensor: $switch, to: "on"}, go: running, do: [{light_off: $lights, holds: true}]}
  running:
    on:
      - {when: {sensor: $switch, to: "off"}, for: 0 s, go: idle}
""", "with_do")

NO_SAY = machine("""\
block: no_say
name: No say
kind: states
inputs:
  switch: {type: sensor, label: Switch}
start: idle
states:
  idle:
    on:
      - {when: {sensor: $switch, to: "on"}, go: running}
  running:
    on:
      - {when: {sensor: $switch, to: "off"}, for: 0 s, go: idle}
""", "no_say")

LOOPING_AT_RUN_TIME = machine("""\
block: looping
name: Looping
kind: states
inputs:
  switch: {type: sensor, label: Switch}
start: a
states:
  a:
    on:
      - {when: {sensor: $switch, to: "on"}, for: 0, go: b}
  b:
    on:
      - {when: {sensor: $switch, to: "on"}, for: 0, go: a}
""", "looping")

SWITCH = "binary_sensor.switch"


def ctx(now=T0, power: float | None = None, **states) -> Ctx:
    readings = {k.replace("__", "."): Reading(v) for k, v in states.items()}
    if power is not None:
        readings[POWER] = Reading(f"{power:g}")
    return Ctx(now=now, period="day", states=readings, house=HouseSettings(), names=NAMES, tz=UTC)


def mem(state: str, held=None, since=T0, **vars_) -> dict:
    v = {"started_at": None, "finished_at": None}
    v.update({k: (x.isoformat() if hasattr(x, "isoformat") else x) for k, x in vars_.items()})
    return {"state": state, "since": since.isoformat(), "vars": v,
            "held": {k: t.isoformat() for k, t in (held or {}).items()}}


def mem_idle(finished_at=None) -> dict:
    return mem("idle", since=T0 - minutes(90), finished_at=finished_at)


def first_memory(block, now):
    return block.step(SETTINGS, {}, Input("start"), ctx(now)).memory


def step_power(block, memory, watts, held_for=None, was=0, now=T0):
    memory = copy.deepcopy(memory)
    if held_for is not None:
        memory["held"][f"{memory['state']}.0"] = (now - held_for).isoformat()
    inp = Input("state", entity=POWER, old=Reading(f"{was:g}"), new=Reading(f"{watts:g}"))
    return block.step(SETTINGS, memory, inp, ctx(now, watts))


def fire(block, memory, name, at, power=0):
    return block.step(SETTINGS, memory, Input("timer", timer=name), ctx(at, power))


def start(block, memory, now=T0, power=2):
    return block.step(SETTINGS, memory, Input("start"), ctx(now, power))


def switch(block, memory, to, settings=None, now=T0):
    old = "off" if to == "on" else "on"
    inp = Input("state", entity=SWITCH, old=Reading(old), new=Reading(to))
    return block.step(settings or {"switch": SWITCH, "lights": ["light.a"]}, memory, inp,
                      ctx(now, binary_sensor__switch=to))


# --- memory and events ------------------------------------------------------------------------

def test_starts_in_start_with_remembered_values():
    assert first_memory(CYCLE, T0) == {"state": "idle", "since": T0.isoformat(),
                                       "vars": {"started_at": None, "finished_at": None}, "held": {}}


def test_starting_with_the_sensor_already_up_arms_its_for():
    res = CYCLE.step(SETTINGS, {}, Input("start"), ctx(T0, 50))
    assert res.memory["held"] == {"idle.0": T0.isoformat()} and [(t.name, t.at) for t in res.timers] == [
        ("for.idle.0", T0 + minutes(2))]


def test_event_transition_sets_memory_and_gives():
    res = step_power(CYCLE, mem_idle(), 50, held_for=minutes(2))
    assert res.memory["state"] == "running" and res.outcomes[0].name == "started" and res.memory["vars"]["started_at"]
    assert res.memory["since"] == T0.isoformat() and res.memory["held"] == {}
    assert res.outcomes[0].data == {"started_at": T0.isoformat(), "finished_at": None, "state": "running",
                                    "since": T0.isoformat()}


def test_for_arms_and_cancels():
    up = step_power(CYCLE, mem_idle(), 50)
    assert [t.name for t in up.timers] == ["for.idle.0"] and up.timers[0].at == T0 + minutes(2)
    assert "for.idle.0" in step_power(CYCLE, up.memory, 2, was=50).cancel
    assert step_power(CYCLE, up.memory, 2, was=50).memory["held"] == {}


def test_a_for_timer_takes_the_way():
    up = step_power(CYCLE, mem_idle(), 50)
    res = fire(CYCLE, up.memory, "for.idle.0", T0 + minutes(2), power=60)
    assert res.memory["state"] == "running" and [o.name for o in res.outcomes] == ["started"]


def test_a_reading_gone_keeps_the_hold():
    up = step_power(CYCLE, mem_idle(), 50)
    inp = Input("state", entity=POWER, old=Reading("50"), new=Reading("unavailable"))
    res = CYCLE.step(SETTINGS, up.memory, inp, Ctx(T0 + minutes(1), "day", {POWER: Reading("unavailable")},
                                                   HouseSettings(), NAMES, tz=UTC))
    assert res.memory["held"] == up.memory["held"] and res.cancel == ()
    late = step_power(CYCLE, res.memory, 50, was=0, now=T0 + minutes(5))
    assert late.memory["state"] == "running"  # held since T0, not since it came back


def test_after_timer_goes():
    assert fire(CYCLE, mem("finished"), "after", at=T0 + minutes(60)).memory["state"] == "idle"


def test_entering_a_state_arms_its_after():
    res = step_power(CYCLE, mem("running", finished_at=None), 1, held_for=minutes(3))
    assert res.memory["state"] == "finished" and [(t.name, t.at) for t in res.timers] == [("after", T0 + minutes(60))]
    assert "for.running.0" in res.cancel


def test_a_stale_timer_does_nothing():
    res = fire(CYCLE, mem("idle"), "for.running.0", T0)
    assert res.memory["state"] == "idle" and res.log == () and res.outcomes == ()


def test_if_on_memory_older_than():                      # a restart within lockout_min of finishing is ignored
    res = step_power(CYCLE, mem_idle(finished_at=T0 - minutes(2)), 50, held_for=minutes(2))
    assert res.memory["state"] == "idle"
    assert [(t.name, t.at) for t in res.timers] == [("for.idle.0", T0 + minutes(3))]  # when the lockout ends
    assert fire(CYCLE, res.memory, "for.idle.0", T0 + minutes(3), power=50).memory["state"] == "running"


def test_do_commands_hold():
    res = switch(WITH_DO, {}, "on")
    assert [(c.action.kind, c.holds) for c in res.commands] == [("light_off", True)]
    assert res.commands[0].action.targets == ("light.a",)


def test_say_words_and_default_words():
    assert step_power(CYCLE, mem_idle(), 50, held_for=minutes(2)).log[0].sentence == \
        "Started: Washer plug power above 10 W for 2 min"
    assert switch(NO_SAY, {}, "on", {"switch": SWITCH}).log[0].sentence == "No say: idle → running"


def test_a_change_counts_once():
    """A way with no for: goes on the change, not while the reading stays."""
    up = switch(NO_SAY, {}, "on", {"switch": SWITCH})
    back = switch(NO_SAY, up.memory, "off", {"switch": SWITCH})
    assert (up.memory["state"], back.memory["state"]) == ("running", "idle")
    inp = Input("state", entity=SWITCH, old=Reading("unknown"), new=Reading("unavailable"))
    assert NO_SAY.step({"switch": SWITCH}, back.memory, inp, ctx(binary_sensor__switch="unavailable")).memory[
        "state"] == "idle"


# --- restarts -----------------------------------------------------------------------------------

def test_memory_round_trips_through_a_restart():
    run = RunState(memory={"washer.cycle": mem("running", held={"running.0": T0})},
                   timers={"washer.cycle:for.running.0": T0 + minutes(3)}, pending={})
    assert RunState.from_dict(run.to_dict()) == run


def test_for_hold_counts_from_before_the_restart():
    res = start(CYCLE, mem("running", held={"running.0": T0}), now=T0 + minutes(1))
    assert res.timers[0].at == T0 + minutes(3)


def test_start_re_arms_after_from_since_and_takes_nothing():
    res = start(CYCLE, mem("finished", since=T0 - minutes(200)), now=T0)
    assert res.memory["state"] == "finished" and [(t.name, t.at) for t in res.timers] == [
        ("after", T0 - minutes(140))]


def test_start_drops_a_hold_no_longer_true():
    res = start(CYCLE, mem("running", held={"running.0": T0}), now=T0 + minutes(1), power=900)
    assert res.memory["held"] == {} and "for.running.0" in res.cancel and res.timers == ()


def test_unknown_state_in_memory_starts_again():
    res = start(CYCLE, mem("washing"), now=T0)
    assert res.memory["state"] == "idle" and res.log[0].key
    assert res.log[0].sentence == "Appliance cycle (states): “washing” isn’t one of its states, so it starts again at “idle”."


def test_switched_on_re_arms_as_start_does():
    res = CYCLE.switched_on(SETTINGS, mem("finished", since=T0), ctx(T0 + minutes(5), 0))
    assert [(t.name, t.at) for t in res.timers] == [("after", T0 + minutes(60))]


# --- loops, helpers, live ---------------------------------------------------------------------

def test_runaway_stops_after_ten():
    res = switch(LOOPING_AT_RUN_TIME, {}, "on", {"switch": SWITCH})
    assert MAX_TRANSITIONS == 10
    assert len(res.log) == 11 and res.log[-1].sentence.startswith("Stopped after 10 changes on one event")
    assert res.runaway and res.memory["state"] in ("a", "b")


def test_a_runaway_is_a_problem_and_the_automation_keeps_running():
    blocks.register(LOOPING_AT_RUN_TIME)
    try:
        a = Automation(id="loop", name="Loop", enabled=True, rows=(
            replace(build_rows_of_machine("looping"), settings={"switch": SWITCH}),))
        c = ctx(binary_sensor__switch="on")
        eff = engine.handle(a, a.rows, RunState.empty(), EngineInput(
            "state", entity=SWITCH, old=Reading("off"), new=Reading("on")), c)
        assert eff.runaway and eff.runaway[0].startswith("Looping changed state 10 times on one event")
        again = engine.handle(a, a.rows, eff.run, EngineInput(
            "state", entity=SWITCH, old=Reading("on"), new=Reading("off")), ctx(binary_sensor__switch="off"))
        assert again.runaway == ()
        p = runaway(a, eff.runaway[0], T0)
        assert (p.key, p.severity, p.title, p.automation_id) == ("runaway:loop", "warning", "Loop stopped a loop", "loop")
    finally:
        blocks.REGISTRY.pop("looping", None)


def build_rows_of_machine(kind: str):
    from custom_components.roomwise.model import Row
    return Row("loop.machine", "block", block=kind)


def test_helpers_state_and_vars():
    assert {k: v.state for k, v in CYCLE_BLOCK.helpers(SETTINGS, mem("running"), ctx()).items()} == {
        "state": "running", "started_at": None, "finished_at": None}


def test_live_says_the_state_and_since():
    live = CYCLE.live(SETTINGS, mem("running", since=T0), replace(ctx(), tz=TZ))
    assert live == {"live": "running", "live_sub": f"since {T0.astimezone(TZ):%H:%M}"}


def test_watches_every_when_and_if():
    w = machine(CYCLE_STATES.replace("if: {memory: finished_at, older_than: $lockout_min}",
                                     "if: {state: binary_sensor.door, is: \"off\"}"), "cycle_states")
    assert w.watches(SETTINGS) == frozenset({POWER, "binary_sensor.door"})
    assert (CYCLE.kind, CYCLE.outcomes, CYCLE.starts_itself) == ("cycle_states", ("started", "finished"), True)


# --- an edited block -----------------------------------------------------------------------------

def test_migrate_keeps_a_state_that_is_still_there():
    new = parse_block(CYCLE_STATES.replace("{started_at: null, finished_at: null}",
                                           "{started_at: null, finished_at: null, count: 0}"), "cycle_states", {})[0]
    out, line = migrate(mem("running", held={"running.0": T0}, gone=1), CYCLE.file, new, T0)
    assert line is None and out["state"] == "running"
    assert out["vars"] == {"started_at": None, "finished_at": None, "count": 0}
    assert out["held"] == {"running.0": T0.isoformat()}


def test_migrate_starts_again_when_the_state_is_gone():
    new = parse_block(CYCLE_STATES.replace("go: finished", "go: idle").replace(
        "  finished:\n    after: {in: $finished_min, go: idle}\n", ""), "cycle_states", {})[0]
    out, line = migrate(mem("finished"), CYCLE.file, new, T0 + minutes(1))
    assert out["state"] == "idle" and out["since"] == (T0 + minutes(1)).isoformat()
    assert line == "Appliance cycle (states) changed: “finished” is gone, so it starts again at “idle”."


def test_migrate_drops_the_hold_of_a_changed_way():
    new = parse_block(CYCLE_STATES.replace("for: $finish_min", "for: 10 min"), "cycle_states", {})[0]
    assert migrate(mem("running", held={"running.0": T0}), CYCLE.file, new, T0)[0]["held"] == {}


# --- the registry -------------------------------------------------------------------------------

def test_use_files_registers_the_state_machines_only():
    lfaw = parse_block(LIGHT_FOR_A_WHILE, "light_for_a_while", {})[0]
    before = set(blocks.REGISTRY)
    try:
        recipes.use_blocks({"cycle_states": CYCLE.file, "light_for_a_while": lfaw})
        assert isinstance(blocks.REGISTRY["cycle_states"], MachineBlock) and "light_for_a_while" not in blocks.REGISTRY
        assert recipes.FILE_BLOCKS["light_for_a_while"] is lfaw
        recipes.use_blocks({"light_for_a_while": lfaw})
        assert "cycle_states" not in blocks.REGISTRY
        blocks.use_files({"direction": replace(CYCLE.file, id="direction")})
        assert not isinstance(blocks.REGISTRY["direction"], MachineBlock)
    finally:
        recipes.use_blocks({})
    assert set(blocks.REGISTRY) == before


def test_a_machine_timer_that_sends_nothing_is_not_an_off():
    rows = (build_rows_of_machine("cycle_states"),)
    blocks.register(CYCLE)
    try:
        assert catch_up.empty_counts(rows, "loop.machine:after") is False
        assert catch_up.empty_counts(rows, "act:light.a") is True and catch_up.empty_counts(rows, "x:y") is True
        assert catch_up.only_turns_off(RunState.empty(), (), RunState.empty(), empty=False) is False
        assert catch_up.only_turns_off(RunState.empty(), (), RunState.empty()) is True
    finally:
        blocks.REGISTRY.pop("cycle_states", None)


def test_left_line_names_a_machine_timer():
    run = RunState.empty()
    assert catch_up.thing("Washer", run, "washer.cycle:after", str) == "Washer after timer"
    assert catch_up.thing("Washer", run, "washer.cycle:for.running.0", str) == "Washer running timer"


# --- through Home Assistant ---------------------------------------------------------------------

WASHER = """\
recipe: washer_states
name: Washer
inputs:
  power:  {type: sensor, label: Power}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: washer.cycle, block: cycle_states, with: {power: $power}}
"""

OFF_AFTER = CYCLE_STATES_OFF_AFTER


def _washer(block_text: str, with_: str = "{power: $power}") -> Automation:
    blk = parse_block(block_text, "cycle_states", {})[0]
    recipes.use_blocks({"cycle_states": blk})
    r = parse(WASHER.replace("{power: $power}", with_), "washer_states")[0]
    rows = build_rows(r, {"power": POWER, "lights": ["light.a"]}, HouseSettings(), name="Washer")
    return Automation(id="washer", name="Washer", enabled=True, rows=rows)


def _seed(hass_storage, a: Automation, memory: dict, timers: dict) -> None:
    config_storage(hass_storage, a)
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": {"washer": {"memory": {"washer.cycle": memory},
                            "timers": {k: t.isoformat() for k, t in timers.items()}, "pending": {}}},
        "holds": {}, "lights": {}, "last_seen": None, "clean_stop": True}}


def _in_my_blocks(hass, text: str) -> None:
    """The block file in My blocks, as Roomwise reads it at its start (the blocks in use are its)."""
    folder = Path(hass.config.path("roomwise", "blocks"))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cycle_states.yaml").write_text(text, encoding="utf-8")


@pytest.fixture
async def rw_machine(hass, hass_storage, freezer):
    a = _washer(CYCLE_STATES)
    _in_my_blocks(hass, CYCLE_STATES)
    _seed(hass_storage, a, mem("finished", since=T0 - minutes(5)), {"washer.cycle:after": T0 + minutes(55)})
    hass.states.async_set(POWER, "0", {"friendly_name": "Washer plug power"})
    freezer.move_to(T0)
    yield await start_rw(hass)
    recipes.use_blocks({})


@pytest.fixture
async def rw_machine_with_off_after(hass, hass_storage, freezer):
    a = _washer(OFF_AFTER, "{power: $power, lights: $lights}")
    _in_my_blocks(hass, OFF_AFTER)
    _seed(hass_storage, a, mem("finished", since=T0 - minutes(5)), {"washer.cycle:after": T0 + minutes(55)})
    hass.states.async_set(POWER, "0", {"friendly_name": "Washer plug power"})
    freezer.move_to(T0)
    rw = await start_rw(hass)
    hass.states.async_set("light.a", "on", {"friendly_name": "Light A"})
    yield rw
    recipes.use_blocks({})


async def restart_after(hass, freezer, hours: float) -> None:
    entry = runtime_of(hass).entry
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=hours))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _entries(hass):
    return runtime_of(hass).history.entries(T0 - DAY, T0 + DAY)


def activity_sentences(hass) -> str:
    return "\n".join(e.sentence for e in _entries(hass))


def activity_whats(hass) -> list[str]:
    return [e.what for e in _entries(hass)]


def machine_state(_rw=None, hass=None) -> str:
    rt = runtime_of(hass) if hass is not None else _rw
    return rt.runtime.runs["washer"].memory["washer.cycle"]["state"]


async def test_after_older_than_catch_up_left_as_it_was(hass, rw_machine, freezer):   # coordinator
    await restart_after(hass, freezer, hours=3)
    assert "Left as it was: Washer after timer" in activity_sentences(hass) and machine_state(hass=hass) == "finished"
    assert runtime_of(hass).runtime.runs["washer"].timers == {}  # start re-armed it; it was left again


async def test_overdue_off_transition_runs_late(hass, rw_machine_with_off_after, freezer):
    await restart_after(hass, freezer, hours=3)
    assert calls(hass, "light", "turn_off") and "Turned off late after a restart: Light A" in activity_whats(hass)
    assert machine_state(hass=hass) == "idle"


async def test_a_machine_runs_in_home_assistant(hass, rw_machine, freezer):
    from .conftest import fire_time, set_state
    await restart_after(hass, freezer, hours=1)  # the after timer came due 5 min ago: it fires late
    assert machine_state(hass=hass) == "idle"
    await set_state(hass, POWER, "120")
    freezer.tick(timedelta(minutes=2))
    await fire_time(hass)
    assert machine_state(hass=hass) == "running"
    assert any(e.sentence.startswith("Started: ") and e.sentence.endswith(" above 10 W for 2 min")
               for e in _entries(hass))

