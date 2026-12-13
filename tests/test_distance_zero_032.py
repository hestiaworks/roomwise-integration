"""0.3.2: a distance of 0 is "nobody seen", not "0 m away".

An mmWave sensor sets its target distance to 0 whenever presence goes off, and its first real
reading comes 1-2 s AFTER presence turns on. The traces below are real ones (generic ids).
"""

from custom_components.roomwise.blocks.basic import comes_near, matches, near
from custom_components.roomwise.blocks.direction import Direction
from custom_components.roomwise.blocks.gates import in_range, within
from custom_components.roomwise.model import Trigger

from .blocktest import (
    DISTANCE,
    T0,
    cmds,
    configured,
    distance,
    num_r,
    on,
    outcomes,
    run,
    s,
    sensor_on,
    trigger,
    trips,
    unavailable,
)
from .conftest import calls, fire_time, set_state
from .test_block_direction import BOTTOM, BOTTOM_M, SETTINGS, TOP_M, a_on, b_on
from .test_block_presence import NEAR
from .test_e2e_staircase import (
    BOTTOM_M as E_BOTTOM_M,
    TOP_M as E_TOP_M,
    BOTTOM as E_BOTTOM,
    TOP as E_TOP,
    _start,
    at_night,
    lit,
    staircase,
)


# --- gates ---------------------------------------------------------------------------------

def test_zero_is_nobody_not_within():
    for unit in ("m", "cm", "mm", "ft", None):
        assert within({"d": num_r(0, unit or "")}, 1.7) is False
    assert within({"d": num_r(0.0, "m")}, 1.7) is False
    assert within({"d": num_r(0, "m"), "e": num_r(1.0, "m")}, 1.7) is True       # any sensor within
    assert within({"d": num_r(0, "m"), "e": unavailable()}, 1.7) is None         # a silent one still counts
    assert within({"d": num_r(0, "m")}, None) is True and within({"d": num_r(0, "m")}, 0) is True   # limit off
    assert within({"d": num_r(0.01, "m")}, 1.7) is True                          # only exactly 0


def test_unavailable_unknown_and_text_never_block():
    from custom_components.roomwise.blocks.base import Reading
    for r in (unavailable(), Reading("unknown"), Reading("fault"), None):
        assert within({"d": r}, 1.7) is None
    assert within({}, 1.7) is None


def test_in_range_ignores_zero():
    assert not in_range({"d": num_r(0, "m")}, 0.0, 2.0)
    assert not in_range({"d": num_r(0, "cm")}, 0.0, 1.0)
    assert in_range({"d": num_r(0.5, "m")}, 0.0, 2.0)


# --- the state trigger -----------------------------------------------------------------------

def _ctx_with(states):
    from .blocktest import _ctx
    from custom_components.roomwise.house import HouseSettings
    return _ctx(T0, "night", states, HouseSettings(), "")


def _trig():
    return Trigger("state", entity="binary_sensor.s", to="on", within_m=1.7, distance="sensor.d")


def test_near_is_false_while_the_distance_reads_zero():
    assert near(_trig(), _ctx_with({"sensor.d": num_r(0, "m")})) is False
    assert near(_trig(), _ctx_with({"sensor.d": num_r(1.0, "m")})) is True
    assert near(_trig(), _ctx_with({"sensor.d": unavailable()})) is True


def test_comes_near_accepts_nobody_to_within():
    from custom_components.roomwise.blocks.base import Input
    ctx = _ctx_with({"binary_sensor.s": on(T0)})
    came = Input("state", entity="sensor.d", old=num_r(0, "m"), new=num_r(0.98, "m"))
    assert comes_near("sensor.d", 1.7, "binary_sensor.s", "on", came, ctx) is True
    far = Input("state", entity="sensor.d", old=num_r(0, "m"), new=num_r(3.25, "m"))
    assert comes_near("sensor.d", 1.7, "binary_sensor.s", "on", far, ctx) is False
    gone = Input("state", entity="sensor.d", old=num_r(0.9, "m"), new=num_r(0, "m"))
    assert comes_near("sensor.d", 1.7, "binary_sensor.s", "on", gone, ctx) is False
    assert matches(_trig(), came, ctx) is True


# --- Direction ---------------------------------------------------------------------------------

DIR = configured(Direction(), SETTINGS)
DIR_BOTH = configured(Direction(), {**SETTINGS, "a_max_m": 1.7, "b_distance": TOP_M, "b_max_m": 1.5})


def _a_near(t, m_, old=0):
    return Feed_state(BOTTOM_M, t, m_, old)


def Feed_state(entity, t, m_, old):
    from .blocktest import Feed
    from custom_components.roomwise.blocks.base import Input
    return Feed(t, Input("trigger", entity=entity, old=num_r(old, "m"), new=num_r(m_, "m", t)))


def test_the_bottom_turning_on_at_zero_is_not_an_arrival():
    r = run(DIR_BOTH, [a_on(T0, 0)])
    assert outcomes(r) == [] and trips(r) == [] and r.memory.get("first") is None


def test_up_is_worked_out_from_the_near_reading_and_its_m_is_that_reading():
    r = run(DIR_BOTH, [a_on(T0, 0), _a_near(T0 + s(4), 0.98), b_on(T0 + s(8), m_=0.9)])   # 0 -> near, at once
    assert outcomes(r) == ["up"]
    (trip,) = trips(r)
    assert trip["dir"] == "up" and trip["m"] == 0.98 and trip["s"] == 4.0   # first counting arrival, at 4 s


def test_a_far_reading_after_zero_never_starts_a_passage():
    r = run(DIR_BOTH, [a_on(T0, 0), _a_near(T0 + s(1), 3.25), _a_near(T0 + s(3), 3.5, old=3.25),
                       b_on(T0 + s(6), m_=0.9)])
    assert outcomes(r) == [] and r.memory.get("first") == "b"       # only the top counted: nothing at the bottom
    assert all(t["dir"] != "up" for t in trips(r))


def test_the_top_turning_on_at_zero_is_not_an_arrival_until_a_reading_comes_near():
    r = run(DIR_BOTH, [b_on(T0, m_=0)])
    assert r.memory.get("first") is None and trips(r) == []
    r = run(DIR_BOTH, [b_on(T0, m_=0), Feed_state(TOP_M, T0 + s(2), 1.2, 0)])
    assert r.memory.get("first") == "b"
    r = run(DIR_BOTH, [b_on(T0, m_=0), Feed_state(TOP_M, T0 + s(2), 1.2, 0), a_on(T0 + s(6), 2.0)])
    assert outcomes(r) == ["down"]


def test_an_unavailable_distance_sensor_still_counts():
    assert outcomes(run(DIR_BOTH, [a_on(T0, None), b_on(T0 + s(4), m_=None)])) == ["up"]


# --- Motion light ------------------------------------------------------------------------------

def test_motion_light_with_a_max_distance_waits_for_a_near_reading():
    def dist(v, t, old):
        return trigger(DISTANCE, num_r(v, "m", t), t, old=num_r(old, "m"))
    zero = [distance(0, "m", T0), sensor_on(T0 + s(1))]
    assert cmds(run(NEAR, zero)) == []
    assert cmds(run(NEAR, [*zero, dist(3.0, T0 + s(3), 0)])) == []
    r = run(NEAR, [*zero, dist(3.0, T0 + s(3), 0), dist(1.0, T0 + s(5), 3.0)])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)]


def test_motion_light_unavailable_distance_still_counts():
    assert cmds(run(NEAR, [sensor_on(T0)], states={DISTANCE: unavailable()})) == [
        ("light_on", ("light.hallway_led",), 10)]


# --- the Staircase, real traces replayed -------------------------------------------------------------

async def _stairs(hass, hass_storage, freezer, **form):
    rw = await _start(hass, hass_storage, freezer, staircase(max_m=1.7, **form))
    await set_state(hass, E_BOTTOM_M, "0", {"unit_of_measurement": "m"})
    return rw


async def _bottom_trace(hass, freezer, readings, first_at=1):
    """Presence turns on while the distance still reads 0; the readings follow a second later."""
    await set_state(hass, E_BOTTOM, "on")
    for gap, v in readings:
        freezer.tick(gap)
        await set_state(hass, E_BOTTOM_M, str(v), {"unit_of_measurement": "m"})
    return None


async def test_trace_walk_past_never_lights_the_stairs(hass, hass_storage, freezer):
    await _stairs(hass, hass_storage, freezer)
    at_night(freezer)
    await _bottom_trace(hass, freezer, [(1, 3.25), (2, 3.21), (1, 3.53), (2, 3.76), (1, 3.92)])
    await set_state(hass, E_BOTTOM, "off")
    await set_state(hass, E_BOTTOM_M, "0", {"unit_of_measurement": "m"})
    assert calls(hass, "light", "turn_on") == []


async def test_trace_someone_comes_near_lights_at_the_near_reading_not_at_presence_on(hass, hass_storage, freezer):
    await _stairs(hass, hass_storage, freezer)
    at_night(freezer)
    await set_state(hass, E_BOTTOM, "on")
    assert calls(hass, "light", "turn_on") == []                     # presence on, distance still 0
    for v in (3.17, 3.37, 2.86, 2.37, 2.47, 1.80):
        freezer.tick(1)
        await set_state(hass, E_BOTTOM_M, str(v), {"unit_of_measurement": "m"})
    assert calls(hass, "light", "turn_on") == []
    freezer.tick(1)
    await set_state(hass, E_BOTTOM_M, "0.98", {"unit_of_measurement": "m"})
    assert lit(hass) == {"light.staircase_led": 10, "light.fixture_rail_led": 10}


async def test_trace_top_sensor_walk_past(hass, hass_storage, freezer):
    rw = await _stairs(hass, hass_storage, freezer, top_distance=E_TOP_M, top_max_m=1.5)
    await set_state(hass, E_TOP_M, "0", {"unit_of_measurement": "m"})
    at_night(freezer)
    await set_state(hass, E_TOP, "on")
    for v in (3.25, 3.21, 3.53, 3.76, 3.92):
        freezer.tick(1)
        await set_state(hass, E_TOP_M, str(v), {"unit_of_measurement": "m"})
    await set_state(hass, E_TOP, "off")
    await set_state(hass, E_TOP_M, "0", {"unit_of_measurement": "m"})
    assert calls(hass, "light", "turn_on") == []


async def test_trace_top_sensor_comes_near(hass, hass_storage, freezer):
    rw = await _stairs(hass, hass_storage, freezer, top_distance=E_TOP_M, top_max_m=1.5)
    await set_state(hass, E_TOP_M, "0", {"unit_of_measurement": "m"})
    at_night(freezer)
    await set_state(hass, E_TOP, "on")
    assert calls(hass, "light", "turn_on") == []
    for v in (3.17, 2.37, 1.80):
        freezer.tick(1)
        await set_state(hass, E_TOP_M, str(v), {"unit_of_measurement": "m"})
    assert calls(hass, "light", "turn_on") == []
    freezer.tick(1)
    await set_state(hass, E_TOP_M, "0.98", {"unit_of_measurement": "m"})
    assert lit(hass) == {"light.staircase_led": 10, "light.fixture_rail_led": 10}


async def test_unavailable_distance_sensor_still_lights_on_presence(hass, hass_storage, freezer):
    await _stairs(hass, hass_storage, freezer)
    await set_state(hass, E_BOTTOM_M, "unavailable")
    freezer.tick(11 * 60)                                            # Settings' "gone after" ends: it is unavailable now
    await fire_time(hass)
    at_night(freezer)
    await set_state(hass, E_BOTTOM, "on")
    assert lit(hass) == {"light.staircase_led": 10, "light.fixture_rail_led": 10}


# --- the page ----------------------------------------------------------------------------------------

def test_the_settings_line_says_nobody_for_a_distance_of_zero():
    from pathlib import Path
    js = (Path(__file__).parents[1] / "custom_components/roomwise/frontend/roomwise-page.js").read_text()
    assert 'Number(st.state) === 0 && LENGTH_UNITS.includes(unit) ? "now nobody"' in js
    assert 'const LENGTH_UNITS = ["mm", "cm", "m", "km", "in", "ft", "yd", "mi"];' in js


# --- F2: an end that completes an open passage is never distance-filtered ---------------------------------

DIR17 = configured(Direction(), {**SETTINGS, "a_max_m": 1.7})


def test_the_bottom_turning_on_at_zero_completes_a_down_passage():
    """Real trace: top on, the bottom on at 0 within the window, then 2.3 -> 2.1 m (never within 1.7 m)."""
    r = run(DIR17, [b_on(T0), a_on(T0 + s(8), 0),
                  Feed_state(BOTTOM_M, T0 + s(9), 2.3, 0), Feed_state(BOTTOM_M, T0 + s(11), 2.1, 2.3)])
    assert outcomes(r) == ["down"]
    (trip,) = [t for t in trips(r) if t["dir"] == "down"]
    assert trip["s"] == 8.0 and trip["m"] is None           # completed at the presence-on, no reading yet
    assert r.memory.get("first") is None


def test_the_bottom_at_zero_still_starts_nothing_when_no_passage_is_open():
    r = run(DIR17, [a_on(T0, 0), Feed_state(BOTTOM_M, T0 + s(1), 2.3, 0)])
    assert outcomes(r) == [] and trips(r) == []


def test_the_bottom_at_zero_after_the_window_does_not_complete():
    r = run(DIR17, [b_on(T0), a_on(T0 + s(40), 0)])
    assert "down" not in outcomes(r)


# --- fix wave N1: an end that has arrived in its episode ignores its near readings ---------------------------------

def _bottom_off(t):
    from .blocktest import sensor_off
    return sensor_off(t, BOTTOM)


def test_no_phantom_one_end_after_a_descent():
    r = run(DIR17, [b_on(T0), a_on(T0 + s(8), 0), Feed_state(BOTTOM_M, T0 + s(10), 1.5, 0)])
    assert outcomes(r) == ["down"] and r.memory.get("first") is None
    assert [t["dir"] for t in trips(r)] == ["down"]


def test_no_phantom_after_a_trip_that_started_at_the_bottom_either():
    r = run(DIR17, [a_on(T0, 0), Feed_state(BOTTOM_M, T0 + s(2), 1.5, 0), b_on(T0 + s(6)),
                    Feed_state(BOTTOM_M, T0 + s(8), 3.0, 1.5), Feed_state(BOTTOM_M, T0 + s(9), 1.0, 3.0)])
    assert outcomes(r) == ["up"] and r.memory.get("first") is None


def test_the_next_episode_counts_again_once_the_sensor_went_off():
    r = run(DIR17, [b_on(T0), a_on(T0 + s(8), 0), _bottom_off(T0 + s(20)),
                    a_on(T0 + s(60), 0), Feed_state(BOTTOM_M, T0 + s(62), 1.5, 0)])
    assert r.memory.get("first") == "a"
