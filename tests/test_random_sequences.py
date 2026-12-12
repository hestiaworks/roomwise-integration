"""Random event orders, with restarts, keep the invariants (`tests/sim.py`).

The defaults keep the full run quick; a longer search:
`ROOMWISE_FUZZ_SEEDS=200 ROOMWISE_FUZZ_EVENTS=2000 ROOMWISE_FUZZ_HA_EVENTS=300 pytest tests/test_random_sequences.py`.
"""
from __future__ import annotations

import os
import random
from dataclasses import replace
from datetime import timedelta

import pytest

from custom_components.roomwise import runtime_of
from custom_components.roomwise.holds import HoldBook
from custom_components.roomwise.recipes import ensure_library, new_from_recipe, use_blocks

from .blocktest import T0, m
from .conftest import config_storage, fire_time, set_state, start, turn_off_by_hand, turn_on_by_hand
from .sim import FORMS, Sim, SimEvent, events, house_of_every_recipe
from .stairs import v3

SEEDS = range(int(os.environ.get("ROOMWISE_FUZZ_SEEDS", 10)))
N = int(os.environ.get("ROOMWISE_FUZZ_EVENTS", 1000))
HA_N = int(os.environ.get("ROOMWISE_FUZZ_HA_EVENTS", 60))


@pytest.fixture
def blocks_in_use():
    """`house_of_every_recipe` puts the sim's block files in use; they go again after the test."""
    yield
    use_blocks({})


@pytest.mark.usefixtures("blocks_in_use")
@pytest.mark.parametrize("seed", SEEDS)
def test_random_orders_keep_the_invariants(seed):
    sim = Sim(house_of_every_recipe(), seed)
    for ev in events(random.Random(seed), sim.automations, N):
        sim.step(ev)
        sim.check()  # raises with the seed, the event's index and the last 20 events


# --- the same through Home Assistant ------------------------------------------------------------

def _ha_automations():
    """Two motion lights and the stairs: light.a, light.b and light.c have two holders each."""
    ensure_library()
    out = {}
    for aid in ("motion_one", "motion_two", "stairs"):
        rid, form = FORMS[aid]
        out[aid] = replace(new_from_recipe(rid, None, form, aid.replace("_", " ").capitalize()), id=aid, enabled=True)
    return out


HA_AUTOMATIONS = _ha_automations()


@pytest.fixture
async def rw_three_lights_two_holders(hass, hass_storage, freezer):
    config_storage(hass_storage, *HA_AUTOMATIONS.values())
    for light in ("light.a", "light.b", "light.c"):
        hass.states.async_set(light, "off")
    freezer.move_to(T0)
    return await start(hass)


async def _tick(hass, freezer, seconds: float, every: float = 60.0) -> None:
    """The clock moves on `every` seconds at a time, timers firing as they come due."""
    left = seconds
    while left > 0:
        step = min(left, every)
        freezer.tick(timedelta(seconds=step))
        await fire_time(hass)
        left -= step


async def apply_to_hass(hass, freezer, ev: SimEvent) -> None:
    if ev.kind == "state":
        await set_state(hass, ev.entity, ev.value)
    elif ev.kind == "hand":
        await (turn_on_by_hand if ev.value == "on" else turn_off_by_hand)(hass, ev.entity)
    elif ev.kind in ("wait", "day"):
        await _tick(hass, freezer, ev.seconds, 60.0 if ev.kind == "wait" else 900.0)
    elif ev.kind == "pause":  # Settings › Roomwise: Pause all on, or off (catching up)
        co = runtime_of(hass).coordinator
        await co.async_set_engine(replace(co.engine_settings, paused=not co.engine_settings.paused))
        await hass.async_block_till_done()
    elif ev.kind == "restart":  # Roomwise stops, time passes, it starts again
        entry = runtime_of(hass).entry
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        freezer.tick(timedelta(seconds=ev.seconds))
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


def no_off_while_held(hass, book: HoldBook) -> list[str]:
    """Every light someone holds is on; returns the ones that are not."""
    return [light for light in book.to_dict() if (s := hass.states.get(light)) is None or s.state != "on"]


@pytest.mark.parametrize("seed", range(3))
async def test_random_orders_through_the_coordinator(hass, rw_three_lights_two_holders, freezer, seed):
    for i, ev in enumerate(events(random.Random(seed), HA_AUTOMATIONS, HA_N)):
        await apply_to_hass(hass, freezer, ev)
        co = runtime_of(hass).coordinator
        assert no_off_while_held(hass, co.holds) == [], (seed, i, str(ev), co.holds.to_dict())


# --- what the random orders found ------------------------------------------------------------

async def test_seed_0_a_timer_left_at_start_is_not_re_armed_by_its_block(hass, hass_storage, freezer):
    """Seed 0: Home Assistant off for 95 min mid-passage. The window timer, due long ago, is left
    as it was, but the Direction block's `start` re-armed it from memory and it fired at once.
    (With "turn off what should already be off" switched off; on, the one end runs — below.)"""
    _seed_0_store(hass_storage, overdue_off=False)
    hass.states.async_set("binary_sensor.b", "off")
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.runtime.runs["stairs"].timers == {}
    await fire_time(hass)
    assert rw.runtime.runs["stairs"].memory["stairs.direction"].get("first") == "a"  # one end never ran
    assert [e.what for e in rw.history.entries(T0 - m(200), T0 + m(1))][-1].startswith("Left as it was: Stairs")


async def test_seed_0_with_overdue_turn_offs_the_one_end_turns_the_stairs_off(hass, hass_storage, freezer):
    _seed_0_store(hass_storage, overdue_off=True)
    hass.states.async_set("binary_sensor.b", "off")
    hass.states.async_set("light.a", "on")
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.runtime.runs["stairs"].timers == {}
    assert rw.runtime.runs["stairs"].memory["stairs.direction"].get("first") is None  # the one end ran
    assert hass.states.get("light.a").state == "off"  # its turn-off, as the recipe says, now
    assert [e.what for e in rw.history.entries(T0 - m(200), T0 + m(1))][-1] == "Turned off late after a restart: a"


def _seed_0_store(hass_storage, overdue_off: bool) -> None:
    ensure_library()
    a = replace(new_from_recipe("staircase", None, v3({"bottom": "binary_sensor.b", "lights": ["light.a"]}), "Stairs"),
                id="stairs", enabled=True)
    config_storage(hass_storage, a)
    hass_storage["roomwise"]["data"]["engine"] = {"overdue_off": overdue_off}
    passage = {"first": "a", "at": (T0 - m(95)).isoformat(), "a_m": None, "period": "night", "live": True}
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": {"stairs": {"memory": {"stairs.direction": passage},
                            "timers": {"stairs.direction:window": (T0 - m(95) + timedelta(seconds=30)).isoformat()},
                            "pending": {}}},
        "holds": {}, "lights": {}, "last_seen": None, "clean_stop": True}}
