"""The Roomwise page: an admin-only sidebar panel, its module served with a cache key."""

import json
from pathlib import Path

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_PANELS

from custom_components.roomwise import const, runtime_of
from custom_components.roomwise.page import page_source

ROOT = Path(__file__).resolve().parents[1] / "custom_components/roomwise"


def _manifest() -> dict:
    return json.loads((ROOT / "manifest.json").read_text())


def test_cache_key_follows_manifest():
    assert const.PAGE_MODULE_URL == f"/roomwise/page.js?v={_manifest()['version']}"


def test_defines_panel_element():
    assert '"ha-panel-roomwise-page"' in page_source()


async def test_registered_admin_only(hass, rw):
    panel = hass.data[DATA_PANELS]["roomwise"]
    assert (panel.component_name, panel.require_admin, panel.sidebar_title, panel.sidebar_icon) == (
        "roomwise-page", True, "Roomwise", "mdi:home-automation")
    assert const.PAGE_MODULE_URL in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_removed_on_unload_and_back_on_setup(hass, rw):
    entry = runtime_of(hass).entry
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert "roomwise" not in hass.data[DATA_PANELS]
    # set up again in the same run: the static path is not registered twice
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert "roomwise" in hass.data[DATA_PANELS]


async def test_page_module_and_fonts_served(hass, rw, hass_client):
    client = await hass_client()
    res = await client.get(const.PAGE_MODULE_URL)
    assert res.status == 200
    assert 'customElements.define("ha-panel-roomwise-page"' in await res.text()
    assert (await client.get("/roomwise/frontend/fonts/barlow-400.woff2")).status == 200


def test_fonts_are_the_shared_ones():
    names = sorted(p.name for p in (ROOT / "frontend/fonts").iterdir())
    assert {"barlow-400.woff2", "barlow-500.woff2", "barlow-600.woff2", "barlow-700.woff2",
            "roboto-mono-latin.woff2", "OFL.txt"} <= set(names)
    bp = ROOT.parents[2] / "backup-power-integration/custom_components/backup_power/frontend/fonts"
    if bp.exists():  # the sibling is only there on a development machine
        # the shared faces; the Cyrillic subsets, OFL.txt (Roboto's line) and README.md are Roomwise's own
        for n in ("barlow-400.woff2", "barlow-500.woff2", "barlow-600.woff2", "barlow-700.woff2", "roboto-mono-latin.woff2"):
            assert (ROOT / "frontend/fonts" / n).read_bytes() == (bp / n).read_bytes(), n
