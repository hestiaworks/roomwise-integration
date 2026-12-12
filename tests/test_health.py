"""The health sensor `binary_sensor.roomwise_problems`: on while anything is on the Problems list."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise import runtime_of
from custom_components.roomwise.model import Automation, Replaced
from custom_components.roomwise.periods import PERIODS
from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0
from .conftest import config_storage, echo_automation, fire_time, set_state, start
from .test_recipe_book import write

pytestmark = pytest.mark.usefixtures("echo_block")

HEALTH = "binary_sensor.roomwise_problems"


def hall_light() -> Automation:
    lights = {p: {"regular": [], "dimmable": ["light.a"]} for p in PERIODS}
    a = new_from_recipe("motion_light", None, {"sensors": ["binary_sensor.hall_motion"], "lights": lights}, "Hall light")
    return Automation("hall_light", "Hall light", enabled=True, recipe=a.recipe)


async def stick(hass, freezer, sensor: str, minutes: int) -> None:
    """The sensor comes on and never reports again."""
    await set_state(hass, sensor, "on")
    for _ in range(minutes):
        freezer.tick(60); await fire_time(hass)


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    """The Echo, its sensor there."""
    config_storage(hass_storage, echo_automation())
    freezer.move_to(T0)
    hass.states.async_set("binary_sensor.a", "off")
    return await start(hass)


@pytest.fixture
async def rw_hall_motion(hass, hass_storage, freezer):
    config_storage(hass_storage, hall_light())
    freezer.move_to(T0)
    hass.states.async_set("binary_sensor.hall_motion", "off")
    return await start(hass)


async def test_off_with_no_problems(hass, rw):
    st = hass.states.get(HEALTH)
    assert st.state == "off" and st.attributes["count"] == 0 and st.attributes["automations"] == []
    entry = er.async_get(hass).async_get(HEALTH)
    assert entry.unique_id == "roomwise_problems" and st.attributes["device_class"] == "problem"


async def test_on_with_attributes(hass, rw_hall_motion, freezer):
    await stick(hass, freezer, "binary_sensor.hall_motion", minutes=25)
    st = hass.states.get(HEALTH)
    assert st.state == "on" and st.attributes["automations"] == ["Hall light"] and st.attributes["count"] == 1
    assert st.attributes["since"] == T0.isoformat()


async def test_it_sits_under_the_roomwise_device(hass, rw):
    from homeassistant.helpers import device_registry as dr

    entry = er.async_get(hass).async_get(HEALTH)
    assert dr.async_get(hass).async_get(entry.device_id).name == "Roomwise"


# --- every kind of problem turns it on ---------------------------------------------------------------

@pytest.fixture
async def rw_variants(hass, hass_storage, freezer):
    switch = new_from_recipe("wall_switch", None, {"devices": [{"device_id": None, "topic": "zigbee2mqtt/Made Up Switch/action"}],
                                                   "buttons": {}}, "Made up switch")
    config_storage(hass_storage, echo_automation(), hall_light(),
                   Automation("old_one", "Kitchen light", enabled=False, rows=echo_automation().rows,
                              replaces=(Replaced("automation", "automation.kitchen_light", "Kitchen Light"),)))
    freezer.move_to(T0)
    for eid in ("automation.kitchen_light", "binary_sensor.a", "binary_sensor.hall_motion"):
        hass.states.async_set(eid, "off")
    rt = await start(hass)
    rt.switch = Automation("made_up_switch", "Made up switch", enabled=True, recipe=switch.recipe)
    return rt


async def _settled(hass) -> None:
    runtime_of(hass).coordinator.notify()
    await hass.async_block_till_done()


@asynccontextmanager
async def broken_recipe_file(hass, rt):
    co = rt.coordinator
    write(co.book.path("motion_light"), "recipe: motion_light\ninputs: [oops")
    await co.async_check_recipes(); await _settled(hass)
    yield


@asynccontextmanager
async def pause_all(hass, rt):
    await rt.coordinator.async_set_engine(replace(rt.coordinator.engine_settings, paused=True)); await _settled(hass)
    yield


@asynccontextmanager
async def old_turned_on_again(hass, rt):
    await set_state(hass, "automation.kitchen_light", "on")
    a = rt.config.automations["old_one"]
    rt.config.automations["old_one"] = replace(a, paused_reason="old_on")
    await _settled(hass)
    yield


@asynccontextmanager
async def mqtt_down(hass, rt):
    await rt.coordinator.async_put_automation(rt.switch)
    rt.coordinator.buttons_heard = False
    await _settled(hass)
    yield


@asynccontextmanager
async def failed_light_call(hass, rt):
    rt.coordinator.failed["light.a"] = (T0, "Couldn't turn Light A on")
    await _settled(hass)
    yield


async def test_each_kind_turns_it_on(hass, rw_variants):
    assert hass.states.get(HEALTH).state == "off"
    for make in (broken_recipe_file, pause_all, old_turned_on_again, mqtt_down, failed_light_call):
        async with make(hass, rw_variants):
            assert hass.states.get(HEALTH).state == "on", make.__name__


async def test_off_again_when_the_problem_goes(hass, rw):
    co = rw.coordinator
    co.failed["light.a"] = (T0, "Couldn't turn Light A on"); co.notify(); await hass.async_block_till_done()
    st = hass.states.get(HEALTH)
    assert st.state == "on" and st.attributes["automations"] == ["Roomwise"]
    co.failed.clear(); co.notify(); await hass.async_block_till_done()
    assert hass.states.get(HEALTH).state == "off"


async def test_house_problems_since_when_the_list_became_non_empty(hass, rw, freezer):
    freezer.tick(timedelta(minutes=3))
    await rw.coordinator.async_set_engine(replace(rw.coordinator.engine_settings, paused=True))
    await hass.async_block_till_done()
    st = hass.states.get(HEALTH)
    assert st.attributes["since"] == (T0 + timedelta(minutes=3)).isoformat() and st.attributes["automations"] == ["Roomwise"]
