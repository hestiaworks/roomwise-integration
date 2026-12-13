"""Overdue turn-offs after a restart (Settings › Roomwise, on by default), and the catch-up races
the whole-branch review found (engine I1, I2).

Spec, "Engine settings and health": on, a turn-off older than the catch-up limit still happens at
start — already off: nothing sent, Activity "Already off"; on: turned off, Activity "Turned off
late after a restart". Overdue turn-ons are still left as they were. Off: everything older than
the limit is left as it was, as Home Assistant's own automations do.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace

import pytest

from custom_components.roomwise import runtime_of
from custom_components.roomwise.house import EngineSettings, validate_engine
from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0, m
from .conftest import DAY, calls, config_storage, fire_time, set_state, start
from .test_engine_settings import h, runtime_pending, set_engine

pytestmark = pytest.mark.usefixtures("echo_block")


def _lines(rw) -> list[str]:
    return [e.what for e in rw.history.entries(T0 - DAY, T0 + DAY)]


def test_the_switch_is_on_by_default_and_round_trips():
    assert EngineSettings().overdue_off is True
    assert EngineSettings.from_dict({"overdue_off": False}).overdue_off is False
    assert EngineSettings.from_dict(EngineSettings(overdue_off=False).to_dict()).overdue_off is False
    assert validate_engine({"overdue_off": "yes"}) == {"overdue_off": "On or off."}


async def test_an_overdue_turn_off_happens_at_start(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"hall": {"act:light.hall_led": T0 - h(3)}})
    hass.states.async_set("light.hall_led", "on", {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.hall_led"]}]
    last = rw.history.entries(T0 - DAY, T0 + DAY)[-1]
    assert last.what == "Turned off late after a restart: Hall LED" and last.key
    assert "was due at 22:00, 3 h ago" in last.sentence
    assert rw.runtime.runs["hall"].pending == {} and rw.coordinator.holds.holders("light.hall_led") == ()


async def test_an_overdue_turn_off_of_something_already_off_sends_nothing(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"hall": {"act:light.hall_led": T0 - h(3)}})
    hass.states.async_set("light.hall_led", "off", {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_off") == []
    assert rw.history.entries(T0 - DAY, T0 + DAY)[-1].what == "Already off: Hall LED"
    assert rw.coordinator.holds.holders("light.hall_led") == ()


async def test_an_overdue_turn_on_is_left_as_it_was(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"hall": {"act:light.hall_led": T0 - h(3)}})
    hass_storage["roomwise.runtime"]["data"]["runs"]["hall"]["pending"]["act:light.hall_led"]["action"]["kind"] = "light_on"
    hass.states.async_set("light.hall_led", "off", {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_on") == []
    assert _lines(rw)[-1].startswith("Left as it was: Hall LED on was due at 22:00")


async def test_switched_off_everything_overdue_is_left_as_it_was(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"hall": {"act:light.hall_led": T0 - h(3)}})
    hass_storage["roomwise"]["data"]["engine"] = {"overdue_off": False}
    hass.states.async_set("light.hall_led", "on", {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_off") == []
    assert _lines(rw)[-1] == "Left as it was: Hall LED off was due at 22:00, 3 h ago"


async def test_an_overdue_block_timer_that_turns_off_runs_at_start(hass, hass_storage, freezer):
    """The fan that stayed on ~5 h: a block's own timer that turns something off is not left."""
    runtime_pending(hass_storage, {"hall": {}})
    hass_storage["roomwise.runtime"]["data"]["runs"]["hall"]["timers"] = {"echo:late": (T0 - h(3)).isoformat()}
    hass_storage["roomwise.runtime"]["data"]["holds"] = {"light.a": {"hall": (T0 - h(4)).isoformat()}}
    hass.states.async_set("light.a", "on", {"friendly_name": "Light A"})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.a"]}]
    assert "Turned off late after a restart: Light A" in _lines(rw)
    assert rw.runtime.runs["hall"].timers == {}


# --- Pause all ending (engine I1) --------------------------------------------------------------

@pytest.fixture
def slow_lights(hass):
    """Light services that give the loop a turn, as real ones do."""
    from .conftest import _record, mock_services

    mock_services(hass)

    async def light(call):
        _record(hass, call)
        await asyncio.sleep(0)
        for eid in call.data["entity_id"]:
            old = hass.states.get(eid)
            hass.states.async_set(eid, "on" if call.service == "turn_on" else "off",
                                  dict(old.attributes) if old else {}, context=call.context)
        await asyncio.sleep(0)
    for service in ("turn_on", "turn_off"):
        hass.services.async_register("light", service, light)


async def test_ending_a_pause_never_fires_what_is_left_as_it_was(hass, hass_storage, freezer, slow_lights):
    lights = {"one": "light.one", "two": "light.two", "three": "light.three"}
    runtime_pending(hass_storage, {aid: {} for aid in lights})
    hass_storage["roomwise"]["data"]["engine"] = {"overdue_off": False}
    for eid in lights.values():
        hass.states.async_set(eid, "on")
    freezer.move_to(T0)
    rw = await start(hass)
    co = rw.coordinator
    await set_engine(hass, paused=True)
    due = {"one": m(10), "two": m(5), "three": h(3)}
    for aid, light in lights.items():
        await co.async_seed_memory(aid, "echo", {})
        run = rw.runtime.runs[aid]
        from custom_components.roomwise.blocks.base import Pending
        from custom_components.roomwise.model import Action
        run.pending[f"act:{light}"] = Pending(f"act:{light}", Action("light_off", (light,)), T0 - due[aid], None, "Echo")
    await set_engine(hass, paused=False)
    await hass.async_block_till_done()
    offs = [c["entity_id"] for c in calls(hass, "light", "turn_off")]
    assert ["light.three"] not in offs and sorted(offs) == [["light.one"], ["light.two"]]
    left = [x for x in _lines(rw) if x.startswith("Left as it was")]
    assert left == ["Left as it was: three off was due at 22:00, 3 h ago"]


async def test_ending_a_pause_turns_off_what_should_already_be_off(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"hall": {}})
    hass.states.async_set("light.hall_led", "on", {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    rw = await start(hass)
    await set_engine(hass, paused=True)
    from custom_components.roomwise.blocks.base import Pending
    from custom_components.roomwise.model import Action
    rw.runtime.runs["hall"].pending["act:light.hall_led"] = Pending(
        "act:light.hall_led", Action("light_off", ("light.hall_led",)), T0 - h(3), None, "Echo")
    await set_engine(hass, paused=False)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.hall_led"]}]
    assert "Turned off late after the pause: Hall LED" in _lines(rw)


# --- a block's first timer armed in the past (engine I2) ----------------------------------------

async def test_a_sensor_gone_silent_during_a_pause_is_still_told(hass, hass_storage, freezer):
    watch = replace(new_from_recipe("watchdog", None, {"entities": ["sensor.t"], "for_min": 120}, "Watchdog"),
                    enabled=True)
    config_storage(hass_storage, watch)
    hass.states.async_set("sensor.t", "21")
    freezer.move_to(T0)
    rw = await start(hass)
    await set_engine(hass, paused=True)
    await set_state(hass, "sensor.t", "unavailable")
    freezer.tick(3 * 3600)
    await fire_time(hass)
    await set_engine(hass, paused=False)
    await hass.async_block_till_done()
    assert calls(hass, "persistent_notification", "create"), _lines(rw)
    assert runtime_of(hass).runtime.runs[watch.id].timers == {}


# --- 0.3.2 (F7): a light that reads unavailable or unknown is not decided yet ---------------------------------
# Real: after a restart the stairs LED reads unavailable/unknown for a median 38 s (p90 80 s) while Roomwise's
# catch-up runs. It used to log "Already off", drop the hold and send nothing; the light then reported `on`.

from custom_components.roomwise.house import EngineSettings as _ES  # noqa: E402,F401


async def _restart_with(hass, hass_storage, freezer, light_state):
    runtime_pending(hass_storage, {"hall": {"act:light.hall_led": T0 - h(3)}})
    hass_storage["roomwise.runtime"]["data"]["holds"] = {"light.hall_led": {"hall": (T0 - h(4)).isoformat()}}
    hass.states.async_set("light.hall_led", light_state, {"friendly_name": "Hall LED"})
    freezer.move_to(T0)
    return await start(hass)


@pytest.mark.parametrize("gone", ["unavailable", "unknown"])
async def test_an_unavailable_light_waits_and_is_turned_off_when_it_reports_on(hass, hass_storage, freezer, gone):
    rw = await _restart_with(hass, hass_storage, freezer, gone)
    assert calls(hass, "light", "turn_off") == []
    assert not any(x.startswith("Already off") for x in _lines(rw))            # never says it was off
    assert rw.coordinator.holds.holders("light.hall_led") == ("hall",)           # the hold is kept
    assert "act:light.hall_led" in rw.runtime.runs["hall"].pending               # and so is the off
    await set_state(hass, "light.hall_led", "on", {"friendly_name": "Hall LED"})
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.hall_led"]}]
    assert "Turned off late after a restart: Hall LED" in _lines(rw)
    assert rw.runtime.runs["hall"].pending == {} and rw.coordinator.holds.holders("light.hall_led") == ()


async def test_an_unavailable_light_that_reports_off_is_then_already_off(hass, hass_storage, freezer):
    rw = await _restart_with(hass, hass_storage, freezer, "unavailable")
    await set_state(hass, "light.hall_led", "off", {"friendly_name": "Hall LED"})
    assert calls(hass, "light", "turn_off") == []
    assert _lines(rw)[-1] == "Already off: Hall LED"
    assert rw.coordinator.holds.holders("light.hall_led") == ()


async def test_the_waiting_off_never_fires_as_an_ordinary_timer(hass, hass_storage, freezer):
    rw = await _restart_with(hass, hass_storage, freezer, "unavailable")
    freezer.tick(60)
    await fire_time(hass)
    assert calls(hass, "light", "turn_off") == [] and "act:light.hall_led" in rw.runtime.runs["hall"].pending


async def test_a_light_that_never_reports_is_dropped_after_5_minutes_with_a_line(hass, hass_storage, freezer):
    rw = await _restart_with(hass, hass_storage, freezer, "unavailable")
    freezer.tick(5 * 60 + 1)
    await fire_time(hass)
    assert calls(hass, "light", "turn_off") == []
    assert _lines(rw)[-1].startswith("Left as it was: Hall LED off")
    assert "never reported" in rw.history.entries(T0 - DAY, T0 + DAY)[-1].sentence
    assert rw.runtime.runs["hall"].pending == {} and rw.coordinator.holds.holders("light.hall_led") == ()


async def test_a_light_that_reports_after_the_5_minutes_is_left_alone(hass, hass_storage, freezer):
    rw = await _restart_with(hass, hass_storage, freezer, "unavailable")
    freezer.tick(5 * 60 + 1)
    await fire_time(hass)
    await set_state(hass, "light.hall_led", "on", {"friendly_name": "Hall LED"})
    assert calls(hass, "light", "turn_off") == []


async def test_a_newer_off_made_while_waiting_is_not_hidden_or_fired_early(hass, hass_storage, freezer):
    """Fix wave N6: a fresh trigger puts a new `act:<light>` off (due later) while the light is still out."""
    from dataclasses import replace as _replace
    rw = await _restart_with(hass, hass_storage, freezer, "unavailable")
    run = rw.runtime.runs["hall"]
    old = run.pending["act:light.hall_led"]
    run.pending["act:light.hall_led"] = _replace(old, due=T0 + h(1))
    assert "act:light.hall_led" in {k for k in rw.coordinator._not_awaiting("hall", run).pending}
    await set_state(hass, "light.hall_led", "on", {"friendly_name": "Hall LED"})
    assert calls(hass, "light", "turn_off") == [] and ("hall", "act:light.hall_led") not in rw.coordinator._awaiting
    assert rw.runtime.runs["hall"].pending["act:light.hall_led"].due == T0 + h(1)
