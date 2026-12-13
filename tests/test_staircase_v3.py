"""The Library Staircase, version 3 (0.3 Task 4): lights by time of day with a level per light, all
day. An upgraded 0.2 staircase builds and says exactly what it did (`tests/golden/recipes_0_2.json`)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.roomwise import runtime_of
from custom_components.roomwise.blocks.base import Ctx
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.house import HouseSettings, resolve
from custom_components.roomwise.model import Automation, RecipeLink
from custom_components.roomwise.recipes import LIBRARY, rows_of
from custom_components.roomwise.recipes.apply import upgrade_form
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.words import does

from .blocktest import T0, on, off
from .conftest import start
from .test_recipe_golden_0_2 import (
    GOLDEN_0_2,
    NAMES,
    STAIRS_V2_FILE,
    case_key,
    no_stair_lights,
    outcomes_of,
    outputs,
    rows_dicts,
)
from .test_recipe_golden import parts
from .test_recipe_golden_0_2 import line
from .test_upgrade import load_fixture, saved_at

BOTTOM, TOP = "binary_sensor.fixture_stairs_low_presence", "binary_sensor.fixture_hall_presence"
FORM = {"bottom": BOTTOM, "top": TOP, "lights": ["light.stairs", "light.rail"], "evening_pct": 30, "night_pct": 5,
        "down_lights": ["light.kitchen"]}
UPGRADED = upgrade_form(STAIRS_V2_FILE, LIBRARY["staircase"], FORM, 2)
HOUSE = HouseSettings()


def house_with(**brightness) -> HouseSettings:
    return resolve(HouseSettings(), {"brightness": brightness})


def rows_of_form(form, house=HOUSE) -> dict:
    out = {}

    def walk(rows):
        for r in rows:
            out[r.id] = r
            for sub in r.branches.values():
                walk(sub)
    walk(build_rows(LIBRARY["staircase"], form, house))
    return out


def with_day(form, levels: dict) -> dict:
    return {**form, "lights": {**form["lights"], "day": {"regular": [], "dimmable": list(levels), "levels": dict(levels)}}}


def handle_trip(form, period: str, direction: str):
    """The bottom sensor seeing someone in this period: what the stairs send."""
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, form))
    ctx = Ctx(T0, period, {BOTTOM: on(T0), TOP: off(T0)}, HOUSE, {})
    first = BOTTOM if direction == "up" else TOP
    return handle(a, rows_of(a, HOUSE), RunState.empty(), EngineInput("state", first, off(T0), on(T0)), ctx)


@pytest.mark.parametrize("case", GOLDEN_0_2["staircase"]["cases"], ids=case_key)
def test_upgraded_rows_and_words_identical(case):
    form3 = upgrade_form(STAIRS_V2_FILE, LIBRARY["staircase"], case["form"], 2)
    r = LIBRARY["staircase"]
    if not case["form"].get("lights"):  # no stair lights: no level to carry (`no_stair_lights`)
        assert no_stair_lights(case, outputs(r, form3))
        return
    assert rows_dicts(build_rows(r, form3, HouseSettings())) == case["rows"]
    assert (line(r, form3, NAMES), parts(does(r, form3, NAMES)), outcomes_of(r, form3)) == (case["line"], case["describe"], case["outcomes"])


def test_upgrade_keeps_same_as_settings():
    form3 = upgrade_form(STAIRS_V2_FILE, LIBRARY["staircase"], {**FORM, "evening_pct": None}, 2)
    assert "levels" not in form3["lights"]["evening"]
    assert rows_of_form(form3, house_with(evening=55))["stairs.then"].action.brightness["evening"] == 55


def test_day_lights_light_by_day_and_words_say_so():
    form3 = with_day(UPGRADED, {"light.stairs": 20})
    assert handle_trip(form3, "day", "up").commands[0].action.brightness == 20
    assert parts(does(LIBRARY["staircase"], form3, NAMES))[0]["text"].startswith("Day, evening and night:")


def test_empty_form_gate_is_evening_and_night():
    assert rows_of_form({}, HouseSettings())["stairs.if"].condition.periods == ("evening", "night")


def test_the_file_reads_with_no_problems():
    from custom_components.roomwise.recipes.fileformat import parse

    r, problems = parse(LIBRARY["staircase"].text, "staircase")
    assert r is not None and problems == [] and r.version == 3
    assert {i.key for i in r.inputs} >= {"lights", "down_lights"} and not {
        "evening_pct", "night_pct", "down_evening_pct", "down_night_pct"} & {i.key for i in r.inputs}


def test_levels_differing_say_a_range():
    form3 = {**UPGRADED, "lights": {**UPGRADED["lights"], "night": {"regular": [], "dimmable": ["light.stairs", "light.rail"],
                                                                   "levels": {"light.stairs": 5, "light.rail": 20}}}}
    said = outcomes_of(LIBRARY["staircase"], form3)["stairs.direction"]["up"]["night"]
    assert said["did"] == "Stairs 5–20 %"
    then = rows_of_form(form3)["stairs.then"].action
    assert then.brightness is None and then.levels["night"] == {"light.stairs": 5, "light.rail": 20}


@pytest.fixture
async def rw_book_with_stairs_v2(hass, hass_storage, freezer):
    """0.2's store: the staircase's My copy at version 2, its automation linked at 2. Taking the
    Library's version 3 goes through the coordinator, as "Take it" on the page does."""
    load_fixture(hass_storage, "0_2")
    freezer.move_to(saved_at("0_2") + timedelta(minutes=1))
    rw = await start(hass)
    co = runtime_of(hass).coordinator

    class Book:
        async def async_take_update(self, rid: str) -> None:
            await co.async_save_recipe(rid, co.book.update_text(rid))
            await co.book.async_take_update_done(rid)
    return rw, Book()


async def test_take_update_from_2_converts_every_automation(hass, rw_book_with_stairs_v2):
    rw, book = rw_book_with_stairs_v2
    before = rw.config.automations["fixture_stairs"]
    assert before.recipe.version == 2 and "staircase" in rw.coordinator.book.updates()
    rows_before = rows_dicts(rows_of(before, rw.config.house))
    await book.async_take_update("staircase")
    a = rw.config.automations["fixture_stairs"]
    assert a.recipe.version == 3 and "evening_pct" not in a.recipe.form
    assert rows_dicts(rows_of(a, rw.config.house)) == rows_before


async def test_a_0_1_link_is_upgraded_at_start(hass, hass_storage, freezer):
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    a = rw.config.automations["fixture_stairs"]
    assert a.recipe.version == 3 and "evening_pct" not in a.recipe.form
    assert a.recipe.form["lights"]["night"]["dimmable"] and not a.recipe.form["lights"]["day"]["dimmable"]
    assert rw.coordinator.book.mine["staircase"].version == 3


def test_an_upgraded_link_keeps_the_rest():
    assert {k: v for k, v in UPGRADED.items() if k not in ("lights", "down_lights")} == {
        **{i.key: i.default for i in LIBRARY["staircase"].inputs if i.key not in ("lights", "down_lights")},
        "bottom": BOTTOM, "top": TOP}


def test_recipes_2_down_words_say_nothing_for_a_period_the_down_lights_skip():
    """Day stair lights, down lights only for evening and night: by day nothing is sent for the down
    light, and the words must not say it came on."""
    form3 = {**with_day(UPGRADED, {"light.stairs": 20}),
             "down_lights": {"evening": {"regular": [], "dimmable": ["light.kitchen"], "levels": {"light.kitchen": 60}},
                             "night": {"regular": [], "dimmable": ["light.kitchen"]}}}
    assert handle_trip(form3, "day", "down").commands[0].action.targets == ("light.stairs",)
    said = outcomes_of(LIBRARY["staircase"], form3)["stairs.direction"]["down"]
    assert said["day"]["did"] == "Stairs 20 %"
    assert said["day"]["say"]["so"] == "It’s day, so the stairs and handrail went to 20 % and off 10 s after."
    assert said["day"]["say"]["light"] == ["Stairs 20 %", "off 10 s after"]
    assert said["evening"]["did"].startswith("Stairs 30 %, ") and "60 %" in said["evening"]["did"]
    assert "for 3 min" in said["night"]["did"]  # Same as Settings (no level of its own) is still said
