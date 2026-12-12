"""Settings › Roomwise: pause all, catch up after a restart, sensors gone after, keep Activity for,
default notify targets (`house.EngineSettings`)."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from custom_components.roomwise.activity import Entry
from custom_components.roomwise.house import EngineSettings, validate_engine
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse
from custom_components.roomwise.recipes.kinds import resolve_notify

from .blocktest import T0, m
from .conftest import DAY, calls, config_storage, echo_automation, fire_time, set_state, start
from .test_e2e_switch import PRESENCE, WARDROBE, at_night, press, rw_switch_and_motion  # noqa: F401 - a fixture

pytestmark = pytest.mark.usefixtures("echo_block")


def h(n: float) -> timedelta:
    return timedelta(hours=n)


async def set_engine(hass, **values) -> None:
    from custom_components.roomwise import runtime_of

    co = runtime_of(hass).coordinator
    await co.async_set_engine(replace(co.engine_settings, **values))
    await hass.async_block_till_done()


# --- the settings themselves -------------------------------------------------------------------

def test_defaults_and_round_trip():
    e = EngineSettings()
    assert (e.paused, e.catch_up_min, e.gone_after_min, e.keep_days, e.notify_targets, e.overdue_off) == (
        False, 30, 10, 14, ("persistent",), True)
    e2 = EngineSettings(paused=True, catch_up_min=0, notify_targets=("notify.phone",))
    assert EngineSettings.from_dict(e2.to_dict()) == e2 and EngineSettings.from_dict({}) == e


def test_validate_engine_ranges():
    assert validate_engine({"catch_up_min": 1441, "gone_after_min": -1, "keep_days": 0, "paused": "yes"}) == {
        "catch_up_min": "From 0 to 1440 minutes.", "gone_after_min": "From 0 to 120 minutes.",
        "keep_days": "From 1 to 90 days.", "paused": "On or off."}
    assert validate_engine({"catch_up_min": 1440, "gone_after_min": 0, "keep_days": 90, "notify_targets": []}) == {}
    assert validate_engine({"keep_days": 2.5})["keep_days"] == "A whole number of days."


def test_empty_notify_targets_use_the_house_default():
    assert resolve_notify(None, EngineSettings(notify_targets=("notify.phone",))) == ("notify.phone",)
    assert resolve_notify([], EngineSettings(notify_targets=("notify.phone",))) == ()


RECIPE = """\
recipe: tell
name: Tell
version: 1
inputs:
  sensor: {type: sensor, label: Sensor}
  targets: {type: notify targets, default: house.notify_targets, label: Tell}
steps:
  - id: tell.when
    when:
      - {entity: $sensor, to: "on"}
  - {id: tell.do, then: {notify: $targets, message: "On"}}
words:
  does: "{sensor} on → tell {targets}"
  line: "{sensor} on → tell {targets}"
  tile: "A sensor on → tell someone"
"""


def test_a_recipe_default_of_house_notify_targets_reads_the_settings():
    r, problems = parse(RECIPE, "tell")
    assert r is not None, problems
    from custom_components.roomwise.house import HouseSettings

    rows = build_rows(r, {"sensor": "binary_sensor.a"}, HouseSettings(), "Tell", EngineSettings(notify_targets=("notify.phone",)))
    assert [x.action.targets for x in rows if x.kind == "then"] == [("notify.phone",)]
    rows = build_rows(r, {"sensor": "binary_sensor.a", "targets": []}, HouseSettings(), "Tell",
                      EngineSettings(notify_targets=("notify.phone",)))
    assert [x.action.targets for x in rows if x.kind == "then"] == [()]


# --- Pause all ---------------------------------------------------------------------------------

@pytest.fixture
async def rw_motion(hass, hass_storage, freezer):
    """The Echo turning light.a on when binary_sensor.a (named "motion") comes on; off 30 s later."""
    config_storage(hass_storage, echo_automation(sensor="binary_sensor.hall_motion"))
    freezer.move_to(T0)
    hass.states.async_set("automation.old_hall_light", "off")
    return await start(hass)


async def test_pause_all_nothing_new_happens(hass, rw_motion, freezer):
    await set_engine(hass, paused=True)
    await set_state(hass, "binary_sensor.hall_motion", "on"); freezer.tick(2); await fire_time(hass)
    assert calls(hass, "light", "turn_on") == [] and hass.states.get("automation.old_hall_light").state == "off"


async def test_pause_all_keeps_wall_switches_working(hass, rw_switch_and_motion, freezer):  # noqa: F811
    at_night(freezer)
    await set_engine(hass, paused=True)
    await press(hass, "single_left")
    assert calls(hass, "light", "turn_on") != []      # the press still works
    assert hass.states.get(WARDROBE).state == "on"


async def test_pause_all_stops_everything_else(hass, rw_switch_and_motion, freezer):  # noqa: F811
    at_night(freezer)
    await set_engine(hass, paused=True)
    await set_state(hass, PRESENCE, "on"); freezer.tick(2); await fire_time(hass)
    assert calls(hass, "light", "turn_on") == []


async def test_paused_timers_wait_and_a_short_pause_catches_up(hass, rw_motion, freezer):
    await set_state(hass, "binary_sensor.hall_motion", "on")
    assert rw_motion.coordinator.holds.holders("light.a") == ("echo_auto",)
    await set_engine(hass, paused=True)
    freezer.tick(60); await fire_time(hass)
    assert calls(hass, "light", "turn_off") == []                       # its off timer waits
    await set_engine(hass, paused=False)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.a"]}]
    assert rw_motion.history.entries(T0 - DAY, T0 + DAY)[-1].why.endswith("while Roomwise was paused")


async def test_a_long_pause_leaves_things_as_they_were(hass, rw_motion, freezer):
    """With "turn off what should already be off" switched off (`test_overdue.py` has it on)."""
    await set_engine(hass, overdue_off=False)
    await set_state(hass, "binary_sensor.hall_motion", "on")
    await set_engine(hass, paused=True)
    freezer.tick(3 * 3600); await fire_time(hass)
    await set_engine(hass, paused=False)
    assert calls(hass, "light", "turn_off") == [] and hass.states.get("light.a").state == "on"
    assert rw_motion.coordinator.holds.holders("light.a") == ()        # let go, without an off
    lines = [e.what for e in rw_motion.history.entries(T0 - DAY, T0 + DAY)]
    assert any(w.startswith("Left as it was: Echo late timer was due at 01:00, 3 h ago") for w in lines), lines


async def test_paused_shows_under_problems(hass, rw_motion):
    await set_engine(hass, paused=True)
    found = [p for p in rw_motion.coordinator.data["problems"] if p["key"] == "paused"]
    assert found and found[0]["title"] == "Roomwise is paused" and found[0]["severity"] == "info"
    await set_engine(hass, paused=False)
    assert not [p for p in rw_motion.coordinator.data["problems"] if p["key"] == "paused"]


async def test_pause_survives_a_restart(hass, rw_motion, freezer):
    from .conftest import reload

    await set_engine(hass, paused=True)
    rw = await reload(hass)
    assert rw.coordinator.engine_settings.paused
    await set_state(hass, "binary_sensor.hall_motion", "on")
    assert calls(hass, "light", "turn_on") == []


# --- Catch up after a restart --------------------------------------------------------------------

def _pending(due, light):
    return {"key": f"act:{light}", "action": {"kind": "light_off", "targets": [light]}, "due": due.isoformat(),
            "keep_on_while": None, "why": "Echo", "kept": False}


def runtime_pending(hass_storage, pending: dict) -> None:
    autos = [echo_automation(aid, aid.capitalize(), f"binary_sensor.{aid}") for aid in pending]
    config_storage(hass_storage, *autos)
    runs = {aid: {"memory": {}, "timers": {}, "pending": {k: _pending(due, k.removeprefix("act:")) for k, due in p.items()}}
            for aid, p in pending.items()}
    holds = {k.removeprefix("act:"): {aid: (T0 - h(4)).isoformat()} for aid, p in pending.items() for k in p}
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": runs, "holds": holds, "lights": {}, "last_seen": None, "clean_stop": True}}


async def test_catch_up_limit(hass, hass_storage, freezer):
    """With "turn off what should already be off" switched off (`test_overdue.py` has it on)."""
    runtime_pending(hass_storage, {"stairs": {"act:light.kitchen_led": T0 - m(10)}, "hall": {"act:light.hall_led": T0 - h(3)}})
    hass_storage["roomwise"]["data"]["engine"] = {"overdue_off": False}
    hass.states.async_set("light.kitchen_led", "on", {"friendly_name": "Kitchen LED"})
    hass.states.async_set("light.hall_led", "on", {"friendly_name": "Hall LED"})
    freezer.move_to(T0); rw = await start(hass)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.kitchen_led"]}]
    assert rw.history.entries(T0 - DAY, T0 + DAY)[-1].what.startswith("Left as it was: Hall LED off was due at")
    last = rw.history.entries(T0 - DAY, T0 + DAY)[-1]
    assert last.what == "Left as it was: Hall LED off was due at 22:00, 3 h ago" and last.key
    assert rw.coordinator.holds.holders("light.hall_led") == ()
    assert rw.runtime.runs["hall"].pending == {}


async def test_catch_up_zero_drops_everything_missed(hass, hass_storage, freezer):
    runtime_pending(hass_storage, {"stairs": {"act:light.kitchen_led": T0 - m(1)}})
    hass_storage["roomwise"]["data"]["engine"] = {"catch_up_min": 0, "overdue_off": False}
    hass.states.async_set("light.kitchen_led", "on", {"friendly_name": "Kitchen LED"})
    freezer.move_to(T0); await start(hass)
    assert calls(hass, "light", "turn_off") == []


# --- A sensor counts as gone after ----------------------------------------------------------------

@pytest.fixture
async def rw_watch(hass, hass_storage, freezer):
    config_storage(hass_storage, echo_automation(watch="binary_sensor.b"))
    freezer.move_to(T0)
    hass.states.async_set("binary_sensor.b", "on")
    return await start(hass)


def _seen(rw) -> list[str]:
    return rw.runtime.runs["echo_auto"].memory["echo"]["seen"]


async def test_a_sensor_gone_keeps_its_last_reading_until_the_hold_ends(hass, rw_watch, freezer):
    before = len(_seen(rw_watch))
    await set_state(hass, "binary_sensor.b", "unavailable")
    assert len(_seen(rw_watch)) == before and rw_watch.coordinator.states_view["binary_sensor.b"].state == "on"
    freezer.tick(9 * 60); await fire_time(hass)
    assert len(_seen(rw_watch)) == before
    freezer.tick(61); await fire_time(hass)
    assert len(_seen(rw_watch)) == before + 1 and rw_watch.coordinator.states_view["binary_sensor.b"].state == "unavailable"


async def test_a_sensor_back_within_the_hold_is_no_change(hass, rw_watch, freezer):
    before = len(_seen(rw_watch))
    await set_state(hass, "binary_sensor.b", "unavailable"); freezer.tick(60); await fire_time(hass)
    await set_state(hass, "binary_sensor.b", "on"); freezer.tick(15 * 60); await fire_time(hass)
    assert len(_seen(rw_watch)) == before


async def test_gone_after_zero_is_0_1(hass, rw_watch, freezer):
    await set_engine(hass, gone_after_min=0)
    before = len(_seen(rw_watch))
    await set_state(hass, "binary_sensor.b", "unavailable")
    assert len(_seen(rw_watch)) == before + 1


# --- Keep Activity for ------------------------------------------------------------------------------

def add_entry_days_ago(rw, days: int) -> None:
    rw.history.add(Entry(T0 - timedelta(days=days), None, "House", "Old line", "", "Old line.", (), key=False))


async def test_activity_kept_for_setting(hass, rw, freezer):
    await set_engine(hass, keep_days=3); add_entry_days_ago(rw, 4); await rw.history.async_flush()
    assert rw.history.entries(T0 - 10 * DAY, T0) == []


async def test_a_shorter_keep_prunes_what_is_there(hass, rw, freezer):
    add_entry_days_ago(rw, 5)
    assert len(rw.history.entries(T0 - 10 * DAY, T0)) == 1
    await set_engine(hass, keep_days=3)
    assert rw.history.entries(T0 - 10 * DAY, T0) == []


# --- websocket -----------------------------------------------------------------------------------

async def test_engine_get_and_save(hass, rw, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "roomwise/engine/get"})
    r = await client.receive_json()
    assert r["result"] == {"engine": EngineSettings().to_dict()}
    await client.send_json({"id": 2, "type": "roomwise/engine/save", "engine": {"keep_days": 0}})
    assert (await client.receive_json())["result"] == {"errors": {"keep_days": "From 1 to 90 days."}}
    await client.send_json({"id": 3, "type": "roomwise/engine/save", "engine": {"paused": True, "notify_targets": ["notify.phone"]}})
    assert (await client.receive_json())["result"] == {"ok": True}
    assert rw.coordinator.engine_settings.paused and rw.config.engine.notify_targets == ("notify.phone",)
