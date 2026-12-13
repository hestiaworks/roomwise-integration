"""Sensor gates: does a sensor reading count as someone there? Pure module.

Stuck guard: a sensor saying `on` with no report for `guard_min` minutes is
treated as clear. Distance filter (motion-light blueprint parity): presence counts
only within a maximum distance, and distance ranges pick extra lights. A distance
sensor without a value never blocks presence; a distance of exactly 0 means nobody
is seen (an mmWave sensor sets it when presence goes off, and its first real reading
comes after presence turns on): it is no reading at all, neither within nor beyond.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta

from ..house import HouseSettings
from .base import Reading

# Centimetres per unit, as the blueprint converts; an unknown unit is taken as cm.
_CM = {"mm": 0.1, "cm": 1, "m": 100, "km": 100000, "in": 2.54, "ft": 30.48, "yd": 91.44, "mi": 160934.4}


def to_cm(value: float, unit: str | None) -> float:
    return round(float(value) * _CM.get(unit or "", 1), 6)


def _cms(distances: Mapping[str, Reading | None]) -> tuple[list[float], bool]:
    """The readings in cm (a 0 is "nobody seen" and left out), and whether any sensor had no value."""
    out: list[float] = []
    silent = False
    for r in distances.values():
        v = r.number() if r is not None else None
        if v is None:
            silent = True
        elif v != 0:
            out.append(to_cm(v, r.attrs.get("unit_of_measurement")))
    return out, silent


def within(distances: Mapping[str, Reading | None], max_m: float | None) -> bool | None:
    """True if any sensor reads within `max_m` (or the limit is off: None or 0);
    None if none does but one has no value, or there is no sensor (that counts); False
    otherwise, a sensor reading 0 ("nobody") included."""
    if not max_m:
        return True
    cms, silent = _cms(distances)
    limit = to_cm(max_m, "m")
    if any(v <= limit for v in cms):
        return True
    return None if silent or not distances else False


def nobody(r: Reading | None) -> bool:
    """A distance reading of exactly 0: no target seen."""
    return r is not None and r.number() == 0


def in_range(distances: Mapping[str, Reading | None], from_m: float, to_m: float) -> bool:
    """True if any sensor reads between `from_m` and `to_m`, both included (0 is nobody: never)."""
    lo, hi = to_cm(from_m, "m"), to_cm(to_m, "m")
    return any(lo <= v <= hi for v in _cms(distances)[0])


def stuck(r: Reading, now: datetime, guard_min: int) -> bool:
    """`on` with its last report `guard_min` minutes old or older."""
    return (r.state == "on" and r.reported is not None
            and now - r.reported >= timedelta(minutes=guard_min))


def stuck_at(r: Reading | None, house: HouseSettings) -> datetime | None:
    """When an `on` reading becomes stuck (None: not `on`, never reported, or the guard is off)."""
    if r is None or r.state != "on" or r.reported is None or not house.guard:
        return None
    return r.reported + timedelta(minutes=house.guard_min)


def present(r: Reading | None, now: datetime, house: HouseSettings) -> bool:
    """`on` counts as someone there, unless stuck while the guard is on;
    `off`, `unavailable`, `unknown` and no reading do not."""
    if r is None or r.state != "on":
        return False
    return not (house.guard and stuck(r, now, house.guard_min))
