"""Moving over from Appliance Cycle: its entries imported (into the automation that reads the entry's
sensor, else a new one, switched off), and switching on taking over its sensor's entity id with the
cycle running now picked up. Made-up ids and entry ids throughout.

Appliance Cycle itself is a stand-in here: a config entry whose sensor shows the state and
attributes a test gives it (`OLD_STATES`), at the entity id Appliance Cycle gives it.
"""

from dataclasses import replace

import pytest
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntryDisabler, ConfigFlow
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    MockPlatform,
    mock_config_flow,
    mock_integration,
    mock_platform,
)

from custom_components.roomwise.importer import appliance_cycle_form, appliance_cycle_imports
from custom_components.roomwise.model import Automation, RecipeLink, Replaced
from custom_components.roomwise.moving import async_disable, async_enable, switch_on_words
from custom_components.roomwise.recipes import ensure_library, new_from_recipe

from .blocktest import T0
from .conftest import config_storage, start

WASHER_ENTRY = "01JAPPLIANCE0000000000000"
DRYER_ENTRY = "01JAPPLIANCE0000000000002"
CYCLE = "sensor.washing_machine_cycle"
POWER = "sensor.washer_plug_power"
ENERGY = "sensor.washer_plug_energy"
OLD_STARTED_AT = "2026-12-11T00:42:00+02:00"
OPTIONS = {"power_sensor": POWER, "energy_sensor": ENERGY, "start_power": 10, "start_duration": 2,
           "idle_power": 5, "finish_duration": 3, "finished_timeout": 60, "rearm_lockout": 5}
OLD_STATES: dict[str, tuple[str, dict]] = {}


class OldCycle(SensorEntity):
    """Appliance Cycle's sensor, as far as Roomwise sees it."""

    _attr_should_poll = False

    def __init__(self, entry) -> None:
        self._attr_unique_id = entry.entry_id
        self._attr_name = entry.title
        self._entry_id = entry.entry_id

    @property
    def native_value(self):
        return OLD_STATES.get(self._entry_id, ("idle", {}))[0]

    @property
    def extra_state_attributes(self):
        return OLD_STATES.get(self._entry_id, ("idle", {}))[1]


class _Flow(ConfigFlow):
    VERSION = 1


@pytest.fixture
def appliance_cycle(hass):
    async def setup_entry(hass, entry):
        await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
        return True

    async def unload_entry(hass, entry):
        return await hass.config_entries.async_unload_platforms(entry, ["sensor"])

    async def setup_sensor(hass, entry, add):
        add([OldCycle(entry)])

    mock_integration(hass, MockModule("appliance_cycle", async_setup_entry=setup_entry, async_unload_entry=unload_entry))
    mock_platform(hass, "appliance_cycle.config_flow")
    mock_platform(hass, "appliance_cycle.sensor", MockPlatform(async_setup_entry=setup_sensor))
    OLD_STATES.clear()
    with mock_config_flow("appliance_cycle", _Flow):
        yield


async def _entry(hass, entry_id: str, title: str, object_id: str, options: dict):
    entry = MockConfigEntry(domain="appliance_cycle", entry_id=entry_id, title=title, options=options)
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("sensor", "appliance_cycle", entry_id, suggested_object_id=object_id,
                                           config_entry=entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def washer_entry(hass, appliance_cycle):
    hass.states.async_set(POWER, "3", {"unit_of_measurement": "W"})
    hass.states.async_set(ENERGY, "12.5", {"unit_of_measurement": "kWh"})
    return await _entry(hass, WASHER_ENTRY, "Washing machine", "washing_machine_cycle", OPTIONS)


@pytest.fixture
async def washer_entry_running(hass, appliance_cycle):
    OLD_STATES[WASHER_ENTRY] = ("running", {"started_at": OLD_STARTED_AT, "finished_at": None,
                                            "energy_kwh": 0.42, "cost": 1.81})
    hass.states.async_set(POWER, "1840", {"unit_of_measurement": "W"})
    hass.states.async_set(ENERGY, "12.5", {"unit_of_measurement": "kWh"})
    return await _entry(hass, WASHER_ENTRY, "Washing machine", "washing_machine_cycle", OPTIONS)


@pytest.fixture
async def dryer_entry(hass, appliance_cycle):
    return await _entry(hass, DRYER_ENTRY, "Dryer", "dryer_cycle",
                        {**OPTIONS, "power_sensor": "sensor.dryer_plug_power", "energy_sensor": "sensor.dryer_plug_energy"})


def washer_notify(enabled: bool = True) -> Automation:
    """0.1's import of the old "Washing machine notify": reads the Appliance Cycle sensor."""
    form = {"cycle_sensor": CYCLE, "appliance_name": "Washing machine", "notify_targets": ["notify.phone"],
            "notify_start": True, "notify_finish": True}
    return Automation("washing_machine", "Washing machine", enabled=enabled, recipe=RecipeLink("appliance", 1, form),
                      replaces=(Replaced("automation", "automation.washing_machine_notify", "Washing machine notify"),))


@pytest.fixture
async def rw_with_washer_notify(hass, hass_storage, freezer, washer_entry):
    config_storage(hass_storage, washer_notify())
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_washer(hass, hass_storage, freezer, washer_entry_running):
    """Roomwise started with the washer's entry there: imported, switched off."""
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_washer_taken_over(hass, rw_washer):
    await async_enable(hass, rw_washer.coordinator, "washing_machine", turn_old_off=True)
    await hass.async_block_till_done()
    return rw_washer


# --- Pure: the form and what is imported ---------------------------------------------------------

def test_appliance_cycle_form_maps_its_options():
    ensure_library()
    form = appliance_cycle_form("Washing machine", {**OPTIONS, "price_sensor": "sensor.price"})
    assert form == {"power": POWER, "energy": ENERGY, "price": "sensor.price", "start_w": 10, "start_min": 2,
                    "idle_w": 5, "finish_min": 3, "finished_min": 60, "lockout_min": 5,
                    "appliance_name": "Washing machine", "own_cycle": False}


def test_imports_merge_or_make_one():
    ensure_library()
    entries = [{"entry_id": WASHER_ENTRY, "title": "Washing machine", "options": OPTIONS},
               {"entry_id": DRYER_ENTRY, "title": "Dryer", "options": OPTIONS}]
    sensor_of = {WASHER_ENTRY: CYCLE, DRYER_ENTRY: "sensor.dryer_cycle"}
    new, updates = appliance_cycle_imports(entries, {"washing_machine": washer_notify()}, sensor_of, lambda _: None)
    assert list(updates) == ["washing_machine"]
    assert updates["washing_machine"]["form"]["power"] == POWER
    assert updates["washing_machine"]["form"]["notify_targets"] == ["notify.phone"]  # kept
    assert Replaced("appliance_cycle", WASHER_ENTRY, "Appliance Cycle · Washing machine") in updates["washing_machine"]["replaces"]
    (dryer,) = new
    a = dryer.automation
    assert (a.id, a.name, a.enabled, a.recipe.form["cycle_sensor"], a.recipe.form["own_cycle"]) == (
        "dryer", "Dryer", False, "sensor.dryer_cycle", False)
    assert a.replaces == (Replaced("appliance_cycle", DRYER_ENTRY, "Appliance Cycle · Dryer"),)


def test_a_merge_keeps_an_empty_name_empty():
    """Engine M6: a 0.1 automation with no name of its own keeps none (its notices' words stay)."""
    ensure_library()
    a = washer_notify()
    form = {**a.recipe.form, "appliance_name": ""}
    a = replace(a, recipe=RecipeLink("appliance", 1, form))
    _new, updates = appliance_cycle_imports([{"entry_id": WASHER_ENTRY, "title": "Washer", "options": OPTIONS}],
                                            {"washing_machine": a}, {WASHER_ENTRY: CYCLE}, lambda _: None)
    assert updates["washing_machine"]["form"]["appliance_name"] == ""


def test_new_from_recipe_detects_itself():
    ensure_library()
    a = new_from_recipe("appliance", None, {"power": "sensor.p", "appliance_name": "Dryer"}, "Dryer")
    assert a.recipe.form["own_cycle"] is True


def test_switch_on_words_as_drawn():
    a = replace(washer_notify(), replaces=(
        Replaced("appliance_cycle", WASHER_ENTRY, "Appliance Cycle · Washing machine"),
        Replaced("automation", "automation.washing_machine_notify", "Washing machine notify")))
    words = switch_on_words(a, CYCLE)
    assert words["question"] == (
        "Switch on Washing machine? This turns off the Appliance Cycle entry “Washing machine” and Roomwise takes over "
        "sensor.washing_machine_cycle. Same entity id, so its history, dashboards and other automations carry on. "
        "The cycle running now is picked up where it is.")
    assert words["foot"] == ("Replaces the Appliance Cycle entry “Washing machine” and the old automation "
                             "“Washing machine notify”")


# --- With Home Assistant ---------------------------------------------------------------------------

async def test_import_merges_into_the_automation_reading_its_sensor(hass, rw_with_washer_notify, washer_entry):
    a = rw_with_washer_notify.config.automations["washing_machine"]
    assert a.recipe.form["power"] == "sensor.washer_plug_power" and a.recipe.form["own_cycle"] is False
    assert Replaced("appliance_cycle", washer_entry.entry_id, "Appliance Cycle · Washing machine") in a.replaces
    # it keeps reading the old sensor, switched on, until a switch-on takes the sensor over
    assert a.enabled and a.paused_reason is None


async def test_entry_without_automation_becomes_one_switched_off(hass, rw, dryer_entry):
    (imp,) = (await rw.coordinator.async_import_appliance_cycles())[0]
    assert imp.automation.enabled is False and imp.automation.recipe.id == "appliance"
    assert (await rw.coordinator.async_import_appliance_cycles())[0] == []  # once


async def test_switch_on_takes_over_and_picks_up_running_cycle(hass, rw_washer, washer_entry_running):
    await async_enable(hass, rw_washer.coordinator, "washing_machine", turn_old_off=True)
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(washer_entry_running.entry_id).disabled_by is ConfigEntryDisabler.USER
    st = hass.states.get("sensor.washing_machine_cycle")
    assert er.async_get(hass).async_get("sensor.washing_machine_cycle").platform == "roomwise"
    assert st.state == "running" and st.attributes["started_at"] == OLD_STARTED_AT and st.attributes["energy_kwh"] == 0.42
    assert rw_washer.config.automations["washing_machine"].recipe.form["own_cycle"] is True


async def test_switch_on_asks_first(hass, rw_washer):
    from custom_components.roomwise.moving import OldStillOn

    with pytest.raises(OldStillOn):
        await async_enable(hass, rw_washer.coordinator, "washing_machine", turn_old_off=False)


async def test_switch_off_gives_cycle_id_back(hass, rw_washer_taken_over, washer_entry_running):
    await async_disable(hass, rw_washer_taken_over.coordinator, "washing_machine", turn_old_on=True)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("sensor.washing_machine_cycle").platform == "appliance_cycle"
    assert hass.config_entries.async_get_entry(WASHER_ENTRY).disabled_by is None
    assert rw_washer_taken_over.config.automations["washing_machine"].recipe.form["own_cycle"] is False


async def test_reenabled_entry_pauses_roomwise(hass, rw_washer_taken_over, washer_entry_running):
    await hass.config_entries.async_set_disabled_by(washer_entry_running.entry_id, None); await hass.async_block_till_done()
    assert rw_washer_taken_over.config.automations["washing_machine"].paused_reason == "old_on"
    assert er.async_get(hass).async_get("sensor.washing_machine_cycle").platform == "appliance_cycle"


async def test_its_own_cycle_and_monthly_energy_per_tariff_zone(hass, hass_storage, freezer):
    """A new Appliance automation on a plug: its cycle sensor and one monthly sensor per zone."""
    from custom_components.roomwise.tariff_zones import Tariff, Zone

    form = {"power": POWER, "energy": ENERGY, "appliance_name": "Dryer", "monthly": True}
    config_storage(hass_storage, Automation("dryer", "Dryer", enabled=True, recipe=RecipeLink("appliance", 2, form)))
    hass_storage["roomwise"]["data"]["tariff"] = Tariff(True, (Zone("Night", 4.32, every_day=(("23:00", "07:00"),)),
                                                              Zone("Day", 7.20, rest=True))).to_dict()
    hass.states.async_set(POWER, "3")
    hass.states.async_set(ENERGY, "10.0")
    freezer.move_to(T0)  # 01:00: the night zone
    await start(hass)
    hass.states.async_set(ENERGY, "10.25")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.dryer_cycle").state == "idle"
    night = hass.states.get("sensor.dryer_monthly_night")
    assert (night.state, night.attributes["unit_of_measurement"]) == ("0.25", "kWh")
    assert night.attributes["last_reset"] == "2026-12-01T00:00:00+02:00"
    assert hass.states.get("sensor.dryer_monthly_day").state == "0.0"


async def test_clearing_the_plug_gives_the_cycle_back_with_its_entry_on(hass, rw_washer_taken_over, washer_entry_running,
                                                                       hass_ws_client, hass_admin_user):
    """Re-review (engine M1): the cycle sensor removed on confirm gives its id back and enables the
    Appliance Cycle entry the takeover disabled, so the cycle is detected again."""
    from .test_websocket import ask, ws_now

    a = rw_washer_taken_over.config.automations["washing_machine"]
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    msg = {"type": "roomwise/automation/save", "automation_id": a.id, "form": {**dict(a.recipe.form), "power": None},
           "confirm": True}
    assert (await ask(ws, msg))["result"] == {"ok": True}
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("sensor.washing_machine_cycle").platform == "appliance_cycle"
    assert hass.config_entries.async_get_entry(WASHER_ENTRY).disabled_by is None
    after = rw_washer_taken_over.config.automations[a.id]
    assert after.recipe.form["own_cycle"] is False and after.enabled and after.paused_reason is None  # it reads it
