"""Recipes: ready automations with a short form. Pure module.

A recipe-linked automation keeps only its form; its rows are built from the form at
every load (`rows_of`), with fixed template row ids so block memory and timers stay put.
"Edit steps" turns the built rows into the automation's own and drops the form.
A form value `None` means "use the house default" ("Same as Settings").
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from ..house import HouseSettings, resolve, validate_house
from ..model import Automation, RecipeLink, Row
from ..sentence import Part


@dataclass(frozen=True)
class Field:
    key: str
    kind: str
    default: Any
    house_key: str | None = None  # the house setting a `None` value falls back to ("brightness.night": one of a map)
    least: float = 0  # a number's smallest value


@dataclass(frozen=True)
class RecipeDef:
    id: str
    name: str
    version: int
    fields: tuple[Field, ...]
    build: Callable[..., tuple[Row, ...]]  # (form, house, name="") — name: the automation's, for its words
    describe: Callable[[Mapping, Mapping[str, str]], list[Part]]
    line: Callable[[Mapping, Mapping[str, str]], str]
    tile: Callable[[], list[Part]]


RECIPES: dict[str, RecipeDef] = {}


def register(recipe: RecipeDef) -> RecipeDef:
    RECIPES[recipe.id] = recipe
    return recipe


def rows_of(a: Automation, house: HouseSettings) -> tuple[Row, ...]:
    """The rows an automation runs: built from its form when linked to a recipe."""
    if a.recipe is None or a.recipe.id not in RECIPES:
        return a.rows
    return RECIPES[a.recipe.id].build(a.recipe.form, resolve(house, a.overrides), name=a.name)


def effective_form(a: Automation, house: HouseSettings) -> dict:
    """The form as it runs, for display: every house-linked field left `None` ("Same as
    Settings") shows the house value with the automation's own overrides on top."""
    if a.recipe is None or a.recipe.id not in RECIPES:
        return {}
    resolved = resolve(house, a.overrides).to_dict()
    form = copy.deepcopy(dict(a.recipe.form))
    for f in RECIPES[a.recipe.id].fields:
        if f.house_key is not None and form.get(f.key) is None:
            key, _, sub = f.house_key.partition(".")
            form[f.key] = resolved[key][sub] if sub else resolved[key]
    return form


_NUMBERS = ("seconds", "percent", "number", "metres")


def _number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _field_error(f: Field, v: Any) -> str | None:
    """A value a field can't take, in plain words (the kinds with their own editors are left to
    the dry run that builds and steps the rows)."""
    if v is None:
        return None if f.default is None or f.house_key is not None else "Pick a value."
    if f.kind == "entity" and not isinstance(v, str):
        return "Pick one from the list."
    if f.kind == "entities" and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
        return "Pick them from the list."
    if f.kind in _NUMBERS:
        if not _number(v):
            return "Has to be a number."
        if v < f.least:
            return "Can't be less than zero." if f.least == 0 else f"Can't be less than {f.least:g}."
        if f.kind == "percent" and v > 100:
            return "From 0 to 100 %."
    if f.kind == "bool" and not isinstance(v, bool):
        return "On or off."
    if f.kind in ("text", "choice") and not isinstance(v, str):
        return "Has to be text."
    if f.house_key is not None and "." not in f.house_key:
        return validate_house({f.house_key: v}).get(f.house_key)
    return None


def form_errors(recipe_id: str, values: Mapping) -> dict[str, str]:
    """{field: words} for the values given that the recipe's fields can't take."""
    fields = {f.key: f for f in RECIPES[recipe_id].fields}
    return {k: err for k, v in values.items() if k in fields and (err := _field_error(fields[k], v))}


def known_fields(recipe_id: str, values: Mapping) -> dict:
    """The values the recipe has a field for (anything else is dropped)."""
    keys = {f.key for f in RECIPES[recipe_id].fields}
    return {k: v for k, v in values.items() if k in keys}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "automation"


def new_from_recipe(recipe_id: str, area_id: str | None, form: Mapping, name: str) -> Automation:
    """A new automation linked to its recipe (switched off); missing form values take the defaults."""
    recipe = RECIPES[recipe_id]
    full = {f.key: copy.deepcopy(f.default) for f in recipe.fields}
    full.update(copy.deepcopy(dict(form)))
    return Automation(id=_slug(name), name=name, area_id=area_id,
                      recipe=RecipeLink(recipe.id, recipe.version, full))


def new_own(area_id: str | None, rows, name: str) -> Automation:
    """A new automation with your own steps (switched off)."""
    return Automation(id=_slug(name), name=name, area_id=area_id, rows=tuple(rows))


def edit_steps(a: Automation, house: HouseSettings) -> Automation:
    """The automation with its built rows as its own; the form goes, nothing else changes."""
    if a.recipe is None:
        return a
    return replace(a, rows=rows_of(a, house), recipe=None, made_from=a.recipe.id)


def recipe_note(recipe_id: str) -> str:
    name = RECIPES[recipe_id].name
    return (f"Made from the {name} recipe. Change a step and this becomes your own copy; "
            "the recipe and other automations made from it don’t change.")


# The recipes register themselves on import (after RECIPES and register exist).
from . import appliance, fan, gentle_curtains, ha_start, motion_light, recovery, staircase, tariff, wall_switch, watchdog  # noqa: E402,F401
