"""Wall switches end to end: start low at night, as it was by day, steps shared per light,
direction kept through a restart, a switch off counting by hand, and a switch Zigbee2MQTT
hasn't announced heard on its action topic."""

from __future__ import annotations

import asyncio

import pytest

from custom_components.roomwise import runtime_of
from custom_components.roomwise.model import Automation
from custom_components.roomwise.periods import PERIODS
from custom_components.roomwise.recipes import new_from_recipe
from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

from .blocktest import T0, local
from .conftest import calls, config_storage, fire_time, restart_integration, set_state, start
from .test_e2e_motion import _setup_old
from .test_zigbee import FakeLights, discover

TOPIC = {"a": "zigbee2mqtt/Staircase Down Switch/action", "b": "zigbee2mqtt/Staircase Up Switch/action"}
IEEE = "0x00158d0000000022"
STAIRS = "light.staircase_led"
WARDROBE = "light.wardrobe_led"
PRESENCE = "binary_sensor.wardrobe_sensor_presence"
NIGHT, DAY = local(2026, 12, 11, 2, 0), local(2026, 12, 11, 12, 0)


def at_night(freezer) -> None:
    freezer.move_to(NIGHT)


def at_day(freezer) -> None:
    freezer.move_to(DAY)


def _dimmable(hass, entity: str, name: str, state: str = "off", pct: int | None = None) -> None:
    attrs = {"friendly_name": name, "supported_color_modes": ["brightness"]}
    if pct is not None:
        attrs["brightness"] = round(pct * 255 / 100)
    hass.states.async_set(entity, state, attrs)


async def light_on_at(hass, entity: str, pct: int) -> None:
    _dimmable(hass, entity, hass.states.get(entity).name, "on", pct)
    await hass.async_block_till_done()


def set_light_steps(rw, light: str, steps: list[int]) -> None:
    """The light's own steps (`ConfigStore.lights`; the page's save comes later)."""
    rw.config.lights[light] = {"steps": steps}


async def _heard(hass) -> None:
    rw = runtime_of(hass)
    for _ in range(100):
        if rw.coordinator.buttons_heard and set(rw.coordinator._pressed_on) <= rw.coordinator.intake.topics:
            await hass.async_block_till_done()
            return
        await asyncio.sleep(0)
    raise AssertionError("never subscribed")


async def press(hass, payload: str, switch: str = "a") -> None:
    await _heard(hass)
    async_fire_mqtt_message(hass, TOPIC[switch], payload)
    await hass.async_block_till_done()


def _switch(aid: str, device_id: str | None, topic: str, buttons: dict) -> Automation:
    form = {"devices": [{"device_id": device_id, "topic": topic}],
            "buttons": {f"{device_id or topic}|{label}": clicks for label, clicks in buttons.items()}}
    a = new_from_recipe("wall_switch", None, form, aid)
    return Automation(aid, aid, enabled=True, recipe=a.recipe)


STAIRS_BUTTON = {"Bottom right": {"single": {"do": "toggle", "targets": [STAIRS]},
                                  "double": {"do": "step", "light": STAIRS}}}


def _device(hass):
    from homeassistant.helpers import device_registry as dr

    return dr.async_get(hass).async_get_device(identifiers={("mqtt", f"zigbee2mqtt_{IEEE}")})


async def _discovered(hass) -> str:
    for payload in ("single_left", "single_right_down", "double_right_down"):
        discover(hass, payload, name="Staircase Down Switch", ieee=IEEE)
    await hass.async_block_till_done()
    return _device(hass).id


async def _start(hass, hass_storage, freezer, *automations):
    freezer.move_to(T0)
    _dimmable(hass, STAIRS, "Staircase LED")
    _dimmable(hass, WARDROBE, "Wardrobe LED")
    config_storage(hass_storage, *automations)
    rw = await start(hass)
    FakeLights(hass)
    await _heard(hass)
    return rw


@pytest.fixture
async def rw_switch(hass, hass_storage, freezer, mqtt_mock):
    device = await _discovered(hass)
    return await _start(hass, hass_storage, freezer, _switch("stairs_switch", device, TOPIC["a"], STAIRS_BUTTON))


@pytest.fixture
async def rw_two_switches_one_light(hass, hass_storage, freezer, mqtt_mock):
    device = await _discovered(hass)
    return await _start(hass, hass_storage, freezer,
                        _switch("stairs_down", device, TOPIC["a"], STAIRS_BUTTON),
                        _switch("stairs_up", None, TOPIC["b"], STAIRS_BUTTON))   # never announced: by topic


@pytest.fixture
async def rw_switch_and_motion(hass, hass_storage, freezer, mqtt_mock):
    device = await _discovered(hass)
    lights = {p: {"regular": [], "dimmable": [WARDROBE]} for p in PERIODS}
    motion = new_from_recipe("motion_light", None, {"sensors": [PRESENCE], "lights": lights}, "Wardrobe light")
    hass.states.async_set(PRESENCE, "off")
    return await _start(hass, hass_storage, freezer,
                        Automation(motion.id, motion.name, enabled=True, recipe=motion.recipe),
                        _switch("wardrobe_switch", device, TOPIC["a"],
                                {"Top left": {"single": {"do": "toggle", "targets": [WARDROBE]}}}))


# --- the brief's tests ------------------------------------------------------------------------

async def test_start_low_at_night(hass, rw_switch, freezer):
    at_night(freezer); await press(hass, "single_right_down")
    assert calls(hass, "light", "turn_on")[-1] == {"entity_id": ["light.staircase_led"], "brightness_pct": 5}
    await press(hass, "double_right_down")
    assert calls(hass, "light", "turn_on")[-1]["brightness_pct"] == 25        # first double click goes up


async def test_by_day_comes_on_as_it_was(hass, rw_switch, freezer):
    at_day(freezer); await press(hass, "single_right_down")
    assert calls(hass, "homeassistant", "toggle")[-1] == {"entity_id": ["light.staircase_led"]}


async def test_per_light_steps_shared_by_switches(hass, rw_two_switches_one_light, freezer):
    set_light_steps(rw_two_switches_one_light, "light.staircase_led", [10, 60])
    await light_on_at(hass, "light.staircase_led", 10); await press(hass, "double_right_down", switch="b")
    assert calls(hass, "light", "turn_on")[-1]["brightness_pct"] == 60


async def test_direction_survives_restart(hass, hass_storage, rw_switch, freezer):
    await light_on_at(hass, "light.staircase_led", 75)
    await press(hass, "double_right_down")                                       # 75 → 100, now going down
    assert rw_switch.runtime.lights["light.staircase_led"] == {"step": 100, "up": False}
    await restart_integration(hass)
    await press(hass, "double_right_down")
    assert calls(hass, "light", "turn_on")[-1]["brightness_pct"] == 75


async def test_switch_off_counts_by_hand_for_motion_light(hass, rw_switch_and_motion, freezer):
    at_night(freezer)
    await set_state(hass, "binary_sensor.wardrobe_sensor_presence", "on"); freezer.tick(1); await fire_time(hass)
    await press(hass, "single_left")                      # the Roomwise wall switch turns the wardrobe LED off
    await set_state(hass, "binary_sensor.wardrobe_sensor_presence", "off"); await set_state(hass, "binary_sensor.wardrobe_sensor_presence", "on")
    freezer.tick(1); await fire_time(hass)
    assert hass.states.get("light.wardrobe_led").state == "off"                 # motion light left it off
    assert rw_switch_and_motion.coordinator.holds.holders("light.wardrobe_led") == ()


# --- more ------------------------------------------------------------------------------------

async def test_the_light_was_on_before_the_switch_turned_it_off(hass, rw_switch_and_motion, freezer):
    at_night(freezer)
    await set_state(hass, PRESENCE, "on"); freezer.tick(1); await fire_time(hass)
    assert hass.states.get(WARDROBE).state == "on"                               # the motion light did light it


async def test_the_switchs_own_steps(hass, hass_storage, freezer, mqtt_mock):
    device = await _discovered(hass)
    a = _switch("stairs_switch", device, TOPIC["a"], STAIRS_BUTTON)
    a = Automation(a.id, a.name, enabled=True, recipe=type(a.recipe)(
        a.recipe.id, a.recipe.version, {**a.recipe.form, "steps": [20, 70]}))
    await _start(hass, hass_storage, freezer, a)
    await light_on_at(hass, STAIRS, 20); await press(hass, "double_right_down")
    assert calls(hass, "light", "turn_on")[-1]["brightness_pct"] == 70


async def test_imported_steps_are_the_switchs_own(hass, hass_storage, freezer, mqtt_mock):
    device = await _discovered(hass)
    a = _switch("stairs_switch", device, TOPIC["a"], STAIRS_BUTTON)
    await _start(hass, hass_storage, freezer, Automation(a.id, a.name, enabled=True, recipe=a.recipe,
                                                         overrides={"steps": [5, 50, 100]}))
    await light_on_at(hass, STAIRS, 5); await press(hass, "double_right_down")
    assert calls(hass, "light", "turn_on")[-1]["brightness_pct"] == 50


async def test_live_says_what_the_press_did(hass, rw_switch, freezer):
    at_day(freezer); await press(hass, "single_right_down")
    from custom_components.roomwise.blocks.button import Button

    c = rw_switch.coordinator
    a = rw_switch.config.automations["stairs_switch"]
    row = next(r for r in c.rows_of(a) if r.block == "button")
    got = Button.live(row.settings, rw_switch.runtime.runs[a.id].memory[row.id], c.ctx(DAY))
    assert got == {"live": "Last press 12:00", "live_sub": "Bottom right, single → Staircase LED 100 %"}


# --- importing, with the house's helpers ----------------------------------------------------------

async def test_imported_switch_heard_by_topic_and_seed_kept(hass, hass_storage, freezer, tmp_path, mqtt_mock):
    """The fixture's Kitchen Switch: no device known, so its topic routes it; its helper (on)
    seeds the kitchen LED only where no step is remembered yet."""
    freezer.move_to(T0)
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": {}, "holds": {}, "lights": {"light.kitchen_led": {"step": 75, "up": False}},
        "last_seen": None, "clean_stop": True}}
    await _setup_old(hass, tmp_path)
    rw = await start(hass)
    FakeLights(hass)
    kitchen = next(a for a in rw.config.automations.values() if a.name == "Kitchen switch")
    assert rw.runtime.lights["light.kitchen_led"] == {"step": 75, "up": False}     # not overwritten
    assert kitchen.recipe.form["devices"] == [{"device_id": None, "topic": "zigbee2mqtt/Kitchen Switch/action"}]
    await rw.coordinator.async_put_automation(Automation(kitchen.id, kitchen.name, enabled=True, recipe=kitchen.recipe,
                                                         overrides=kitchen.overrides))
    _dimmable(hass, "light.kitchen_led", "Kitchen LED", "on", 100)
    await _heard(hass)
    async_fire_mqtt_message(hass, "zigbee2mqtt/Kitchen Switch/action", "double_left")
    await hass.async_block_till_done()
    assert calls(hass, "light", "turn_on")[-1] == {"entity_id": ["light.kitchen_led"], "brightness_pct": 50}


async def test_a_fresh_seed_goes_in(hass, hass_storage, freezer, tmp_path):
    freezer.move_to(T0)
    await _setup_old(hass, tmp_path)
    rw = await start(hass)
    assert rw.runtime.lights["light.kitchen_led"] == {"step": None, "up": True}
