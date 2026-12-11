"""Roomwise: room-by-room automations for Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN


@dataclass
class Runtime:
    """What a loaded entry holds; later tasks add the fields."""


def runtime_of(hass: HomeAssistant) -> Runtime | None:
    runtimes = hass.data.get(DOMAIN, {})
    return next(iter(runtimes.values()), None)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = Runtime()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
