"""The row model: automations as WHEN / IF / THEN / block rows. Pure module.

JSON as stored uses the keys `from` and `is`; in code they are `from_` and `is_`.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields, replace
from typing import Any

SCHEMA = 1
ROW_KINDS = ("when", "if", "then", "block", "makes")  # makes: a helper a block fills (Task 10)
TRIGGER_KINDS = ("state", "rise", "level", "button", "time", "ha_start", "cover_asked")
CONDITION_KINDS = ("period", "state", "numeric", "trigger")
ACTION_KINDS = ("light_on", "light_off", "toggle", "turn_on", "turn_off", "select", "notify",
                "addon_restart", "gentle", "service", "step")  # step: a wall switch's next brightness step
# Action targets that are not entity ids (notify service names, add-on slugs).
_NOT_ENTITIES = ("notify", "addon_restart")
_JSON_NAMES = {"from_": "from", "is_": "is"}
_PERIODS = ("day", "evening", "night")
_CLOCK = re.compile(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?")


@dataclass(frozen=True)
class Trigger:
    kind: str
    entity: str | None = None
    to: Any = None
    from_: Any = None
    for_s: float | None = None
    by: Any = None
    within_s: float | None = None
    above: float | None = None
    device_id: str | None = None
    topic: str | None = None      # a button's action topic, for a switch whose device isn't known
    button: str | None = None
    click: str | None = None
    at: str | None = None
    by_hand: bool | None = None
    wait_min: float | None = None
    within_m: float | None = None  # a `state` trigger counts only within this distance (None or 0: any) …
    distance: str | None = None    # … as this distance sensor reads it (no value: it counts)


@dataclass(frozen=True)
class Condition:
    kind: str
    periods: tuple[str, ...] = ()
    entity: str | None = None
    is_: Any = None
    above: float | None = None
    below: float | None = None
    triggers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Action:
    kind: str
    targets: tuple[str, ...] = ()
    brightness: Mapping[str, int] | int | None = None
    after_s: float | None = None
    for_s: float | None = None
    keep_on_while: str | None = None
    params: Mapping[str, Any] = field(default_factory=dict)
    # lights by time of day, a level per light: {period: {light: pct | None}} (None: on, no level).
    # The engine sends one command per distinct level in the period; a period not here sends nothing.
    levels: Mapping[str, Mapping[str, int | None]] = field(default_factory=dict)
    # Set only by the recipe compiler for a lights-by-time-of-day value: a period that value doesn't list
    # sends nothing. Every other row keeps 0.2's rule (no level for the period: on, no brightness).
    # Never stored, never compared.
    by_time: bool = field(default=False, compare=False)


@dataclass(frozen=True)
class Row:
    id: str
    kind: str
    triggers: tuple[Trigger, ...] = ()
    condition: Condition | None = None
    action: Action | None = None
    block: str | None = None
    settings: Mapping[str, Any] = field(default_factory=dict)
    branches: Mapping[str, tuple[Row, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class Replaced:
    kind: str  # "automation" | "gentle_cover"
    id: str    # entity id | config entry id
    name: str


@dataclass(frozen=True)
class RecipeLink:
    id: str
    version: int
    form: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Automation:
    id: str
    name: str
    area_id: str | None = None
    enabled: bool = False
    paused_reason: str | None = None
    recipe: RecipeLink | None = None
    made_from: str | None = None
    # The recipe form (and its version) as it was when the automation took its own steps: what
    # "Follow <recipe> again" puts back. Set only with `made_from`; automations made own before 0.3.3 have none.
    made_from_form: Mapping[str, Any] | None = None
    made_from_version: int | None = None
    replaces: tuple[Replaced, ...] = ()
    overrides: Mapping[str, Any] = field(default_factory=dict)
    rows: tuple[Row, ...] = ()
    schema: int = SCHEMA


# --- JSON ------------------------------------------------------------------

def _flat_from(cls, d: Mapping, tuples: tuple[str, ...] = ()):
    kw = {}
    for f in fields(cls):
        key = _JSON_NAMES.get(f.name, f.name)
        if key in d and d[key] is not None:
            v = d[key]
            kw[f.name] = tuple(v) if f.name in tuples else v
    return cls(**kw)


def _flat_to(obj) -> dict:
    """Only the fields that are set; empty tuples and maps are left out."""
    out = {}
    for f in fields(obj):
        v = getattr(obj, f.name)
        if v is None or (isinstance(v, (tuple, Mapping)) and not v):
            continue
        if f.name == "kind":
            out["kind"] = v
            continue
        if f.name == "by_time":
            continue
        out[_JSON_NAMES.get(f.name, f.name)] = list(v) if isinstance(v, tuple) else _copy(v)
    return out


def _copy(v):
    return dict(v) if isinstance(v, Mapping) else v


def row_from_dict(d: Mapping) -> Row:
    return Row(
        id=d["id"],
        kind=d["kind"],
        triggers=tuple(_flat_from(Trigger, t) for t in d.get("triggers") or ()),
        condition=_flat_from(Condition, d["condition"], ("periods", "triggers")) if d.get("condition") else None,
        action=_flat_from(Action, d["action"], ("targets",)) if d.get("action") else None,
        block=d.get("block"),
        settings=dict(d.get("settings") or {}),
        branches={k: tuple(row_from_dict(r) for r in v) for k, v in (d.get("branches") or {}).items()},
    )


def row_to_dict(r: Row) -> dict:
    out: dict[str, Any] = {"id": r.id, "kind": r.kind}
    if r.triggers:
        out["triggers"] = [_flat_to(t) for t in r.triggers]
    if r.condition is not None:
        out["condition"] = _flat_to(r.condition)
    if r.action is not None:
        out["action"] = _flat_to(r.action)
    if r.block is not None:
        out["block"] = r.block
    if r.settings:
        out["settings"] = dict(r.settings)
    if r.branches:
        out["branches"] = {k: [row_to_dict(x) for x in v] for k, v in r.branches.items()}
    return out


def own_rows(rows) -> tuple[Row, ...]:
    """Rows that become an automation's own: a recipe-built light action marked `by_time` (a brightness
    per period; a period not listed sends nothing) is written as its `levels`, which is stored and
    means the same, so the rule survives the store (the marker itself is never stored)."""
    out = []
    for r in rows:
        a = r.action
        if a is not None and a.by_time and isinstance(a.brightness, Mapping) and a.kind == "light_on":
            a = replace(a, brightness=None, by_time=False,
                        levels={p: {t: pct for t in a.targets} for p, pct in a.brightness.items()})
        out.append(replace(r, action=a, branches={k: own_rows(v) for k, v in r.branches.items()}))
    return tuple(out)


def own_rows_like(rows, built) -> tuple[Row, ...]:
    """Rows sent back from the page for an automation that followed a recipe, as its own: a light
    action the recipe built `by_time` (a period not listed sends nothing) keeps that rule, written
    as its `levels` (the marker is never stored, so the page's copy has lost it)."""
    marked: set[str] = set()

    def mark(items) -> None:
        for r in items:
            if r.action is not None and r.action.by_time:
                marked.add(r.id)
            for sub in r.branches.values():
                mark(sub)

    def restore(items) -> tuple[Row, ...]:
        return tuple(replace(r, action=replace(r.action, by_time=True) if r.id in marked and r.action is not None else r.action,
                             branches={k: restore(v) for k, v in r.branches.items()}) for r in items)

    mark(built)
    return own_rows(restore(tuple(rows)))


def automation_from_dict(d: Mapping) -> Automation:
    recipe = d.get("recipe")
    return Automation(
        id=d["id"],
        name=d["name"],
        area_id=d.get("area_id"),
        enabled=bool(d.get("enabled", False)),
        paused_reason=d.get("paused_reason"),
        recipe=RecipeLink(recipe["id"], int(recipe["version"]), dict(recipe.get("form") or {})) if recipe else None,
        made_from=d.get("made_from"),
        made_from_form=dict(d["made_from_form"]) if d.get("made_from_form") is not None else None,
        made_from_version=int(d["made_from_version"]) if d.get("made_from_version") is not None else None,
        replaces=tuple(Replaced(x["kind"], x["id"], x["name"]) for x in d.get("replaces") or ()),
        overrides=dict(d.get("overrides") or {}),
        rows=tuple(row_from_dict(r) for r in d.get("rows") or ()),
        schema=int(d.get("schema", SCHEMA)),
    )


def automation_to_dict(a: Automation) -> dict:
    """The stored JSON. `rows` is written only when the automation has no recipe:
    a recipe-linked automation is rebuilt from its form at every load."""
    out: dict[str, Any] = {
        "id": a.id,
        "name": a.name,
        "area_id": a.area_id,
        "enabled": a.enabled,
        "paused_reason": a.paused_reason,
        "recipe": {"id": a.recipe.id, "version": a.recipe.version, "form": dict(a.recipe.form)} if a.recipe else None,
        "made_from": a.made_from,
        "replaces": [{"kind": x.kind, "id": x.id, "name": x.name} for x in a.replaces],
        "overrides": dict(a.overrides),
        "schema": a.schema,
    }
    if a.made_from_form is not None:
        out["made_from_form"] = dict(a.made_from_form)
        if a.made_from_version is not None:
            out["made_from_version"] = a.made_from_version
    if a.recipe is None:
        out["rows"] = [row_to_dict(r) for r in a.rows]
    return out


# --- Lanes -----------------------------------------------------------------

def lanes(rows) -> list[tuple[Row, tuple[Row, ...]]]:
    """Each WHEN row opens a lane: the rows after it, up to the next WHEN.
    Rows before the first WHEN belong to no lane."""
    out: list[tuple[Row, list[Row]]] = []
    for r in rows:
        if r.kind == "when":
            out.append((r, []))
        elif out:
            out[-1][1].append(r)
    return [(w, tuple(rest)) for w, rest in out]


# --- Validation ------------------------------------------------------------

@dataclass(frozen=True)
class RowProblem:
    row_id: str
    text: str
    # About what the step itself says (a limit with no sensor, a trigger with none), not about where it
    # stands or what exists: a step stored that way keeps loading and keeps being listed, and the page
    # refuses it again only when the step is changed.
    local: bool = False


@dataclass(frozen=True)
class Known:
    entities: frozenset[str] = frozenset()
    blocks: Mapping[str, tuple[str, ...]] = field(default_factory=dict)  # block kind -> outcomes
    # Whether an entity can "see someone" (a motion, occupancy or presence sensor): a trigger with a
    # distance limit asks it. None: not asked (what the entities are isn't known).
    can_see: Callable[[str], bool] | None = None
    # A state trigger has to name its sensor. Asked of steps being saved: a recipe's built rows may stand
    # without one until its form is filled in (and say so in their own words).
    needs_sensor: bool = False


def _words(name: str) -> str:
    return name.replace("_", " ")


def _either(items) -> str:
    items = [_words(x) for x in items]
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " or " + items[-1]


def _gone(entity: str) -> str:
    return f"{entity} is not in Home Assistant any more."


def _row_entities(r: Row) -> list:
    out = [x for t in r.triggers for x in (t.entity, t.distance) if x]
    if r.condition is not None and r.condition.entity:
        out.append(r.condition.entity)
    if r.action is not None:
        if r.action.kind not in _NOT_ENTITIES:
            out.extend(r.action.targets)
        if r.action.keep_on_while is not None:
            out.append(r.action.keep_on_while)
    return out


def _times(r: Row) -> list[Any]:
    out = [x for t in r.triggers for x in (t.for_s, t.within_s, t.wait_min) if x is not None]
    if r.action is not None:
        out += [x for x in (r.action.after_s, r.action.for_s) if x is not None]
    return out


def _levels(r: Row) -> list[Any]:
    out = [x for t in r.triggers for x in (t.above, t.within_m) if x is not None]
    if r.condition is not None:
        out += [x for x in (r.condition.above, r.condition.below) if x is not None]
    if r.action is not None and r.action.brightness is not None:
        b = r.action.brightness
        out += list(b.values()) if isinstance(b, Mapping) else [b]
    if r.action is not None and r.action.levels:
        out += [x for lv in r.action.levels.values() for x in lv.values() if x is not None]
    return out


def _number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _check_row(r: Row, known: Known, problems: list[RowProblem]) -> None:
    for entity in _row_entities(r):
        if entity is not None and (not isinstance(entity, str) or "." not in entity):
            shown = f"[{', '.join(f'‘{x}’' for x in entity)}]" if isinstance(entity, (list, tuple)) else entity
            problems.append(RowProblem(r.id, f"Pick an entity: {shown} is not one."))
        elif entity not in known.entities:
            problems.append(RowProblem(r.id, _gone(entity)))
    times = _times(r)
    if not all(_number(x) for x in times):
        problems.append(RowProblem(r.id, "A time has to be a number."))
    elif any(x < 0 for x in times):
        problems.append(RowProblem(r.id, "A time can't be less than zero."))
    if not all(_number(x) for x in _levels(r)):
        problems.append(RowProblem(r.id, "A level has to be a number."))
    if r.kind not in ROW_KINDS:
        problems.append(RowProblem(r.id, f"“{r.kind}” is not a kind of step."))
    for t in r.triggers:
        if t.kind not in TRIGGER_KINDS:
            problems.append(RowProblem(r.id, f"There is no “{_words(str(t.kind))}” trigger."))
        elif t.kind == "time" and not (isinstance(t.at, str) and _CLOCK.fullmatch(t.at)):
            problems.append(RowProblem(r.id, "A time of day is written as 23:00."))
        if t.kind == "state" and not t.entity and known.needs_sensor:
            problems.append(RowProblem(r.id, "A trigger needs its sensor.", True))
        if t.kind == "state" and _number(t.within_m) and t.within_m > 0:
            if not t.distance:
                problems.append(RowProblem(r.id, f"“Within {t.within_m:g} m” needs a distance sensor, and none is picked. "
                                                 "Pick one, or take the distance limit away.", True))
            if isinstance(t.entity, str) and t.entity and known.can_see is not None and not known.can_see(t.entity):
                problems.append(RowProblem(r.id, f"{t.entity} is not a motion, occupancy or presence sensor, so it can’t see "
                                                 "someone. Pick one that is, or take the distance limit away.", True))
    if r.condition is not None:
        if r.condition.kind not in CONDITION_KINDS:
            problems.append(RowProblem(r.id, f"There is no “{_words(str(r.condition.kind))}” condition."))
        for p in r.condition.periods if r.condition.kind == "period" else ():
            if p not in _PERIODS:
                problems.append(RowProblem(r.id, f"There is no “{p}” time of day."))
    if r.action is not None and r.action.kind not in ACTION_KINDS:
        problems.append(RowProblem(r.id, f"There is no “{_words(r.action.kind)}” action."))
    if r.kind == "block":
        if r.block not in known.blocks:
            problems.append(RowProblem(r.id, f"There is no “{r.block}” block."))
        else:
            outcomes = known.blocks[r.block]
            for outcome in r.branches:
                if outcome not in outcomes:
                    problems.append(RowProblem(
                        r.id,
                        f"{_words(r.block).capitalize()} has no “{_words(outcome)}” — it gives {_either(outcomes)}.",
                    ))
    for outcome, sub in r.branches.items():
        for child in sub:
            if child.kind not in ("then", "if"):
                problems.append(RowProblem(child.id, f"Under “{_words(outcome)}” only IF and THEN rows can go."))
            else:
                _check_row(child, known, problems)


def _all_rows(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _all_rows(sub)


def _watching_block(r: Row) -> bool:
    """A block row that watches something can come first: an automation may only make a helper. So
    can a block that starts things itself (`starts_itself`: the appliance cycle), even before its
    sensors are picked — an empty form then asks for them, not for a WHEN."""
    if r.kind != "block":
        return False
    from . import blocks  # the blocks import this module: looked up at call time

    block = blocks.REGISTRY.get(r.block or "")
    try:
        return block is not None and (bool(getattr(block, "starts_itself", False)) or bool(block.watches(r.settings)))
    except Exception:  # noqa: BLE001 - a block that can't say is not watching
        return False


def validate_rows(rows: tuple[Row, ...], known: Known) -> list[RowProblem]:
    """Problems with an automation's rows, in plain words, in row order. Callers pass
    `recipes.rows_of(a, house)` so recipe-linked automations are checked on their built rows."""
    problems: list[RowProblem] = []
    if not rows or (rows[0].kind != "when" and not _watching_block(rows[0])):
        problems.append(RowProblem(rows[0].id if rows else "", "Start with WHEN: something has to happen first."))
    for r in rows:
        _check_row(r, known, problems)
    seen: set = set()
    for r in _all_rows(rows):  # block memory and timers are keyed by row id
        if r.id in seen:
            problems.append(RowProblem(r.id, f"Two steps have the id “{r.id}”."))
        seen.add(r.id)
    for when, lane in lanes(rows):
        if not any(r.kind in ("then", "block") for r in lane):
            problems.append(RowProblem(when.id, "Nothing happens after this WHEN."))
        # a lane's IF rows gate all its THEN rows: one below a THEN would read as if it didn't
        after_then = False
        for r in lane:
            if r.kind == "if" and after_then:
                problems.append(RowProblem(r.id, "Put IF above the THEN it should guard."))
            after_then = after_then or r.kind == "then"
    return problems
