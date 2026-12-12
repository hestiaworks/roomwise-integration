"""A recipe file however broken never takes Roomwise down, and never becomes the last good version.

Built from the whole-branch review's reproductions: a `type:` that is a list, `words_for:` that
is a number, a file that isn't UTF-8, a file that reads but can't be built, and edits made while
Home Assistant was down (picked up at start through the same path as a live edit).
"""

from __future__ import annotations

import re
from pathlib import Path

from homeassistant.config_entries import ConfigEntryState

from custom_components.roomwise import recipe_book, runtime_of
from custom_components.roomwise.recipes import LIBRARY, RECIPES
from custom_components.roomwise.recipes.fileformat import parse

from .blocktest import T0
from .conftest import config_storage, reload, start
from .test_websocket import ws_now
from .test_recipe_book import rw_book  # noqa: F401 - the fixture
from .test_recipe_book import ORIGINAL_TEXT, ROWS_BEFORE, STAIRS, problems_now, read, recipes_dir, write


def _dir(hass) -> Path:
    d = recipes_dir(hass)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _entry_state(hass):
    return [e.state for e in hass.config_entries.async_entries("roomwise")]


def _file_problem(hass, rid: str):
    return [p for p in problems_now(hass) if p.key == f"recipe_file:{rid}"]


# --- C1: nothing a file holds raises -------------------------------------------------------

def test_parse_never_raises_on_odd_values():
    base = "recipe: mine\nname: Mine\ninputs:\n  x: {type: seconds}\nsteps:\n  - id: a\n    when: [{sensor: $x}]\n"
    odd = [
        base.replace("type: seconds", "type: [seconds]"),
        base.replace("type: seconds", "type: {}"),
        base.replace("    when: [{sensor: $x}]", "    block: countdown\n    words_for: 5"),
    ]
    for text in odd:
        r, problems = parse(text, "mine")
        assert r is None and problems and problems[0].severity == "error"


async def test_setup_survives_a_type_that_is_a_list(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    (_dir(hass) / "mine.yaml").write_text(
        "recipe: mine\nname: Mine\ninputs:\n  x: {type: [seconds]}\nsteps:\n  - id: a\n    when: [{sensor: $x}]\n")
    rt = await start(hass)
    assert _entry_state(hass) == [ConfigEntryState.LOADED]
    assert rt.coordinator.rows_of(rt.config.automations[STAIRS.id]) == ROWS_BEFORE
    assert _file_problem(hass, "mine")


async def test_setup_survives_a_file_that_isnt_utf8(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    (_dir(hass) / "mine.yaml").write_bytes("recipe: mine\nname: Caf\xe9\n".encode("latin-1"))
    rt = await start(hass)
    assert _entry_state(hass) == [ConfigEntryState.LOADED]
    found = _file_problem(hass, "mine")
    assert found and "UTF-8" in found[0].detail and found[0].detail.startswith("mine.yaml")
    assert "Caf" in rt.coordinator.book.texts["mine"]  # the page can still show it to fix


async def test_the_30s_check_survives_and_keeps_naming_the_file(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    write(co.book.path("staircase"), read(co.book.path("staircase")).replace("type: seconds", "type: [seconds]", 1))
    await co.async_check_recipes()
    await co.async_check_recipes()
    assert _file_problem(hass, "staircase")
    assert co.rows_of(co.config.automations[STAIRS.id]) == ROWS_BEFORE
    assert co.config.recipes_cache["staircase"] == ORIGINAL_TEXT


async def test_a_folder_that_cant_be_read_changes_nothing(hass, hass_storage, freezer, monkeypatch):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator

    def boom(self):
        raise PermissionError("no access")
    monkeypatch.setattr(recipe_book.RecipeBook, "_files", boom)
    await co.async_check_recipes()
    assert "staircase" in co.book.mine and co.config.recipes_cache["staircase"] == ORIGINAL_TEXT
    assert [p for p in problems_now(hass) if p.key == "recipe_folder"]


async def test_a_file_gone_between_listing_and_reading_is_passed_over(hass, rw_book, monkeypatch):
    ghost = rw_book.folder / "ghost.yaml"
    real = Path.glob

    def glob(self, pattern):
        yield from real(self, pattern)
        if self == rw_book.folder:
            yield ghost
    monkeypatch.setattr(Path, "glob", glob)
    monkeypatch.setattr(Path, "is_file", lambda self: True)
    assert "ghost" not in rw_book._scan()


# --- I1: a file that reads but can't be built never becomes the last good one ---------------

def _outcomes_five(text: str) -> str:
    bad = re.sub(r"(?m)^  outcomes:\n(?:    .*\n|      .*\n)*", "  outcomes: 5\n", text)
    assert bad != text and parse(bad, "staircase")[0] is not None
    return bad


async def test_a_file_that_cant_be_built_keeps_the_last_good(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    rt = await start(hass)
    co = rt.coordinator
    bad = _outcomes_five(read(co.book.path("staircase")))
    write(co.book.path("staircase"), bad)
    await co.async_check_recipes()
    assert co.config.recipes_cache["staircase"] == ORIGINAL_TEXT
    assert hass_storage["roomwise"]["data"]["recipes_cache"]["staircase"] == ORIGINAL_TEXT
    assert co.book.mine["staircase"].text == ORIGINAL_TEXT
    co.recipes_changed()
    assert co.rows_of(co.config.automations[STAIRS.id]) == ROWS_BEFORE and not co.broken
    assert _file_problem(hass, "staircase")
    # and after a restart, too
    rt = await reload(hass)
    assert rt.coordinator.rows_of(rt.config.automations[STAIRS.id]) == ROWS_BEFORE


async def test_check_and_save_refuse_a_file_that_cant_be_built(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    bad = _outcomes_five(read(co.book.path("staircase")))
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    await ws.send_json({"id": 1, "type": "roomwise/recipe/check", "recipe_id": "staircase", "text": bad})
    res = await ws.receive_json()
    assert res["success"] and any(p["severity"] == "error" for p in res["result"]["problems"])
    await ws.send_json({"id": 2, "type": "roomwise/recipe/save", "recipe_id": "staircase", "text": bad,
                        "confirm": True})
    res = await ws.receive_json()
    assert res["success"] and "problems" in res["result"] and "ok" not in res["result"]
    assert read(co.book.path("staircase")) == ORIGINAL_TEXT


async def test_recipe_get_opens_a_file_whose_words_cant_be_said(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    write(co.book.path("staircase"), _outcomes_five(read(co.book.path("staircase"))))
    await co.async_check_recipes()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    await ws.send_json({"id": 1, "type": "roomwise/recipe/get", "recipe_id": "staircase"})
    res = await ws.receive_json()
    assert res["success"] and "outcomes: 5" in res["result"]["text"]


# --- I2: an edit picked up at start goes through the apply path ------------------------------

async def test_edit_while_down_mid_power_cycle_waits(hass, hass_storage, freezer):
    from .test_upgrade import load_fixture, saved_at

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1"))
    rt = await start(hass)
    co = rt.coordinator
    assert rt.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"].get("in_progress")
    text = co.book.texts["recovery"]
    cut = text.index("  - id: recovery.block")
    write(co.book.path("recovery"), text[:cut] + text[text.index("words:"):])
    rt = await reload(hass)
    co = rt.coordinator
    a = rt.config.automations["fixture_boiler_recovery"]
    assert any(r.id == "recovery.block" for r in co.rows_of(a))
    assert rt.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"].get("in_progress")
    assert co.config.recipes_cache["recovery"] == text  # the deferred edit survives another restart
    rt = await reload(hass)
    assert any(r.id == "recovery.block" for r in rt.coordinator.rows_of(rt.config.automations["fixture_boiler_recovery"]))


async def test_edit_while_down_relinks_the_automations(hass, hass_storage, freezer):
    config_storage(hass_storage, STAIRS)
    freezer.move_to(T0)
    co = (await start(hass)).coordinator
    text = co.book.texts["staircase"]
    v2 = text.replace("  window_s:", "  extra_s:          {type: seconds, default: 5, label: Extra, section: stairs}\n"
                      "  window_s:", 1)
    write(co.book.path("staircase"), v2)
    rt = await reload(hass)
    co = rt.coordinator
    a = rt.config.automations[STAIRS.id]
    assert any(i.key == "extra_s" for i in co.book.mine["staircase"].inputs)
    assert a.recipe.form.get("extra_s") == 5
    assert co.config.new_inputs.get(a.id) == ["extra_s"]
    assert co.config.recipes_cache["staircase"] == v2


# --- Minors: ids, words ---------------------------------------------------------------------

async def test_a_new_recipe_never_takes_a_library_id(hass, rw_book):
    assert "motion_light" not in rw_book.mine
    rid = await rw_book.async_new("Motion light")
    assert rid != "motion_light"
    assert RECIPES["motion_light"].file.text == LIBRARY["motion_light"].text


def test_a_recipe_id_is_small_letters_digits_and_underscores():
    text = "recipe: ../../configuration\nname: X\nsteps:\n  - id: a\n    when: [{sensor: binary_sensor.a}]\n"
    r, problems = parse(text, "../../configuration")
    assert r is None and any("small letters" in p.text for p in problems)


async def test_recipe_commands_refuse_a_path_for_an_id(hass, rw_book, hass_ws_client, hass_admin_user):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    await ws.send_json({"id": 1, "type": "roomwise/recipe/save", "recipe_id": "../../configuration",
                        "text": "recipe: ../../configuration\n"})
    res = await ws.receive_json()
    assert not res["success"] and res["error"]["code"] == "invalid_format"
    assert not (Path(hass.config.path()) / "configuration.yaml").exists()


async def test_problem_words_for_a_gone_file_and_a_broken_new_one(hass, rw_book):
    co = runtime_of(hass).coordinator
    rw_book.path("staircase").unlink()
    write(rw_book.folder / "fresh.yaml", "recipe: fresh\nname: [")
    await co.async_check_recipes()
    gone = _file_problem(hass, "staircase")[0]
    assert gone.detail.startswith("staircase.yaml: The file is gone") and "line 1" not in gone.detail
    fresh = _file_problem(hass, "fresh")[0]
    assert "keep running" not in fresh.detail
