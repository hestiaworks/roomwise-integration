"""0.3.1 fix wave: one test for "is Tariff sync", the Replaced note, the tariff check's findings and its cap, the page's words."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.roomwise import recipes, view
from custom_components.roomwise.model import Automation, RecipeLink
from custom_components.roomwise.tariff_zones import Tariff, Zone, check, overlaps

from .blocktest import T0
from .conftest import config_storage, start
from .test_websocket import _zones_tariff, ask, ws_now

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "custom_components" / "roomwise" / "frontend" / "roomwise-page.js").read_text()
METERS = ("select.washer_monthly", "select.dryer_monthly")


@pytest.fixture
def copy_of_tariff(monkeypatch):
    """A My recipes copy of Tariff sync, `tariff_2`: call it once Roomwise has started (starting rebuilds the recipes)."""
    def make() -> None:
        base = recipes.RECIPES["tariff"]
        copy = dataclasses.replace(base, id="tariff_2", file=SimpleNamespace(from_=("tariff", 1)))
        monkeypatch.setitem(recipes.RECIPES, "tariff_2", copy)
    return make


# --- I2: one shared test ---------------------------------------------------------------------------

def test_is_tariff_sync_is_one_shared_test(copy_of_tariff):
    copy_of_tariff()
    assert recipes.is_tariff_sync("tariff") and recipes.is_tariff_sync("tariff_2")
    assert not recipes.is_tariff_sync(None) and not recipes.is_tariff_sync("watchdog")
    assert view.is_tariff_sync is recipes.is_tariff_sync


def _sync(aid: str, recipe_id: str, selects: list[str], enabled=True) -> Automation:
    return Automation(aid, aid, enabled=enabled,
                      recipe=RecipeLink(recipe_id, 1, {"source": "binary_sensor.fixture_night", "selects": selects}))


async def _rt(hass, hass_storage, freezer, *automations, enabled=True, meters=METERS):
    zones = (Zone("Night", 4.32, every_day=(("23:00", "07:00"),), id="z1"), Zone("Day", 7.2, rest=True, id="z2"))
    config_storage(hass_storage, *automations)
    hass_storage["roomwise"]["data"]["tariff"] = dataclasses.replace(_zones_tariff(*zones), enabled=enabled, meters=meters).to_dict()
    freezer.move_to(T0)
    return await start(hass)


async def test_replaced_only_when_every_select_is_a_tariff_meter(hass, hass_storage, freezer):
    rt = await _rt(hass, hass_storage, freezer, _sync("mine", "tariff", [METERS[0]]), _sync("other", "tariff", ["select.washer_tariff"]),
                   _sync("mixed", "tariff", [METERS[0], "select.washer_tariff"]), _sync("none", "tariff", []))
    co, autos = rt.coordinator, rt.config.automations
    assert view._replaced(co, autos["mine"]) == view.REPLACED_BY_TARIFF
    assert view._replaced(co, autos["other"]) == ""
    assert view._replaced(co, autos["mixed"]) == ""
    assert view._replaced(co, autos["none"]) == ""


async def test_a_my_copy_is_treated_like_the_original(hass, hass_storage, freezer, copy_of_tariff):
    rt = await _rt(hass, hass_storage, freezer, _sync("copy", "tariff_2", [METERS[0]]), _sync("copy_other", "tariff_2", ["select.x"]))
    copy_of_tariff()
    co, autos = rt.coordinator, rt.config.automations
    assert view._replaced(co, autos["copy"]) == view.REPLACED_BY_TARIFF
    assert view._replaced(co, autos["copy_other"]) == ""
    assert [r.id for r in rt.coordinator.electricity.olds() if r.kind == "roomwise"] == ["copy"]


async def test_a_copy_on_the_meters_wont_switch_on_while_the_tariff_is_on(hass, hass_storage, freezer, copy_of_tariff):
    from custom_components.roomwise.moving import async_enable

    rt = await _rt(hass, hass_storage, freezer, _sync("copy", "tariff_2", [METERS[0]], enabled=False))
    copy_of_tariff()
    with pytest.raises(HomeAssistantError, match="Electricity tariff"):
        await async_enable(hass, rt.coordinator, "copy", turn_old_off=True)


# --- M3: findings carry their kind; M7: the check is capped ----------------------------------------------------

def test_a_zone_named_nothing_still_overlaps():
    a = Zone("Nothing much", 1, every_day=(("22:00", "23:00"),))
    b = Zone("Peak", 2, every_day=(("22:30", "23:30"),))
    assert overlaps((a, b)) == ["Nothing much and Peak both cover 22:30–23:00 on every day. Every minute belongs to one zone."]
    assert check((a, b))[0].startswith("Nothing much and Peak")


async def test_tariff_check_refuses_an_oversized_input(hass, hass_storage, freezer, hass_admin_user, hass_ws_client):
    await _rt(hass, hass_storage, freezer)
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    big = [{"name": f"Z{i}", "price": 1, "every_day": [], "weekdays": [], "weekends": [], "rest": False} for i in range(21)]
    assert (await ask(ws, {"type": "roomwise/tariff/check", "zones": big}))["error"]["code"] == "invalid_format"
    spans = {"name": "A", "price": 1, "every_day": [["01:00", "02:00"]] * 21, "weekdays": [], "weekends": [], "rest": False}
    assert (await ask(ws, {"type": "roomwise/tariff/check", "zones": [spans]}))["error"]["code"] == "invalid_format"
    ok = {**spans, "every_day": [["01:00", "02:00"]] * 20}
    assert "result" in await ask(ws, {"type": "roomwise/tariff/check", "zones": [ok]})


# --- I1, I3, M1, M2, M6: the tariff editor ------------------------------------------------------------------------

def _fn(start: str, end: str) -> str:
    a = JS.index(start)
    return JS[a:JS.index(end, a)]


def test_ha_time_input_is_loaded_the_way_the_code_editor_is():
    load = _fn("const timeInputReady", "\n};\n")
    assert "loadCardHelpers" in load and "createRowElement" in load and 'whenDefined("ha-time-input")' in load and "2000" in load
    assert "timeInputReady()" in _fn("  _zoneOpen(i) {", "  /** The time pickers")
    assert 'type="time"' in JS   # the fallback stays
    assert "iPhone" not in _fn("  /** The time pickers", "  /** A time picked")


def test_switching_the_tariff_clears_the_cached_recipe_tiles():
    assert "this._recipes = null" in _fn("  async _tariffSwitch(on, old) {", "\n  }\n")


def test_overlap_flags_are_asked_again_and_a_changed_time_clears_its_own():
    t = _fn("  _zoneTime(at, value) {", "  /** Each range asked alone")
    assert "delete this._zed.overlap" in t
    assert "_zoneOverlaps()" in _fn('if (el?.dataset?.zed && this._zed) {', "      return;")
    assert "this._zoneOverlaps()" in _fn('const days = this._ddHtml("zed-days"', "const times")


def test_a_stored_24_00_end_shows_as_00_00_and_stays_24_00_in_the_model():
    pick = _fn("  _timeInput(key, i, k, value, label) {", "  /** A time picked")
    assert '"24:00"' in pick
    assert 'To cover the whole day, use “The rest of the time”.' in JS


def test_a_new_zone_opens_with_one_empty_range():
    assert 'every_day: [["", ""]]' in _fn("  _zoneOpen(i) {", "  /** The time pickers")


# --- D1, D2, D4, D5: the Dimmable lights words are true to blocks/button.py, and the section is where Brightness was ---------

def test_dimmable_words_say_a_toggle_click_and_the_light_being_on():
    assert JS.count("A toggle click starts at the lowest step. Off: it comes on as it was.") == 4   # two rows, Settings and panel
    assert JS.count('<div class="grp">Toggled on by its wall switch</div>') == 2
    assert "Turned on by its wall switch" not in JS
    assert JS.count("one step per double click, up then back down; the light has to be on") == 2
    assert "up through these steps" not in JS and "a double click then goes up" not in JS


def test_the_dimmable_section_is_under_time_of_day_again():
    house = JS[JS.index('<section><div class="sl">Time of day'):JS.index("${this._houseMore()}")]
    order = [house.index(f'<div class="sl">{t}') for t in ("Time of day", "Dimmable lights", "When someone is seen", "A light turned off by hand", "A sensor that stops talking")]
    assert order == sorted(order)


def test_the_add_menu_names_the_step_the_way_the_entry_does():
    assert "button clicks, double-click steps," in JS and "brightness steps, appliance" not in JS


def test_a_new_zone_opens_every_day_and_a_stored_split_zone_opens_split():
    # the empty rows seeded into a new zone must not make it "Weekdays and weekends"
    opened = _fn("  _zoneOpen(i) {", "  /** The time pickers")
    assert "split: i >= 0 && !!(" in opened
