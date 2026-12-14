"""A recipe edit reaching the automations made from it; "Make it a setting". Pure module.

Saving a recipe changes every automation linked to it, as a blueprint does: `plan_change` says
which ones and how (settings added, removed or reset, rows dropped), `confirm_text` asks in the
canvas's words, `blocked` refuses an edit that would drop a power-cycle mid-way, and
`apply_change` gives each automation its new form — values set before are kept while their input
remains with the same kind and the value still fits; new inputs start at their defaults; removed
inputs' values go; a value that no longer fits goes back to the default.

`make_setting` turns a literal in a recipe's steps into a new input: the input is added and the
value at that row path becomes `$key` (a trigger option not written yet, such as a distance limit
the chip's popover offers, is added with it). Row paths are the sentence chips' edit paths
(`triggers/1/within_m`, `action/brightness/night`, `condition/entity`, `settings/window_s`);
a trigger's index counts the step's triggers as the file writes them.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from ..house import HouseSettings, resolve
from ..model import ACTION_KINDS, Automation, RecipeLink
from .compile import _ref, build_rows
from .fileformat import CONDITION_KINDS, TRIGGER_KINDS, FileProblem, Input, RecipeFile, dump, house_key, keep_comments
from .filters import OMIT, VALUE_FILTERS
from .kinds import validate_value
from .words import number_words

if TYPE_CHECKING:
    from ..engine import RunState


@dataclass(frozen=True)
class Change:
    automations: tuple[str, ...]   # the automations linked to the recipe
    added: tuple[str, ...]         # input keys the new version adds
    removed: tuple[str, ...]       # input keys it no longer has
    reset: tuple[str, ...]         # input keys whose value some automation can't keep
    dropped_rows: tuple[str, ...]  # row ids some automation no longer has


def _default(i: Input) -> Any:
    return None if house_key(i.default) else copy.deepcopy(i.default)


def _keeps(old: Input | None, new: Input, value: Any) -> bool:
    """The value stays: same kind, it still fits, and a choice still offers it."""
    return (old is not None and old.kind == new.kind and validate_value(new.kind, value, new.least) is None
            and (not new.options or value is None or value in new.options))


class _OldForm:
    """The old file's form as it reads, for `upgrade:` expressions (a value filter's `vals`):
    defaults filled in, a house-linked `None` kept `None`."""

    def __init__(self, old: RecipeFile | None, form: Mapping):
        self.inputs = {i.key: i for i in old.inputs} if old is not None else {}
        self.form = form

    def get(self, key: str) -> Any:
        v = self.form.get(key)
        inp = self.inputs.get(key)
        if v is not None or inp is None or house_key(inp.default):
            return copy.deepcopy(v)
        return copy.deepcopy(inp.default)


def _upgraded(old: RecipeFile | None, new: RecipeFile, form: Mapping, linked_version: int | None) -> dict[str, Any]:
    """The values `new.upgrade` gives an automation linked at `linked_version`: every entry for that
    version or a later one below the new file's, oldest first, read against the old form."""
    if linked_version is None:
        return {}
    vals = _OldForm(old, form)
    out: dict[str, Any] = {}
    for version in sorted(v for v in new.upgrade if v >= linked_version):
        for key, expr in new.upgrade[version].items():
            ref = _ref(expr)
            if ref is None:
                out[key] = copy.deepcopy(expr)
                continue
            v = vals.get(ref[0])
            for name, arg in ref[1]:
                v = VALUE_FILTERS[name](v, ref[0], vals, arg)
            out[key] = None if v is OMIT else v
    return out


def upgrade_form(old: RecipeFile | None, new: RecipeFile, form: Mapping, linked_version: int) -> dict:
    """The form an automation linked at `linked_version` of `old` gets under `new`: the values the
    new file's `upgrade:` gives, then 0.2's keep/reset rules for the rest. With no old file (it
    isn't kept: a link older than the file at a start), the form is read as it is, and a value
    stays while the new file's setting of that key takes it."""
    return _form(old, new, form, linked_version)[0]


def _form(old: RecipeFile | None, new: RecipeFile, form: Mapping,
          linked_version: int | None = None) -> tuple[dict, list[str]]:
    """The form for the new version, and the keys whose value went back to the default."""
    before = {i.key: i for i in (old or new).inputs}
    upgraded = _upgraded(old, new, form, linked_version)
    out: dict[str, Any] = {}
    reset: list[str] = []
    for i in new.inputs:
        if i.key in upgraded:
            out[i.key] = upgraded[i.key]
            continue
        if i.key in form and _keeps(before.get(i.key), i, form[i.key]):
            out[i.key] = copy.deepcopy(form[i.key])
            continue
        out[i.key] = _default(i)
        if i.key in before and i.key in form and form[i.key] != out[i.key]:
            reset.append(i.key)
    return out, reset


def apply_change(old: RecipeFile, new: RecipeFile, a: Automation) -> Automation:
    """The automation as the new version of its recipe makes it (its link follows the file's version)."""
    if a.recipe is None:
        return a
    form, _ = _form(old, new, a.recipe.form, a.recipe.version)
    return replace(a, recipe=RecipeLink(a.recipe.id, new.version, form))


def _ids(rows) -> set[str]:
    out: set[str] = set()
    for r in rows:
        out.add(r.id)
        for sub in r.branches.values():
            out |= _ids(sub)
    return out


def rows_dropped(old: RecipeFile, new: RecipeFile, a: Automation, house: HouseSettings) -> set[str]:
    """The row ids this automation has now and won't have under the new version."""
    if a.recipe is None:
        return set()
    h = resolve(house, a.overrides)
    before = build_rows(old, a.recipe.form, h, a.name)
    after = build_rows(new, apply_change(old, new, a).recipe.form, h, a.name)
    return _ids(before) - _ids(after)


def plan_change(old: RecipeFile, new: RecipeFile, automations: Mapping[str, Automation],
                house: HouseSettings) -> Change:
    linked = {aid: a for aid, a in automations.items() if a.recipe is not None and a.recipe.id == new.id}
    have, now = [i.key for i in old.inputs], [i.key for i in new.inputs]
    reset: list[str] = []
    dropped: set[str] = set()
    for a in linked.values():
        reset += [k for k in _form(old, new, a.recipe.form, a.recipe.version)[1] if k not in reset]
        dropped |= rows_dropped(old, new, a, house)
    return Change(tuple(linked), tuple(k for k in now if k not in have), tuple(k for k in have if k not in now),
                  tuple(reset), tuple(sorted(dropped)))


# --- A block edit reaching its users ---------------------------------------------------------------

@dataclass(frozen=True)
class BlockChange:
    recipes: tuple[str, ...]       # the recipes the changed automations are made from (first seen first)
    automations: tuple[str, ...]   # the automations whose rows or state machine change
    reset: tuple[tuple[str, str, str], ...]  # (automation id, its state that is gone, where it starts again)
    dropped_rows: tuple[str, ...]  # row ids some automation no longer has


def row_blocks(rows) -> set[str]:
    """The kinds of the block rows (in branches too)."""
    out: set[str] = set()
    for r in rows:
        if r.kind == "block" and r.block:
            out.add(r.block)
        for sub in r.branches.values():
            out |= row_blocks(sub)
    return out


def _all_rows(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _all_rows(sub)


def rows_with_block(b: Any, r: RecipeFile | None, a: Automation, house: HouseSettings, engine=None):
    """The rows the automation runs with this version of the block in place of the one in use (its
    own steps, when it has no recipe)."""
    from . import FILE_BLOCKS, blocks_as

    if a.recipe is None or r is None:
        return a.rows
    with blocks_as({**FILE_BLOCKS, b.id: b}):
        return build_rows(r, a.recipe.form, resolve(house, a.overrides), a.name, engine)


def plan_block_change(old: Any, new: Any, recipes: Mapping[str, RecipeFile], automations: Mapping[str, Automation],
                      runs: Mapping[str, RunState], house: HouseSettings) -> BlockChange:
    """What saving the block's new version changes: the automations whose rows change (made from a
    recipe that uses it, through other blocks too) or whose state machine is the block and changed
    (their own steps too), the recipes they are made from, each one whose state is gone, and the
    rows dropped. An automation that can't be built with the old version is passed over (it is
    broken already)."""
    from . import FILE_BLOCKS
    from .expand import blocks_in

    files_old, files_new = {**FILE_BLOCKS, old.id: old}, {**FILE_BLOCKS, new.id: new}
    using = {rid for rid, r in recipes.items()
             if old.id in blocks_in(r.steps, files_old) or new.id in blocks_in(r.steps, files_new)}
    machine_changed = replace(old, text="") != replace(new, text="")
    names: list[str] = []
    changed: list[str] = []
    reset: list[tuple[str, str, str]] = []
    dropped: set[str] = set()
    for aid, a in automations.items():
        if a.recipe is not None:
            if a.recipe.id not in using:
                continue
            try:
                before = rows_with_block(old, recipes[a.recipe.id], a, house)
            except Exception:  # noqa: BLE001 - broken before this edit: not this block's doing
                continue
            after = rows_with_block(new, recipes[a.recipe.id], a, house)
        elif old.id in row_blocks(a.rows):
            before = after = a.rows
        else:
            continue
        machines = [row for row in _all_rows(after) if row.kind == "block" and row.block == new.id] \
            if new.kind == "states" else []
        if before == after and not (machines and machine_changed):
            continue
        changed.append(aid)
        if a.recipe is not None and a.recipe.id not in names:
            names.append(a.recipe.id)
        dropped |= _ids(before) - _ids(after)
        run = runs.get(aid)
        for row in machines:
            mem = run.memory.get(row.id) if run is not None else None
            state = mem.get("state") if isinstance(mem, Mapping) else None
            if isinstance(state, str) and state not in new.states:
                reset.append((aid, state, str(new.start)))
    return BlockChange(tuple(names), tuple(changed), tuple(reset), tuple(sorted(dropped)))


def block_confirm_text(name: str, change: BlockChange, names: Mapping[str, str]) -> str:
    """"Save Lights for a while? It changes 2 automations: Hall and Porch, through the recipe Hall
    light. Each keeps its settings." and, for each automation whose state is gone, " Washer is in
    “finished”, which is gone; it starts again at “idle”." `names`: automation id → name, and
    "recipe:<id>" (else the id) → the recipe's name."""
    n = len(change.automations)
    who = _and([names.get(aid, aid) for aid in change.automations])
    made = [names.get(f"recipe:{rid}", names.get(rid, rid)) for rid in change.recipes]
    through = f", through the recipe{'s' if len(made) > 1 else ''} {_and(made)}" if made else ""
    keeps = "It keeps its settings." if n == 1 else "Each keeps its settings."
    out = f"Save {name}? It changes {n} automation{'' if n == 1 else 's'}: {who}{through}. {keeps}"
    for aid, state, start in change.reset:
        out += f" {names.get(aid, aid)} is in “{state}”, which is gone; it starts again at “{start}”."
    return out


def block_confirm_button(change: BlockChange) -> str:
    n = len(change.automations)
    return f"Save and update {n} automation{'' if n == 1 else 's'}"


def block_remove_refusal(name: str, users: list[str]) -> str | None:
    """Why the block can't be removed ("Used by Hall light — change those first."), None when
    nothing uses it. `name`: the block's (the words name only its users)."""
    if not users:
        return None
    return f"Used by {_and(list(users))} — change those first."


# --- A trial build ------------------------------------------------------------------------------

def _line_of(text: str, key: str) -> int:
    for n, ln in enumerate(text.splitlines(), 1):
        if ln.startswith(f"{key}:"):
            return n
    return 1


def trial(r: RecipeFile, old: RecipeFile | None = None, automations: Mapping[str, Automation] | None = None,
          house: HouseSettings | None = None, engine=None) -> FileProblem | None:
    """A file that reads, built as Roomwise would use it: its steps with the defaults and with each
    automation made from it (its form as `apply_change` leaves it), its template and words, what the
    recipe's tabs draw. None when it all builds; else the error, at the part that failed. An
    automation the old version can't build either is passed over (it is broken already)."""
    from . import edit, words
    from .compile import template_rows, to_def
    from .fileformat import form_sections

    house = house or HouseSettings()
    defaults = {f.key: f.default for f in to_def(r).fields}
    linked = [a for a in (automations or {}).values() if a.recipe is not None and a.recipe.id == r.id]
    part = "steps"
    try:
        template_rows(r)
        build_rows(r, defaults, house)
        for a in linked:
            h = resolve(house, a.overrides)
            if old is not None:
                try:
                    build_rows(old, a.recipe.form, h, a.name, engine)
                except Exception:  # noqa: BLE001 - broken before this edit: not this file's doing
                    continue
            form = apply_change(old, r, a).recipe.form if old is not None else a.recipe.form
            part = "steps"
            build_rows(r, form, h, a.name, engine)
            part = "words"
            words.does(r, form, {})
            words.line(r, form, {})
        part = "words"
        words.does(r, defaults, {})
        words.line(r, defaults, {})
        words.tile(r)
        part = "steps"
        form_sections(r)
        edit.worded_steps(r)
        edit.labels(r)
        edit.model_of(r)
    except Exception as err:  # noqa: BLE001 - whatever fails, the file is the problem
        where = "Its words" if part == "words" else "Its steps"
        return FileProblem(_line_of(r.text, part),
                           f"{where} can’t be built: {type(err).__name__}: {err}. Roomwise keeps the last good version.")
    return None


# --- Words ------------------------------------------------------------------------------------

def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _value_words(i: Input) -> str:
    if house_key(i.default):
        return "as in Settings"
    v = i.default
    if isinstance(v, bool):
        return "on" if v else "off"
    if v is None or v == "" or v == [] or v == {}:
        return "not set"
    return number_words(i.kind, v)


def _label(i: Input) -> str:
    return i.label or i.key.replace("_", " ")


def confirm_text(name: str, change: Change, new: RecipeFile, names: Mapping[str, str]) -> str:
    """"Save Staircase? 1 automation uses it: Staircase. It gets the new setting at its default,
    1.5 m, and keeps everything you set before." (n automations: "…use it: A, B and C. They get …")."""
    n = len(change.automations)
    who = _and([names.get(aid, aid) for aid in change.automations])
    one = n == 1
    head = f"Save {name}? {n} automation{'' if one else 's'} use{'s' if one else ''} it: {who}."
    inputs = {i.key: i for i in new.inputs}
    added = [inputs[k] for k in change.added if k in inputs]
    they, keep = ("It", "keeps") if one else ("They", "keep")
    if len(added) == 1:
        body = f" {they} {'gets' if one else 'get'} the new setting at its default, {_value_words(added[0])}, and {keep} everything you set before."
    elif added:
        body = (f" {they} {'gets' if one else 'get'} the new settings at their defaults, "
                f"{_and([_value_words(i) for i in added])}, and {keep} everything you set before.")
    else:
        body = f" {they} {keep} everything you set before."
    tail = "".join(f" · {_label(inputs[k])} goes back to {_value_words(inputs[k])}: the old value doesn’t fit."
                   for k in change.reset if k in inputs)
    return head + body + tail


def confirm_button(change: Change) -> str:
    n = len(change.automations)
    return f"Save and update {n} automation{'' if n == 1 else 's'}"


def blocked(change: Change, runs: Mapping[str, RunState], names: Mapping[str, str] | None = None) -> str | None:
    """Why the edit can't be saved now: a row it drops is a power-cycle with its plug off (only its
    memory brings the plug back on)."""
    for aid in change.automations:
        run = runs.get(aid)
        if run is None:
            continue
        for rid in change.dropped_rows:
            mem = run.memory.get(rid)
            if isinstance(mem, Mapping) and mem.get("in_progress"):
                return f"{(names or {}).get(aid, aid)} is in the middle of a power-cycle; save again when it has finished."
    return None


# --- Make it a setting --------------------------------------------------------------------------

_TRIGGER_BACK = {"from_": "from", "for_s": "for", "within_m": "within"}
_ACTION_BACK = {"after_s": "after", "for_s": "for"}


def _find(steps: list, row_id: str) -> dict | None:
    for step in steps:
        if step.get("id") == row_id:
            return step
        for sub in (step.get("branches") or {}).values():
            if (found := _find(sub, row_id)) is not None:
                return found
    return None


def _head(spec: Mapping, kinds) -> str:
    return next(k for k in spec if k in kinds)


def _where(step: dict, parts: list[str]) -> tuple[dict, list[str]]:
    """The mapping in the step and the keys inside it that a row path points at."""
    first, rest = parts[0], parts[1:]
    if first == "triggers":
        spec = step["when"][int(rest[0])]
        field, more = rest[1], rest[2:]
        if field in ("entity", "button", "at"):
            key = _head(spec, TRIGGER_KINDS)
        elif field == "within_s" and "within_s" not in spec:
            key = "within"
        else:
            key = _TRIGGER_BACK.get(field, field)
        return spec, [key, *more]
    if first == "action":
        spec = step["then"]
        field, more = rest[0], rest[1:]
        if field == "targets":
            return spec, [_head(spec, ACTION_KINDS)]
        if field == "params":
            return spec, more
        return spec, [_ACTION_BACK.get(field, field), *more]
    if first == "condition":
        spec = step["if"]
        field = rest[0]
        if field in ("entity", "periods", "triggers"):
            return spec, [_head(spec, CONDITION_KINDS)]
        return spec, ["is" if field == "is_" else field]
    if first == "settings":
        if "block" in step and rest[0] != "holds":
            return step.setdefault("with", {}), rest
        return step.setdefault("settings", {}), rest
    raise KeyError(f"No step value at {'/'.join(parts)}")


def make_setting(r: RecipeFile, row_id: str, path: str, value: Any, new_input: Input) -> RecipeFile:
    """The recipe with a new input and `$key` where the row path held a value (`value`, which is
    also the input's default when it gives none)."""
    if any(i.key == new_input.key for i in r.inputs):
        raise ValueError(f"There’s already a setting “{new_input.key}”.")
    steps = copy.deepcopy([dict(s) for s in r.steps])
    step = _find(steps, row_id)
    if step is None:
        raise KeyError(f"There is no step {row_id}")
    spec, keys = _where(step, [p for p in path.split("/") if p])
    for k in keys[:-1]:
        spec = spec.setdefault(k, {})
    spec[keys[-1]] = f"${new_input.key}"
    if isinstance(spec, dict) and "within" in spec and "distance" not in spec and "rise" not in spec:  # a rise's within is time
        raise ValueError("A distance limit needs its distance sensor, and this step names none. "
                         "Pick the distance sensor on this step first (or make it a setting too).")
    if new_input.default is None and value is not None:
        new_input = replace(new_input, default=copy.deepcopy(value))
    out = replace(r, inputs=(*r.inputs, new_input), steps=tuple(steps))
    return replace(out, text=keep_comments(r.text, dump(out)) if r.text else dump(out))


_JSON = {"from_": "from", "is_": "is"}


def set_row_value(rows, row_id: str, path: str, value: Any):
    """The rows with the value at one row's edit path set (an own copy's "change it here only"). The edit is
    made on the rows as built; a recipe's by-time light action is only then written as its `levels`."""
    from dataclasses import replace

    from ..model import own_rows, row_from_dict, row_to_dict

    def walk(items: list[dict]) -> bool:
        for d in items:
            if d["id"] == row_id:
                keys = [_JSON.get(p, p) for p in path.split("/") if p]
                spot: Any = d
                for k in keys[:-1]:
                    spot = spot[int(k)] if isinstance(spot, list) else spot.setdefault(k, {})
                if isinstance(spot, list):
                    spot[int(keys[-1])] = copy.deepcopy(value)
                elif keys[-3:-1] == ["action", "levels"] and isinstance(spot.get(keys[-1]), dict) and isinstance(value, (int, float)):
                    spot[keys[-1]] = {light: value for light in spot[keys[-1]]}  # a period's shared level: every light
                else:
                    spot[keys[-1]] = copy.deepcopy(value)
                return True
            if any(walk(sub) for sub in (d.get("branches") or {}).values()):
                return True
        return False

    def marked(items) -> set[str]:
        out: set[str] = set()
        for r in items:
            if r.action is not None and r.action.by_time:
                out.add(r.id)
            for sub in r.branches.values():
                out |= marked(sub)
        return out

    def restore(items, ids: set[str]):
        return tuple(replace(r, action=replace(r.action, by_time=True) if r.id in ids and r.action is not None else r.action,
                             branches={k: restore(v, ids) for k, v in r.branches.items()}) for r in items)

    by_time = marked(rows)
    dicts = [row_to_dict(r) for r in rows]
    if not walk(dicts):
        raise KeyError(f"There is no step {row_id}")
    return own_rows(restore(tuple(row_from_dict(d) for d in dicts), by_time))


def read_back(recipe, rows, house: HouseSettings | None = None) -> tuple[dict, list[str]]:
    """A recipe's form read back from rows that were once built from it, and the settings that couldn't be.

    The form is the defaults, and for every value a row still holds at a place the recipe fills from a
    setting, that value; a house-linked setting whose row holds what the house says stays "Same as
    Settings" (`None`). Lights by time of day are read from the steps that switch them on: a period's
    lights, each one's level (a level that is the house's for the period is left out, as it was). The
    second part names the settings still empty because the steps no longer say them (a light step that
    was removed, say): the page asks for them before it saves."""
    from ..model import row_to_dict
    from .compile import blanks, house_value

    form = {f.key: copy.deepcopy(f.default) for f in recipe.fields}
    if recipe.file is None:
        return form, []
    held: dict[str, dict] = {}

    def walk(items) -> None:
        for r in items:
            held[r.id] = row_to_dict(r)
            for sub in r.branches.values():
                walk(sub)

    walk(rows)
    linked = {f.key: f.house_key for f in recipe.fields if f.house_key}
    for rid, paths in blanks(recipe.file).items():
        row = held.get(rid)
        for path, key in paths.items():
            spot: Any = row
            try:
                for k in (_JSON.get(p, p) for p in path.split("/") if p):
                    spot = spot[int(k)] if isinstance(spot, list) else spot[k]
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            if row is not None and spot is not None and key in form and not isinstance(form[key], dict):
                form[key] = copy.deepcopy(spot)
                if key in linked and house is not None:
                    try:
                        if house_value(house, linked[key]) == spot:
                            form[key] = None
                    except (KeyError, TypeError):
                        pass
    missing: list[str] = []
    for i in recipe.file.inputs:
        if i.kind != "lights by time of day":
            continue
        lights = _lights_back(_lit_by(recipe.file.steps, i.key), held, house)
        if lights is not None:
            form[i.key] = lights
        elif not i.optional:
            missing.append(i.key)
    return form, missing


def _lit_by(steps, key: str) -> list[str]:
    """The ids of the recipe's steps that switch on the lights of input `key`."""
    out: list[str] = []
    for step in steps:
        then = step.get("then")
        if isinstance(then, dict) and then.get("light_on") in (f"${key}", f"${key}|stored"):
            out.append(step["id"])
        for sub in (step.get("branches") or {}).values():
            out += _lit_by(sub, key)
    return out


def _lights_back(ids: list[str], held: Mapping[str, dict], house: HouseSettings | None) -> dict | None:
    """The lights-by-time-of-day value the first of these steps says (its lights and the level each has
    per period), or None when none of them is there, or it names no light."""
    action = next((held[i].get("action") for i in ids if i in held and held[i].get("action")), None)
    if not action:
        return None
    by_period: dict[str, dict[str, Any]] = {}
    if isinstance(action.get("levels"), dict):
        by_period = {p: dict(lv) for p, lv in action["levels"].items() if isinstance(lv, dict)}
    elif isinstance(action.get("brightness"), dict):  # 0.2's shape: the lights, a level per period
        by_period = {p: {t: pct for t in action.get("targets") or ()} for p, pct in action["brightness"].items()}
    out: dict[str, Any] = {}
    for p in ("day", "evening", "night"):
        regular, dimmable, levels = [], [], {}
        for light, pct in (by_period.get(p) or {}).items():
            if pct is None:
                regular.append(light)
                continue
            dimmable.append(light)
            if house is None or house.brightness.get(p) != pct:
                levels[light] = pct
        out[p] = {"regular": regular, "dimmable": dimmable, **({"levels": levels} if levels else {})}
    return out if any(p["regular"] or p["dimmable"] for p in out.values()) else None
