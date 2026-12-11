"""Serve and register the Roomwise page: a sidebar panel, admin only."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PAGE_COMPONENT, PAGE_MODULE_URL, PAGE_URL_PATH


async def async_setup_page_assets(hass: HomeAssistant) -> None:
    """The page's files and its module: once a Home Assistant run (a static path can't be registered twice)."""
    if hass.data.get(f"{DOMAIN}_page"):
        return
    static_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/{DOMAIN}/frontend", str(static_dir), True)]
    )
    frontend.add_extra_js_url(hass, PAGE_MODULE_URL)
    hass.data[f"{DOMAIN}_page"] = True


def async_register_page(hass: HomeAssistant) -> None:
    frontend.async_register_built_in_panel(
        hass, PAGE_COMPONENT, sidebar_title="Roomwise", sidebar_icon="mdi:home-automation",
        frontend_url_path=PAGE_URL_PATH, require_admin=True,
    )


def async_unregister_page(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PAGE_URL_PATH)
