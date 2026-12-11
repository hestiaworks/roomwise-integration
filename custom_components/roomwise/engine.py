"""The program runner: one input in, effects out. Pure module.

`handle` walks an automation's lanes (model.lanes), gates them with their IF rows,
feeds block rows one `blocks.base.Input` each, runs the branch of every outcome a
block gives, and returns the new run state with the commands, log lines and trips.
The coordinator owns all I/O: it routes inputs here and carries out the commands.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Literal

from . import blocks, timed
from .blocks.base import Command, Ctx, Input, Link, LogLine, Pending, Reading
from .model import Action, Automation, Condition, Row, Trigger, _flat_from, _flat_to, lanes
from .timed import ACT


# --- Run state ---------------------------------------------------------------

@dataclass
class RunState:
    memory: dict[str, dict]           # row id -> block memory
    timers: dict[str, datetime]       # "<row_id>:<name>" -> when
    pending: dict[str, Pending]       # "act:<entity_id>" -> timed action

    @classmethod
    def empty(cls) -> RunState:
        return cls(memory={}, timers={}, pending={})

    def to_dict(self) -> dict:
        return {
            "memory": copy.deepcopy(self.memory),
            "timers": {k: v.isoformat() for k, v in self.timers.items()},
            "pending": {k: _pending_to(p) for k, p in self.pending.items()},
        }

    @classmethod
    def from_dict(cls, d: Mapping) -> RunState:
        return cls(
            memory=copy.deepcopy(dict(d.get("memory") or {})),
            timers={k: datetime.fromisoformat(v) for k, v in (d.get("timers") or {}).items()},
            pending={k: _pending_from(p) for k, p in (d.get("pending") or {}).items()},
        )


def _pending_to(p: Pending) -> dict:
    return {"key": p.key, "action": _flat_to(p.action), "due": p.due.isoformat(),
            "keep_on_while": p.keep_on_while, "why": p.why, "kept": p.kept}


def _pending_from(d: Mapping) -> Pending:
    return Pending(
        key=d["key"],
        action=_flat_from(Action, d["action"], ("targets",)),
        due=datetime.fromisoformat(d["due"]),
        keep_on_while=d.get("keep_on_while"),
        why=d.get("why", ""),
        kept=bool(d.get("kept", False)),
    )


# --- Inputs and effects ------------------------------------------------------

@dataclass(frozen=True)
class EngineInput:
    kind: Literal["state", "button", "time", "start", "timer"]
    entity: str | None = None
    old: Reading | None = None
    new: Reading | None = None
    by_hand: bool = False
    data: Mapping = field(default_factory=dict)
    key: str | None = None   # timer key: "<row_id>:<name>" or "act:<entity_id>"
    late: bool = False


@dataclass(frozen=True)
class Effects:
    run: RunState
    commands: tuple[Command, ...]
    log: tuple[LogLine, ...]
    trips: tuple[Mapping, ...]


# --- Matching and conditions -------------------------------------------------

def _is(value: Any, wanted: Any) -> bool:
    if isinstance(wanted, (list, tuple, set, frozenset)):
        return value in wanted
    return value == wanted


def _matches(t: Trigger, inp: EngineInput) -> bool:
    """Minimal `state` matcher (to/from, and by hand when it asks). `for_s`, `time` and
    `ha_start` come with blocks/basic.py; `rise`/`level`/`button`/`cover_asked` belong to
    their blocks (`_block_matches`)."""
    if t.kind != "state" or inp.kind != "state" or t.entity != inp.entity or inp.new is None:
        return False
    if t.to is not None and not _is(inp.new.state, t.to):
        return False
    if t.from_ is not None and (inp.old is None or not _is(inp.old.state, t.from_)):
        return False
    return t.by_hand is None or bool(t.by_hand) == inp.by_hand


def _words(name: str) -> str:
    return name.replace("_", " ")


def _name(ctx: Ctx, entity: str) -> str:
    return ctx.names.get(entity, entity)


def _cond_name(c: Condition, ctx: Ctx) -> str:
    if c.kind == "period":
        return " or ".join(c.periods).capitalize()
    if c.kind == "state":
        wanted = " or ".join(map(str, c.is_)) if isinstance(c.is_, (list, tuple)) else str(c.is_)
        return f"{_name(ctx, c.entity or '')} is {wanted}"
    if c.kind == "numeric":
        parts = [f"above {c.above:g}" if c.above is not None else "",
                 f"below {c.below:g}" if c.below is not None else ""]
        return f"{_name(ctx, c.entity or '')} " + " and ".join(p for p in parts if p)
    if c.kind == "trigger":
        return "Started by " + " or ".join(_words(k) for k in c.triggers)
    return _words(c.kind).capitalize()


def _holds(c: Condition, ctx: Ctx, period: str, fired: Trigger | None) -> bool:
    if c.kind == "period":
        return period in c.periods
    if c.kind == "state":
        r = ctx.states.get(c.entity or "")
        return r is not None and _is(r.state, c.is_)
    if c.kind == "numeric":
        r = ctx.states.get(c.entity or "")
        n = r.number() if r is not None else None
        if n is None:
            return False
        return (c.above is None or n > c.above) and (c.below is None or n < c.below)
    if c.kind == "trigger":
        return fired is not None and fired.kind in c.triggers
    return False


# --- The walk ----------------------------------------------------------------

def _brightness(action: Action, period: str) -> Action:
    if isinstance(action.brightness, Mapping):
        return replace(action, brightness=action.brightness.get(period))
    return action


class _Walk:
    """One `handle` call's working state."""

    def __init__(self, a: Automation, run: RunState, ctx: Ctx):
        self.a = a
        self.ctx = ctx
        self.run = RunState(copy.deepcopy(run.memory), dict(run.timers), dict(run.pending))
        self.commands: list[Command] = []
        self.log: list[LogLine] = []
        self.trips: list[Mapping] = []
        self.since: datetime | None = None  # a block timer's due time: timed actions count from it

    def effects(self) -> Effects:
        return Effects(self.run, tuple(self.commands), tuple(self.log), tuple(self.trips))

    def act(self, action: Action, why: str, period: str, holds: bool = False) -> None:
        """Every action (lane and branch `then` rows, block commands, fired pendings)
        goes through `timed.plan`: what is due now is sent, the rest waits. Caused by a
        block timer, "after"/"for" count from when the timer was due (it may fire late)."""
        action = _brightness(action, period)
        for target in action.targets:  # a new action on a target replaces its pending one
            self.run.pending.pop(ACT + target, None)
        now, later = timed.plan(action, self.since or self.ctx.now, why)
        self.commands.extend(replace(c, holds=holds) for c in now)
        self.settle({p.key: p for p in later}, self.ctx.states)

    def settle(self, pending: Mapping[str, Pending], states: Mapping[str, Reading]) -> None:
        """Fire what is due (timed actions hold), keep the rest."""
        fire, keep = timed.due(pending, self.ctx.now, states)
        self.run.pending.update(keep)
        for p in fire:
            self.act(p.action, p.why, self.ctx.period, holds=True)

    def recheck(self, states: Mapping[str, Reading], entity: str | None = None) -> None:
        """Ask again about kept pendings (all, or those kept by `entity`)."""
        kept = {k: p for k, p in self.run.pending.items()
                if p.kept and (entity is None or p.keep_on_while == entity)}
        for k in kept:
            del self.run.pending[k]
        self.settle(kept, states)

    def refused(self, c: Condition, cause: Link) -> None:
        name = _cond_name(c, self.ctx)
        self.log.append(LogLine(
            at=self.ctx.now, what=self.a.name, why=f"{name}: no",
            sentence=f"Nothing happened: {name[:1].lower() + name[1:]} — no.",
            chain=(cause, Link("cond no", name, "no")), key=False,
        ))

    def rows(self, rows, period: str, cause: Link, why: str, fired: Trigger | None) -> None:
        """IF and THEN rows of a branch, in order; a failing IF stops the rest."""
        for r in rows:
            if r.kind == "if" and r.condition is not None:
                if not _holds(r.condition, self.ctx, period, fired):
                    self.refused(r.condition, cause)
                    return
            elif r.kind == "then" and r.action is not None:
                self.act(r.action, why, period, holds=_row_holds(r))

    def step(self, row: Row, inp: Input, fired: Trigger | None = None) -> None:
        block = blocks.REGISTRY.get(row.block or "")
        if block is None:
            return
        res = block.step(row.settings, self.run.memory.get(row.id, {}), inp, self.ctx)
        self.run.memory[row.id] = dict(res.memory)
        for name in res.cancel:
            self.run.timers.pop(f"{row.id}:{name}", None)
        for t in res.timers:
            self.run.timers[f"{row.id}:{t.name}"] = t.at
        for cmd in res.commands:
            self.act(cmd.action, cmd.why, self.ctx.period, holds=cmd.holds)
        self.log.extend(res.log)
        self.trips.extend(res.trips)
        for out in res.outcomes:
            period = out.data.get("period", self.ctx.period)
            cause = Link("blk", _words(row.block or row.id).capitalize(), _words(out.name))
            self.rows(row.branches.get(out.name, ()), period, cause, cause.name, fired)


def _row_holds(r: Row) -> bool:
    """A THEN row marked `settings["holds"]` (a light-owning recipe's rows) takes and lets go of holds."""
    return bool(r.settings.get("holds"))


def _admitted(w: _Walk, lane, inp: EngineInput) -> bool:
    """Whether every block in the lane lets the trigger act (a block may know better: the
    staircase's bottom sensor counts only within its distance as a first sensor). A block
    that refuses says why itself; it still gets the trigger."""
    for r in lane:
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        admits = getattr(block, "admits", None)
        if admits is not None and not admits(r.settings, w.run.memory.get(r.id, {}),
                                             _block_input("trigger", inp), w.ctx):
            return False
    return True


def _lane_kind(inp: EngineInput) -> str:
    """What a lane's block is fed when its trigger fired: a press stays a press."""
    return "button" if inp.kind == "button" else "trigger"


def _block_input(kind: str, inp: EngineInput) -> Input:
    return Input(kind, entity=inp.entity, old=inp.old, new=inp.new, by_hand=inp.by_hand,
                 data=inp.data, late=inp.late)


def _block_matches(w: _Walk, lane, t: Trigger, inp: EngineInput) -> bool:
    """A trigger kind the engine doesn't match (`rise`, `level`, `button`) fires when a block in the
    lane says so (optional `matches(settings, memory, trigger, inp, ctx)`)."""
    if t.kind == "state" or inp.kind not in ("state", "button"):
        return False
    for r in lane:
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        matches = getattr(block, "matches", None)
        if matches is not None and matches(r.settings, w.run.memory.get(r.id, {}), t,
                                           _block_input(_lane_kind(inp), inp), w.ctx):
            return True
    return False


def _change(w: _Walk, rows, inp: EngineInput) -> None:
    """A state change or a button press: matching lanes first, then watchers."""
    fed: set[str] = set()
    for when, lane in lanes(rows):
        fired = next((t for t in when.triggers if _matches(t, inp) or _block_matches(w, lane, t, inp)), None)
        if fired is None:
            continue
        if inp.kind == "button":
            cause = Link("sensor", str(inp.data.get("button") or "Button"), str(inp.data.get("click") or ""))
        else:
            cause = Link("sensor", _name(w.ctx, inp.entity or ""), inp.new.state if inp.new else "")
        gates = [r.condition for r in lane if r.kind == "if" and r.condition is not None]
        failed = next((c for c in gates if not _holds(c, w.ctx, w.ctx.period, fired)), None)
        if failed is not None and failed.kind != "trigger":  # "started by": routing, not "nothing happened"
            w.refused(failed, cause)
        acts = failed is None and _admitted(w, lane, inp)
        for r in lane:
            if r.kind == "then" and r.action is not None and acts:
                w.act(r.action, cause.name, w.ctx.period, holds=_row_holds(r))
            elif r.kind == "block" and r.id not in fed:
                fed.add(r.id)
                w.step(r, _block_input("state" if failed is not None else _lane_kind(inp), inp), fired)
    if inp.entity is None:
        return
    kind = "button" if inp.kind == "button" else "state"
    for r in rows:
        if r.kind != "block" or r.id in fed:
            continue
        block = blocks.REGISTRY.get(r.block or "")
        if block is not None and inp.entity in block.watches(r.settings):
            fed.add(r.id)
            w.step(r, _block_input(kind, inp))


def _timer(w: _Walk, rows, inp: EngineInput) -> None:
    key = inp.key or ""
    if key.startswith(ACT):
        pending = w.run.pending.get(key)
        if pending is None or pending.kept:
            return  # replaced, or waiting on its sensor rather than the clock
        del w.run.pending[key]
        w.settle({key: pending}, w.ctx.states)
        return
    if key not in w.run.timers:
        return  # cancelled or already fired
    row_id, _, name = key.rpartition(":")
    row = next((r for r in rows if r.kind == "block" and r.id == row_id), None)
    due = w.run.timers.pop(key)
    if row is not None:
        w.since = min(due, w.ctx.now)
        w.step(row, Input("timer", timer=name, late=inp.late))
        w.since = None


def handle(a: Automation, rows: tuple[Row, ...], run: RunState, inp: EngineInput, ctx: Ctx) -> Effects:
    """One input through an automation's rows. `run` is not changed; the new state is in the result."""
    w = _Walk(a, run, ctx)
    if not a.enabled:
        return w.effects()
    if inp.kind in ("state", "button"):
        if inp.kind == "state" and inp.entity is not None and inp.new is not None:
            w.recheck({**ctx.states, inp.entity: inp.new}, inp.entity)
        _change(w, rows, inp)
    elif inp.kind == "timer":
        _timer(w, rows, inp)
    elif inp.kind == "start":
        w.recheck(ctx.states)  # a keep-on-while sensor may have cleared while HA was off
        for r in rows:
            if r.kind == "block":
                w.step(r, Input("start", late=inp.late))
    # "time" (time triggers) arrives with blocks/basic.py
    return w.effects()


def _hook(name: str, a: Automation, rows: tuple[Row, ...], run: RunState, ctx: Ctx) -> Effects:
    """Each block's optional `name` hook: memory, timers, commands (sent at once) and lines."""
    w = _Walk(a, run, ctx)
    for r in rows:
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        hook = getattr(block, name, None)
        if hook is None:
            continue
        res = hook(r.settings, w.run.memory.get(r.id, {}), ctx)
        w.run.memory[r.id] = dict(res.memory)
        for t in res.cancel:
            w.run.timers.pop(f"{r.id}:{t}", None)
        for t in res.timers:
            w.run.timers[f"{r.id}:{t.name}"] = t.at
        w.commands.extend(res.commands)
        w.log.extend(res.log)
    return w.effects()


def stop(a: Automation, rows: tuple[Row, ...], run: RunState, ctx: Ctx) -> Effects:
    """The automation is being switched off: each block's optional `stop` hook says what must
    still be done and what its memory keeps. Timers are left for the caller to drop."""
    return _hook("stop", a, rows, run, ctx)


def switched_on(a: Automation, rows: tuple[Row, ...], run: RunState, ctx: Ctx) -> Effects:
    """The automation was just switched on: only blocks with a `switched_on` hook act (the
    others' memory may be stale from before it was switched off, so they are not started)."""
    return _hook("switched_on", a, rows, run, ctx)


# --- What to listen to and when to wake ---------------------------------------

def _keep_on_while(rows) -> set[str]:
    out: set[str] = set()
    for r in rows:
        if r.action is not None and r.action.keep_on_while:
            out.add(r.action.keep_on_while)
        for sub in r.branches.values():
            out |= _keep_on_while(sub)
    return out


def watched(a: Automation, rows) -> frozenset[str]:
    """Lane trigger entities, every block's watches, every `keep_on_while`."""
    out = {t.entity for r in rows if r.kind == "when" for t in r.triggers if t.entity}
    for r in rows:
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        if block is not None:
            out |= set(block.watches(r.settings))
    return frozenset(out | _keep_on_while(rows))


def next_due(run: RunState) -> datetime | None:
    """The earliest timer or (not kept) pending action."""
    times = [*run.timers.values(), *(p.due for p in run.pending.values() if not p.kept)]
    return min(times, default=None)
