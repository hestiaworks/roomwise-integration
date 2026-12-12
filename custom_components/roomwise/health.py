"""The health sensor: `binary_sensor.roomwise_problems`, on while anything is on the Problems list.

Its attributes: `count` (how many), `automations` (their names, in the list's order; "Roomwise" for
the house's own: Pause all, the tariff, MQTT, a recipe file, a failed call), `since` (the earliest
problem's own time, else when the list became non-empty). It sits under the device "Roomwise", as a
house-level helper (`HelperHub` provider). The list is worked out once per change of the
coordinator (and once a minute: a sensor becomes stuck with nothing happening).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from . import view
from .blocks.base import HelperValue
from .helper_specs import HOUSE_DEVICE, HelperSpec
from .helpers import HOUSE_NAME, Provider

_LOGGER = logging.getLogger(__name__)

KEY = "problems"
UNIQUE_ID = "roomwise_problems"
OBJECT_ID = "roomwise_problems"
NAME = "Roomwise problems"
EVERY = timedelta(minutes=1)


class Health:
    def __init__(self, co) -> None:
        self.co = co
        self._found: list | None = None
        self._since: datetime | None = None
        self._unsub: Callable[[], None] | None = None
        co.async_add_listener(self.invalidate)
        co.helpers.add_provider(HOUSE_DEVICE, Provider(self.specs, self.value))

    def specs(self) -> list[HelperSpec]:
        return [HelperSpec(HOUSE_DEVICE, KEY, "binary_sensor", NAME, OBJECT_ID, "", KEY, False, True,
                           device_class="problem", unit=None, state_class=None, options=(), uid=UNIQUE_ID)]

    def start(self) -> None:
        self._unsub = async_track_time_interval(self.co.hass, self._tick, EVERY)

    def stop(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None

    @callback
    def _tick(self, _now: datetime) -> None:
        self.invalidate()
        self.co.helpers.sync()

    @callback
    def invalidate(self) -> None:
        self._found = None

    def problems(self) -> list:
        if self._found is None:
            now = dt_util.utcnow()
            try:
                self._found = view.problem_list(self.co, now)
            except Exception:  # noqa: BLE001 - the health sensor must never stop the engine
                _LOGGER.exception("Roomwise: working out the problems for the health sensor failed")
                self._found = []
            if not self._found:
                self._since = None
            elif self._since is None:
                self._since = now
        return self._found

    def value(self, key: str) -> HelperValue | None:
        if key != KEY:
            return None
        found = self.problems()
        names: list[str] = []
        for p in found:
            a = self.co.config.automations.get(p.automation_id) if p.automation_id else None
            name = a.name if a is not None else HOUSE_NAME
            if name not in names:
                names.append(name)
        since = min((p.since for p in found if p.since is not None), default=None) or self._since
        return HelperValue(bool(found), {"count": len(found), "automations": names,
                                         "since": since.isoformat() if since is not None else None})
