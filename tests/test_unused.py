"""Settings › "No longer used": hand-made helpers the old automations needed, listed once what replaced
them is on and nothing else uses them. Roomwise only lists them: the page deletes one through Home
Assistant's own command, one confirm each. Made-up ids throughout."""

import pytest
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.roomwise.importer import helpers_named
from custom_components.roomwise.model import Automation, Replaced
from custom_components.roomwise.unused import async_unused

from .blocktest import T0
from .conftest import config_storage, start
from .test_websocket import ask, ws_now

LED = "input_boolean.fixture_kitchen_led_helper"
OLD = "automation.kitchen_switch"
WHY = "the old motion light’s “turned off by hand” memory · Roomwise remembers it now"


async def _rw(hass, hass_storage, freezer, enabled: bool):
    from .conftest import echo_automation

    a = echo_automation("kitchen_switch", "Kitchen switch")
    a = Automation(a.id, a.name, area_id=a.area_id, enabled=enabled, rows=a.rows,
                   replaces=(Replaced("automation", OLD, "Kitchen switch"),))
    config_storage(hass_storage, a)
    freezer.move_to(T0)
    rt = await start(hass)
    rt.config.helpers_seen[LED] = {"why": WHY, "olds": [OLD]}
    return rt


@pytest.fixture
async def rw_switches_moved(hass, hass_storage, freezer, echo_block):
    return await _rw(hass, hass_storage, freezer, True)


@pytest.fixture
async def rw_switches_not_moved(hass, hass_storage, freezer, echo_block):
    return await _rw(hass, hass_storage, freezer, False)


@pytest.fixture
def led_helper(hass):
    er.async_get(hass).async_get_or_create("input_boolean", "input_boolean", "fixture_kitchen_led_helper",
                                           suggested_object_id="fixture_kitchen_led_helper")
    hass.states.async_set(LED, "off", {"friendly_name": "Kitchen LED helper", "editable": True})


@pytest.fixture
def yaml_led_helper(hass):
    hass.states.async_set(LED, "off", {"friendly_name": "Kitchen LED helper", "editable": False})


@pytest.fixture
async def script_using_it(hass):
    assert await async_setup_component(hass, "script", {"script": {"kitchen_led": {
        "alias": "Kitchen LED", "sequence": [{"action": "input_boolean.turn_on", "target": {"entity_id": LED}}]}}})
    await hass.async_block_till_done()


def test_helpers_named_with_the_words_why():
    config = {"id": "1000000000401", "alias": "Boiler recovery", "use_blueprint": {"input": {
        "in_progress_entity": "input_boolean.boiler_in_progress", "attempts_counter": "counter.boiler_attempts",
        "device_name": "Boiler"}}}
    assert helpers_named(config, "recovery", "Boiler recovery") == {
        "input_boolean.boiler_in_progress": "the old power-cycle automation’s memory",
        "counter.boiler_attempts": "the old power-cycle automation’s counter"}
    tariff = {"actions": [{"data": {"value": "{{ states('input_number.night_price') }}"}}]}
    assert helpers_named(tariff, "tariff") == {"input_number.night_price": "now a zone price in Settings › Electricity tariff"}
    assert helpers_named({"x": LED}, "wall_switch") == {LED: WHY}


async def test_led_helper_listed_once_its_switches_moved(hass, rw_switches_moved, led_helper):
    assert [u["id"] for u in await async_unused(hass, rw_switches_moved.coordinator)] == ["input_boolean.fixture_kitchen_led_helper"]
    (u,) = await async_unused(hass, rw_switches_moved.coordinator)
    assert u == {"id": LED, "name": "Kitchen LED helper", "why": WHY, "deletable": True,
                 "how": "input_boolean/delete", "target_id": "fixture_kitchen_led_helper"}


async def test_not_listed_while_what_replaced_it_is_off(hass, rw_switches_not_moved, led_helper):
    assert await async_unused(hass, rw_switches_not_moved.coordinator) == []


async def test_helper_still_used_is_never_listed(hass, rw_switches_moved, led_helper, script_using_it):
    assert await async_unused(hass, rw_switches_moved.coordinator) == []


async def test_yaml_helper_not_deletable(hass, rw_switches_moved, yaml_led_helper):
    (u,) = await async_unused(hass, rw_switches_moved.coordinator)
    assert u["deletable"] is False and u["why"].endswith("defined in YAML — remove it there")
    assert u["how"] is None


async def test_a_helper_gone_from_home_assistant_is_not_listed(hass, rw_switches_moved):
    assert await async_unused(hass, rw_switches_moved.coordinator) == []


async def test_websocket_lists_them(hass, rw_switches_moved, led_helper, hass_ws_client, hass_admin_user):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    res = await ask(ws, {"type": "roomwise/unused"})
    assert [u["id"] for u in res["result"]] == [LED]


async def test_import_keeps_the_helpers_it_named(hass, hass_storage, freezer, tmp_path):
    import yaml

    old = {"id": "1000000000501", "alias": "Boiler recovery", "use_blueprint": {
        "path": "someone/power_cycle_recovery.yaml", "input": {
            "device_name": "Boiler", "plug_switch": "switch.boiler_plug", "power_sensor": "sensor.boiler_plug_power",
            "in_progress_entity": "input_boolean.boiler_in_progress", "attempts_counter": "counter.boiler_attempts"}}}
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([old], sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000501",
                                           suggested_object_id="boiler_recovery")
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.config.helpers_seen == {
        "counter.boiler_attempts": {"why": "the old power-cycle automation’s counter", "olds": ["automation.boiler_recovery"]},
        "input_boolean.boiler_in_progress": {"why": "the old power-cycle automation’s memory",
                                             "olds": ["automation.boiler_recovery"]}}


async def test_an_import_from_before_0_2_has_its_helpers_noted_too(hass, hass_storage, freezer, tmp_path):
    import yaml

    old = {"id": "1000000000502", "alias": "Kitchen switch", "use_blueprint": {
        "path": "someone/mqtt_multi_button_switch.yaml", "input": {"led_helper": LED}}}
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([old], sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000502",
                                           suggested_object_id="kitchen_switch")
    a = Automation("kitchen_switch", "Kitchen switch", enabled=True, rows=(),
                   replaces=(Replaced("automation", OLD, "Kitchen switch"),))
    config_storage(hass_storage, a)
    hass_storage["roomwise"]["data"]["imported"] = ["1000000000502"]
    freezer.move_to(T0)
    rw = await start(hass)
    assert rw.config.helpers_seen == {LED: {"why": "named by the old automation “Kitchen switch”", "olds": [OLD]}}


async def test_a_helper_the_replacer_itself_triggers_on_is_not_listed(hass, hass_storage, freezer, echo_block, led_helper):
    """Engine I5: an own-steps import copies the old automation's triggers; the replacer that
    triggers on the helper uses it, it doesn't just remember it."""
    from .conftest import echo_automation

    a = echo_automation("kitchen_switch", "Kitchen switch", sensor=LED)
    a = Automation(a.id, a.name, enabled=True, rows=a.rows, replaces=(Replaced("automation", OLD, "Kitchen switch"),))
    config_storage(hass_storage, a)
    freezer.move_to(T0)
    rt = await start(hass)
    rt.config.helpers_seen[LED] = {"why": WHY, "olds": [OLD]}
    assert await async_unused(hass, rt.coordinator) == []


async def test_recovery_only_remembering_its_helper_still_lists_it(hass, hass_storage, freezer, led_helper):
    """The one remember-only use: Recovery's `in_progress_entity` (Roomwise keeps that memory now)."""
    from custom_components.roomwise.recipes import new_from_recipe

    r = new_from_recipe("recovery", None, {"plug_switch": "switch.fixture_plug", "power_sensor": "sensor.fixture_power",
                                            "in_progress_entity": LED}, "Plug recovery")
    a = Automation(r.id, r.name, enabled=True, recipe=r.recipe, replaces=(Replaced("automation", OLD, "Plug recovery"),))
    config_storage(hass_storage, a)
    freezer.move_to(T0)
    rt = await start(hass)
    rt.config.helpers_seen[LED] = {"why": WHY, "olds": [OLD]}
    assert [u["id"] for u in await async_unused(hass, rt.coordinator)] == [LED]
