"""My recipes: the recipe files in `/config/roomwise/recipes/`, one per recipe.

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

import asyncio
import difflib
import json
import logging
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path

from homeassistant.core import HomeAssistant

from . import recipes
from .model import Row
from .recipes import apply
from .recipes.compile import makes_of, steps_of
from .recipes.fileformat import CANT_READ, FileProblem, Input, RecipeFile, dump, parse, parse_steps_first
from .copies_0_2 import upgrade_words
from .store import ConfigStore

_LOGGER = logging.getLogger(__name__)

FOLDER = ("roomwise", "recipes")
SUFFIX = ".yaml"
MISSING = "The file is gone. Roomwise keeps running the last good version; save the recipe on the page to write it again."
ID = re.compile(r"[a-z0-9_]+")


class RecipeInUse(Exception):
    """A recipe automations link to can't be removed."""

    def __init__(self, names: list[str]) -> None:
        self.names = names
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        super().__init__(f"Used by {listed} — delete or change those first.")


@dataclass(frozen=True)
class Update:
    recipe_id: str
    mine: int        # the Library version this copy was taken from
    library: int     # the Library's version now
    changes: tuple[str, ...]   # what changed, in words
    diff: str        # this file → the Library's, as a unified text diff
    lost: tuple[str, ...]      # settings in this copy the Library's doesn't have (taking it drops them)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "recipe"


def _flow_line(key: str, value: str) -> str:
    return f"{key}: {value}"


def copy_text(lib: RecipeFile, recipe_id: str | None = None, name: str | None = None) -> str:
    """The Library file's text as a My copy: `recipe:` the copy's id, `from:` the Library's id and
    version, the rest (comments too) as the Library wrote it."""
    recipe_id = recipe_id or lib.id
    lines = lib.text.splitlines() if lib.text else dump(lib).splitlines()
    out: list[str] = []
    placed = False
    for line in lines:
        if line.startswith("from:"):
            continue  # a Library file has none; never two
        if line.startswith("recipe:"):
            line = _flow_line("recipe", recipe_id)
        elif name is not None and line.startswith("name:"):
            line = _flow_line("name", _quoted(name))
        out.append(line)
        if not placed and line.startswith("version:"):
            out.append(f"from: {{recipe: {lib.id}, version: {lib.version}}}")
            placed = True
    text = "\n".join(out) + "\n"
    if placed and parse(text, recipe_id)[0] is not None:
        return text
    return dump(replace(lib, id=recipe_id, name=name or lib.name, from_=(lib.id, lib.version)))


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


class RecipeBook:
    def __init__(self, hass: HomeAssistant, config: ConfigStore) -> None:
        self.hass = hass
        self.config = config
        self.mine: dict[str, RecipeFile] = {}
        self.problems: dict[str, list[FileProblem]] = {}
        self.texts: dict[str, str] = {}  # recipe id → its file's text as last read (a broken one too)
        self._mtimes: dict[str, float] = {}  # recipe id → the mtime of the file as last read
        self.incoming: dict[str, RecipeFile] = {}  # a changed file that reads and builds, not taken yet
        self.folder_error: str | None = None  # why /config/roomwise/recipes/ can't be read, if it can't
        self.bad_names: list[str] = []  # files in the folder whose name isn't a recipe id: passed over
        # a check reads in the executor and takes on the loop; a removal waits for it (and it for a
        # removal), so a file read just before it was deleted never comes back
        self._lock = asyncio.Lock()

    # ---- where ---------------------------------------------------------------------------

    @property
    def folder(self) -> Path:
        return Path(self.hass.config.path(*FOLDER))

    def path(self, recipe_id: str) -> Path:
        if not ID.fullmatch(recipe_id):
            raise ValueError(f"Not a recipe id: {recipe_id!r}")
        return self.folder / f"{recipe_id}{SUFFIX}"

    # ---- reading -----------------------------------------------------------------------------

    def _files(self) -> dict[str, float]:
        """Executor: each recipe file's mtime. A file gone between the listing and its stat is passed
        over (an editor that saves by delete-and-rename); the folder itself unreadable raises OSError."""
        if not self.folder.is_dir():
            self.bad_names = []
            return {}
        out: dict[str, float] = {}
        bad: list[str] = []
        for p in self.folder.glob(f"*{SUFFIX}"):
            try:
                if not p.is_file():
                    continue
                if not ID.fullmatch(p.stem):  # "staircase copy.yaml": named, never read
                    bad.append(p.name)
                    continue
                out[p.stem] = p.stat().st_mtime
            except FileNotFoundError:
                continue
        self.bad_names = sorted(bad)
        return out

    def _scan(self) -> dict[str, float]:
        return self._files()

    def _read(self, ids: Iterable[str]) -> dict[str, tuple[str | None, float | None, str | None]]:
        """Executor: {id: (text, mtime, why it can't be read)}; (None, None, None) for a file gone.
        A file that isn't UTF-8 comes back with its odd bytes replaced, so the page can show it."""
        out: dict[str, tuple[str | None, float | None, str | None]] = {}
        for rid in ids:
            if not ID.fullmatch(rid):
                continue  # never a file of ours (a store written by hand)
            p = self.path(rid)
            try:
                raw = p.read_bytes()
                mtime = p.stat().st_mtime
            except FileNotFoundError:
                out[rid] = (None, None, None)
                continue
            except OSError as err:
                out[rid] = (self.texts.get(rid, ""), None, f"it can’t be opened ({err.strerror or err})")
                continue
            try:
                out[rid] = (raw.decode("utf-8"), mtime, None)
            except UnicodeDecodeError:
                out[rid] = (raw.decode("utf-8", errors="replace"), mtime,
                            "it isn’t UTF-8 text (save it as UTF-8 in your editor)")
        return out

    def _read_changed(self) -> dict[str, tuple[str | None, float | None, str | None]]:
        """Executor: the files whose mtime differs from the last read, and the ones gone. A folder
        that can't be read changes nothing (`folder_error` says why)."""
        try:
            now = self._scan()
        except OSError as err:
            self.folder_error = str(err.strerror or err)
            return {}
        self.folder_error = None
        changed = [rid for rid, t in now.items() if self._mtimes.get(rid) != t]  # a retry has no mtime
        gone = [rid for rid in {*self._mtimes, *self.mine} if rid not in now]
        return self._read([*changed, *gone])

    async def async_load(self) -> None:
        """Every file read (and every recipe the store remembers that has no file), then used. A
        file changed since Roomwise last ran is not taken here: the cached version runs and the new
        one waits in `incoming` for the coordinator's start, which takes it as a live edit is taken."""
        def read_all():
            recipes.ensure_library()
            recipes.ensure_block_library()
            try:
                now = self._scan()
            except OSError as err:
                self.folder_error = str(err.strerror or err)
                now = {}
            found = self._read({*now, *self.config.recipes_cache}) if not self.folder_error else {}
            return self._upgrade_files(found)

        try:
            found = await self.hass.async_add_executor_job(read_all)
            cache = self.config.recipes_cache
            upgraded = self._upgrade_cache()
            for rid, (text, _mtime, _err) in found.items():
                if text is not None and rid in cache and cache[rid] != text:
                    if (r := parse_steps_first(cache[rid], rid)[0]) is not None:
                        self.mine[rid] = r
            if self.folder_error:  # nothing read: what the store remembers runs
                for rid, text in cache.items():
                    if (r := parse_steps_first(text, rid)[0]) is not None:
                        self.mine[rid] = r
            if self._take(found) or upgraded:
                await self.config.async_save()
        except Exception as err:  # noqa: BLE001 - My recipes never stop Roomwise from starting
            _LOGGER.exception("Roomwise: My recipes can't be read; the recipes as they last were run")
            self.folder_error = f"{type(err).__name__}: {err}"
            for rid, text in self.config.recipes_cache.items():  # what the store remembers runs
                if rid not in self.mine and (r := parse_steps_first(text, rid)[0]) is not None:
                    self.mine[rid] = r
        self.use()

    async def async_check(self) -> bool:
        """The files read again where they changed (mtime); True when any recipe, any file's
        problems, or what waits in `incoming` changed."""
        async with self._lock:
            had_error = self.folder_error
            found = await self.hass.async_add_executor_job(self._read_changed)
            if not found:
                return had_error != self.folder_error
            before, problems = dict(self.mine), {k: list(v) for k, v in self.problems.items()}
            incoming = dict(self.incoming)
            if self._take(found):
                await self.config.async_save()
            self.use()
            return self.mine != before or self.problems != problems or self.incoming != incoming

    # ---- copies from 0.2 ------------------------------------------------------------------------

    def _upgrade_files(self, found: dict[str, tuple[str | None, float | None, str | None]]):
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

    def _check_running(self, text: str, recipe_id: str) -> tuple[RecipeFile | None, list[FileProblem]]:
        """`check` for a file that is read to run: one whose only errors are in its words runs its
        steps as written, with the plain sentence (`parse_steps_first`)."""
        r, problems = parse_steps_first(text, recipe_id)
        if r is None:
            return None, problems
        if (p := apply.trial(r, self.mine.get(recipe_id), self.config.automations, self.config.house,
                             self.config.engine)) is not None:
            return None, [p, *problems]
        return r, problems

    def _take(self, found: dict[str, tuple[str | None, float | None, str | None]]) -> bool:
        """The texts read, taken in; True when the store's cache changed. A new version of a recipe
        that already runs is not taken here: it waits in `incoming` (`adopt`). Nothing a file holds
        raises out of here."""
        changed = False
        for rid, (text, mtime, error) in found.items():
            try:
                changed |= self._take_one(rid, text, error)
            except Exception as err:  # noqa: BLE001 - one file never stops the others
                _LOGGER.exception("Roomwise: %s%s can't be taken", rid, SUFFIX)
                self.incoming.pop(rid, None)
                self._fallback(rid, [FileProblem(1, f"{CANT_READ}: {type(err).__name__}: {err}.", retry=True)])
            if mtime is not None and not self.waits(rid):
                self._mtimes[rid] = mtime
            else:
                self._mtimes.pop(rid, None)
        return changed

    def _take_one(self, rid: str, text: str | None, error: str | None) -> bool:
        cache = self.config.recipes_cache
        if text is None:  # gone
            self.incoming.pop(rid, None)
            if rid in self._used() and rid in cache:
                self.texts[rid] = cache[rid]
                self._fallback(rid, [FileProblem(1, MISSING)])
                return False
            self.mine.pop(rid, None)
            self.problems.pop(rid, None)
            self.texts.pop(rid, None)
            return cache.pop(rid, None) is not None
        self.texts[rid] = text
        if error is not None:
            self.incoming.pop(rid, None)
            self._fallback(rid, [FileProblem(1, f"{CANT_READ}: {error}.", retry=True)])
            return False
        r, problems = self._check_running(text, rid)
        if r is None:
            self.incoming.pop(rid, None)
            self._fallback(rid, problems)
            return False
        self._set_problems(rid, problems)
        old = self.mine.get(rid)
        if old is not None and old.text != text:
            self.incoming[rid] = r  # the coordinator takes it (`adopt`) once nothing is mid-way
            return False
        self.incoming.pop(rid, None)
        self.mine[rid] = r
        if cache.get(rid) != text:
            cache[rid] = text
            return True
        return False

    def waits(self, rid: str) -> bool:
        """The file failed for a reason outside its text (it couldn't be opened, a block it uses isn't
        loaded yet, checking it raised): every error it has is a `retry` one. Its mtime is not kept,
        so the next check reads it again, until it loads."""
        errors = [p for p in self.problems.get(rid, ()) if p.severity == "error"]
        return bool(errors) and all(p.retry for p in errors)

    async def recheck_waiting(self) -> bool:
        """Every file that waits (`waits`) read again now — called when My blocks change, so a recipe
        that waited for its block loads at once. True when anything changed (as `async_check`)."""
        async with self._lock:
            ids = [rid for rid in self.problems if self.waits(rid)]
            if not ids:
                return False
            found = await self.hass.async_add_executor_job(self._read, ids)
            before, problems = dict(self.mine), {k: list(v) for k, v in self.problems.items()}
            incoming = dict(self.incoming)
            if self._take(found):
                await self.config.async_save()
            self.use()
            return self.mine != before or self.problems != problems or self.incoming != incoming

    def adopt(self, recipe_id: str) -> RecipeFile:
        """The new version waiting in `incoming` taken: it runs, and it is the last good text now
        (the caller saves the config store)."""
        r = self.incoming.pop(recipe_id)
        self.mine[recipe_id] = r
        self.config.recipes_cache[recipe_id] = r.text
        self.use()
        return r

    def _fallback(self, rid: str, problems: list[FileProblem]) -> None:
        """The file can't be used: the last good text keeps running (if there is one)."""
        self.problems[rid] = list(problems)
        if rid in self.mine:
            return
        good = self.config.recipes_cache.get(rid)
        r = parse_steps_first(good, rid)[0] if good is not None else None
        if r is not None:
            self.mine[rid] = r

    def _set_problems(self, rid: str, problems: list[FileProblem]) -> None:
        if problems:
            self.problems[rid] = list(problems)
        else:
            self.problems.pop(rid, None)

    def use(self) -> None:
        """`RECIPES` becomes My recipes, plus the Library's for the ids without a My copy."""
        recipes.use({**{k: v for k, v in recipes.LIBRARY.items() if k not in self.mine}, **self.mine})

    def broken(self) -> dict[str, list[FileProblem]]:
        """The files that can't be used now (errors only), by recipe id."""
        return {rid: [p for p in ps if p.severity == "error"]
                for rid, ps in self.problems.items() if any(p.severity == "error" for p in ps)}

    # ---- writing -------------------------------------------------------------------------------

    def _write(self, rid: str, text: str) -> float:
        """Executor: written beside the file first, then put in its place."""
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.path(rid)
        tmp = path.with_name(path.name + ".tmp")
        try:
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        return path.stat().st_mtime

    async def _async_put(self, r: RecipeFile, text: str, problems: list[FileProblem]) -> None:
        mtime = await self.hass.async_add_executor_job(self._write, r.id, text)
        self._mtimes[r.id] = mtime
        self.incoming.pop(r.id, None)
        self.mine[r.id] = r
        self.texts[r.id] = text
        self._set_problems(r.id, problems)
        self.config.recipes_cache[r.id] = text
        await self.config.async_save()
        self.use()

    async def async_save(self, recipe_id: str, text: str) -> list[FileProblem]:
        """Written only when it compiles (else nothing changes and its problems come back); a failed
        write raises and changes nothing."""
        r, problems = self.check(text, recipe_id)
        if r is None:
            return problems
        await self._async_put(r, text, problems)
        return problems

    def _free_id(self, base: str, *, library: bool = True) -> str:
        """`base`, or `base_2`, `_3`… — never a My recipe's id, nor (`library`) a Library recipe's:
        a new recipe called "Motion light" must not stand in for the Library's motion light."""
        # a file that waits (no mtime kept) or doesn't read is still a file: never written over
        taken = {*self.mine, *self._mtimes, *self.texts, *self.problems, *(recipes.LIBRARY if library else ())}
        rid, n = base, 2
        while rid in taken:
            rid, n = f"{base}_{n}", n + 1
        return rid

    async def async_add(self, library_id: str) -> str:
        """A copy of the Library recipe in My recipes; a second copy gets `<id>_2` (named "<name> 2")."""
        lib = recipes.LIBRARY[library_id]
        rid = self._free_id(library_id, library=False)
        name = None if rid == library_id else f"{lib.name} {rid.rsplit('_', 1)[1]}"
        text = copy_text(lib, rid, name)
        r, problems = parse(text, rid)
        await self._async_put(r, text, problems)
        return rid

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

    def has(self, recipe_id: str) -> bool:
        """One of My recipes: it runs, or its file was read (a broken one too)."""
        return recipe_id in self.mine or recipe_id in self.texts or recipe_id in self._mtimes

    def users(self, recipe_id: str) -> list[str]:
        """The names of the automations that link to the recipe."""
        return [a.name for a in self.config.automations.values() if a.recipe is not None and a.recipe.id == recipe_id]

    def _unlink(self, recipe_id: str) -> None:
        """Executor: the file (and a half-written one beside it) deleted."""
        path = self.path(recipe_id)
        path.unlink(missing_ok=True)
        path.with_name(path.name + ".tmp").unlink(missing_ok=True)

    async def async_remove(self, recipe_id: str) -> None:
        """The recipe out of My recipes: its file deleted (in the executor) and forgotten here and in
        the store's cache. Raises `RecipeInUse` while any automation links to it: nothing changes.
        The Library's recipe of the same id (if any) is what `RECIPES` holds again, and nothing
        copies it back unless an automation links to it (`async_ensure`)."""
        async with self._lock:
            if names := self.users(recipe_id):
                raise RecipeInUse(names)
            await self.hass.async_add_executor_job(self._unlink, recipe_id)
            for held in (self.mine, self.texts, self.problems, self.incoming, self._mtimes):
                held.pop(recipe_id, None)
            self.config.recipes_cache.pop(recipe_id, None)
            self.config.dismissed_updates.pop(recipe_id, None)
            await self.config.async_save()
            self.use()

    # ---- updates -----------------------------------------------------------------------------

    def updates(self) -> dict[str, Update]:
        """The My copies the Library has improved since, unless "Keep mine" passed that version over."""
        out: dict[str, Update] = {}
        for rid, r in self.mine.items():
            if r.from_ is None or (lib := recipes.LIBRARY.get(r.from_[0])) is None:
                continue
            if lib.version <= r.from_[1] or self.config.dismissed_updates.get(rid, 0) >= lib.version:
                continue
            changes, diff, lost = compare(r, lib)
            out[rid] = Update(rid, r.from_[1], lib.version, changes, diff, lost)
        return out

    def update_text(self, recipe_id: str) -> str:
        """The text "Take it" writes: the Library's, under this copy's id and name."""
        r = self.mine[recipe_id]
        return copy_text(recipes.LIBRARY[r.from_[0]], recipe_id, r.name if r.name != recipes.LIBRARY[r.from_[0]].name else None)

    async def async_take_update(self, recipe_id: str) -> None:
        """The Library's version written (the coordinator's `async_save_recipe` also moves the
        automations; this is the file alone)."""
        await self.async_save(recipe_id, self.update_text(recipe_id))
        await self.async_take_update_done(recipe_id)

    async def async_take_update_done(self, recipe_id: str) -> None:
        if self.config.dismissed_updates.pop(recipe_id, None) is not None:
            await self.config.async_save()

    async def async_keep_mine(self, recipe_id: str) -> None:
        r = self.mine[recipe_id]
        self.config.dismissed_updates[recipe_id] = recipes.LIBRARY[r.from_[0]].version
        await self.config.async_save()


def _quoted(text: str) -> str:
    """A YAML scalar that reads back as this text (a JSON string is one)."""
    return json.dumps(text, ensure_ascii=False)
