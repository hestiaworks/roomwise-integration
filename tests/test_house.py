from custom_components.roomwise.house import (
    HouseSettings,
    diff,
    own_keys,
    resolve,
    validate_house,
)
from custom_components.roomwise.periods import Start


def test_house_defaults():
    h = HouseSettings()
    assert (h.day, h.evening, h.night) == (Start("sunrise"), Start("sunset"), Start("fixed", "23:00"))
    assert dict(h.brightness) == {"day": 70, "evening": 30, "night": 10}
    assert (h.on_after_s, h.off_after_s, h.pause, h.pause_s, h.guard, h.guard_min) == (0, 60, True, 60, True, 20)
    assert h.steps == (5, 25, 50, 75, 100) and dict(h.start_low) == {"evening": False, "night": True}
    assert HouseSettings.from_dict(h.to_dict()) == h


def test_defaults_are_not_shared():
    a, b = HouseSettings(), HouseSettings()
    assert a.brightness is not b.brightness and a.start_low is not b.start_low


def test_from_dict_fills_missing_keys_with_defaults():
    h = HouseSettings.from_dict({"off_after_s": 30, "night": {"kind": "fixed", "time": "22:30"}})
    assert h.off_after_s == 30 and h.night == Start("fixed", "22:30")
    assert h.day == Start("sunrise") and h.steps == (5, 25, 50, 75, 100)


def test_to_dict_is_json_shaped():
    d = HouseSettings().to_dict()
    assert d["day"] == {"kind": "sunrise", "time": "00:00", "offset_min": 0}
    assert d["steps"] == [5, 25, 50, 75, 100]


def test_overrides_diff_and_own_keys():
    h = resolve(HouseSettings(), {"off_after_s": 15, "brightness": {"night": 5}})
    assert h.off_after_s == 15 and dict(h.brightness) == {"day": 70, "evening": 30, "night": 5}
    assert own_keys({"off_after_s": 15}) == {"off_after_s"}
    assert diff(HouseSettings(), {"on_after_s": 0, "off_after_s": 15, "brightness": {"evening": 30, "night": 5}}) == {"off_after_s": 15, "brightness": {"night": 5}}


def test_resolve_leaves_house_alone_and_skips_nulls():
    house = HouseSettings()
    h = resolve(house, {"off_after_s": None, "steps": [10, 100], "night": {"kind": "fixed", "time": "22:00"}})
    assert h.off_after_s == 60 and h.steps == (10, 100) and h.night == Start("fixed", "22:00")
    assert house == HouseSettings()


def test_own_keys_ignore_nulls_and_empty_maps():
    assert own_keys({"off_after_s": None, "brightness": {}, "pause": False}) == {"pause"}


def test_diff_drops_equal_starts_and_steps():
    assert diff(HouseSettings(), {"night": {"kind": "fixed", "time": "23:00", "offset_min": 0}, "steps": (5, 25, 50, 75, 100)}) == {}
    assert diff(HouseSettings(), {"night": Start("fixed", "22:00")}) == {"night": {"kind": "fixed", "time": "22:00", "offset_min": 0}}


def test_steps_must_be_2_to_6_rising():
    assert validate_house({"steps": [50]}) == {"steps": "2 to 6 steps."}
    assert validate_house({"steps": [5, 50, 40]}) == {"steps": "Each step brighter than the one before."}


def test_validate_house_other_fields():
    assert validate_house(HouseSettings().to_dict()) == {}
    assert validate_house({"steps": [0, 50]}) == {"steps": "Steps go from 1 to 100 %."}
    assert validate_house({"brightness": {"night": 120}}) == {"brightness": "Brightness goes from 1 to 100 %."}
    assert validate_house({"off_after_s": -1}) == {"off_after_s": "Can't be less than zero."}
    assert validate_house({"guard_min": 0}) == {"guard_min": "At least 1 minute."}
    assert validate_house({"night": {"kind": "fixed", "time": "25:00"}}) == {"night": "A time like 23:00."}
