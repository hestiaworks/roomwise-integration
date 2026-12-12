"""My blocks as files (`block_book.BlockBook`): read, used, kept when broken, deleted or half-saved;
the Library added; Problems; loaded before My recipes."""

from __future__ import annotations

import pytest

from custom_components.roomwise import blocks, recipes
from custom_components.roomwise.block_book import BlockBook, blocks_in
from custom_components.roomwise.problems import block_file_problem
from custom_components.roomwise.recipes.fileformat import FileProblem, parse

from .blockbooks import (  # noqa: F401 - fixtures
    GOOD_TEXT, HALL_RECIPE, POWER, WASHER, put, problems_now, read, replace_line, rw_books, rw_books_running_washer,
    write)
from .blocktest import T0
from .conftest import config_storage, start

MY_BLOCK = """\
block: my_block
name: My block
kind: steps
inputs:
  lights: {type: lights, default: [], label: Lights}
outputs: [done]
steps:
  - {id: "on", then: {light_on: $lights}}
"""

USES_MY_BLOCK = """\
recipe: hall
name: Hall
inputs:
  sensor: {type: sensors, default: [], label: Sensor}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: hall.block, block: my_block}
"""

EDITED = GOOD_TEXT.replace("name: Appliance cycle (states)", "name: Washer cycle (states)")


async def test_my_blocks_folder_read_and_used(hass, rw_books):
    write(rw_books.blocks.path("my_block"), MY_BLOCK)
    assert await rw_books.blocks.async_check()
    assert "my_block" in recipes.FILE_BLOCKS and recipes.FILE_BLOCKS["my_block"].text == MY_BLOCK
    assert rw_books.blocks.mine["my_block"].name == "My block"
    assert rw_books.co.config.blocks_cache["my_block"] == MY_BLOCK


async def test_library_blocks_in_use_without_a_copy(hass, rw_books):
    assert set(recipes.FILE_BLOCKS) == {"cycle_states", "light_for_a_while"}
    assert recipes.FILE_BLOCKS["cycle_states"] is recipes.BLOCK_LIBRARY["cycle_states"]
    assert blocks.REGISTRY["cycle_states"].file is recipes.BLOCK_LIBRARY["cycle_states"]


async def test_my_copy_runs_over_the_librarys(hass, rw_books_running_washer):
    assert blocks.REGISTRY["cycle_states"].file.text == GOOD_TEXT
    assert recipes.FILE_BLOCKS["cycle_states"].from_ == ("cycle_states", 1)


async def test_broken_block_keeps_last_good(hass, rw_books_running_washer):
    rw = rw_books_running_washer
    write(rw.blocks.path("cycle_states"), "block: cycle_states\nstates: [oops")
    await rw.blocks.async_check()
    assert blocks.REGISTRY["cycle_states"].file.text == GOOD_TEXT
    await hass.async_block_till_done()
    found = [p for p in problems_now(hass) if p.title == "The Appliance cycle (states) block file has a problem"]
    assert found and found[0].detail.startswith("cycle_states.yaml, line 2:")
    assert "keep running the last good version" in found[0].detail
    assert rw.co.rows_of(rw.co.config.automations["washer"])  # Washer runs as it did


async def test_deleted_block_in_use_keeps_last_good(hass, rw_books_running_washer):
    rw = rw_books_running_washer
    rw.blocks.path("cycle_states").unlink()
    await rw.blocks.async_check()
    assert blocks.REGISTRY["cycle_states"].file.text == GOOD_TEXT and rw.blocks.problems["cycle_states"]
    assert rw.blocks.problems["cycle_states"][0].text.startswith("The file is gone.")


async def test_deleted_block_nobody_uses_is_forgotten(hass, rw_books):
    write(rw_books.blocks.path("my_block"), MY_BLOCK)
    await rw_books.blocks.async_check()
    rw_books.blocks.path("my_block").unlink()
    await rw_books.blocks.async_check()
    assert "my_block" not in rw_books.blocks.mine and "my_block" not in recipes.FILE_BLOCKS
    assert "my_block" not in rw_books.co.config.blocks_cache


@pytest.fixture
def failing_write(monkeypatch):
    import os

    def boom(*_a, **_k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "replace", boom)


async def test_failed_block_write_changes_nothing(hass, rw_books_running_washer, failing_write):
    rw = rw_books_running_washer
    with pytest.raises(OSError):
        await rw.blocks.async_save("cycle_states", EDITED)
    assert read(rw.blocks.path("cycle_states")) == GOOD_TEXT and rw.blocks.mine["cycle_states"].text == GOOD_TEXT
    assert not rw.blocks.path("cycle_states").with_name("cycle_states.yaml.tmp").exists()


async def test_add_library_block_twice_makes_a_second_id(hass, rw_books):
    assert await rw_books.blocks.async_add("light_for_a_while") == "light_for_a_while"
    assert await rw_books.blocks.async_add("light_for_a_while") == "light_for_a_while_2"
    second = rw_books.blocks.mine["light_for_a_while_2"]
    assert second.name == "Lights for a while 2" and second.from_ == ("light_for_a_while", 1)


async def test_a_new_block_never_takes_a_builtin_or_library_id(hass, rw_books):
    assert await rw_books.blocks.async_new("Direction", "states") == "direction_2"
    assert await rw_books.blocks.async_new("Light for a while", "steps") == "light_for_a_while_2"
    assert await rw_books.blocks.async_new("2 lamps", "steps") == "block_2_lamps"
    assert rw_books.blocks.mine["direction_2"].kind == "states" and "direction_2" in blocks.REGISTRY


async def test_blocks_load_before_recipes(hass, hass_storage, freezer):
    put(hass, "blocks", "my_block", MY_BLOCK)
    put(hass, "recipes", "hall", USES_MY_BLOCK)
    config_storage(hass_storage)
    freezer.move_to(T0)
    rt = await start(hass)
    assert "hall" not in rt.coordinator.book.problems and "hall" in rt.coordinator.book.mine


async def test_a_block_that_uses_another_loads_once_it_does(hass, hass_storage, freezer):
    put(hass, "blocks", "a_outer", "block: a_outer\nname: Outer\nkind: steps\noutputs: []\n"
                                   "steps:\n  - {id: in, block: z_inner}\n")
    put(hass, "blocks", "z_inner", MY_BLOCK.replace("my_block", "z_inner"))
    config_storage(hass_storage)
    freezer.move_to(T0)
    rt = await start(hass)
    assert {"a_outer", "z_inner"} <= set(rt.coordinator.block_book.mine) and not rt.coordinator.block_book.problems


async def test_a_version_that_breaks_a_recipe_using_it_is_a_problem(hass, rw_books_running_washer):
    rw = rw_books_running_washer
    write(rw.blocks.path("cycle_states"), GOOD_TEXT.replace("  power:", "  watts:").replace("$power", "$watts").replace("{power}", "{watts}"))
    await rw.blocks.async_check()
    await rw.co.async_check_recipes()
    assert rw.blocks.mine["cycle_states"].text == GOOD_TEXT
    p = rw.blocks.problems["cycle_states"][0]
    assert p.text.startswith("The recipe Washer cycle can’t use this version (line 7: Appliance cycle (states) has no "
                             "setting “power”.")


async def test_library_blocks_a_recipe_uses_are_copied(hass, hass_storage, freezer):
    put(hass, "recipes", "hall_light", HALL_RECIPE)
    config_storage(hass_storage)
    freezer.move_to(T0)
    rt = await start(hass)
    assert rt.coordinator.block_book.mine["light_for_a_while"].from_ == ("light_for_a_while", 1)
    assert "light_for_a_while" in rt.coordinator.config.blocks_cache


def test_block_file_problem_words():
    p = block_file_problem("cycle_states", "Appliance cycle (states)", [FileProblem(4, "There’s no state “runing”.")])
    assert (p.key, p.title) == ("block_file:cycle_states", "The Appliance cycle (states) block file has a problem")
    assert p.detail == ("cycle_states.yaml, line 4: There’s no state “runing”. The recipes that use it keep running "
                        "the last good version until the file is fixed.")
    assert block_file_problem("", "My blocks", [FileProblem(1, "Permission denied.")]).title == "My blocks can’t be read"
    assert block_file_problem("file:My Block.yaml", "My Block.yaml", [], False).title == \
        "A file in My blocks has a name Roomwise can’t use"


def test_blocks_in_follows_blocks_built_from_steps():
    outer = parse(USES_MY_BLOCK, "hall")  # needs my_block in use to read: so the steps by hand
    steps = ({"id": "x", "block": "outer"}, {"id": "y", "when": [], "branches": {"done": [{"id": "z", "block": "m"}]}})

    class F:
        def __init__(self, steps):
            self.steps = steps
    files = {"outer": F(({"id": "i", "block": "inner"},)), "inner": F(()), "m": F(()), "lonely": F(())}
    assert blocks_in(steps, files) == {"outer", "inner", "m"}
    assert outer is not None


def test_literal_lights_by_time_of_day_in_a_steps_block_is_refused():
    blk = parse  # noqa: F841 - read below with the block in use
    from custom_components.roomwise.recipes.blockfile import parse_block
    b = parse_block(MY_BLOCK.replace("type: lights,", "type: lights by time of day,").replace("default: []", "default: {}"),
                    "my_block", {})[0]
    assert b is not None
    saved = dict(recipes.FILE_BLOCKS)
    recipes.use_blocks({**saved, "my_block": b})
    try:
        text = USES_MY_BLOCK.replace("block: my_block}", "block: my_block, with: {lights: {evening: {dimmable: [light.a]}}}}")
        r, problems = parse(text, "hall")
        assert r is None and [p.text for p in problems if p.severity == "error"] == [
            "“lights” needs a setting of this recipe here, like $lights: lights by time of day written into with: "
            "lose their day, evening and night."]
    finally:
        recipes.use_blocks(saved)


def test_block_book_is_a_file_book():
    from custom_components.roomwise.filebook import FileBook
    from custom_components.roomwise.recipe_book import RecipeBook
    assert issubclass(BlockBook, FileBook) and issubclass(RecipeBook, FileBook)
    assert (BlockBook.FOLDER, BlockBook.cache_attr, BlockBook.dismissed_attr) == (
        ("roomwise", "blocks"), "blocks_cache", "dismissed_block_updates")


async def test_washer_runs_its_block(hass, rw_books_running_washer):
    rows = rw_books_running_washer.co.rows_of(rw_books_running_washer.co.config.automations["washer"])
    assert [(r.id, r.block) for r in rows if r.kind == "block"] == [("washer.cycle", "cycle_states")]
    assert WASHER.id == "washer" and POWER


async def test_block_deleted_while_home_assistant_was_down_keeps_last_good(hass, hass_storage, freezer):
    from .blockbooks import WASHER_RECIPE
    block = GOOD_TEXT.replace("block: cycle_states", "block: my_cycle").replace("from: {block: cycle_states, version: 1}\n", "")
    recipe = WASHER_RECIPE.replace("block: cycle_states", "block: my_cycle")
    put(hass, "recipes", "washer", recipe)
    config_storage(hass_storage, WASHER)
    hass_storage["roomwise"]["data"]["blocks_cache"] = {"my_cycle": block}
    hass_storage["roomwise"]["data"]["recipes_cache"] = {"washer": recipe}
    freezer.move_to(T0)
    rt = await start(hass)
    co = rt.coordinator
    assert co.block_book.mine["my_cycle"].text == block
    assert co.block_book.problems["my_cycle"][0].text.startswith("The file is gone.")
    assert "washer" in co.book.mine and "washer" not in co.book.problems
    assert blocks.REGISTRY["my_cycle"].file.text == block


async def test_a_check_that_raises_never_stops_roomwise(hass, rw_books_running_washer, monkeypatch):
    rw = rw_books_running_washer

    def boom(*_a, **_k):
        raise RuntimeError("a disk gone odd")
    monkeypatch.setattr(BlockBook, "_read_changed", boom)
    assert await rw.co.async_check_recipes() is False
    assert blocks.REGISTRY["cycle_states"].file.text == GOOD_TEXT
