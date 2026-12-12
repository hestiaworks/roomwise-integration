"""My recipes: files in the config folder, the last good version kept, Library updates."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.roomwise import recipe_book, runtime_of
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Row, Trigger, row_to_dict
from custom_components.roomwise.recipe_book import copy_text
from custom_components.roomwise.recipes import LIBRARY, RECIPES, new_from_recipe, rows_of
from custom_components.roomwise.recipes.compile import build_rows, makes_of, steps_of
from custom_components.roomwise.recipes.fileformat import parse

from .blocktest import T0
from .conftest import config_storage, start

HOUSE = HouseSettings()
STAIRS = replace(new_from_recipe("staircase", "stairs", {
    "bottom": "binary_sensor.bottom", "top": "binary_sensor.top", "lights": ["light.stairs"],
    "down_lights": ["light.below"]}, "Staircase lights"), enabled=True)
ROWS_BEFORE = rows_of(STAIRS, HOUSE)


def recipes_dir(hass) -> Path:
    return Path(hass.config.path("roomwise", "recipes"))


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def write(p: Path, text: str) -> None:
    p.write_text(text, encoding="utf-8")
    t = p.stat().st_mtime + 5  # a changed mtime, whatever the file system's resolution
    os.utime(p, (t, t))


def problems_now(hass) -> list:
    co = runtime_of(hass).coordinator
    return [SimpleNamespace(**p) for p in co.data["problems"]]


@pytest.fixture
async def rw_book(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    rt = await start(hass)
    return rt.coordinator.book


ORIGINAL_TEXT = copy_text(LIBRARY["staircase"])
EDITED_TEXT = ORIGINAL_TEXT.replace("name: Staircase", "name: Stairs")


@pytest.fixture
def failing_write(monkeypatch):
    def boom(src, dst):
        raise OSError("disk full")
    monkeypatch.setattr(recipe_book.os, "replace", boom)


@pytest.fixture
def library_v2(monkeypatch, rw_book):
    """The Library's staircase one version above the My copy, with one more setting."""
    lib = LIBRARY["staircase"]
    mine = rw_book.mine["staircase"].from_[1]
    text = lib.text.replace(f"version: {lib.version}", f"version: {mine + 1}").replace(
        "inputs:\n", "inputs:\n  extra_s:          {type: seconds, default: 5, label: Extra, section: stairs}\n", 1)
    v2, problems = parse(text, "staircase")
    assert v2 is not None, problems
    monkeypatch.setitem(LIBRARY, "staircase", v2)
    return v2


# --- the first start of 0.2 ---------------------------------------------------------------

async def test_first_start_copies_used_recipes(hass, hass_storage, freezer):
    from .test_upgrade import USED_IN_FIXTURE, load_fixture, saved_at

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1"))
    rw = await start(hass)
    assert sorted(p.stem for p in recipes_dir(hass).glob("*.yaml")) == sorted(USED_IN_FIXTURE)
    assert parse(read(recipes_dir(hass) / "staircase.yaml"), "staircase")[0].from_ == (
        "staircase", LIBRARY["staircase"].version)
    assert rw.config.recipes_added is True
    assert hass_storage["roomwise"]["data"]["recipes_cache"]["staircase"] == read(recipes_dir(hass) / "staircase.yaml")


def test_copy_keeps_the_library_text_and_adds_from():
    text = copy_text(LIBRARY["staircase"])
    r, problems = parse(text, "staircase")
    assert r is not None and not [p for p in problems if p.severity == "error"]
    assert r.from_ == ("staircase", LIBRARY["staircase"].version) and r.steps == LIBRARY["staircase"].steps
    comments = [x for x in LIBRARY["staircase"].text.splitlines() if x.lstrip().startswith("#")]
    assert comments and all(x in text.splitlines() for x in comments)  # kept as the Library wrote them


async def test_a_new_automation_from_the_library_copies_its_recipe(hass, rw_book):
    co = runtime_of(hass).coordinator
    assert "fan" not in rw_book.mine and "fan" in RECIPES  # listed for a new automation
    await co.async_put_automation(new_from_recipe("fan", None, {}, "Bath fan"))
    assert "fan" in rw_book.mine and (recipes_dir(hass) / "fan.yaml").exists()


# --- the last good version ----------------------------------------------------------------

async def test_broken_file_keeps_last_good(hass, rw_book):
    write(rw_book.path("staircase"), "recipe: staircase\ninputs: [oops")
    await runtime_of(hass).coordinator.async_check_recipes()
    assert rows_of(STAIRS, HOUSE) == ROWS_BEFORE and rw_book.problems["staircase"][0].line == 2
    found = [p for p in problems_now(hass) if p.title == "The Staircase recipe file has a problem"]
    assert found and found[0].detail.startswith("staircase.yaml, line 2:")


async def test_broken_file_at_start_runs_the_cached_text(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    hass_storage["roomwise"]["data"]["recipes_cache"] = {"staircase": ORIGINAL_TEXT}
    recipes_dir(hass).mkdir(parents=True)
    write(recipes_dir(hass) / "staircase.yaml", "recipe: staircase\nname: [")
    freezer.move_to(T0)
    rt = await start(hass)
    assert rt.coordinator.rows_of(rt.config.automations[STAIRS.id]) == ROWS_BEFORE
    assert rt.coordinator.book.problems["staircase"][0].line == 2
    assert read(recipes_dir(hass) / "staircase.yaml") == "recipe: staircase\nname: ["  # the owner's text stays


async def test_fixed_file_is_taken_and_the_problem_goes(hass, rw_book):
    co = runtime_of(hass).coordinator
    write(rw_book.path("staircase"), "recipe: staircase\ninputs: [oops")
    await co.async_check_recipes()
    write(rw_book.path("staircase"), EDITED_TEXT)
    assert await co.async_check_recipes() is True
    assert rw_book.mine["staircase"].name == "Stairs" and "staircase" not in rw_book.problems
    assert not [p for p in problems_now(hass) if p.key == "recipe_file:staircase"]


async def test_missing_file_keeps_last_good(hass, rw_book):
    rw_book.path("staircase").unlink()
    await runtime_of(hass).coordinator.async_check_recipes()
    assert rows_of(STAIRS, HOUSE) == ROWS_BEFORE
    assert rw_book.problems["staircase"][0].text.startswith("The file is gone")


async def test_unused_file_deleted_is_forgotten(hass, rw_book):
    rid = await rw_book.async_add("watchdog")
    rw_book.path(rid).unlink()
    await rw_book.async_check()
    assert rid not in rw_book.mine and rid not in rw_book.config.recipes_cache and rid not in rw_book.problems


async def test_failed_write_changes_nothing(hass, rw_book, failing_write):
    with pytest.raises(OSError):
        await rw_book.async_save("staircase", EDITED_TEXT)
    assert read(rw_book.path("staircase")) == ORIGINAL_TEXT and rw_book.mine["staircase"].text == ORIGINAL_TEXT
    assert not list(recipes_dir(hass).glob("*.tmp"))


async def test_text_with_a_problem_is_not_written(hass, rw_book):
    problems = await rw_book.async_save("staircase", "recipe: staircase\nname: X\nsteps: nope\n")
    assert problems and read(rw_book.path("staircase")) == ORIGINAL_TEXT


def test_reserved_automation_name_is_refused():
    text = ('recipe: x\nname: X\ninputs:\n  automation_name: {type: text}\n'
            'steps:\n  - {id: x.1, when: [{sensor: binary_sensor.a, to: "on"}]}\n')
    r, problems = parse(text, "x")
    assert r is None and problems[0].line == 4 and "always the automation’s own name" in problems[0].text


# --- Add, New ---------------------------------------------------------------------------------

async def test_add_twice_makes_a_second_id(hass, rw_book):
    assert await rw_book.async_add("watchdog") == "watchdog"
    assert await rw_book.async_add("watchdog") == "watchdog_2"
    assert rw_book.mine["watchdog_2"].from_ == ("watchdog", LIBRARY["watchdog"].version)
    assert rw_book.mine["watchdog_2"].name == f"{LIBRARY['watchdog'].name} 2"


async def test_new_from_scratch_and_from_steps(hass, rw_book):
    rid = await rw_book.async_new("Hall light")
    assert rid == "hall_light" and rw_book.mine[rid].steps[0]["id"] == "hall_light.1"
    rows = (Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.a", to="on", from_="off"),)),)
    rid2 = await rw_book.async_new("Mine", rows + ROWS_BEFORE[1:])
    assert build_rows(rw_book.mine[rid2], {}, HOUSE) == rows + ROWS_BEFORE[1:]


def test_steps_of_builds_the_same_rows_for_every_library_recipe():
    from .test_recipe_golden import GOLDEN

    for rid, rec in GOLDEN.items():
        for case in rec["cases"]:
            rows = RECIPES[rid].build(case["form"], HOUSE)
            # the helpers as built too (`makes_of`): a file written from rows has its values filled in
            r = replace(LIBRARY[rid], inputs=(), steps=tuple(steps_of(rows)), makes=makes_of(rows), words={})
            again = build_rows(r, {}, HOUSE)
            made = [x for x in rows if not (x.kind == "makes" and x.settings.get("enabled") is False)]
            assert [row_to_dict(x) for x in again] == [row_to_dict(x) for x in made], (rid, case["form"])


# --- updates ---------------------------------------------------------------------------------

async def test_update_available_and_take_it(hass, rw_book, library_v2):
    u = rw_book.updates()["staircase"]
    assert (u.mine, u.library) == (library_v2.version - 1, library_v2.version) and u.changes
    assert "New setting: Extra" in u.changes and "+  extra_s:" in u.diff and u.lost == ()
    await rw_book.async_take_update("staircase")
    assert rw_book.mine["staircase"].from_ == ("staircase", library_v2.version) and "staircase" not in rw_book.updates()


async def test_keep_mine_until_a_newer_one(hass, rw_book, library_v2, monkeypatch):
    await rw_book.async_keep_mine("staircase")
    assert "staircase" not in rw_book.updates()
    monkeypatch.setitem(LIBRARY, "staircase", replace(library_v2, version=library_v2.version + 1))
    assert rw_book.updates()["staircase"].library == library_v2.version + 1


async def test_settings_the_owner_added_are_listed_as_lost(hass, rw_book, library_v2):
    mine = read(rw_book.path("staircase")).replace(
        "inputs:\n", "inputs:\n  my_own:           {type: seconds, default: 9, label: My own, section: stairs}\n", 1)
    assert not [p for p in await rw_book.async_save("staircase", mine) if p.severity == "error"]
    assert rw_book.updates()["staircase"].lost == ("My own",)


def test_importing_reads_no_files():
    """The Library is read by `ensure_library` (in the executor), never while importing."""
    import subprocess
    import sys

    code = ("import custom_components.roomwise.recipes as r, custom_components.roomwise.recipe_book; "
            "assert not r.LIBRARY and not r.RECIPES; r.ensure_library(); assert r.RECIPES['staircase'].file is r.LIBRARY['staircase']")
    root = Path(__file__).parent.parent
    assert subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True).returncode == 0


# ---- files that failed for a reason outside their text are read again (0.3) ---------------------

BROKEN_TEXT = "recipe: staircase\ninputs: [oops"


@pytest.fixture
def trial_raises_once(monkeypatch):
    real, calls = recipe_book.apply.trial, []

    def trial(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("not ready yet")
        return real(*args, **kwargs)
    monkeypatch.setattr(recipe_book.apply, "trial", trial)


def count_reads(book):
    """How many files the book reads from now on."""
    seen, real = [], book._read

    def counting(ids):
        ids = list(ids)
        seen.extend(ids)
        return real(ids)
    book._read = counting
    return lambda: len(seen)


async def test_file_that_failed_once_is_read_again(hass, rw_book, trial_raises_once):
    write(rw_book.path("staircase"), EDITED_TEXT)
    await rw_book.async_check()
    assert rw_book.problems["staircase"][0].retry
    await rw_book.async_check()  # same mtime: read again all the same
    assert "staircase" not in rw_book.problems


async def test_text_problem_waits_for_a_change(hass, rw_book):
    write(rw_book.path("staircase"), BROKEN_TEXT)
    await rw_book.async_check()
    assert not rw_book.problems["staircase"][0].retry
    reads = count_reads(rw_book)
    await rw_book.async_check()
    assert reads() == 0


class _StubBlock:
    outcomes = ("done",)

    def __init__(self, kind: str) -> None:
        self.kind = kind

    def watches(self, settings):
        return frozenset()

    def step(self, settings, memory, inp, ctx):
        from custom_components.roomwise.blocks.base import Result
        return Result(memory=memory)

    def live(self, settings, memory, ctx):
        return {"live": "", "live_sub": ""}


class StubBlockBook:
    """A stand-in for My blocks (Task 12 brings the real one): a file in the blocks folder is a
    block of that id; a check registers the new ones and tells whoever listens."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.changed: list = []  # async callables, awaited after a check that changed something
        self.kinds: set[str] = set()

    def path(self, block_id: str) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        return self.folder / f"{block_id}.yaml"

    async def async_check(self) -> bool:
        from custom_components.roomwise import blocks
        found = {p.stem for p in self.folder.glob("*.yaml")} if self.folder.is_dir() else set()
        new = found - self.kinds
        for kind in new:
            blocks.register(_StubBlock(kind))
        self.kinds |= new
        if new:
            for cb in self.changed:
                await cb()
        return bool(new)


@pytest.fixture
async def rw_books(hass, rw_book):
    from custom_components.roomwise import blocks
    stub = StubBlockBook(Path(hass.config.path("roomwise", "blocks")))
    stub.changed.append(rw_book.recheck_waiting)
    yield SimpleNamespace(recipes=rw_book, blocks=stub)
    for kind in stub.kinds:
        blocks.REGISTRY.pop(kind, None)


USES_MY_BLOCK = ("recipe: hall\nname: Hall\ninputs:\n  sensor: {type: sensors, default: [], label: Sensor}\n"
                 "steps:\n  - {id: hall.when, when: [{sensor: $sensor, to: \"on\"}]}\n"
                 "  - {id: hall.block, block: my_block}\n")
MY_BLOCK = "block: my_block\n"


def test_an_unknown_block_is_a_problem_that_waits():
    r, problems = parse(USES_MY_BLOCK, "hall")
    assert r is None
    assert [(p.text.startswith("There is no “my_block” block"), p.retry) for p in problems if p.severity == "error"] \
        == [(True, True)]


async def test_recipe_waiting_for_its_block_loads_when_it_does(hass, rw_books):
    write(rw_books.recipes.path("hall"), USES_MY_BLOCK)
    await rw_books.recipes.async_check()
    assert rw_books.recipes.problems["hall"][0].retry
    write(rw_books.blocks.path("my_block"), MY_BLOCK)
    await rw_books.blocks.async_check()
    assert "hall" not in rw_books.recipes.problems and "hall" in rw_books.recipes.mine
