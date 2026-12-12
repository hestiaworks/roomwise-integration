"""The coordinator: runs, holds, own changes, restart catch-up, saving, notify targets."""

from dataclasses import replace

import pytest
from homeassistant.core import Context

from custom_components.roomwise.model import Automation, Row, Trigger

from .blocktest import T0, m, s
from .conftest import (
    ADDON,
    DAY,
    calls,
    config_storage,
    echo_automation,
    fire_echo_off,
    fire_time,
    ha_start_automation,
    ha_starts,
    last_call_context,
    reload,
    runtime_storage,
    set_state,
    start,
)

pytestmark = pytest.mark.usefixtures("echo_block")


async def test_runs_and_holds(hass, rw):
    await set_state(hass, "binary_sensor.a", "on")
    assert calls(hass, "light", "turn_on") == [{"entity_id": ["light.a"], "brightness_pct": 10}]
    assert rw.coordinator.holds.holders("light.a") == ("echo_auto",)


async def test_own_change_is_not_by_hand(hass, rw):
    await set_state(hass, "binary_sensor.a", "on")
    assert rw.coordinator.own.owner(last_call_context(hass).id) == "echo_auto"


async def test_hold_of_another_keeps_the_light_on(hass, rw_two_echoes):
    await set_state(hass, "binary_sensor.a", "on"); await set_state(hass, "binary_sensor.b", "on")
    await fire_echo_off(hass, "echo_a")
    assert calls(hass, "light", "turn_off") == [] and rw_two_echoes.history.entries(T0 - DAY, T0 + DAY)[-1].what == "Light A stays on: Echo B still holds it"


async def test_late_timers_fire_at_start(hass, hass_storage, freezer):
    runtime_storage(hass_storage, timers={"echo_auto": {"echo:late": T0 - m(2)}}, holds={"light.a": ["echo_auto"]})
    freezer.move_to(T0)
    rw = await start(hass)
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.a"]}]
    assert rw.history.entries(T0 - DAY, T0 + DAY)[-1].why.endswith("while Home Assistant was off")


async def test_runtime_saved_at_once_when_long_timer_set(hass, hass_storage, rw_late_1800):   # Echo with late_s=1800
    await set_state(hass, "binary_sensor.a", "on")
    assert "echo:late" in hass_storage["roomwise.runtime"]["data"]["runs"]["echo_auto"]["timers"]


async def test_stores_exist_and_versioned_after_first_start(hass, hass_storage, rw):
    await rw.coordinator.async_stop()
    assert {k: hass_storage[k]["version"] for k in ("roomwise", "roomwise.runtime", "roomwise.history")} == {"roomwise": 1, "roomwise.runtime": 1, "roomwise.history": 1}


async def test_notify_targets_resolved(hass, rw):
    await rw.coordinator.async_notify(("notify.phone_entity", "notify.mobile_app_phone", "persistent"), "T", "M")
    assert calls(hass, "notify", "send_message") == [{"entity_id": ["notify.phone_entity"], "title": "T", "message": "M"}]
    assert calls(hass, "notify", "mobile_app_phone") == [{"title": "T", "message": "M"}]
    assert calls(hass, "persistent_notification", "create")[0]["title"] == "T"


# --- beyond the brief's list: behaviour its execution rules describe ---

async def test_last_holder_letting_go_turns_the_light_off(hass, rw_two_echoes):
    await set_state(hass, "binary_sensor.a", "on"); await set_state(hass, "binary_sensor.b", "on")
    await fire_echo_off(hass, "echo_a")
    await fire_echo_off(hass, "echo_b")
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.a"]}]
    assert rw_two_echoes.coordinator.holds.holders("light.a") == ()


async def test_light_off_by_hand_drops_every_hold_and_tells_the_holders(hass, hass_storage, freezer):
    config_storage(hass_storage, echo_automation(watch="light.a"))
    freezer.move_to(T0)
    rw = await start(hass)
    await set_state(hass, "binary_sensor.a", "on")
    await set_state(hass, "light.a", "off", {"friendly_name": "Light A"}, context=Context(user_id="someone"))
    assert rw.coordinator.holds.holders("light.a") == ()
    # its own light going on, then the off by hand, delivered once
    assert rw.runtime.runs["echo_auto"].memory["echo"]["seen"] == ["start", "trigger", "state", "state"]


async def test_own_off_is_not_by_hand(hass, rw_two_echoes):
    await set_state(hass, "binary_sensor.a", "on")
    await fire_echo_off(hass, "echo_a")                       # Roomwise turns light.a off itself
    assert rw_two_echoes.runtime.runs["echo_a"].memory["echo"]["seen"] == ["start", "trigger", "timer"]


async def test_timer_fires_on_time(hass, rw, freezer):
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    await set_state(hass, "binary_sensor.a", "on")
    freezer.tick(s(31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls(hass, "light", "turn_off") == [{"entity_id": ["light.a"]}]


async def test_start_input_reaches_every_automation(hass, hass_storage, freezer):
    runtime_storage(hass_storage, automations=(echo_automation(),))
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.runtime.runs["echo_auto"].memory["echo"]["seen"] == ["start"]


async def test_failed_call_logs_a_key_line(hass, rw):
    from homeassistant.exceptions import HomeAssistantError

    async def refuse(call):
        raise HomeAssistantError("The light does not answer")

    hass.services.async_register("light", "turn_on", refuse)
    await set_state(hass, "binary_sensor.a", "on")
    last = rw.history.entries(T0 - DAY, T0 + DAY)[-1]
    assert last.key and last.what == "Couldn't turn Light A on" and "does not answer" in last.why
    assert "light.a" in rw.coordinator.failed


async def test_put_automation_is_saved_and_listened_to(hass, hass_storage, rw):
    await rw.coordinator.async_put_automation(echo_automation("echo_c", "Echo C", "binary_sensor.c"))
    assert "echo_c" in hass_storage["roomwise"]["data"]["automations"]
    await set_state(hass, "binary_sensor.c", "on")
    assert rw.coordinator.holds.holders("light.a") == ("echo_c",)


async def test_period_change_is_a_routine_line(hass, rw, freezer):
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    seen = []
    rw.coordinator.async_add_listener(lambda: seen.append(1))
    freezer.move_to(T0 + DAY / 2)                              # past sunrise
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    day = [e for e in rw.history.entries(T0 - DAY, T0 + DAY) if e.what == "Day starts"]
    assert seen and day and not day[0].key
    # as the canvas words "Night starts": Settings · 23:00, and why in a sentence
    assert day[0].why == "Settings · Sunrise"
    assert day[0].sentence == ("Day starts at sunrise, as set in Settings. "
                               "Lights that come on from now use their day brightness.")
    assert [(c.cls, c.name, c.sub) for c in day[0].chain] == [("cond", "Day starts", "Sunrise")]


async def test_catch_up_fires_every_overdue_timer_late_even_when_lights_are_slow(hass, hass_storage, freezer):
    import asyncio

    autos = tuple(echo_automation(f"echo_{x}", f"Echo {x.upper()}", f"binary_sensor.{x}") for x in "abc")
    runtime_storage(hass_storage, automations=autos,
                    timers={a.id: {"echo:late": T0 - m(3 - i)} for i, a in enumerate(autos)})
    freezer.move_to(T0)
    from .conftest import mock_services
    mock_services(hass)
    hass.states.async_set("light.a", "on", {"friendly_name": "Light A"})

    async def slow_off(call):                                  # a real light answers after a few yields
        for _ in range(3):
            await asyncio.sleep(0)
        hass.data["roomwise_test_calls"].append(call)
        hass.states.async_set("light.a", "off", {"friendly_name": "Light A"}, context=call.context)

    hass.services.async_register("light", "turn_off", slow_off)
    rw = await start(hass)
    lines = [e for e in rw.history.entries(T0 - DAY, T0 + DAY) if e.automation_id]
    assert [e.automation_id for e in lines] == ["echo_a", "echo_b", "echo_c"]
    assert all(e.key and e.why.endswith("while Home Assistant was off") for e in lines)


def test_rows_of_builds_recipe_linked_automations(hass, rw):
    from custom_components.roomwise.recipes import new_from_recipe

    a = new_from_recipe("motion_light", "toilet", {"sensors": ["binary_sensor.a"]}, "Toilet light")
    assert [r.id for r in rw.coordinator.rows_of(a)] == ["motion.when", "motion.presence"]


# --- Home Assistant's own start, time of day ------------------------------------------------

async def test_reload_does_not_fire_ha_start(hass, rw_ha_start, freezer):   # in test_coordinator.py
    await reload(hass); freezer.tick(301); await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == []


async def test_real_start_restarts_the_addon_once_after_5_min(hass, hass_storage, freezer):
    from homeassistant.core import CoreState

    config_storage(hass_storage, ha_start_automation())
    freezer.move_to(T0)
    hass.set_state(CoreState.not_running)
    await start(hass)
    await ha_starts(hass)
    freezer.tick(299); await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == []
    freezer.tick(2); await fire_time(hass)
    freezer.tick(600); await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == [{"addon": ADDON}]


async def test_set_up_while_home_assistant_is_starting_counts_as_its_start(hass, hass_storage, freezer):
    """Roomwise's setup ran late, after the start event: Home Assistant is still `starting`."""
    from homeassistant.core import CoreState

    config_storage(hass_storage, ha_start_automation())
    freezer.move_to(T0)
    hass.set_state(CoreState.starting)
    await start(hass)
    hass.set_state(CoreState.running)
    freezer.tick(301); await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == [{"addon": ADDON}]


async def test_a_wait_left_by_the_last_boot_is_not_carried_into_this_one(hass, hass_storage, freezer):
    """Home Assistant went down mid-wait and came back after it was due: one restart, 5 min after this start."""
    from homeassistant.core import CoreState

    a = ha_start_automation()
    runtime_storage(hass_storage, automations=(a,), timers={a.id: {"ha_start.when:wait": T0 - m(1)}})
    freezer.move_to(T0)
    hass.set_state(CoreState.not_running)
    await start(hass)
    await ha_starts(hass)
    assert calls(hass, "hassio", "addon_restart") == []
    freezer.tick(301); await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == [{"addon": ADDON}]


async def test_tariff_is_synced_at_the_real_start(hass, hass_storage, freezer):
    from homeassistant.core import CoreState
    from custom_components.roomwise.model import Automation
    from custom_components.roomwise.recipes import new_from_recipe

    a = new_from_recipe("tariff", None, {"source": "binary_sensor.night_tariff",
                                         "selects": ["select.washing_machine_monthly"]}, "Tariff")
    config_storage(hass_storage, Automation(a.id, a.name, enabled=True, recipe=a.recipe))
    freezer.move_to(T0)
    hass.states.async_set("binary_sensor.night_tariff", "on")
    hass.set_state(CoreState.not_running)
    await start(hass)
    assert calls(hass, "select", "select_option") == []
    await ha_starts(hass)
    assert calls(hass, "select", "select_option") == [{"entity_id": ["select.washing_machine_monthly"], "option": "night"}]
    await reload(hass)
    assert len(calls(hass, "select", "select_option")) == 1


async def test_time_trigger_fires_once_across_the_autumn_change(hass, hass_storage, freezer):
    """2026-10-25 in Kyiv: 03:00–04:00 comes twice; a 03:30 trigger fires at the first 03:30 only."""
    from datetime import UTC, datetime

    from custom_components.roomwise.model import Action, Automation, Row, Trigger

    a = Automation("night_on", "Night on", enabled=True, rows=(
        Row("n.when", "when", triggers=(Trigger("time", at="03:30"),)),
        Row("n.on", "then", action=Action("turn_on", ("light.a",))),
    ))
    config_storage(hass_storage, a)
    freezer.move_to(datetime(2026, 10, 25, 0, 0, tzinfo=UTC))                     # 03:00 EEST
    await start(hass)
    freezer.move_to(datetime(2026, 10, 25, 0, 30, tzinfo=UTC)); await fire_time(hass)   # 03:30 EEST
    assert len(calls(hass, "light", "turn_on")) == 1
    freezer.move_to(datetime(2026, 10, 25, 1, 30, tzinfo=UTC)); await fire_time(hass)   # 03:30 EET, again
    assert len(calls(hass, "light", "turn_on")) == 1
    freezer.move_to(datetime(2026, 10, 26, 1, 30, tzinfo=UTC)); await fire_time(hass)   # the next day
    assert len(calls(hass, "light", "turn_on")) == 2


async def test_a_message_without_a_title_sends_none(hass, rw):
    await rw.coordinator.async_notify(("notify.phone_entity",), "", "Check the disconnected sensors")
    assert calls(hass, "notify", "send_message") == [{"entity_id": ["notify.phone_entity"],
                                                      "message": "Check the disconnected sensors"}]


async def test_watchdog_tells_through_the_persistent_notification(hass, hass_storage, freezer):
    from custom_components.roomwise.model import Automation
    from custom_components.roomwise.recipes import new_from_recipe

    e = "sensor.bathroom_temp_sensor_temperature"
    a = new_from_recipe("watchdog", None, {"entities": [e]}, "Battery sensors")
    config_storage(hass_storage, Automation(a.id, a.name, enabled=True, recipe=a.recipe))
    freezer.move_to(T0)
    hass.states.async_set(e, "21.5", {"friendly_name": "Bathroom Temp Sensor"})
    await start(hass)
    await set_state(hass, e, "unavailable", {"friendly_name": "Bathroom Temp Sensor"})
    freezer.tick(10 * 60); await fire_time(hass)            # 0.2: it counts as gone after 10 min
    freezer.tick(110 * 60); await fire_time(hass)
    (told,) = calls(hass, "persistent_notification", "create")
    assert told["title"] == "Zigbee sensor stopped reporting"
    assert told["message"].startswith("Bathroom Temp Sensor has been silent since 11 Dec 01:00.")


async def test_page_data_is_built_at_start_and_on_every_change(hass, rw, caplog):
    assert rw.coordinator.data["period_word"].count(" · until ") == 1
    seen = []
    rw.coordinator.async_add_listener(lambda: seen.append(rw.coordinator.data["running_count"]))
    await set_state(hass, "binary_sensor.a", "on")
    assert seen and "building the page" not in caplog.text
    assert rw.coordinator.data["areas"][0]["cards"][0]["id"] == "echo_auto"


async def test_a_stored_automation_that_can_not_run_does_not_stop_the_others(hass, hass_storage, freezer, caplog):
    """A bad form on disk (from before the checks, or a hand edit): set-up still succeeds, the
    others run, and the bad one is a Problem to open."""
    from custom_components.roomwise.recipes import new_from_recipe

    bad = replace(new_from_recipe("staircase", None, {"bottom": "binary_sensor.b", "lights": ["light.b"],
                                                      "off_after_s": "10"}, "Stairs"), enabled=True)
    own = Automation("own", "Own", enabled=True, rows=(
        Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.c", to="on"),)),
        Row("p", "block", block="presence_light", settings={"sensors": 5})))
    config_storage(hass_storage, echo_automation(), bad, own)
    freezer.move_to(T0)
    rt = await start(hass)
    assert rt is not None and rt.coordinator.config.automations.keys() == {"echo_auto", "stairs", "own"}
    await set_state(hass, "binary_sensor.a", "on")
    assert rt.coordinator.runtime.runs["echo_auto"].memory   # the good one still runs
    titles = [p["title"] for p in rt.coordinator.data["problems"]]
    assert "Stairs can’t run as set up — open its Settings" in titles
    assert "Own can’t run as set up — open its Settings" in titles
    cards = {c["id"] for g in rt.coordinator.data["areas"] for c in g["cards"]}
    assert cards == {"echo_auto", "stairs", "own"}


async def test_a_page_save_never_undoes_a_switch_off_that_finished_meanwhile(hass, rw):
    """Final review I2: a save built from the automation as it was before a switch-off (or a
    pause by its old one) keeps the stored on/off."""
    stale = rw.config.automations["echo_auto"]
    await rw.coordinator.async_switch_off("echo_auto", paused_reason="old_on")
    await rw.coordinator.async_put_automation(replace(stale, name="Echo 2"), keep_switch=True)
    a = rw.config.automations["echo_auto"]
    assert (a.name, a.enabled, a.paused_reason) == ("Echo 2", False, "old_on")


async def test_a_save_that_drops_a_row_lets_go_of_what_it_held(hass, rw):
    """Final review I7: the row that held the light and timed its off is gone: its hold, timer
    and memory go too, as a switch-off and on would leave them."""
    await set_state(hass, "binary_sensor.a", "on")
    assert rw.coordinator.holds.holders("light.a") == ("echo_auto",)
    assert rw.coordinator.runtime.runs["echo_auto"].timers
    a = rw.config.automations["echo_auto"]
    rows = (a.rows[0], Row("echo2", "block", block="echo"))
    await rw.coordinator.async_put_automation(replace(a, rows=rows), keep_switch=True)
    run = rw.coordinator.runtime.runs["echo_auto"]
    assert rw.coordinator.holds.holders("light.a") == () and run.timers == {} and "echo" not in run.memory
    assert rw.config.automations["echo_auto"].enabled


async def test_the_page_is_told_at_most_twice_a_second_after_runs(hass, rw, freezer):
    """Final review I1: the page's data is built only when read; runs coming fast reach the page
    together; a change from the page reaches it at once."""
    told = []
    rw.coordinator.async_add_listener(lambda: told.append(1), page=True)
    for state in ("on", "off", "on", "off"):
        await set_state(hass, "binary_sensor.a", state)
    assert told == []
    freezer.tick(1)
    await fire_time(hass)
    assert told == [1]
    await rw.coordinator.async_set_house(replace(rw.config.house, off_after_s=90))
    assert told == [1, 1]


async def test_one_automation_that_can_not_be_drawn_gets_an_error_card(hass, rw, monkeypatch):
    from custom_components.roomwise import view

    real = view._card

    def card(co, a, *args):
        if a.id == "echo_auto":
            raise RuntimeError("boom")
        return real(co, a, *args)

    monkeypatch.setattr(view, "_card", card)
    rw.coordinator._notify()
    (c,) = [c for g in rw.coordinator.data["areas"] for c in g["cards"]]
    assert c["id"] == "echo_auto" and c["foot"] == "Can’t run as set up"
