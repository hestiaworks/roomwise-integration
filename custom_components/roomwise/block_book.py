"""My blocks: the block files in `/config/roomwise/blocks/`, one per block.

The mechanics are My recipes' (`filebook.FileBook`): read in the executor, the last good text kept
in the store (`ConfigStore.blocks_cache`), a broken file — or one deleted while something uses it —
shown as a Problem while the last good version keeps running, a changed file that runs waiting in
`incoming` for the coordinator, Library updates offered and taken or passed over
(`ConfigStore.dismissed_block_updates`).

What is in use (`recipes.FILE_BLOCKS`, `use`): My blocks, plus the Library's for the ids without a
My copy. They are loaded before My recipes, which are read against them. A block that uses
another loads once that one does (`_settle`); a recipe that waited for a block loads the moment it
does (`on_change`, which the coordinator points at its own handling).

A version of a block is taken only when every recipe and block that uses it still reads and
builds with it (`check`); else it is a problem and the last good version runs.
"""

from __future__ import annotations

import difflib
import logging
import re
from collections.abc import Awaitable, Callable, Iterable, Mapping

from homeassistant.core import HomeAssistant

from . import blocks, recipes
from .filebook import FileBook, copy_text_of, quoted
from .model import Row
from .recipes import apply
from .recipes.apply import row_blocks
from .recipes.blockfile import BlockFile, dump_block, parse_block, parse_block_steps_first
from .recipes.expand import blocks_in
from .recipes.fileformat import CANT_READ, FileProblem, Input
from .store import ConfigStore

_LOGGER = logging.getLogger(__name__)

FOLDER = ("roomwise", "blocks")
MISSING = "The file is gone. Roomwise keeps running the last good version; save the block on the page to write it again."
ID = re.compile(r"[a-z][a-z0-9_]*")
KINDS = ("steps", "states")
_NAMED = re.compile(r"(?m)(?<!^)\bblock:\s*[\"']?([a-z][a-z0-9_]*)")  # a step's `block:` (not a file's own first key)


class BlockInUse(Exception):
    """A block a recipe (or another block) uses can't be removed."""

    def __init__(self, names: list[str]) -> None:
        self.names = names
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        super().__init__(f"Used by {listed} — change those first.")


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "block"
    return s if s[0].isalpha() else f"block_{s}"


def copy_text(lib: BlockFile, block_id: str | None = None, name: str | None = None) -> str:
    """The Library block's text as a My copy: `block:` the copy's id, `from:` the Library's id and
    version, the rest (comments too) as the Library wrote it."""
    bid = block_id or lib.id
    return copy_text_of(lib, "block", bid, name, dump_block, lambda t, i: parse_block(t, i, {}))


def _input_words(i: Input) -> str:
    return i.label or i.key.replace("_", " ")


def compare(mine: BlockFile, lib: BlockFile) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    """What taking the Library's version changes: (in words, the text diff, settings lost)."""
    have = {i.key: i for i in mine.inputs}
    new = {i.key: i for i in lib.inputs}
    changes: list[str] = []
    changes += [f"New setting: {_input_words(i)}" for k, i in new.items() if k not in have]
    changes += [f"Setting removed: {_input_words(i)}" for k, i in have.items() if k not in new]
    changes += [f"Setting changed: {_input_words(new[k])}" for k, i in have.items()
                if k in new and (i.kind, i.default) != (new[k].kind, new[k].default)]
    if tuple(mine.outputs) != tuple(lib.outputs):
        changes.append("Outputs changed")
    if tuple(mine.steps) != tuple(lib.steps):
        changes.append("Steps changed")
    if (dict(mine.states), dict(mine.remember), mine.start) != (dict(lib.states), dict(lib.remember), lib.start):
        changes.append("States changed")
    if dict(mine.words) != dict(lib.words):
        changes.append("Words changed")
    theirs = copy_text(lib, mine.id, mine.name)
    diff = "".join(difflib.unified_diff(mine.text.splitlines(keepends=True), theirs.splitlines(keepends=True),
                                        f"{mine.id}.yaml (yours)", f"{mine.id}.yaml (Library {lib.version})"))
    lost = tuple(_input_words(i) for k, i in have.items() if k not in new)
    return tuple(changes), diff, lost


# --- Who uses a block ----------------------------------------------------------------------------

def _row_kinds(rows: Iterable[Row]) -> set[str]:
    return row_blocks(rows)


class BlockBook(FileBook):
    FOLDER = FOLDER
    ID = ID
    HEAD = "block"
    WHAT = "block"
    MISSING = MISSING
    cache_attr = "blocks_cache"
    dismissed_attr = "dismissed_block_updates"

    def __init__(self, hass: HomeAssistant, config: ConfigStore) -> None:
        super().__init__(hass, config)
        self.on_change: Callable[[], Awaitable[None]] = _nothing  # after a check that changed what is in use

    # ---- hooks ---------------------------------------------------------------------------------

    def library(self) -> Mapping[str, BlockFile]:
        return recipes.BLOCK_LIBRARY

    def ensure_library(self) -> None:
        recipes.ensure_library()
        recipes.ensure_block_library()

    def files(self) -> dict[str, BlockFile]:
        """The blocks in use: My blocks, plus the Library's for the ids without a My copy."""
        return {**{k: v for k, v in recipes.BLOCK_LIBRARY.items() if k not in self.mine}, **self.mine}

    def _known(self, block_id: str) -> dict[str, BlockFile]:
        return {k: v for k, v in self.files().items() if k != block_id}

    def parse(self, text: str, file_id: str) -> tuple[BlockFile | None, list[FileProblem]]:
        return parse_block_steps_first(text, file_id, self._known(file_id))

    def check(self, text: str, file_id: str) -> tuple[BlockFile | None, list[FileProblem]]:
        """The text as Roomwise would take it: it reads (`parse_block`), and every recipe and block
        that uses it reads and builds with it (`trial`)."""
        b, problems = parse_block(text, file_id, self._known(file_id))
        return self._tried(b, problems)

    def check_running(self, text: str, file_id: str) -> tuple[BlockFile | None, list[FileProblem]]:
        """`check` for a file read to run: one whose only errors are in its words keeps its steps."""
        b, problems = self.parse(text, file_id)
        return self._tried(b, problems)

    def _tried(self, b: BlockFile | None, problems: list[FileProblem]):
        if b is None:
            return None, problems
        if (p := self.trial(b)) is not None:
            return None, [p, *problems]
        return b, problems

    def copy_text(self, lib: BlockFile, file_id: str | None = None, name: str | None = None) -> str:
        return copy_text(lib, file_id, name)

    def compare(self, mine: BlockFile, lib: BlockFile):
        return compare(mine, lib)

    def use(self) -> None:
        """`recipes.FILE_BLOCKS` (and the state machines in `blocks.REGISTRY`) become My blocks,
        plus the Library's for the ids without a My copy."""
        recipes.use_blocks(self.files())

    def in_use(self) -> set[str]:
        """Every block a recipe, another block or an automation's own steps use now — and, read
        from the store's last good texts, every block a recipe or block names that isn't loaded yet
        (at the start My blocks load before My recipes)."""
        files = self.files()
        out: set[str] = set()
        for fid, text in [*self.config.recipes_cache.items(), *self.config.blocks_cache.items()]:
            out |= {m for m in _NAMED.findall(text or "") if m != fid}
        for rd in recipes.RECIPES.values():
            if rd.file is not None:
                out |= blocks_in(rd.file.steps, files)
        for bid, b in files.items():
            out |= blocks_in(b.steps, files) - {bid}
        for a in self.config.automations.values():
            if a.recipe is None:
                out |= {k for k in _row_kinds(a.rows) if k in files}
        return out

    def in_use_error(self, names: list[str]) -> Exception:
        return BlockInUse(names)

    # ---- who uses it ---------------------------------------------------------------------------

    def recipes_using(self, block_id: str) -> list[str]:
        """The ids of the recipes in use whose steps use the block (through other blocks too)."""
        files = self.files()
        return sorted(rid for rid, rd in recipes.RECIPES.items()
                      if rd.file is not None and block_id in blocks_in(rd.file.steps, files))

    def blocks_using(self, block_id: str) -> list[str]:
        files = self.files()
        return sorted(bid for bid, b in files.items() if bid != block_id and block_id in blocks_in(b.steps, files))

    def users(self, block_id: str) -> list[str]:
        """The names of the recipes that use the block, then of the blocks that do, then of the
        automations whose own steps run it."""
        files = self.files()
        return ([recipes.RECIPES[rid].name for rid in self.recipes_using(block_id)]
                + [files[bid].name for bid in self.blocks_using(block_id)]
                + self.own_steps_using(block_id))

    def own_steps_using(self, block_id: str) -> list[str]:
        """The names of the automations that run the block in their own steps (no recipe)."""
        return sorted(a.name for a in self.config.automations.values()
                      if a.recipe is None and block_id in _row_kinds(a.rows))

    def automations_using(self, block_id: str) -> list[str]:
        """The ids of the automations that run the block: made from a recipe that uses it, or a
        state machine in their own steps."""
        using = set(self.recipes_using(block_id))
        return [aid for aid, a in self.config.automations.items()
                if (a.recipe is not None and a.recipe.id in using)
                or (a.recipe is None and block_id in _row_kinds(a.rows))]

    # ---- a version tried on its users -----------------------------------------------------------

    def trial(self, b: BlockFile) -> FileProblem | None:
        """Every recipe and block that uses the block read again with this version in its place,
        and the recipes built with each automation made from them (`apply.trial`). None when all
        do; else the first that can't, in words. Nothing changes: what was in use is put back."""
        before = dict(recipes.FILE_BLOCKS)
        files = {**self.files(), b.id: b}
        users_r = [rid for rid, rd in recipes.RECIPES.items()
                   if rd.file is not None and b.id in blocks_in(rd.file.steps, files)]
        users_b = [bid for bid, f in files.items() if bid != b.id and b.id in blocks_in(f.steps, files)]
        users_a = [a for a in self.config.automations.values() if a.recipe is None and b.id in row_blocks(a.rows)]
        if not users_r and not users_b and not users_a:
            return None
        from .recipes.fileformat import parse

        try:
            recipes.use_blocks(files)
            for bid in users_b:
                f = files[bid]
                got, found = parse_block(f.text, bid, {k: v for k, v in files.items() if k != bid})
                if got is None:
                    return self._cant(f"The block {f.name}", found)
            for rid in users_r:
                r = recipes.RECIPES[rid].file
                got, found = parse(r.text, rid)
                if got is None:
                    return self._cant(f"The recipe {r.name}", found)
                if (p := apply.trial(got, None, self.config.automations, self.config.house, self.config.engine)) is not None:
                    return self._cant(f"The recipe {r.name}", [p])
            for a in users_a:
                if (found := self._own_steps_problem(b, a.rows)) is not None:
                    return self._cant(f"The automation {a.name}", [found])
        except Exception as err:  # noqa: BLE001 - whatever fails, this version is the problem
            return FileProblem(1, f"{CANT_READ}: {type(err).__name__}: {err}.", retry=True)
        finally:
            recipes.use_blocks(before)
        return None

    @staticmethod
    def _own_steps_problem(b: BlockFile, rows) -> FileProblem | None:
        """An automation's own steps that run the block: a setting this version needs that the row
        doesn't give, or an outcome the row branches on that this version no longer has."""
        for row in rows:
            if row.kind == "block" and row.block == b.id:
                for i in b.inputs:
                    if i.default is None and not i.optional and row.settings.get(i.key) is None:
                        return FileProblem(1, f"needs “{i.key}” (in with:).")
                for outcome in row.branches:
                    if outcome not in b.outputs:
                        return FileProblem(1, f"“{outcome}” isn’t one of this block’s outputs: {', '.join(b.outputs)}.")
            for sub in row.branches.values():
                if (found := BlockBook._own_steps_problem(b, sub)) is not None:
                    return found
        return None

    @staticmethod
    def _cant(who: str, found: list[FileProblem]) -> FileProblem:
        first = next((p for p in found if p.severity == "error"), found[0])
        return FileProblem(1, f"{who} can’t use this version (line {first.line}: {first.text}) "
                              "Roomwise keeps the last good version.")

    # ---- loading -------------------------------------------------------------------------------

    async def async_load(self) -> None:
        """As My recipes load (never raises), and then the blocks that waited for another block."""
        await super().async_load()
        try:
            await self._settle()
        except Exception:  # noqa: BLE001 - My blocks never stop Roomwise from starting
            _LOGGER.exception("Roomwise: My blocks that use other blocks can't be read again")

    async def async_check(self) -> bool:
        """The files read again where they changed (never raises: a block is a Problem at worst);
        `on_change` after one that changed what is in use."""
        try:
            changed = await super().async_check()
            changed |= await self._settle()
        except Exception:  # noqa: BLE001 - the 30 s check goes on; the last good versions run
            _LOGGER.exception("Roomwise: My blocks can't be checked; they run as they last were")
            return False
        if changed:
            await self.on_change()
        return changed

    async def _settle(self) -> bool:
        """The blocks that waited for another block read again while any of them loads."""
        changed = False
        for _ in range(len(self.problems) + 1):
            if not await self.recheck_waiting():
                break
            changed = True
        return changed

    # ---- adding --------------------------------------------------------------------------------

    def _free_id(self, base: str, *, library: bool = True) -> str:
        """As `FileBook._free_id`, and never a built-in block's kind."""
        taken = {*self.mine, *self._mtimes, *self.texts, *self.problems, *blocks.BUILTIN,
                 *(self.library() if library else ())}
        fid, n = base, 2
        while fid in taken:
            fid, n = f"{base}_{n}", n + 1
        return fid

    async def async_new(self, name: str, kind: str) -> str:
        """A new block to start from: built from steps (a light on, given back as `done`), or a
        state machine (a sensor on and off)."""
        name = name.strip() or "New block"
        bid = self._free_id(_slug(name))
        head = f"block: {bid}\nname: {quoted(name)}\nkind: {kind}\nversion: 1\n"
        if kind == "steps":
            text = head + ("inputs:\n  lights: {type: lights, label: Lights}\noutputs: [done]\nsteps:\n"
                           "  - {id: \"1\", then: {light_on: $lights}}\n  - {id: \"2\", give: done}\n")
        else:
            text = head + ("inputs:\n  sensor: {type: sensor, label: Sensor}\noutputs: [started]\n"
                           "remember: {}\nstart: idle\nstates:\n  idle:\n    on:\n"
                           "      - {when: {sensor: $sensor, to: \"on\"}, go: running, give: started}\n"
                           "  running:\n    on:\n"
                           "      - {when: {sensor: $sensor, to: \"off\"}, for: 1 min, go: idle}\n")
        b, problems = parse_block(text, bid, self._known(bid))
        if b is None:
            raise ValueError(f"A new block can't be written: {problems[0].text}")
        await self._async_put(b, text, problems)
        return bid

    async def async_ensure(self, block_ids: Iterable[str]) -> list[str]:
        """Every Library block a recipe uses is in My blocks (copied under its own id): a Library
        update then reaches those recipes only when taken. A file already there is never written
        over; one that can't be written is passed over (the Library's runs, and a later start tries
        again). Returns the ids copied."""
        added = []
        for bid in sorted(set(block_ids)):
            if bid in self.mine or bid not in recipes.BLOCK_LIBRARY or self.has(bid):
                continue
            if await self.hass.async_add_executor_job(self.path(bid).exists):
                continue  # the owner's file, however it reads: never written over
            text = copy_text(recipes.BLOCK_LIBRARY[bid])
            b, problems = parse_block(text, bid, self._known(bid))
            if b is None:
                continue
            try:
                await self._async_put(b, text, problems)
            except OSError as err:
                _LOGGER.warning("Roomwise: %s.yaml can't be written to My blocks: %s", bid, err)
                continue
            added.append(bid)
        return added


async def _nothing() -> None:
    return None
