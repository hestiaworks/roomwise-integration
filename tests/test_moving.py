"""Moving over: switching a Roomwise automation on turns the old one it replaces off in the
same step, and the two never both act (made-up ids, scrubbed names)."""

from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.core import Context, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from custom_components.roomwise.model import Replaced
from custom_components.roomwise.moving import OldStillOn, async_disable, async_enable
from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0
from .conftest import calls, config_storage, fire_time, reload, set_state, start

OLD = "automation.pantry_light"
LIGHT = "light.pantry_light"
SENSOR = "binary_sensor.pantry_motion"
PANTRY_A = replace(
    new_from_recipe("motion_light", "pantry", {
        "sensors": [SENSOR],
        "lights": {p: {"regular": [LIGHT], "dimmable": []} for p in ("day", "evening", "night")},
    }, "Pantry light"),
    replaces=(Replaced("automation", OLD, "Pantry Light"),),
)
PANTRY = PANTRY_A.id
PROBLEM = "‘Pantry Light’ was turned on again in Home Assistant. Pantry light is paused so the two never run together."


def _house(hass, old_state: str = "on") -> None:
    hass.states.async_set(OLD, old_state, {"friendly_name": "Pantry Light"})
    hass.states.async_set(LIGHT, "off", {"friendly_name": "Pantry Light"})
    hass.states.async_set(SENSOR, "off", {"friendly_name": "Pantry Motion"})


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, PANTRY_A)
    freezer.move_to(T0)
    _house(hass)
    return await start(hass)


@pytest.fixture
def broken_automation_service(hass, rw):
    async def fail(call: ServiceCall) -> None:
        raise HomeAssistantError("automation service failed")

    hass.services.async_register("automation", "turn_off", fail)


def _entries(rw):
    return rw.history.entries(T0 - timedelta(days=1), T0 + timedelta(days=1), PANTRY)


# --- the brief's tests ------------------------------------------------------------------

async def test_enable_refused_while_old_on(hass, rw):
    with pytest.raises(OldStillOn) as e:
        await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=False)
    assert e.value.names == ["Pantry Light"] and not rw.config.automations[PANTRY].enabled


async def test_enable_turns_old_off_in_same_step(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    assert hass.states.get("automation.pantry_light").state == "off" and rw.config.automations[PANTRY].enabled


async def test_old_off_fails_new_stays_off(hass, rw, broken_automation_service):
    with pytest.raises(HomeAssistantError):
        await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    assert not rw.config.automations[PANTRY].enabled


async def test_old_turned_back_on_pauses_new(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    hass.states.async_set("automation.pantry_light", "on"); await hass.async_block_till_done()
    a = rw.config.automations[PANTRY]
    assert not a.enabled and a.paused_reason == "old_on"


async def test_disable_can_turn_old_back_on(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await async_disable(hass, rw.coordinator, PANTRY, turn_old_on=True)
    assert hass.states.get("automation.pantry_light").state == "on"


async def test_disable_releases_holds_and_turns_nothing_off(hass, rw, freezer):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await set_state(hass, "binary_sensor.pantry_motion", "on"); freezer.tick(1); await fire_time(hass)
    assert rw.coordinator.holds.holders("light.pantry_light") == (PANTRY,)
    await async_disable(hass, rw.coordinator, PANTRY, turn_old_on=False)
    assert hass.states.get("light.pantry_light").state == "on" and calls(hass, "light", "turn_off") == []
    assert rw.coordinator.holds.holders("light.pantry_light") == () and rw.runtime.runs[PANTRY].timers == {}


# --- switching on -----------------------------------------------------------------------

async def test_enable_with_old_already_off_calls_nothing(hass, hass_storage, freezer):
    config_storage(hass_storage, PANTRY_A)
    freezer.move_to(T0)
    _house(hass, old_state="off")
    rw = await start(hass)
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=False)
    assert rw.config.automations[PANTRY].enabled and calls(hass, "automation", "turn_off") == []


async def test_enable_with_old_gone_from_ha_goes_ahead(hass, rw):
    hass.states.async_remove(OLD); await hass.async_block_till_done()
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=False)
    assert rw.config.automations[PANTRY].enabled


async def test_enable_is_saved_and_clears_a_pause(hass, hass_storage, rw):
    await rw.coordinator.async_put_automation(replace(rw.config.automations[PANTRY], paused_reason="old_on"))
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    stored = hass_storage["roomwise"]["data"]["automations"][PANTRY]
    assert stored["enabled"] is True and stored["paused_reason"] is None
    assert calls(hass, "automation", "turn_off") == [{"entity_id": [OLD]}]


async def test_old_that_does_not_go_off_leaves_new_off(hass, rw):
    async def ignore(call: ServiceCall) -> None:
        pass                                                         # says yes, stays on

    hass.services.async_register("automation", "turn_off", ignore)
    with pytest.raises(HomeAssistantError, match="Pantry Light"):
        await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    assert not rw.config.automations[PANTRY].enabled


async def test_a_kind_not_built_yet_is_refused(hass, rw):
    a = replace(rw.config.automations[PANTRY], replaces=(Replaced("something_else", "x1", "Something · Pantry"),))
    await rw.coordinator.async_put_automation(a)
    with pytest.raises(HomeAssistantError):
        await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    assert not rw.config.automations[PANTRY].enabled


async def test_enable_unknown_automation_raises(hass, rw):
    with pytest.raises(HomeAssistantError):
        await async_enable(hass, rw.coordinator, "nope", turn_old_off=True)


async def test_enabled_automation_starts_acting(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await set_state(hass, SENSOR, "on")
    assert hass.states.get(LIGHT).state == "on"


# --- the old one turned on again --------------------------------------------------------

async def test_old_on_again_logs_a_key_line_and_lets_go(hass, rw, freezer):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await set_state(hass, SENSOR, "on"); freezer.tick(1); await fire_time(hass)
    await set_state(hass, OLD, "on", context=Context(user_id="someone"))
    assert rw.coordinator.holds.holders(LIGHT) == () and rw.runtime.runs[PANTRY].timers == {}
    assert hass.states.get(LIGHT).state == "on" and calls(hass, "light", "turn_off") == []
    (line,) = [e for e in _entries(rw) if e.what == "Pantry light paused"]
    assert line.key and line.sentence == PROBLEM


async def test_paused_automation_no_longer_acts(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await set_state(hass, OLD, "on")
    await set_state(hass, SENSOR, "on")
    assert hass.states.get(LIGHT).state == "off"


async def test_old_on_while_new_off_changes_nothing(hass, rw):
    await set_state(hass, OLD, "off")
    await set_state(hass, OLD, "on")
    a = rw.config.automations[PANTRY]
    assert not a.enabled and a.paused_reason is None and not [e for e in _entries(rw) if e.what == "Pantry light paused"]


async def test_disable_turning_old_on_is_not_a_pause(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await async_disable(hass, rw.coordinator, PANTRY, turn_old_on=True)
    await hass.async_block_till_done()
    a = rw.config.automations[PANTRY]
    assert not a.enabled and a.paused_reason is None


async def test_disable_leaves_old_off_unless_asked(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await async_disable(hass, rw.coordinator, PANTRY, turn_old_on=False)
    assert hass.states.get(OLD).state == "off" and calls(hass, "automation", "turn_on") == []
    assert not rw.config.automations[PANTRY].enabled


async def test_old_found_on_at_start_pauses_new(hass, hass_storage, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    await hass.config_entries.async_unload(rw.entry.entry_id); await hass.async_block_till_done()
    await set_state(hass, OLD, "on")                                     # while Roomwise was not running
    assert await hass.config_entries.async_setup(rw.entry.entry_id); await hass.async_block_till_done()
    a = hass_storage["roomwise"]["data"]["automations"][PANTRY]
    assert a["enabled"] is False and a["paused_reason"] == "old_on"


async def test_watch_ends_with_the_entry(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    old_rw = rw
    await hass.config_entries.async_unload(rw.entry.entry_id); await hass.async_block_till_done()
    await set_state(hass, OLD, "on")
    assert old_rw.config.automations[PANTRY].enabled                     # nobody listening any more


async def test_reload_keeps_watching(hass, rw):
    await async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True)
    rw = await reload(hass)
    await set_state(hass, OLD, "on")
    assert rw.config.automations[PANTRY].paused_reason == "old_on"


async def test_a_switch_off_waits_for_a_switch_on_in_flight(hass, rw):
    """Final review I2 (Task 14's carry): one switch-on or switch-off of an automation at a time, so
    a switch-off can't land in the middle of a switch-on turning the old one off."""
    import asyncio

    gate = asyncio.Event()
    seen: list[str] = []

    async def slow_turn_off(call: ServiceCall) -> None:
        seen.append("old off")
        await gate.wait()
        hass.states.async_set(OLD, "off", {"friendly_name": "Pantry Light"})

    hass.services.async_register("automation", "turn_off", slow_turn_off)
    async def settle() -> None:  # the clock is frozen: let the tasks run as far as they can
        for _ in range(20):
            await asyncio.sleep(0)

    on = hass.async_create_task(async_enable(hass, rw.coordinator, PANTRY, turn_old_off=True))
    await settle()
    off = hass.async_create_task(async_disable(hass, rw.coordinator, PANTRY, turn_old_on=False))
    await settle()
    assert seen == ["old off"] and not off.done()
    gate.set()
    await on
    await off
    assert not rw.config.automations[PANTRY].enabled   # the switch-off came last, as it was asked
