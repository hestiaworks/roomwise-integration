"""The coordinator: runs, holds, own changes, restart catch-up, saving, notify targets."""

import pytest
from homeassistant.core import Context

from .blocktest import T0, m, s
from .conftest import (
    DAY,
    calls,
    config_storage,
    echo_automation,
    fire_echo_off,
    last_call_context,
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
