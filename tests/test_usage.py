"""Where an entity is used, in plain words (`usage.async_where_used`): Home Assistant automations and
scripts, Roomwise automations, dashboards and YAML files. Made-up ids throughout."""

from pathlib import Path

from homeassistant.setup import async_setup_component

from custom_components.roomwise.usage import async_where_used

from .test_helpers import COUNT, rw_counter, test_blocks  # noqa: F401

WATCHED = "sensor.kitchen_power"


async def test_nothing_uses_it(hass, rw_counter):
    assert await async_where_used(hass, rw_counter.coordinator, "sensor.nobody_reads_this") == []


async def test_automations_scripts_roomwise_and_yaml(hass, rw_counter):
    assert await async_setup_component(hass, "automation", {"automation": [{
        "id": "1000000000002", "alias": "Kitchen power alert",
        "triggers": [{"trigger": "state", "entity_id": WATCHED}], "actions": []}]})
    assert await async_setup_component(hass, "script", {"script": {"kettle": {
        "alias": "Kettle check", "sequence": [{"condition": "state", "entity_id": WATCHED, "state": "on"}]}}})
    Path(hass.config.path("configuration.yaml")).write_text(
        f"template:\n  - sensor:\n      - name: Doubled\n        state: \"{{{{ states('{WATCHED}') }}}}\"\n",
        encoding="utf-8")
    Path(hass.config.path("packages")).mkdir()
    Path(hass.config.path("packages", "kitchen.yaml")).write_text(f"# {WATCHED}\n", encoding="utf-8")
    await hass.async_block_till_done()
    used = await async_where_used(hass, rw_counter.coordinator, WATCHED)
    assert used == ["Home Assistant automation “Kitchen power alert”", "Home Assistant script “Kettle check”",
                    "used in configuration.yaml", "used in packages/kitchen.yaml"]


async def test_roomwise_automations_say_so(hass, rw_counter):
    used = await async_where_used(hass, rw_counter.coordinator, "binary_sensor.hall_motion")
    assert used == ["Roomwise automation “Hall counter”"]
    # its own helper is not "used" by the automation that makes it
    assert await async_where_used(hass, rw_counter.coordinator, COUNT) == []


async def test_dashboards(hass, rw_counter):
    assert await async_setup_component(hass, "lovelace", {})
    from homeassistant.components.lovelace.const import LOVELACE_DATA

    dash = hass.data[LOVELACE_DATA].dashboards[None]
    await dash.async_save({"title": "Home", "views": [{"cards": [{"type": "entity", "entity": COUNT}]}]})
    assert await async_where_used(hass, rw_counter.coordinator, COUNT) == ["dashboard “Home”"]
