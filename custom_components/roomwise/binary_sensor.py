"""Binary sensors Roomwise makes: automations' helpers (`makes:` with `domain: binary_sensor`) and
the house's (the electricity tariff's night tariff, the health sensor `roomwise_problems`). Each shows what
its block works out (`HelperHub.value`); see `helpers.py`.
"""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .helpers import HelperEntity

_ON = ("on", "true", "yes", "1")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub = hass.data[DOMAIN][entry.entry_id].coordinator.helpers
    entry.async_on_unload(hub.attach("binary_sensor", async_add_entities))


class RoomwiseHelperBinarySensor(HelperEntity, BinarySensorEntity):
    @property
    def device_class(self) -> str | None:
        return self.spec.device_class

    @property
    def is_on(self) -> bool | None:
        v = self._value()
        if v is None or v.state is None:
            return None
        return v.state if isinstance(v.state, bool) else str(v.state).lower() in _ON
