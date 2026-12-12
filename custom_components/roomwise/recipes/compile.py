"""The compiler: a recipe file and a form in, 0.1's rows out. Pure module.

`$key` is the input's value: the form's, else (`None` or missing) the house's for a house-linked
input (`default: house.<key>[.<sub>]`), else the input's default. Numbers and lists go in whole.
`only_if: $key` (or a list: all of them) keeps a step, trigger or branch item only while the
value is filled (not `None`, `""`, `False` or empty). A trigger whose entity is a list becomes one
trigger per entity. The `buttons` step kind is code (`kinds_buttons.expand`) and reads the form as
it is stored: a house-linked `None` stays `None` there (the coordinator resolves it per light).
A block step's outcome words (`words.outcomes`, per period of `words_for:`) go into its settings:
Direction's as 0.1's `did`/`say`, any other block's as `settings["words"][outcome][period]`.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from ..house import HouseSettings
from ..model import ACTION_KINDS, Action, Condition, Row, Trigger, row_to_dict
from . import Field, RecipeDef
from .fileformat import CONDITION_KINDS, TRIGGER_KINDS, RecipeFile, house_key
from .kinds import KINDS
from .kinds_buttons import expand

_TRIGGER_NAMES = {"from": "from_", "for": "for_s"}
_ACTION_NAMES = {"after": "after_s", "for": "for_s"}
_ACTION_FIELDS = ("brightness", "after_s", "for_s", "keep_on_while")


def filled(v: Any) -> bool:
    return not (v is None or v is False or v == "" or (isinstance(v, (list, tuple, Mapping)) and not v))


def _key(v: Any) -> str | None:
    """"$lights" → "lights"; anything else → None."""
    if isinstance(v, str) and v.startswith("$") and v[1:].isidentifier():
        return v[1:]
    return None


def house_value(house: HouseSettings, key: str) -> Any:
    """A house setting by "brightness.evening" / "off_after_s", in its stored (JSON) shape."""
    name, _, sub = key.partition(".")
    v = house.to_dict()[name]
    return v[sub] if sub else v


class Values:
    """How a recipe's `$key`s read for one form (`template`: they stay `"$key"`)."""

    def __init__(self, r: RecipeFile, form: Mapping, house: HouseSettings, template: bool = False):
        self.inputs = {i.key: i for i in r.inputs}
        self.form = form
        self.house = house
        self.template = template

    def get(self, key: str) -> Any:
        if self.template:
            return f"${key}"
        v = self.form.get(key)
        if v is not None:
            return v
        inp = self.inputs.get(key)
        if inp is None:
            return None
        hk = house_key(inp.default)
        return house_value(self.house, hk) if hk else copy.deepcopy(inp.default)

    def raw(self, key: str) -> Any:
        """The form's value as stored: house-linked `None` stays `None`."""
        if self.template:
            return f"${key}"
        if key in self.form:
            return self.form[key]
        inp = self.inputs.get(key)
        return None if inp is None or house_key(inp.default) else copy.deepcopy(inp.default)

    def sub(self, value: Any, raw: bool = False) -> Any:
        if isinstance(value, Mapping):
            return {k: self.sub(v, raw) for k, v in value.items()}
        if isinstance(value, list):
            return [self.sub(v, raw) for v in value]
        key = _key(value)
        if key is not None:
            return self.raw(key) if raw else self.get(key)
        return value

    def keeps(self, only_if: Any) -> bool:
        if only_if is None or self.template:
            return True
        return all(filled(self.sub(x)) for x in (only_if if isinstance(only_if, list) else [only_if]))


# --- Steps → rows --------------------------------------------------------------------------

def _first(spec: Mapping, kinds) -> str:
    return next(k for k in spec if k in kinds)


def _triggers(specs: list, vals: Values, settings: dict) -> tuple[Trigger, ...]:
    out: list[Trigger] = []
    for t in specs:
        if not vals.keeps(t.get("only_if")):
            continue
        head = _first(t, TRIGGER_KINDS)
        kind = TRIGGER_KINDS[head]
        kw: dict[str, Any] = {}
        for k, v in t.items():
            if k in ("only_if", "distance", head):
                continue
            if k == "within":
                if kind == "state":
                    within = vals.sub(v)
                    near = vals.sub(t["distance"]) if "distance" in t else True
                    if filled(within) and filled(near):
                        settings.setdefault("within_m", within)
                    continue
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


def _action(spec: Mapping | None, vals: Values) -> Action | None:
    if spec is None:
        return None
    kind = _first(spec, ACTION_KINDS)
    what = vals.sub(spec[kind])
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
            settings = _settings(step, self.vals)
            triggers = _triggers(step["when"], self.vals, settings)
            return (Row(sid, "when", triggers=triggers, settings=settings),)
        if "if" in step:
            return (Row(sid, "if", condition=_condition(step["if"], self.vals), settings=_settings(step, self.vals)),)
        if "then" in step:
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


def build_rows(r: RecipeFile, form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    """The rows an automation made from this recipe runs, for its form."""
    return tuple(_Build(r, Values(r, form, house), house).steps(r.steps))


def template_rows(r: RecipeFile) -> tuple[Row, ...]:
    """The rows with every blank left as `"$key"` and nothing left out (the recipe's Steps tab)."""
    return tuple(_Build(r, Values(r, {}, HouseSettings(), template=True), HouseSettings()).steps(r.steps))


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
        build=lambda form, house, name="": build_rows(r, form, house, name),
        describe=lambda form, names: words.does(r, form, names),
        line=lambda form, names: words.line(r, form, names),
        tile=lambda: words.tile(r),
        file=r,
    )
