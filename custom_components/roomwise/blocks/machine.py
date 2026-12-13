"""State-machine blocks: a `kind: states` block file, run. Pure module.

One generic block (`MachineBlock`) per state-machine file, registered under the file's id
(`blocks.use_files`). Its memory, under its row id as any block's:
`{"state": str, "since": iso, "vars": {remembered key: value}, "held": {"<state>.<n>": iso}}` —
`held`: since when the event of the state's way `n` (one with a `for:`) has held. Timers, by bare
name: `after` (the state's `after:`) and `for.<state>.<n>` (way `n`'s `for:`).

How it runs:
- **Entering a state** (`since` = now) arms its `after:` and looks at the readings as they are: a
  way whose event already holds arms its `for:` (held from now), or with no `for:` is taken. A hold
  of the state it left whose way has the same `when:` (and a `for:`) goes on counting from when it
  began (`carried`): "above 10 W for 2 min" is about the power, not the state.
- **A reading changes**: a way with no `for:` is taken on the change itself (a number crossing its
  limit, a sensor going to `to:` from `from:`), when its `if:` holds; a way with a `for:` starts
  holding (its timer armed), and a change that ends the event drops the hold (its timer
  cancelled). A number that can't be read (unavailable) changes no hold.
- **A `for:` timer**: the way is taken if its event still holds and its `if:` does; an `if:` on
  `memory: … older_than:` that isn't yet is waited for (the timer armed again for then).
- **`start`** (and being switched on) takes no way: `after:` is armed again from `since`, each
  hold's `for:` from when it began (a hold whose event no longer holds is dropped, an event that
  holds now and wasn't held starts holding now). Catch-up decides what was due meanwhile, as for
  any block's timers. A state in memory the file doesn't have starts again at `start` (a line says so).
- **A way taken**: `set:`, then `do:` (commands, `holds` as written), then `go:` (no `go:`: it
  stays, nothing is entered again), then `give:` (outcome data: the remembered values, `state`,
  `since`); its Activity line is its `say:`, else "<Name>: idle → running".
- More than `MAX_TRANSITIONS` ways on one input: it stops where it is, says so, and the result's
  `runaway` words become a Problem (the automation keeps running).
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from ..house import HouseSettings
from ..recipes.blockfile import SINCE, BlockFile, Transition, duration_s
from ..recipes.compile import Values, _action
from ..recipes.words import _parse, _Render
from .base import Command, Ctx, HelperValue, Input, Link, LogLine, Outcome, Reading, Result, Timer

MAX_TRANSITIONS = 10
BURST = timedelta(seconds=1)  # runs this close after a zero-time re-arm are one cascade
AFTER = "after"
LEFT = "left_after"  # memory: the `since` whose `after:` catch-up left as it was
FOR = "for."
_GONE = ("unavailable", "unknown")


def _iso(t: datetime) -> str:
    return t.isoformat()


def _when(v: Any) -> datetime | None:
    if not isinstance(v, str):
        return None
    try:
        return datetime.fromisoformat(v)
    except ValueError:
        return None


def _word(v: Any) -> Any:
    """`to: on` reads as yes in YAML: a state is said on/off."""
    if isinstance(v, bool):
        return "on" if v else "off"
    return None if v is None else str(v)


def _number(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def _fresh(f: BlockFile, now: datetime, vars_: Mapping | None = None) -> dict:
    kept = vars_ or {}
    return {"state": f.start, "since": _iso(now),
            "vars": {k: copy.deepcopy(kept[k]) if k in kept else copy.deepcopy(v) for k, v in f.remember.items()},
            "held": {}}


def _words(name: str) -> str:
    return name.replace("_", " ")


class _Run:
    """One input through the machine: its working memory and what it gives back."""

    def __init__(self, block: MachineBlock, settings: Mapping, memory: Mapping, ctx: Ctx):
        self.f = block.file
        self.inputs = block.inputs
        self.settings = settings
        self.ctx = ctx
        self.now = ctx.now
        self.vals = Values(self.f, settings, ctx.house)
        self.log: list[LogLine] = []
        self.commands: list[Command] = []
        self.outcomes: list[Outcome] = []
        self.timers: dict[str, datetime] = {}
        self.cancel: list[str] = []
        self.count = 0
        self.trail: list[str] = []
        self.stopped = ""
        self.new = False
        if isinstance(memory, Mapping) and memory.get("state") in self.f.states:
            self.mem = copy.deepcopy(dict(memory))
            self.mem.setdefault("since", _iso(self.now))
            self.mem["vars"] = dict(self.mem.get("vars") or {})
            self.mem["held"] = dict(self.mem.get("held") or {})
            burst = self.mem.get("burst")
            at = _when(burst.get("at")) if isinstance(burst, Mapping) else None
            # the run before re-armed a timer for its own instant: this one, a few ms later by the real
            # clock, goes on counting (a frozen clock gives the same instant)
            if at is not None and isinstance(burst.get("n"), int) and timedelta(0) <= self.now - at < BURST:
                self.count = burst["n"]
        else:
            self.mem = _fresh(self.f, self.now, (memory or {}).get("vars") if isinstance(memory, Mapping) else None)
            self.new = True
            was = memory.get("state") if isinstance(memory, Mapping) else None
            if was is not None:
                self._cancel_all(str(was), (memory.get("held") or {}) if isinstance(memory, Mapping) else {})
                words = (f"{self.f.name}: “{was}” isn’t one of its states, so it starts again at “{self.f.start}”.")
                self.log.append(LogLine(self.now, f"{self.f.name}: starts again", f"“{was}” is gone", words,
                                        (Link("blk", self.f.name, str(self.f.start)),), key=True))

    # what it gives back

    def result(self) -> Result:
        # a timer armed for this very instant runs at once: the changes so far count against the
        # next run's limit, so two zero-time `after:` ways can't ping-pong for ever
        if self.count and any(at <= self.now for at in self.timers.values()):
            self.mem["burst"] = {"at": _iso(self.now), "n": self.count}
        else:
            self.mem.pop("burst", None)
        return Result(self.mem, tuple(self.outcomes), tuple(self.commands),
                      tuple(Timer(n, at) for n, at in self.timers.items()), tuple(self.cancel), tuple(self.log),
                      runaway=self.stopped)

    def arm(self, name: str, at: datetime) -> None:
        self.timers[name] = at
        if name in self.cancel:
            self.cancel.remove(name)

    def drop(self, name: str) -> None:
        self.timers.pop(name, None)
        if name not in self.cancel:
            self.cancel.append(name)

    def _cancel_all(self, state: str, held: Mapping) -> None:
        self.drop(AFTER)
        for key in held:
            self.drop(FOR + str(key))
        s = self.f.states.get(state)
        for n in range(len(s.on) if s else 0):
            self.drop(f"{FOR}{state}.{n}")

    # reading the file

    @property
    def state(self):
        return self.f.states[self.mem["state"]]

    def dur(self, spec: Any) -> float:
        return duration_s(spec, self.inputs, self.settings) or 0.0

    def event(self, t: Transition) -> Mapping:
        out = self.vals.sub(dict(t.when or {}))
        return out if isinstance(out, Mapping) else {}

    def reading(self, entity: Any, inp: Input | None = None) -> Reading | None:
        if inp is not None and inp.entity == entity and inp.new is not None:
            return inp.new
        return self.ctx.states.get(entity) if isinstance(entity, str) else None

    @staticmethod
    def _numeric(w: Mapping) -> bool:
        return "above" in w or "below" in w

    @staticmethod
    def _within(n: float, w: Mapping) -> bool:
        above, below = _number(w.get("above")), _number(w.get("below"))
        return (above is None or n > above) and (below is None or n < below)

    def holds_now(self, w: Mapping, r: Reading | None, held: bool) -> bool | None:
        """Whether the event holds by the reading as it is (None: it can't be read — a number, or a sensor that is missing or unavailable).
        A `from:` is only seen as it changes: it holds afterwards only while already held."""
        if self._numeric(w):
            n = r.number() if r is not None else None
            return None if n is None else self._within(n, w)
        to, frm = _word(w.get("to")), _word(w.get("from"))
        if (r is None or r.state in _GONE) and to not in _GONE:
            return None  # can't be read now (not back yet, unavailable): a hold stays as it is
        if r is None:
            return False
        if frm is not None and not held:
            return False
        if to is not None:
            return r.state == to
        return r.state != frm

    def changed_into(self, w: Mapping, inp: Input) -> bool | None:
        """Whether this change of its sensor is the event (a crossing, or to:/from:)."""
        if self._numeric(w):
            now = self.holds_now(w, inp.new, False)
            if now is None:
                return None
            before = self.holds_now(w, inp.old, False) if inp.old is not None else None
            return now and before is not True
        to, frm = _word(w.get("to")), _word(w.get("from"))
        new = inp.new.state if inp.new is not None else None
        old = inp.old.state if inp.old is not None else None
        if new == old:
            return False
        return (to is None or new == to) and (frm is None or old == frm) and (to is not None or frm is not None)

    def condition(self, t: Transition) -> bool:
        if not t.if_:
            return True
        c = self.vals.sub(dict(t.if_))
        if "memory" in c:
            key = c["memory"]
            v = self.mem.get("since") if key == SINCE else self.mem["vars"].get(key)
            if "older_than" in t.if_:
                at = _when(v)
                return at is None or self.now - at >= timedelta(seconds=self.dur(t.if_["older_than"]))
            if "is" in c:
                return _word(v) == _word(c["is"])
            n = _number(v)
            return n is not None and self._within(n, c)
        if "period" in c:
            periods = c["period"] if isinstance(c["period"], list) else [c["period"]]
            return self.ctx.period in periods
        if "state" in c:
            r = self.reading(c["state"])
            want = c.get("is")
            return r is not None and r.state in [_word(x) for x in (want if isinstance(want, list) else [want])]
        if "numeric" in c:
            r = self.reading(c["numeric"])
            n = r.number() if r is not None else None
            return n is not None and self._within(n, c)
        return True

    def ready_at(self, t: Transition) -> datetime | None:
        """When an `if:` on `memory: … older_than:` comes true by time alone (None: not by time)."""
        if not t.if_ or "memory" not in t.if_ or "older_than" not in t.if_:
            return None
        key = t.if_["memory"]
        at = _when(self.mem.get("since") if key == SINCE else self.mem["vars"].get(key))
        if at is None:
            return None
        ready = at + timedelta(seconds=self.dur(t.if_["older_than"]))
        return ready if ready > self.now else None

    # inputs

    def start(self) -> None:
        """Roomwise started (or the automation was switched on): timers armed again from memory."""
        if self.new:
            self.enter()
            return
        s = self.state
        if s.after is not None and self.mem.get(LEFT) != self.mem["since"]:  # LEFT: catch-up passed it over
            self.arm(AFTER, _when(self.mem["since"]) + timedelta(seconds=self.dur(s.after.for_)))
        for n, t in enumerate(s.on):
            if t.for_ is None:
                continue
            key = f"{s.name}.{n}"
            began = _when(self.mem["held"].get(key))
            now = self.holds_now(self.event(t), self.reading(self.event(t).get("sensor")), began is not None)
            if began is not None and now is False:
                self.mem["held"].pop(key, None)
                self.drop(FOR + key)
            elif began is not None and now:
                self.arm(FOR + key, max(began + timedelta(seconds=self.dur(t.for_)), self.ready_at(t) or began))
            elif began is not None and now is None:  # can't be read yet: the hold counts on from when it began
                self.arm(FOR + key, began + timedelta(seconds=self.dur(t.for_)))
            elif began is None and now:
                self.mem["held"][key] = _iso(self.now)
                self.arm(FOR + key, self.now + timedelta(seconds=self.dur(t.for_)))

    def timer(self, name: str) -> None:
        s = self.state
        if name == AFTER:
            if s.after is not None:
                self.take(s.after, None)
            return
        if not name.startswith(FOR):
            return
        sname, _, n = name.removeprefix(FOR).rpartition(".")
        if sname != s.name or not n.isdigit() or int(n) >= len(s.on):
            return  # a timer of a state it has left: nothing
        key = f"{sname}.{n}"
        if key not in self.mem["held"]:
            return
        t = s.on[int(n)]
        w = self.event(t)
        now = self.holds_now(w, self.reading(w.get("sensor")), True)
        if now is False:
            self.mem["held"].pop(key, None)
        elif now:
            self.held_long_enough(t, key)

    def change(self, inp: Input) -> None:
        s = self.state
        for n, t in enumerate(s.on):
            if self.mem["state"] != s.name or self.stopped:
                return
            w = self.event(t)
            if w.get("sensor") != inp.entity:
                continue
            key = f"{s.name}.{n}"
            if t.for_ is None:
                if self.changed_into(w, inp) and self.condition(t):
                    self.take(t, key)
                continue
            held = key in self.mem["held"]
            # a number holds while it is past its limit; a change (to:, from:) starts holding as it happens
            now = self.holds_now(w, inp.new, True) if held or self._numeric(w) else self.changed_into(w, inp)
            if now is False and held:
                self.mem["held"].pop(key)
                self.drop(FOR + key)
            elif now and not held:
                self.mem["held"][key] = _iso(self.now)
                self.held_long_enough(t, key)
            elif now and held:
                self.held_long_enough(t, key, quiet=True)

    def held_long_enough(self, t: Transition, key: str, quiet: bool = False) -> None:
        """A hold: taken once it has lasted its `for:` and the `if:` holds; else its timer."""
        began = _when(self.mem["held"][key]) or self.now
        due = began + timedelta(seconds=self.dur(t.for_))
        if self.now < due:
            if not quiet:
                self.arm(FOR + key, due)
            return
        if self.condition(t):
            self.take(t, key)
            return
        ready = self.ready_at(t)
        if ready is not None:
            self.arm(FOR + key, ready)

    def enter(self) -> None:
        """The state was just entered: its `after:` armed, its ways looked at by the readings now."""
        s = self.state
        if s.after is not None:
            self.arm(AFTER, self.now + timedelta(seconds=self.dur(s.after.for_)))
        for n, t in enumerate(s.on):
            if self.mem["state"] != s.name or self.stopped:
                return
            w = self.event(t)
            key = f"{s.name}.{n}"
            carried = key in self.mem["held"]  # held since before, in the state it left (`carried`)
            now = self.holds_now(w, self.reading(w.get("sensor")), carried)
            if not now:
                if now is False:
                    self.mem["held"].pop(key, None)
                continue
            if t.for_ is None:
                if self.condition(t):
                    self.take(t, key)
                continue
            if not carried:
                self.mem["held"][key] = _iso(self.now)
            self.held_long_enough(t, key)

    # a way taken

    def take(self, t: Transition, key: str | None) -> None:
        self.count += 1
        old = self.mem["state"]
        if self.count > MAX_TRANSITIONS:
            self.stop(old)
            return
        if key is not None:
            self.mem["held"].pop(key, None)
            self.drop(FOR + key)
        for k, v in t.set.items():
            self.mem["vars"][k] = self.value(k, v)
        for item in t.do:
            action = _action({k: v for k, v in item.items() if k != "holds"}, self.vals)
            if action is not None:
                self.commands.append(Command(action, self.f.name, holds=bool(item.get("holds"))))
        if t.go is not None:
            carried = self.carried(old, t.go)
            self._cancel_all(old, self.mem["held"])
            self.mem.update(state=t.go, since=_iso(self.now), held=carried)
        new = self.mem["state"]
        self.trail.append(new)
        default = f"{self.f.name}: {old} → {new}" if t.go is not None else f"{self.f.name}: still {old}"
        said = self.say(t.say, new) if t.say else default
        self.log.append(LogLine(self.now, said, f"{self.f.name}: {old} → {new}", said,
                                (Link("blk", self.f.name, _words(new)),), key=True))
        if t.give is not None:
            self.outcomes.append(Outcome(t.give, {**copy.deepcopy(self.mem["vars"]), "state": new,
                                                  "since": self.mem["since"]}))
        if t.go is not None:
            self.enter()

    def carried(self, old: str, new: str) -> dict:
        """The holds that go on into the state it moves to: one of its ways with a `for:` whose
        `when:` is the same as a held way's of the state it leaves counts from when that began ("above
        10 W for 2 min" is about the power, not the state). Never into the same state again."""
        if old == new or new not in self.f.states:
            return {}
        began = {}
        for n, t in enumerate(self.f.states[old].on):
            if t.for_ is not None and (at := self.mem["held"].get(f"{old}.{n}")) is not None:
                began.setdefault(_key(t.when), at)
        out = {}
        for n, t in enumerate(self.f.states[new].on):
            if t.for_ is not None and (at := began.get(_key(t.when))) is not None:
                out[f"{new}.{n}"] = at
        return out

    def stop(self, state: str) -> None:
        went = " → ".join(self.trail[-MAX_TRANSITIONS:])
        words = (f"Stopped after {MAX_TRANSITIONS} changes on one event: {self.f.name} went {went}. "
                 f"It stays in “{state}” until the next one.")
        self.log.append(LogLine(self.now, f"{self.f.name}: stopped a loop", f"{MAX_TRANSITIONS} changes on one event",
                                words, (Link("blk", self.f.name, _words(state)),), key=True))
        self.stopped = (f"{self.f.name} changed state {MAX_TRANSITIONS} times on one event, so Roomwise stopped it "
                        f"at “{state}”.")

    def value(self, key: str, v: Any) -> Any:
        if v == "now":
            return _iso(self.now)
        if isinstance(v, Mapping) and "reading" in v:
            r = self.reading(self.vals.sub(v["reading"]))
            n = r.number() if r is not None else None
            return n if n is not None else (r.state if r is not None else None)
        if isinstance(v, Mapping) and "add" in v:
            base = _number(self.mem["vars"].get(key)) or 0
            step = _number(self.vals.sub(v["add"])) or 0
            total = base + step
            return int(total) if total == int(total) else total
        return self.vals.sub(v)

    def say(self, text: str, state: str) -> str:
        """`say:` with its holes: an input as its kind says it, a remembered value, the state."""
        own = {"state": _words(state), SINCE: self.local(self.mem.get("since"))}
        own.update({k: "" if v is None else str(v) for k, v in self.mem["vars"].items()})

        def one(name: str) -> str:
            return own.get(name.strip(), "{" + name + "}")
        filled = "".join(one(part[1:-1]) if part.startswith("{") and part[1:-1].strip() in own else part
                         for part in _split_holes(text))
        return _Render(self.f, self.settings, self.ctx.names, "text", house=self.ctx.house).text(_parse(filled))

    def local(self, iso: Any) -> str:
        at = _when(iso)
        return at.astimezone(self.ctx.tz).strftime("%H:%M") if at is not None else ""


def _key(when: Mapping | None) -> str:
    return repr(sorted((str(k), repr(v)) for k, v in (when or {}).items()))


def _split_holes(text: str) -> list[str]:
    out, buf, i = [], "", 0
    while i < len(text):
        if text[i] == "{" and (end := text.find("}", i)) > 0:
            out += [buf, text[i:end + 1]]
            buf, i = "", end + 1
            continue
        buf += text[i]
        i += 1
    return [*out, buf]


class MachineBlock:
    """A `kind: states` block file as a block (registered under the file's id)."""

    starts_itself = True  # it watches its own sensors: its row may come first
    empty_is_off = False  # catch-up: an overdue timer of it that sends nothing still changes its state

    def __init__(self, file: BlockFile):
        self.file = file
        self.kind = file.id
        self.outcomes = tuple(file.outputs)
        self.inputs = {i.key: i for i in file.inputs}

    def watches(self, settings: Mapping) -> frozenset[str]:
        """The entities of every `when:` and every `if:` on a state or a number."""
        vals = Values(self.file, settings, HouseSettings())
        out: set[str] = set()
        for s in self.file.states.values():
            for t in (*s.on, *((s.after,) if s.after else ())):
                w = vals.sub(dict(t.when or {}))
                if isinstance(w, Mapping) and isinstance(w.get("sensor"), str):
                    out.add(w["sensor"])
                c = vals.sub(dict(t.if_ or {}))
                for k in ("state", "numeric"):
                    if isinstance(c, Mapping) and isinstance(c.get(k), str):
                        out.add(c[k])
        return frozenset(e for e in out if e)

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        run = _Run(self, settings, memory, ctx)
        if inp.kind == "start":
            run.start()
            return run.result()
        if run.new:  # no memory yet (or a state the file no longer has): it enters `start` now
            run.enter()
        elif inp.kind == "timer":
            run.timer(inp.timer or "")
        if inp.kind in ("state", "trigger") and inp.entity is not None and not run.stopped:
            run.change(inp)
        return run.result()

    def left(self, memory: Mapping, name: str) -> dict:
        """Catch-up left this timer as it was (older than the limit): the memory forgets it, so no
        start, and no end of Pause all, arms it again. `after`: the state's `since` is marked;
        a `for.<state>.<n>` hold: forgotten."""
        mem = copy.deepcopy(dict(memory))
        if name == AFTER:
            mem[LEFT] = mem.get("since")
        elif name.startswith(FOR):
            held = dict(mem.get("held") or {})
            held.pop(name.removeprefix(FOR), None)
            mem["held"] = held
        return mem

    def switched_on(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Switched on again (its timers were dropped when it was switched off): armed as at start."""
        run = _Run(self, settings, memory, ctx)
        run.start()
        return run.result()

    def _memory(self, memory: Mapping, ctx: Ctx) -> Mapping:
        if isinstance(memory, Mapping) and memory.get("state") in self.file.states:
            return memory
        return _fresh(self.file, ctx.now)

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        m = self._memory(memory, ctx)
        at = _when(m.get("since"))
        return {"live": _words(str(m["state"])),
                "live_sub": f"since {at.astimezone(ctx.tz):%H:%M}" if at is not None else ""}

    def helpers(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, HelperValue]:
        """`state`, and each remembered value."""
        m = self._memory(memory, ctx)
        out = {"state": HelperValue(m["state"])}
        out.update({k: HelperValue((m.get("vars") or {}).get(k)) for k in self.file.remember})
        return out


def migrate(memory: Mapping, old: BlockFile | None, new: BlockFile, now: datetime) -> tuple[dict, str | None]:
    """The memory for the block's new version, and the Activity sentence when it had to start
    again: a state that is gone starts again at `start`; remembered keys that are gone go, new ones
    take their start values; a hold whose way changed (or is gone) is dropped (its timer is
    re-derived as at `start`)."""
    vars_ = dict(memory.get("vars") or {}) if isinstance(memory, Mapping) else {}
    state = memory.get("state") if isinstance(memory, Mapping) else None
    if state not in new.states:
        out = _fresh(new, now, vars_)
        if state is None:
            return out, None
        return out, f"{new.name} changed: “{state}” is gone, so it starts again at “{new.start}”."
    kept = {k: copy.deepcopy(vars_[k]) if k in vars_ else copy.deepcopy(v) for k, v in new.remember.items()}
    held: dict[str, Any] = {}
    for key, at in (memory.get("held") or {}).items():
        sname, _, n = str(key).rpartition(".")
        if sname != state or not n.isdigit():
            continue
        ways = new.states[state].on
        before = old.states[state].on if old is not None and state in old.states else None
        i = int(n)
        if i < len(ways) and (before is None or (i < len(before) and before[i] == ways[i])):
            held[key] = at
    return {"state": state, "since": memory.get("since") or now.isoformat(), "vars": kept, "held": held}, None
