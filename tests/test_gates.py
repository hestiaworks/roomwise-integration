"""Sensor gates: the stuck guard and the distance filter (motion-light blueprint parity)."""

from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.blocks.gates import in_range, present, stuck, to_cm, within
from custom_components.roomwise.house import HouseSettings

from .blocktest import (
    DISTANCE,
    T0,
    cmds,
    distance,
    log,
    m,
    num_r,
    off,
    on,
    run,
    s,
    sensor_on,
    timer,
    unavailable,
)
from .test_block_presence import PRESENCE, _all, _light

RANGES = _light("staircase_down_light", "Staircase down light", "staircase", lights=_all(),
                distance_sensors=[DISTANCE], ranges=[{
                    "name": "Stairs Step", "from_m": 1.0, "to_m": 2.0,
                    "lights": {"evening": {"regular": [], "dimmable": ["light.staircase_led"]},
                               "day": {"regular": [], "dimmable": []}}}])


# --- the brief's tests --------------------------------------------------------------

def test_units():
    assert [to_cm(2.6, "m"), to_cm(26, "mm"), to_cm(260, "cm"), to_cm(1, "ft")] == [260, 2.6, 260, 30.48]


def test_distance_limit_2_6_m():
    assert within({"sensor.d": num_r(2.4, "m")}, 2.6) is True
    assert within({"sensor.d": num_r(3.9, "m")}, 2.6) is False
    assert within({"sensor.d": unavailable()}, 2.6) is None          # counts
    assert within({"sensor.d": num_r(3.9, "m")}, None) is True       # limit off


def test_stuck_after_20_min_silence():
    assert stuck(on(reported=T0), T0 + m(20) + s(1), 20) is True
    assert stuck(on(reported=T0), T0 + m(19), 20) is False
    assert stuck(off(reported=T0), T0 + m(300), 20) is False


def test_presence_light_clears_a_stuck_sensor():
    r = run(PRESENCE, [sensor_on(T0), timer("guard", T0 + m(20) + s(1)), timer("clear", T0 + m(21) + s(1))])
    assert cmds(r)[-1][0] == "light_off" and log(r)[1].what == "Hallway Motion Sensor stuck — treated as nobody there"


def test_distance_ranges_add_lights():   # blueprint distance_ranges parity, 100–200 cm
    r = run(RANGES, [distance(1.5, "m"), sensor_on(T0)], period="evening")
    assert ("light_on", ("light.staircase_led",), 30) in cmds(r)


# --- beyond the brief ---------------------------------------------------------------

def test_every_unit_as_the_blueprint():
    assert [to_cm(1, u) for u in ("mm", "cm", "m", "km", "in", "ft", "yd", "mi", "furlong", None)] == [
        0.1, 1, 100, 100000, 2.54, 30.48, 91.44, 160934.4, 1, 1]


def test_within_edges():
    assert within({"sensor.d": num_r(2.6, "m")}, 2.6) is True                     # the limit itself counts
    assert within({"sensor.d": num_r(260, "cm")}, 2.6) is True
    assert within({}, 2.6) is None and within({"sensor.d": None}, 2.6) is None     # no reading at all
    assert within({"a": num_r(3.9, "m"), "b": num_r(1.0, "m")}, 2.6) is True      # any sensor within
    assert within({"a": num_r(3.9, "m"), "b": unavailable()}, 2.6) is None        # one silent: counts
    assert within({"sensor.d": num_r(3.9, "m")}, 0) is True                       # 0 = off


def test_in_range_edges():
    assert in_range({"d": num_r(100, "cm")}, 1.0, 2.0) and in_range({"d": num_r(2.0, "m")}, 1.0, 2.0)
    assert not in_range({"d": num_r(0.9, "m")}, 1.0, 2.0) and not in_range({"d": num_r(2.1, "m")}, 1.0, 2.0)
    assert not in_range({"d": unavailable()}, 1.0, 2.0) and not in_range({}, 1.0, 2.0)


def test_stuck_edges():
    assert stuck(on(reported=T0), T0 + m(20), 20) is True        # the guard timer fires at exactly 20 min
    assert stuck(Reading("on"), T0 + m(300), 20) is False        # never reported: nothing to measure


def test_present_with_and_without_the_guard():
    old = on(reported=T0)
    assert present(old, T0 + m(5), HouseSettings()) is True
    assert present(old, T0 + m(25), HouseSettings()) is False
    assert present(old, T0 + m(25), HouseSettings(guard=False)) is True
    assert present(old, T0 + m(25), HouseSettings(guard_min=30)) is True
    assert [present(off(), T0, HouseSettings()), present(unavailable(), T0, HouseSettings()),
            present(None, T0, HouseSettings())] == [False, False, False]
