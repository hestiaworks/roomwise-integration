"""Copies from 0.2: My copies of the Library recipes whose words 0.3 says in the file.

A My copy whose `words:` are exactly the 0.2 Library's gets the 0.3 words once, at the first 0.3
start (file and store; comments kept). A copy whose only problems are in its words runs its own
steps and settings, says the plain sentence written from its steps, and has one Problem.
"""

from __future__ import annotations

import json
import re
from datetime import timedelta
from pathlib import Path

import yaml

from custom_components.roomwise.problems import recipe_file_problem
from custom_components.roomwise.recipes import LIBRARY, RECIPES, rows_of
from custom_components.roomwise.recipes.fileformat import parse
from custom_components.roomwise.recipes.words import does, line
from custom_components.roomwise.copies_0_2 import WORDS_0_2, upgrade_words

from .conftest import restart_integration
from .test_upgrade import load_fixture, saved_at, start

FIVE = ("appliance", "fan", "gentle_curtains", "ha_start", "wall_switch")
FIXTURE = Path(__file__).parent / "fixtures" / "store_0_2" / "roomwise.json"


def cache_0_2() -> dict[str, str]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["data"]["recipes_cache"]


def folder(hass) -> Path:
    return Path(hass.config.path("roomwise", "recipes"))


def put_files(hass, texts: dict[str, str]) -> None:
    """My recipes as the house has them on disk at the first 0.3 start."""
    folder(hass).mkdir(parents=True, exist_ok=True)
    for rid, text in texts.items():
        (folder(hass) / f"{rid}.yaml").write_text(text, encoding="utf-8")


async def first_0_3_start(hass, hass_storage, freezer, files: dict[str, str]):
    load_fixture(hass_storage, "0_2")
    put_files(hass, files)
    freezer.move_to(saved_at("0_2") + timedelta(minutes=1))
    return await start(hass)


def words_of(text: str) -> dict:
    return yaml.safe_load(text).get("words") or {}


def test_the_frozen_words_are_0_2s():
    for rid in FIVE:
        assert words_of(cache_0_2()[rid]) == WORDS_0_2[rid], rid
    assert all(parse(cache_0_2()[rid], rid)[0] is None for rid in FIVE)   # what the upgrade is for


def test_upgrade_words_is_once_and_keeps_the_rest():
    text = cache_0_2()["fan"]
    new = upgrade_words(text, "fan", LIBRARY)
    r, problems = parse(new, "fan")
    assert r is not None and problems == []
    assert dict(r.words) == dict(LIBRARY["fan"].words)
    assert r.steps == parse(text, "fan", words=False)[0].steps
    assert upgrade_words(new, "fan", LIBRARY) is None                      # once
    assert upgrade_words(cache_0_2()["staircase"], "staircase", LIBRARY) is None


def test_upgrade_ignores_whitespace_but_not_an_edit():
    text = cache_0_2()["ha_start"]
    spaced = text.replace("wait {wait_min} → {action|action_words|chip:lt}", "wait  {wait_min}  →  {action|action_words|chip:lt}")
    assert spaced != text and upgrade_words(spaced, "ha_start", LIBRARY) is not None
    edited = text.replace("Home Assistant starts → wait {wait_min} → {action|action_words|chip:lt}", "HA up → {action|action_words}")
    assert upgrade_words(edited, "ha_start", LIBRARY) is None


async def test_0_2_store_copies_read_with_0_3_words(hass, hass_storage, freezer):
    rw = await first_0_3_start(hass, hass_storage, freezer, cache_0_2())
    book = rw.coordinator.book
    assert book.problems == {}
    for rid, text in rw.config.recipes_cache.items():
        r, problems = parse(text, rid)
        assert r is not None and problems == [], rid
        want = LIBRARY[rid].words if rid in FIVE else words_of(cache_0_2()[rid])     # the others: as they were
        assert dict(book.mine[rid].words) == dict(want), rid
        assert (folder(hass) / f"{rid}.yaml").read_text(encoding="utf-8") == text, rid
    for rid in FIVE:
        assert words_of(rw.config.recipes_cache[rid]) != WORDS_0_2[rid]
    saved = hass_storage["roomwise"]["data"]["recipes_cache"]
    assert all(parse(saved[rid], rid)[0] is not None for rid in FIVE)


async def test_cached_copies_without_files_are_upgraded_too(hass, hass_storage, freezer):
    rw = await first_0_3_start(hass, hass_storage, freezer, {})
    for rid in FIVE:
        text = rw.config.recipes_cache[rid]
        assert parse(text, rid)[0] is not None and "from: {recipe:" in text, rid


async def test_comments_survive_the_upgrade(hass, hass_storage, freezer):
    text = cache_0_2()["fan"].replace("inputs:\n", "# the bathroom fan, tuned by hand\ninputs:\n", 1)
    text = text.replace("  fan:               {type: fan, label: Fan, section: devices}",
                        "  fan:               {type: fan, label: Fan, section: devices}  # the ceiling one")
    text = text.replace('  line: "{humidity|fan_line}"', '  # the row on the list\n  line: "{humidity|fan_line}"')
    rw = await first_0_3_start(hass, hass_storage, freezer, {**cache_0_2(), "fan": text})
    on_disk = (folder(hass) / "fan.yaml").read_text(encoding="utf-8")
    assert "# the bathroom fan, tuned by hand\n" in on_disk and "# the ceiling one" in on_disk
    assert "  # the row on the list\n" in on_disk.split("\nwords:")[1]
    before, after = text.split("\nwords:")[0], on_disk.split("\nwords:")[0]
    assert before == after                                               # everything above words: as it was
    assert dict(rw.coordinator.book.mine["fan"].words) == dict(LIBRARY["fan"].words)
    assert rw.coordinator.book.problems == {}


async def test_a_second_start_changes_nothing(hass, hass_storage, freezer):
    rw = await first_0_3_start(hass, hass_storage, freezer, cache_0_2())
    files = {p.name: (p.read_text(encoding="utf-8"), p.stat().st_mtime) for p in folder(hass).glob("*.yaml")}
    cache = dict(rw.config.recipes_cache)
    rw = await restart_integration(hass)
    assert {p.name: (p.read_text(encoding="utf-8"), p.stat().st_mtime) for p in folder(hass).glob("*.yaml")} == files
    assert dict(rw.config.recipes_cache) == cache
    assert rw.coordinator.book.problems == {}


def _edited_fan() -> str:
    """A 0.2 fan copy someone changed: its fan-on step turns the fan on for 10 min, and its own
    line, still with the 0.2 `fan_line` filter."""
    text = cache_0_2()["fan"]
    assert "  - {id: fan.then, then: {turn_on: $fan}, holds: true," in text
    text = text.replace("  - {id: fan.then, then: {turn_on: $fan}, holds: true,", "  - {id: fan.then, then: {turn_on: $fan, for: 600}, holds: true,")
    return re.sub(r"\nwords:\n.*\Z", '\nwords:\n  line: "Mine: {humidity|fan_line}"\n', text, flags=re.S)


async def test_edited_copy_with_broken_words_runs_its_own_steps(hass, hass_storage, freezer):
    edited = _edited_fan()
    rw = await first_0_3_start(hass, hass_storage, freezer, {**cache_0_2(), "fan": edited})
    book = rw.coordinator.book
    assert (folder(hass) / "fan.yaml").read_text(encoding="utf-8") == edited     # not rewritten
    r = book.mine["fan"]
    assert r.words == {} and r.text == edited
    a = rw.config.automations["fixture_bath_fan"]
    then = next(x for x in rows_of(a, rw.config.house) if x.id == "fan.then")
    assert then.action.for_s == 600                                              # its own step, not the Library's
    assert "for" not in next(s for s in LIBRARY["fan"].steps if s["id"] == "fan.then")["then"]
    # the plain sentence, written from its steps
    assert RECIPES["fan"].describe(a.recipe.form, {}) == does(r, a.recipe.form, {})
    assert RECIPES["fan"].line(a.recipe.form, {}) == line(r, a.recipe.form, {}) and "Mine:" not in line(r, a.recipe.form, {})
    [problem] = book.problems["fan"]
    line_no = edited.splitlines().index('  line: "Mine: {humidity|fan_line}"') + 1
    assert problem.line == line_no and problem.text.startswith("There’s no word filter “fan_line”.")
    said = recipe_file_problem("fan", r.name, book.broken()["fan"], True)
    assert f"fan.yaml, line {line_no}:" in said.detail and "last good" not in said.detail
    assert "its steps and settings run as written" in said.detail.lower()


async def test_a_broken_step_keeps_the_last_good_version(hass, hass_storage, freezer):
    broken = cache_0_2()["fan"].replace("then: {turn_on: $fan}", "then: {turn_onn: $fan}")
    rw = await first_0_3_start(hass, hass_storage, freezer, {**cache_0_2(), "fan": broken})
    book = rw.coordinator.book
    assert book.mine["fan"].text == rw.config.recipes_cache["fan"] != broken      # the last good, upgraded
    assert dict(book.mine["fan"].words) == dict(LIBRARY["fan"].words)
    assert any("turn onn" in p.text for p in book.problems["fan"]), book.problems["fan"]
