"""A room's gentle-curtain settings, ported from gentle_cover 0.5.2 with the same expected values:
defaults, migrations, the per-curtain choice (normal / gentle / own), tilt, and the scales."""

import pytest

from custom_components.roomwise.gentle import options
from custom_components.roomwise.gentle.curve import CLOSE, OPEN, PRESETS


def test_defaults():
    d = options.defaults("Room", ["cover.a"])
    assert d["open_curve"] == PRESETS[OPEN]["slow_start"]
    assert d["close_curve"] == PRESETS[CLOSE]["even"]
    assert (d["open_duration"], d["close_duration"], d["step_interval"], d["min_step"]) == (20, 10, 150, 5)
    d["open_curve"].append([2, 2])
    assert options.defaults("Room", ["cover.a"])["open_curve"] == PRESETS[OPEN]["slow_start"]


def test_migrate_easings_to_curves():
    old = {"close_duration": 4.0, "close_easing": "slow_start", "min_step": 5.0,
           "open_duration": 20.0, "open_easing": "slow_start"}
    assert options.migrate_options(old) == {
        "open_duration": 20.0, "close_duration": 4.0, "min_step": 5.0,
        "step_interval": 150,
        "open_curve": PRESETS[OPEN]["slow_start"],
        "close_curve": PRESETS[CLOSE]["slow_start"],
    }


def test_migrate_even_and_missing():
    new = options.migrate_options({"open_easing": "even"})
    assert new["open_curve"] == PRESETS[OPEN]["even"]
    assert new["close_curve"] == PRESETS[CLOSE]["even"]
    assert new["open_duration"] == 20


def test_validate_options_accepts_and_normalises():
    data = options.defaults("Room", ["cover.a"])
    data["open_duration"] = "15"
    assert options.validate_options(data, ["cover.a"])["open_duration"] == 15.0


def test_validate_options_rejects_backwards_curve():
    data = options.defaults("Room", ["cover.a"])
    data["open_curve"] = [[0, 0], [0.5, 60], [0.7, 40], [1, 100]]
    with pytest.raises(ValueError):
        options.validate_options(data, ["cover.a"])


@pytest.mark.parametrize(("key", "value"), [("open_duration", 0), ("step_interval", 10), ("min_step", 80)])
def test_validate_options_rejects_out_of_range(key, value):
    data = options.defaults("Room", ["cover.a"])
    data[key] = value
    with pytest.raises(ValueError):
        options.validate_options(data, ["cover.a"])


def test_defaults_name_both_curtains():
    d = options.defaults("Bedroom", ["cover.a"])
    assert (d["normal_enabled"], d["normal_name"], d["gentle_enabled"], d["gentle_name"], d["scale"]) == \
        (True, "", True, "Sunrise", "open_is_100")


def test_migrate_room_settings():
    old = options.migrate_options({"open_easing": "slow_start"})
    new = options.migrate_room_settings(old, "Living Room")
    assert (new["normal_enabled"], new["normal_name"], new["gentle_enabled"], new["gentle_name"], new["scale"]) == \
        (False, "", True, "Gentle", "open_is_100")
    assert new["open_curve"] == old["open_curve"]


def test_validate_room_settings():
    data = options.defaults("Bedroom", ["cover.a"])
    data["gentle_name"] = "  Sunrise  "
    assert options.validate_options(data, ["cover.a"])["gentle_name"] == "Sunrise"
    for key, value in (("normal_name", "x" * 65), ("scale", "upside_down"),
                       ("normal_enabled", "yes"), ("gentle_name", 7)):
        bad = options.defaults("Bedroom", ["cover.a"])
        bad[key] = value
        with pytest.raises(ValueError):
            options.validate_options(bad, ["cover.a"])
    # Names follow the room's name, so an empty one is just the room.
    blank = options.defaults("Bedroom", ["cover.a"])
    blank["gentle_name"] = "  "
    blank["normal_name"] = "Curtains"
    assert options.validate_options(blank, ["cover.a"])["gentle_name"] == ""
    for normal, gentle in (("", ""), ("Sunrise", "sunrise ")):
        same = options.defaults("Bedroom", ["cover.a"])
        same["normal_name"], same["gentle_name"] = normal, gentle
        with pytest.raises(ValueError):
            options.validate_options(same, ["cover.a"])
    neither = options.defaults("Bedroom", ["cover.a"])
    neither["normal_enabled"] = neither["gentle_enabled"] = False
    with pytest.raises(ValueError):
        options.validate_options(neither, ["cover.a"])


def test_validate_covers():
    kinds = {"cover.a": "ok", "cover.b": "ok", "cover.gone": "missing",
             "cover.fixed": "no_position", "cover.mine": "ours"}
    describe = kinds.__getitem__
    assert options.validate_covers(["cover.a", "cover.b"], describe) == ["cover.a", "cover.b"]
    for covers in ([], ["cover.gone"], ["cover.a", "cover.fixed"], ["cover.mine"], "cover.a"):
        with pytest.raises(ValueError):
            options.validate_covers(covers, describe)


def test_validate_title():
    assert options.validate_title("  Office ", {"bedroom"}) == "Office"
    for title in ("", "   ", "Bedroom", "BEDROOM ", "x" * 65):
        with pytest.raises(ValueError):
            options.validate_title(title, {"bedroom"})


def test_scale_round_trip():
    for scale in ("open_is_100", "closed_is_100"):
        for p in (0, 7, 50, 100):
            assert options.from_room_scale(options.to_room_scale(p, scale), scale) == p
    assert options.to_room_scale(30, "closed_is_100") == 70
    assert options.to_room_scale(30, "open_is_100") == 30


def test_defaults_tick_every_curtain():
    d = options.defaults("Bedroom", ["cover.l", "cover.r"])
    assert (d["normal_covers"], d["gentle_covers"], d["individual"]) == \
        (["cover.l", "cover.r"], ["cover.l", "cover.r"], {})


def test_migrate_room_covers():
    old = options.migrate_room_settings(options.migrate_options({}), "Living Room")
    new = options.migrate_room_covers(old, ["cover.l", "cover.r"])
    assert (new["normal_covers"], new["gentle_covers"], new["individual"]) == \
        (["cover.l", "cover.r"], ["cover.l", "cover.r"], {})
    assert new["gentle_name"] == old["gentle_name"]


def test_validate_subsets():
    covers = ["cover.l", "cover.r"]
    good = options.defaults("Bedroom", covers)
    good["gentle_covers"] = ["cover.r", "cover.l"]
    assert options.validate_options(good, covers)["gentle_covers"] == ["cover.l", "cover.r"]
    for key, value in (("gentle_covers", ["cover.x"]), ("normal_covers", ["cover.l", "cover.l"]),
                       ("gentle_covers", []), ("normal_covers", "cover.l")):
        bad = options.defaults("Bedroom", covers)
        bad[key] = value
        with pytest.raises(ValueError):
            options.validate_options(bad, covers)
    off = options.defaults("Bedroom", covers)
    off["gentle_enabled"], off["gentle_covers"] = False, []
    assert options.validate_options(off, covers)["gentle_covers"] == []


def test_validate_own_curtains():
    covers = ["cover.l", "cover.r"]
    data = options.defaults("Bedroom", covers)
    data["individual"] = {"cover.r": {"enabled": True, "name": " Right "}, "cover.l": {"enabled": False, "name": "Left"}}
    result = options.validate_options(data, covers)
    assert result["individual"]["cover.r"] == {"enabled": True, "name": "Right"}
    for individual in ({"cover.x": {"enabled": True, "name": "X"}},
                       {"cover.r": {"enabled": "yes", "name": "R"}},
                       {"cover.r": {"enabled": True, "name": "x" * 65}},
                       {"cover.r": "Right"}):
        bad = options.defaults("Bedroom", covers)
        bad["individual"] = individual
        with pytest.raises(ValueError):
            options.validate_options(bad, covers)


def test_names_must_differ_across_all_curtains():
    covers = ["cover.l", "cover.r"]
    data = options.defaults("Bedroom", covers)
    data["individual"] = {"cover.r": {"enabled": True, "name": ""}}
    with pytest.raises(ValueError):
        options.validate_options(data, covers)
    data["individual"] = {"cover.r": {"enabled": True, "name": "sunrise"}}
    with pytest.raises(ValueError):
        options.validate_options(data, covers)
    data["individual"] = {"cover.r": {"enabled": False, "name": ""}}
    options.validate_options(data, covers)


def test_a_room_of_only_own_curtains_is_fine():
    covers = ["cover.l"]
    data = options.defaults("Bedroom", covers)
    data["normal_enabled"] = data["gentle_enabled"] = False
    data["individual"] = {"cover.l": {"enabled": True, "name": "Left"}}
    options.validate_options(data, covers)
    data["individual"]["cover.l"]["enabled"] = False
    with pytest.raises(ValueError):
        options.validate_options(data, covers)


def test_default_own_name():
    assert options.default_own_name("Bedroom Curtains Right", "Bedroom") == "Curtains Right"
    assert options.default_own_name("bedroom left", "Bedroom") == "left"
    assert options.default_own_name("Office Blind", "Bedroom") == "Office Blind"
    assert options.default_own_name("Bedroom", "Bedroom") == "Bedroom"


def test_migrate_entry_options_from_every_version():
    covers = ["cover.l", "cover.r"]
    v1 = {"open_duration": 15.0, "open_easing": "even", "min_step": 5.0}
    from_1 = options.migrate_entry_options(1, v1, "Living Room", covers)
    from_2 = options.migrate_entry_options(2, options.migrate_options(v1), "Living Room", covers)
    from_3 = options.migrate_entry_options(
        3, options.migrate_room_settings(options.migrate_options(v1), "Living Room"), "Living Room", covers)
    assert from_1 == from_2
    assert from_2 == from_3
    assert from_1["open_curve"] == PRESETS[OPEN]["even"]
    assert from_1["open_duration"] == 15.0
    assert (from_1["normal_enabled"], from_1["gentle_name"]) == (False, "Gentle")
    assert (from_1["normal_covers"], from_1["gentle_covers"], from_1["individual"]) == (covers, covers, {})
    # Already current: untouched.
    current = options.defaults("Bedroom", covers)
    assert options.migrate_entry_options(5, current, "Bedroom", covers) == current


def test_own_curtains_wanted():
    covers = ["cover.l", "cover.r"]
    individual = {"cover.l": {"enabled": True, "name": "L"}, "cover.r": {"enabled": False, "name": "R"},
                  "cover.gone": {"enabled": True, "name": "G"}}
    assert options.own_curtains_wanted(covers, individual) == ["cover.l"]
    assert options.own_curtains_wanted(covers, {}) == []


def test_tilt_gentle_is_off_until_asked():
    assert not options.defaults("Bedroom", ["cover.l"])["tilt_gentle"]
    before_tilt = options.defaults("Bedroom", ["cover.l"])
    del before_tilt["tilt_gentle"]
    migrated = options.migrate_entry_options(4, before_tilt, "Bedroom", ["cover.l"])
    assert migrated["tilt_gentle"] is False
    assert not options.migrate_entry_options(1, {}, "Bedroom", ["cover.l"])["tilt_gentle"]


def test_validate_tilt_gentle():
    data = options.defaults("Bedroom", ["cover.l"])
    data["tilt_gentle"] = True
    assert options.validate_options(data, ["cover.l"])["tilt_gentle"]
    data["tilt_gentle"] = "yes"
    with pytest.raises(ValueError):
        options.validate_options(data, ["cover.l"])
    # A page from before tilt sends no such key: that is off, not an error.
    old_page = options.defaults("Bedroom", ["cover.l"])
    del old_page["tilt_gentle"]
    assert not options.validate_options(old_page, ["cover.l"])["tilt_gentle"]
