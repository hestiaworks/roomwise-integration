"""The recipe file: parse, check, write back, complete. Pure module.

One YAML file per recipe; the file name is its id. Keys, in the order `dump` writes them:
`recipe`, `name`, `version`, `from` (`{recipe, version}`: a My recipes copy of a Library recipe),
`next_id` (the next number for a step added on the page), `sections` (`key: {title, sub}`),
`inputs` (`key: {type, default, label, help, section, pair, optional, placeholder, least,
options}`), `steps`, `makes`, `words` (`does`, `line`, `tile`, `outcomes`).

`parse` gives the file and its problems, each with its line (from `yaml.compose`'s marks) and,
where one is close, a suggestion. A file with any error gives `None`: the last good one keeps
running. Warnings (an input with no section) leave the file usable.

Steps: each a mapping with `id:` and one kind — `when:` (a list of triggers), `if:` (one
condition), `then:` (one action), `block:` (with `with:`, `branches:`, `words_for:`) or
`buttons:` (a wall switch's buttons, expanded by code). A trigger is named by its first key:
`sensor:`/`entity:` (a state change), `rise:`, `level:`, `button:`, `time:`, `ha_start:`,
`cover_asked:`. A condition by `period:`, `state:`, `numeric:` or `trigger:`. An action by its
0.1 kind (`light_on: $lights`); keys it doesn't know go to its params; or `then: $key`, an `action`
input. `$key` is an input's value, `$automation_name` the automation's name; `"$key|filter"`
passes it through a value filter (`filters.VALUE_FILTERS`).
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from typing import Any, Literal

import yaml

from .. import blocks
from ..house import HouseSettings
from ..model import ACTION_KINDS
from .filters import FILTERS, VALUE_FILTERS
from .kinds import KINDS, validate_value

PERIODS = ("day", "evening", "night")
TOP_KEYS = ("recipe", "name", "version", "from", "next_id", "sections", "inputs", "steps", "makes", "words", "upgrade")
INPUT_KEYS = ("type", "default", "label", "help", "section", "pair", "optional", "placeholder", "least", "options",
              "per_light")
STEP_KINDS = ("when", "if", "then", "block", "buttons")
_STEP_MORE = {"when": ("settings",), "if": (), "then": ("holds", "settings"),
              "block": ("with", "branches", "words_for", "settings"), "buttons": ("with",)}
TRIGGER_KINDS = {"sensor": "state", "entity": "state", "rise": "rise", "level": "level", "button": "button",
                 "time": "time", "ha_start": "ha_start", "cover_asked": "cover_asked"}
TRIGGER_KEYS = ("to", "from", "for", "within", "distance", "by_hand", "by", "above", "device_id", "topic",
                "click", "wait_min", "for_s", "within_s", "only_if")
CONDITION_KINDS = ("period", "state", "numeric", "trigger")
CONDITION_KEYS = ("is", "above", "below")
WORDS_KEYS = ("does", "line", "tile", "outcomes", "parts")
MAKES_KEYS = ("block", "value", "domain", "name", "id", "optional", "device_class", "unit", "state_class", "options",
              "each")
MAKES_EACH = ("zone",)  # `each: zone`: one helper per electricity tariff zone (`{zone}` in its name and id)
MAKES_DOMAINS = ("sensor", "binary_sensor")
_DOLLAR = re.compile(r"\$([A-Za-z_]\w*)((?:\|[^|$\s]+)*)")
RESERVED = ("automation_name",)  # `$automation_name`: the automation's own name (None when it has none)
_HOLE = re.compile(r"\{([^{}]*)\}")
_HOUSE_FIELDS = {f.name: f for f in fields(HouseSettings)}


# --- The file ------------------------------------------------------------------------------

@dataclass(frozen=True)
class Input:
    key: str
    kind: str
    default: Any = None
    label: str = ""
    help: str = ""
    section: str | None = None
    optional: bool = False
    placeholder: str | None = None
    pair: str | None = None
    least: float | None = None
    options: tuple[str, ...] = ()
    per_light: bool = False  # lights by time of day: a level per light (the table editor)


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    sub: str = ""


@dataclass(frozen=True)
class RecipeFile:
    id: str
    name: str
    version: int
    inputs: tuple[Input, ...]
    sections: tuple[Section, ...]
    steps: tuple[Mapping, ...]
    words: Mapping = field(default_factory=dict)
    makes: Mapping = field(default_factory=dict)
    from_: tuple[str, int] | None = None
    next_id: int = 1
    text: str = ""
    # {version: {new key: "$old_key|value_filter:args"}}: an automation linked at that version or
    # before takes these values, read against the old file's form, when it moves to this file
    upgrade: Mapping[int, Mapping[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class FileProblem:
    line: int
    text: str
    suggestion: str | None = None
    severity: Literal["error", "warning"] = "error"
    retry: bool = False  # not the text's fault (it couldn't be read, its block isn't there yet): read it again
    words_only: bool = False  # only its words can't be said: its steps run as written (`parse_steps_first`)


@dataclass(frozen=True)
class Suggestion:
    text: str
    detail: str


def house_key(default: Any) -> str | None:
    """"house.brightness.evening" → "brightness.evening" (a house-linked default), else None."""
    if isinstance(default, str) and default.startswith("house."):
        return default.removeprefix("house.")
    return None


def _house_error(key: str) -> str | None:
    if key == "notify_targets":  # Settings › Roomwise's default notify targets
        return None
    name, _, sub = key.partition(".")
    f = _HOUSE_FIELDS.get(name)
    if f is None:
        return f"There’s no house setting “{key}”."
    if sub:
        value = getattr(HouseSettings(), name)
        if not isinstance(value, Mapping) or sub not in value:
            return f"There’s no house setting “{key}”."
    return None


# --- Lines ---------------------------------------------------------------------------------

class _Lines:
    """Where each value sits: path (keys and indexes) → 1-based line of its key and of its value."""

    def __init__(self, node: yaml.Node | None):
        self.key: dict[tuple, int] = {}
        self.value: dict[tuple, int] = {}
        if node is not None:
            self._walk(node, ())

    def _walk(self, node: yaml.Node, path: tuple) -> None:
        self.value[path] = node.start_mark.line + 1
        self.key.setdefault(path, node.start_mark.line + 1)
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                p = (*path, str(k.value))
                self.key[p] = k.start_mark.line + 1
                self._walk(v, p)
        elif isinstance(node, yaml.SequenceNode):
            for i, v in enumerate(node.value):
                self.key[(*path, i)] = v.start_mark.line + 1
                self._walk(v, (*path, i))

    def at(self, path: tuple, key: bool = False) -> int:
        table = self.key if key else self.value
        while path and path not in table:
            path = path[:-1]
        return table.get(path, 1)


def _close(word: Any, options) -> str | None:
    found = difflib.get_close_matches(str(word).lower(), [str(o).lower() for o in options], n=1, cutoff=0.6)
    if not found:
        return None
    return next(str(o) for o in options if str(o).lower() == found[0])


def _mean(suggestion: str | None) -> str:
    return f" Did you mean {suggestion}?" if suggestion else ""


def _words(name: str) -> str:
    return name.replace("_", " ")


def _either(items) -> str:
    items = [_words(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


# --- Checks --------------------------------------------------------------------------------

class _Check:
    def __init__(self, lines: _Lines):
        self.lines = lines
        self.problems: list[FileProblem] = []
        self.inputs: dict[str, Input] = {}
        self.step_ids: set[str] = set()
        self.parts: set[str] = set()  # `words: parts:` names, for `each:`
        self.file_blocks: Mapping | None = None  # the blocks of files a `block:` may name (None: `FILE_BLOCKS`)

    def add(self, path: tuple, text: str, suggestion: str | None = None, *, key: bool = False,
            severity: Literal["error", "warning"] = "error", retry: bool = False) -> None:
        self.problems.append(FileProblem(self.lines.at(path, key), text, suggestion, severity, retry))

    def unknown(self, path: tuple, word: str, what: str, options) -> None:
        sug = _close(word, options)
        self.add(path, f"“{word}” isn’t {what}.{_mean(sug)}", sug, key=True)

    # inputs and sections

    def sections(self, raw: Any) -> tuple[Section, ...]:
        if raw is None:
            return ()
        if not isinstance(raw, Mapping):
            self.add(("sections",), "sections: is a list of key: {title, sub}.")
            return ()
        out = []
        for key, v in raw.items():
            if isinstance(v, str):
                out.append(Section(str(key), v))
            elif isinstance(v, Mapping):
                out.append(Section(str(key), str(v.get("title") or _words(str(key)).capitalize()), str(v.get("sub") or "")))
            else:
                self.add(("sections", str(key)), f"Section “{key}” needs a title: {{title: …}}.")
        return tuple(out)

    def inputs_of(self, raw: Any, sections: tuple[Section, ...]) -> tuple[Input, ...]:
        if raw is None:
            return ()
        if not isinstance(raw, Mapping):
            self.add(("inputs",), "inputs: is a list of key: {type: …}.")
            return ()
        out: list[Input] = []
        for key, spec in raw.items():
            key = str(key)
            path = ("inputs", key)
            if key in RESERVED:
                self.add(path, f"“{key}” is taken: ${key} is always the automation’s own name. "
                         "Call this setting something else.", key=True)
                continue
            if not isinstance(spec, Mapping):
                self.add(path, f"“{key}” needs a type: {{type: …}}.", key=True)
                continue
            for k in spec:
                if k not in INPUT_KEYS:
                    self.unknown((*path, str(k)), str(k), "something a setting has", INPUT_KEYS)
            kind = spec.get("type")
            if kind is None:
                self.add(path, f"“{key}” needs a type: what kind of setting it is.", key=True)
                continue
            if not isinstance(kind, str):
                self.add((*path, "type"), "type: is one word, like seconds.")
                continue
            if kind not in KINDS:
                sug = _close(kind, KINDS)
                self.add((*path, "type"), f"“{kind}” isn’t a kind of setting.{_mean(sug)} Kinds: "
                         + ", ".join(list(KINDS)[:6]) + ", …", sug)
                continue
            least = spec.get("least")
            options = spec.get("options") or ()
            inp = Input(key, str(kind), spec.get("default"), str(spec.get("label") or ""), str(spec.get("help") or ""),
                        None if spec.get("section") is None else str(spec["section"]), bool(spec.get("optional", False)),
                        None if spec.get("placeholder") is None else str(spec["placeholder"]),
                        None if spec.get("pair") is None else str(spec["pair"]),
                        least if isinstance(least, (int, float)) and not isinstance(least, bool) else None,
                        tuple(str(o) for o in options) if isinstance(options, list) else (),
                        bool(spec.get("per_light", False)))
            if inp.per_light and inp.kind != "lights by time of day":
                self.add((*path, "per_light"), "per_light: is for lights by time of day.")
            self.default(inp, path)
            self.section(inp, path, sections)
            out.append(inp)
        keys = [i.key for i in out]
        for inp in out:
            if inp.pair is not None and inp.pair not in keys:
                sug = _close(inp.pair, keys)
                self.add(("inputs", inp.key, "pair"), f"There’s no setting “{inp.pair}”.{_mean(sug)}", sug)
        return tuple(out)

    def default(self, inp: Input, path: tuple) -> None:
        hk = house_key(inp.default)
        if hk is not None:
            if err := _house_error(hk):
                self.add((*path, "default"), err)
            return
        err = validate_value(inp.kind, inp.default, inp.least)
        if err is None and inp.options and inp.default is not None and inp.default not in inp.options:
            err = f"“{inp.default}” isn’t one of its options."
        if err:
            self.add((*path, "default"), f"The default of “{inp.key}” doesn’t fit: {err}")

    def section(self, inp: Input, path: tuple, sections: tuple[Section, ...]) -> None:
        keys = [s.key for s in sections]
        if inp.section is None:
            if sections:
                self.add(path, f"“{inp.key}” has no section; it shows under Other.", key=True, severity="warning")
        elif inp.section not in keys:
            sug = _close(inp.section, keys)
            self.add((*path, "section"), f"There’s no section “{inp.section}”.{_mean(sug)}", sug)

    # steps

    def steps(self, raw: Any) -> tuple[Mapping, ...]:
        if not isinstance(raw, list) or not raw:
            self.add(("steps",), "A recipe needs steps: — a list, each with an id: and when:, if:, then: or block:.")
            return ()
        for i, step in enumerate(raw):
            self.step(step, ("steps", i), None)
        return tuple(raw)

    def step(self, step: Any, path: tuple, branch: str | None) -> None:
        if not isinstance(step, Mapping):
            self.add(path, "A step is a set of keys: id:, then when:, if:, then: or block:.")
            return
        kinds = [k for k in STEP_KINDS if k in step]
        sid = step.get("id")
        if sid is None or not isinstance(sid, str) or not sid:
            self.add(path, "This step needs an id: — a name no other step has.")
        elif sid in self.step_ids:
            self.add((*path, "id"), f"Two steps have the id “{sid}”.")
        else:
            self.step_ids.add(sid)
        if not kinds:
            extra = [str(k) for k in step if k not in ("id", "only_if")]
            if extra:
                sug = _close(extra[0], STEP_KINDS)
                self.add((*path, extra[0]), f"“{extra[0]}” isn’t a kind of step.{_mean(sug)} Steps: "
                         + ", ".join(STEP_KINDS) + ".", sug, key=True)
            else:
                self.add(path, "This step has no when:, if:, then: or block:.")
            return
        if len(kinds) > 1:
            self.add((*path, kinds[1]), f"A step is one of when:, if:, then:, block: — this one has {kinds[0]}: and {kinds[1]}:.",
                     key=True)
            return
        kind = kinds[0]
        allowed = ("id", "only_if", kind, *_STEP_MORE[kind])
        for k in step:
            if k not in allowed:
                self.unknown((*path, str(k)), str(k), f"part of a {kind}: step", allowed)
        if branch is not None and kind not in ("if", "then"):
            self.add(path, f"Under “{_words(branch)}” only if: and then: steps can go.")
            return
        getattr(self, f"_{kind}")(step, path)

    def _when(self, step: Mapping, path: tuple) -> None:
        triggers = step["when"]
        if not isinstance(triggers, list) or not triggers:
            self.add((*path, "when"), "when: is a list of triggers, like - {sensor: $motion, to: \"on\"}.")
            return
        for i, t in enumerate(triggers):
            tp = (*path, "when", i)
            if not isinstance(t, Mapping):
                self.add(tp, "A trigger is a set of keys, like {sensor: $motion, to: \"on\"}.")
                continue
            kinds = [k for k in t if k in TRIGGER_KINDS]
            if not kinds:
                self.add(tp, "A trigger starts with " + _either([f"{k}:" for k in TRIGGER_KINDS]) + ".")
            for k in t:
                if k not in TRIGGER_KINDS and k not in TRIGGER_KEYS:
                    self.unknown((*tp, str(k)), str(k), "something a trigger has", (*TRIGGER_KINDS, *TRIGGER_KEYS))

    def _if(self, step: Mapping, path: tuple) -> None:
        c = step["if"]
        cp = (*path, "if")
        if not isinstance(c, Mapping) or not any(k in c for k in CONDITION_KINDS):
            self.add(cp, "if: is one of " + _either([f"{k}:" for k in CONDITION_KINDS]) + ".")
            return
        for k in c:
            if k not in CONDITION_KINDS and k not in CONDITION_KEYS:
                self.unknown((*cp, str(k)), str(k), "something a condition has", (*CONDITION_KINDS, *CONDITION_KEYS))
        if "period" in c and not _is_ref(c["period"]):  # `"$lights|periods:…"`: the lights say when
            periods = c["period"] if isinstance(c["period"], list) else [c["period"]]
            for p in periods:
                if p not in PERIODS:
                    self.add((*cp, "period"), f"There is no “{p}” time of day.", _close(p, PERIODS))

    def _then(self, step: Mapping, path: tuple) -> None:
        a = step["then"]
        ap = (*path, "then")
        if a is None:
            return
        if isinstance(a, str) and _DOLLAR.fullmatch(a.strip()):
            return  # an `action` input: what to do is a setting
        if not isinstance(a, Mapping):
            self.add(ap, "then: is one action, like {light_on: $lights}.")
            return
        kinds = [k for k in a if k in ACTION_KINDS]
        if not kinds:
            first = next(iter(a), "")
            sug = _close(first, ACTION_KINDS)
            self.add((*ap, str(first)), f"There is no “{_words(str(first))}” action.{_mean(sug)}", sug, key=True)
        elif len(kinds) > 1:
            self.add((*ap, kinds[1]), f"then: is one action — this one has {kinds[0]}: and {kinds[1]}:.", key=True)

    def _block(self, step: Mapping, path: tuple) -> None:
        kind = step["block"]
        files = self.file_blocks if self.file_blocks is not None else file_blocks()
        if isinstance(kind, str) and kind in files:
            self._file_block(step, path, files[kind])
            return
        block = blocks.REGISTRY.get(kind) if isinstance(kind, str) else None
        if block is None:
            sug = _close(kind, [*blocks.REGISTRY, *files])
            # a block of My blocks may come later (its file read after this one): read this again then
            self.add((*path, "block"), f"There is no “{kind}” block.{_mean(sug)}", sug, retry=True)
            return
        if step.get("with") is not None and not isinstance(step["with"], Mapping):
            self.add((*path, "with"), "with: is the block’s settings, key: value.")
        words_for = step.get("words_for") or []
        if _is_ref(words_for):  # `"$lights|periods:…"`: the periods the lights are on in
            words_for = []
        if not isinstance(words_for, list):
            self.add((*path, "words_for"), "words_for: is a list of times of day, like [evening, night].")
            words_for = []
        for p in words_for:
            if p not in PERIODS:
                self.add((*path, "words_for"), f"There is no “{p}” time of day.", _close(p, PERIODS))
        branches = step.get("branches") or {}
        if not isinstance(branches, Mapping):
            self.add((*path, "branches"), "branches: is outcome: a list of steps.")
            return
        for outcome, sub in branches.items():
            bp = (*path, "branches", str(outcome))
            if outcome not in block.outcomes:
                sug = _close(outcome, block.outcomes)
                gives = f"it gives {_either(block.outcomes)}" if block.outcomes else "it gives nothing to branch on"
                self.add(bp, f"{_words(kind).capitalize()} has no “{_words(str(outcome))}” — {gives}.", sug, key=True)
            if not isinstance(sub, list):
                self.add(bp, f"“{outcome}” is a list of steps.", key=True)
                continue
            for i, s in enumerate(sub):
                self.step(s, (*bp, i), str(outcome))

    def _file_block(self, step: Mapping, path: tuple, fb: Any) -> None:
        """A block of a file (`blockfile.BlockFile`): `with:` gives each of its settings that has no
        default, and only its settings; `branches:` only its outputs."""
        with_ = step.get("with")
        if with_ is not None and not isinstance(with_, Mapping):
            self.add((*path, "with"), "with: is the block’s settings, key: value.")
            with_ = {}
        with_ = with_ or {}
        keys = [i.key for i in fb.inputs]
        meant: set[str] = set()  # a misspelt key is the one missing problem, not two
        for k in with_:
            if k not in keys:
                sug = _close(k, keys)
                meant.add(sug or "")
                self.add((*path, "with", str(k)), f"{fb.name} has no setting “{k}”.{_mean(sug)}", sug, key=True)
        for i in fb.inputs:
            if i.default is None and not i.optional and i.key not in with_ and i.key not in meant:
                self.add((*path, "block"), f"{fb.name} needs “{i.key}” (in with:).")
            # a block built from steps is expanded before it is built: lights by time of day written
            # in would reach `light_on` as a plain value, its day, evening and night lost
            if (getattr(fb, "kind", None) == "steps" and i.kind == "lights by time of day"
                    and with_.get(i.key) is not None and not _is_ref(with_[i.key])):
                self.add((*path, "with", i.key), f"“{i.key}” needs a setting of this recipe here, like ${i.key}: "
                         "lights by time of day written into with: lose their day, evening and night.", key=True)
        branches = step.get("branches") or {}
        if not isinstance(branches, Mapping):
            self.add((*path, "branches"), "branches: is outcome: a list of steps.")
            return
        for outcome, sub in branches.items():
            bp = (*path, "branches", str(outcome))
            if outcome not in fb.outputs:
                sug = _close(outcome, fb.outputs)
                gives = f"it gives {_either(fb.outputs)}" if fb.outputs else "it gives nothing to branch on"
                self.add(bp, f"{fb.name} has no “{_words(str(outcome))}” — {gives}.", sug, key=True)
            if not isinstance(sub, list):
                self.add(bp, f"“{outcome}” is a list of steps.", key=True)
                continue
            for i, s in enumerate(sub):
                self.step(s, (*bp, i), str(outcome))

    def _buttons(self, step: Mapping, path: tuple) -> None:
        if step.get("with") is not None and not isinstance(step["with"], Mapping):
            self.add((*path, "with"), "with: is the buttons’ settings, key: value.")

    def dollars(self, value: Any, path: tuple) -> None:
        """Every `$name` that names no input."""
        if isinstance(value, Mapping):
            for k, v in value.items():
                self.dollars(v, (*path, str(k)))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                self.dollars(v, (*path, i))
        elif isinstance(value, str):
            for m in _DOLLAR.finditer(value):
                if m.group(1) not in self.inputs and m.group(1) not in RESERVED:
                    sug = _close(m.group(1), self.inputs)
                    self.add(path, f"There’s no setting “{m.group(1)}”.{_mean(sug)}", sug)
                for f in filter(None, m.group(2).split("|")):
                    fname = f.partition(":")[0]
                    if fname not in VALUE_FILTERS:
                        sug = _close(fname, VALUE_FILTERS)
                        self.add(path, f"There’s no value filter “{fname}”.{_mean(sug)} Filters: "
                                 + ", ".join(VALUE_FILTERS) + ".", sug)

    def upgrade(self, raw: Any, version: int) -> dict[int, dict[str, Any]]:
        """`upgrade: {<version>: {<new key>: <value>}}`: each version below this file's, each key
        one of its settings, each `$key|filter` a value filter (the `$key` is the old file's)."""
        if raw is None:
            return {}
        if not isinstance(raw, Mapping):
            self.add(("upgrade",), "upgrade: is <version>: {setting: $old_setting|filter}.")
            return {}
        out: dict[int, dict[str, Any]] = {}
        for v, keys in raw.items():
            path = ("upgrade", v)
            if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v < version:
                self.add(path, f"upgrade: names an older version, 1 to {version - 1}.", key=True)
                continue
            if not isinstance(keys, Mapping):
                self.add(path, "Each version under upgrade: is {setting: $old_setting|filter}.")
                continue
            for key, value in keys.items():
                if key not in self.inputs:
                    sug = _close(str(key), self.inputs)
                    self.add((*path, key), f"There’s no setting “{key}”.{_mean(sug)}", sug, key=True)
                for m in _DOLLAR.finditer(value) if isinstance(value, str) else ():
                    for f in filter(None, m.group(2).split("|")):
                        fname = f.partition(":")[0]
                        if fname not in VALUE_FILTERS:
                            sug = _close(fname, VALUE_FILTERS)
                            self.add((*path, key), f"There’s no value filter “{fname}”.{_mean(sug)}", sug)
            out[v] = dict(keys)
        return out

    # words

    def makes(self, makes: Mapping, steps) -> None:
        """Each helper: filled by a block step of this file, a sensor or a binary sensor, its id
        in that domain."""
        blocks_ = {str(st.get("id")) for st in steps if isinstance(st, Mapping) and "block" in st}
        for key, spec in makes.items():
            path = ("makes", key)
            if not isinstance(spec, Mapping):
                self.add(path, "A helper is {block, value, domain, name, id}.")
                continue
            for k in spec:
                if k not in MAKES_KEYS:
                    self.unknown((*path, k), str(k), "part of a helper", MAKES_KEYS)
            if str(spec.get("block")) not in blocks_:
                sug = _close(str(spec.get("block")), blocks_)
                self.add((*path, "block"), f"block: names the block step that fills it.{_mean(sug)}", sug)
            if spec.get("each") is not None and spec.get("each") not in MAKES_EACH:
                self.add((*path, "each"), "each: is zone (one helper per electricity tariff zone).")
            domain = spec.get("domain", "sensor")
            if domain not in MAKES_DOMAINS:
                self.add((*path, "domain"), "domain: is sensor or binary_sensor.")
            eid = spec.get("id")
            if not isinstance(eid, str) or not eid.startswith(f"{domain}."):
                self.add((*path, "id"), f"id: is the entity id it gets, like {domain}.{{name|slug}}_{key}.")

    def block_helpers(self, makes: Mapping, steps) -> None:
        """The same helper from two block steps, the recipe's own `makes:` naming neither."""
        from .expand import block_makes

        for key, first, second, i in block_makes(steps, self.file_blocks if self.file_blocks is not None
                                                 else file_blocks())[1]:
            if key not in makes:
                self.add(("steps", i, "block"), f"“{key}” comes from two steps: {first} and {second}. "
                         "Name one in the recipe’s makes:.")

    def words(self, raw: Any) -> Mapping:
        if raw is None:
            return {}
        if not isinstance(raw, Mapping):
            self.add(("words",), "words: is does:, line:, tile: and outcomes:.")
            return {}
        for k in raw:
            if k not in WORDS_KEYS:
                self.unknown(("words", str(k)), str(k), "part of words", WORDS_KEYS)
        parts = raw.get("parts")
        if parts is not None and not (isinstance(parts, Mapping) and all(isinstance(v, str) for v in parts.values())):
            self.add(("words", "parts"), "parts: is a name for each part and its words: {name: \"…\"}.")
            parts = {}
        self.parts = {str(k) for k in parts or {}}
        for k, v in raw.items():
            self._texts(v, ("words", str(k)), in_part=k == "parts")
        return raw

    def _texts(self, value: Any, path: tuple, in_part: bool = False) -> None:
        if isinstance(value, Mapping):
            for k, v in value.items():
                self._texts(v, (*path, str(k)), in_part)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                self._texts(v, (*path, i), in_part)
        elif isinstance(value, str):
            self._text(value, path, in_part)

    def _text(self, text: str, path: tuple, in_part: bool = False) -> None:
        """Brackets that close, settings that exist, filters that exist, `each:` naming a part,
        and a record's `{.field}` only in a part (`in_part`)."""
        depth = 0
        for ch in _HOLE.sub("", text):
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth < 0:
                    self.add(path, "A “]” here has no “[” before it.")
                    return
        if depth > 0:
            self.add(path, "A “[” here has no “]” after it.")
        for m in _HOLE.finditer(text):
            name, *filters = [x.strip() for x in m.group(1).split("|")]
            if name.startswith("."):
                if not in_part:
                    self.add(path, f"“{{{name}}}” is a field of each:’s records: it can only be in a part (under parts:).")
            elif not self.known_word(name):
                sug = _close(name.partition("@")[0], [*self.inputs, "period"])
                self.add(path, f"There’s no setting “{name}”.{_mean(sug)}", sug)
            for f in filters:
                fname = f.partition(":")[0].strip()
                if fname not in FILTERS:
                    sug = _close(fname, FILTERS)
                    self.add(path, f"There’s no word filter “{fname}”.{_mean(sug)} Filters: " + ", ".join(FILTERS) + ".", sug)
                elif fname == "each":
                    part = f.partition(":")[2].partition("/")[0].strip()
                    if part not in self.parts:
                        sug = _close(part, self.parts)
                        self.add(path, f"There’s no part “{part}” under parts:.{_mean(sug)}", sug)

    def known_word(self, name: str) -> bool:
        if name in self.inputs or name in ("period", "Period"):
            return True
        base, at, what = name.partition("@")
        if not at or what != "period":
            return False
        return any(key in self.inputs for p in PERIODS for key in period_keys(base, p))


def file_blocks() -> Mapping:
    """The blocks of My blocks and the Library's block files now in use (`recipes.FILE_BLOCKS`)."""
    from . import FILE_BLOCKS

    return FILE_BLOCKS


def _is_ref(v: Any) -> bool:
    """A `$key` (with filters) in place of a literal."""
    return isinstance(v, str) and _DOLLAR.fullmatch(v.strip()) is not None


def period_keys(base: str, period: str) -> tuple[str, ...]:
    """Where `{base@period}` reads: `pct` → `evening_pct`; `down_pct` → `down_evening_pct`."""
    prefix, _, suffix = base.rpartition("_")
    return (f"{prefix}_{period}_{suffix}",) if prefix else (f"{period}_{suffix}",)


# --- Parse ---------------------------------------------------------------------------------

_ID = re.compile(r"[a-z0-9_]+")
CANT_READ = "Roomwise can’t read this file"


def parse(text: str, file_id: str | None = None, *, words: bool = True) -> tuple[RecipeFile | None, list[FileProblem]]:
    """The file and its problems (errors and warnings, by line). Any error: no file. Never raises:
    whatever the file holds, the worst is an error on line 1. `words=False`: its `words:` are
    neither read nor checked (the file has none)."""
    try:
        return _parse(text, file_id, words)
    except Exception as err:  # noqa: BLE001 - a file, however odd, is a problem, never a crash
        return None, [FileProblem(1, f"{CANT_READ}: {type(err).__name__}: {err}.", retry=True)]


WORDS_ONLY = "Its steps and settings run as written; until its words are fixed, it says what its steps do."


def parse_steps_first(text: str, file_id: str | None = None) -> tuple[RecipeFile | None, list[FileProblem]]:
    """As `parse`, for a file that runs: one whose only errors are in its `words:` (a word filter
    gone since it was written, a typo) is read without its words — its steps and settings as
    written, the plain sentence written from its steps — with one problem at the first of them
    (`words_only`). Any other error: no file, as `parse`."""
    r, problems = parse(text, file_id)
    if r is not None:
        return r, problems
    bare, bare_problems = parse(text, file_id, words=False)
    if bare is None:
        return None, problems
    in_words = [p for p in problems if p.severity == "error" and p not in bare_problems]
    if not in_words:
        return None, problems
    first = in_words[0]
    more = f" ({len(in_words) - 1} more in its words.)" if len(in_words) > 1 else ""
    return bare, [FileProblem(first.line, f"{first.text}{more} {WORDS_ONLY}", first.suggestion, "error",
                              words_only=True), *bare_problems]


def _parse(text: str, file_id: str | None, read_words: bool = True) -> tuple[RecipeFile | None, list[FileProblem]]:
    try:
        node = yaml.compose(text, Loader=yaml.SafeLoader)
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None) or getattr(e, "context_mark", None)
        what = getattr(e, "problem", None) or "it isn’t YAML"
        return None, [FileProblem(mark.line + 1 if mark else 1, f"This line can’t be read: {what}.")]
    if not isinstance(data, Mapping):
        return None, [FileProblem(1, "A recipe file starts with recipe: and its id, then name:, inputs: and steps:.")]
    c = _Check(_Lines(node))
    for k in data:
        if k not in TOP_KEYS:
            c.unknown((str(k),), str(k), "part of a recipe file", TOP_KEYS)
    rid = data.get("recipe")
    if not isinstance(rid, str) or not rid:
        c.add(("recipe",), "The file starts with recipe: and its id.")
        rid = file_id or ""
    elif not _ID.fullmatch(rid):
        c.add(("recipe",), "recipe: is the id: small letters, digits and _ only.")
    elif file_id is not None and rid != file_id:
        c.add(("recipe",), f"recipe: is “{rid}” but the file is {file_id}.yaml — they have to be the same.", file_id)
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        c.add(("name",), "Give the recipe a name: name: …", key=True)
    version = data.get("version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        c.add(("version",), "version: is a whole number, 1 or more.")
        version = 1
    from_ = None
    raw_from = data.get("from")
    if raw_from is not None:
        if isinstance(raw_from, Mapping) and isinstance(raw_from.get("recipe"), str) \
                and isinstance(raw_from.get("version"), int):
            from_ = (raw_from["recipe"], raw_from["version"])
        else:
            c.add(("from",), "from: is {recipe: <id>, version: <number>}.")
    next_id = data.get("next_id", 1)
    if not isinstance(next_id, int) or isinstance(next_id, bool) or next_id < 1:
        c.add(("next_id",), "next_id: is a whole number, 1 or more.")
        next_id = 1
    sections = c.sections(data.get("sections"))
    inputs = c.inputs_of(data.get("inputs"), sections)
    c.inputs = {i.key: i for i in inputs}
    # an input whose kind is wrong still counts as named: its $key is not a second problem
    raw_inputs = data.get("inputs")
    if isinstance(raw_inputs, Mapping):
        c.inputs = {**{str(k): Input(str(k), "") for k in raw_inputs}, **c.inputs}
    steps = c.steps(data.get("steps"))
    c.dollars(data.get("steps"), ("steps",))
    makes = data.get("makes") or {}
    if not isinstance(makes, Mapping):
        c.add(("makes",), "makes: is key: {block, value, domain, name, id}.")
        makes = {}
    c.dollars(makes, ("makes",))
    c.makes(makes, steps)
    c.block_helpers(makes, steps)
    words = c.words(data.get("words")) if read_words else {}
    upgrade = c.upgrade(data.get("upgrade"), version)
    problems = sorted(c.problems, key=lambda p: p.line)
    if any(p.severity == "error" for p in problems):
        return None, problems
    return RecipeFile(rid, name.strip(), version, inputs, sections, steps, words, makes, from_, next_id, text,
                      upgrade), problems


# --- Sections of the form ------------------------------------------------------------------

def form_sections(r: RecipeFile) -> list[tuple[Section, list[Input]]]:
    """The form's sections in the declared order, each with its inputs; none declared: one
    "Settings"; inputs with no section (or one not declared) last, under "Other"."""
    if not r.sections:
        return [(Section("settings", "Settings"), list(r.inputs))]
    keys = {s.key for s in r.sections}
    out = [(s, [i for i in r.inputs if i.section == s.key]) for s in r.sections]
    other = [i for i in r.inputs if i.section not in keys]
    if other:
        out.append((Section("other", "Other"), other))
    return out


# --- Writing it back -----------------------------------------------------------------------

class _Dumper(yaml.SafeDumper):
    """Lists under a key indented, as people write them."""

    def increase_indent(self, flow: bool = False, indentless: bool = False):
        return super().increase_indent(flow, False)


def _flow(value: Any) -> str:
    return yaml.dump(value, Dumper=_Dumper, default_flow_style=True, sort_keys=False, allow_unicode=True,
                     width=float("inf")).strip()


def _scalar(value: Any) -> str:
    out = yaml.dump(value, Dumper=_Dumper, allow_unicode=True, width=float("inf"))
    return out.removesuffix("...\n").strip()


def _block(key: str, value: Any) -> str:
    return yaml.dump({key: value}, Dumper=_Dumper, default_flow_style=None, sort_keys=False, allow_unicode=True,
                     width=100).rstrip("\n")


def _plain(value: Any) -> Any:
    """Mappings and tuples as plain dicts and lists, for the dumper."""
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _input_map(i: Input) -> dict:
    out: dict[str, Any] = {"type": i.kind}
    if i.default is not None:
        out["default"] = _plain(i.default)
    for k in ("label", "help", "section", "pair"):
        if getattr(i, k):
            out[k] = getattr(i, k)
    if i.optional:
        out["optional"] = True
    if i.placeholder is not None:
        out["placeholder"] = i.placeholder
    if i.least is not None:
        out["least"] = i.least
    if i.options:
        out["options"] = list(i.options)
    if i.per_light:
        out["per_light"] = True
    return out


def dump(r: RecipeFile) -> str:
    """The file in its canonical form: the documented key order; each section and each input one
    flow mapping on its own line, as the File tab draws them."""
    lines = [f"recipe: {_scalar(r.id)}", f"name: {_scalar(r.name)}", f"version: {r.version}"]
    if r.from_ is not None:
        lines.append(f"from: {_flow({'recipe': r.from_[0], 'version': r.from_[1]})}")
    if r.next_id != 1:
        lines.append(f"next_id: {r.next_id}")
    if r.sections:
        lines.append("sections:")
        width = max(len(s.key) for s in r.sections) + 1
        for s in r.sections:
            spec = {"title": s.title, **({"sub": s.sub} if s.sub else {})}
            lines.append(f"  {(s.key + ':').ljust(width)} {_flow(spec)}")
    if r.inputs:
        lines.append("inputs:")
        width = max(len(i.key) for i in r.inputs) + 1
        for i in r.inputs:
            lines.append(f"  {(i.key + ':').ljust(width)} {_flow(_input_map(i))}")
    lines.append(_block("steps", _plain(r.steps)))
    if r.makes:
        lines.append(_block("makes", _plain(r.makes)))
    if r.words:
        lines.append(_block("words", _plain(r.words)))
    if r.upgrade:
        lines.append(_block("upgrade", _plain(r.upgrade)))
    return "\n".join(lines) + "\n"


# --- Completion ----------------------------------------------------------------------------

# What an input's kind has to be to fit where `$` is typed, by the key before it.
_ENTITY_KINDS = ("motion sensor", "sensor", "entity", "sensors", "entities")
_FITS: dict[str, tuple[str, ...]] = {
    "sensor": _ENTITY_KINDS, "entity": _ENTITY_KINDS, "rise": ("sensor", "entity"), "level": ("sensor", "entity"),
    "distance": ("sensor", "entity"), "keep_on_while": _ENTITY_KINDS, "a": _ENTITY_KINDS, "b": _ENTITY_KINDS,
    "light_on": ("lights", "light", "lights by time of day"), "light_off": ("lights", "light", "lights by time of day"),
    "toggle": ("lights", "light"),
    "step": ("light", "lights"), "turn_on": ("fan", "switch", "plug", "entity", "entities"),
    "turn_off": ("fan", "switch", "plug", "entity", "entities"), "notify": ("notify targets",),
    "for": ("seconds", "minutes", "hours"), "after": ("seconds", "minutes", "hours"),
    "for_s": ("seconds",), "after_s": ("seconds",), "window_s": ("seconds",), "within_s": ("seconds",),
    "evening": ("percent",), "night": ("percent",), "day": ("percent",), "by": ("percent",),
    "above": ("number", "percent", "watts"), "below": ("number", "percent", "watts"),
    "buttons": ("buttons",), "only_if": tuple(KINDS),
}


def _fits(key: str, line: str) -> tuple[str, ...]:
    if key == "within":  # a sensor's distance limit; a rise's time
        return ("metres",) if re.search(r"\b(sensor|entity):", line) else ("seconds", "minutes")
    return _FITS.get(key, ())


def _lenient(text: str, line: int) -> Mapping:
    """The file while it is being typed: the whole of it, else all but the cursor's line, else what
    is above the cursor."""
    lines = text.split("\n")
    for part in (text, "\n".join(lines[:max(line - 1, 0)] + lines[line:]), "\n".join(lines[:max(line - 1, 0)])):
        try:
            data = yaml.safe_load(part)
        except yaml.YAMLError:
            continue
        if isinstance(data, Mapping):
            return data
    return {}


def _lenient_inputs(text: str, line: int) -> dict[str, Mapping]:
    """The file's inputs while it is being typed; failing all, each `  key: {type: …}` line."""
    data = _lenient(text, line)
    if isinstance(data.get("inputs"), Mapping):
        return {str(k): v if isinstance(v, Mapping) else {} for k, v in data["inputs"].items()}
    out: dict[str, Mapping] = {}
    for ln in text.split("\n"):
        m = re.match(r"^  (\w+):\s*\{(.*)", ln)
        if m:
            spec = dict(re.findall(r"(type|default):\s*([^,}]+)", m.group(2)))
            out[m.group(1)] = {k: v.strip() for k, v in spec.items()}
    return out


def _lenient_sections(text: str, line: int) -> dict[str, str]:
    raw = _lenient(text, line).get("sections")
    if not isinstance(raw, Mapping):
        return {}
    return {str(k): str(v.get("title") or k) if isinstance(v, Mapping) else str(v) for k, v in raw.items()}


def _show(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def _ranked(candidates: list, typed: str, fits=lambda c: False, name=lambda c: c) -> list:
    """Typed prefix and a fitting kind first, then the prefix, then the fit, then the rest."""
    def rank(c) -> int:
        prefix, fit = name(c).startswith(typed), fits(c)
        return 0 if prefix and fit else 1 if prefix else 2 if fit else 3
    return sorted(candidates, key=rank)


def _kind_detail(k) -> str:
    if k.number:
        return f"number · {k.unit}" if k.unit else "number"
    return {"entity": "one entity", "entities": "a list of entities", "bool": "on or off", "text": "text",
            "choice": "one of its options"}.get(k.field_kind, "set on its own screen")


def _in_steps(lines: list[str], line: int) -> bool:
    for ln in reversed(lines[:line - 1]):
        m = re.match(r"^([A-Za-z_]\w*):", ln)
        if m:
            return m.group(1) == "steps"
    return False


def complete(text: str, line: int, col: int) -> list[Suggestion]:
    """What fits at the cursor (`line` from 1, `col` = characters before the cursor on that line):
    kinds after `type:`, the file's inputs after `$` (those whose kind fits the key first, then by
    the typed prefix), section keys after `section:`, block kinds after `block:`, step kinds at a
    step's start."""
    lines = text.split("\n")
    cur = lines[line - 1] if 0 < line <= len(lines) else ""
    before = cur[:max(col, 0)]
    if m := re.search(r"\btype:\s*([^,{}]*)$", before):
        typed = m.group(1).strip()
        return [Suggestion(k.name, _kind_detail(k)) for k in _ranked(list(KINDS.values()), typed, name=lambda k: k.name)]
    if m := re.search(r"\$(\w*)$", before):
        typed = m.group(1)
        key = re.search(r"(\w+):\s*\$\w*$", before)
        fit = _fits(key.group(1), cur) if key else ()
        inputs = _lenient_inputs(text, line)
        ranked = _ranked(list(inputs), typed, fits=lambda k: inputs[k].get("type") in fit)

        def detail(k: str) -> str:
            spec = inputs[k]
            kind = str(spec.get("type") or "")
            return f"{kind} · {_show(spec['default'])}" if spec.get("default") is not None else kind
        return [Suggestion(f"${k}", detail(k)) for k in ranked]
    if m := re.search(r"\bsection:\s*(\w*)$", before):
        sections = _lenient_sections(text, line)
        return [Suggestion(k, sections[k]) for k in _ranked(list(sections), m.group(1))]
    if m := re.search(r"\bblock:\s*(\w*)$", before):
        gives = {k: tuple(b.outcomes) for k, b in blocks.REGISTRY.items()}
        gives.update({k: tuple(f.outputs) for k, f in file_blocks().items()})  # My blocks and the Library's
        return [Suggestion(k, "gives " + _either(gives[k]) if gives[k] else "no branches")
                for k in _ranked(list(gives), m.group(1))]
    if (m := re.match(r"^\s*-\s*\{?\s*(\w*)$", before)) and _in_steps(lines, line):
        words = {"id": "the step’s name, never reused", "when": "what starts it", "if": "only when this holds",
                 "then": "what it does", "block": "a block and its branches", "buttons": "a switch’s buttons"}
        return [Suggestion(k, words[k]) for k in _ranked(["id", *STEP_KINDS], m.group(1))]
    return []


# --- Keeping the person's comments --------------------------------------------------------

_BLOCK_START = re.compile(r"[:\-]\s*[|>][+\-0-9]*\s*(#.*)?$")


def _lines_of(text: str) -> list[tuple[str, str, str | None]]:
    """Each line as (kind, line, inline comment): kind "comment" (a whole-line comment, or a blank
    line), "text" (inside a block string: never a comment) or "line" (YAML)."""
    out: list[tuple[str, str, str | None]] = []
    block: int | None = None
    for line in text.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        if block is not None:
            if not line.strip() or indent > block:
                out.append(("text", line, None))
                continue
            block = None
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            out.append(("comment", line, None))
            continue
        body, note = _split_comment(line)
        out.append(("line", body, note))
        if _BLOCK_START.search(body.rstrip()):
            block = indent
    return out


def _split_comment(line: str) -> tuple[str, str | None]:
    """`key: value  # note` → ("key: value", "# note"): a # outside quotes after a space."""
    quote: str | None = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\" and quote == '"':
                i += 1                                   # "\"" inside double quotes
            elif ch == quote and quote == "'" and line[i + 1:i + 2] == "'":
                i += 1                                   # '' inside single quotes
            elif ch == quote:
                quote = None
        elif ch in "\"'" and (not line[:i].strip() or line[:i].rstrip()[-1] in ":-[{,?"):
            quote = ch                                   # a quote opens only where a value starts
        elif ch == "#" and i > 0 and line[i - 1] in " \t":
            return line[:i].rstrip(), line[i:]
        i += 1
    return line, None


def _key(line: str) -> str:
    return " ".join(line.split())


def _head(line: str) -> str:
    """What a line is about: `- id: stairs.1` and `bottom: {...}` keep it when their values change."""
    s = line.strip()
    if s.startswith("- {"):
        s = "- " + s[3:]                                 # a flow step and its block form read alike
    if re.match(r"^(- )?id:", s):
        return re.split(r"[,}]", s, maxsplit=1)[0].strip()  # "- id: switch.buttons": the step itself
    return s.split(":", 1)[0] if ":" in s else s


def keep_comments(old: str, new: str) -> str:
    """`new` (the file written again from the tabs' model) with the comments `old` (the file as it
    was) had: each whole-line comment above the line it was above, each `# note` after its line —
    matched by their text, so lines that moved or changed keep them; one whose line is gone goes
    with it. What `new` means never changes: if the merged text reads differently it is `new`."""
    was = _lines_of(old)
    if not any(k == "comment" and line.strip() for k, line, _ in was) and not any(n for _, _, n in was):
        return new
    old_lines = [(i, line, note) for i, (k, line, note) in enumerate(was) if k != "comment"]
    # comments gathered by the code line they sit above (by position among code lines)
    above: dict[int, list[str]] = {}
    n = -1
    pending = []
    for k, line, _ in was:
        if k == "comment":
            pending.append(line)
            continue
        n += 1
        if pending:
            above[n] = pending
            pending = []
    tail = pending
    now = _lines_of(new)
    new_code = [i for i, (k, _, _) in enumerate(now) if k != "comment"]
    a = [_key(line) for _, line, _ in old_lines]
    b = [_key(now[i][1]) for i in new_code]
    where: dict[int, int] = {}      # old code line → new code line
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for d in range(i2 - i1):
                where[i1 + d] = j1 + d
        elif tag == "replace":
            heads = {}
            for j in range(j1, j2):
                heads.setdefault(_head(now[new_code[j]][1]), j)
            for i in range(i1, i2):
                j = heads.get(_head(old_lines[i][1]))
                if j is not None and j not in where.values():
                    where[i] = j
    before: dict[int, list[str]] = {}
    notes: dict[int, str] = {}
    for i, (_, _, note) in enumerate(old_lines):
        j = where.get(i)
        if j is None:
            continue
        if i in above:
            before.setdefault(j, []).extend(above[i])
        if note:
            notes[j] = note
    out: list[str] = []
    j = -1
    for k, line, note in now:
        if k == "comment":
            out.append(line)
            continue
        j += 1
        if k == "text":
            out.append(line)
            continue
        lead = before.get(j, [])
        pad = " " * (len(line) - len(line.lstrip(" ")))
        out.extend(pad + c.strip() if c.strip() else "" for c in lead)
        mine = note or notes.get(j)
        out.append(f"{line}  {mine}" if mine else line)
    out.extend(c.rstrip() for c in tail)
    merged = "\n".join(out) + "\n"
    try:
        if yaml.safe_load(merged) != yaml.safe_load(new):
            return new
    except yaml.YAMLError:
        return new
    return merged
