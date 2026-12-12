"""0.2.1: a recipe removed from My recipes (spec "Version 0.2.1"). Asked first; refused while any
automation links to it; the file deleted in the executor; forgotten by the book and its cache, and
never brought back by the 30 s check or a start unless an automation links to it. Made-up ids."""

from __future__ import annotations

import threading
from pathlib import Path

import asyncio

from custom_components.roomwise import recipe_book, runtime_of
from custom_components.roomwise.recipes import RECIPES

from .test_recipe_book import STAIRS, rw_book  # noqa: F401 - fixture
from .test_websocket import ask, ws_now

ASKED = "Remove ‘Fan’ from My recipes? Its file is deleted. A Library recipe can be added again."


async def _with_fan(hass, hass_ws_client, hass_admin_user):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": "fan"}))["result"]
    assert r == {"id": "fan"}
    return ws


async def test_remove_asks_first_then_deletes_and_forgets(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await _with_fan(hass, hass_ws_client, hass_admin_user)
    path = rw_book.path("fan")
    assert path.exists() and "fan" in rw_book.config.recipes_cache
    r = (await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "fan"}))["result"]
    assert r == {"confirm": ASKED, "used": []}
    assert path.exists() and "fan" in rw_book.mine
    r = (await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "fan", "confirm": True}))["result"]
    assert r == {"ok": True}
    assert not path.exists()
    assert "fan" not in rw_book.mine and "fan" not in rw_book.texts and "fan" not in rw_book.config.recipes_cache
    book = (await ask(ws, {"type": "roomwise/recipes"}))["result"]
    assert "fan" not in [m["id"] for m in book["mine"]]
    assert next(x for x in book["library"] if x["id"] == "fan")["added"] is False
    assert "fan" in [t["id"] for t in book["tiles"]]  # New automation offers the Library's again


async def test_a_recipe_in_use_is_never_removed(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "staircase"}))["result"]
    assert r["used"] == [STAIRS.name]
    r = await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "staircase", "confirm": True})
    assert not r["success"] and r["error"]["code"] == "in_use"
    assert r["error"]["message"] == f"Used by {STAIRS.name} — delete or change those first."
    assert rw_book.path("staircase").exists() and "staircase" in rw_book.mine


async def test_recipes_list_names_who_uses_each(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await _with_fan(hass, hass_ws_client, hass_admin_user)
    mine = {m["id"]: m for m in (await ask(ws, {"type": "roomwise/recipes"}))["result"]["mine"]}
    assert mine["staircase"]["used_by"] == [STAIRS.name] and mine["fan"]["used_by"] == []


async def test_own_recipe_has_no_library_sentence(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    rid = (await ask(ws, {"type": "roomwise/recipe/new", "name": "Porch"}))["result"]["id"]
    r = (await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": rid}))["result"]
    assert r == {"confirm": "Remove ‘Porch’ from My recipes? Its file is deleted.", "used": []}
    assert (await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": rid, "confirm": True}))["result"] == {"ok": True}
    assert rid not in RECIPES


async def test_unknown_recipe_is_not_found(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "nothing_here"})
    assert r["error"]["code"] == "not_found"
    r = await ask(ws, {"type": "roomwise/recipe/remove", "id_": "x"})
    assert not r["success"]


async def test_the_file_is_deleted_off_the_event_loop(hass, rw_book, hass_ws_client, hass_admin_user, monkeypatch):  # noqa: F811
    ws = await _with_fan(hass, hass_ws_client, hass_admin_user)
    threads: list[bool] = []
    real = Path.unlink

    def unlink(self, *args, **kwargs):
        threads.append(threading.current_thread() is threading.main_thread())
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", unlink)
    await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "fan", "confirm": True})
    assert threads and not any(threads)


async def test_nothing_brings_a_removed_recipe_back(hass, rw_book, hass_ws_client, hass_admin_user):  # noqa: F811
    ws = await _with_fan(hass, hass_ws_client, hass_admin_user)
    rw_book.config.dismissed_updates["fan"] = 9
    await ask(ws, {"type": "roomwise/recipe/remove", "recipe_id": "fan", "confirm": True})
    await runtime_of(hass).coordinator.async_check_recipes()
    await rw_book.async_first_start()
    assert not rw_book.path("fan").exists() and "fan" not in rw_book.mine
    assert "fan" not in rw_book.config.dismissed_updates
    # ...until an automation links to it: then it is copied again, as at any start
    assert await rw_book.async_ensure(["fan"]) == ["fan"] and rw_book.path("fan").exists()


async def test_a_check_mid_removal_does_not_take_the_file_back(hass, rw_book, hass_ws_client, hass_admin_user, monkeypatch):  # noqa: F811
    """The 30 s check reads files in the executor; a removal meanwhile wins (the book's lock)."""
    ws = await _with_fan(hass, hass_ws_client, hass_admin_user)
    path = rw_book.path("fan")
    path.write_text(path.read_text(encoding="utf-8").replace("name: Fan", "name: Fan two"), encoding="utf-8")
    real = recipe_book.RecipeBook._read_changed
    gate, entered = threading.Event(), threading.Event()

    def slow(self):
        out = real(self)
        entered.set()
        gate.wait(5)
        return out

    monkeypatch.setattr(recipe_book.RecipeBook, "_read_changed", slow)
    check = hass.async_create_task(rw_book.async_check())
    await hass.async_add_executor_job(entered.wait, 5)  # the check has read the changed file
    remove = hass.async_create_task(rw_book.async_remove("fan"))
    for _ in range(5):
        await asyncio.sleep(0)
    gate.set()
    await check
    await remove
    assert not path.exists() and "fan" not in rw_book.mine and "fan" not in rw_book.config.recipes_cache
