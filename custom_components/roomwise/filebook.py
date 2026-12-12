"""A folder of files Roomwise runs: My recipes (`recipe_book.RecipeBook`) and My blocks
(`block_book.BlockBook`) share these mechanics.

Every file is read in the executor (never on the event loop). A file that reads (and builds)
becomes what runs, and its text is kept in the store (the subclass's `cache_attr`): the last good
text. A file that is broken, or gone while something still uses it, never stops or changes what
runs — the last good version keeps running and `problems` names the file and line. A file nobody
uses that is deleted is forgotten.

Saving writes `<id>.yaml.tmp` and then replaces the file, so a failed write leaves the old one;
only text that reads and builds is written. Files are checked for changes by their mtime
(`async_check`, every 30 s and after every save on the page). A changed file whose id already
runs waits in `incoming` until the coordinator takes it (`adopt`).

A My copy of a Library file (`from: {<head>: id, version: n}`) whose version is below the
Library's has an update (`updates`). "Take it" writes the Library's text; "Keep mine" records the
version passed over (the subclass's `dismissed_attr`), until the Library has a newer one.

Subclass hooks: `FOLDER`, `ID`, `HEAD` (the file's first key), `MISSING`, `cache_attr`,
`dismissed_attr`, `library()`, `parse(text, id)` (as a file that runs is read: errors only in its
words keep its steps), `check(text, id)` (as Save takes it), `check_running(text, id)`,
`copy_text(lib, id, name)`, `compare(mine, lib)`, `use()`, `users(id)`, `in_use()` and
`in_use_error(names)`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .recipes.fileformat import CANT_READ, FileProblem
from .store import ConfigStore

_LOGGER = logging.getLogger(__name__)

SUFFIX = ".yaml"

Found = dict[str, tuple[str | None, float | None, str | None]]  # id → (text, mtime, why it can't be read)


@dataclass(frozen=True)
class Update:
    recipe_id: str   # the My copy's id (a recipe's or a block's)
    mine: int        # the Library version this copy was taken from
    library: int     # the Library's version now
    changes: tuple[str, ...]   # what changed, in words
    diff: str        # this file → the Library's, as a unified text diff
    lost: tuple[str, ...]      # settings in this copy the Library's doesn't have (taking it drops them)


def quoted(text: str) -> str:
    """A YAML scalar that reads back as this text (a JSON string is one)."""
    return json.dumps(text, ensure_ascii=False)


def copy_text_of(lib: Any, head: str, new_id: str, name: str | None, dump: Callable[[Any], str],
                 parse: Callable[[str, str], tuple[Any, list]]) -> str:
    """The Library file's text as a My copy: `<head>:` the copy's id, `from:` the Library's id and
    version, the rest (comments too) as the Library wrote it."""
    lines = lib.text.splitlines() if lib.text else dump(lib).splitlines()
    out: list[str] = []
    placed = False
    for line in lines:
        if line.startswith("from:"):
            continue  # a Library file has none; never two
        if line.startswith(f"{head}:"):
            line = f"{head}: {new_id}"
        elif name is not None and line.startswith("name:"):
            line = f"name: {quoted(name)}"
        out.append(line)
        if not placed and line.startswith("version:"):
            out.append(f"from: {{{head}: {lib.id}, version: {lib.version}}}")
            placed = True
    text = "\n".join(out) + "\n"
    if placed and parse(text, new_id)[0] is not None:
        return text
    return dump(replace(lib, id=new_id, name=name or lib.name, from_=(lib.id, lib.version)))


class FileBook:
    FOLDER: tuple[str, ...] = ()
    ID = re.compile(r"[a-z0-9_]+")
    HEAD = ""          # "recipe" | "block"
    WHAT = "file"      # in words: "recipe" | "block"
    MISSING = ""       # a used file gone: what its problem says
    cache_attr = ""    # the ConfigStore map of last good texts
    dismissed_attr = ""  # the ConfigStore map of Library versions "Keep mine" passed over

    def __init__(self, hass: HomeAssistant, config: ConfigStore) -> None:
        self.hass = hass
        self.config = config
        self.mine: dict[str, Any] = {}
        self.problems: dict[str, list[FileProblem]] = {}
        self.texts: dict[str, str] = {}  # id → its file's text as last read (a broken one too)
        self._mtimes: dict[str, float] = {}  # id → the mtime of the file as last read
        self.incoming: dict[str, Any] = {}  # a changed file that reads and builds, not taken yet
        self.folder_error: str | None = None  # why the folder can't be read, if it can't
        self.bad_names: list[str] = []  # files in the folder whose name isn't an id: passed over
        # a check reads in the executor and takes on the loop; a removal waits for it (and it for a
        # removal), so a file read just before it was deleted never comes back
        self._lock = asyncio.Lock()

    # ---- hooks ---------------------------------------------------------------------------------

    @property
    def cache(self) -> dict[str, str]:
        return getattr(self.config, self.cache_attr)

    @property
    def dismissed(self) -> dict[str, int]:
        return getattr(self.config, self.dismissed_attr)

    def library(self) -> Mapping[str, Any]:
        raise NotImplementedError

    def ensure_library(self) -> None:
        """Executor: the Library read (once)."""

    def parse(self, text: str, file_id: str) -> tuple[Any, list[FileProblem]]:
        raise NotImplementedError

    def check(self, text: str, file_id: str) -> tuple[Any, list[FileProblem]]:
        raise NotImplementedError

    def check_running(self, text: str, file_id: str) -> tuple[Any, list[FileProblem]]:
        return self.check(text, file_id)

    def copy_text(self, lib: Any, file_id: str | None = None, name: str | None = None) -> str:
        raise NotImplementedError

    def compare(self, mine: Any, lib: Any) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
        raise NotImplementedError

    def use(self) -> None:
        raise NotImplementedError

    def users(self, file_id: str) -> list[str]:
        raise NotImplementedError

    def in_use(self) -> set[str]:
        """The ids something runs now: one of them gone keeps its last good version."""
        raise NotImplementedError

    def in_use_error(self, names: list[str]) -> Exception:
        raise NotImplementedError

    def _upgrade_files(self, found: Found) -> Found:
        """Executor, at the start: the files as read, some written again (a subclass's upgrade)."""
        return found

    def _upgrade_cache(self) -> bool:
        return False

    # ---- where ---------------------------------------------------------------------------

    @property
    def folder(self) -> Path:
        return Path(self.hass.config.path(*self.FOLDER))

    def path(self, file_id: str) -> Path:
        if not self.ID.fullmatch(file_id):
            raise ValueError(f"Not a {self.WHAT} id: {file_id!r}")
        return self.folder / f"{file_id}{SUFFIX}"

    # ---- reading -----------------------------------------------------------------------------

    def _files(self) -> dict[str, float]:
        """Executor: each file's mtime. A file gone between the listing and its stat is passed over
        (an editor that saves by delete-and-rename); the folder itself unreadable raises OSError."""
        if not self.folder.is_dir():
            self.bad_names = []
            return {}
        out: dict[str, float] = {}
        bad: list[str] = []
        for p in self.folder.glob(f"*{SUFFIX}"):
            try:
                if not p.is_file():
                    continue
                if not self.ID.fullmatch(p.stem):  # "staircase copy.yaml": named, never read
                    bad.append(p.name)
                    continue
                out[p.stem] = p.stat().st_mtime
            except FileNotFoundError:
                continue
        self.bad_names = sorted(bad)
        return out

    def _scan(self) -> dict[str, float]:
        return self._files()

    def _read(self, ids: Iterable[str]) -> Found:
        """Executor: {id: (text, mtime, why it can't be read)}; (None, None, None) for a file gone.
        A file that isn't UTF-8 comes back with its odd bytes replaced, so the page can show it."""
        out: Found = {}
        for fid in ids:
            if not self.ID.fullmatch(fid):
                continue  # never a file of ours (a store written by hand)
            p = self.path(fid)
            try:
                raw = p.read_bytes()
                mtime = p.stat().st_mtime
            except FileNotFoundError:
                out[fid] = (None, None, None)
                continue
            except OSError as err:
                out[fid] = (self.texts.get(fid, ""), None, f"it can’t be opened ({err.strerror or err})")
                continue
            try:
                out[fid] = (raw.decode("utf-8"), mtime, None)
            except UnicodeDecodeError:
                out[fid] = (raw.decode("utf-8", errors="replace"), mtime,
                            "it isn’t UTF-8 text (save it as UTF-8 in your editor)")
        return out

    def _read_changed(self) -> Found:
        """Executor: the files whose mtime differs from the last read, and the ones gone. A folder
        that can't be read changes nothing (`folder_error` says why)."""
        try:
            now = self._scan()
        except OSError as err:
            self.folder_error = str(err.strerror or err)
            return {}
        self.folder_error = None
        changed = [fid for fid, t in now.items() if self._mtimes.get(fid) != t]  # a retry has no mtime
        gone = [fid for fid in {*self._mtimes, *self.mine} if fid not in now]
        return self._read([*changed, *gone])

    async def async_load(self) -> None:
        """Every file read (and every one the store remembers that has no file), then used. A file
        changed since Roomwise last ran is not taken here: the cached version runs and the new one
        waits in `incoming` for the coordinator's start, which takes it as a live edit is taken."""
        def read_all():
            self.ensure_library()
            try:
                now = self._scan()
            except OSError as err:
                self.folder_error = str(err.strerror or err)
                now = {}
            found = self._read({*now, *self.cache}) if not self.folder_error else {}
            return self._upgrade_files(found)

        try:
            found = await self.hass.async_add_executor_job(read_all)
            cache = self.cache
            upgraded = self._upgrade_cache()
            for fid, (text, _mtime, _err) in found.items():
                if text is not None and fid in cache and cache[fid] != text:
                    if (r := self.parse(cache[fid], fid)[0]) is not None:
                        self.mine[fid] = r
            if self.folder_error:  # nothing read: what the store remembers runs
                for fid, text in cache.items():
                    if (r := self.parse(text, fid)[0]) is not None:
                        self.mine[fid] = r
            if self._take(found) or upgraded:
                await self.config.async_save()
        except Exception as err:  # noqa: BLE001 - My files never stop Roomwise from starting
            _LOGGER.exception("Roomwise: %s can't be read; they run as they last were", "/".join(self.FOLDER))
            self.folder_error = f"{type(err).__name__}: {err}"
            for fid, text in self.cache.items():  # what the store remembers runs
                if fid not in self.mine and (r := self.parse(text, fid)[0]) is not None:
                    self.mine[fid] = r
        self.use()

    async def async_check(self) -> bool:
        """The files read again where they changed (mtime); True when any file in use, any file's
        problems, or what waits in `incoming` changed."""
        async with self._lock:
            had_error = self.folder_error
            found = await self.hass.async_add_executor_job(self._read_changed)
            if not found:
                return had_error != self.folder_error
            return await self._take_found(found)

    async def _take_found(self, found: Found) -> bool:
        before, problems = dict(self.mine), {k: list(v) for k, v in self.problems.items()}
        incoming = dict(self.incoming)
        if self._take(found):
            await self.config.async_save()
        self.use()
        return self.mine != before or self.problems != problems or self.incoming != incoming

    def _take(self, found: Found) -> bool:
        """The texts read, taken in; True when the store's cache changed. A new version of a file
        that already runs is not taken here: it waits in `incoming` (`adopt`). Nothing a file holds
        raises out of here."""
        changed = False
        for fid, (text, mtime, error) in found.items():
            try:
                changed |= self._take_one(fid, text, error)
            except Exception as err:  # noqa: BLE001 - one file never stops the others
                _LOGGER.exception("Roomwise: %s%s can't be taken", fid, SUFFIX)
                self.incoming.pop(fid, None)
                self._fallback(fid, [FileProblem(1, f"{CANT_READ}: {type(err).__name__}: {err}.", retry=True)])
            if mtime is not None and not self.waits(fid):
                self._mtimes[fid] = mtime
            else:
                self._mtimes.pop(fid, None)
        return changed

    def _take_one(self, fid: str, text: str | None, error: str | None) -> bool:
        cache = self.cache
        if text is None:  # gone
            self.incoming.pop(fid, None)
            if fid in self.in_use() and fid in cache:
                self.texts[fid] = cache[fid]
                self._fallback(fid, [FileProblem(1, self.MISSING)])
                return False
            self.mine.pop(fid, None)
            self.problems.pop(fid, None)
            self.texts.pop(fid, None)
            return cache.pop(fid, None) is not None
        self.texts[fid] = text
        if error is not None:
            self.incoming.pop(fid, None)
            self._fallback(fid, [FileProblem(1, f"{CANT_READ}: {error}.", retry=True)])
            return False
        r, problems = self.check_running(text, fid)
        if r is None:
            self.incoming.pop(fid, None)
            self._fallback(fid, problems)
            return False
        self._set_problems(fid, problems)
        old = self.mine.get(fid)
        if old is not None and old.text != text:
            self.incoming[fid] = r  # the coordinator takes it (`adopt`) once nothing is mid-way
            return False
        self.incoming.pop(fid, None)
        self.mine[fid] = r
        if cache.get(fid) != text:
            cache[fid] = text
            return True
        return False

    def waits(self, fid: str) -> bool:
        """The file failed for a reason outside its text (it couldn't be opened, a block it uses isn't
        loaded yet, checking it raised): every error it has is a `retry` one. Its mtime is not kept,
        so the next check reads it again, until it loads."""
        errors = [p for p in self.problems.get(fid, ()) if p.severity == "error"]
        return bool(errors) and all(p.retry for p in errors)

    async def recheck_waiting(self) -> bool:
        """Every file that waits (`waits`) read again now — called when My blocks change, so a file
        that waited for its block loads at once. True when anything changed (as `async_check`)."""
        async with self._lock:
            ids = [fid for fid in self.problems if self.waits(fid)]
            if not ids:
                return False
            found = await self.hass.async_add_executor_job(self._read, ids)
            return await self._take_found(found)

    def adopt(self, fid: str) -> Any:
        """The new version waiting in `incoming` taken: it runs, and it is the last good text now
        (the caller saves the config store)."""
        r = self.incoming.pop(fid)
        self.mine[fid] = r
        self.cache[fid] = r.text
        self.use()
        return r

    def _fallback(self, fid: str, problems: list[FileProblem]) -> None:
        """The file can't be used: the last good text keeps running (if there is one)."""
        self.problems[fid] = list(problems)
        if fid in self.mine:
            return
        good = self.cache.get(fid)
        r = self.parse(good, fid)[0] if good is not None else None
        if r is not None:
            self.mine[fid] = r

    def _set_problems(self, fid: str, problems: list[FileProblem]) -> None:
        if problems:
            self.problems[fid] = list(problems)
        else:
            self.problems.pop(fid, None)

    def broken(self) -> dict[str, list[FileProblem]]:
        """The files that can't be used now (errors only), by id."""
        return {fid: [p for p in ps if p.severity == "error"]
                for fid, ps in self.problems.items() if any(p.severity == "error" for p in ps)}

    # ---- writing -------------------------------------------------------------------------------

    def _write(self, fid: str, text: str) -> float:
        """Executor: written beside the file first, then put in its place."""
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.path(fid)
        tmp = path.with_name(path.name + ".tmp")
        try:
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        return path.stat().st_mtime

    async def _async_put(self, r: Any, text: str, problems: list[FileProblem]) -> None:
        mtime = await self.hass.async_add_executor_job(self._write, r.id, text)
        self._mtimes[r.id] = mtime
        self.incoming.pop(r.id, None)
        self.mine[r.id] = r
        self.texts[r.id] = text
        self._set_problems(r.id, problems)
        self.cache[r.id] = text
        await self.config.async_save()
        self.use()

    async def async_save(self, fid: str, text: str) -> list[FileProblem]:
        """Written only when it reads and builds (else nothing changes and its problems come back);
        a failed write raises and changes nothing."""
        r, problems = self.check(text, fid)
        if r is None:
            return problems
        await self._async_put(r, text, problems)
        return problems

    def _free_id(self, base: str, *, library: bool = True) -> str:
        """`base`, or `base_2`, `_3`… — never one of mine, nor (`library`) a Library file's: a new
        one called "Motion light" must not stand in for the Library's motion light."""
        # a file that waits (no mtime kept) or doesn't read is still a file: never written over
        taken = {*self.mine, *self._mtimes, *self.texts, *self.problems, *(self.library() if library else ())}
        fid, n = base, 2
        while fid in taken:
            fid, n = f"{base}_{n}", n + 1
        return fid

    async def async_add(self, library_id: str) -> str:
        """A copy of the Library file in mine; a second copy gets `<id>_2` (named "<name> 2")."""
        lib = self.library()[library_id]
        fid = self._free_id(library_id, library=False)
        name = None if fid == library_id else f"{lib.name} {fid.rsplit('_', 1)[1]}"
        text = self.copy_text(lib, fid, name)
        r, problems = self.parse(text, fid)
        await self._async_put(r, text, problems)
        return fid

    # ---- removing ------------------------------------------------------------------------------

    def has(self, fid: str) -> bool:
        """One of mine: it runs, or its file was read (a broken one too)."""
        return fid in self.mine or fid in self.texts or fid in self._mtimes

    def _unlink(self, fid: str) -> None:
        """Executor: the file (and a half-written one beside it) deleted."""
        path = self.path(fid)
        path.unlink(missing_ok=True)
        path.with_name(path.name + ".tmp").unlink(missing_ok=True)

    async def async_remove(self, fid: str) -> None:
        """Out of mine: its file deleted (in the executor) and forgotten here and in the store's
        cache. Raises `in_use_error` while anything uses it: nothing changes. The Library's file of
        the same id (if any) is what runs again."""
        async with self._lock:
            if names := self.users(fid):
                raise self.in_use_error(names)
            await self.hass.async_add_executor_job(self._unlink, fid)
            for held in (self.mine, self.texts, self.problems, self.incoming, self._mtimes):
                held.pop(fid, None)
            self.cache.pop(fid, None)
            self.dismissed.pop(fid, None)
            await self.config.async_save()
            self.use()

    # ---- updates -----------------------------------------------------------------------------

    def updates(self) -> dict[str, Update]:
        """The My copies the Library has improved since, unless "Keep mine" passed that version over."""
        out: dict[str, Update] = {}
        for fid, r in self.mine.items():
            if r.from_ is None or (lib := self.library().get(r.from_[0])) is None:
                continue
            if lib.version <= r.from_[1] or self.dismissed.get(fid, 0) >= lib.version:
                continue
            changes, diff, lost = self.compare(r, lib)
            out[fid] = Update(fid, r.from_[1], lib.version, changes, diff, lost)
        return out

    def update_text(self, fid: str) -> str:
        """The text "Take it" writes: the Library's, under this copy's id and name."""
        r = self.mine[fid]
        lib = self.library()[r.from_[0]]
        return self.copy_text(lib, fid, r.name if r.name != lib.name else None)

    async def async_take_update(self, fid: str) -> None:
        """The Library's version written (the coordinator also moves what uses it; this is the file
        alone)."""
        await self.async_save(fid, self.update_text(fid))
        await self.async_take_update_done(fid)

    async def async_take_update_done(self, fid: str) -> None:
        if self.dismissed.pop(fid, None) is not None:
            await self.config.async_save()

    async def async_keep_mine(self, fid: str) -> None:
        r = self.mine[fid]
        self.dismissed[fid] = self.library()[r.from_[0]].version
        await self.config.async_save()
