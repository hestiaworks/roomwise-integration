"""An automation as YAML: what the YAML tab shows and reads back. Pure module.

A recipe automation is its recipe id and its form values (`recipe:` and `form:`); with `steps:` added it
is the recipe's built rows written out, and saving them makes them its own. An automation with its own
steps is just `steps:`. The rows are the stored JSON shape (`model.row_to_dict`), so what is shown is
what is kept. Reading is strict: a key nothing uses, a step that can't be read, or YAML that doesn't
parse is a problem with its line, and nothing is saved.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from typing import Any

import yaml

from .model import Action, Condition, Row, Trigger, row_from_dict, row_to_dict

_TOP = ("recipe", "form", "steps")
_ROW_KEYS = ("id", "kind", "triggers", "condition", "action", "block", "settings", "branches")
_JSON_NAMES = {"from_": "from", "is_": "is"}


def _keys(cls) -> tuple[str, ...]:
    return tuple(_JSON_NAMES.get(f.name, f.name) for f in fields(cls) if f.name != "by_time")


_TRIGGER_KEYS, _CONDITION_KEYS, _ACTION_KEYS = _keys(Trigger), _keys(Condition), _keys(Action)


@dataclass(frozen=True)
class Problem:
    line: int
    text: str
    row_id: str | None = None


@dataclass
class Parsed:
    recipe: str | None = None
    form: dict | None = None
    form_lines: dict[str, int] = field(default_factory=dict)
    form_line: int = 1
    rows: tuple[Row, ...] | None = None
    row_lines: dict[str, int] = field(default_factory=dict)
    steps_line: int = 1
    problems: list[Problem] = field(default_factory=list)


# --- writing -------------------------------------------------------------------------------------

def _plain(value: Any) -> Any:
    """JSON-shaped: tuples are lists, maps are plain dicts."""
    return json.loads(json.dumps(value))


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data) -> bool:
        return True


def _dump(doc: Mapping) -> str:
    return yaml.dump(_plain(doc), Dumper=_Dumper, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100)


def dump(recipe_id: str | None, form: Mapping | None, rows: tuple[Row, ...] | None, *, header: str = "") -> str:
    """`recipe:` and `form:` for an automation that follows a recipe, `steps:` for rows (its own, or a
    recipe's built ones, to be made its own)."""
    doc: dict[str, Any] = {}
    if recipe_id is not None:
        doc["recipe"] = recipe_id
        doc["form"] = dict(form or {})
    if rows is not None:
        doc["steps"] = [row_to_dict(r) for r in rows]
    text = _dump(doc)
    return f"{header.rstrip()}\n{text}" if header else text


# --- reading -------------------------------------------------------------------------------------

class _Map(dict):
    line = 1
    key_lines: dict


class _Seq(list):
    line = 1
    item_lines: list


class _Loader(yaml.SafeLoader):
    """Plain scalars as YAML 1.2 reads them, which is what a person typing `on`, `no` or `23:00` means:
    only `true` and `false` are booleans, and a number is a plain decimal. (PyYAML's 1.1 turns `on` into
    True and `23:00` into 1380, and a state or a time of day never comes out right.)"""


_Loader.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in rules if tag not in ("tag:yaml.org,2002:bool", "tag:yaml.org,2002:int", "tag:yaml.org,2002:float")]
    for ch, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_Loader.add_implicit_resolver("tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))
_Loader.add_implicit_resolver("tag:yaml.org,2002:int", re.compile(r"^(?:[-+]?[0-9]+|0x[0-9a-fA-F]+)$"), list("-+0123456789"))
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$"),
    list("-+0123456789."))


def _int(loader: _Loader, node: yaml.ScalarNode) -> int:
    text = loader.construct_scalar(node)
    return int(text, 16) if text.lstrip("+-").lower().startswith("0x") else int(text, 10)


_Loader.add_constructor("tag:yaml.org,2002:int", _int)


def _map(loader: _Loader, node: yaml.MappingNode) -> _Map:
    loader.flatten_mapping(node)
    out = _Map()
    out.line, out.key_lines = node.start_mark.line + 1, {}
    for k, v in node.value:
        key = loader.construct_object(k, deep=True)
        out[key] = loader.construct_object(v, deep=True)
        out.key_lines[key] = k.start_mark.line + 1
    return out


def _seq(loader: _Loader, node: yaml.SequenceNode) -> _Seq:
    out = _Seq(loader.construct_object(v, deep=True) for v in node.value)
    out.line, out.item_lines = node.start_mark.line + 1, [v.start_mark.line + 1 for v in node.value]
    return out


_Loader.add_constructor("tag:yaml.org,2002:map", _map)
_Loader.add_constructor("tag:yaml.org,2002:seq", _seq)


def _line(d: Any, key: str | None = None) -> int:
    if isinstance(d, _Map):
        return d.key_lines.get(key, d.line) if key is not None else d.line
    return getattr(d, "line", 1)


def _unknown(d: Mapping, allowed: tuple[str, ...], what: str, problems: list[Problem], row_id: str | None) -> None:
    for k in d:
        if k not in allowed:
            problems.append(Problem(_line(d, k), f"“{k}” is not something {what} has. It has: {', '.join(allowed)}.", row_id))


def _read_row(d: Any, problems: list[Problem], lines: dict[str, int]) -> Row | None:
    if not isinstance(d, Mapping):
        problems.append(Problem(_line(d), "A step is a list of its keys: id, kind, …"))
        return None
    rid = d.get("id") if isinstance(d.get("id"), str) else None
    if d.get("id") is not None and rid is None:
        problems.append(Problem(_line(d, "id"), f"A step’s id is text, like step.1 (“{d['id']}” is a number)."))
        return None
    if rid is None or not isinstance(d.get("kind"), str):
        problems.append(Problem(_line(d), "A step needs an id and a kind (when, if, then, block or makes).", rid))
        return None
    lines.setdefault(rid, _line(d))
    bad = len(problems)
    _unknown(d, _ROW_KEYS, "a step", problems, rid)
    for key, allowed, what in (("condition", _CONDITION_KEYS, "an IF"), ("action", _ACTION_KEYS, "a THEN")):
        if isinstance(d.get(key), Mapping):
            _unknown(d[key], allowed, what, problems, rid)
            if key == "action" and "targets" in d[key] and not isinstance(d[key]["targets"], list):
                problems.append(Problem(_line(d[key], "targets"), "“targets” is a list of entities, one per line.", rid))
    if d.get("triggers") is not None and not isinstance(d["triggers"], list):
        problems.append(Problem(_line(d, "triggers"), "“triggers” is a list.", rid))
    for t in d.get("triggers") or ():
        if isinstance(t, Mapping):
            _unknown(t, _TRIGGER_KEYS, "a trigger", problems, rid)
        else:
            problems.append(Problem(_line(t), "A trigger is a list of its keys: kind, entity, …", rid))
    branches = d.get("branches")
    if branches is not None and not isinstance(branches, Mapping):
        problems.append(Problem(_line(d, "branches"), "“branches” says, for each outcome, the steps under it.", rid))
        branches = None
    for outcome, sub in (branches or {}).items():
        if not isinstance(sub, list):
            problems.append(Problem(_line(branches, outcome), f"Under “{outcome}” goes a list of steps.", rid))
            continue
        for item in sub:
            _read_row(item, problems, lines)
    if len(problems) > bad:
        return None
    try:
        return row_from_dict(_plain_copy(d))
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        problems.append(Problem(_line(d), f"This step can’t be read: {err}.", rid))
        return None


def _plain_copy(d: Any) -> Any:
    if isinstance(d, Mapping):
        return {k: _plain_copy(v) for k, v in d.items()}
    if isinstance(d, list):
        return [_plain_copy(v) for v in d]
    return d


def parse(text: str, *, follows: str | None) -> Parsed:
    """The text read. `follows`: the recipe the automation follows (None: it has its own steps). Problems,
    each with its line, say what is wrong; `rows` and `form` are set only when nothing is."""
    out = Parsed()
    try:
        doc = yaml.load(text, Loader=_Loader)  # noqa: S506 - a SafeLoader subclass
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        out.problems.append(Problem((mark.line + 1) if mark is not None else 1,
                                    f"The YAML can’t be read: {getattr(err, 'problem', None) or err}."))
        return out
    if doc is None:
        doc = _Map()
    if not isinstance(doc, Mapping):
        out.problems.append(Problem(1, "This is a list of settings: recipe, form, steps."))
        return out
    allowed = _TOP if follows is not None else ("steps",)
    for k in doc:
        if k not in allowed:
            hint = ("An automation with its own steps has only steps:. Use Follow to give it a recipe again."
                    if follows is None and k in _TOP else f"It has: {', '.join(allowed)}.")
            out.problems.append(Problem(_line(doc, k), f"“{k}” is not something an automation has. {hint}"))
    if follows is not None:
        if doc.get("recipe") != follows:
            out.problems.append(Problem(_line(doc, "recipe"),
                                        f"This automation follows {follows}. To follow another recipe, make a new automation from it."))
        out.recipe = follows
        form = doc.get("form")
        out.form_line = _line(doc, "form")
        if not isinstance(form, Mapping):
            out.problems.append(Problem(_line(doc, "form"), "“form” is the recipe’s settings, one per line."))
        else:
            out.form = _plain_copy(form)
            out.form_lines = {k: _line(form, k) for k in form}
    if "steps" in doc:
        out.steps_line = _line(doc, "steps")
        steps = doc["steps"]
        if not isinstance(steps, list):
            out.problems.append(Problem(out.steps_line, "“steps” is a list, one step after another."))
        else:
            rows = [_read_row(item, out.problems, out.row_lines) for item in steps]
            out.rows = tuple(r for r in rows if r is not None)
    elif follows is None:
        out.problems.append(Problem(1, "An automation with its own steps needs steps:."))
    if out.problems:
        out.rows = out.form = None
    return out


def row_line(parsed: Parsed, row_id: str) -> int:
    return parsed.row_lines.get(row_id, parsed.steps_line)


def protected(old: tuple[Row, ...], new: tuple[Row, ...], parsed: Parsed) -> list[Problem]:
    """MAKES rows are written by Roomwise (their ids name the helpers in Home Assistant): shown, but a
    change, an added one or a missing one is refused at its line. So is what a helper depends on: the
    block step whose memory it reads has to stay, under its id, and the helper has to keep reading it."""
    def walk(items):
        for r in items:
            yield r
            for sub in r.branches.values():
                yield from walk(sub)

    def makes(rows) -> dict[str, dict]:
        return {r.id: _plain(row_to_dict(r)) for r in walk(rows) if r.kind == "makes"}

    def blocks(rows) -> dict[str, str | None]:
        return {r.id: r.block for r in walk(rows) if r.kind == "block"}

    was, now = makes(old), makes(new)
    problems = []
    for rid, row in now.items():
        if rid not in was:
            problems.append(Problem(row_line(parsed, rid), f"“{rid}” would make a new helper. MAKES steps are written by Roomwise; "
                                                            "they can’t be added here.", rid))
        elif row != was[rid]:
            problems.append(Problem(row_line(parsed, rid), f"“{rid}” makes a helper in Home Assistant, so it can’t be changed here.", rid))
    for rid in was:
        if rid not in now:
            problems.append(Problem(parsed.steps_line, f"“{rid}” makes a helper in Home Assistant, so it can’t be removed here.", rid))
    had, has = blocks(old), blocks(new)
    for rid, row in now.items():
        block = (row.get("settings") or {}).get("block")
        if block and rid in was and had.get(block) is not None and has.get(block) != had[block]:
            what = "isn’t there any more" if block not in has else "is a different kind of block now"
            problems.append(Problem(row_line(parsed, rid), f"“{rid}” keeps a helper up to date from the memory of the step “{block}”, which {what}. "
                                                            "Keep that step, with its id and its block.", rid))
    gone = [rid for rid in had if rid not in has]
    for rid in has:
        if rid not in had and gone:
            problems.append(Problem(row_line(parsed, rid), f"The step “{gone[0]}” can’t be renamed here: its memory (what it last saw, "
                                                            "a cycle in progress) would be lost and its helpers would stop updating.", rid))
    return problems
