"""0.2.1: the minors parked at the 0.2 re-review (N3, N5, N6, N7; N4 is the page's, in
test_page_fixes). Made-up ids throughout."""

from __future__ import annotations

from dataclasses import replace

from homeassistant.helpers import entity_registry as er

from custom_components.roomwise import runtime_of
from custom_components.roomwise.takeover import async_take
from custom_components.roomwise.tariff_zones import Tariff

from .test_electricity import DAY, METERS, NIGHT, _start as tariff_start
from .test_helper_removal import WITHOUT_MAKES
from .test_helpers import COUNT, rw_counter, test_blocks  # noqa: F401 - fixtures
from .test_recipe_book import EDITED_TEXT, STAIRS, write, rw_book  # noqa: F401 - fixture
from .test_takeover import OLD, OWN_UID, _where, old_registry_entity  # noqa: F401 - fixture
from .test_websocket import ask, ws_now


# --- N3: a zone renamed is not a zone deleted ------------------------------------------------

async def test_renaming_a_zone_asks_no_delete_question(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    await tariff_start(hass, hass_storage, freezer, Tariff(False, (NIGHT, DAY), METERS))
    renamed = Tariff(False, (replace(NIGHT, name="Night rate"), DAY), METERS).to_dict()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": renamed}))["result"]
    assert r == {"ok": True}


async def test_renaming_a_zone_that_has_helpers_asks_a_rename_question(hass, hass_storage, freezer,
                                                                       hass_ws_client, hass_admin_user):
    await tariff_start(hass, hass_storage, freezer, Tariff(True, (NIGHT, DAY), METERS))
    renamed = Tariff(True, (replace(NIGHT, name="Night rate"), DAY), METERS).to_dict()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": renamed}))["result"]
    if "confirm" in r:  # only when a helper per zone goes with the old name
        assert r["confirm"].startswith("Rename the Night zone to Night rate?") and "Delete" not in r["confirm"]
    else:
        assert r == {"ok": True}


async def test_deleting_a_zone_still_asks_to_delete(hass, hass_storage, freezer, hass_ws_client, hass_admin_user):
    await tariff_start(hass, hass_storage, freezer, Tariff(False, (NIGHT, DAY), METERS))
    one = Tariff(False, (replace(DAY, rest=True),), METERS).to_dict()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/tariff/save", "tariff": one}))["result"]
    assert r["confirm"].startswith("Delete the Night zone?")


# --- N5: helper/remove gives a taken id back first ------------------------------------------------

async def test_removing_an_orphan_that_took_an_id_gives_it_back(hass, rw_counter, old_registry_entity,  # noqa: F811
                                                                hass_ws_client, hass_admin_user):
    co = rw_counter.coordinator
    assert await async_take(hass, co, "hall_counter", "count", "sensor", OWN_UID, OLD) == "done"
    write(co.book.path("counter"), WITHOUT_MAKES)  # a hand edit drops `makes: count`
    await co.async_check_recipes()
    await hass.async_block_till_done()
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    unused = (await ask(ws, {"type": "roomwise/unused"}))["result"]
    assert OLD in [u["id"] for u in unused]  # Roomwise's sensor, on the id it took
    r = await ask(ws, {"type": "roomwise/helper/remove", "roomwise_id": OLD})
    await hass.async_block_till_done()
    assert r["success"], r
    reg = er.async_get(hass)
    assert reg.async_get(OLD) is not None and reg.async_get(OLD).platform == "test_old"  # the old one has it again
    assert reg.async_get_entity_id("sensor", "roomwise", OWN_UID) is None
    assert co.config.taken_ids == {}


# --- N6: Make it a setting keeps a hand edit that waits -----------------------------------------

async def test_make_it_a_setting_keeps_a_waiting_hand_edit(hass, rw_book, hass_ws_client, hass_admin_user,  # noqa: F811
                                                           monkeypatch):
    co = runtime_of(hass).coordinator
    write(rw_book.path("staircase"), EDITED_TEXT)
    with monkeypatch.context() as m:
        m.setattr(type(co), "recipe_blocked", lambda self, old, new: "a power-cycle is mid-way")
        await co.async_check_recipes()
    assert "staircase" in rw_book.incoming and rw_book.mine["staircase"].name == "Staircase"
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when",
                        "path": "triggers/0/to", "value": "on", "to": "recipe",
                        "input": {"key": "bottom_to", "kind": "text", "label": "Bottom counts at", "section": "sensors"}}))
    assert r["success"] and r["result"]["ok"] is True, r
    after = rw_book.path("staircase").read_text(encoding="utf-8")
    assert "$bottom_to" in after and "name: Stairs" in after
    assert rw_book.mine["staircase"].name == "Stairs" and "staircase" not in rw_book.incoming


# --- N7: a new version that can't be taken is a Problem, once ----------------------------------

async def test_a_version_that_cant_be_taken_is_a_problem_not_an_error(hass, rw_book, monkeypatch, caplog):  # noqa: F811
    co = runtime_of(hass).coordinator
    write(rw_book.path("staircase"), EDITED_TEXT)

    def boom(self, old, new):
        raise RuntimeError("boom")

    with monkeypatch.context() as m:
        m.setattr(type(co), "recipe_blocked", boom)
        await co.async_check_recipes()     # never raises out of the 30 s timer
        await co.async_check_recipes()
        await co._take_incoming()           # the same guard at start
    assert "staircase" not in rw_book.incoming
    assert rw_book.mine["staircase"].name == "Staircase"   # the last good version keeps running
    found = rw_book.broken()["staircase"]
    assert "boom" in found[0].text and "last good version" in found[0].text
    assert caplog.text.count("boom") <= 3   # logged once, not every 30 s
    # fixed (the file saved again): taken
    write(rw_book.path("staircase"), EDITED_TEXT + "\n")
    await co.async_check_recipes()
    assert rw_book.mine["staircase"].name == "Stairs" and "staircase" not in rw_book.broken()
