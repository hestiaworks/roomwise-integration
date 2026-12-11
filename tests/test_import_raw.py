"""The three plain (non-blueprint) automations Roomwise recognises — by shape, not by name —
and what they become. The configs are the house's, scrubbed: made-up ids, device and add-on."""

import copy

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import import_all, raw_form
from custom_components.roomwise.model import Replaced

PHONE_DEVICE = "0000000000000000000000000000abcd"

TARIFF_CONFIG = {
    "id": "1000000000401", "alias": "Electricity Tariff Switch",
    "description": "Keep the utility meter tariffs in sync with the night tariff zone.",
    "triggers": [{"trigger": "state", "entity_id": "binary_sensor.night_tariff"},
                 {"trigger": "homeassistant", "event": "start"}],
    "conditions": [{"condition": "template", "value_template": "{{ has_value('binary_sensor.night_tariff') }}"}],
    "actions": [{"action": "select.select_option",
                 "target": {"entity_id": ["select.washing_machine_monthly", "select.drying_machine_monthly"]},
                 "data": {"option": "{{ 'night' if is_state('binary_sensor.night_tariff', 'on') else 'day' }}"}}],
    "mode": "single",
}

WATCHDOG_CONFIG = {
    "id": "1000000000402", "alias": "Battery Zigbee sensor stopped reporting",
    "description": "A battery sensor went silent (usually after an outage) – press its button.",
    "triggers": [{"trigger": "state", "entity_id": [
        "sensor.living_room_temp_sensor_temperature", "sensor.bedroom_1_temp_temperature",
        "sensor.bathroom_temp_sensor_temperature", "sensor.bedroom_2_temp_temperature",
        "sensor.office_temp_sensor_temperature", "sensor.toilet_presence_sensor_temperature"],
        "to": "unavailable", "for": {"minutes": 120}}],
    "actions": [
        {"action": "persistent_notification.create", "data": {
            "title": "Zigbee sensor stopped reporting",
            "message": "{{ trigger.to_state.name }} has been silent since {{ as_local(trigger.from_state.last_changed)"
                       ".strftime('%d %b %H:%M') }}. Press the button on the device."}},
        {"action": "notify.send_message", "metadata": {}, "data": {"message": "Check the disconnected sensors"},
         "target": {"device_id": PHONE_DEVICE}}],
    "mode": "queued",
}

RESTART_CONFIG = {
    "id": "1000000000403", "alias": "Restart Zigbee2MQTT after power loss",
    "description": "When HA comes back, wait for the house to power up, then restart Z2M.",
    "triggers": [{"trigger": "homeassistant", "event": "start"}],
    "actions": [{"delay": {"minutes": 5}}, {"action": "hassio.addon_restart", "data": {"addon": "abcd1234_zigbee2mqtt"}}],
    "mode": "single",
}

FAN_TEST_CONFIG = {
    "id": "1000000000404", "alias": "Fan test", "description": "",
    "triggers": [{"trigger": "time", "at": "01:40:00"}], "conditions": [],
    "actions": [{"action": "fan.turn_off", "metadata": {}, "target": {"entity_id": "fan.bathroom_fan"}, "data": {}}],
    "mode": "single",
}


def expand(target: dict) -> list[str]:
    """The phone's device: a few entities, one of them its notify entity."""
    if target.get("device_id") == PHONE_DEVICE:
        return ["sensor.phone_battery_level", "notify.phone", "device_tracker.phone"]
    ids = target.get("entity_id") or []
    return [ids] if isinstance(ids, str) else list(ids)


def test_raw_import():
    assert raw_form(TARIFF_CONFIG)[0] == "tariff" and raw_form(WATCHDOG_CONFIG)[1]["for_min"] == 120
    assert raw_form(RESTART_CONFIG) == ("ha_start", {"wait_min": 5, "action": {"kind": "addon_restart", "params": {"addon": "abcd1234_zigbee2mqtt"}}})
    assert raw_form(FAN_TEST_CONFIG) is None


def test_tariff_form():
    assert raw_form(TARIFF_CONFIG) == ("tariff", {
        "source": "binary_sensor.night_tariff",
        "selects": ["select.washing_machine_monthly", "select.drying_machine_monthly"],
        "on_option": "night", "off_option": "day", "at_start": True})


def test_tariff_by_shape_not_by_name():
    config = {**copy.deepcopy(TARIFF_CONFIG), "alias": "Something else"}
    config["triggers"] = config["triggers"][:1]
    config["actions"][0]["data"]["option"] = "{{ 'peak' if is_state('binary_sensor.night_tariff', 'off') else 'offpeak' }}"
    assert raw_form(config) == ("tariff", {
        "source": "binary_sensor.night_tariff",
        "selects": ["select.washing_machine_monthly", "select.drying_machine_monthly"],
        "on_option": "offpeak", "off_option": "peak", "at_start": False})


def test_watchdog_form_with_the_phone_found_on_its_device():
    assert raw_form(WATCHDOG_CONFIG, expand) == ("watchdog", {
        "entities": WATCHDOG_CONFIG["triggers"][0]["entity_id"],
        "when": "unavailable", "for_min": 120,
        "title": "Zigbee sensor stopped reporting",
        "message": "{name} has been silent since {since}. Press the button on the device.",
        "phone_message": "Check the disconnected sensors",
        "notify_targets": ["persistent", "notify.phone"]})


def test_for_in_other_spellings():
    for spelled in ("02:00:00", 7200, {"hours": 2}):
        config = copy.deepcopy(WATCHDOG_CONFIG)
        config["triggers"][0]["for"] = spelled
        assert raw_form(config)[1]["for_min"] == 120


def test_old_style_keys_are_read_too():
    config = {"id": "1", "alias": "x", "trigger": [{"platform": "homeassistant", "event": "start"}],
              "action": [{"delay": "00:05:00"}, {"service": "hassio.addon_restart", "data": {"addon": "abcd1234_x"}}]}
    assert raw_form(config) == ("ha_start", {"wait_min": 5, "action": {"kind": "addon_restart",
                                                                       "params": {"addon": "abcd1234_x"}}})


def test_shapes_not_recognised():
    other = copy.deepcopy(RESTART_CONFIG)
    other["actions"].append({"action": "light.turn_on", "target": {"entity_id": "light.a"}})
    assert raw_form(other) is None                                   # does more than restart an add-on
    conditional = {**copy.deepcopy(WATCHDOG_CONFIG), "conditions": [{"condition": "state", "entity_id": "x", "state": "on"}]}
    assert raw_form(conditional) is None                             # a condition Roomwise wouldn't keep
    assert raw_form({"id": "1", "alias": "x", "use_blueprint": {"path": "a/b.yaml", "input": {}}}) is None


def test_import_all_brings_them_in_switched_off_for_the_house():
    entity_of = {"1000000000401": "automation.electricity_tariff_switch",
                 "1000000000402": "automation.battery_zigbee_sensor_stopped_reporting",
                 "1000000000403": "automation.restart_zigbee2mqtt_after_power_loss",
                 "1000000000404": "automation.fan_test"}
    found = import_all([TARIFF_CONFIG, WATCHDOG_CONFIG, RESTART_CONFIG, FAN_TEST_CONFIG], entity_of,
                       lambda _: "utility", expand, HouseSettings(), {}, {})
    assert [(i.automation.recipe.id, i.automation.area_id, i.automation.enabled) for i in found] == [
        ("tariff", None, False), ("watchdog", None, False), ("ha_start", None, False)]
    assert found[2].automation.replaces == (
        Replaced("automation", "automation.restart_zigbee2mqtt_after_power_loss", "Restart Zigbee2MQTT after power loss"),)
    assert found[1].automation.recipe.form["notify_targets"] == ["persistent", "notify.phone"]
