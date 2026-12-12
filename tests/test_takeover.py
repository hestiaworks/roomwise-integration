"""Taking over an old entity's id (`takeover.py`): interrupted, impossible or failing, never two
entities on one id and never an id lost. Made-up ids throughout."""

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise.takeover import async_finish_pending, async_give_back, async_take

from .conftest import config_storage, start
from .test_helpers import COUNT, counter_automation, rw_counter, test_blocks, write_recipe, COUNTER_YAML  # noqa: F401

OLD = "sensor.washer_cycle"
OWN_UID = "roomwise_hall_counter_count"


@pytest.fixture
def old_registry_entity(hass):
    """The old entity: another integration's, in the registry."""
    return er.async_get(hass).async_get_or_create("sensor", "test_old", "washer-1", suggested_object_id="washer_cycle")


@pytest.fixture
def yaml_state_only(hass):
    hass.states.async_set("sensor.yaml_only", "12")


@pytest.fixture
def failing_rename(monkeypatch):
    """The registry refuses to give Roomwise's entity the taken id."""
    real = er.EntityRegistry.async_update_entity

    def update(self, entity_id, **kwargs):
        if kwargs.get("new_entity_id") == OLD and entity_id != f"{OLD}_test_old":
            raise HomeAssistantError("refused")
        return real(self, entity_id, **kwargs)

    monkeypatch.setattr(er.EntityRegistry, "async_update_entity", update)


def _where(hass):
    reg = er.async_get(hass)
    return reg.async_get_entity_id("sensor", "roomwise", OWN_UID), reg.async_get_entity_id("sensor", "test_old", "washer-1")


async def test_take_and_give_back(hass, rw_counter, old_registry_entity):
    co = rw_counter.coordinator
    assert await async_take(hass, co, "hall_counter", "count", "sensor", OWN_UID, OLD) == "done"
    assert _where(hass) == (OLD, f"{OLD}_test_old")
    assert rw_counter.config.taken_ids == {"hall_counter": {"count": {"own": COUNT, "old": OLD}}}
    await async_give_back(hass, co, "hall_counter", "count")
    assert _where(hass) == (COUNT, OLD) and rw_counter.config.taken_ids == {}


async def test_takeover_finishes_after_restart(hass, hass_storage, freezer, old_registry_entity):
    # the record was saved and the old one parked; Home Assistant stopped before Roomwise's was renamed
    er.async_get(hass).async_update_entity(OLD, new_entity_id=f"{OLD}_test_old")
    write_recipe(hass, "counter", COUNTER_YAML)
    config_storage(hass_storage, counter_automation())
    hass_storage["roomwise"]["data"]["taken_ids"] = {"hall_counter": {"count": {"own": COUNT, "old": OLD}}}
    rt = await start(hass)
    assert er.async_get(hass).async_get(OLD).platform == "roomwise"
    assert _where(hass) == (OLD, f"{OLD}_test_old") and rt.config.taken_ids["hall_counter"]["count"]["old"] == OLD


async def test_give_back_finishes_after_restart(hass, rw_counter, old_registry_entity):
    co = rw_counter.coordinator
    await async_take(hass, co, "hall_counter", "count", "sensor", OWN_UID, OLD)
    # giving back began (Roomwise's renamed back) and stopped there
    reg = er.async_get(hass)
    rw_counter.config.taken_ids["hall_counter"]["count"]["back"] = True
    reg.async_update_entity(OLD, new_entity_id=COUNT)
    await async_finish_pending(hass, co)
    assert _where(hass) == (COUNT, OLD) and rw_counter.config.taken_ids == {}


async def test_old_without_registry_entry_asks_to_remove_it(hass, rw_counter, yaml_state_only):
    assert await async_take(hass, rw_counter.coordinator, "hall_counter", "count", "sensor",
                            OWN_UID, "sensor.yaml_only") == "needs_removal"
    assert rw_counter.config.taken_ids == {} and hass.states.get(COUNT) is not None


async def test_a_free_id_is_simply_taken(hass, rw_counter):
    assert await async_take(hass, rw_counter.coordinator, "hall_counter", "count", "sensor",
                            OWN_UID, "sensor.gone_meanwhile") == "done"
    assert er.async_get(hass).async_get("sensor.gone_meanwhile").unique_id == OWN_UID
    await async_give_back(hass, rw_counter.coordinator, "hall_counter", "count")
    assert er.async_get(hass).async_get(COUNT).unique_id == OWN_UID


async def test_failed_takeover_gives_back(hass, rw_counter, old_registry_entity, failing_rename):
    with pytest.raises(HomeAssistantError):
        await async_take(hass, rw_counter.coordinator, "hall_counter", "count", "sensor", OWN_UID, OLD)
    assert er.async_get(hass).async_get(OLD).platform == "test_old"
    assert _where(hass) == (COUNT, OLD) and rw_counter.config.taken_ids == {}
