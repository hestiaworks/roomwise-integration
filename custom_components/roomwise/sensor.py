"""Sensors Roomwise makes: automations' helpers (`makes:` with `domain: sensor`) and the house's.

Each shows what its block works out (`HelperHub.value`); see `helpers.py`.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .helpers import HelperEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub = hass.data[DOMAIN][entry.entry_id].coordinator.helpers
    entry.async_on_unload(hub.attach("sensor", async_add_entities))


class RoomwiseHelperSensor(HelperEntity, SensorEntity):
    @property
    def device_class(self) -> str | None:
        return self.spec.device_class or ("enum" if self.spec.options else None)

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self.spec.unit

    @property
    def state_class(self) -> str | None:
        return self.spec.state_class

    @property
    def options(self) -> list[str] | None:
        return list(self.spec.options) if self.spec.options else None

    @property
    def native_value(self) -> Any:
        v = self._value()
        return v.state if v is not None else None
