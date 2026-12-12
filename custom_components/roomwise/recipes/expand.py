"""Blocks built from steps, expanded where their step stands. Pure module.

A recipe step `{id: hall.lit, block: light_for_a_while, with: {…}, branches: {done: […]}}` naming a
`kind: steps` block file is replaced by that block's steps, before anything is built:

- each inner step's id becomes `<step id>.<inner id>` (`hall.lit.on`), nested blocks too
  (`outer.in.on`), so memory and timers keep their own keys;
- `$<block input>` is the step's `with:` value — a `$key` of the recipe stays one (its filters
  follow the block's: `$x|a` then `|b`), a written-in value is put in as it is (`Lit` carries it
  through the block's value filters), and an input left out takes the block's default (a
  house-linked one stays house-linked: `Linked`, read with the automation's house settings);
- each `give: <output>` is replaced by the step's branch for that output (the recipe's own steps,
  their ids as written); a missing branch drops the `give`;
- the step's `only_if:` keeps every step it became.

A step naming a state machine (`kind: states`) is left as it is: it is one ordinary block row.
`block_makes` gives what the blocks' `makes:` add to the recipe's (`compile.makes_rows`).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

_REF = re.compile(r"\$([A-Za-z_]\w*)((?:\|[^|$\s]+)*)")


@dataclass(frozen=True)
class Lit:
    """A value written into `with:`, read through the value filters the block's `$input|…` adds."""

    value: Any
    filters: str  # "|f:arg|g"


@dataclass(frozen=True)
class Linked:
    """A block input left out of `with:` whose default is a house setting ("house.<key>")."""

    key: str


def _values(fb, with_: Mapping) -> dict[str, Any]:
    from .fileformat import house_key

    out: dict[str, Any] = {}
    for i in fb.inputs:
        if i.key in with_:
            out[i.key] = with_[i.key]
        elif (hk := house_key(i.default)) is not None:
            out[i.key] = Linked(hk)
        else:
            out[i.key] = copy.deepcopy(i.default)
    return out


def _sub(value: Any, values: Mapping[str, Any]) -> Any:
    if isinstance(value, Mapping):
        return {k: _sub(v, values) for k, v in value.items()}
    if isinstance(value, list):
        return [_sub(v, values) for v in value]
    if not isinstance(value, str) or not (m := _REF.fullmatch(value.strip())) or m.group(1) not in values:
        return value
    given, filters = values[m.group(1)], m.group(2)
    if not filters:
        return copy.deepcopy(given)
    if isinstance(given, str) and _REF.fullmatch(given.strip()):
        return given.strip() + filters
    return Lit(copy.deepcopy(given), filters)


def _prefixed(steps, prefix: str) -> list[dict]:
    out = []
    for st in steps:
        st = dict(st)
        if isinstance(st.get("id"), str):
            st["id"] = f"{prefix}.{st['id']}"
        if isinstance(st.get("branches"), Mapping):
            st["branches"] = {o: _prefixed(sub, prefix) if isinstance(sub, list) else sub
                              for o, sub in st["branches"].items()}
        out.append(st)
    return out


def _as_list(x: Any) -> list:
    return list(x) if isinstance(x, list) else [x]


def _with_only_if(step: Mapping, only_if: Any) -> dict:
    step = dict(step)
    step["only_if"] = [*_as_list(step["only_if"]), *_as_list(only_if)] if step.get("only_if") is not None else only_if
    return step


def _given(steps, branches: Mapping) -> list[dict]:
    out: list[dict] = []
    for st in steps:
        if "give" in st:
            sub = branches.get(st["give"])
            for s in copy.deepcopy(sub) if isinstance(sub, list) else ():
                out.append(_with_only_if(s, st["only_if"]) if st.get("only_if") is not None else s)
            continue
        if isinstance(st.get("branches"), Mapping):
            st = {**st, "branches": {o: _given(sub, branches) if isinstance(sub, list) else sub
                                     for o, sub in st["branches"].items()}}
        out.append(st)
    return out


def expand(steps: tuple[Mapping, ...], blocks: Mapping[str, Any], _using: tuple[str, ...] = ()) -> tuple[Mapping, ...]:
    """The steps with every step that uses a block built from steps replaced by that block's
    steps (recursively). Anything else is left as it is."""
    out: list[Mapping] = []
    for st in steps:
        name = st.get("block") if isinstance(st, Mapping) else None
        fb = blocks.get(name) if isinstance(name, str) else None
        if fb is None or getattr(fb, "kind", None) != "steps" or name in _using:
            out.append(st)
            continue
        with_ = st.get("with") if isinstance(st.get("with"), Mapping) else {}
        body = list(expand(tuple(_sub(list(fb.steps), _values(fb, with_))), blocks, (*_using, name)))
        body = _given(_prefixed(body, str(st["id"])), st.get("branches") or {})
        if st.get("only_if") is not None:
            body = [_with_only_if(b, st["only_if"]) for b in body]
        out.extend(body)
    return tuple(out)


def block_makes(steps, blocks: Mapping[str, Any]) -> tuple[dict[str, dict], list[tuple[str, str, str, int]]]:
    """({key: helper spec} the recipe's block steps add, [(key, the first step, a later step, that
    step's index)] for a key two steps give). A state machine's helpers are filled by its own row
    (`block:` its step id); a steps block's by the inner block row its `block:` names (prefixed).
    A helper with no `id:` asks for `<domain>.<automation name>_<key>`."""
    out: dict[str, dict] = {}
    owner: dict[str, str] = {}
    clashes: list[tuple[str, str, str, int]] = []
    for i, st in enumerate(steps or ()):
        name = st.get("block") if isinstance(st, Mapping) else None
        fb = blocks.get(name) if isinstance(name, str) else None
        if fb is None or not isinstance(st.get("id"), str):
            continue
        for key, spec in (fb.makes or {}).items():
            if not isinstance(spec, Mapping):
                continue
            spec = copy.deepcopy(dict(spec))
            spec["block"] = st["id"] if fb.kind == "states" else f"{st['id']}.{spec.get('block')}"
            spec.setdefault("value", key)
            spec.setdefault("id", f"{spec.get('domain', 'sensor')}.{{automation_name|slug}}_{key}")
            if key in out:
                clashes.append((str(key), owner[key], st["id"], i))
                continue
            out[str(key)] = spec
            owner[str(key)] = st["id"]
    return out, clashes


def blocks_in(steps, files: Mapping[str, Any], _seen: frozenset[str] = frozenset()) -> set[str]:
    """The file blocks the steps use: named by a `block:` step (in branches too), and the ones those
    use in turn (a block built from steps names its own)."""
    out: set[str] = set()
    for st in steps or ():
        if not isinstance(st, Mapping):
            continue
        name = st.get("block")
        if isinstance(name, str) and name in files and name not in _seen:
            out.add(name)
            out |= blocks_in(getattr(files[name], "steps", ()) or (), files, _seen | {name})
        branches = st.get("branches")
        for sub in branches.values() if isinstance(branches, Mapping) else ():
            if isinstance(sub, list):
                out |= blocks_in(sub, files, _seen)
    return out

