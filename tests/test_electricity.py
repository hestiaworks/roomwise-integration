"""The electricity tariff in Home Assistant (`electricity.py`): its entities follow the zone, the
utility meters follow too, switching it on moves over from the old Tariff automation and takes the
old price entity's id. Made-up ids throughout; the clock is Europe/Kyiv."""

import pytest
import yaml
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise import runtime_of
from custom_components.roomwise.electricity import async_disable_tariff, async_enable_tariff
from custom_components.roomwise.model import Replaced
from custom_components.roomwise.moving import OldStillOn
from custom_components.roomwise.tariff_zones import Tariff, Zone

from .blocktest import T0, local
from .conftest import calls, config_storage, fire_time, set_state, start
from .test_import_raw import TARIFF_CONFIG
from .test_websocket import ask, ws_now

NIGHT = Zone("Night", 4.32, every_day=(("23:00", "07:00"),))
DAY = Zone("Day", 7.20, rest=True)
METERS = ("select.washer_monthly", "select.dryer_monthly")
OLD_AUTOMATION = Replaced("automation", "automation.electricity_tariff_switch", "Electricity Tariff Switch")
OVERLAPPING = {"zones": [{"name": "Night", "price": 4, "every_day": [["23:00", "07:00"]]},
                         {"name": "Peak", "price": 9, "every_day": [["22:30", "23:30"]]},
                         {"name": "Day", "price": 7, "rest": True}], "meters": [], "currency": "UAH"}


def tariff_storage(hass_storage, tariff: Tariff, *automations) -> None:
    config_storage(hass_storage, *automations)
    hass_storage["roomwise"]["data"]["tariff"] = tariff.to_dict()


async def _start(hass, hass_storage, freezer, tariff: Tariff, at=T0):
    tariff_storage(hass_storage, tariff)
    freezer.move_to(at)
    return await start(hass)


@pytest.fixture
async def rw_tariff_on(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, Tariff(True, (NIGHT, DAY), METERS))


@pytest.fixture
async def rw_tariff_three(hass, hass_storage, freezer):
    peak = Zone("Peak", 9.0, every_day=(("08:00", "11:00"),))
    return await _start(hass, hass_storage, freezer, Tariff(True, (NIGHT, peak, DAY)))


@pytest.fixture
async def rw_tariff_sensor_price(hass, hass_storage, freezer):
    hass.states.async_set("sensor.price_day", "7.5", {"unit_of_measurement": "UAH/kWh"})
    day = Zone("Day", "sensor.price_day", rest=True)
    return await _start(hass, hass_storage, freezer, Tariff(True, (NIGHT, day)), at=local(2026, 12, 11, 12, 0))


@pytest.fixture
async def rw_tariff_with_old(hass, hass_storage, freezer):
    hass.states.async_set(OLD_AUTOMATION.id, "on", {"friendly_name": OLD_AUTOMATION.name})
    return await _start(hass, hass_storage, freezer, Tariff(False, (NIGHT, DAY), METERS, replaces=(OLD_AUTOMATION,)))


@pytest.fixture
def old_price_entity(hass):
    """The old price template, in the registry (UI-made: its entity moves with its id; none runs here)."""
    er.async_get(hass).async_get_or_create("sensor", "template", "price-1", suggested_object_id="electricity_price")


def _meter(hass, eid: str, name: str, options=("day", "night"), state="day") -> None:
    hass.states.async_set(eid, state, {"friendly_name": name, "options": list(options)})


@pytest.fixture
def meters(hass):
    _meter(hass, "select.washer_monthly", "Washer Monthly")
    _meter(hass, "select.dryer_monthly", "Dryer Monthly")


@pytest.fixture
async def meter_without_peak(hass, rw_tariff_on):
    _meter(hass, "select.washer_monthly", "Washer Monthly")
    peak = Zone("Peak", 9.0, every_day=(("08:00", "11:00"),))
    assert await rw_tariff_on.coordinator.electricity.async_save(
        Tariff(zones=(NIGHT, peak, DAY), meters=("select.washer_monthly",))) == []


def problems_now(hass):
    return runtime_of(hass).coordinator.electricity.problems()


def _state(hass, eid):
    s = hass.states.get(eid)
    return s.state if s is not None else None


# --- following the zone --------------------------------------------------------------------------

async def test_sensors_follow_the_zone(hass, rw_tariff_on, freezer):
    freezer.move_to(local(2026, 12, 12, 6, 59)); await fire_time(hass)
    assert (hass.states.get("sensor.electricity_tariff").state, hass.states.get("sensor.electricity_price").state) == ("Night", "4.32")
    assert _state(hass, "binary_sensor.night_tariff") == "on"
    freezer.move_to(local(2026, 12, 12, 7, 0)); await fire_time(hass)
    assert hass.states.get("sensor.electricity_tariff").state == "Day" and hass.states.get("binary_sensor.night_tariff").state == "off"
    assert hass.states.get("sensor.electricity_price").attributes["unit_of_measurement"] == "UAH/kWh"


async def test_entities_under_the_roomwise_device(hass, rw_tariff_on):
    reg = er.async_get(hass)
    assert reg.async_get("sensor.electricity_price").unique_id == "roomwise_tariff_price"
    assert reg.async_get("sensor.electricity_tariff").unique_id == "roomwise_tariff_zone"
    assert reg.async_get("binary_sensor.night_tariff").unique_id == "roomwise_tariff_night"
    from homeassistant.helpers import device_registry as dr
    dev = dr.async_get(hass).async_get(reg.async_get("sensor.electricity_price").device_id)
    assert dev.name == "Roomwise"


async def test_blocks_read_the_tariff(hass, rw_tariff_on):
    now = rw_tariff_on.coordinator.ctx(T0).tariff
    assert (now.zone, now.price, now.currency) == ("Night", 4.32, "UAH")


async def test_meters_follow_the_zone(hass, rw_tariff_on, meters, freezer):
    freezer.move_to(local(2026, 12, 12, 23, 0)); await fire_time(hass)
    assert calls(hass, "select", "select_option") == [{"entity_id": ["select.washer_monthly"], "option": "night"},
                                                       {"entity_id": ["select.dryer_monthly"], "option": "night"}]


async def test_meters_follow_the_zone_while_paused(hass, rw_tariff_on, meters, freezer):
    """Engine M3, owner's call: the tariff is a reading, not an automation; under Pause all the
    meters still follow the zone, or they would count against the wrong one."""
    from .test_engine_settings import set_engine

    await set_engine(hass, paused=True)
    freezer.move_to(local(2026, 12, 12, 23, 0)); await fire_time(hass)
    assert calls(hass, "select", "select_option") == [{"entity_id": ["select.washer_monthly"], "option": "night"},
                                                       {"entity_id": ["select.dryer_monthly"], "option": "night"}]


async def test_meter_without_option_raises_problem(hass, rw_tariff_on, meter_without_peak):
    assert any(p.title == "Washer Monthly has no “Peak” tariff" for p in problems_now(hass))
    data = rw_tariff_on.coordinator.data
    assert "Washer Monthly has no “Peak” tariff" in [p["title"] for p in data["problems"]]


async def test_price_sensor_unavailable(hass, rw_tariff_sensor_price):
    assert hass.states.get("sensor.electricity_price").state == "7.5"
    hass.states.async_set("sensor.price_day", "unavailable"); await hass.async_block_till_done()
    assert hass.states.get("sensor.electricity_price").state == "unavailable"


async def test_three_zones_no_night_binary(hass, rw_tariff_three):
    assert hass.states.get("binary_sensor.night_tariff") is None
    assert hass.states.get("sensor.electricity_tariff").attributes["options"] == ["Night", "Peak", "Day"]


# --- switching on and off ------------------------------------------------------------------------

async def test_switch_on_refused_while_the_old_one_is_on(hass, rw_tariff_with_old):
    with pytest.raises(OldStillOn) as err:
        await async_enable_tariff(hass, rw_tariff_with_old.coordinator, turn_old_off=False)
    assert err.value.names == ["Electricity Tariff Switch"] and not rw_tariff_with_old.config.tariff.enabled


async def test_switch_on_turns_old_tariff_automation_off_and_takes_price_id(hass, rw_tariff_with_old, old_price_entity):
    await async_enable_tariff(hass, rw_tariff_with_old.coordinator, turn_old_off=True)
    await hass.async_block_till_done()
    assert hass.states.get("automation.electricity_tariff_switch").state == "off"
    reg = er.async_get(hass)
    assert reg.async_get("sensor.electricity_price").platform == "roomwise"
    assert reg.async_get("sensor.electricity_price_template").platform == "template"
    assert hass.states.get("sensor.electricity_price").state == "4.32"


async def test_switch_off_gives_the_id_back_and_turns_the_old_one_on(hass, rw_tariff_with_old, old_price_entity):
    co = rw_tariff_with_old.coordinator
    await async_enable_tariff(hass, co, turn_old_off=True)
    await async_disable_tariff(hass, co, turn_old_on=True)
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    assert reg.async_get("sensor.electricity_price").platform == "template"
    assert reg.async_get_entity_id("sensor", "roomwise", "roomwise_tariff_price") == "sensor.electricity_price_2"
    assert hass.states.get("automation.electricity_tariff_switch").state == "on"
    assert hass.states.get("sensor.electricity_price_2").state == "unavailable"
    assert rw_tariff_with_old.config.taken_ids == {}


async def test_old_one_on_again_pauses_the_tariff(hass, rw_tariff_with_old):
    co = rw_tariff_with_old.coordinator
    await async_enable_tariff(hass, co, turn_old_off=True)
    await set_state(hass, OLD_AUTOMATION.id, "on")
    t = rw_tariff_with_old.config.tariff
    assert not t.enabled and t.paused_reason == "old_on"
    assert hass.states.get("sensor.electricity_tariff").state == "unavailable"
    assert [p.title for p in problems_now(hass)] == ["Electricity tariff paused"]


async def test_yaml_price_entity_asks_to_remove_it(hass, rw_tariff_with_old):
    hass.states.async_set("sensor.electricity_price", "4.32")      # a template sensor written in YAML
    await async_enable_tariff(hass, rw_tariff_with_old.coordinator, turn_old_off=True)
    await hass.async_block_till_done()
    assert "Remove ‘sensor.electricity_price’ from your YAML, then take it over" in [p.title for p in problems_now(hass)]


async def test_overlap_refused(hass, hass_ws_client, hass_admin_user, rw):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": OVERLAPPING}))["result"]
    assert r["errors"]["zones"][0].endswith("Every minute belongs to one zone.")
    assert rw.config.tariff.zones == ()


async def test_save_and_get(hass, hass_ws_client, hass_admin_user, rw_tariff_on):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    house = {"zones": [NIGHT.to_dict(), DAY.to_dict()], "meters": list(METERS), "currency": "UAH"}
    assert (await ask(ws, {"type": "roomwise/tariff/save", "tariff": house}))["result"] == {"ok": True}
    got = (await ask(ws, {"type": "roomwise/tariff/get"}))["result"]
    assert got["now"] == {"zone": "Night", "price": 4.32, "until": "07:00", "next": "Day", "next_price": 7.2}
    assert [b["zone"] for b in got["bars"]] == ["Night", "Day", "Night"] and got["tariff"]["enabled"] is True
    assert {e["id"] for e in got["entities"]} == {"sensor.electricity_tariff", "sensor.electricity_price",
                                                 "binary_sensor.night_tariff"}


async def test_get_gives_the_page_its_words(hass, hass_ws_client, hass_admin_user, rw_tariff_on, meters):
    """Settings › Electricity tariff: each zone's times in words, what's wrong, where now is on the
    day's bar, which zone is the night one, and the meters' names for their chips."""
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    got = (await ask(ws, {"type": "roomwise/tariff/get"}))["result"]
    assert got["zone_words"] == ["every day 23:00–07:00", "every day, the rest of the time"]
    assert got["check"] == [] and got["night"] == "Night"
    assert 0 <= got["now_pct"] < 100
    assert got["meter_names"] == {"select.washer_monthly": "Washer Monthly", "select.dryer_monthly": "Dryer Monthly"}


async def test_switching_on_over_the_websocket_asks_about_the_old_one(hass, hass_ws_client, hass_admin_user,
                                                                      rw_tariff_with_old):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/tariff/enable"})
    assert r["error"]["code"] == "old_on" and r["error"]["names"] == ["Electricity Tariff Switch"]
    r = await ask(ws, {"type": "roomwise/tariff/enable", "turn_old_off": True})
    assert r["result"] == {"ok": True} and rw_tariff_with_old.config.tariff.enabled


async def test_import_offers_the_old_tariff_automation(hass, hass_storage, freezer, tmp_path):
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([TARIFF_CONFIG], sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", "1000000000401",
                                           suggested_object_id="electricity_tariff_switch")
    freezer.move_to(T0)
    rw = await start(hass)
    t = rw.config.tariff
    assert t.replaces == (OLD_AUTOMATION,) and t.meters == ("select.washing_machine_monthly",
                                                             "select.drying_machine_monthly")
    assert not t.enabled


# --- Engine I4: a Tariff sync never runs alongside the tariff on the same meters ------------------

async def test_a_tariff_sync_on_the_tariffs_meters_wont_switch_on_while_the_tariff_is_on(hass, hass_storage, freezer):
    from custom_components.roomwise.model import Automation as _A
    from custom_components.roomwise.moving import async_enable as enable
    from custom_components.roomwise.recipes import new_from_recipe
    from homeassistant.exceptions import HomeAssistantError

    s = new_from_recipe("tariff", None, {"source": "binary_sensor.night_tariff", "selects": [METERS[0]]}, "Tariff sync")
    other = new_from_recipe("tariff", None, {"source": "binary_sensor.night_tariff", "selects": ["select.other_meter"]},
                            "Other sync")
    tariff_storage(hass_storage, Tariff(True, (NIGHT, DAY), METERS),
                   _A(s.id, s.name, enabled=False, recipe=s.recipe), _A("other_sync", other.name, enabled=False, recipe=other.recipe))
    freezer.move_to(T0)
    rt = await start(hass)
    with pytest.raises(HomeAssistantError, match="Electricity tariff"):
        await enable(hass, rt.coordinator, s.id, turn_old_off=True)
    assert not rt.config.automations[s.id].enabled
    await enable(hass, rt.coordinator, "other_sync", turn_old_off=False)   # other meters: fine
    assert rt.config.automations["other_sync"].enabled
