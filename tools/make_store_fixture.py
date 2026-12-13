"""Write `tests/fixtures/store_<release>/`: Roomwise's three stores as a release leaves them mid-evening.

Run once at each release, from the repository root, with the test environment's Python:

    python tools/make_store_fixture.py --release 0_1    # at 0.1 (`15e48a7`); 0.2's code can't run it
    python tools/make_store_fixture.py --release 0_2    # at 0.2.0
    python tools/make_store_fixture.py --release 0_3    # at 0.3.0 (needs `tests/fixtures/store_0_2`)

It runs itself as one pytest-homeassistant test: 0.1's own Roomwise is set up on a made-up house
(every id here is made up), driven through an evening with real states and the frozen clock, and
stopped as Home Assistant stops it. What its `ConfigStore`, `RuntimeStore` and `HistoryStore`
wrote is copied out exactly as Home Assistant's `Store` keeps it (`version`, `minor_version`,
`key`, `data`).

The house: one automation from each of the ten recipes — the staircase (with its bottom distance),
the kitchen's motion light, the bathroom fan (with humidity), the hall wall switch (a step light),
the bedroom's gentle curtains (on, holding the old gentle cover's entity id), the washer
(`sensor.washer_cycle`), the boiler's recovery (mid power cycle, attempt 1, plug off), a watchdog,
an after-start add-on restart and the tariff sync — plus a landing copy of a staircase made with
"Edit steps" (its when-row carries `settings.within_m`).

Left in the runtime: the staircase's timed kitchen-off pending, the kitchen light held by the
staircase and then the motion light, the hall light's step, and a passage on the stairs in flight.
History: the evening's Activity (25 entries) and 5 trips (up, down, one end, up, down).

0.2 (`--release 0_2`): that 0.1 house, upgraded (0.2 started a minute after 0.1 stopped, the
recipes in use copied to My recipes), and then, all through 0.2's own code:
- My recipes' Motion light gets a setting added in an editor ("Only while this is on", with a step
  that uses it); the kitchen's motion light leaves it empty;
- the electricity tariff is set (two zones, Night and Day; the washer's meter follows them) and
  switched on, which turns the 0.1 Tariff automation (it drove that meter) off;
- Settings › Roomwise: catch up 45 min, sensors gone after 5 min, Activity kept 21 days, notify
  "Home Assistant" and a phone;
- Appliance Cycle's dryer (a stand-in entry, mid-cycle) is imported and switched on: Roomwise takes
  its cycle sensor's entity id over (a takeover record) and runs the cycle itself from there.

0.3 (`--release 0_3`): the 0.2 fixture, upgraded by 0.3's own code (the staircase moves to version 3,
the tariff's zones get ids), and then:
- the staircase lights the Day too, the handrail at its own level in the evening;
- My blocks has `light_for_a_while`, copied from the Library, and a Hall recipe uses it;
- two automations use `cycle_states`: one is `running` with its `for:` hold armed (the power has
  just dropped, `held` set), one is `finished` with its `after:` timer pending;
- `blocks_cache` is filled by the above. The made-up house, its clock and every id are fixed, so two
  runs write the same bytes (checked by running it twice and diffing).
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import EVENT_HOMEASSISTANT_STOP

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from custom_components.roomwise import runtime_of  # noqa: E402
from custom_components.roomwise.blocks.steps import LightMemory  # noqa: E402
from custom_components.roomwise.house import HouseSettings  # noqa: E402
from custom_components.roomwise.model import Automation, Replaced  # noqa: E402
from custom_components.roomwise.recipes import edit_steps, new_from_recipe  # noqa: E402
from custom_components.roomwise.store import CONFIG_KEY, HISTORY_KEY, RUNTIME_KEY, ConfigStore  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
TZ = ZoneInfo("Europe/Kyiv")
EVENING = datetime(2026, 12, 11, 19, 0, tzinfo=TZ)

BOTTOM, TOP = "binary_sensor.fixture_stairs_bottom", "binary_sensor.fixture_stairs_top"
BOTTOM_M = "sensor.fixture_stairs_bottom_distance"
STAIRS = ["light.fixture_stairs_led", "light.fixture_handrail_led"]
KITCHEN, KITCHEN_MOTION = "light.fixture_kitchen_led", "binary_sensor.fixture_kitchen_motion"
BATH_FAN, BATH_HUMIDITY, BATH_LED = "fan.fixture_bath_fan", "sensor.fixture_bath_humidity", "light.fixture_bath_led"
HALL_LED, HALL_SWITCH = "light.fixture_hall_led", "fixture_hall_switch_device"
CURTAINS = "cover.fixture_bedroom_curtains"
GENTLE_ENTRY = "01JFIXTUREGENTLE000000001"
WASHER = "sensor.washer_cycle"
PLUG, POWER, VOLTAGE = "switch.fixture_boiler_plug", "sensor.fixture_boiler_power", "sensor.fixture_boiler_voltage"
LANDING_BOTTOM, LANDING_TOP = "binary_sensor.fixture_landing_bottom", "binary_sensor.fixture_landing_top"
LANDING_M, LANDING_LED = "sensor.fixture_landing_bottom_distance", "light.fixture_landing_led"
WATCHED = "sensor.fixture_attic_temperature"
ADDON = "abcd1234_zigbee2mqtt"
NAMES = {
    STAIRS[0]: "Fixture Stairs LED", STAIRS[1]: "Fixture Handrail LED", KITCHEN: "Fixture Kitchen LED",
    BATH_LED: "Fixture Bath LED", HALL_LED: "Fixture Hall LED", LANDING_LED: "Fixture Landing LED",
}


def _on(a: Automation, id_: str, **kw) -> Automation:
    return replace(a, id=id_, enabled=True, **kw)


def automations() -> list[Automation]:
    stairs_form = {"bottom": BOTTOM, "top": TOP, "bottom_distance": BOTTOM_M, "lights": STAIRS,
                   "down_lights": [KITCHEN]}
    kitchen = {p: {"regular": [], "dimmable": [KITCHEN]} for p in ("day", "evening", "night")}
    landing = new_from_recipe("staircase", "landing", {
        "bottom": LANDING_BOTTOM, "top": LANDING_TOP, "bottom_distance": LANDING_M, "max_m": 2.2,
        "lights": [LANDING_LED]}, "Landing lights")
    return [
        _on(new_from_recipe("staircase", "stairs", stairs_form, "Staircase lights"), "fixture_stairs"),
        _on(new_from_recipe("motion_light", "kitchen", {"sensors": [KITCHEN_MOTION], "lights": kitchen},
                            "Kitchen motion"), "fixture_kitchen_motion"),
        _on(new_from_recipe("fan", "bathroom", {"fan": BATH_FAN, "humidity": BATH_HUMIDITY, "light": BATH_LED},
                            "Bath fan"), "fixture_bath_fan"),
        _on(new_from_recipe("wall_switch", "hall", {
            "devices": [{"device_id": HALL_SWITCH, "topic": "zigbee2mqtt/Fixture Hall Switch/action"}],
            "buttons": {f"{HALL_SWITCH}|Left": {"single": {"do": "toggle", "targets": [HALL_LED]},
                                                "double": {"do": "step", "light": HALL_LED}}},
        }, "Hall switch"), "fixture_hall_switch"),
        _on(new_from_recipe("gentle_curtains", "bedroom", {"covers": [{"entity": CURTAINS, "variant": "gentle"}]},
                            "Gentle curtains"), "fixture_curtains",
            replaces=(Replaced("gentle_cover", GENTLE_ENTRY, "Gentle Cover · Bedroom"),)),
        _on(new_from_recipe("appliance", "utility", {"cycle_sensor": WASHER, "appliance_name": "Washing machine",
                                                     "notify_targets": ["notify.fixture_phone"]},
                            "Washer finished"), "fixture_washer"),
        _on(new_from_recipe("recovery", None, {"device_name": "Boiler", "plug_switch": PLUG, "power_sensor": POWER,
                                               "voltage_sensor": VOLTAGE, "protection_power": 5, "confirm_min": 5, "auto_recovery": True,
                                               "notify_targets": ["notify.fixture_phone"]},
                            "Boiler recovery"), "fixture_boiler_recovery"),
        _on(new_from_recipe("watchdog", None, {"entities": [WATCHED]}, "Attic sensor"), "fixture_watchdog"),
        _on(new_from_recipe("ha_start", None, {"wait_min": 5, "action": {"kind": "addon_restart",
                                                                         "params": {"addon": ADDON}}},
                            "Restart Zigbee2MQTT after power loss"), "fixture_ha_start"),
        _on(new_from_recipe("tariff", None, {"source": "binary_sensor.fixture_night_tariff",
                                             "selects": ["select.fixture_washer_tariff"]}, "Tariff"), "fixture_tariff"),
        replace(edit_steps(landing, HouseSettings()), id="fixture_landing_copy"),
    ]


async def test_make_fixture_0_1(hass, hass_storage, freezer, enable_custom_integrations):
    from tests.conftest import fire_time, mock_services, set_state, start

    autos = automations()
    config = ConfigStore(hass)
    await config.async_load()
    config.automations = {a.id: a for a in autos}
    # the id 0.1 gives this gentle cover, and the old gentle_cover's id it took over
    config.cover_ids = {"fixture_curtains": {"own": "cover.bedroom_curtains_gentle", "old": "cover.bedroom_sunrise"}}
    await config.async_save()
    freezer.move_to(EVENING - timedelta(minutes=30))
    mock_services(hass)

    async def switch(call):
        hass.states.async_set(PLUG, "on" if call.service == "turn_on" else "off", context=call.context)

    for service in ("turn_on", "turn_off"):
        hass.services.async_register("switch", service, switch)
    for eid, name in NAMES.items():
        hass.states.async_set(eid, "off", {"friendly_name": name, "supported_color_modes": ["brightness"]})
    for eid, st in ((BOTTOM, "off"), (TOP, "off"), (BOTTOM_M, "3.5"), (KITCHEN_MOTION, "off"),
                    (BATH_FAN, "off"), (BATH_HUMIDITY, "55"), (CURTAINS, "closed"), (WASHER, "idle"),
                    (PLUG, "on"), (POWER, "80"), (VOLTAGE, "230"), (WATCHED, "12.5"),
                    ("binary_sensor.fixture_night_tariff", "off"), ("select.fixture_washer_tariff", "Day")):
        hass.states.async_set(eid, st)
    rw = await start(hass, import_old=False)

    async def bottom(metres: float) -> None:
        await set_state(hass, BOTTOM_M, str(metres), {"unit_of_measurement": "m"})
        await set_state(hass, BOTTOM, "off")
        await set_state(hass, BOTTOM, "on")

    async def top() -> None:
        await set_state(hass, TOP, "off")
        await set_state(hass, TOP, "on")

    async def settle(seconds: float) -> None:
        freezer.tick(seconds)
        await fire_time(hass)

    # Four trips earlier in the evening: up, down, a walk past at the bottom, up.
    freezer.move_to(EVENING)
    await bottom(2.3); freezer.tick(3); await top(); await settle(400)
    await top(); freezer.tick(5.5); await bottom(2.4); await settle(400)
    await bottom(1.9); await settle(400)
    await bottom(2.1); freezer.tick(4); await top(); await settle(400)

    # The boiler sticks: its power drops; the 5 min confirm runs out at the very end.
    stuck = datetime.now(TZ)
    await set_state(hass, POWER, "1")

    # The washer runs and finishes; the bath fan comes on by hand.
    await set_state(hass, WASHER, "running"); await settle(60)
    await set_state(hass, WASHER, "finished"); await settle(60)
    await set_state(hass, BATH_FAN, "on", {"friendly_name": "Fixture Bath Fan"}); await settle(30)
    freezer.move_to(stuck + timedelta(seconds=270))

    # Going down: the staircase lights the kitchen for 3 min (a timed off pending) and holds it;
    # then the kitchen's motion light sees someone and holds it too.
    await top(); freezer.tick(5.5); await bottom(2.4); await settle(1)
    await set_state(hass, KITCHEN_MOTION, "on"); await settle(1)
    # The boiler's confirm: the plug goes off (attempt 1, mid power cycle).
    freezer.move_to(stuck + timedelta(minutes=5, seconds=1))
    await fire_time(hass)
    assert hass.states.get(PLUG).state == "off"
    # A new passage starts at the top and is still in flight when Home Assistant stops.
    await top()
    await hass.async_block_till_done()

    # The hall light's step, as a double press leaves it.
    LightMemory.put(rw.runtime.lights, HALL_LED, 40, True)
    rw.runtime.save_soon()

    now = datetime.now(TZ)

    # Home Assistant stops (for the upgrade): Roomwise saves its runtime and history as it goes.
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(rw.entry.entry_id)
    await hass.async_block_till_done()

    write("0_1", hass_storage)
    report(hass_storage, now)


def write(release: str, hass_storage) -> None:
    out = FIXTURES / f"store_{release}"
    out.mkdir(parents=True, exist_ok=True)
    for key in (CONFIG_KEY, RUNTIME_KEY, HISTORY_KEY):
        (out / f"{key}.json").write_text(json.dumps(hass_storage[key], ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")


# --- 0.2 ------------------------------------------------------------------------------------------

DRYER_ENTRY = "01JAPPLIANCE0000000000000"
WASHER_METER = "select.fixture_washer_tariff"
DRYER_POWER, DRYER_ENERGY = "sensor.fixture_dryer_power", "sensor.fixture_dryer_energy"
DRYER_OPTIONS = {"power_sensor": DRYER_POWER, "energy_sensor": DRYER_ENERGY, "start_power": 10, "start_duration": 2,
                 "idle_power": 5, "finish_duration": 3, "finished_timeout": 60, "rearm_lockout": 5}
ONLY_WHEN_INPUT = """  only_when:        {type: entity, label: Only while this is on, optional: true, section: seen,
                     help: "Empty: always."}
"""
ONLY_WHEN_STEP = """  - {id: motion.only_when, if: {state: $only_when, is: "on"}, only_if: $only_when}
"""


def _with_only_when(text: str) -> str:
    """My Motion light as someone edits it in an editor: a new setting, and a step that uses it."""
    text = text.replace("steps:\n", ONLY_WHEN_INPUT + "steps:\n", 1)
    at = text.index("  # timings and brightness")
    return text[:at] + ONLY_WHEN_STEP + text[at:]


async def test_make_fixture_0_2(hass, hass_storage, freezer, enable_custom_integrations, tmp_path):
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry, MockModule, MockPlatform, mock_config_flow, mock_integration, mock_platform)

    from custom_components.roomwise.electricity import async_enable_tariff
    from custom_components.roomwise.house import EngineSettings
    from custom_components.roomwise.moving import async_enable
    from custom_components.roomwise.tariff_zones import Tariff, Zone
    from tests.conftest import fire_time, mock_services, start
    from tests.test_appliance_cycle_import import OLD_STATES, OldCycle, _Flow
    from tests.test_upgrade import load_fixture, saved_at

    hass.config.config_dir = str(tmp_path)  # My recipes are written under it
    load_fixture(hass_storage, "0_1")
    back = saved_at("0_1") + timedelta(minutes=1)  # Home Assistant back a minute later, now with 0.2
    freezer.move_to(back)
    # the house as 0.1 left it: someone in the kitchen, its light on, the boiler's plug off mid power cycle
    for eid, name in NAMES.items():
        hass.states.async_set(eid, "on" if eid == KITCHEN else "off",
                              {"friendly_name": name, "supported_color_modes": ["brightness"]})
    for eid, st in ((BOTTOM, "off"), (TOP, "on"), (BOTTOM_M, "2.4"), (KITCHEN_MOTION, "on"), (BATH_FAN, "on"),
                    (BATH_HUMIDITY, "55"), (CURTAINS, "closed"), (WASHER, "finished"), (PLUG, "off"), (POWER, "0"),
                    (VOLTAGE, "230"), (WATCHED, "12.5"), ("binary_sensor.fixture_night_tariff", "off")):
        hass.states.async_set(eid, st)

    # Appliance Cycle (a stand-in: its sensor shows what OLD_STATES says) with the dryer mid-cycle
    async def setup_entry(hass, entry):
        await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
        return True

    async def setup_sensor(hass, entry, add):
        add([OldCycle(entry)])

    mock_integration(hass, MockModule("appliance_cycle", async_setup_entry=setup_entry))
    mock_platform(hass, "appliance_cycle.config_flow")
    mock_platform(hass, "appliance_cycle.sensor", MockPlatform(async_setup_entry=setup_sensor))
    OLD_STATES.clear()
    OLD_STATES[DRYER_ENTRY] = ("running", {"started_at": (back - timedelta(minutes=38)).isoformat(),
                                           "finished_at": None, "energy_kwh": 0.61, "cost": 2.64})
    hass.states.async_set(DRYER_POWER, "1840", {"unit_of_measurement": "W"})
    hass.states.async_set(DRYER_ENERGY, "31.25", {"unit_of_measurement": "kWh"})
    with mock_config_flow("appliance_cycle", _Flow):
        entry = MockConfigEntry(domain="appliance_cycle", entry_id=DRYER_ENTRY, title="Fixture dryer",
                                options=DRYER_OPTIONS)
        entry.add_to_hass(hass)
        er.async_get(hass).async_get_or_create("sensor", "appliance_cycle", DRYER_ENTRY,
                                               suggested_object_id="fixture_dryer_cycle", config_entry=entry)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        mock_services(hass)

        async def switch(call):
            hass.states.async_set(PLUG, "on" if call.service == "turn_on" else "off", context=call.context)

        for service in ("turn_on", "turn_off"):
            hass.services.async_register("switch", service, switch)
        rw = await start(hass)  # the upgrade: recipes in use copied to My recipes; the dryer imported, off
        co = rw.coordinator
        assert rw.config.recipes_added and "fixture_dryer" in rw.config.automations

        # My Motion light, edited in an editor: a new setting the kitchen leaves empty
        problems, _changed = await co.async_save_recipe("motion_light", _with_only_when(co.book.texts["motion_light"]))
        assert problems == [], problems
        assert "only_when" in rw.config.automations["fixture_kitchen_motion"].recipe.form

        # the electricity tariff: two zones, the washer's meter following them, switched on (the 0.1
        # Tariff automation drives that meter, so it goes off)
        hass.states.async_set(WASHER_METER, "day", {"friendly_name": "Fixture Washer Tariff", "options": ["day", "night"]})
        night = Zone("Night", 4.32, every_day=(("23:00", "07:00"),))
        assert await co.electricity.async_save(Tariff(zones=(night, Zone("Day", 7.20, rest=True)),
                                                      meters=(WASHER_METER,))) == []
        await async_enable_tariff(hass, co, turn_old_off=True)
        assert rw.config.tariff.enabled and not rw.config.automations["fixture_tariff"].enabled

        # Settings › Roomwise
        await co.async_set_engine(EngineSettings(catch_up_min=45, gone_after_min=5, keep_days=21,
                                                 notify_targets=("persistent", "notify.fixture_phone")))

        # the dryer switched on: Appliance Cycle's entry off, its sensor's id taken over, the cycle picked up
        await async_enable(hass, co, "fixture_dryer", turn_old_off=True)
        await hass.async_block_till_done()
        assert rw.config.taken_ids["fixture_dryer"]["cycle"]
        assert hass.states.get("sensor.fixture_dryer_cycle").state == "running"
        freezer.tick(20)
        await fire_time(hass)
        now = datetime.now(TZ)

        hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
        await hass.async_block_till_done()
        assert await hass.config_entries.async_unload(rw.entry.entry_id)
        await hass.async_block_till_done()

    write("0_2", hass_storage)
    report(hass_storage, now)
    config = hass_storage[CONFIG_KEY]["data"]
    print("taken_ids:", config["taken_ids"])
    print("tariff:", [z["name"] for z in config["tariff"]["zones"]], "on" if config["tariff"]["enabled"] else "off")
    print("engine:", config["engine"])


# --- 0.3 ------------------------------------------------------------------------------------------

HALL_USES_LFAW = """\
recipe: fixture_hall_light
name: Fixture hall light
version: 1
inputs:
  sensor: {type: sensor, label: Sensor}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: hall.lit, block: light_for_a_while, with: {lights: $lights, for_s: 90}}
"""
MACHINE_RECIPE = """\
recipe: fixture_cycle
name: Fixture cycle
version: 1
inputs:
  power: {type: sensor, label: Power}
steps:
  - {id: cycle.states, block: cycle_states, with: {power: $power}}
"""
HALL_SENSOR, HALL_LIGHT = "binary_sensor.fixture_hall_motion", "light.fixture_hall_lamp"
RUNNING_POWER, FINISHED_POWER = "sensor.fixture_cycle_running_power", "sensor.fixture_cycle_finished_power"


async def test_make_fixture_0_3(hass, hass_storage, freezer, enable_custom_integrations, tmp_path):
    from tests.conftest import fire_time, mock_services, set_state, start
    from tests.test_upgrade import load_fixture, saved_at

    hass.config.config_dir = str(tmp_path)  # My recipes and My blocks are written under it
    load_fixture(hass_storage, "0_2")
    back = saved_at("0_2") + timedelta(minutes=1)  # Home Assistant back a minute later, now with 0.3
    freezer.move_to(back)
    for eid, name in NAMES.items():
        hass.states.async_set(eid, "on" if eid == KITCHEN else "off",
                              {"friendly_name": name, "supported_color_modes": ["brightness"]})
    for eid, st in ((BOTTOM, "off"), (TOP, "on"), (BOTTOM_M, "2.4"), (KITCHEN_MOTION, "on"), (BATH_FAN, "on"),
                    (BATH_HUMIDITY, "55"), (CURTAINS, "closed"), (WASHER, "finished"), (PLUG, "off"), (POWER, "0"),
                    (VOLTAGE, "230"), (WATCHED, "12.5"), ("binary_sensor.fixture_night_tariff", "off"),
                    (HALL_SENSOR, "off"), (RUNNING_POWER, "0"), (FINISHED_POWER, "0")):
        hass.states.async_set(eid, st)
    hass.states.async_set(HALL_LIGHT, "off", {"friendly_name": "Fixture Hall Lamp"})
    mock_services(hass)

    async def switch(call):
        hass.states.async_set(PLUG, "on" if call.service == "turn_on" else "off", context=call.context)

    for service in ("turn_on", "turn_off"):
        hass.services.async_register("switch", service, switch)
    rw = await start(hass)  # 0.3 reads the 0.2 stores: the zones numbered, the staircase's update offered
    co = rw.coordinator
    assert [z.id for z in rw.config.tariff.zones] == ["z1", "z2"] and "staircase" in co.book.updates()
    # "Take it" on the Library's Staircase: version 3, its `upgrade:` carries the evening and night levels over
    problems, _changed = await co.async_save_recipe("staircase", co.book.update_text("staircase"))
    assert problems == [], problems
    await co.book.async_take_update_done("staircase")
    stairs = rw.config.automations["fixture_stairs"]
    assert stairs.recipe.version == 3

    # the staircase lights the Day too, the handrail at its own level in the evening
    lights = {p: dict(v) for p, v in stairs.recipe.form["lights"].items()}
    lights["day"] = {"regular": [], "dimmable": [STAIRS[0]]}
    lights["evening"] = {**lights["evening"], "levels": {**lights["evening"].get("levels", {}), STAIRS[1]: 15}}
    new = replace(stairs, recipe=replace(stairs.recipe, form={**stairs.recipe.form, "lights": lights}))
    assert co.check(new) == {}
    await co.async_put_automation(new, keep_switch=True)

    # My blocks: `light_for_a_while` (a Hall recipe uses it) and `cycle_states` (two automations use it)
    for bid in ("light_for_a_while", "cycle_states"):
        assert await co.block_book.async_add(bid) == bid
    for rid, text in (("fixture_hall_light", HALL_USES_LFAW), ("fixture_cycle", MACHINE_RECIPE)):
        path = Path(co.book.path(rid))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    await co.book.async_check()
    assert not {k: v for k, v in co.book.problems.items() if k.startswith('fixture_')}  # (the 0.2 recipes' files aren't on this disk: kept from the cache)
    await co.async_put_automation(replace(
        new_from_recipe("fixture_hall_light", None, {"sensor": HALL_SENSOR, "lights": [HALL_LIGHT]}, "Fixture hall lamp"),
        id="fixture_hall_lamp", enabled=True))
    for aid, power in (("fixture_cycle_running", RUNNING_POWER), ("fixture_cycle_finished", FINISHED_POWER)):
        await co.async_put_automation(replace(
            new_from_recipe("fixture_cycle", None, {"power": power}, aid.replace("_", " ")), id=aid, enabled=True))
    await hass.async_block_till_done()
    assert "cycle_states" in rw.config.blocks_cache

    # both washes start (800 W for 2 min); one finishes (0 W for 3 min), the other has just dropped
    for power in (RUNNING_POWER, FINISHED_POWER):
        await set_state(hass, power, "800")
    freezer.tick(timedelta(minutes=2, seconds=1)); await fire_time(hass)
    await set_state(hass, FINISHED_POWER, "0")
    freezer.tick(timedelta(minutes=3, seconds=1)); await fire_time(hass)
    await set_state(hass, RUNNING_POWER, "0")  # the `for:` hold of "running" begins and is armed
    freezer.tick(20); await fire_time(hass)
    now = datetime.now(TZ)
    runs = rw.runtime.runs
    assert runs["fixture_cycle_running"].memory["cycle.states"]["state"] == "running"
    assert runs["fixture_cycle_running"].memory["cycle.states"]["held"]
    assert runs["fixture_cycle_finished"].memory["cycle.states"]["state"] == "finished"
    assert any(k.endswith(":after") for k in runs["fixture_cycle_finished"].timers)

    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(rw.entry.entry_id)
    await hass.async_block_till_done()

    write("0_3", hass_storage)
    report(hass_storage, now)
    print("blocks_cache:", sorted(hass_storage[CONFIG_KEY]["data"]["blocks_cache"]))
    print("zones:", [z["id"] for z in hass_storage[CONFIG_KEY]["data"]["tariff"]["zones"]])


def report(hass_storage, now) -> None:
    runtime, history = hass_storage[RUNTIME_KEY]["data"], hass_storage[HISTORY_KEY]["data"]
    print("\nsaved at", now.isoformat())
    print("automations:", sorted(hass_storage[CONFIG_KEY]["data"]["automations"]))
    print("holds:", runtime["holds"])
    for aid, run in runtime["runs"].items():
        print(" run", aid, "timers", sorted(run["timers"]), "pending", sorted(run["pending"]),
              "memory", json.dumps(run["memory"], ensure_ascii=False)[:300])
    print("lights:", runtime["lights"])
    print("activity:", len(history["activity"]), "trips:", {k: len(v) for k, v in history["trips"].items()})


if __name__ == "__main__":
    release = sys.argv[sys.argv.index("--release") + 1] if "--release" in sys.argv else "0_1"
    sys.exit(pytest.main([__file__, "-q", "-s", "-p", "no:cacheprovider", "--rootdir", str(ROOT), "-c", str(ROOT / "pytest.ini"),
                          "-k", f"test_make_fixture_{release}"]))
