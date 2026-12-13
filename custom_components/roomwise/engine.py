"""The program runner: one input in, effects out. Pure module.

`handle` walks an automation's lanes (model.lanes), gates them with their IF rows,
feeds block rows one `blocks.base.Input` each, runs the branch of every outcome a
block gives, and returns the new run state with the commands, log lines and trips.
The coordinator owns all I/O: it routes inputs here and carries out the commands.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Literal

from . import blocks, timed
from .blocks import basic
from .blocks.base import Command, Ctx, HelperValue, Input, Link, LogLine, Pending, Reading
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
    kind: Literal["state", "button", "time", "start", "ha_start", "timer"]
    entity: str | None = None
    old: Reading | None = None
    new: Reading | None = None
    by_hand: bool = False
    data: Mapping = field(default_factory=dict)
    key: str | None = None   # timer key: "<row_id>:<name>" or "act:<entity_id>"
    late: bool = False
    # "start": Roomwise started (every setup and reload); "ha_start": Home Assistant itself
    # started; "time": the clock reached `data["at"]` (time-of-day triggers)


@dataclass(frozen=True)
class Effects:
    run: RunState
    commands: tuple[Command, ...]
    log: tuple[LogLine, ...]
    trips: tuple[Mapping, ...]
    runaway: tuple[str, ...] = ()  # a block that stopped a loop on this input: its words (a Problem)


# --- Matching and conditions -------------------------------------------------

# `state`, `time` and `ha_start` triggers and every IF row: blocks/basic.py. `rise`, `level`,
# `button` and `cover_asked` belong to their blocks (`_block_matches`).


_ENTITY = re.compile(r"\{([a-z0-9_]+\.[a-z0-9_]+)\}")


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
    if period != ctx.period:
        ctx = replace(ctx, period=period)
    return basic.check(c, ctx, fired.kind if fired is not None else None)


# --- The walk ----------------------------------------------------------------

def _for_period(action: Action, period: str) -> tuple[Action, ...]:
    """The action as it is sent in this period: a brightness by time of day becomes the period's
    (a period it doesn't list has no lights then: nothing is sent, but only for an action the recipe
    compiler marked `by_time`; any other row keeps 0.2's rule: on, no brightness); a level per light (`levels`)
    becomes one action per distinct level, its lights in order of first appearance (`None`: on,
    no brightness), and nothing when the period has no lights."""
    if action.levels:
        groups: dict[int | None, list[str]] = {}
        for light, pct in (action.levels.get(period) or {}).items():
            if light in action.targets:
                groups.setdefault(pct, []).append(light)
        return tuple(replace(action, targets=tuple(ts), brightness=pct, levels={}) for pct, ts in groups.items())
    if isinstance(action.brightness, Mapping):
        if action.by_time and action.kind == "light_on" and action.brightness and period not in action.brightness:
            return ()
        return (replace(action, brightness=action.brightness.get(period)),)
    return (action,)


class _Walk:
    """One `handle` call's working state."""

    def __init__(self, a: Automation, run: RunState, ctx: Ctx):
        self.a = a
        self.ctx = ctx
        self.run = RunState(copy.deepcopy(run.memory), dict(run.timers), dict(run.pending))
        self.commands: list[Command] = []
        self.log: list[LogLine] = []
        self.trips: list[Mapping] = []
        self.runaway: list[str] = []
        self.since: datetime | None = None  # a block timer's due time: timed actions count from it

    def effects(self) -> Effects:
        return Effects(self.run, tuple(self.commands), tuple(self.log), tuple(self.trips), tuple(self.runaway))

    def act(self, action: Action, why: str, period: str, holds: bool = False) -> None:
        """Every action (lane and branch `then` rows, block commands, fired pendings)
        goes through `timed.plan`: what is due now is sent, the rest waits. Caused by a
        block timer, "after"/"for" count from when the timer was due (it may fire late)."""
        for one in _for_period(action, period):
            self._act(one, why, holds)

    def _act(self, action: Action, why: str, holds: bool) -> None:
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

    def rows(self, rows, period: str, cause: Link, why: str, fired: Trigger | None,
             data: Mapping[str, Any] | None = None) -> bool:
        """IF and THEN rows of a branch, in order; a failing IF stops the rest (False). `data`: the
        outcome's, filling `{key}` in the THEN rows' text params (an appliance notice's message)."""
        for r in rows:
            if r.kind == "if" and r.condition is not None:
                if not _holds(r.condition, self.ctx, period, fired):
                    self.refused(r.condition, cause)
                    return False
            elif r.kind == "then" and r.action is not None:
                self.act(_with_data(r.action, data), why, period, holds=_row_holds(r))
        return True

    def said(self, row: Row, outcome: str, period: str, cause: Link) -> None:
        """A recipe's words for this branch (`settings["words"][outcome][period]`, written by the
        compiler) are its Activity sentence; `{entity_id}` in them reads as the entity's name."""
        words = ((row.settings.get("words") or {}).get(outcome) or {}).get(period)
        text = words.get("say") if isinstance(words, Mapping) else words
        if not isinstance(text, str) or not text:
            return
        sentence = _ENTITY.sub(lambda m: _name(self.ctx, m.group(1)), text)
        self.log.append(LogLine(at=self.ctx.now, what=self.a.name, why=f"{cause.name}: {cause.sub}",
                                sentence=sentence, chain=(cause,)))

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
        if getattr(res, "runaway", ""):
            self.runaway.append(res.runaway)
        for out in res.outcomes:
            period = out.data.get("period", self.ctx.period)
            cause = Link("blk", _words(row.block or row.id).capitalize(), _words(out.name))
            if self.rows(row.branches.get(out.name, ()), period, cause, cause.name, fired, out.data):
                self.said(row, out.name, period, cause)


_HOLE = re.compile(r"\{([A-Za-z_]\w*)\}")


def _with_data(action: Action, data: Mapping[str, Any] | None) -> Action:
    """`{key}` in the action's text params, for a key the block's outcome gave (never `period`);
    any other brace stays as written."""
    words = {k: v for k, v in (data or {}).items() if k != "period"}
    if not words or not action.params:
        return action

    def fill(v: Any) -> Any:
        if not isinstance(v, str):
            return v
        return _HOLE.sub(lambda m: str(words[m.group(1)]) if m.group(1) in words else m.group(0), v)
    return replace(action, params={k: fill(v) for k, v in action.params.items()})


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


def _cause(w: _Walk, t: Trigger, inp: EngineInput) -> Link:
    if inp.kind == "button":
        return Link("sensor", str(inp.data.get("button") or "Button"), str(inp.data.get("click") or ""))
    if t.kind == "time":
        return Link("sensor", f"At {t.at}", "time")
    if t.kind == "ha_start":
        return Link("sensor", "Home Assistant", "started")
    return Link("sensor", _name(w.ctx, inp.entity or ""), inp.new.state if inp.new else "")


def _fire(w: _Walk, lane, fired: Trigger, inp: EngineInput, fed: set[str]) -> None:
    """A lane's trigger fired: its IF rows gate its THEN rows; its blocks get the trigger (or,
    when an IF row failed, the change as a state)."""
    cause = _cause(w, fired, inp)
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


def _waits(w: _Walk, when: Row, inp: EngineInput) -> None:
    """Start (or end) the waits of a WHEN row's triggers that fire later: a state held `for_s`
    (any change of its entity ends the wait; a matching one starts it again), Home Assistant
    started `wait_min` ago."""
    for i, t in enumerate(when.triggers):
        key = f"{when.id}:{basic.timer_name(t, i)}"
        if t.kind == "state" and t.for_s and inp.kind == "state" and inp.entity == t.entity:
            w.run.timers.pop(key, None)
        wait = basic.waits(t, inp)
        if wait is not None:
            w.run.timers[key] = w.ctx.now + wait


def _change(w: _Walk, rows, inp: EngineInput) -> None:
    """A state change or a button press: matching lanes first, then watchers."""
    fed: set[str] = set()
    for when, lane in lanes(rows):
        _waits(w, when, inp)
        fired = next((t for t in when.triggers
                      if basic.matches(t, inp, w.ctx) or _block_matches(w, lane, t, inp)), None)
        if fired is not None:
            _fire(w, lane, fired, inp, fed)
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


def _moment(w: _Walk, rows, inp: EngineInput) -> None:
    """The clock reached a time of day, or Home Assistant started: the lanes it fires (or whose
    wait it starts)."""
    fed: set[str] = set()
    for when, lane in lanes(rows):
        _waits(w, when, inp)
        fired = next((t for t in when.triggers if basic.matches(t, inp, w.ctx)), None)
        if fired is not None:
            _fire(w, lane, fired, inp, fed)


def _waited(w: _Walk, rows, when: Row, name: str, inp: EngineInput) -> None:
    """A WHEN row's wait is over: its trigger fires, if what it waited on still holds. A wait for
    Home Assistant's start that comes due late is dropped: Home Assistant stopped during it (as
    the old automation's delay did) and the start it is back from brings its own wait."""
    if name == basic.WAIT:
        if inp.late:
            return
        t = next((x for x in when.triggers if x.kind == "ha_start"), None)
    else:
        i = name.removeprefix(basic.FOR)
        t = when.triggers[int(i)] if i.isdigit() and int(i) < len(when.triggers) else None
    if t is None or not basic.still(t, w.ctx):
        return
    lane = next((rest for wr, rest in lanes(rows) if wr.id == when.id), ())
    if t.entity:
        fire_inp = EngineInput("state", entity=t.entity, new=w.ctx.states.get(t.entity), late=inp.late)
    else:
        fire_inp = EngineInput("ha_start", late=inp.late)
    _fire(w, lane, t, fire_inp, set())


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
    row = next((r for r in rows if r.kind in ("block", "when") and r.id == row_id), None)
    due = w.run.timers.pop(key)
    if row is None:
        return
    w.since = min(due, w.ctx.now)
    if row.kind == "when":
        _waited(w, rows, row, name, inp)
    else:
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
    elif inp.kind in ("time", "ha_start"):
        _moment(w, rows, inp)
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


# --- Helpers -----------------------------------------------------------------

def _all(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _all(sub)


def helper_values(a: Automation, rows: tuple[Row, ...], run: RunState, ctx: Ctx) -> dict[str, HelperValue]:
    """What each MAKES row shows now: its block's `helpers(settings, memory, ctx)[value]`. MAKES
    rows are never walked (`handle` acts on WHEN, IF, THEN and block rows only); a key whose block
    publishes nothing for it is left out."""
    by_id = {r.id: r for r in _all(rows) if r.kind == "block"}
    published: dict[str, Mapping] = {}
    out: dict[str, HelperValue] = {}
    for r in _all(rows):
        if r.kind != "makes":
            continue
        row = by_id.get(str(r.settings.get("block")))
        block = blocks.REGISTRY.get(row.block or "") if row is not None else None
        helpers = getattr(block, "helpers", None)
        if helpers is None:
            continue
        if row.id not in published:
            published[row.id] = helpers(row.settings, run.memory.get(row.id, {}), ctx) or {}
        key, name = str(r.settings.get("key") or r.id), str(r.settings.get("value") or r.settings.get("key"))
        if r.settings.get("each"):  # one helper per zone: "<value>_<zone>" published, "<key>_<zone>" shown
            for k, value in published[row.id].items():
                if k.startswith(f"{name}_"):
                    out[f"{key}_{k.removeprefix(name + '_')}"] = value
            continue
        value = published[row.id].get(name)
        if value is not None:
            out[key] = value
    return out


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
    """Lane trigger entities (and the distance sensor of a trigger with a limit), every block's
    watches, every `keep_on_while`."""
    out = {t.entity for r in rows if r.kind == "when" for t in r.triggers if t.entity}
    out |= {t.distance for r in rows if r.kind == "when" for t in r.triggers
            if t.kind == "state" and t.distance and t.within_m}
    for r in rows:
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        if block is not None:
            out |= set(block.watches(r.settings))
    return frozenset(out | _keep_on_while(rows))


def next_time(rows, after: datetime, tz) -> datetime | None:
    """The next moment (UTC, after `after`) one of the rows' `time` triggers fires."""
    times = [basic.next_at(t, after, tz) for r in rows if r.kind == "when" for t in r.triggers if t.kind == "time"]
    return min((x for x in times if x is not None), default=None)


def next_due(run: RunState) -> datetime | None:
    """The earliest timer or (not kept) pending action."""
    times = [*run.timers.values(), *(p.due for p in run.pending.values() if not p.kept)]
    return min(times, default=None)
