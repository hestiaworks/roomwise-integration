"""Brightness steps for a double click, start-low, and each light's remembered step."""

from custom_components.roomwise.blocks.steps import LightMemory, next_step, settings_for, turn_on_pct
from custom_components.roomwise.house import HouseSettings


def test_three_steps_like_the_blueprint():
    s = (5, 50, 100)
    assert next_step(5, True, s) == (50, True) and next_step(50, True, s) == (100, False)
    assert next_step(100, False, s) == (50, False) and next_step(50, False, s) == (5, True)


def test_five_steps_up_and_back_down():
    s = (5, 25, 50, 75, 100); pct, up, seen = 5, True, []
    for _ in range(8):
        pct, up = next_step(pct, up, s); seen.append(pct)
    assert seen == [25, 50, 75, 100, 75, 50, 25, 5]


def test_off_grid_brightness():
    assert next_step(37, True, (5, 25, 50, 75, 100)) == (50, True)
    assert next_step(3, True, (5, 50, 100)) == (5, True)      # below the lowest going up: the lowest (blueprint gave medium)


def test_a_reading_one_off_a_step_counts_as_that_step():
    s = (5, 50, 100)
    assert next_step(49, True, s) == (100, False) and next_step(51, False, s) == (5, True)


def test_past_the_end_goes_back_the_other_way():
    s = (5, 25, 50, 75, 100)
    assert next_step(100, True, s) == (75, False)
    assert next_step(5, False, s) == (25, True)
    assert next_step(3, False, (5, 50, 100)) == (5, True)
    assert next_step(60, True, (10, 60)) == (10, True)        # two steps: back down lands on the bottom


def test_steps_one_percent_apart_still_move():
    assert next_step(5, True, (5, 6)) == (6, False) and next_step(6, False, (5, 6)) == (5, True)


def test_two_steps_flip_every_click():
    s, pct, up, seen = (10, 60), 10, True, []
    for _ in range(4):
        pct, up = next_step(pct, up, s); seen.append((pct, up))
    assert seen == [(60, False), (10, True), (60, False), (10, True)]


def test_start_low():
    assert turn_on_pct("night", {"evening": False, "night": True}, (5, 50, 100)) == 5
    assert turn_on_pct("evening", {"evening": False, "night": True}, (5, 50, 100)) is None
    assert turn_on_pct("day", {"evening": True, "night": True}, (5, 50, 100)) is None


def test_per_light_over_per_switch_over_house():
    house = HouseSettings()
    assert settings_for("light.a", {"light.a": {"steps": [10, 60]}}, {"steps": [5, 50, 100]}, house)[0] == (10, 60)
    assert settings_for("light.b", {}, {"steps": [5, 50, 100]}, house)[0] == (5, 50, 100)
    assert settings_for("light.b", {}, {}, house) == ((5, 25, 50, 75, 100), {"evening": False, "night": True})


def test_start_low_per_period_from_each_level():
    house = HouseSettings()
    per_light = {"light.a": {"start_low": {"night": False}}}
    per_switch = {"steps": None, "start_low": {"evening": True}}
    assert settings_for("light.a", per_light, per_switch, house) == (
        (5, 25, 50, 75, 100), {"evening": True, "night": False})
    assert settings_for("light.b", per_light, per_switch, house)[1] == {"evening": True, "night": True}


def test_memory_of_a_light_never_pressed():
    assert LightMemory.get({}, "light.a") == (None, True)


def test_memory_shared_and_kept_as_stored():
    lights: dict = {}
    assert LightMemory.put(lights, "light.a", 100, False) == {"step": 100, "up": False}
    assert lights == {"light.a": {"step": 100, "up": False}}
    assert LightMemory.get(lights, "light.a") == (100, False)


def test_memory_accepts_an_imported_seed():
    assert LightMemory.get({"light.a": {"step": None, "up": False}}, "light.a") == (None, False)
    assert LightMemory.get({"light.a": {"up": True}}, "light.a") == (None, True)
