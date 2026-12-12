"""The shared pure-block harness: feed a block (or a whole automation) timed inputs, read what came out.

    r = run(PRESENCE, [sensor_on(T0), sensor_off(T0 + s(5)), timer("off", T0 + s(65))],
            settings={...})
    cmds(r) == [("light_on", ("light.a",), 10), ("light_off", ("light.a",), None)]

A bare block is stepped directly, its row id being the block's short name (its kind);
an `Automation` goes through `engine.handle`. Times are aware datetimes in UTC.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.base import Command, Ctx, HelperValue, Input, LogLine, Reading, TariffNow
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation

TZ = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc
SENSOR = "binary_sensor.motion"
DISTANCE = "sensor.motion_distance"
NAMES = {SENSOR: "Hallway Motion Sensor", DISTANCE: "Hallway Motion Sensor Distance"}


def local(y: int, mo: int, d: int, h: int, mi: int) -> datetime:
    """Kyiv wall time as a UTC instant."""
    return datetime(y, mo, d, h, mi, tzinfo=TZ).astimezone(UTC)


T0 = local(2026, 12, 11, 1, 0)


def s(n: float) -> timedelta:
    return timedelta(seconds=n)


def m(n: float) -> timedelta:
    return timedelta(minutes=n)


def at(hhmm: str) -> datetime:
    """HH:MM on T0's local day."""
    h, mi = (int(x) for x in hhmm.split(":"))
    return local(2026, 12, 11, h, mi)


# --- Readings ------------------------------------------------------------------

def on(t: datetime | None = None, reported: datetime | None = None) -> Reading:
    """`reported` = when the sensor last reported (defaults to `t`)."""
    return Reading("on", changed=t, reported=reported or t)


def off(t: datetime | None = None, reported: datetime | None = None) -> Reading:
    return Reading("off", changed=t, reported=reported or t)


def unavailable(t: datetime | None = None) -> Reading:
    return Reading("unavailable", changed=t, reported=t)


def num_r(v: float, unit: str, t: datetime | None = None) -> Reading:
    return Reading(str(v), {"unit_of_measurement": unit}, changed=t, reported=t)


# --- Inputs ----------------------------------------------------------------------

@dataclass(frozen=True)
class Feed:
    """An `Input` and the time it arrives; `states` are other readings that hold from
    then on (a distance read with a motion), `period` the period at that moment."""

    at: datetime
    inp: Input
    states: Mapping[str, Reading] = field(default_factory=dict)
    period: str | None = None


def sensor_on(t: datetime, entity: str = SENSOR, by_hand: bool = False) -> Feed:
    """The sensor turns on: the lane's trigger."""
    return Feed(t, Input("trigger", entity=entity, old=off(), new=on(t), by_hand=by_hand))


def sensor_off(t: datetime, entity: str = SENSOR, by_hand: bool = False) -> Feed:
    """The sensor turns off: a watched state change."""
    return Feed(t, Input("state", entity=entity, old=on(), new=off(t), by_hand=by_hand))


def trigger(entity: str, new: Reading, t: datetime, old: Reading | None = None, by_hand: bool = False) -> Feed:
    return Feed(t, Input("trigger", entity=entity, old=old, new=new, by_hand=by_hand))


def state(entity: str, new: Reading, t: datetime, old: Reading | None = None, by_hand: bool = False) -> Feed:
    return Feed(t, Input("state", entity=entity, old=old, new=new, by_hand=by_hand))


def distance(v: float, unit: str, t: datetime = T0, entity: str = DISTANCE) -> Feed:
    """The distance sensor reads `v` `unit`: a watched state change."""
    return Feed(t, Input("state", entity=entity, new=num_r(v, unit, t)))


def timer(name: str, t: datetime, late: bool = False) -> Feed:
    """The block's timer `name` (bare) fires."""
    return Feed(t, Input("timer", timer=name, late=late))


def start(t: datetime, late: bool = False) -> Feed:
    return Feed(t, Input("start", late=late))


def ha_started(t: datetime) -> Feed:
    """Home Assistant itself starts (not a Roomwise reload): `ha_start` triggers."""
    return Feed(t, Input("ha_start"))  # type: ignore[arg-type] - an engine input, never a block's


def clock(t: datetime) -> Feed:
    """The clock reaches `t`: `time` triggers at that moment."""
    return Feed(t, Input("time", data={"at": t}))  # type: ignore[arg-type] - an engine input, never a block's


def button(entity: str, t: datetime, **data: Any) -> Feed:
    return Feed(t, Input("button", entity=entity, data=data))


def press_in(label: str, click: str, t: datetime, device_id: str = "dev1") -> Feed:
    """A wall-switch press as `zigbee.py` hands it on: the device, the button's label and the click."""
    return Feed(t, Input("button", data={"device_id": device_id, "button": label, "click": click}))


# --- Running -----------------------------------------------------------------------

@dataclass
class Run:
    subject: Any
    settings: Mapping
    commands: list[Command] = field(default_factory=list)
    timers: dict[str, datetime] = field(default_factory=dict)  # bare names (block mode)
    outcomes: list[str] = field(default_factory=list)
    outcome_data: list[dict] = field(default_factory=list)
    log: list[LogLine] = field(default_factory=list)
    trips: list[dict] = field(default_factory=list)
    memory: dict = field(default_factory=dict)  # block memory, or the run's memory by row id
    state: RunState | None = None              # automation mode
    ctx: Ctx | None = None                     # the last input's


class _Recorder:
    """Wraps a registered block to note its outcomes while an automation runs."""

    def __init__(self, block, into: list[str], data: list[dict]):
        self._block, self._into, self._data = block, into, data
        self.kind, self.outcomes = block.kind, block.outcomes

    def watches(self, settings):
        return self._block.watches(settings)

    def step(self, settings, memory, inp, ctx):
        res = self._block.step(settings, memory, inp, ctx)
        self._into.extend(o.name for o in res.outcomes)
        self._data.extend(dict(o.data) for o in res.outcomes)
        return res

    def live(self, settings, memory, ctx):
        return self._block.live(settings, memory, ctx)

    def __getattr__(self, name):  # optional parts of the contract (`admits`)
        return getattr(self._block, name)


class configured:  # noqa: N801 - reads as a function: run(configured(block, settings), ...)
    """A block with its settings, so `run(BLOCK, inputs)` needs none; `run(..., settings=)`
    overrides some of them."""

    def __init__(self, block, settings: Mapping):
        self._block, self._settings = block, dict(settings)
        self.kind, self.outcomes = block.kind, block.outcomes

    def _with(self, settings: Mapping) -> dict:
        return {**self._settings, **settings}

    def watches(self, settings):
        return self._block.watches(self._with(settings))

    def step(self, settings, memory, inp, ctx):
        return self._block.step(self._with(settings), memory, inp, ctx)

    def live(self, settings, memory, ctx):
        return self._block.live(self._with(settings), memory, ctx)

    def admits(self, settings, memory, inp, ctx):
        admits = getattr(self._block, "admits", None)
        return True if admits is None else admits(self._with(settings), memory, inp, ctx)


_TARIFF: dict[datetime, tuple[str, float | None]] = {}  # the run's `tariff_at` (zone, price from each time on)


def _tariff(now: datetime) -> TariffNow | None:
    """The tariff at `now` from the run's `tariff_at`: the latest entry at or before it."""
    if not _TARIFF:
        return None
    zones = tuple(dict.fromkeys(z for z, _ in _TARIFF.values()))
    since = [t for t in sorted(_TARIFF) if t <= now]
    if not since:
        return None
    zone, price = _TARIFF[since[-1]]
    return TariffNow(zone, price, "UAH", zones)


def _ctx(now: datetime, period: str, states: Mapping[str, Reading], house: HouseSettings,
         area: str = "") -> Ctx:
    return Ctx(now=now, period=period, states=dict(states), house=house, names=NAMES, area=area, tz=TZ,
               tariff=_tariff(now))


def _block_run(r: Run, feeds, period: str, house: HouseSettings, area: str, states: dict[str, Reading]) -> None:
    seen: set[str] = set()  # timer names armed, cancelled or fired in this run
    for f in feeds:
        states.update(f.states)
        if f.inp.entity and f.inp.new is not None:
            states[f.inp.entity] = f.inp.new
        if f.inp.kind == "timer":
            # a late timer was armed before the restart (the run's memory came from it)
            armed_before = f.inp.late and f.inp.timer not in seen
            if f.inp.timer not in r.timers and not armed_before:
                continue  # never armed or cancelled: the engine drops it too
            r.timers.pop(f.inp.timer, None)
            seen.add(f.inp.timer)
        r.ctx = _ctx(f.at, f.period or period, states, house, area)
        res = r.subject.step(r.settings, r.memory, f.inp, r.ctx)
        r.memory = dict(res.memory)
        for name in res.cancel:
            r.timers.pop(name, None)
        for t in res.timers:
            r.timers[t.name] = t.at
        seen.update(res.cancel, (t.name for t in res.timers))
        r.commands.extend(res.commands)
        r.outcomes.extend(o.name for o in res.outcomes)
        r.outcome_data.extend(dict(o.data) for o in res.outcomes)
        r.log.extend(res.log)
        r.trips.extend(dict(x) for x in res.trips)


def _engine_input(inp: Input, run: RunState, a: Automation) -> EngineInput:
    if inp.kind == "timer":
        key = next((k for k in run.timers if k.rpartition(":")[2] == inp.timer), None)
        if key is None:
            first = next((row.id for row in a.rows if row.kind == "block"), "")
            key = f"{first}:{inp.timer}"
        return EngineInput("timer", key=key, late=inp.late)
    kind = {"trigger": "state", "state": "state", "button": "button", "start": "start",
            "ha_start": "ha_start", "time": "time"}[inp.kind]
    return EngineInput(kind, entity=inp.entity, old=inp.old, new=inp.new, by_hand=inp.by_hand,
                       data=inp.data, late=inp.late)


def _automation_run(r: Run, feeds, period: str, house: HouseSettings, area: str,
                    states: dict[str, Reading]) -> None:
    a: Automation = r.subject
    r.state = RunState(memory=dict(r.memory), timers={}, pending={})
    saved = dict(blocks.REGISTRY)
    blocks.REGISTRY.update({k: _Recorder(b, r.outcomes, r.outcome_data) for k, b in saved.items()})
    try:
        for f in feeds:
            states.update(f.states)
            if f.inp.entity and f.inp.new is not None:
                states[f.inp.entity] = f.inp.new
            r.ctx = _ctx(f.at, f.period or period, states, house, area)
            eff = handle(a, a.rows, r.state, _engine_input(f.inp, r.state, a), r.ctx)
            r.state = eff.run
            r.commands.extend(eff.commands)
            r.log.extend(eff.log)
            r.trips.extend(dict(x) for x in eff.trips)
    finally:
        blocks.REGISTRY.clear()
        blocks.REGISTRY.update(saved)
    r.memory = r.state.memory
    r.timers = {k.rpartition(":")[2]: v for k, v in r.state.timers.items()}


def run(block_or_automation, inputs, period: str = "night", memory=None, settings=None,
        house: HouseSettings | None = None, area: str | None = None, now: datetime | None = None,
        states: Mapping[str, Reading] | None = None,
        tariff_at: Mapping[datetime, tuple[str, float | None]] | None = None) -> Run:
    """Feed `inputs` (from the helpers above) in order. For an automation, `memory` is
    the run's memory by row id and `settings` is unused. `area` is the room's name
    (an automation's defaults to its `area_id` in words, as a stand-in for the area registry).
    `now`: the time `live(r)` is read at (default: the last input's). `states`: readings that
    hold from the start. `tariff_at`: the electricity tariff (zone, price) from each time on (`Ctx.tariff`)."""
    _TARIFF.clear()
    _TARIFF.update(tariff_at or {})
    r = Run(block_or_automation, dict(settings or {}), memory=dict(memory or {}))
    house = house or HouseSettings()
    if isinstance(block_or_automation, Automation):
        if area is None:
            area = (block_or_automation.area_id or "").replace("_", " ").capitalize()
        _automation_run(r, inputs, period, house, area, dict(states or {}))
    else:
        _block_run(r, inputs, period, house, area or "", dict(states or {}))
    if now is not None:
        r.ctx = replace(r.ctx, now=now) if r.ctx is not None else _ctx(now, period, {}, house, area or "")
    return r


# --- Reading the result ------------------------------------------------------------

def cmds(r: Run) -> list[tuple[str, tuple[str, ...], Any]]:
    """(kind, targets, extra): extra is the brightness, else the params, else None."""
    out = []
    for c in r.commands:
        a = c.action
        extra = a.brightness if a.brightness is not None else (dict(a.params) if a.params else None)
        out.append((a.kind, tuple(a.targets), extra))
    return out


def timers(r: Run) -> dict[str, datetime]:
    return dict(r.timers)


def outcomes(r: Run) -> list[str]:
    return list(r.outcomes)


def outcome_data(r: Run) -> list[dict]:
    """Each outcome's `data`, in the order of `outcomes(r)`."""
    return list(r.outcome_data)


def log(r: Run) -> list[LogLine]:
    return list(r.log)


def memory(r: Run) -> dict:
    return r.memory


def trips(r: Run) -> list[dict]:
    return list(r.trips)


def helper(r: Run, key: str) -> HelperValue | None:
    """What the block publishes for its helper `key` after the last input (`Block.helpers`)."""
    if isinstance(r.subject, Automation):
        row = next(x for x in r.subject.rows if x.kind == "block")
        return blocks.REGISTRY[row.block].helpers(row.settings, r.memory.get(row.id, {}), r.ctx).get(key)
    subject = r.subject
    block = getattr(subject, "_block", subject)
    settings = subject._with(r.settings) if hasattr(subject, "_with") else r.settings
    return block.helpers(settings, r.memory, r.ctx).get(key)


def live(r: Run) -> dict:
    """The block's live view after the last input (an automation: its first block row)."""
    if isinstance(r.subject, Automation):
        row = next(x for x in r.subject.rows if x.kind == "block")
        return dict(blocks.REGISTRY[row.block].live(row.settings, r.memory.get(row.id, {}), r.ctx))
    return dict(r.subject.live(r.settings, r.memory, r.ctx))
