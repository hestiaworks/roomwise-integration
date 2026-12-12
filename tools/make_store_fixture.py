"""Write `tests/fixtures/store_0_1/`: Roomwise's three stores as 0.1 leaves them mid-evening.

Run once at 0.1 (`15e48a7`), from the repository root, with the test environment's Python:

    python tools/make_store_fixture.py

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

OUT = ROOT / "tests" / "fixtures" / "store_0_1"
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


async def test_make_fixture(hass, hass_storage, freezer, enable_custom_integrations):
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

    OUT.mkdir(parents=True, exist_ok=True)
    for key in (CONFIG_KEY, RUNTIME_KEY, HISTORY_KEY):
        (OUT / f"{key}.json").write_text(json.dumps(hass_storage[key], ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
    report(hass_storage, now)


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
    sys.exit(pytest.main([__file__, "-q", "-s", "-p", "no:cacheprovider", "--rootdir", str(ROOT), "-c", str(ROOT / "pytest.ini")]))
