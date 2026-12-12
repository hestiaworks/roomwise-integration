"""My recipes: the recipe files in `/config/roomwise/recipes/`, one per recipe. The mechanics
below are shared with My blocks (`filebook.FileBook`); this file holds what only recipes have.

Every file is read in the executor (never on the event loop). A file that compiles becomes the
recipe its automations run, and its text is kept in the store (`ConfigStore.recipes_cache`): the
last good text. A file that is broken, or gone while an automation still uses it, never stops or
changes a running automation — the last good version keeps running and `problems` names the file
and line (the Problems list shows it). A file nobody uses that is deleted is forgotten.

`RECIPES` (`recipes.use`) holds My recipes and, for the ids without a My copy, the Library's:
a new automation can start from a Library recipe, and the moment an automation links to one it is
copied here (`async_ensure`). At the first start of 0.2 every recipe the house uses is copied.

Saving writes `<id>.yaml.tmp` and then replaces the file, so a failed write leaves the old one;
only text that compiles is written. Files are checked for changes by their mtime (`async_check`,
every 30 s and after every save on the page).

A My copy of a Library recipe (`from: {recipe, version}`) whose version is below the Library's has
an update (`updates`): what changed in words, the text diff, and the settings the owner added that
taking it would lose. "Take it" writes the Library's text; "Keep mine" records the version passed
over (`ConfigStore.dismissed_updates`), until the Library has a newer one.
"""

from __future__ import annotations

import difflib
import logging
import os  # noqa: F401 - the tests reach the write's os.replace through here
import re
from collections.abc import Iterable, Mapping

from . import recipes
from .filebook import SUFFIX, FileBook, Found, Update, copy_text_of, quoted  # noqa: F401 - Update: as 0.2 had it
from .model import Row
from .recipes import apply
from .recipes.compile import makes_of, steps_of
from .recipes.fileformat import FileProblem, Input, RecipeFile, dump, parse, parse_steps_first
from .copies_0_2 import upgrade_words

_LOGGER = logging.getLogger(__name__)

FOLDER = ("roomwise", "recipes")
MISSING = "The file is gone. Roomwise keeps running the last good version; save the recipe on the page to write it again."
ID = re.compile(r"[a-z0-9_]+")


class RecipeInUse(Exception):
    """A recipe automations link to can't be removed."""

    def __init__(self, names: list[str]) -> None:
        self.names = names
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        super().__init__(f"Used by {listed} — delete or change those first.")


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "recipe"


def copy_text(lib: RecipeFile, recipe_id: str | None = None, name: str | None = None) -> str:
    """The Library file's text as a My copy: `recipe:` the copy's id, `from:` the Library's id and
    version, the rest (comments too) as the Library wrote it."""
    return copy_text_of(lib, "recipe", recipe_id or lib.id, name, dump, parse)


def _input_words(i: Input) -> str:
    return i.label or i.key.replace("_", " ")


def compare(mine: RecipeFile, lib: RecipeFile) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    """What taking the Library's version changes: (in words, the text diff, settings lost)."""
    have = {i.key: i for i in mine.inputs}
    new = {i.key: i for i in lib.inputs}
    changes: list[str] = []
    changes += [f"New setting: {_input_words(i)}" for k, i in new.items() if k not in have]
    changes += [f"Setting removed: {_input_words(i)}" for k, i in have.items() if k not in new]
    changes += [f"Setting changed: {_input_words(new[k])}" for k, i in have.items()
                if k in new and (i.kind, i.default) != (new[k].kind, new[k].default)]
    if tuple(mine.steps) != tuple(lib.steps):
        changes.append("Steps changed")
    if dict(mine.words) != dict(lib.words):
        changes.append("Words changed")
    theirs = copy_text(lib, mine.id, mine.name)
    diff = "".join(difflib.unified_diff(mine.text.splitlines(keepends=True), theirs.splitlines(keepends=True),
                                        f"{mine.id}.yaml (yours)", f"{mine.id}.yaml (Library {lib.version})"))
    lost = tuple(_input_words(i) for k, i in have.items() if k not in new)
    return tuple(changes), diff, lost


class RecipeBook(FileBook):
    FOLDER = FOLDER
    ID = ID
    HEAD = "recipe"
    WHAT = "recipe"
    MISSING = MISSING
    cache_attr = "recipes_cache"
    dismissed_attr = "dismissed_updates"

    # ---- hooks ---------------------------------------------------------------------------------

    def library(self) -> Mapping[str, RecipeFile]:
        return recipes.LIBRARY

    def ensure_library(self) -> None:
        recipes.ensure_library()
        recipes.ensure_block_library()

    def parse(self, text: str, file_id: str) -> tuple[RecipeFile | None, list[FileProblem]]:
        return parse_steps_first(text, file_id)

    def copy_text(self, lib: RecipeFile, file_id: str | None = None, name: str | None = None) -> str:
        return copy_text(lib, file_id, name)

    def compare(self, mine: RecipeFile, lib: RecipeFile):
        return compare(mine, lib)

    def in_use(self) -> set[str]:
        return self._used()

    def in_use_error(self, names: list[str]) -> Exception:
        return RecipeInUse(names)

    # ---- copies from 0.2 ------------------------------------------------------------------------

    def _upgrade_files(self, found: Found) -> Found:
        """Executor, at the start: each My copy whose words are 0.2's Library words (`words_0_2`)
        written again once with the 0.3 words, its comments kept; a write that fails leaves the file
        as it was (it then reads without its words: `parse_steps_first`)."""
        out = dict(found)
        for rid, (text, _mtime, error) in found.items():
            if text is None or error is not None:
                continue
            new = upgrade_words(text, rid, recipes.LIBRARY)
            if new is None:
                continue
            try:
                out[rid] = (new, self._write(rid, new), None)
            except OSError as err:
                _LOGGER.warning("Roomwise: %s%s can't be written with its 0.3 words: %s", rid, SUFFIX, err)
                continue
            _LOGGER.info("Roomwise: %s%s now says its words as 0.3 does", rid, SUFFIX)
        return out

    def _upgrade_cache(self) -> bool:
        """The store's last good texts given the 0.3 words as their files are (`_upgrade_files`);
        True when any changed."""
        changed = False
        for rid, text in list(self.config.recipes_cache.items()):
            if (new := upgrade_words(text, rid, recipes.LIBRARY)) is not None:
                self.config.recipes_cache[rid] = new
                changed = True
        return changed

    def _used(self) -> set[str]:
        return {a.recipe.id for a in self.config.automations.values() if a.recipe is not None}

    def check(self, text: str, recipe_id: str) -> tuple[RecipeFile | None, list[FileProblem]]:
        """The text as Roomwise would take it: it reads (`parse`) and it builds — with the defaults,
        with every automation made from it, its words and tabs (`apply.trial`)."""
        r, problems = parse(text, recipe_id)
        if r is None:
            return None, problems
        if (p := apply.trial(r, self.mine.get(recipe_id), self.config.automations, self.config.house,
                             self.config.engine)) is not None:
            return None, [p, *problems]
        return r, problems

    def check_running(self, text: str, recipe_id: str) -> tuple[RecipeFile | None, list[FileProblem]]:
        """`check` for a file that is read to run: one whose only errors are in its words runs its
        steps as written, with the plain sentence (`parse_steps_first`)."""
        r, problems = parse_steps_first(text, recipe_id)
        if r is None:
            return None, problems
        if (p := apply.trial(r, self.mine.get(recipe_id), self.config.automations, self.config.house,
                             self.config.engine)) is not None:
            return None, [p, *problems]
        return r, problems

    def use(self) -> None:
        """`RECIPES` becomes My recipes, plus the Library's for the ids without a My copy."""
        recipes.use({**{k: v for k, v in recipes.LIBRARY.items() if k not in self.mine}, **self.mine})

    # ---- adding --------------------------------------------------------------------------------

    async def async_ensure(self, recipe_ids: Iterable[str], *, quiet: bool = False) -> list[str]:
        """Every recipe an automation links to is in My recipes: the missing ones copied from the
        Library under their own id; a file already there is never written over. Returns the ids copied. `quiet`: a copy that can't be written
        (a full or read-only disk) is a Problem, not an error — the Library's version runs."""
        added = []
        for rid in sorted(set(recipe_ids)):
            if rid not in self.mine and rid in recipes.LIBRARY:
                if await self.hass.async_add_executor_job(self.path(rid).exists):
                    continue  # the owner's file, however it reads: never written over
                lib = recipes.LIBRARY[rid]
                text = copy_text(lib)
                r, problems = parse(text, rid)
                try:
                    await self._async_put(r, text, problems)
                except OSError as err:
                    if not quiet:
                        raise
                    _LOGGER.warning("Roomwise: %s%s can't be written to My recipes: %s", rid, SUFFIX, err)
                    self.problems[rid] = [FileProblem(1, f"The file can’t be written ({err.strerror or err}). "
                                                         "Roomwise runs the Library’s version until it can.")]
                    continue
                added.append(rid)
        return added

    async def async_first_start(self) -> None:
        """At the first start of 0.2: the recipes the house's automations use, copied."""
        added = await self.async_ensure(self._used(), quiet=True)
        if added:
            _LOGGER.info("Roomwise: added to My recipes: %s", ", ".join(added))
        if not self.config.recipes_added:
            self.config.recipes_added = True
            await self.config.async_save()

    async def async_new(self, name: str, rows: tuple[Row, ...] = ()) -> str:
        """A new recipe: from scratch (one sensor and its WHEN to start from), or from an
        automation's own steps with every value written in."""
        name = name.strip() or "New recipe"
        rid = self._free_id(_slug(name))
        if rows:
            r = RecipeFile(rid, name, 1, (), (), tuple(steps_of(rows)), makes=makes_of(rows))
            text = dump(r)
        else:
            text = (f"recipe: {rid}\nname: {_quoted(name)}\nversion: 1\nnext_id: 2\n"
                    "inputs:\n  sensor: {type: sensor, label: Sensor}\n"
                    f"steps:\n  - id: {rid}.1\n    when:\n      - {{sensor: $sensor, to: \"on\"}}\n")
        r, problems = parse(text, rid)
        if r is None:
            raise ValueError(f"A new recipe can't be written: {problems[0].text}")
        await self._async_put(r, text, problems)
        return rid

    # ---- removing ------------------------------------------------------------------------------

    def users(self, recipe_id: str) -> list[str]:
        """The names of the automations that link to the recipe."""
        return [a.name for a in self.config.automations.values() if a.recipe is not None and a.recipe.id == recipe_id]


def _quoted(text: str) -> str:
    """A YAML scalar that reads back as this text (a JSON string is one)."""
    return quoted(text)
