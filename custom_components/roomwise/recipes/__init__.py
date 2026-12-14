"""Recipes: ready automations with a short form. Pure module.

A recipe-linked automation keeps only its form; its rows are built from the form at
every load (`rows_of`), with fixed template row ids so block memory and timers stay put.
"Edit steps" turns the built rows into the automation's own and drops the form.
A form value `None` means "use the house default" ("Same as Settings").

Recipes are files (`fileformat.RecipeFile`) compiled into `RecipeDef`s (`compile.to_def`).
`LIBRARY` is read from `library/*.yaml` by `ensure_library()` — file reading, so never at import
and never on the event loop: Roomwise's setup runs it in the executor, the tests at their start —
and `RECIPES` is built from it; `use(files)` rebuilds `RECIPES` from the files given (My recipes).
"""

from __future__ import annotations

import contextlib
import copy
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ..house import HouseSettings, resolve, validate_house
from ..model import Automation, RecipeLink, Row, own_rows, own_rows_like
from ..sentence import Part
from .kinds import field_error

if TYPE_CHECKING:
    from .fileformat import RecipeFile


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
    file: RecipeFile | None = None  # the file it was compiled from (None: a Python recipe)


RECIPES: dict[str, RecipeDef] = {}
# The block files in use (My blocks over the Library's), by id: a recipe's `block:` may name one;
# a block built from steps is expanded where its step stands (`expand`), a state machine runs as
# a block row (`blocks.use_files` registers it).
FILE_BLOCKS: dict[str, Any] = {}


TARIFF_SYNC = "tariff"  # 0.1's Tariff sync recipe: its automations drive the same selects as the Electricity tariff


def is_tariff_sync(recipe_id: str | None) -> bool:
    """The Tariff sync recipe, or a My recipes copy of it (the one test the page's note and the
    Electricity tariff's switching share)."""
    if recipe_id is None:
        return False
    file = getattr(RECIPES.get(recipe_id), "file", None)
    return recipe_id == TARIFF_SYNC or (file is not None and file.from_ is not None and file.from_[0] == TARIFF_SYNC)


def rows_of(a: Automation, house: HouseSettings, engine=None) -> tuple[Row, ...]:
    """The rows an automation runs: built from its form when linked to a recipe (`engine`: the
    engine settings, for a `house.notify_targets` default)."""
    if a.recipe is None or a.recipe.id not in RECIPES:
        return a.rows
    if engine is None:
        return RECIPES[a.recipe.id].build(a.recipe.form, resolve(house, a.overrides), name=a.name)
    return RECIPES[a.recipe.id].build(a.recipe.form, resolve(house, a.overrides), name=a.name, engine=engine)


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
            if key not in resolved:  # an engine setting (default notify targets): shown as "Same as Settings"
                continue
            form[f.key] = resolved[key][sub] if sub else resolved[key]
    return form


def _field_error(f: Field, v: Any) -> str | None:
    """A value a field can't take, in plain words (the kinds with their own editors are left to
    the dry run that builds and steps the rows)."""
    if v is None:
        return None if f.default is None or f.house_key is not None else "Pick a value."
    if err := field_error(f.kind, v, f.least):
        return err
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


def made_own(a: Automation, rows, house: HouseSettings | None = None) -> Automation:
    """The automation with `rows` as its own steps. One that followed a recipe leaves it: it keeps
    which recipe it was made from and the form values it had (and their version), so it can follow
    again; one that was already its own keeps what it has. `rows` are the page's (or YAML's) copy
    of the built rows, which is why a recipe's by-time light rule is put back first."""
    if a.recipe is None:
        return replace(a, rows=tuple(rows))
    built = rows_of(a, house) if house is not None else ()
    return replace(a, rows=own_rows_like(rows, built), recipe=None, made_from=a.recipe.id,
                   made_from_form=copy.deepcopy(dict(a.recipe.form)), made_from_version=a.recipe.version)


def edit_steps(a: Automation, house: HouseSettings) -> Automation:
    """The automation with its built rows as its own; the form goes, nothing else changes."""
    if a.recipe is None:
        return a
    return made_own(a, rows_of(a, house), house)


def recipe_note(recipe_id: str) -> str:
    name = RECIPES[recipe_id].name
    return (f"Made from the {name} recipe. Change a step and this becomes your own copy; "
            "the recipe and other automations made from it don’t change.")


# The Library: the recipe files shipped with Roomwise.
from .compile import to_def  # noqa: E402
from .fileformat import parse  # noqa: E402

LIBRARY_DIR = Path(__file__).parent / "library"
LIBRARY: dict[str, RecipeFile] = {}


def load_library(folder: Path = LIBRARY_DIR) -> dict[str, RecipeFile]:
    """Every `*.yaml` in the folder, parsed; a Library file with an error is a bug, so it raises."""
    out: dict[str, RecipeFile] = {}
    for path in sorted(folder.glob("*.yaml")):
        r, problems = parse(path.read_text(encoding="utf-8"), path.stem)
        if r is None:
            first = next(p for p in problems if p.severity == "error")
            raise ValueError(f"{path.name}, line {first.line}: {first.text}")
        out[r.id] = r
    return out


def use(files: Mapping[str, RecipeFile]) -> None:
    """`RECIPES` becomes these files' recipes, and only these."""
    RECIPES.clear()
    RECIPES.update({rid: to_def(f) for rid, f in files.items()})


def use_blocks(files: Mapping[str, Any]) -> None:
    """`FILE_BLOCKS` becomes these block files, and only these (the recipes are read against them
    from now on)."""
    from .. import blocks

    FILE_BLOCKS.clear()
    FILE_BLOCKS.update(files)
    blocks.use_files(files)


# The Blocks library: the block files shipped with Roomwise (`blocks/library/*.yaml`). Read by
# `ensure_block_library()` at the same moments as the recipes' Library (never at import, never on
# the event loop); My blocks (`block_book.BlockBook`) put them in use, under their own copies.
BLOCK_LIBRARY_DIR = Path(__file__).parent.parent / "blocks" / "library"
BLOCK_LIBRARY: dict[str, Any] = {}


def load_block_library(folder: Path = BLOCK_LIBRARY_DIR) -> dict[str, Any]:
    """Every `*.yaml` in the folder, parsed as a block file; a Library block with an error is a bug,
    so it raises."""
    from .blockfile import parse_block

    out: dict[str, Any] = {}
    for path in sorted(folder.glob("*.yaml")):  # the Library's blocks use no other file block
        b, problems = parse_block(path.read_text(encoding="utf-8"), path.stem, {})
        if b is None:
            first = next(p for p in problems if p.severity == "error")
            raise ValueError(f"{path.name}, line {first.line}: {first.text}")
        out[b.id] = b
    return out


def ensure_block_library() -> None:
    """The Blocks library read (once). Reads files: call it in the executor."""
    if not BLOCK_LIBRARY:
        BLOCK_LIBRARY.update(load_block_library())


@contextlib.contextmanager
def blocks_as(files: Mapping[str, Any]):
    """For a build only (no state machine is registered): the recipes read these block files, and
    the ones in use again afterwards. Never across an await."""
    saved = dict(FILE_BLOCKS)
    FILE_BLOCKS.clear()
    FILE_BLOCKS.update(files)
    try:
        yield
    finally:
        FILE_BLOCKS.clear()
        FILE_BLOCKS.update(saved)


def ensure_library() -> None:
    """The Library read (once) and, while nothing else is in use, serving `RECIPES`. Reads files:
    call it in the executor."""
    if not LIBRARY:
        LIBRARY.update(load_library())
    if not RECIPES:
        RECIPES.update({rid: to_def(f) for rid, f in LIBRARY.items()})
