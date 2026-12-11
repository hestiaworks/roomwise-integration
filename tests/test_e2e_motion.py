"""Reading the old automations at setup, and the Motion light end to end.

`automations.yaml` (in `tmp_path`) holds scrubbed motion-light blueprint automations, a
wall-switch blueprint one ("Kitchen Switch") and a raw one, all with made-up ids. At
Task 13 the wall switch is left alone (its import is Task 22, which makes the count 5).
"""

from dataclasses import replace

import pytest
import yaml
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roomwise import importer
from custom_components.roomwise.model import Replaced

from .blocktest import T0, local
from .conftest import calls, fire_time, reload, restart_integration, set_state, start, turn_off_by_hand

NIGHT = local(2026, 12, 11, 2, 0)
MOTION = "someone/motion_time_based_lights.yaml"
SWITCH = "someone/mqtt_multi_button_switch.yaml"

IDS = {
    "toilet": "1000000000101", "hallway": "1000000000102", "hallway_2": "1000000000103",
    "kitchen_motion": "1000000000104", "kitchen_switch": "1000000000105", "raw": "1000000000106",
}
LIGHT_NAMES = {"light.toilet_led": "Toilet LED", "light.hallway_led": "Hallway LED",
               "light.kitchen_led": "Kitchen LED"}


def _configs(hallway_device: str) -> list[dict]:
    def motion(key, alias, inputs):
        return {"id": IDS[key], "alias": alias, "mode": "single",
                "use_blueprint": {"path": MOTION, "input": inputs}}

    return [
        motion("toilet", "Toilet Light", {
            "motion_entities": ["binary_sensor.toilet_presence_sensor_presence"],
            "manual_off_enabled": True,
            "evening_dimmable_target": {"entity_id": ["light.toilet_led"]},
            "night_dimmable_target": {"entity_id": ["light.toilet_led"]},
        }),
        motion("hallway", "Hallway Light", {
            "motion_entities": ["binary_sensor.hallway_motion_sensor_presence"],
            "occupied_delay": 0,
            "night_dimmable_target": {"device_id": [hallway_device]},     # expanded at import
            "night_brightness_pct": 10,
        }),
        motion("hallway_2", "Hallway Light 2", {
            "motion_entities": ["binary_sensor.hallway_2_presence"],
            "occupied_delay": 0,
            "night_dimmable_target": {"entity_id": "light.hallway_led"},
            "night_brightness_pct": 10,
        }),
        motion("kitchen_motion", "Kitchen Motion", {
            "motion_entities": ["binary_sensor.kitchen_motion_presence"],
            "day_regular_target": {"entity_id": ["light.kitchen_led"]},
        }),
        {"id": IDS["kitchen_switch"], "alias": "Kitchen Switch", "mode": "queued",
         "use_blueprint": {"path": SWITCH, "input": {
             "action_topic": "zigbee2mqtt/Kitchen Switch/action",
             "double_payload_1": "double_left", "cycle_light_1": "light.kitchen_led",
             "cycle_direction_1": "input_boolean.kitchen_led_helper",
         }}},
        {"id": IDS["raw"], "alias": "Something Else", "triggers": [], "actions": []},
    ]


def _registries(hass) -> str:
    """Areas, the hallway LED's device, the lights and the old automations; returns the device id."""
    areas = ar.async_get(hass)
    for name in ("Toilet", "Hallway", "Kitchen"):
        areas.async_get_or_create(name)
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    devices, entities = dr.async_get(hass), er.async_get(hass)
    device = devices.async_get_or_create(config_entry_id=other.entry_id, identifiers={("test", "hallway_led")})
    devices.async_update_device(device.id, area_id="hallway")
    for eid in LIGHT_NAMES:
        object_id = eid.split(".", 1)[1]
        entry = entities.async_get_or_create("light", "test", object_id, suggested_object_id=object_id,
                                             config_entry=other,
                                             device_id=device.id if eid == "light.hallway_led" else None)
        if eid != "light.hallway_led":
            entities.async_update_entity(entry.entity_id, area_id=object_id.split("_")[0])
        assert entry.entity_id == eid
    for key, ha_id in IDS.items():
        entities.async_get_or_create("automation", "automation", ha_id, suggested_object_id=key)
    return device.id


async def _setup_old(hass, tmp_path) -> None:
    hass.config.config_dir = str(tmp_path)
    device_id = _registries(hass)
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump(_configs(device_id), sort_keys=False))
    for key in IDS:
        hass.states.async_set(f"automation.{key}", "on")
    hass.states.async_set("input_boolean.kitchen_led_helper", "on")
    for eid, name in LIGHT_NAMES.items():
        hass.states.async_set(eid, "off", {"friendly_name": name})


@pytest.fixture
async def rw_with_old(hass, hass_storage, freezer, tmp_path):
    freezer.move_to(T0)
    await _setup_old(hass, tmp_path)
    return await start(hass)


def _by_name(rw, name: str):
    return next(a for a in rw.config.automations.values() if a.name == name)


async def enable_raw(rw, name: str) -> None:
    """Switch an imported automation on directly (moving over, with the old one off, is Task 14)."""
    await rw.coordinator.async_put_automation(replace(_by_name(rw, name), enabled=True))


# --- importing ------------------------------------------------------------------------

async def test_import_creates_switched_off_automations(hass, rw_with_old):
    names = sorted(a.name for a in rw_with_old.config.automations.values())
    assert names == ["Hallway light", "Hallway light 2", "Kitchen motion", "Toilet light"]
    assert not any(a.enabled for a in rw_with_old.config.automations.values())


async def test_import_runs_once_per_old_automation(hass, hass_storage, rw_with_old):
    rw = await reload(hass)
    assert len(rw.config.automations) == 4
    assert len(hass_storage["roomwise"]["data"]["automations"]) == 4


async def test_imported_ids_are_remembered_but_not_the_wall_switch(hass, hass_storage, rw_with_old):
    recognised = {IDS[k] for k in ("toilet", "hallway", "hallway_2", "kitchen_motion")}
    assert rw_with_old.config.imported == recognised        # the switch waits for its importer (Task 22)
    assert set(hass_storage["roomwise"]["data"]["imported"]) == recognised


async def test_an_imported_automation_removed_is_not_brought_back(hass, rw_with_old):
    a = _by_name(rw_with_old, "Kitchen motion")
    del rw_with_old.config.automations[a.id]
    await rw_with_old.config.async_save()
    rw = await reload(hass)
    assert "Kitchen motion" not in {x.name for x in rw.config.automations.values()}


async def test_import_reads_the_registries(hass, rw_with_old):
    hall = _by_name(rw_with_old, "Hallway light")
    assert hall.replaces == (Replaced("automation", "automation.hallway", "Hallway Light"),)
    assert hall.recipe.form["lights"]["night"] == {"regular": [], "dimmable": ["light.hallway_led"]}  # device expanded
    assert hall.area_id == "hallway"                                                                    # the device's area
    assert _by_name(rw_with_old, "Toilet light").area_id == "toilet"                                    # the entity's own area


async def test_import_of_a_name_taken_earlier_gets_a_new_id(hass, rw_with_old, tmp_path):
    taken = _by_name(rw_with_old, "Toilet light")
    configs = yaml.safe_load((tmp_path / "automations.yaml").read_text())
    configs.append({**configs[0], "id": "1000000000107"})
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump(configs, sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000107", suggested_object_id="toilet_copy")
    rw = await reload(hass)
    toilets = [a for a in rw.config.automations.values() if a.name == "Toilet light"]
    assert len(toilets) == 2 and rw.config.automations[taken.id] == taken


async def test_import_hands_helper_states_and_writes_seeds(hass, hass_storage, freezer, tmp_path, monkeypatch):
    seen = {}
    real = importer.import_all

    def spy(configs, entity_of, area_of, expand, house, topic_to_device, helper_states, **kw):
        seen.update(topic_to_device=topic_to_device, helper_states=helper_states)
        out = real(configs, entity_of, area_of, expand, house, topic_to_device, helper_states, **kw)
        return [replace(i, seed={"lights": {"light.kitchen_led": {"step": None, "up": True}},
                                 "memory": {"motion.presence": {"x": 1}}})
                if i.alias == "Kitchen Motion" else i for i in out]

    monkeypatch.setattr(importer, "import_all", spy)
    freezer.move_to(T0)
    await _setup_old(hass, tmp_path)
    rw = await start(hass)
    assert seen == {"topic_to_device": {}, "helper_states": {"input_boolean.kitchen_led_helper": "on"}}
    kitchen = _by_name(rw, "Kitchen motion")
    assert rw.runtime.lights["light.kitchen_led"] == {"step": None, "up": True}
    assert rw.runtime.runs[kitchen.id].memory["motion.presence"]["x"] == 1


async def test_no_automations_file_imports_nothing(hass, hass_storage, freezer, tmp_path):
    hass.config.config_dir = str(tmp_path)
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.config.automations == {} and rw.config.imported == set()


async def test_a_broken_automations_file_does_not_stop_roomwise(hass, hass_storage, freezer, tmp_path):
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text("- id: [unclosed\n")
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw is not None and rw.config.automations == {}


async def test_a_malformed_old_automation_is_skipped_and_retried_later(hass, hass_storage, freezer, tmp_path):
    hass.config.config_dir = str(tmp_path)
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000201", suggested_object_id="bad")
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000202", suggested_object_id="good")
    bad = {"id": "1000000000201", "alias": "Bad Light", "use_blueprint": {"path": MOTION, "input": {
        "motion_entities": ["binary_sensor.bad_presence"], "clear_delay": "soon"}}}      # not a number
    good = {"id": "1000000000202", "alias": "Good Light", "use_blueprint": {"path": MOTION, "input": {
        "motion_entities": ["binary_sensor.good_presence"]}}}
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([bad, good], sort_keys=False))
    freezer.move_to(T0)
    rw = await start(hass)
    assert [a.name for a in rw.config.automations.values()] == ["Good light"]
    assert rw.config.imported == {"1000000000202"}                          # the bad one is tried again next start


async def test_import_leaves_the_old_automations_and_file_alone(hass, rw_with_old, tmp_path):
    before = (tmp_path / "automations.yaml").read_text()
    await reload(hass)
    assert (tmp_path / "automations.yaml").read_text() == before
    assert all(hass.states.get(f"automation.{k}").state == "on" for k in IDS)


# --- Motion light end to end ------------------------------------------------------------

async def test_motion_light_end_to_end(hass, rw_with_old, freezer):   # enabled directly (moving over is Task 14)
    await enable_raw(rw_with_old, "Hallway light"); freezer.move_to(NIGHT)
    await set_state(hass, "binary_sensor.hallway_motion_sensor_presence", "on")
    assert calls(hass, "light", "turn_on")[-1] == {"entity_id": ["light.hallway_led"], "brightness_pct": 10}
    await set_state(hass, "binary_sensor.hallway_motion_sensor_presence", "off"); freezer.tick(61); await fire_time(hass)
    assert calls(hass, "light", "turn_off")[-1] == {"entity_id": ["light.hallway_led"]}


async def test_two_holders_e2e(hass, rw_with_old, freezer):
    # "Hallway light" and a second motion light ("Hallway light 2", own sensor) both light light.hallway_led
    await enable_raw(rw_with_old, "Hallway light"); await enable_raw(rw_with_old, "Hallway light 2"); freezer.move_to(NIGHT)
    await set_state(hass, "binary_sensor.hallway_motion_sensor_presence", "on")
    await set_state(hass, "binary_sensor.hallway_2_presence", "on")
    await set_state(hass, "binary_sensor.hallway_motion_sensor_presence", "off"); freezer.tick(61); await fire_time(hass)
    assert hass.states.get("light.hallway_led").state == "on"                 # the second still holds it
    await set_state(hass, "binary_sensor.hallway_2_presence", "off"); freezer.tick(61); await fire_time(hass)
    assert hass.states.get("light.hallway_led").state == "off"


async def test_pause_survives_restart(hass, hass_storage, rw_with_old, freezer):
    await enable_raw(rw_with_old, "Toilet light"); freezer.move_to(NIGHT)
    await set_state(hass, "binary_sensor.toilet_presence_sensor_presence", "on"); freezer.tick(2); await fire_time(hass)
    assert hass.states.get("light.toilet_led").state == "on"                 # it did come on first
    await turn_off_by_hand(hass, "light.toilet_led")
    await restart_integration(hass)
    await set_state(hass, "binary_sensor.toilet_presence_sensor_presence", "off"); await set_state(hass, "binary_sensor.toilet_presence_sensor_presence", "on")
    freezer.tick(2); await fire_time(hass)
    assert hass.states.get("light.toilet_led").state == "off"

