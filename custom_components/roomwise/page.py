"""Serve and register the Roomwise page: a sidebar panel, admin only."""

from __future__ import annotations

from pathlib import Path

from aiohttp import web
from homeassistant.components import frontend
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.components.http.static import CACHE_HEADERS
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PAGE_COMPONENT, PAGE_MODULE_URL, PAGE_URL_PATH

PARTS_DIR = Path(__file__).parent / "frontend" / "page"


def page_parts() -> list[Path]:
    """The page's fragments, in the order they are joined (names start with two digits)."""
    return sorted(PARTS_DIR.glob("*.js"), key=lambda p: p.name)


def page_source() -> str:
    """The page's script: the fragments' text joined with nothing in between."""
    return "".join(p.read_bytes().decode("utf-8") for p in page_parts())


class RoomwisePageView(HomeAssistantView):
    """The joined page script, cached like Home Assistant's own static files."""

    url = f"/{DOMAIN}/page.js"
    name = f"{DOMAIN}:page"
    requires_auth = False

    def __init__(self, source: str) -> None:
        self._body = source.encode("utf-8")

    async def get(self, request: web.Request) -> web.Response:
        return web.Response(
            body=self._body, content_type="application/javascript", charset="utf-8", headers=CACHE_HEADERS
        )


async def async_setup_page_assets(hass: HomeAssistant) -> None:
    """The page's files and its module: once a Home Assistant run (a static path can't be registered twice)."""
    if hass.data.get(f"{DOMAIN}_page"):
        return
    static_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/{DOMAIN}/frontend", str(static_dir), True)]
    )
    source = await hass.async_add_executor_job(page_source)
    hass.http.register_view(RoomwisePageView(source))
    frontend.add_extra_js_url(hass, PAGE_MODULE_URL)
    hass.data[f"{DOMAIN}_page"] = True


def async_register_page(hass: HomeAssistant) -> None:
    frontend.async_register_built_in_panel(
        hass, PAGE_COMPONENT, sidebar_title="Roomwise", sidebar_icon="mdi:home-automation",
        frontend_url_path=PAGE_URL_PATH, require_admin=True,
    )


def async_unregister_page(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PAGE_URL_PATH)
