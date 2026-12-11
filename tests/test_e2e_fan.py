"""The Fan recipe end to end: the bath fan on a humidity rise, the toilet fan clearing the air through a restart.

Made-up entity ids; the bath fan has a humidity sensor, the toilet fan only its light.
"""

from dataclasses import replace

import pytest

from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0
from .conftest import (
    calls, config_storage, fire_time, restart_integration, set_state, start, turn_off_by_hand, turn_on_by_hand,
)

BATH_FAN, HUM, BATH_LED = "fan.bathroom_inside_switch_right", "sensor.bathroom_temp_sensor_humidity", "light.bathroom_led"
TOILET_FAN, TOILET_LED = "fan.toilet_inside_switch_left", "light.toilet_led"
NAMES = {BATH_FAN: "Bathroom fan", BATH_LED: "Bathroom LED", TOILET_FAN: "Toilet fan", TOILET_LED: "Toilet LED"}


def fan(area, form, name):
    return replace(new_from_recipe("fan", area, form, name), enabled=True)


async def _start(hass, hass_storage, freezer, *automations):
    config_storage(hass_storage, *automations)
    freezer.move_to(T0)
    for eid, name in NAMES.items():
        hass.states.async_set(eid, "off", {"friendly_name": name})
    return await start(hass)


@pytest.fixture
async def rw_bath_fan(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer,
                        fan("bathroom", {"fan": BATH_FAN, "humidity": HUM, "light": BATH_LED}, "Bath fan"))


@pytest.fixture
async def rw_toilet_fan(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, fan("toilet", {"fan": TOILET_FAN, "light": TOILET_LED}, "Toilet fan"))


async def set_humidity(hass, value: float) -> None:
    await set_state(hass, HUM, str(value), {"unit_of_measurement": "%", "friendly_name": "Bathroom Temp Sensor"})


async def test_bath_fan_e2e(hass, rw_bath_fan, freezer):
    await set_humidity(hass, 51); freezer.tick(360); await set_humidity(hass, 63)
    assert hass.states.get("fan.bathroom_inside_switch_right").state == "on"
    freezer.tick(1800); await set_humidity(hass, 56)
    assert hass.states.get("fan.bathroom_inside_switch_right").state == "off"
    assert [c["entity_id"] for c in calls(hass, "fan", "turn_on")] == [[BATH_FAN]]


async def test_bath_fan_by_hand_is_not_turned_on_again(hass, rw_bath_fan, freezer):
    await set_humidity(hass, 52)
    await turn_on_by_hand(hass, BATH_FAN)
    freezer.tick(15 * 60); await fire_time(hass)
    assert calls(hass, "fan", "turn_on") == []
    assert hass.states.get(BATH_FAN).state == "off"          # light never on: 15 min from the fan's start


async def test_toilet_fan_e2e_with_restart(hass, rw_toilet_fan, freezer):
    await turn_on_by_hand(hass, "light.toilet_led"); await turn_on_by_hand(hass, "fan.toilet_inside_switch_left")
    freezer.tick(240); await turn_off_by_hand(hass, "light.toilet_led")
    await restart_integration(hass)
    freezer.tick(15 * 60); await fire_time(hass)
    assert hass.states.get("fan.toilet_inside_switch_left").state == "off"


async def test_toilet_fan_waits_while_the_light_is_on(hass, rw_toilet_fan, freezer):
    await turn_on_by_hand(hass, TOILET_LED); await turn_on_by_hand(hass, TOILET_FAN)
    freezer.tick(30 * 60); await fire_time(hass)
    assert hass.states.get(TOILET_FAN).state == "on"
    freezer.tick(30 * 60); await fire_time(hass)
    assert hass.states.get(TOILET_FAN).state == "off"        # at most 60 min
