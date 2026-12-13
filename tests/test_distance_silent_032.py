"""0.3.2 (F9): a distance sensor that has never read a distance while its presence sensor was on, used with a
limit, can't let anyone through. Real: two of the house's five mmWave sensors read 0 on every row in 30 days,
through thousands of presence episodes. Made-up ids."""

import pytest

from custom_components.roomwise import recipes, view
from custom_components.roomwise.blocks.gates import DISTANCE_EPISODES, NEVER_DISTANCE, limited_distances, never_distance
from custom_components.roomwise.house import HouseSettings

from .blocktest import T0
from .conftest import config_storage, set_state, start
from .test_block_presence import NEAR
from .test_e2e_staircase import BOTTOM, BOTTOM_M, KITCHEN_MOTION, TOP, TOP_M, _start, staircase
from .blocktest import DISTANCE, SENSOR

KITCHEN_DISTANCE = "sensor.kitchen_motion_distance"


def test_the_words_are_short():
    assert NEVER_DISTANCE == "Has never reported a distance — the limit can’t let anyone through."


def test_limited_distances_of_a_motion_light():
    assert limited_distances(NEAR.rows) == {DISTANCE: (SENSOR,)}


def test_a_limit_that_is_off_has_nothing_to_check():
    from dataclasses import replace
    from .test_block_presence import _light, _all
    off = _light("l", "L", "hallway", lights=_all(dimmable=["light.hallway_led"]), distance_sensors=[DISTANCE],
                 max_distance_m=0)
    assert limited_distances(off.rows) == {}


def test_limited_distances_of_the_staircase_both_ends():
    rows = recipes.rows_of(staircase(max_m=2.5, top_distance=TOP_M, top_max_m=1.5), HouseSettings())
    assert limited_distances(rows) == {BOTTOM_M: (BOTTOM,), TOP_M: (TOP,)}
    rows = recipes.rows_of(staircase(max_m=2.5), HouseSettings())
    assert limited_distances(rows) == {BOTTOM_M: (BOTTOM,)}


def test_never_needs_enough_presence_episodes_to_say_so():
    assert never_distance({}, DISTANCE) is False
    assert never_distance({DISTANCE: {"episodes": DISTANCE_EPISODES - 1, "read": None}}, DISTANCE) is False
    assert never_distance({DISTANCE: {"episodes": DISTANCE_EPISODES, "read": None}}, DISTANCE) is True
    assert never_distance({DISTANCE: {"episodes": 900, "read": "2026-12-11T01:00:00+00:00"}}, DISTANCE) is False


async def _episodes(hass, n, distance_after=None):
    """`n` presence episodes of the bottom sensor; its distance reads 0 throughout (or `distance_after`)."""
    for _ in range(n):
        await set_state(hass, BOTTOM, "on")
        if distance_after is not None:
            await set_state(hass, BOTTOM_M, str(distance_after), {"unit_of_measurement": "m"})
        await set_state(hass, BOTTOM, "off")
        await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})


async def test_a_sensor_that_always_reads_zero_is_warned_about_in_settings_and_problems(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES)
    co = rw.coordinator
    assert view.automation_detail(co, "staircase_lights", T0)["also"][BOTTOM_M] == NEVER_DISTANCE
    keys = [p.key for p in view.problem_list(co, T0)]
    assert f"distance:staircase_lights:{BOTTOM_M}" in keys


async def test_no_warning_before_enough_episodes(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES - 1)
    assert BOTTOM_M not in view.automation_detail(rw.coordinator, "staircase_lights", T0)["also"]


async def test_one_real_reading_while_present_clears_it_for_good(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES + 3, distance_after=2.1)
    co = rw.coordinator
    assert BOTTOM_M not in view.automation_detail(co, "staircase_lights", T0)["also"]
    assert not [p for p in view.problem_list(co, T0) if p.key.startswith("distance:")]
    await _episodes(hass, 20)                       # zeros afterwards change nothing
    assert BOTTOM_M not in view.automation_detail(co, "staircase_lights", T0)["also"]


async def test_a_reading_while_nobody_is_there_is_not_evidence(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "2.0", {"unit_of_measurement": "m"})     # presence is off
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES)
    assert view.automation_detail(rw.coordinator, "staircase_lights", T0)["also"][BOTTOM_M] == NEVER_DISTANCE


async def test_no_limit_no_warning(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=0))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES + 2)
    assert BOTTOM_M not in view.automation_detail(rw.coordinator, "staircase_lights", T0)["also"]
    assert not [p for p in view.problem_list(rw.coordinator, T0) if p.key.startswith("distance:")]


async def test_what_was_seen_survives_a_restart(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, DISTANCE_EPISODES)
    await rw.runtime.async_save_now()
    data = hass_storage["roomwise.runtime"]["data"]
    assert data["distance_seen"][BOTTOM_M]["episodes"] == DISTANCE_EPISODES and data["distance_seen"][BOTTOM_M]["read"] is None


def test_the_page_says_it_under_the_sensor():
    from pathlib import Path
    js = (Path(__file__).parents[1] / "custom_components/roomwise/frontend/roomwise-page.js").read_text()
    assert "info.also?.[e]" in js


# --- fix wave N4, N5 -----------------------------------------------------------------------------------------

async def test_episodes_while_the_distance_sensor_is_unavailable_do_not_count(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "unavailable")
    await _episodes_plain(hass, DISTANCE_EPISODES + 2)
    assert BOTTOM_M not in view.automation_detail(rw.coordinator, "staircase_lights", T0)["also"]


async def _episodes_plain(hass, n):
    for _ in range(n):
        await set_state(hass, BOTTOM, "on")
        await set_state(hass, BOTTOM, "off")


async def test_a_sensor_no_automation_uses_any_more_is_forgotten(hass, hass_storage, freezer):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=2.5))
    await set_state(hass, BOTTOM_M, "0", {"unit_of_measurement": "m"})
    await _episodes(hass, 2)
    assert BOTTOM_M in rw.runtime.distance_seen
    from dataclasses import replace
    co = rw.coordinator
    a = co.config.automations["staircase_lights"]
    co.config.automations["staircase_lights"] = replace(a, enabled=False)
    co._rewatch()
    assert BOTTOM_M not in rw.runtime.distance_seen
