"""One entry, no fields."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roomwise import runtime_of
from custom_components.roomwise.const import DOMAIN


async def test_single_entry(hass):
    r = await hass.config_entries.flow.async_init("roomwise", context={"source": "user"})
    assert r["type"] == "form" and r["step_id"] == "user"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] == "create_entry" and r["title"] == "Roomwise"
    r2 = await hass.config_entries.flow.async_init("roomwise", context={"source": "user"})
    assert r2["type"] == "abort" and r2["reason"] == "single_instance_allowed"


async def test_asks_once_whether_to_copy_the_old_automations(hass):
    """Owner's decision: one checkbox, off by default, kept in the entry's data."""
    r = await hass.config_entries.flow.async_init("roomwise", context={"source": "user"})
    [key] = r["data_schema"].schema
    assert str(key) == "import_old" and key.default() is False
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"import_old": True})
    assert r["type"] == "create_entry" and r["data"] == {"import_old": True}


def test_the_checkbox_is_worded_in_strings_and_translations():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "custom_components/roomwise"
    for f in ("strings.json", "translations/en.json"):
        data = json.loads((root / f).read_text())["config"]["step"]["user"]["data"]
        assert data == {"import_old": "Copy my existing automations and Gentle Cover rooms (switched off)"}, f


async def test_setup_and_unload_store_runtime(hass: HomeAssistant):
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Roomwise")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert runtime_of(hass) is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert runtime_of(hass) is None
