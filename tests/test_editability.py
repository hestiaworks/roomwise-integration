"""The editability guarantee: every Library recipe and every Library block, copied and edited in its
file, changes its words and its behaviour. Nothing a person can add through the page is out of
reach of the file: the test goes the way a person goes (the websocket's add and save).

A recipe or block that can't pass is a gap in the product, not a case to skip.
"""

from __future__ import annotations

import random
from datetime import timedelta

import pytest

from custom_components.roomwise import view
from custom_components.roomwise.model import Automation, RecipeLink
from custom_components.roomwise.recipes import BLOCK_LIBRARY, LIBRARY, ensure_block_library, ensure_library

from .blockbooks import POWER, put
from .blocktest import T0
from .conftest import _record, calls, fire_time, set_state, start
from .formgen import random_form
from .test_websocket import ask, ws_now

ensure_library()
ensure_block_library()

EDITED_SENSOR, EDITED_TARGET = "binary_sensor.edited", "input_boolean.edited"


# --- editing a file as a person does ------------------------------------------------------------

def _section(lines: list[str], key: str) -> tuple[int, int]:
    """The lines of a top-level key: from its line to just before the next top-level line."""
    start = next(i for i, x in enumerate(lines) if x.startswith(f"{key}:"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i] and lines[i][0] not in " #-"), len(lines))
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
        end -= 1  # comments and blank lines before the next key belong to it
    return start, end


def say_edited(text: str) -> str:
    """The file's `words: does:` replaced by one that begins with "Edited" (added when it has none)."""
    lines = text.splitlines()
    new = '  does: "Edited words"'
    if not any(x.startswith("words:") for x in lines):
        return text.rstrip("\n") + "\nwords:\n" + new + "\n"
    a, b = _section(lines, "words")
    for i in range(a + 1, b):
        if lines[i].startswith("  does:"):
            j = i + 1
            while j < b and (lines[j].startswith("    ") or not lines[j].strip()):
                j += 1  # a long sentence carries on over the lines below
            return "\n".join(lines[:i] + [new] + lines[j:]) + "\n"
    return "\n".join(lines[:a + 1] + [new] + lines[a + 1:]) + "\n"


def add_a_lane(text: str, rid: str) -> str:
    """A new lane at the end of the steps: when a sensor goes on, turn something on."""
    lines = text.splitlines()
    _, end = _section(lines, "steps")
    lane = [f'  - {{id: {rid}.edited_when, when: [{{sensor: {EDITED_SENSOR}, to: "on"}}]}}',
            f"  - {{id: {rid}.edited_then, then: {{turn_on: {EDITED_TARGET}}}}}"]
    return "\n".join(lines[:end] + lane + lines[end:]) + "\n"


# --- a house with one automation made from the recipe --------------------------------------------

async def house_with(hass, hass_ws_client, hass_admin_user, rid: str):
    """Roomwise started with nothing; the Library's `rid` added through the websocket; one enabled
    automation made from it, with a made-up form that builds."""
    rt = await start(hass)
    hass.services.async_register("input_boolean", "turn_on", lambda call: _record(hass, call))
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    assert (await ask(ws, {"type": "roomwise/recipe/add", "recipe_id": rid}))["result"] == {"id": rid}
    co = rt.coordinator
    recipe = co.book.mine[rid]
    for seed in range(40):
        form = random_form(recipe, random.Random(seed))
        a = Automation(id="edited", name="Edited one", enabled=True, recipe=RecipeLink(rid, recipe.version, form))
        if not co.check(a):
            break
    else:
        raise AssertionError(f"no made-up form builds a {rid} automation")
    await co.async_put_automation(a)
    await hass.async_block_till_done()
    return rt, ws


async def save(ws, rid: str, text: str) -> dict:
    r = (await ask(ws, {"type": "roomwise/recipe/save", "recipe_id": rid, "text": text, "confirm": True}))["result"]
    assert r.get("ok") is True, r
    return r


def does_of(rt) -> str:
    return view.automation_detail(rt.coordinator, "edited", T0)["does"][0]["text"]


@pytest.mark.parametrize("rid", sorted(LIBRARY))
async def test_recipe_copy_edited_in_its_file_changes_words(hass, hass_ws_client, hass_admin_user, rid):
    rt, ws = await house_with(hass, hass_ws_client, hass_admin_user, rid)
    await save(ws, rid, say_edited(rt.coordinator.book.texts[rid]))
    assert does_of(rt).startswith("Edited")


@pytest.mark.parametrize("rid", sorted(LIBRARY))
async def test_recipe_copy_edited_in_its_file_changes_behaviour(hass, hass_ws_client, hass_admin_user, rid):
    rt, ws = await house_with(hass, hass_ws_client, hass_admin_user, rid)
    await set_state(hass, EDITED_SENSOR, "off")
    await set_state(hass, EDITED_SENSOR, "on")
    assert calls(hass, "input_boolean", "turn_on") == []  # the Library's file does nothing of the kind
    await save(ws, rid, add_a_lane(rt.coordinator.book.texts[rid], rid))
    await set_state(hass, EDITED_SENSOR, "off")
    await set_state(hass, EDITED_SENSOR, "on")
    assert calls(hass, "input_boolean", "turn_on") == [{"entity_id": [EDITED_TARGET]}]


# --- blocks --------------------------------------------------------------------------------------

LIGHT = "light.a"
HALL_USES_LFAW = """\
recipe: hall_light
name: Hall light
version: 1
inputs:
  sensor: {type: sensor, label: Sensor}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: hall.lit, block: light_for_a_while, with: {lights: $lights}}
"""
WASHER_USES_CYCLE = """\
recipe: washer
name: Washer cycle
version: 1
inputs:
  power: {type: sensor, label: Power}
steps:
  - {id: washer.cycle, block: cycle_states, with: {power: $power}}
"""
USES = {"light_for_a_while": ("hall_light", HALL_USES_LFAW, {"sensor": "binary_sensor.hall", "lights": [LIGHT]}),
        "cycle_states": ("washer", WASHER_USES_CYCLE, {"power": POWER})}
assert set(USES) == set(BLOCK_LIBRARY), "a new Library block needs a recipe that uses it here"


async def block_house(hass, hass_ws_client, hass_admin_user, bid: str):
    """Roomwise started with nothing; the Library's block added through the websocket; one enabled
    automation made from a recipe that uses it."""
    rt = await start(hass)
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    assert (await ask(ws, {"type": "roomwise/block/add", "block_id": bid}))["result"] == {"id": bid}
    rid, text, form = USES[bid]
    put(hass, "recipes", rid, text)
    co = rt.coordinator
    await co.book.async_check()
    assert rid in co.book.mine and rid not in co.book.problems, co.book.problems.get(rid)
    a = Automation(id="edited", name="Edited one", enabled=True, recipe=RecipeLink(rid, 1, form))
    assert co.check(a) == {}
    await co.async_put_automation(a)
    await hass.async_block_till_done()
    return rt, ws


async def save_block(ws, bid: str, text: str) -> dict:
    r = (await ask(ws, {"type": "roomwise/block/save", "block_id": bid, "text": text, "confirm": True}))["result"]
    assert r.get("ok") is True, r
    return r


def sentence_of(rt) -> str:
    return "".join(p["text"] for p in view.automation_detail(rt.coordinator, "edited", T0)["does"])


def log_of(rt) -> list[str]:
    return [e["what"] for e in view.automation_detail(rt.coordinator, "edited", T0)["log"]]


def edit(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


async def run_cycle(hass, freezer) -> None:
    """The washer's power: 800 W for 2 min (it starts), 0 W for 3 min (it finishes)."""
    await set_state(hass, POWER, "800")
    freezer.tick(timedelta(minutes=2, seconds=1))
    await fire_time(hass)
    await set_state(hass, POWER, "0")
    freezer.tick(timedelta(minutes=3, seconds=1))
    await fire_time(hass)


def machine_state(rt) -> str:
    return rt.runtime.runs["edited"].memory["washer.cycle"]["state"]


@pytest.mark.parametrize("bid", sorted(BLOCK_LIBRARY))
async def test_block_copy_edited_in_its_file_changes_words(hass, hass_ws_client, hass_admin_user, freezer, bid):
    """Its words as a person meets them: a states block's `say:` lines (in Activity), a steps
    block's steps (the recipe's sentence is built from them)."""
    freezer.move_to(T0)
    rt, ws = await block_house(hass, hass_ws_client, hass_admin_user, bid)
    text = rt.coordinator.block_book.texts[bid]
    if bid == "light_for_a_while":
        before = sentence_of(rt)
        await save_block(ws, bid, edit(text, "default: 60", "default: 5"))
        assert sentence_of(rt) != before and "5 s" in sentence_of(rt)
    else:
        await save_block(ws, bid, edit(text, '"Started: {power} above {start_w} for {start_min}"', '"Edited: it began"'))
        await run_cycle(hass, freezer)
        assert machine_state(rt) == "finished" and any(w.startswith("Edited: it began") for w in log_of(rt)), log_of(rt)


@pytest.mark.parametrize("bid", sorted(BLOCK_LIBRARY))
async def test_block_copy_edited_in_its_file_changes_behaviour(hass, hass_ws_client, hass_admin_user, freezer, bid):
    freezer.move_to(T0)
    rt, ws = await block_house(hass, hass_ws_client, hass_admin_user, bid)
    text = rt.coordinator.block_book.texts[bid]
    if bid == "light_for_a_while":
        await save_block(ws, bid, edit(text, "default: 60", "default: 5"))
        await set_state(hass, "binary_sensor.hall", "off")
        await set_state(hass, "binary_sensor.hall", "on")
        assert calls(hass, "light", "turn_on") and calls(hass, "light", "turn_off") == []
        freezer.tick(timedelta(seconds=6))
        await fire_time(hass)
        assert calls(hass, "light", "turn_off") == [{"entity_id": [LIGHT]}]
    else:
        await save_block(ws, bid, edit(text, "after: {in: $finished_min, go: idle}", "after: {in: 1 min, go: idle}"))
        await run_cycle(hass, freezer)
        assert machine_state(rt) == "finished"
        freezer.tick(timedelta(minutes=1, seconds=1))  # the Library's file would show "finished" for an hour
        await fire_time(hass)
        assert machine_state(rt) == "idle"


@pytest.mark.xfail(strict=True, reason="GAP: a block file's `words: does:` is read, kept and written back, but nothing shows it: "
                   "the Blocks screen's sub says who uses the block, and no recipe sentence or tab says what the block does. "
                   "The 0.3 plan's Blocks row was meant to carry it (Task 14, step 3).")
@pytest.mark.parametrize("bid", sorted(BLOCK_LIBRARY))
async def test_block_does_words_are_shown(hass, hass_ws_client, hass_admin_user, bid):
    rt, ws = await block_house(hass, hass_ws_client, hass_admin_user, bid)
    await save_block(ws, bid, say_edited(rt.coordinator.block_book.texts[bid]))
    mine = {m["id"]: m for m in (await ask(ws, {"type": "roomwise/blocks"}))["result"]["mine"]}
    assert "Edited words" in mine[bid]["sub"]
