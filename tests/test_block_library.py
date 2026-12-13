"""The Blocks library (`blocks/library/*.yaml`): `light_for_a_while` and `cycle_states`.

`cycle_states` is the test of the state-machine format: on random power traces it makes the same
state changes, at the same moments, as the Appliance block's cycle detector (`blocks/cycle.py`)."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

import pytest

from custom_components.roomwise import recipes
from custom_components.roomwise.blocks.base import Ctx, Input, Reading
from custom_components.roomwise.blocks.cycle import CycleDetector, Settings, next_check
from custom_components.roomwise.blocks.machine import MachineBlock
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.recipes import BLOCK_LIBRARY, BLOCK_LIBRARY_DIR, ensure_block_library
from custom_components.roomwise.recipes.blockfile import parse_block

from .blocktest import T0, UTC

POWER = "sensor.washer_power"

ensure_block_library()


def read_lib_block(bid: str) -> str:
    return (BLOCK_LIBRARY_DIR / f"{bid}.yaml").read_text(encoding="utf-8")


def test_library_blocks_parse_clean():
    assert sorted(BLOCK_LIBRARY) == ["cycle_states", "light_for_a_while"]
    for bid in BLOCK_LIBRARY:
        assert parse_block(read_lib_block(bid), bid)[1] == []


def test_ensure_block_library_reads_once():
    before = dict(BLOCK_LIBRARY)
    ensure_block_library()
    assert all(BLOCK_LIBRARY[k] is v for k, v in before.items())


def test_light_for_a_while_as_the_brief_gives_it():
    b = BLOCK_LIBRARY["light_for_a_while"]
    assert (b.kind, b.version, b.outputs) == ("steps", 1, ("done",))
    assert [(i.key, i.kind, i.default, i.label) for i in b.inputs] == [
        ("lights", "lights", None, "Lights"), ("for_s", "seconds", 60, "Off after")]
    assert b.words["does"] == "{lights} on, off after {for_s|minutes}"
    assert [s["id"] for s in b.steps] == ["on", "off", "done"]


def test_cycle_states_as_the_brief_gives_it():
    b = BLOCK_LIBRARY["cycle_states"]
    app = recipes.LIBRARY["appliance"]
    labels = {i.key: i.label for i in app.inputs}
    assert (b.kind, b.version, b.outputs, b.start) == ("states", 1, ("started", "finished"), "idle")
    assert [(i.key, i.kind, i.default) for i in b.inputs] == [
        ("power", "sensor", None), ("start_w", "watts", 10), ("start_min", "minutes", 2), ("idle_w", "watts", 5),
        ("finish_min", "minutes", 10), ("finished_min", "minutes", 60), ("lockout_min", "minutes", 5)]
    assert {i.key: i.label for i in b.inputs} == {k: labels[k] for k in (i.key for i in b.inputs)}
    assert dict(b.remember) == {"started_at": None, "finished_at": None}
    assert dict(b.makes) == {"state": {"value": "state", "domain": "sensor", "name": "{automation_name} cycle",
                                       "options": ["idle", "running", "finished"]}}
    assert sorted(b.states) == ["finished", "idle", "running"]


# --- The cycle, two ways -----------------------------------------------------------------

def power_trace(rng: random.Random, hours: float) -> list[tuple[datetime, float | None]]:
    """Readings 0–2000 W over `hours`: standby, washes with pauses mid-wash, the door opened (a short
    spike) soon after a finish, readings at a limit exactly, and the plug unavailable for a while
    (None). Times carry microseconds, so a reading never falls on a timer's instant."""
    t = T0 + timedelta(microseconds=rng.randrange(1, 10**6))
    end = T0 + timedelta(hours=hours)
    out: list[tuple[datetime, float | None]] = []

    def read(watts: float | None, gap: float) -> None:
        nonlocal t
        out.append((t, watts))
        t += timedelta(seconds=gap, microseconds=rng.randrange(1, 10**6))

    while t < end:
        what = rng.random()
        if what < 0.3:  # standby
            for _ in range(rng.randrange(1, 40)):
                read(rng.choice([0, 0.5, 1.2, 2, 3, 4.9]), rng.uniform(5, 400))
        elif what < 0.65:  # a wash, with pauses
            for _ in range(rng.randrange(3, 12)):
                for _ in range(rng.randrange(1, 30)):
                    read(rng.uniform(11, 2000) if rng.random() < 0.9 else rng.choice([5, 10, 10.5, 6]),
                         rng.uniform(3, 90))
                for _ in range(rng.randrange(0, 6)):  # a pause: below idle, for under or over the finish time
                    read(rng.choice([0, 1, 2, 4, 5, 9]), rng.uniform(10, 120))
        elif what < 0.8:  # the door opened soon after: a short spike
            read(rng.uniform(11, 300), rng.uniform(5, 200))
            read(rng.choice([0, 1, 2]), rng.uniform(5, 300))
        elif what < 0.9:  # a limit exactly
            read(rng.choice([5, 10, 5.0, 10.0]), rng.uniform(5, 300))
        else:  # a long quiet (the plug going unavailable is the detector's own: 0.3.2 pauses the cycle, see test_cycle_032)
            read(rng.choice([0, 1, 2]), rng.uniform(10, 2400))
    return out


def settings_of(rng: random.Random, seed: int) -> dict:
    """The defaults for the first seeds; then other values, with idle ≤ start and the lockout never
    equal to the time "finished" shows (both timers on one instant: the order would be a coin)."""
    if seed < 5:
        return {"start_w": 10, "start_min": 2, "idle_w": 5, "finish_min": 3, "finished_min": 60, "lockout_min": 5}
    start_w = rng.choice([5, 10, 20, 50])
    finished_min = rng.choice([1, 10, 30, 60])
    return {"start_w": start_w, "start_min": rng.choice([0, 1, 2, 5]), "idle_w": rng.choice([w for w in (2, 5, 10) if w <= start_w]),
            "finish_min": rng.choice([0, 1, 3, 8]), "finished_min": finished_min,
            "lockout_min": rng.choice([m for m in (0, 2, 5, 15, 90) if m != finished_min])}


def detector_changes(trace, s: dict, end: datetime) -> list[tuple[datetime, str]]:
    """The cycle detector as the Appliance block drives it: each reading, and a look at `next_check`."""
    d = CycleDetector(Settings(s["start_w"], s["start_min"], s["idle_w"], s["finish_min"], s["finished_min"],
                               s["lockout_min"], False))
    out: list[tuple[datetime, str]] = []
    now = T0

    def ticks_until(until: datetime) -> None:
        nonlocal now
        for _ in range(1000):
            due = next_check(d, now)
            if due is None or due >= until:
                return
            now = max(due, now)
            before = d.state
            d.tick(now)
            if d.state != before:
                out.append((now, d.state))
        raise AssertionError("the detector's checks never settle")

    for t, watts in trace:
        ticks_until(t)
        now, before = t, d.state
        d.power(watts, t)
        if d.state != before:
            out.append((t, d.state))
    ticks_until(end)
    return out


def machine_changes(trace, s: dict, end: datetime) -> list[tuple[datetime, str]]:
    """`cycle_states` run as the engine runs a block: each reading as a state change, each timer at
    its time; every change of state it makes, in order."""
    block = MachineBlock(BLOCK_LIBRARY["cycle_states"])
    settings = {"power": POWER, **s}
    out: list[tuple[datetime, str]] = []
    timers: dict[str, datetime] = {}
    reading: Reading | None = None

    def ctx(now: datetime) -> Ctx:
        return Ctx(now=now, period="day", states={POWER: reading} if reading else {}, house=HouseSettings(),
                   names={POWER: "Washer power"}, tz=UTC)

    def apply(res, now: datetime) -> dict:
        for line in res.log:
            old, _, new = line.why.rpartition(": ")[2].partition(" → ")
            if new and new != old:
                out.append((now, new))
        for name in res.cancel:
            timers.pop(name, None)
        for tm in res.timers:
            timers[tm.name] = tm.at
        return dict(res.memory)

    memory = apply(block.step(settings, {}, Input("start"), ctx(T0)), T0)

    def timers_until(until: datetime) -> None:
        nonlocal memory
        for _ in range(1000):
            due = sorted((at, name) for name, at in timers.items() if at < until)
            if not due:
                return
            at, name = due[0]
            del timers[name]
            memory = apply(block.step(settings, memory, Input("timer", timer=name), ctx(at)), at)
        raise AssertionError("the machine's timers never settle")

    for t, watts in trace:
        timers_until(t)
        old, reading = reading, Reading("unavailable" if watts is None else f"{watts:g}", changed=t)
        inp = Input("state", entity=POWER, old=old, new=reading)
        memory = apply(block.step(settings, memory, inp, ctx(t)), t)
    timers_until(end)
    return out


@pytest.mark.parametrize("seed", range(50))
def test_cycle_states_matches_the_detector(seed):
    rng = random.Random(seed)
    s = settings_of(rng, seed)
    trace = power_trace(rng, hours=12)
    end = trace[-1][0] + timedelta(hours=3)
    want = detector_changes(trace, s, end)
    assert sum(1 for _, st in want if st == "running") >= 1  # the trace has washes in it
    assert machine_changes(trace, s, end) == want


def test_a_hold_goes_on_into_the_next_state():
    """Above the start power since before "finished" ended: idle counts from then, as the detector."""
    block = MachineBlock(BLOCK_LIBRARY["cycle_states"])
    began = T0 - timedelta(minutes=1)
    memory = {"state": "finished", "since": (T0 - timedelta(minutes=60)).isoformat(),
              "vars": {"started_at": None, "finished_at": (T0 - timedelta(minutes=60)).isoformat()},
              "held": {"finished.0": began.isoformat()}}
    ctx = Ctx(now=T0, period="day", states={POWER: Reading("800")}, house=HouseSettings(), names={}, tz=UTC)
    res = block.step({"power": POWER}, memory, Input("timer", timer="after"), ctx)
    assert res.memory["state"] == "idle" and res.memory["held"] == {"idle.0": began.isoformat()}
    assert {t.name: t.at for t in res.timers}["for.idle.0"] == began + timedelta(minutes=2)
