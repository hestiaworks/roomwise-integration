"""The block contract: what a block is given and what it gives back. Pure module.

A block is a small state machine. The engine feeds it one `Input` at a time with
its own memory (keyed by its row id) and a `Ctx`; it returns a `Result`: new
memory, outcomes (which run the row's branches), its own commands, timers by
bare name, timers to cancel, log lines and trips.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone, tzinfo
from typing import Any, Literal, Protocol

from ..house import HouseSettings
from ..model import Action

_NOT_A_VALUE = ("unavailable", "unknown", "", "none")


@dataclass(frozen=True)
class Reading:
    state: str
    attrs: Mapping[str, Any] = field(default_factory=dict)
    changed: datetime | None = None
    reported: datetime | None = None

    def number(self) -> float | None:
        """The state as a number; None for unavailable, unknown or non-numeric."""
        if self.state is None or str(self.state).lower() in _NOT_A_VALUE:
            return None
        try:
            value = float(self.state)
        except (TypeError, ValueError):
            return None
        return value if value == value else None  # NaN is not a reading


@dataclass(frozen=True)
class HelperValue:
    """What a block publishes for one of its helpers (an entity in Home Assistant): its state, its
    attributes, and whether it has a value at all (False: the entity shows unavailable)."""

    state: Any
    attrs: Mapping[str, Any] = field(default_factory=dict)
    available: bool = True


@dataclass(frozen=True)
class TariffNow:
    """The electricity tariff as it is now (the house setting, when it is switched on)."""

    zone: str
    price: float | None
    currency: str
    zones: tuple[str, ...] = ()  # every zone's name, in the setting's order (monthly helpers per zone)


@dataclass(frozen=True)
class Ctx:
    now: datetime
    period: str
    states: Mapping[str, Reading]
    house: HouseSettings
    names: Mapping[str, str]
    area: str = ""                      # the room's name ("" = not known)
    tz: tzinfo = timezone.utc           # local time, for display only
    tariff: TariffNow | None = None     # the electricity tariff now (None: switched off)


@dataclass(frozen=True)
class Input:
    kind: Literal["trigger", "state", "timer", "start", "button"]
    entity: str | None = None
    old: Reading | None = None
    new: Reading | None = None
    by_hand: bool = False
    data: Mapping[str, Any] = field(default_factory=dict)
    timer: str | None = None  # bare name
    late: bool = False


@dataclass(frozen=True)
class Link:
    cls: str  # sensor, blk, light, cond, cond no, light no
    name: str
    sub: str


@dataclass(frozen=True)
class LogLine:
    at: datetime
    what: str
    why: str
    sentence: str
    chain: tuple[Link, ...] = ()
    key: bool = True


@dataclass(frozen=True)
class Outcome:
    name: str
    data: Mapping[str, Any] = field(default_factory=dict)  # "period": the brightness the branch uses


@dataclass(frozen=True)
class Command:
    action: Action
    why: str
    holds: bool = False  # light-owning blocks and timed offs


@dataclass(frozen=True)
class Timer:
    name: str  # bare; the engine prefixes the row id
    at: datetime


@dataclass(frozen=True)
class Pending:
    """A timed action waiting for its time (kept here so engine and timed share it)."""

    key: str  # "act:<entity_id>"
    action: Action
    due: datetime
    keep_on_while: str | None
    why: str
    kept: bool = False


@dataclass(frozen=True)
class Result:
    memory: Mapping[str, Any]
    outcomes: tuple[Outcome, ...] = ()
    commands: tuple[Command, ...] = ()
    timers: tuple[Timer, ...] = ()
    cancel: tuple[str, ...] = ()  # bare timer names
    log: tuple[LogLine, ...] = ()
    trips: tuple[Mapping, ...] = ()
    runaway: str = ""  # a state machine stopped a loop: its words (the engine raises them as a Problem)


class Block(Protocol):
    kind: str
    outcomes: tuple[str, ...]

    def watches(self, settings: Mapping) -> frozenset[str]:
        """Entities whose changes this block wants as `Input("state")`."""

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        """One input in, one result out."""

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        """Keys `live`, `live_sub`; optional `spark`, `hero`, `hero_sub`, `facts`."""

    # Optional: `admits(settings, memory, inp, ctx) -> bool` — False keeps the lane's THEN
    # rows from acting on this trigger (the block still gets it and says why itself).
    # Optional: `stop(settings, memory, ctx) -> Result` — the automation is being switched off
    # (or paused): its timers are about to be dropped. Commands to leave things safe (the
    # recovery block's plug back on), the memory as it should stay, key log lines.
    # Optional: `switched_on(settings, memory, ctx) -> Result` — the automation was just switched
    # on (no `start` is sent then: other blocks' memory may be stale).
    # Optional: `matches(settings, memory, trigger, inp, ctx) -> bool` — whether a trigger
    # kind the engine doesn't match itself (`rise`, `level`) fires on this state change.
    # Optional: `helpers(settings, memory, ctx) -> Mapping[str, HelperValue]` — what the block
    # publishes; a recipe's `makes:` turns one of these keys into an entity in Home Assistant.
    # Optional: `starts_itself = True` — the block watches its own sensors, so its row may be the
    # first one (no WHEN above it) even while those sensors are still to be picked.
