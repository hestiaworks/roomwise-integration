"""Re-review N1: a file in My recipes whose name isn't a recipe id (a Finder copy "staircase
copy.yaml", "Stairs.yaml") is passed over and named in a Problem; it never stops the checks, and
Roomwise never writes over a file the owner has in My recipes."""
from __future__ import annotations

from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0
from .conftest import config_storage, reload, start
from .test_recipe_book import STAIRS, problems_now, read, recipes_dir, write

MOTION = new_from_recipe("motion_light", None, {"sensors": ["binary_sensor.fixture_hall_presence"]}, "Hall light")


def _name_problems(hass):
    return [p for p in problems_now(hass) if p.key.startswith("recipe_name:")]


async def test_a_bad_file_name_is_skipped_and_named(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    p = co.book.path("staircase")
    mine = read(p).replace("name: Staircase", "name: My stairs", 1)
    write(p, mine)
    await co.async_check_recipes()
    (recipes_dir(hass) / "staircase copy.yaml").write_text(mine, encoding="utf-8")
    (recipes_dir(hass) / "Stairs.yaml").write_text(mine, encoding="utf-8")
    await co.async_check_recipes()                       # never raises
    found = _name_problems(hass)
    assert {p.key for p in found} == {"recipe_name:staircase copy.yaml", "recipe_name:Stairs.yaml"}
    copy = next(p for p in found if p.key.endswith("copy.yaml"))
    assert copy.detail.startswith("staircase copy.yaml:") and "small letters, digits and _" in copy.detail
    write(p, mine.replace("My stairs", "Our stairs"))    # a live edit beside it is still taken
    await co.async_check_recipes()
    assert co.book.mine["staircase"].name == "Our stairs" and not co.book.folder_error


async def test_an_edited_recipe_survives_a_restart_beside_a_bad_file_name(hass, hass_storage, freezer):
    config_storage(hass_storage, MOTION)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    p = co.book.path("motion_light")
    edited = read(p).replace("name: Motion light", "name: My hall light", 1)
    write(p, edited)
    await co.async_check_recipes()
    assert co.book.mine["motion_light"].name == "My hall light", co.book.problems
    (recipes_dir(hass) / "motion_light (1).yaml").write_text(edited, encoding="utf-8")
    co = (await reload(hass)).coordinator
    assert read(p) == edited
    assert co.book.mine["motion_light"].name == "My hall light"
    assert "My hall light" in co.config.recipes_cache["motion_light"]
    assert not co.book.folder_error and _name_problems(hass)


async def test_ensure_never_writes_over_a_file_that_is_there(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    p = co.book.path("staircase")
    write(p, "recipe: staircase\nname: [not, closed\n")    # broken: not in `mine`
    await co.async_check_recipes()
    co.book.mine.pop("staircase", None)
    assert await co.book.async_ensure(["staircase"]) == []
    assert read(p) == "recipe: staircase\nname: [not, closed\n"
