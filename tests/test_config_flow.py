"""One entry, no fields."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roomwise import runtime_of
from custom_components.roomwise.const import DOMAIN


async def test_single_entry(hass):
    r = await hass.config_entries.flow.async_init("roomwise", context={"source": "user"})
    assert r["type"] == "create_entry" and r["title"] == "Roomwise"
    r2 = await hass.config_entries.flow.async_init("roomwise", context={"source": "user"})
    assert r2["type"] == "abort" and r2["reason"] == "single_instance_allowed"


async def test_setup_and_unload_store_runtime(hass: HomeAssistant):
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Roomwise")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert runtime_of(hass) is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert runtime_of(hass) is None
