"""Cycle detection: idle → running → finished → idle. Pure module.

Moved into Roomwise from the Appliance Cycle module's `detector.py`, unchanged but for this
docstring and `next_check` at the end: the Appliance block (`blocks/appliance.py`) feeds it the
plug's readings and asks `next_check` when to look again.

A cycle starts after power stays above the start power for the start
duration and finishes after it stays below the idle power for the finish
duration. Energy and cost add up from the plug's energy counter at the
price valid when each kWh was used.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

IDLE = "idle"
RUNNING = "running"
FINISHED = "finished"
STATES = [IDLE, RUNNING, FINISHED]

# Counter steps this large are glitches or a replaced plug, not usage.
MAX_ENERGY_STEP = 5.0


@dataclass(frozen=True)
class Settings:
    start_power: float  # W
    start_duration: float  # min
    idle_power: float  # W
    finish_duration: float  # min
    finished_timeout: float  # min
    rearm_lockout: float  # min
    has_price: bool


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _datetime(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value is not None else None


def _float(value: Any) -> float | None:
    return float(value) if value is not None else None


class CycleDetector:
    def __init__(self, settings: Settings, snapshot: dict[str, Any] | None = None) -> None:
        self.settings = settings
        self.state = IDLE
        self.started_at: datetime | None = None
        self.finished_at: datetime | None = None
        self.energy_kwh: float | None = None
        self.cost: float | None = None
        # The latest power reading; None until the first one and while the
        # plug is unavailable, which freezes the state.
        self._power: float | None = None
        # Since when power has continuously been above start / below idle.
        self._busy_since: datetime | None = None
        self._quiet_since: datetime | None = None
        self._last_energy: float | None = None
        if snapshot:
            self._restore(snapshot)

    def power(self, watts: float | None, now: datetime) -> None:
        """A new power reading; None while the plug is unavailable."""
        self._power = watts
        if watts is not None:
            s = self.settings
            self._busy_since = (self._busy_since or now) if watts > s.start_power else None
            self._quiet_since = (self._quiet_since or now) if watts < s.idle_power else None
        self._evaluate(now)

    def energy(self, kwh: float | None, price: float | None, now: datetime) -> None:
        """A new energy counter reading and the price valid right now.

        Only steps between two readings inside one running cycle count; the
        step that starts or finishes a cycle does not.
        """
        before = self.state
        self._evaluate(now)
        if kwh is None:
            return
        last, self._last_energy = self._last_energy, kwh
        if last is None or before != RUNNING or self.state != RUNNING:
            return
        step = kwh - last
        if not 0 < step < MAX_ENERGY_STEP:
            return
        self.energy_kwh = round((self.energy_kwh or 0.0) + step, 3)
        if self.cost is not None and price is not None:
            self.cost = round(self.cost + step * price, 4)

    def tick(self, now: datetime) -> None:
        """Checks the durations when no reading arrives."""
        self._evaluate(now)

    def attributes(self) -> dict[str, Any]:
        return {
            "started_at": _iso(self.started_at),
            "finished_at": _iso(self.finished_at),
            "energy_kwh": self.energy_kwh,
            "cost": self.cost,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "started_at": _iso(self.started_at),
            "finished_at": _iso(self.finished_at),
            "energy_kwh": self.energy_kwh,
            "cost": self.cost,
            "busy_since": _iso(self._busy_since),
            "quiet_since": _iso(self._quiet_since),
            "last_energy": self._last_energy,
        }

    def _restore(self, snapshot: dict[str, Any]) -> None:
        """Takes a snapshot over whole, or nothing of it."""
        try:
            state = snapshot["state"]
            if state not in STATES:
                raise ValueError(state)
            values = (
                _datetime(snapshot.get("started_at")),
                _datetime(snapshot.get("finished_at")),
                _float(snapshot.get("energy_kwh")),
                _float(snapshot.get("cost")),
                _datetime(snapshot.get("busy_since")),
                _datetime(snapshot.get("quiet_since")),
                _float(snapshot.get("last_energy")),
            )
        except (KeyError, TypeError, ValueError):
            return
        self.state = state
        (
            self.started_at,
            self.finished_at,
            self.energy_kwh,
            self.cost,
            self._busy_since,
            self._quiet_since,
            self._last_energy,
        ) = values

    def _evaluate(self, now: datetime) -> None:
        s = self.settings
        watts = self._power
        if (
            watts is not None
            and watts > s.start_power
            and self.state != RUNNING
            and self._busy_since is not None
            and now - self._busy_since >= timedelta(minutes=s.start_duration)
            and not self._locked_out(now)
        ):
            self.state = RUNNING
            self.started_at = now
            self.finished_at = None
            self.energy_kwh = 0.0
            self.cost = 0.0 if s.has_price else None
        elif (
            watts is not None
            and watts < s.idle_power
            and self.state == RUNNING
            and self._quiet_since is not None
            and now - self._quiet_since >= timedelta(minutes=s.finish_duration)
        ):
            self.state = FINISHED
            self.finished_at = now
        elif (
            self.state == FINISHED
            and self.finished_at is not None
            and now - self.finished_at >= timedelta(minutes=s.finished_timeout)
        ):
            self.state = IDLE

    def _locked_out(self, now: datetime) -> bool:
        return (
            self.state == FINISHED
            and self.finished_at is not None
            and now - self.finished_at < timedelta(minutes=self.settings.rearm_lockout)
        )


def next_check(d: CycleDetector, now: datetime) -> datetime | None:
    """The earliest instant `tick` could change the state with no new reading: the start duration
    after power went above the start power (not before a restart is no longer ignored), the finish
    duration after it went below the idle power, the "finished" timeout after the finish. None:
    nothing can change until a reading comes."""
    s = d.settings
    watts = d._power
    due: list[datetime] = []
    if watts is not None and watts > s.start_power and d.state != RUNNING and d._busy_since is not None:
        at = d._busy_since + timedelta(minutes=s.start_duration)
        if d.state == FINISHED and d.finished_at is not None:
            at = max(at, d.finished_at + timedelta(minutes=s.rearm_lockout))
        due.append(at)
    if watts is not None and watts < s.idle_power and d.state == RUNNING and d._quiet_since is not None:
        due.append(d._quiet_since + timedelta(minutes=s.finish_duration))
    if d.state == FINISHED and d.finished_at is not None:
        due.append(d.finished_at + timedelta(minutes=s.finished_timeout))
    return min(due) if due else None
