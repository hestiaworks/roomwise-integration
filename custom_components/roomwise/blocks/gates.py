"""Sensor gates: does a sensor reading count as someone there? Pure module.

Task 11 replaces `present` with the stuck guard and adds the distance filter.
"""

from __future__ import annotations

from datetime import datetime

from ..house import HouseSettings
from .base import Reading


def present(r: Reading | None, now: datetime, house: HouseSettings) -> bool:
    """`on` counts as someone there; `off`, `unavailable`, `unknown` and no reading do not."""
    return r is not None and r.state == "on"
