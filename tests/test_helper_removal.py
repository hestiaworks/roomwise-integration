"""A helper entity leaves Home Assistant only on the owner's confirm, said with where it's used
(spec, "Helpers": deleting asks first and says where it's used) — and only that automation's own.

Every path that can drop one: deleting the automation, a recipe edit that drops a `makes:` entry,
an optional helper switched off, a tariff zone removed. A hand edit of a recipe file (no page to ask
on) removes nothing: the helper is listed under "No longer used". Made-up ids throughout.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise.model import Automation, RecipeLink

from .blocktest import T0
from .conftest import config_storage, start
from .test_electricity import DAY, METERS, NIGHT, _start as tariff_start
from .test_helpers import COUNT, COUNTER_YAML, HALL, counter_automation, test_blocks, write_recipe  # noqa: F401
from .test_helpers import ha_automation_using_count, rw_counter  # noqa: F401 - fixtures
from .test_recipe_book import write
from .test_websocket import ask, ws_now

from custom_components.roomwise.tariff_zones import Tariff

OPTIONAL_YAML = COUNTER_YAML.replace(
    "  sensor: {type: motion sensor, label: Sensor}\n",
    "  sensor: {type: motion sensor, label: Sensor}\n  counting: {type: on/off, default: true, label: Count}\n").replace(
    "state_class: measurement}", "state_class: measurement, optional: $counting}")
WITHOUT_MAKES = COUNTER_YAML[:COUNTER_YAML.index("makes:")] + COUNTER_YAML[COUNTER_YAML.index("words:"):]


async def test_deleting_one_automation_leaves_another_whose_id_starts_the_same(hass, hass_storage, freezer,
                                                                               hass_ws_client, hass_admin_user):
    ar.async_get(hass).async_create("Hall")
    write_recipe(hass, "counter", COUNTER_YAML)
    hass.states.async_set(HALL, "off")
    config_storage(hass_storage, counter_automation(), counter_automation("hall_counter_2", "Hall counter two"))
    freezer.move_to(T0)
    await start(hass)
    other = "sensor.hall_counter_two_count"
    assert hass.states.get(other) is not None
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/automation/delete", "automation_id": "hall_counter", "confirm": True})
    await hass.async_block_till_done()
    assert r["result"]["ok"] is True
    assert er.async_get(hass).async_get(COUNT) is None
    assert er.async_get(hass).async_get(other) is not None and hass.states.get(other).state != "unavailable"


async def test_a_recipe_edit_that_drops_a_helper_asks_and_says_where_used(hass, rw_counter, ha_automation_using_count,  # noqa: F811
                                                                          hass_ws_client, hass_admin_user):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "counter", "text": WITHOUT_MAKES}))["result"]
    assert COUNT in r["confirm"] and r["used"] == ["Home Assistant automation “Count alert”"]
    assert er.async_get(hass).async_get(COUNT) is not None
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": "counter", "text": WITHOUT_MAKES,
                        "confirm": True}))["result"]
    await hass.async_block_till_done()
    assert r["ok"] is True and er.async_get(hass).async_get(COUNT) is None


async def test_a_hand_edit_that_drops_a_helper_removes_nothing(hass, rw_counter, hass_ws_client, hass_admin_user):  # noqa: F811
    co = rw_counter.coordinator
    write(co.book.path("counter"), WITHOUT_MAKES)
    await co.async_check_recipes()
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get(COUNT) is not None  # kept, unavailable
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    unused = (await ask(ws, {"type": "roomwise/unused"}))["result"]
    row = next(u for u in unused if u["id"] == COUNT)
    assert row["deletable"] and row["how"] == "roomwise/helper/remove" and row["target_id"] == COUNT
    r = await ask(ws, {"type": "roomwise/helper/remove", "roomwise_id": COUNT})
    await hass.async_block_till_done()
    assert r["success"], r
    assert er.async_get(hass).async_get(COUNT) is None


@pytest.fixture
async def rw_optional(hass, hass_storage, freezer):
    ar.async_get(hass).async_create("Hall")
    write_recipe(hass, "counter", OPTIONAL_YAML)
    hass.states.async_set(HALL, "off")
    config_storage(hass_storage, counter_automation())
    freezer.move_to(T0)
    return await start(hass)


async def test_switching_an_optional_helper_off_asks_first(hass, rw_optional, hass_ws_client, hass_admin_user):
    assert hass.states.get(COUNT) is not None
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    msg = {"type": "roomwise/automation/save", "automation_id": "hall_counter", "form": {"counting": False}}
    r = (await ask(ws, msg))["result"]
    assert "confirm" in r and COUNT in r["confirm"] and "used" in r
    assert rw_optional.config.automations["hall_counter"].recipe.form.get("counting") is not False
    r = (await ask(ws, {**msg, "confirm": True}))["result"]
    await hass.async_block_till_done()
    assert r == {"ok": True} and er.async_get(hass).async_get(COUNT) is None


async def test_removing_a_zone_asks_before_its_helper_goes(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    await tariff_start(hass, hass_storage, freezer, Tariff(True, (NIGHT, DAY), METERS))
    night = "binary_sensor.night_tariff"
    assert er.async_get(hass).async_get(night) is not None
    one = Tariff(True, (replace(DAY, rest=True),), METERS).to_dict()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": one}))["result"]
    assert night in r["confirm"] and "used" in r
    assert er.async_get(hass).async_get(night) is not None
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": one, "confirm": True}))["result"]
    await hass.async_block_till_done()
    assert r == {"ok": True} and er.async_get(hass).async_get(night) is None


async def test_deleting_a_zone_asks_even_with_the_tariff_off(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    """Page I3: the zone's price and hours go with it, so a delete asks first, helpers or not."""
    await tariff_start(hass, hass_storage, freezer, Tariff(False, (NIGHT, DAY), METERS))
    one = Tariff(False, (replace(DAY, rest=True),), METERS).to_dict()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": one}))["result"]
    assert r["confirm"].startswith(f"Delete the {NIGHT.name} zone?")
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": one, "confirm": True}))["result"]
    assert r == {"ok": True}
