"""The page's recipe tabs: the file as plain data, a Steps-tab edit, the steps in words. Pure module.

The Settings, Steps and Words tabs edit one model of the file (`model_of`: plain JSON, the file's
keys); the server writes it back with `fileformat.dump`, so the File tab always shows what Save
will write (comments survive only an edit on the File tab). `apply_op` is a Steps-tab edit on the
model: a chip set to a setting (`"$key"`) or a fixed value, a step moved, removed or added.

`worded_steps` words the recipe's steps as an automation's Steps screen does, with every blank
(a `$key` an automation's form fills) a dashed chip named by its input's label. `sentence` words
values, not blanks, so each blank is first given a value of its kind to word (a number for a
number, nothing for a structured kind) and its chip is then put back as the blank.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any

from .. import sentence
from ..house import HouseSettings
from ..model import row_from_dict, row_to_dict
from .apply import _find, _where
from .compile import _key, blanks, house_value, steps_of, template_rows
from .fileformat import Input, RecipeFile, Section, house_key
from .kinds import KINDS

_DOLLAR = re.compile(r"\$([A-Za-z_]\w*)(?:\|\S*)?")
_INPUT_FIELDS = ("key", "kind", "default", "label", "help", "section", "optional", "placeholder", "pair", "least",
                 "options", "per_light")
# Kinds whose value is a structure `sentence` would read into: worded as if not set.
_STRUCTURED = ("period_lights", "ranges", "switches", "buttons", "steps", "start_low", "light_settings", "brightness",
               "covers", "curve", "trigger", "action")


# --- the model ----------------------------------------------------------------------------------

def _input_json(i: Input) -> dict:
    return {k: (list(i.options) if k == "options" else copy.deepcopy(getattr(i, k))) for k in _INPUT_FIELDS}


def model_of(r: RecipeFile) -> dict:
    """The file as plain data, in the file's own key names (`from` as `[recipe, version]`)."""
    return {
        "id": r.id, "name": r.name, "version": r.version, "from": list(r.from_) if r.from_ else None,
        "next_id": r.next_id,
        "sections": [{"key": s.key, "title": s.title, "sub": s.sub} for s in r.sections],
        "inputs": [_input_json(i) for i in r.inputs],
        "steps": copy.deepcopy([dict(s) for s in r.steps]),
        "makes": copy.deepcopy(dict(r.makes)), "words": copy.deepcopy(dict(r.words)),
        "upgrade": {str(v): copy.deepcopy(dict(keys)) for v, keys in r.upgrade.items()},
    }


def file_of(m: Mapping, recipe_id: str) -> RecipeFile:
    """The model back as a file, for `dump` (checked only when the dumped text is parsed)."""
    inputs = tuple(Input(**{k: (tuple(i.get(k) or ()) if k == "options" else i.get(k, Input.__dataclass_fields__[k].default))
                            for k in _INPUT_FIELDS})
                   for i in m.get("inputs") or ())
    sections = tuple(Section(s["key"], s.get("title") or "", s.get("sub") or "") for s in m.get("sections") or ())
    origin = m.get("from")
    return RecipeFile(recipe_id, str(m.get("name") or ""), int(m.get("version") or 1), inputs, sections,
                      tuple(copy.deepcopy(list(m.get("steps") or ()))), copy.deepcopy(dict(m.get("words") or {})),
                      copy.deepcopy(dict(m.get("makes") or {})), (origin[0], int(origin[1])) if origin else None,
                      int(m.get("next_id") or 1),
                      upgrade={int(v): copy.deepcopy(dict(keys)) for v, keys in (m.get("upgrade") or {}).items()
                               if str(v).isdigit() and isinstance(keys, Mapping)})


# --- a Steps-tab edit ---------------------------------------------------------------------------

def _place(steps: list, row_id: str) -> tuple[list, int]:
    """The list a step is in (the top level or a block's outcome) and its index there."""
    for i, step in enumerate(steps):
        if step.get("id") == row_id:
            return steps, i
        for sub in (step.get("branches") or {}).values():
            try:
                return _place(sub, row_id)
            except KeyError:
                pass
    raise KeyError(row_id)


def _ids(steps: list) -> set[str]:
    out: set[str] = set()
    for step in steps:
        out.add(str(step.get("id")))
        for sub in (step.get("branches") or {}).values():
            out |= _ids(sub)
    return out


def apply_op(m: Mapping, op: Mapping) -> dict:
    """The model after one Steps-tab edit (a new model; `m` is left as it was). `op`:
    `{op: "set", row_id, path, value}` (a row path as a chip's edit path; `value` `"$key"` for a
    setting), `{op: "move", row_id, dir: -1 | 1}`, `{op: "place", row_id, before}` (`before`: a step
    in the same list), `{op: "remove", row_id}`, `{op: "add", at: "" | "<block id>/<outcome>",
    row}` (a row as the Steps editor makes one, without its id). KeyError: no such step."""
    out = copy.deepcopy(dict(m))
    steps = out.setdefault("steps", [])
    kind = op.get("op")
    if kind == "set":
        step = _find(steps, op["row_id"])
        if step is None:
            raise KeyError(op["row_id"])
        spec, keys = _where(step, [p for p in str(op["path"]).split("/") if p])
        for k in keys[:-1]:
            spec = spec.setdefault(k, {})
        spec[keys[-1]] = copy.deepcopy(op.get("value"))
    elif kind == "move":
        where, i = _place(steps, op["row_id"])
        j = i + (1 if op.get("dir", 1) > 0 else -1)
        if 0 <= j < len(where):
            where[i], where[j] = where[j], where[i]
    elif kind == "place":
        where, i = _place(steps, op["row_id"])
        there, _ = _place(steps, op["before"])
        if there is not where:
            raise KeyError(op["before"])
        step = where.pop(i)
        where.insert(_place(steps, op["before"])[1], step)
    elif kind == "remove":
        where, i = _place(steps, op["row_id"])
        where.pop(i)
    elif kind == "add":
        n = int(out.get("next_id") or 1)
        taken = _ids(steps)
        while f"step.{n}" in taken:
            n += 1
        row = row_from_dict({**copy.deepcopy(dict(op["row"])), "id": f"step.{n}"})
        out["next_id"] = n + 1
        at = str(op.get("at") or "")
        if at:
            block_id, _, outcome = at.rpartition("/")
            block = _find(steps, block_id)
            if block is None:
                raise KeyError(block_id)
            where = block.setdefault("branches", {}).setdefault(outcome, [])
        else:
            where = steps
        where.extend(steps_of([row]))
    else:
        raise KeyError(f"op {kind}")
    return out


# --- the steps in words -------------------------------------------------------------------------

def labels(r: RecipeFile) -> dict[str, str]:
    """Each input's name on a chip: its label (its key in words when it has none); a label two
    inputs share gets the section's title in front from the second on ("Going down · Lights")."""
    titles = {s.key: s.title for s in r.sections}
    out: dict[str, str] = {}
    seen: set[str] = set()
    for i in r.inputs:
        label = i.label or i.key.replace("_", " ").capitalize()
        if label in seen and titles.get(i.section or ""):
            label = f"{titles[i.section]} · {label}"
        seen.add(i.label or label)
        out[i.key] = label
    return out


def _sample(i: Input | None, value: str) -> Any:
    """What a blank is worded as: a number of its kind, on/off, nothing for a structure; an entity
    (or text) stays the blank, which `names` gives its label."""
    if i is None:
        return value
    k = KINDS.get(i.kind)
    if k is None:
        return value
    if k.number:
        hk = house_key(i.default)
        v = house_value(HouseSettings(), hk) if hk else i.default
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 1
    if k.field_kind == "bool":
        return bool(i.default)
    if k.field_kind in _STRUCTURED:
        return None
    return value


def _fill(value: Any, inputs: Mapping[str, Input]) -> Any:
    if isinstance(value, Mapping):
        return {k: _fill(v, inputs) for k, v in value.items()}
    if isinstance(value, list):
        return [v if _key(v) else _fill(v, inputs) for v in value]  # a blank in a list is an entity
    key = _key(value)
    return _sample(inputs.get(key), value) if key else value


def _part(p: sentence.Part, found: Mapping[str, Mapping[str, str]], names: Mapping[str, str]) -> dict:
    edit = dict(p.edit) if p.edit else None
    key = found.get(edit["id"], {}).get(edit["path"]) if edit else None
    if key is None and p.text.startswith("$") and _key(p.text):
        key = _key(p.text)
    if key is not None:
        return {"text": names.get(f"${key}", key), "cls": "chip ph", "edit": {**(edit or {}), "blank": key}}
    text = p.text if p.cls.startswith("chip") else _DOLLAR.sub(lambda x: names.get(f"${x[1]}", x[1]), p.text)
    out = {"text": text, "cls": p.cls}
    if edit:
        out["edit"] = edit
    return out


def _parts(st: Mapping, found: Mapping[str, Mapping[str, str]], names: Mapping[str, str]) -> list[dict]:
    """A step's parts with its blanks as chips; a list blank `sentence` read letter by letter is one
    chip; a row with no words of its own (`then: $action`) shows its blanks."""
    out: list[dict] = []
    for p in st["parts"]:
        d = _part(p, found, names)
        last = out[-1] if out else None
        if last and "blank" in (d.get("edit") or {}) and last.get("edit") == d["edit"]:
            continue
        out.append(d)
    return out or _blank_parts(st["ids"], found, names)


def _blank_parts(ids: list[str], found: Mapping[str, Mapping[str, str]], names: Mapping[str, str]) -> list[dict]:
    """A row with no words of its own (`then: $action`): its blanks."""
    return [{"text": names.get(f"${k}", k), "cls": "chip ph", "edit": {"id": rid, "path": p, "blank": k}}
            for rid in ids for p, k in found.get(rid, {}).items()]


def _plain_step(d: Mapping, at: str, found: Mapping[str, str], names: Mapping[str, str]) -> dict:
    kw, cls = {"when": ("WHEN", "when"), "if": ("IF", "if"), "then": ("THEN", "then")}.get(
        d["kind"], ("BLOCK", "blk") if not at else (at.rpartition("/")[2].replace("_", " "), "br"))
    parts = [{"text": str(d.get("block") or d["kind"]).replace("_", " ").capitalize(), "cls": "" if at else "w"}]
    parts += [{"text": names.get(f"${k}", k), "cls": "chip ph", "edit": {"id": d["id"], "path": p, "blank": k}}
              for p, k in found.items()]
    return {"kw": kw, "kw_cls": f"kw {cls}", "parts": parts, "note": "", "ind": bool(at), "ids": [d["id"]], "at": at}


def _lit_periods(parts: list[dict], inputs: Mapping[str, Input]) -> list[dict]:
    """"it is [Lights]" reads as it means when the times of day come from lights by time of day:
    the row is for the times of day that setting has a light in."""
    out = list(parts)
    for n, p in enumerate(out):
        i = inputs.get((p.get("edit") or {}).get("blank", ""))
        if n and i is not None and i.kind == "lights by time of day" and p["edit"].get("path") == "condition/periods" \
                and out[n - 1] == {"text": "it is", "cls": "w"}:
            out[n - 1] = {"text": "it is a time of day with lights in", "cls": "w"}
    return out


def worded_steps(r: RecipeFile) -> list[dict]:
    """The recipe's steps as the Steps screen shows them (`sentence.steps`' shape, parts as dicts),
    every blank a `chip ph` with its input's label and `edit.blank` its key. A row `sentence`
    can't word is shown plainly: its kind and its blanks."""
    inputs = {i.key: i for i in r.inputs}
    names = {f"${k}": v for k, v in labels(r).items()}
    found = blanks(r)
    rows = template_rows(r)
    dicts = [_fill(row_to_dict(x), inputs) for x in rows]
    try:
        worded = sentence.steps([row_from_dict(d) for d in dicts], names)
    except Exception:  # noqa: BLE001 - a row it can't word is shown plainly
        worded = None
    if worded is not None:
        return [{**st, "parts": _lit_periods(_parts(st, found, names), inputs)} for st in worded]
    out: list[dict] = []

    def walk(items: list[dict], at: str) -> None:
        for d in items:
            try:
                st = sentence.steps([row_from_dict({**d, "branches": {}})], names)
                for s in st:
                    parts = _parts(s, found, names)
                    if at:  # a branch's row: its outcome as the keyword, as `sentence` draws one
                        s = {**s, "kw": at.rpartition("/")[2].replace("_", " "), "kw_cls": "kw br", "ind": True, "at": at}
                        parts = ([{"text": "then", "cls": "w"}] if d["kind"] == "then" else []) + parts
                    out.append({**s, "parts": parts})
            except Exception:  # noqa: BLE001
                out.append(_plain_step(d, at, found.get(d["id"], {}), names))
            for outcome, sub in (d.get("branches") or {}).items():
                walk(sub, f"{d['id']}/{outcome}")

    walk(dicts, "")
    return out
