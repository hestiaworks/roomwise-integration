"""The block file: parse, check, write back, complete. Pure module.

One YAML file per block; the file name is its id (`^[a-z][a-z0-9_]*$`, never a built-in block's
kind). Keys, in the order `dump_block` writes them: `block`, `name`, `kind` (`steps` | `states`),
`version`, `from` (`{block, version}`: a My blocks copy of a Library block), `next_id`,
`sections`, `inputs` (the recipe file's input format), `outputs` (what a recipe branches on), then
`steps` (kind steps) or `remember`, `start` and `states` (kind states), then `makes` and `words`.

**Built from steps**: `if`, `then`, `block` and `give: <output>` steps, as a recipe's, but no
`when` (the recipe says when); each output given once. A recipe step that uses one is expanded
where it stands (`expand.py`).

**State machine**: `remember: {key: start value}` (kept through restarts), `start: <state>`,
`states: {name: {on: [way, …], after: {in: <duration>, go: …}}}`. A way out (`Transition`):
`when:` an event — `{sensor: $x, to:, from:}` (a change) or `{sensor: $x, above: | below:}` (a
number crossing); `for:` the event holds that long first; `if:` one condition — `{state: $x, is:}`,
`{numeric: $x, above:, below:}`, `{period: […]}`, `{memory: <key | since>, is: | above: | below: |
older_than:}`; `go:` the state it moves to (none: it stays, nothing starts again); `give:` an
output; `set: {key: <literal | $input | now | {reading: $x} | {add: n}>}`; `do:` a list of recipe
`then` maps (each with `holds: true` if it holds); `say:` the Activity sentence (`{input}`,
`{remembered key}`, `{state}`). A duration is "30 s" / "5 min" / "1 h", a number of seconds, or a
`$input` of kind seconds, minutes or hours. Checked before it runs: every state reachable from
`start`, every `go:` a state, every `after:` goes somewhere, every `give:` an output, every `set:`
(and `memory:`) key remembered, and no loop of ways that could all run at once (none with a
`for:`; an `after:` always waits).

`parse_block` gives the file and its problems, each with its line; any error: no file. Never raises.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

import yaml

from .. import blocks
from .fileformat import (
    CANT_READ, PERIODS, RESERVED, WORDS_ONLY, FileProblem, Input, Section, Suggestion, _block, _Check, _close, _either,
    _fits, _flow, _input_map, _kind_detail, _lenient, _lenient_inputs, _Lines, _mean, _plain, _ranked, _scalar,
    _show, file_blocks)
from .filters import FILTERS
from .kinds import KINDS

BLOCK_KINDS = ("steps", "states")
TOP_KEYS = ("block", "name", "kind", "version", "from", "next_id", "sections", "inputs", "outputs", "steps",
            "remember", "start", "states", "makes", "words")
STATE_KEYS = ("on", "after")
WAY_KEYS = ("when", "for", "if", "go", "give", "set", "do", "say")
AFTER_KEYS = ("in", "go", "give", "set", "do", "say")
WHEN_KEYS = ("sensor", "to", "from", "above", "below")
IF_KINDS = ("state", "numeric", "period", "memory")
IF_KEYS = ("is", "above", "below", "older_than")
TIME_KINDS = {"seconds": 1, "minutes": 60, "hours": 3600}
SINCE = "since"  # `memory: since`: when the current state began
_ID = re.compile(r"[a-z][a-z0-9_]*")
_REF = re.compile(r"\$([A-Za-z_]\w*)((?:\|[^|$\s]+)*)")
_DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(s|min|h)")
_UNIT = {"s": 1, "min": 60, "h": 3600}
_HOLE = re.compile(r"\{([^{}]*)\}")


# --- The file ------------------------------------------------------------------------------

@dataclass(frozen=True)
class Transition:
    """A way out of a state (`after:` too: its `when` is None and `for_` holds its `in:`)."""

    when: Mapping | None
    for_: Any = None
    if_: Mapping | None = None
    go: str | None = None
    give: str | None = None
    set: Mapping = field(default_factory=dict)
    do: tuple[Mapping, ...] = ()
    say: str = ""
    line: int = field(default=0, compare=False)  # where it is written (for the page; not what it is)


@dataclass(frozen=True)
class State:
    name: str
    on: tuple[Transition, ...] = ()
    after: Transition | None = None


@dataclass(frozen=True)
class BlockFile:
    id: str
    name: str
    kind: Literal["steps", "states"]
    version: int
    inputs: tuple[Input, ...]
    sections: tuple[Section, ...]
    outputs: tuple[str, ...]
    steps: tuple[Mapping, ...] = ()
    remember: Mapping[str, Any] = field(default_factory=dict)
    start: str | None = None
    states: Mapping[str, State] = field(default_factory=dict)
    makes: Mapping = field(default_factory=dict)
    words: Mapping = field(default_factory=dict)
    from_: tuple[str, int] | None = None
    next_id: int = 1
    text: str = ""


def duration_s(spec: Any, inputs: Mapping[str, Input], form: Mapping) -> float | None:
    """A duration in seconds: "30 s", "5 min", "1 h", a number of seconds, or `$input` of kind
    seconds, minutes or hours (the form's value, else its default). None: it isn't one."""
    if isinstance(spec, bool):
        return None
    if isinstance(spec, (int, float)):
        return float(spec) if spec >= 0 else None
    if not isinstance(spec, str):
        return None
    if m := _REF.fullmatch(spec.strip()):
        inp = inputs.get(m.group(1))
        if inp is None or inp.kind not in TIME_KINDS:
            return None
        v = form.get(inp.key)
        if v is None and not (isinstance(inp.default, str) and inp.default.startswith("house.")):
            v = inp.default
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        return float(v) * TIME_KINDS[inp.kind]
    if m := _DURATION.fullmatch(spec.strip()):
        return float(m.group(1)) * _UNIT[m.group(2)]
    return None


# --- Checks --------------------------------------------------------------------------------

class _BlockCheck(_Check):
    """The recipe file's checks, and a block file's own."""

    def __init__(self, lines: _Lines, block_id: str, known: Mapping[str, BlockFile]):
        super().__init__(lines)
        self.block_id = block_id
        self.known = known
        self.file_blocks = known
        self.outputs: tuple[str, ...] = ()
        self.given: dict[str, tuple] = {}
        self.used: list[tuple[str, tuple]] = []  # (block named by a step, its path): for circles

    # steps

    def block_steps(self, raw: Any) -> tuple[Mapping, ...]:
        if not isinstance(raw, list) or not raw:
            self.add(("steps",), "A block built from steps needs steps: — a list, each with an id: and if:, then:, "
                     "block: or give:.")
            return ()
        for i, step in enumerate(raw):
            self.step(step, ("steps", i), None)
        return tuple(raw)

    def step(self, step: Any, path: tuple, branch: str | None) -> None:
        if isinstance(step, Mapping) and isinstance(step.get("id"), bool):
            self.add((*path, "id"), f"Write this id in quotes, id: \"{'on' if step['id'] else 'off'}\": on and off "
                     "alone read as yes and no.")
            return
        if isinstance(step, Mapping) and "when" in step:
            self.add((*path, "when"), "A block built from steps can’t have a when: step; the recipe says when.",
                     key=True)
            return
        if isinstance(step, Mapping) and "give" in step:
            self._give_step(step, path)
            return
        if isinstance(step, Mapping) and isinstance(step.get("block"), str):
            self.used.append((step["block"], (*path, "block")))
        super().step(step, path, branch)

    def _give_step(self, step: Mapping, path: tuple) -> None:
        sid = step.get("id")
        if not isinstance(sid, str) or not sid:
            self.add(path, "This step needs an id: — a name no other step has.")
        elif sid in self.step_ids:
            self.add((*path, "id"), f"Two steps have the id “{sid}”.")
        else:
            self.step_ids.add(sid)
        for k in step:
            if k not in ("id", "give", "only_if"):
                self.unknown((*path, str(k)), str(k), "part of a give: step", ("id", "give", "only_if"))
        out = step["give"]
        if self.output(out, (*path, "give")):
            if out in self.given:
                self.add((*path, "give"), f"“{out}” is given twice; a block built from steps gives each output once.")
            else:
                self.given[out] = path

    def output(self, out: Any, path: tuple) -> bool:
        if isinstance(out, str) and out in self.outputs:
            return True
        sug = _close(out, self.outputs)
        listed = ", ".join(self.outputs) if self.outputs else "none"
        self.add(path, f"“{out}” isn’t one of this block’s outputs: {listed}.", sug)
        return False

    def circles(self) -> None:
        """A step's block that uses this one, through any number of others."""
        for name, path in self.used:
            trail = self._trail(name, [self.block_id, name])
            if trail is not None:
                self.add(path, "Blocks use each other in a circle: " + " → ".join(trail) + ".")
                return

    def _trail(self, name: str, trail: list[str]) -> list[str] | None:
        if name == self.block_id:
            return trail
        b = self.known.get(name)
        if b is None or len(trail) > 32:
            return None
        for inner in _used_blocks(b.steps):
            if inner in trail[1:]:
                continue
            found = self._trail(inner, [*trail, inner])
            if found is not None:
                return found
        return None

    # state machines

    def duration(self, spec: Any, path: tuple, key: str) -> None:
        if isinstance(spec, bool) or spec is None:
            self.add(path, f"{key}: is a time, like 30 s, 5 min, 1 h or a $setting of seconds, minutes or hours.")
            return
        if isinstance(spec, (int, float)):
            if spec < 0:
                self.add(path, f"{key}: can’t be less than 0.")
            return
        if not isinstance(spec, str):
            self.add(path, f"{key}: is a time, like 30 s, 5 min, 1 h or a $setting of seconds, minutes or hours.")
            return
        if m := _REF.fullmatch(spec.strip()):
            inp = self.inputs.get(m.group(1))
            if inp is not None and inp.kind and inp.kind not in TIME_KINDS:
                self.add(path, f"“{inp.key}” is {inp.kind}; {key}: needs seconds, minutes or hours.")
            return  # an unknown $name is `dollars`' problem
        if not _DURATION.fullmatch(spec.strip()):
            self.add(path, f"“{spec}” isn’t a time. Write it like 30 s, 5 min or 1 h.")

    def remembered(self, key: Any, path: tuple, since: bool = False) -> None:
        if key in self.remember or (since and key == SINCE):
            return
        self.add(path, f"“{key}” isn’t remembered. Add it under remember:.")

    def way(self, raw: Any, path: tuple, after: bool) -> Transition | None:
        keys = AFTER_KEYS if after else WAY_KEYS
        what = "part of after:" if after else "part of a way out"
        if not isinstance(raw, Mapping):
            self.add(path, "after: is {in: 5 min, go: idle}." if after
                     else "A way out is {when: {sensor: $x, above: …}, go: …}.")
            return None
        for k in raw:
            if k not in keys:
                self.unknown((*path, str(k)), str(k), what, keys)
        if after:
            self.duration(raw.get("in"), (*path, "in") if "in" in raw else path, "in")
            if raw.get("go") is None:
                self.add(path, "“after:” has to say where it goes (go:).", key=True)
        else:
            self.when(raw.get("when"), (*path, "when") if "when" in raw else path)
            if "for" in raw:
                self.duration(raw["for"], (*path, "for"), "for")
        if raw.get("if") is not None:
            self.condition(raw["if"], (*path, "if"))
        go = raw.get("go")
        if go is not None and go not in self.state_names:
            sug = _close(go, self.state_names)
            self.add((*path, "go"), f"There’s no state “{go}”.{_mean(sug)}", sug)
        if raw.get("give") is not None:
            self.output(raw["give"], (*path, "give"))
        sets = raw.get("set") or {}
        if not isinstance(sets, Mapping):
            self.add((*path, "set"), "set: is {remembered key: value}.")
            sets = {}
        for k, v in sets.items():
            self.remembered(k, (*path, "set", str(k)))
            if isinstance(v, Mapping) and not (len(v) == 1 and next(iter(v)) in ("reading", "add")):
                self.add((*path, "set", str(k)), "set: gives each a value, now, {reading: $sensor} or {add: 1}.")
        do = raw.get("do") or []
        if not isinstance(do, list):
            self.add((*path, "do"), "do: is a list of actions, like [{light_off: $lights}].")
            do = []
        for i, act in enumerate(do):
            ap = (*path, "do", i)
            if not isinstance(act, Mapping):
                self.add(ap, "Each of do: is one action, like {light_off: $lights}.")
                continue
            self._then({"then": {k: v for k, v in act.items() if k != "holds"}}, ap)
        say = raw.get("say")
        if say is not None and not isinstance(say, str):
            self.add((*path, "say"), "say: is the words Activity shows.")
        elif isinstance(say, str):
            self.say(say, (*path, "say"))
        return Transition(None if after else (dict(raw["when"]) if isinstance(raw.get("when"), Mapping) else None),
                          raw.get("in") if after else raw.get("for"),
                          dict(raw["if"]) if isinstance(raw.get("if"), Mapping) else None,
                          None if go is None else str(go), None if raw.get("give") is None else str(raw["give"]),
                          dict(sets), tuple(dict(x) for x in do if isinstance(x, Mapping)),
                          "" if not isinstance(say, str) else say, self.lines.at(path, key=True))

    def when(self, raw: Any, path: tuple) -> None:
        if not isinstance(raw, Mapping) or "sensor" not in raw:
            self.add(path, "when: is {sensor: $x, to: …} or {sensor: $x, above: …}.")
            return
        for k in raw:
            if k not in WHEN_KEYS:
                self.unknown((*path, str(k)), str(k), "part of when:", WHEN_KEYS)
        change = [k for k in ("to", "from") if k in raw]
        number = [k for k in ("above", "below") if k in raw]
        if change and number:
            self.add(path, "A when: is a change (to:, from:) or a number crossing (above:, below:), not both.")
        elif not change and not number:
            self.add(path, "when: says what it waits for: to:, from:, above: or below:.")

    def condition(self, raw: Any, path: tuple) -> None:
        if not isinstance(raw, Mapping) or len([k for k in raw if k in IF_KINDS]) != 1:
            self.add(path, "if: is one of " + _either([f"{k}:" for k in IF_KINDS]) + ".")
            return
        for k in raw:
            if k not in IF_KINDS and k not in IF_KEYS:
                self.unknown((*path, str(k)), str(k), "something a condition has", (*IF_KINDS, *IF_KEYS))
        if "memory" in raw:
            self.remembered(raw["memory"], (*path, "memory"), since=True)
            if "older_than" in raw:
                self.duration(raw["older_than"], (*path, "older_than"), "older_than")
        elif "older_than" in raw:
            self.add((*path, "older_than"), "older_than: is for memory:.", key=True)
        if "period" in raw:
            periods = raw["period"] if isinstance(raw["period"], list) else [raw["period"]]
            for p in periods:
                if p not in PERIODS:
                    self.add((*path, "period"), f"There is no “{p}” time of day.", _close(p, PERIODS))

    def say(self, text: str, path: tuple) -> None:
        known = [*self.inputs, *self.remember, "state", SINCE, *RESERVED]
        for m in _HOLE.finditer(text):
            name, *filters = [x.strip() for x in m.group(1).split("|")]
            if name not in known:
                sug = _close(name, known)
                self.add(path, f"There’s no setting “{name}”.{_mean(sug)}", sug)
            for f in filters:
                fname = f.partition(":")[0].strip()
                if fname not in FILTERS:
                    sug = _close(fname, FILTERS)
                    self.add(path, f"There’s no word filter “{fname}”.{_mean(sug)}", sug)

    def states_of(self, raw: Any, start: Any) -> dict[str, State]:
        if start is None:
            self.add(("start",), "start: names the state it begins in, like idle.")
        if not isinstance(raw, Mapping) or not raw:
            self.add(("states",), "states: is each state and its ways out: idle: {on: […], after: {…}}.")
            return {}
        self.state_names = [str(k) for k in raw]
        out: dict[str, State] = {}
        for name, spec in raw.items():
            name = str(name)
            path = ("states", name)
            if not _ID.fullmatch(name):
                self.add(path, f"“{name}” isn’t a state’s name: small letters, digits and _.", key=True)
            if spec is None:
                out[name] = State(name)
                continue
            if not isinstance(spec, Mapping):
                self.add(path, f"“{name}” is {{on: […], after: {{…}}}}.", key=True)
                continue
            # YAML reads a bare `on:` key as yes: it is the state's `on:`
            spec = {("on" if k is True else k): v for k, v in spec.items()}
            for k in spec:
                if k not in STATE_KEYS:
                    self.unknown((*path, str(k)), str(k), "part of a state", STATE_KEYS)
            ways = spec.get("on") or []
            if not isinstance(ways, list):
                self.add((*path, "on"), "on: is a list of ways out, each {when: …, go: …}.")
                ways = []
            on = tuple(w for i, raw_way in enumerate(ways)
                       if (w := self.way(raw_way, (*path, "on", i), after=False)) is not None)
            after = self.way(spec["after"], (*path, "after"), after=True) if spec.get("after") is not None else None
            out[name] = State(name, on, after)
        if start is None:
            pass
        elif start not in out:
            sug = _close(start, out)
            self.add(("start",), f"There’s no state “{start}”.{_mean(sug)}", sug)
        elif out:
            self.reachable(str(start), out)
            self.instant_loops(out)
        return out

    def reachable(self, start: str, states: Mapping[str, State]) -> None:
        ways = [t for s in states.values() for t in (*s.on, *((s.after,) if s.after else ()))]
        if any(t.go is not None and t.go not in states for t in ways):
            return  # a misspelt go: says so itself; what it cuts off would only repeat it
        seen, todo = {start}, [start]
        while todo:
            s = states.get(todo.pop())
            for t in (*(s.on if s else ()), *((s.after,) if s and s.after else ())):
                if t.go in states and t.go not in seen:
                    seen.add(t.go)
                    todo.append(t.go)
        for name in states:
            if name not in seen:
                self.add(("states", name), f"No way leads to “{name}”. Add one, or remove the state.", key=True)

    def instant_loops(self, states: Mapping[str, State]) -> None:
        """A loop of ways out with no `for:` (an `after:` always waits): it could go round for ever."""
        edges = {n: [(t.go, t) for t in s.on if t.go in states and t.for_ is None] for n, s in states.items()}
        for first in states:
            loop = self._loop(first, edges, [first])
            if loop is None:
                continue
            names, way = loop
            self.problems.append(FileProblem(way.line, _loop_words(names)))
            return

    def _loop(self, at: str, edges, trail: list[str]):
        for to, t in edges[at]:
            if to == trail[0]:
                return trail, self._first_way(trail, edges)
            if to not in trail:
                found = self._loop(to, edges, [*trail, to])
                if found is not None:
                    return found
        return None

    @staticmethod
    def _first_way(trail: list[str], edges) -> Transition:
        nxt = trail[1] if len(trail) > 1 else trail[0]
        return next(t for to, t in edges[trail[0]] if to == nxt)

    def block_makes(self, makes: Mapping, kind: str, steps, states: Mapping | None = None) -> None:
        inner = {str(st.get("id")) for st in _all_steps(steps) if isinstance(st, Mapping) and "block" in st}
        for key, spec in makes.items():
            path = ("makes", str(key))
            if not isinstance(spec, Mapping):
                self.add(path, "A helper is {value, domain, name}.")
                continue
            for k in spec:
                if k not in ("block", "value", "domain", "name", "id", "optional", "device_class", "unit",
                             "state_class", "options"):
                    self.unknown((*path, str(k)), str(k), "part of a helper",
                                 ("value", "domain", "name", "id", "device_class", "unit", "state_class", "options"))
            if spec.get("domain", "sensor") not in ("sensor", "binary_sensor"):
                self.add((*path, "domain"), "domain: is sensor or binary_sensor.")
            if kind == "states":
                value = spec.get("value", key)
                if value != "state" and value not in self.remember:
                    self.add((*path, "value"), f"value: is state or a remembered key, not “{value}”.")
                options = spec.get("options")
                if value == "state" and isinstance(options, list) and states:
                    said = {str(o) for o in options}
                    for name in states:
                        if name not in said:
                            self.add((*path, "options"), f"“{name}” isn’t in options:. Add it, or the helper can’t show it.")
            elif str(spec.get("block")) not in inner:
                sug = _close(str(spec.get("block")), inner)
                self.add((*path, "block"), f"block: names the block step that fills it.{_mean(sug)}", sug)


def _loop_words(names: list[str]) -> str:
    if len(names) == 1:
        return f"“{names[0]}” can go back to itself at once, for ever. Give that way a for:."
    said = [f"“{n}”" for n in names]
    both = " and ".join(said) if len(said) == 2 else ", ".join(said[:-1]) + " and " + said[-1]
    return f"{both} can switch back and forth at once, for ever. Give one of the ways a for: or an after:."


def _all_steps(steps):
    for st in steps or ():
        if not isinstance(st, Mapping):
            continue
        yield st
        for sub in (st.get("branches") or {}).values() if isinstance(st.get("branches"), Mapping) else ():
            yield from _all_steps(sub if isinstance(sub, list) else ())


def _used_blocks(steps) -> list[str]:
    return [st["block"] for st in _all_steps(steps) if isinstance(st.get("block"), str)]


# --- Parse ---------------------------------------------------------------------------------

def parse_block(text: str, file_id: str | None = None, known: Mapping[str, BlockFile] | None = None, *,
                words: bool = True) -> tuple[BlockFile | None, list[FileProblem]]:
    """The block and its problems (errors and warnings, by line). Any error: no block. `known`:
    the other file blocks (a step may use them; a circle through them is refused); None: those
    in use (`recipes.FILE_BLOCKS`), this one left out. `words=False`: its `words:` are neither read
    nor checked. Never raises."""
    if known is None:
        known = {k: v for k, v in file_blocks().items() if k != file_id}
    try:
        return _parse(text, file_id, known, words)
    except Exception as err:  # noqa: BLE001 - a file, however odd, is a problem, never a crash
        return None, [FileProblem(1, f"{CANT_READ}: {type(err).__name__}: {err}.", retry=True)]


def parse_block_steps_first(text: str, file_id: str | None = None, known: Mapping[str, BlockFile] | None = None
                            ) -> tuple[BlockFile | None, list[FileProblem]]:
    """As `parse_block`, for a block that runs (`fileformat.parse_steps_first`'s rule): one whose
    only errors are in its `words:` is read without its words — its steps or states as written —
    with one problem (`words_only`) at the first of them. Any other error: no block."""
    b, problems = parse_block(text, file_id, known)
    if b is not None:
        return b, problems
    bare, bare_problems = parse_block(text, file_id, known, words=False)
    if bare is None:
        return None, problems
    in_words = [p for p in problems if p.severity == "error" and p not in bare_problems]
    if not in_words:
        return None, problems
    first = in_words[0]
    more = f" ({len(in_words) - 1} more in its words.)" if len(in_words) > 1 else ""
    return bare, [FileProblem(first.line, f"{first.text}{more} {WORDS_ONLY}", first.suggestion, "error",
                              words_only=True), *bare_problems]


def _parse(text: str, file_id: str | None, known: Mapping[str, BlockFile],
           read_words: bool = True) -> tuple[BlockFile | None, list[FileProblem]]:
    try:
        node = yaml.compose(text, Loader=yaml.SafeLoader)
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None) or getattr(e, "context_mark", None)
        what = getattr(e, "problem", None) or "it isn’t YAML"
        return None, [FileProblem(mark.line + 1 if mark else 1, f"This line can’t be read: {what}.")]
    if not isinstance(data, Mapping):
        return None, [FileProblem(1, "A block file starts with block: and its id, then name:, kind: and inputs:.")]
    bid = data.get("block")
    c = _BlockCheck(_Lines(node), bid if isinstance(bid, str) else (file_id or ""), known)
    for k in data:
        if k not in TOP_KEYS:
            c.unknown((str(k),), str(k), "part of a block file", TOP_KEYS)
    if not isinstance(bid, str) or not bid:
        c.add(("block",), "The file starts with block: and its id.")
        bid = file_id or ""
    elif not _ID.fullmatch(bid):
        c.add(("block",), "block: is the id: a small letter first, then small letters, digits and _.")
    elif bid in blocks.BUILTIN:
        c.add(("block",), f"“{bid}” is a built-in block. Pick another name.")
    elif file_id is not None and bid != file_id:
        c.add(("block",), f"block: is “{bid}” but the file is {file_id}.yaml — they have to be the same.", file_id)
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        c.add(("name",), "Give the block a name: name: …", key=True)
        name = bid
    kind = data.get("kind")
    if kind not in BLOCK_KINDS:
        c.add(("kind",), "kind: is steps or states.", _close(kind, BLOCK_KINDS) if isinstance(kind, str) else None,
              key="kind" not in data)
    version = data.get("version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        c.add(("version",), "version: is a whole number, 1 or more.")
        version = 1
    from_ = None
    raw_from = data.get("from")
    if raw_from is not None:
        if isinstance(raw_from, Mapping) and isinstance(raw_from.get("block"), str) \
                and isinstance(raw_from.get("version"), int):
            from_ = (raw_from["block"], raw_from["version"])
        else:
            c.add(("from",), "from: is {block: <id>, version: <number>}.")
    next_id = data.get("next_id", 1)
    if not isinstance(next_id, int) or isinstance(next_id, bool) or next_id < 1:
        c.add(("next_id",), "next_id: is a whole number, 1 or more.")
        next_id = 1
    sections = c.sections(data.get("sections"))
    inputs = c.inputs_of(data.get("inputs"), sections)
    c.inputs = {i.key: i for i in inputs}
    raw_inputs = data.get("inputs")
    if isinstance(raw_inputs, Mapping):
        c.inputs = {**{str(k): Input(str(k), "") for k in raw_inputs}, **c.inputs}
    raw_outputs = data.get("outputs") or []
    if not isinstance(raw_outputs, list) or not all(isinstance(o, str) and _ID.fullmatch(o) for o in raw_outputs):
        c.add(("outputs",), "outputs: is a list of names, like [started, finished].")
        raw_outputs = [o for o in raw_outputs if isinstance(o, str)] if isinstance(raw_outputs, list) else []
    c.outputs = tuple(dict.fromkeys(raw_outputs))
    steps: tuple[Mapping, ...] = ()
    remember: dict[str, Any] = {}
    start = None
    states: dict[str, State] = {}
    if kind == "steps":
        for k in ("remember", "start", "states"):
            if k in data:
                c.add((k,), f"{k}: is for a block with states (kind: states).", key=True)
        steps = c.block_steps(data.get("steps"))
        c.dollars(data.get("steps"), ("steps",))
        c.circles()
    elif kind == "states":
        if "steps" in data:
            c.add(("steps",), "steps: is for a block built from steps (kind: steps).", key=True)
        raw_remember = data.get("remember") or {}
        if not isinstance(raw_remember, Mapping):
            c.add(("remember",), "remember: is each key and its start value: {count: 0}.")
            raw_remember = {}
        for k in raw_remember:
            if k in ("state", SINCE):
                c.add(("remember", str(k)), f"“{k}” is taken: it is the machine’s own. Call it something else.",
                      key=True)
        remember = {str(k): v for k, v in raw_remember.items()}
        c.remember = remember
        start = data.get("start")
        states = c.states_of(data.get("states"), start)
        c.dollars(data.get("states"), ("states",))
    makes = data.get("makes") or {}
    if not isinstance(makes, Mapping):
        c.add(("makes",), "makes: is key: {value, domain, name}.")
        makes = {}
    if kind in BLOCK_KINDS:
        c.remember = remember
        c.block_makes(makes, kind, steps, states)
    words = c.words(data.get("words")) if read_words else {}
    problems = sorted(c.problems, key=lambda p: p.line)
    if any(p.severity == "error" for p in problems):
        return None, problems
    return BlockFile(bid, name.strip(), kind, version, inputs, sections, c.outputs, steps, remember,
                     None if start is None else str(start), states, makes, words, from_, next_id, text), problems


_BlockCheck.remember = {}  # type: ignore[attr-defined] - set per file before the states are read
_BlockCheck.state_names = []  # type: ignore[attr-defined]


# --- Writing it back -----------------------------------------------------------------------

def _way_map(t: Transition, after: bool) -> dict:
    out: dict[str, Any] = {}
    if after:
        out["in"] = t.for_
    else:
        out["when"] = _plain(t.when)
        if t.for_ is not None:
            out["for"] = t.for_
    if t.if_ is not None:
        out["if"] = _plain(t.if_)
    for k in ("go", "give"):
        if getattr(t, k) is not None:
            out[k] = getattr(t, k)
    if t.set:
        out["set"] = _plain(t.set)
    if t.do:
        out["do"] = _plain(t.do)
    if t.say:
        out["say"] = t.say
    return out


def dump_block(b: BlockFile) -> str:
    """The file in its canonical form: the documented key order; each input one flow mapping on its
    own line; each way out of a state one flow mapping on its own line."""
    lines = [f"block: {_scalar(b.id)}", f"name: {_scalar(b.name)}", f"kind: {b.kind}", f"version: {b.version}"]
    if b.from_ is not None:
        lines.append(f"from: {_flow({'block': b.from_[0], 'version': b.from_[1]})}")
    if b.next_id != 1:
        lines.append(f"next_id: {b.next_id}")
    if b.sections:
        lines.append("sections:")
        width = max(len(s.key) for s in b.sections) + 1
        for s in b.sections:
            spec = {"title": s.title, **({"sub": s.sub} if s.sub else {})}
            lines.append(f"  {(s.key + ':').ljust(width)} {_flow(spec)}")
    if b.inputs:
        lines.append("inputs:")
        width = max(len(i.key) for i in b.inputs) + 1
        for i in b.inputs:
            lines.append(f"  {(i.key + ':').ljust(width)} {_flow(_input_map(i))}")
    lines.append(f"outputs: {_flow(list(b.outputs))}")
    if b.kind == "steps":
        lines.append(_block("steps", _plain(b.steps)))
    else:
        if b.remember:
            lines.append(f"remember: {_flow(_plain(b.remember))}")
        lines.append(f"start: {_scalar(b.start)}")
        lines.append("states:")
        for name, s in b.states.items():
            if not s.on and s.after is None:
                lines.append(f"  {name}: {{}}")
                continue
            lines.append(f"  {name}:")
            if s.on:
                lines.append("    on:")
                lines += [f"      - {_flow(_way_map(t, False))}" for t in s.on]
            if s.after is not None:
                lines.append(f"    after: {_flow(_way_map(s.after, True))}")
    if b.makes:
        lines.append(_block("makes", _plain(b.makes)))
    if b.words:
        lines.append(_block("words", _plain(b.words)))
    return "\n".join(lines) + "\n"


# --- Completion ----------------------------------------------------------------------------

_BLOCK_FITS = {"in": tuple(TIME_KINDS), "older_than": tuple(TIME_KINDS), "for": tuple(TIME_KINDS)}


def complete_block(text: str, line: int, col: int) -> list[Suggestion]:
    """What fits at the cursor (`line` from 1, `col` = characters before it on that line): states
    after `go:`, outputs after `give:`, remembered keys (and `since`) after `memory:`, remembered
    keys as a `set:` key, the file's inputs after `$`, kinds after `type:`, blocks after a step's
    `block:` ("built in", "steps" or "states")."""
    lines = text.split("\n")
    cur = lines[line - 1] if 0 < line <= len(lines) else ""
    before = cur[:max(col, 0)]
    data = _lenient(text, line)
    if m := re.search(r"\bgo:\s*(\w*)$", before):
        states = data.get("states") if isinstance(data.get("states"), Mapping) else {}
        return [Suggestion(str(s), "state") for s in _ranked(sorted(str(k) for k in states), m.group(1))]
    if m := re.search(r"\bgive:\s*(\w*)$", before):
        outputs = data.get("outputs") if isinstance(data.get("outputs"), list) else []
        return [Suggestion(str(o), "output") for o in _ranked([str(o) for o in outputs], m.group(1))]
    remember = [str(k) for k in data.get("remember")] if isinstance(data.get("remember"), Mapping) else []
    if m := re.search(r"\bmemory:\s*(\w*)$", before):
        return [Suggestion(k, "remembered" if k != SINCE else "when this state began")
                for k in _ranked(sorted(remember) + [SINCE], m.group(1))]
    if m := re.search(r"\bset:\s*\{(?:[^{}]*,)?\s*(\w*)$", before):
        return [Suggestion(k, "remembered") for k in _ranked(remember, m.group(1))]
    if m := re.search(r"\$(\w*)$", before):
        typed = m.group(1)
        key = re.search(r"(\w+):\s*\$\w*$", before)
        fit = (_BLOCK_FITS.get(key.group(1)) or _fits(key.group(1), cur)) if key else ()
        inputs = _lenient_inputs(text, line)
        ranked = _ranked(list(inputs), typed, fits=lambda k: inputs[k].get("type") in fit)

        def detail(k: str) -> str:
            spec = inputs[k]
            kind = str(spec.get("type") or "")
            return f"{kind} · {_show(spec['default'])}" if spec.get("default") is not None else kind
        return [Suggestion(f"${k}", detail(k)) for k in ranked]
    if m := re.search(r"\btype:\s*([^,{}]*)$", before):
        return [Suggestion(k.name, _kind_detail(k))
                for k in _ranked(list(KINDS.values()), m.group(1).strip(), name=lambda k: k.name)]
    if (m := re.search(r"\bblock:\s*(\w*)$", before)) and not cur.startswith("block:"):
        files = file_blocks()
        found = {k: "built in" for k in sorted(blocks.BUILTIN)}
        found.update({k: f.kind for k, f in sorted(files.items())})
        return [Suggestion(k, found[k]) for k in _ranked(list(found), m.group(1))]
    return []
