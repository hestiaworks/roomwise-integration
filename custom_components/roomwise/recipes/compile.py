"""The compiler: a recipe file and a form in, 0.1's rows out. Pure module.

`$key` is the input's value: the form's, else (`None` or missing) the house's for a house-linked
input (`default: house.<key>[.<sub>]`), else the input's default. Numbers and lists go in whole.
`$automation_name` is the automation's name (None when it has none). `"$key|filter:arg"` passes
the value through a value filter (`filters.VALUE_FILTERS`; `own` may leave a `with:` key out).
`only_if: $key` (or a list: all of them; a list inside it: any of those) keeps a step, trigger or
branch item only while the value is filled (`kinds.filled`: not `None`, `""`, `False`, 0 or
empty). A trigger whose entity is a list becomes one trigger per entity. A state trigger's
`within:` (with its `distance:`) becomes its own `within_m` (and `distance`) while both are filled
(0 m: any distance) — it then counts only within that distance. `then: $action` takes an `action` input (`kinds.action_of`); the
row is left out while none is picked. The `buttons` step kind is code (`kinds_buttons.expand`) and reads the form as
it is stored: a house-linked `None` stays `None` there (the coordinator resolves it per light).
A block step's outcome words (`words.outcomes`, per period of `words_for:`) go into its settings:
Direction's as 0.1's `did`/`say`, any other block's as `settings["words"][outcome][period]`.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from dataclasses import fields, replace
from typing import Any

from ..house import EngineSettings, HouseSettings
from ..model import ACTION_KINDS, Action, Condition, Row, Trigger, row_to_dict
from . import Field, RecipeDef
from .expand import Linked, Lit, block_makes
from .expand import expand as expand_blocks
from .fileformat import CONDITION_KINDS, PERIODS, RESERVED, TRIGGER_KINDS, RecipeFile, file_blocks, house_key
from .filters import OMIT, VALUE_FILTERS
from .kinds import ENGINE_KEYS, KINDS, action_of, filled, resolve_notify  # noqa: F401 - `filled` is read from here too
from .kinds_buttons import expand

_TRIGGER_NAMES = {"from": "from_", "for": "for_s"}
_ACTION_NAMES = {"after": "after_s", "for": "for_s"}
_ACTION_FIELDS = ("brightness", "after_s", "for_s", "keep_on_while")


def _ref(v: Any) -> tuple[str, list[tuple[str, str]]] | None:
    """"$lights|stored" → ("lights", [("stored", "")]); anything else → None."""
    if not (isinstance(v, str) and v.startswith("$")):
        return None
    key, *filters = v[1:].split("|")
    if not key.isidentifier():
        return None
    return key, [(f.partition(":")[0], f.partition(":")[2]) for f in filters]


def _key(v: Any) -> str | None:
    """"$lights" (or "$lights|stored") → "lights"; anything else → None."""
    ref = _ref(v)
    return ref[0] if ref else None


def house_value(house: HouseSettings, key: str) -> Any:
    """A house setting by "brightness.evening" / "off_after_s", in its stored (JSON) shape."""
    name, _, sub = key.partition(".")
    v = house.to_dict()[name]
    return v[sub] if sub else v


class Values:
    """How a recipe's `$key`s read for one form (`template`: they stay `"$key"`)."""

    def __init__(self, r: RecipeFile, form: Mapping, house: HouseSettings, template: bool = False,
                 name: str = "", engine: EngineSettings | None = None):
        self.inputs = {i.key: i for i in r.inputs}
        self.form = form
        self.house = house
        self.engine = engine or EngineSettings()
        self.template = template
        self.name = name or None

    def get(self, key: str) -> Any:
        if self.template:
            return f"${key}"
        if key in RESERVED and key not in self.inputs:
            return self.name
        v = self.form.get(key)
        if v is not None:
            return copy.deepcopy(v)
        inp = self.inputs.get(key)
        if inp is None:
            return None
        hk = house_key(inp.default)
        return self.linked(hk) if hk else copy.deepcopy(inp.default)

    def linked(self, hk: str) -> Any:
        """A house-linked value: the house setting (`default: house.notify_targets`: Settings ›
        Roomwise's targets)."""
        if hk in ENGINE_KEYS:
            return list(resolve_notify(None, self.engine))
        return house_value(self.house, hk)

    def raw(self, key: str) -> Any:
        """The form's value as stored: house-linked `None` stays `None`."""
        if self.template:
            return f"${key}"
        if key in self.form:
            return self.form[key]
        inp = self.inputs.get(key)
        return None if inp is None or house_key(inp.default) else copy.deepcopy(inp.default)

    def sub(self, value: Any, raw: bool = False) -> Any:
        if isinstance(value, Linked):  # a block input left out of `with:`: its house default
            return self.linked(value.key) if not (self.template and value.key in ENGINE_KEYS) else []
        if isinstance(value, Lit):  # a value written into a block's `with:`, through the block's filters
            v = self.sub(value.value, raw)
            if self.template:
                return v
            for f in filter(None, value.filters.split("|")):
                name, _, arg = f.partition(":")
                v = VALUE_FILTERS[name](v, "", self, arg)
            return v
        if isinstance(value, Mapping):
            out = {k: self.sub(v, raw) for k, v in value.items()}
            return {k: v for k, v in out.items() if v is not OMIT}
        if isinstance(value, list):
            return [v for v in (self.sub(v, raw) for v in value) if v is not OMIT]
        ref = _ref(value)
        if ref is None:
            return value
        if self.template:
            return value
        key, filters = ref
        v = self.raw(key) if raw else self.get(key)
        for name, arg in filters:
            v = VALUE_FILTERS[name](v, key, self, arg)
        return v

    def keeps(self, only_if: Any) -> bool:
        """All of them filled; a list inside the list: any of those."""
        if only_if is None or self.template:
            return True

        def one(x: Any) -> bool:
            return any(filled(self.sub(y)) for y in x) if isinstance(x, list) else filled(self.sub(x))
        return all(one(x) for x in (only_if if isinstance(only_if, list) else [only_if]))


# --- Steps → rows --------------------------------------------------------------------------

def _first(spec: Mapping, kinds) -> str:
    return next(k for k in spec if k in kinds)


def _triggers(specs: list, vals: Values) -> tuple[Trigger, ...]:
    out: list[Trigger] = []
    for t in specs:
        head = _first(t, TRIGGER_KINDS)
        kind = TRIGGER_KINDS[head]
        if not vals.keeps(t.get("only_if")):
            continue
        kw: dict[str, Any] = {}
        if kind == "state" and "within" in t:
            # its own distance limit, while the limit (0: any distance) and its sensor are filled
            within = vals.sub(t["within"])
            near = vals.sub(t["distance"]) if "distance" in t else None
            if filled(within) and ("distance" not in t or filled(near)):
                kw["within_m"] = within
                if near is not None:
                    kw["distance"] = near
        for k, v in t.items():
            if k in ("only_if", "distance", head) or (k == "within" and kind == "state"):
                continue
            if k == "within":
                kw["within_s"] = vals.sub(v)
                continue
            kw[_TRIGGER_NAMES.get(k, k)] = vals.sub(v)
        what = vals.sub(t[head])
        if kind in ("state", "rise", "level"):
            for e in (what if isinstance(what, (list, tuple)) else [what]):
                out.append(Trigger(kind, entity=e, **kw))
            continue
        if kind == "button":
            kw["button"] = what
        elif kind == "time":
            kw["at"] = what
        out.append(Trigger(kind, **kw))
    return tuple(out)


def _condition(spec: Mapping, vals: Values) -> Condition:
    kind = _first(spec, CONDITION_KINDS)
    v = vals.sub(spec[kind])
    if kind == "period":
        return Condition("period", periods=tuple(v if isinstance(v, list) else [v]))
    if kind == "trigger":
        return Condition("trigger", triggers=tuple(v if isinstance(v, list) else [v]))
    return Condition(kind, entity=v, is_=vals.sub(spec.get("is")),
                     above=vals.sub(spec.get("above")), below=vals.sub(spec.get("below")))


def _light_levels(value: Any, house: HouseSettings) -> dict[str, dict[str, int | None]]:
    """Lights by time of day → {period: {light: pct | None}} for each period with lights: a dimmable
    light at its own level, else the house's for the period; a regular one `None` (on)."""
    out: dict[str, dict[str, int | None]] = {}
    for p in PERIODS:
        spec = value.get(p) if isinstance(value, Mapping) else None
        spec = spec if isinstance(spec, Mapping) else {}
        own = spec.get("levels") or {}
        lv: dict[str, int | None] = {}
        for e in spec.get("dimmable") or ():
            lv.setdefault(e, own[e] if own.get(e) is not None else house.brightness.get(p))
        for e in spec.get("regular") or ():
            lv.setdefault(e, None)
        if lv:
            out[p] = lv
    return out


def _by_time_of_day(kind: str, value: Any, house: HouseSettings) -> tuple[tuple[str, ...], dict]:
    """(targets, Action keywords) for `light_on`/`light_off` of a lights-by-time-of-day value.
    `light_off`: every light. `light_on`: 0.2's shape — the lights, a brightness per period — when
    every period with lights has the same lights, all dimmable, at one level; else every light and
    a level per light per period (`levels`)."""
    levels = _light_levels(value, house)
    every: list[str] = []
    for lv in levels.values():
        every += [e for e in lv if e not in every]
    if kind != "light_on":
        return tuple(every), {}
    sets = {frozenset(lv) for lv in levels.values()}
    one = [set(lv.values()) for lv in levels.values()]
    if len(sets) <= 1 and all(len(x) == 1 and None not in x for x in one):
        first = next(iter(levels.values()), {})
        return tuple(first), {"brightness": {p: next(iter(lv.values())) for p, lv in levels.items()}, "by_time": True}
    return tuple(every), {"levels": levels}


def _action(spec: Mapping | None, vals: Values) -> Action | None:
    if spec is None:
        return None
    kind = _first(spec, ACTION_KINDS)
    what = vals.sub(spec[kind])
    if kind in ("light_on", "light_off") and not vals.template and _is_by_time_of_day(spec[kind], vals):
        targets, by_period = _by_time_of_day(kind, what, vals.house)
        action = _action({k: v for k, v in spec.items() if k != kind} | {kind: True}, vals)
        return replace(action, targets=targets, **by_period)
    targets = tuple(what) if isinstance(what, (list, tuple)) else () if what is True else (what,)
    kw: dict[str, Any] = {}
    params: dict[str, Any] = {}
    for k, v in spec.items():
        if k == kind:
            continue
        name = _ACTION_NAMES.get(k, k)
        if name in _ACTION_FIELDS:
            kw[name] = vals.sub(v)
        else:
            params[k] = vals.sub(v)
    return Action(kind, targets, params=params, **kw)


def _is_by_time_of_day(ref: Any, vals: Values) -> bool:
    key = _key(ref)
    inp = vals.inputs.get(key) if key else None
    return inp is not None and inp.kind == "lights by time of day"


def _settings(step: Mapping, vals: Values) -> dict:
    out = dict(vals.sub(step.get("settings") or {}))
    if step.get("holds"):
        out["holds"] = True
    return out


class _Build:
    def __init__(self, r: RecipeFile, vals: Values, house: HouseSettings):
        self.r = r
        self.vals = vals
        self.house = house

    def steps(self, steps) -> list[Row]:
        out: list[Row] = []
        for step in steps:
            if self.vals.keeps(step.get("only_if")):
                out.extend(self.step(step))
        return out

    def step(self, step: Mapping) -> tuple[Row, ...]:
        sid = step["id"]
        if "when" in step:
            return (Row(sid, "when", triggers=_triggers(step["when"], self.vals), settings=_settings(step, self.vals)),)
        if "if" in step:
            return (Row(sid, "if", condition=_condition(step["if"], self.vals), settings=_settings(step, self.vals)),)
        if "then" in step:
            if isinstance(step["then"], str):  # an `action` input
                if self.vals.template:
                    return (Row(sid, "then", settings={**_settings(step, self.vals), "action": step["then"]}),)
                action = action_of(self.vals.sub(step["then"]))
                return (Row(sid, "then", action=action, settings=_settings(step, self.vals)),) if action else ()
            return (Row(sid, "then", action=_action(step["then"], self.vals), settings=_settings(step, self.vals)),)
        if "buttons" in step:
            if self.vals.template:
                return (Row(sid, "block", block="button", settings={"buttons": step["buttons"], **(step.get("with") or {})}),)
            form = {"buttons": self.vals.sub(step["buttons"], raw=True), **self.vals.sub(step.get("with") or {}, raw=True)}
            return expand(form)
        return (self.block(step),)

    def block(self, step: Mapping) -> Row:
        settings = {**_settings(step, self.vals), **self.vals.sub(step.get("with") or {})}
        if not self.vals.template:
            settings.update(self.outcome_settings(step))
        branches = {}
        for outcome, sub in (step.get("branches") or {}).items():
            rows = tuple(self.steps(sub))
            if rows:
                branches[outcome] = rows
        return Row(step["id"], "block", block=step["block"], settings=settings, branches=branches)

    def outcome_settings(self, step: Mapping) -> dict:
        from .words import outcome_words, uses_period  # words builds rows for its plain sentence

        said = outcome_words(self.r, self.vals.form, self.house, step)
        if not said:
            return {}
        if step["block"] != "direction":
            return {"words": said}
        templates = (self.r.words or {}).get("outcomes") or {}
        out: dict[str, dict] = {}
        for outcome, per_period in said.items():
            for key in ("did", "say"):
                template = (templates.get(outcome) or {}).get(key)
                if template is None:
                    continue
                if uses_period(template):
                    out.setdefault(key, {})[outcome] = {p: w[key] for p, w in per_period.items()}
                else:
                    out.setdefault(key, {})[outcome] = next(iter(per_period.values()))[key]
        return out


# --- makes: → MAKES rows ----------------------------------------------------------------------

MAKES_PREFIX = "makes."  # a MAKES row's id: "makes.<key>"
_HOLE = re.compile(r"\{([A-Za-z_]\w*)((?:\|[a-z_]+)*)\}")
_TEXT_FILTERS = {"slug": lambda v: re.sub(r"[^a-z0-9]+", "_", v.lower()).strip("_"), "lower": str.lower}
_MAKES_KEYS = ("device_class", "unit", "state_class")


def _fill(text: Any, vals: Values, keep: tuple[str, ...] = ()) -> Any:
    """"sensor.{name|slug}_count" with the values: `{name}` (and `{automation_name}`) is the
    automation's name unless an input has that key, and so is an input left empty (an id never
    reads "sensor._cycle"); `|slug` and `|lower` shape the text. Holes named in `keep` stay as
    written (`{zone}` of a helper made per tariff zone: `helper_specs` fills it)."""
    if not isinstance(text, str) or vals.template:
        return text

    def one(m: re.Match) -> str:
        key, filters = m.group(1), [f for f in m.group(2).split("|") if f]
        if key in keep and key not in vals.inputs:
            return m.group(0)
        v = vals.name if key in ("name", *RESERVED) and key not in vals.inputs else vals.get(key)
        if v is None or v == "":
            v = vals.name
        out = "" if v is None else str(v)
        for f in filters:
            out = _TEXT_FILTERS.get(f, lambda x: x)(out)
        return out
    return _HOLE.sub(one, text)


def makes_rows(r: RecipeFile, vals: Values) -> list[Row]:
    """One MAKES row per `makes:` key: the helper as it will be in Home Assistant. `optional:` is
    `true`/`false`, or `$key` (an on/off input: the helper is made only while it is on). The
    blocks' `makes:` join the recipe's under their own keys (`expand.block_makes`); the recipe's
    own entry of the same key wins, and of one key two steps give, the first."""
    merged = dict(r.makes or {})
    for key, spec in block_makes(r.steps, file_blocks())[0].items():
        merged.setdefault(key, spec)
    out: list[Row] = []
    for key, spec in merged.items():
        if not isinstance(spec, Mapping):
            continue
        optional = spec.get("optional", False)
        if _key(optional) is not None:
            enabled = True if vals.template else filled(vals.sub(optional))
            optional = True
        else:
            optional, enabled = bool(optional), True
        keep = (str(spec["each"]),) if spec.get("each") else ()
        settings: dict[str, Any] = {
            "key": str(key), "block": spec.get("block"), "value": spec.get("value", key),
            "domain": spec.get("domain", "sensor"), "name": _fill(spec.get("name", key), vals, keep),
            "id": _fill(spec.get("id"), vals, keep), "optional": optional, "enabled": enabled,
        }
        if keep:
            settings["each"] = keep[0]
        settings.update({k: spec[k] for k in _MAKES_KEYS if spec.get(k) is not None})
        if spec.get("options"):
            settings["options"] = [str(o) for o in spec["options"]]
        out.append(Row(f"{MAKES_PREFIX}{key}", "makes", settings=settings))
    return out


def _with_makes(rows: list[Row], made: list[Row]) -> tuple[Row, ...]:
    """Each MAKES row right under the block row that fills it (at the end when it names none)."""
    out = list(rows)
    for m in made:
        at = next((i for i, x in enumerate(out) if x.kind == "block" and x.id == m.settings.get("block")), None)
        if at is None:
            out.append(m)
            continue
        while at + 1 < len(out) and out[at + 1].kind == "makes":
            at += 1
        out.insert(at + 1, m)
    return tuple(out)


def build_rows(r: RecipeFile, form: Mapping, house: HouseSettings, name: str = "",
               engine: EngineSettings | None = None) -> tuple[Row, ...]:
    """The rows an automation made from this recipe runs, for its form (`engine`: the engine
    settings a `house.notify_targets` default reads)."""
    vals = Values(r, form, house, name=name, engine=engine)
    return _with_makes(_Build(r, vals, house).steps(expand_blocks(r.steps, file_blocks())), makes_rows(r, vals))


def template_rows(r: RecipeFile) -> tuple[Row, ...]:
    """The rows with every blank left as `"$key"` and nothing left out (the recipe's Steps tab)."""
    vals = Values(r, {}, HouseSettings(), template=True)
    return _with_makes(_Build(r, vals, HouseSettings()).steps(expand_blocks(r.steps, file_blocks())), makes_rows(r, vals))


def _all_rows(rows):
    for row in rows:
        yield row
        for sub in row.branches.values():
            yield from _all_rows(sub)


def _blanks_in(value: Any, path: str, out: dict[str, str]) -> None:
    if isinstance(value, Mapping):
        for k, v in value.items():
            _blanks_in(v, f"{path}/{k}" if path else str(k), out)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            key = _key(v)
            if key is not None:
                out[path] = key  # a list's blank is the list (targets, periods)
            else:
                _blanks_in(v, f"{path}/{i}", out)
    elif (key := _key(value)) is not None:
        out[path] = key


def blanks(r: RecipeFile) -> dict[str, dict[str, str]]:
    """Row id → {edit path (as `Part.edit["path"]`): the input that fills it}."""
    out: dict[str, dict[str, str]] = {}
    for row in _all_rows(template_rows(r)):
        d = row_to_dict(row)
        d.pop("branches", None)
        for k in ("id", "kind", "block"):
            d.pop(k, None)
        found: dict[str, str] = {}
        for t in d.get("triggers") or ():  # the stored JSON says `from`; rows say `from_`
            if "from" in t:
                t["from_"] = t.pop("from")
        if d.get("condition") and "is" in d["condition"]:
            d["condition"]["is_"] = d["condition"].pop("is")
        _blanks_in(d, "", found)
        out[row.id] = found
    return out


def fields_of(r: RecipeFile) -> tuple[Field, ...]:
    """0.1's fields: a house-linked input's default is `None` with its `house_key`."""
    out = []
    for i in r.inputs:
        hk = house_key(i.default)
        out.append(Field(i.key, KINDS[i.kind].field_kind, None if hk else copy.deepcopy(i.default),
                         house_key=hk, least=i.least or 0))
    return tuple(out)


def to_def(r: RecipeFile) -> RecipeDef:
    """The recipe as 0.1's `RecipeDef`, so the engine, view and page see no difference."""
    from . import words

    return RecipeDef(
        r.id, r.name, r.version, fields_of(r),
        build=lambda form, house, name="", engine=None: build_rows(r, form, house, name, engine),
        describe=lambda form, names: words.does(r, form, names),
        line=lambda form, names: words.line(r, form, names),
        tile=lambda: words.tile(r),
        file=r,
    )


# --- Rows → steps (a new recipe from an automation's own steps) ------------------------------

_HEADS = {"rise": "rise", "level": "level", "button": "button", "time": "time", "ha_start": "ha_start",
          "cover_asked": "cover_asked"}
_TRIGGER_KEYS_BACK = {"from_": "from", "for_s": "for", "within_m": "within"}  # `distance` as it is
_ACTION_KEYS_BACK = {"after_s": "after", "for_s": "for"}


def _plain(v: Any) -> Any:
    if isinstance(v, Mapping):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return v


def _trigger_step(t: Trigger) -> dict:
    if t.kind == "state":
        head = "sensor" if str(t.entity or "").startswith(("binary_sensor.", "sensor.")) else "entity"
        out: dict[str, Any] = {head: t.entity}
    else:
        value = {"button": t.button, "time": t.at}.get(t.kind, t.entity if t.kind in ("rise", "level") else True)
        out = {_HEADS[t.kind]: value}
    for f in fields(t):
        if f.name in ("kind", "entity", "button", "at"):
            continue
        v = getattr(t, f.name)
        if v is not None:
            out[_TRIGGER_KEYS_BACK.get(f.name, f.name)] = _plain(v)
    return out


def _condition_step(c: Condition) -> dict:
    if c.kind == "period":
        return {"period": list(c.periods)}
    if c.kind == "trigger":
        return {"trigger": list(c.triggers)}
    out: dict[str, Any] = {c.kind: c.entity}
    for k, v in (("is", c.is_), ("above", c.above), ("below", c.below)):
        if v is not None:
            out[k] = _plain(v)
    return out


def _action_step(a: Action) -> dict:
    out: dict[str, Any] = {a.kind: list(a.targets) if a.targets else True}
    for name in _ACTION_FIELDS:
        v = getattr(a, name)
        if v is not None:
            out[_ACTION_KEYS_BACK.get(name, name)] = _plain(v)
    out.update(_plain(a.params))
    return out


def _with_holds(step: dict, settings: Mapping, *, allow: tuple[str, ...] = ("settings",)) -> dict:
    rest = {k: _plain(v) for k, v in settings.items() if k != "holds"}
    if settings.get("holds"):
        step["holds"] = True
    if rest and "settings" in allow:
        step["settings"] = rest
    return step


def steps_of(rows) -> list[dict]:
    """The rows as recipe steps with every value written in (no inputs): building them again
    gives the same rows."""
    out: list[dict] = []
    for r in rows:
        if r.kind == "makes":
            continue  # `makes_of` gives them back as the file's `makes:`
        if r.kind == "when":
            out.append(_with_holds({"id": r.id, "when": [_trigger_step(t) for t in r.triggers]}, r.settings))
        elif r.kind == "if":
            out.append({"id": r.id, "if": _condition_step(r.condition)} if r.condition is not None else {"id": r.id})
        elif r.kind == "then":
            then = _action_step(r.action) if r.action is not None else None
            out.append(_with_holds({"id": r.id, "then": then}, r.settings))
        else:
            step: dict[str, Any] = {"id": r.id, "block": r.block}
            if r.settings:
                step["with"] = _plain(dict(r.settings))
            if r.branches:
                step["branches"] = {o: steps_of(sub) for o, sub in r.branches.items()}
            out.append(step)
    return out


def makes_of(rows) -> dict[str, dict]:
    """The MAKES rows as a file's `makes:` (with every value written in). An optional helper switched
    off is left out: written in, its `$key` would be gone and it would be made."""
    out: dict[str, dict] = {}
    for r in rows:
        if r.kind != "makes" or r.settings.get("enabled") is False:
            continue
        s = dict(r.settings)
        spec = {k: s[k] for k in ("block", "value", "domain", "name", "id") if s.get(k) is not None}
        if s.get("optional"):
            spec["optional"] = True
        spec.update({k: s[k] for k in (*_MAKES_KEYS, "options", "each") if s.get(k)})
        out[s.get("key") or r.id.removeprefix(MAKES_PREFIX)] = spec
    return out
