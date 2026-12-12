"""A recipe edit reaching running automations: holds of a dropped block, choices, the busy check
(the whole-branch review's I4, M5, M6)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.roomwise.coordinator import RecipeBusy
from custom_components.roomwise.model import Automation, RecipeLink
from custom_components.roomwise.recipes import new_from_recipe
from custom_components.roomwise.recipes.apply import apply_change
from custom_components.roomwise.recipes.fileformat import Input, RecipeFile

from .blocktest import T0
from .conftest import config_storage, start

LIGHTS = {p: {"regular": ["light.a"], "dimmable": []} for p in ("day", "evening", "night")}
HALL = replace(new_from_recipe("motion_light", None, {"sensors": ["binary_sensor.m"], "lights": LIGHTS}, "Hall"),
               enabled=True)


async def test_a_dropped_block_row_lets_go_of_its_lights(hass, hass_storage, freezer):
    config_storage(hass_storage, HALL)
    freezer.move_to(T0)
    rt = await start(hass)
    co = rt.coordinator
    co.holds.hold("light.a", HALL.id, T0)
    co.holds.hold("light.a", "someone_else", T0)
    text = co.book.texts["motion_light"]
    cut = text.index("  - id: motion.presence")
    edited = text[:cut] + text[text.index("words:"):]
    await co.async_save_recipe("motion_light", edited)
    assert co.holds.holders("light.a") == ("someone_else",)


def _choice_file(options: tuple[str, ...]) -> RecipeFile:
    return RecipeFile("x", "X", 1, (Input("mode", "choice", "a", options=options),), (), ())


def test_a_choice_no_longer_offered_goes_back_to_the_default():
    a = Automation(id="x1", name="X", recipe=RecipeLink("x", 1, {"mode": "b"}))
    after = apply_change(_choice_file(("a", "b")), _choice_file(("a",)), a)
    assert after.recipe.form["mode"] == "a"
    kept = apply_change(_choice_file(("a", "b")), _choice_file(("a", "b", "c")), a)
    assert kept.recipe.form["mode"] == "b"


async def test_saving_mid_power_cycle_is_refused_under_the_locks(hass, hass_storage, freezer):
    from .test_upgrade import load_fixture, saved_at

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1"))
    co = (await start(hass)).coordinator
    text = co.book.texts["recovery"]
    cut = text.index("  - id: recovery.block")
    with pytest.raises(RecipeBusy):
        await co.async_save_recipe("recovery", text[:cut] + text[text.index("words:"):])
    assert co.book.texts["recovery"] == text and co.book.path("recovery").read_text(encoding="utf-8") == text
