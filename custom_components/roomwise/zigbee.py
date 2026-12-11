"""Wall-switch presses from Zigbee2MQTT, through Home Assistant's MQTT.

A Zigbee2MQTT switch announces each of its clicks as an MQTT device trigger: type `action`,
subtype the payload (`single_left`, `double_right_down`, `hold_left`…), and the topic the
presses arrive on (`<base>/<friendly name>/action`). Roomwise reads the device's buttons from
those triggers and listens to the action topics itself, so a press reaches the coordinator
from inside the MQTT message callback — nothing in between waits.

Home Assistant forgets device triggers between starts and learns them again from MQTT
discovery after it connects, so the action topics are also picked up from the discovery
messages as they arrive (a switch is heard even when Roomwise started before discovery ran).
Home Assistant's MQTT client sends every subscription again after a reconnect.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .blocks.button import CLICKS, label_of  # noqa: F401 - label_of: pure, kept importable from here

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Click:
    button: str                                   # "Top left"
    click: Literal["single", "double", "long"]
    payload: str                                  # "single_left"
    label: str                                    # "Top left, single"


def _nothing() -> None:
    return None


_NOTHING: Callable[[], None] = _nothing


def _click_of(payload: str) -> Click | None:
    button, click = label_of(payload)
    if click not in CLICKS:
        return None
    return Click(button, click, payload, f"{button}, {click}")  # type: ignore[arg-type]


def _device_triggers(hass: HomeAssistant) -> list[Any]:
    """Home Assistant's MQTT device triggers of type `action` that have a topic."""
    if "mqtt" not in hass.config.components:
        return []
    try:
        from homeassistant.components.mqtt.models import DATA_MQTT

        found = hass.data[DATA_MQTT].device_triggers.values()
    except Exception:  # noqa: BLE001 - MQTT's insides moved or not set up: no buttons
        _LOGGER.debug("Roomwise: no MQTT device triggers", exc_info=True)
        return []
    return [t for t in found if t.type == "action" and t.topic]


def _topic_map(hass: HomeAssistant) -> dict[str, str]:
    return {t.topic: t.device_id for t in _device_triggers(hass)}


async def async_buttons(hass: HomeAssistant, device_id: str) -> tuple[str | None, list[Click]]:
    """The device's action topic and its clicks, from its MQTT device triggers."""
    topic: str | None = None
    clicks: list[Click] = []
    for t in _device_triggers(hass):
        if t.device_id != device_id:
            continue
        topic = topic or t.topic
        click = _click_of(t.subtype)
        if click is not None and click not in clicks:
            clicks.append(click)
    return topic, clicks


def switch_devices(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Every Zigbee2MQTT device with button clicks, for the switch picker: `{device_id, name,
    topic, area}` by name (`area`: the area's id, or None)."""
    reg = dr.async_get(hass)
    seen: dict[str, dict[str, Any]] = {}
    for t in _device_triggers(hass):
        if t.device_id in seen or _click_of(t.subtype) is None:
            continue
        device = reg.async_get(t.device_id)
        name = (device.name_by_user or device.name) if device is not None else None
        seen[t.device_id] = {"device_id": t.device_id, "name": name or t.device_id, "topic": t.topic,
                             "area": device.area_id if device is not None else None}
    return sorted(seen.values(), key=lambda d: d["name"].lower())


async def async_topic_to_device(hass: HomeAssistant) -> dict[str, str]:
    """Every known action topic → its device id (for the importer)."""
    return _topic_map(hass)


def _discovery_prefix(hass: HomeAssistant) -> str:
    entries = hass.config_entries.async_entries("mqtt")
    conf = {**entries[0].data, **entries[0].options} if entries else {}
    return str(conf.get("discovery_prefix") or "homeassistant")


class ButtonIntake:
    """Listens to Zigbee2MQTT action topics and hands each press on, there and then:
    `on_press(topic, payload, at)` runs inside the MQTT callback."""

    def __init__(self, hass: HomeAssistant, on_press: Callable[[str, str, datetime], None]) -> None:
        self.hass = hass
        self._on_press = on_press
        self._subs: dict[str, Callable[[], None]] = {}
        self._devices: dict[str, str] = {}             # topic → device id
        self._idents: dict[str, str] = {}              # topic → the device's discovery identifier
        self._listeners: dict[str, list[Callable[[Click], None]]] = {}
        self._discovery_unsub: Callable[[], None] | None = None
        self._stopped = False

    async def async_start(self) -> None:
        """Every action topic known now, and every one discovery announces from now on."""
        from homeassistant.components import mqtt

        prefix = _discovery_prefix(self.hass)
        unsub = await mqtt.async_subscribe(
            self.hass, f"{prefix}/device_automation/+/+/config", self._discovered, qos=0)
        if self._stopped:
            unsub()
            return
        self._discovery_unsub = unsub
        self._devices.update(_topic_map(self.hass))
        for topic in list(self._devices):
            await self.async_watch(topic)

    async def async_watch(self, topic: str) -> None:
        from homeassistant.components import mqtt

        if self._stopped or topic in self._subs:
            return
        self._subs[topic] = _NOTHING  # claimed while subscribing
        try:
            unsub = await mqtt.async_subscribe(self.hass, topic, self._message, qos=0)
        except BaseException:
            self._subs.pop(topic, None)
            raise
        if self._stopped or topic not in self._subs:
            unsub()  # stopped (or unwatched) while subscribing
            return
        self._subs[topic] = unsub

    @callback
    def watch_soon(self, topic: str) -> None:
        async def watch() -> None:
            try:
                await self.async_watch(topic)
            except Exception:  # noqa: BLE001 - one topic failing must not stop the others
                _LOGGER.warning("Roomwise: could not listen to %s", topic, exc_info=True)

        self.hass.async_create_task(watch())

    @callback
    def async_unwatch(self, topic: str) -> None:
        unsub = self._subs.pop(topic, None)
        if unsub is not None:
            unsub()

    @callback
    def stop(self) -> None:
        self._stopped = True
        for topic in list(self._subs):
            self.async_unwatch(topic)
        if self._discovery_unsub is not None:
            self._discovery_unsub()
            self._discovery_unsub = None

    @property
    def topics(self) -> frozenset[str]:
        return frozenset(self._subs)

    def device_of(self, topic: str) -> str | None:
        """The device presses on `topic` come from."""
        device = self._devices.get(topic)
        if device is None:
            self._devices.update(_topic_map(self.hass))
            device = self._devices.get(topic)
        if device is None and (ident := self._idents.get(topic)):
            entry = dr.async_get(self.hass).async_get_device(identifiers={("mqtt", ident)})
            device = entry.id if entry is not None else None
        return device

    @callback
    def listen(self, device_id: str, cb: Callable[[Click], None]) -> Callable[[], None]:
        """`cb(click)` for each press on the device (the Settings page's "press one on the wall")."""
        self._listeners.setdefault(device_id, []).append(cb)
        for topic, device in self._devices.items():
            if device == device_id and topic not in self._subs:
                self.watch_soon(topic)

        def remove() -> None:
            cbs = self._listeners.get(device_id, [])
            if cb in cbs:
                cbs.remove(cb)

        return remove

    @callback
    def _message(self, msg) -> None:
        if msg.retain:
            return  # an old message the broker kept, not a press
        payload = msg.payload.decode() if isinstance(msg.payload, bytes) else str(msg.payload)
        payload = payload.strip()
        if not payload:
            return  # Zigbee2MQTT clears the action after each press
        self._on_press(msg.topic, payload, dt_util.utcnow())
        if self._listeners and (device := self.device_of(msg.topic)) in self._listeners:
            click = _click_of(payload)
            if click is not None:
                for cb in list(self._listeners[device]):
                    cb(click)

    @callback
    def _discovered(self, msg) -> None:
        try:
            config = json.loads(msg.payload)
        except (TypeError, ValueError):
            return  # removed (empty) or not JSON
        if not isinstance(config, dict) or config.get("type") != "action" or not config.get("topic"):
            return
        topic = str(config["topic"])
        idents = (config.get("device") or {}).get("identifiers") or []
        if isinstance(idents, str):
            idents = [idents]
        if idents:
            self._idents[topic] = str(idents[0])
        if topic not in self._subs:
            self.watch_soon(topic)
