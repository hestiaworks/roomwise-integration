"""Direction (passage): the staircase's two sensors, measured up 2.5–8 s, down 4–12 s."""

import pytest

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.direction import Direction
from custom_components.roomwise.model import Automation, Condition, Row, Trigger

from .blocktest import (
    T0,
    Feed,
    configured,
    live,
    log,
    memory,
    num_r,
    off,
    on,
    outcome_data,
    outcomes,
    run,
    s,
    start,
    state,
    timer,
    timers,
    trigger,
    trips,
    unavailable,
)

BOTTOM = "binary_sensor.stairs_bottom_presence"
TOP = "binary_sensor.stairs_top_presence"
BOTTOM_M = "sensor.stairs_bottom_distance"
TOP_M = "sensor.stairs_top_distance"
SETTINGS = {"a": BOTTOM, "b": TOP, "a_distance": BOTTOM_M, "a_max_m": 2.6, "window_s": 30}
DIR = configured(Direction(), SETTINGS)
DIR_TOP = configured(Direction(), {**SETTINGS, "b_distance": TOP_M, "b_max_m": 1.5})  # 0.2: the top's limit

_NO_VALUE = object()


def _with_m(f: Feed, m_, period, sensor: str = BOTTOM_M) -> Feed:
    st = {} if m_ is _NO_VALUE else {sensor: num_r(m_, "m", f.at) if m_ is not None else unavailable(f.at)}
    return Feed(f.at, f.inp, st, period)


def a_on(t, m_=_NO_VALUE, period=None):
    """The bottom sensor turns on (the lane's trigger), reading `m_` metres."""
    return _with_m(trigger(BOTTOM, on(t), t, old=off()), m_, period)


def b_on(t, period=None, m_=_NO_VALUE):
    """The top sensor turns on (the lane's trigger), its distance sensor reading `m_` metres."""
    return _with_m(trigger(TOP, on(t), t, old=off()), m_, period, TOP_M)


def a_state(t, m_=_NO_VALUE, period=None):
    """The bottom sensor turns on while the lane's `if` fails (by day)."""
    return _with_m(state(BOTTOM, on(t), t, old=off()), m_, period)


def b_state(t, period=None):
    return _with_m(state(TOP, on(t), t, old=off()), _NO_VALUE, period)


@pytest.mark.parametrize("gap", [2.5, 4.8, 8.0])
def test_up_bottom_then_top(gap):
    r = run(DIR, [a_on(T0, m_=2.3), b_on(T0 + s(gap))])
    assert outcomes(r) == ["up"] and trips(r)[-1]["dir"] == "up" and trips(r)[-1]["s"] == gap
    assert trips(r)[-1]["m"] == 2.3 and memory(r).get("first") is None and "window" not in timers(r)


@pytest.mark.parametrize("gap", [4.0, 5.5, 12.0])
def test_down_top_then_bottom(gap):
    assert outcomes(run(DIR, [b_on(T0), a_on(T0 + s(gap), m_=2.4)])) == ["down"]


def test_one_end_after_window():
    r = run(DIR, [a_on(T0, m_=2.2), timer("window", T0 + s(30))])
    assert outcomes(r) == ["one_end"] and trips(r)[-1]["dir"] == "near"
    assert trips(r)[-1] == {"at": T0, "dir": "near", "s": None, "m": 2.2, "ignored": False, "did": "One end only"}


def test_window_armed_at_the_first_sensor():
    assert timers(run(DIR, [b_on(T0)])) == {"window": T0 + s(30)}
    assert timers(run(DIR, [b_on(T0)], settings={"window_s": 15})) == {"window": T0 + s(15)}


def test_outcome_carries_the_first_sensors_period():
    r = run(DIR, [b_on(T0, period="evening"), a_on(T0 + s(5), m_=2.4, period="night")])
    assert outcome_data(r)[-1]["period"] == "evening"


def test_one_end_carries_the_first_sensors_period():
    r = run(DIR, [b_on(T0, period="evening"), timer("window", T0 + s(30))], period="night")
    assert outcome_data(r) == [{"period": "evening"}]


def test_bottom_walk_past_beyond_2_6_m_ignored():
    r = run(DIR, [a_on(T0, m_=3.9)])
    assert outcomes(r) == [] and trips(r)[-1] == {"at": T0, "dir": "near", "s": None, "m": 3.9, "ignored": True, "did": "Ignored: farther than 2.6 m"}
    assert memory(r).get("first") is None and timers(r) == {}
    (line,) = log(r)
    assert (line.what, line.why, line.key) == ("Bottom sensor 3.9 m away", "Farther than 2.6 m · ignored", False)
    assert line.sentence == ("The bottom sensor saw someone 3.9 m away. It only counts within 2.6 m, "
                             "so this was someone walking past downstairs and nothing was lit.")
    assert [(c.cls, c.name, c.sub) for c in line.chain] == [
        ("sensor", "binary_sensor.stairs_bottom_presence", "3.9 m"), ("cond no", "Within 2.6 m", "no"),
        ("light no", "Nothing lit", "")]


def test_trip_did_by_day_and_the_recipes_seam():
    assert trips(run(DIR, [a_state(T0, m_=2.3, period="day"), b_state(T0 + s(3))]))[-1]["did"] == "Day · nothing to do"
    assert trips(run(DIR, [a_on(T0, m_=2.3), b_on(T0 + s(3))]))[-1]["did"] == "Going up"
    did = {"up": {"night": "Stairs 10 %", "evening": "Stairs 30 %"}, "one_end": "One end only · stairs lit 20 s"}
    assert trips(run(DIR, [a_on(T0, m_=2.3, period="evening"), b_on(T0 + s(3))],
                     settings={"did": did}))[-1]["did"] == "Stairs 30 %"
    assert trips(run(DIR, [b_on(T0), timer("window", T0 + s(30))],
                     settings={"did": did}))[-1]["did"] == "One end only · stairs lit 20 s"


def test_ignored_bottom_then_top_is_a_new_first():
    r = run(DIR, [a_on(T0, m_=3.9), b_on(T0 + s(3))])
    assert outcomes(r) == [] and memory(r)["first"] == "b"


def test_limit_off_counts_every_distance():
    assert outcomes(run(DIR, [a_on(T0, m_=3.9), b_on(T0 + s(3))], settings={"a_max_m": 0})) == ["up"]


def test_distance_in_centimetres():
    f = trigger(BOTTOM, on(T0), T0, old=off())
    r = run(DIR, [Feed(T0, f.inp, {BOTTOM_M: num_r(230, "cm", T0)}), b_on(T0 + s(3))])
    assert outcomes(r) == ["up"] and trips(r)[-1]["m"] == 2.3


def test_bottom_completing_a_down_is_never_filtered():
    """The limit keeps walk-pasts from starting a passage; top-then-bottom is a passage already."""
    assert outcomes(run(DIR, [b_on(T0), a_on(T0 + s(6), m_=3.2)])) == ["down"]


def test_second_after_window_is_a_new_first():
    assert outcomes(run(DIR, [a_on(T0, m_=2.3), timer("window", T0 + s(30)), b_on(T0 + s(31))])) == ["one_end"]


def test_bottom_without_distance_counts():
    assert outcomes(run(DIR, [a_on(T0, m_=None), b_on(T0 + s(3))])) == ["up"]


def test_trips_recorded_by_day_without_outcomes():
    r = run(DIR, [a_state(T0, m_=2.3), b_state(T0 + s(3))])      # lane's "evening or night" failed: state inputs
    assert outcomes(r) == [] and trips(r)[-1]["dir"] == "up"


def test_one_end_by_day_gives_no_outcome():
    r = run(DIR, [a_state(T0, m_=2.3), timer("window", T0 + s(30))])
    assert outcomes(r) == [] and trips(r)[-1]["dir"] == "near"


def test_same_sensor_again_restarts_the_window():
    r = run(DIR, [a_on(T0, m_=2.5), a_on(T0 + s(20), m_=2.1), b_on(T0 + s(24))])
    assert outcomes(r) == ["up"] and trips(r)[-1]["s"] == 4.0 and trips(r)[-1]["m"] == 2.1


def test_only_off_to_on_counts():
    r = run(DIR, [Feed(T0, trigger(TOP, on(T0), T0, old=unavailable()).inp), Feed(T0, state(TOP, off(T0), T0).inp)])
    assert memory(r).get("first") is None and trips(r) == []


def test_other_entities_are_not_a_sensor():
    r = run(DIR, [trigger("binary_sensor.hallway", on(T0), T0, old=off()), a_on(T0 + s(3), m_=2.3)])
    assert outcomes(r) == [] and memory(r)["first"] == "a"


def test_in_flight_survives_restart():
    mem = memory(run(DIR, [b_on(T0)]))
    assert outcomes(run(DIR, [start(T0 + s(8)), a_on(T0 + s(9), m_=2.4)], memory=mem)) == ["down"]


def test_restart_re_arms_the_window():
    mem = memory(run(DIR, [b_on(T0)]))
    assert timers(run(DIR, [start(T0 + s(8))], memory=mem)) == {"window": T0 + s(30)}


def test_in_flight_expired_while_down_is_one_end_late():
    mem = memory(run(DIR, [b_on(T0)]))
    assert outcomes(run(DIR, [timer("window", T0 + s(30), late=True)], memory=mem)) == ["one_end"]


def test_second_sensor_after_an_overdue_window_is_one_end_then_a_new_first():
    mem = memory(run(DIR, [b_on(T0)]))
    r = run(DIR, [a_on(T0 + s(40), m_=2.4)], memory=mem)
    assert outcomes(r) == ["one_end"] and memory(r)["first"] == "a" and [t["dir"] for t in trips(r)] == ["near"]


def test_live():
    assert live(run(DIR, [b_on(T0), a_on(T0 + s(5.5), m_=2.4)]))["live"] == "↓ Going down · 5.5 s · 2.4 m"
    assert live(run(DIR, [a_on(T0, m_=None), b_on(T0 + s(3))]))["live"] == "↑ Going up · 3 s"
    assert live(run(DIR, [a_on(T0, m_=2.2)]))["live"] == "Someone at the bottom"
    assert live(run(DIR, []))["live"] == "No trips yet"


def test_watches_both_sensors_and_each_limited_distance():
    assert Direction().watches(SETTINGS) == {BOTTOM, TOP, BOTTOM_M}
    assert Direction().watches({**SETTINGS, "a_max_m": 0}) == {BOTTOM, TOP}


def test_registered():
    assert blocks.REGISTRY["direction"].outcomes == ("up", "down", "one_end")


def test_in_an_automation_by_day_and_night():
    """F5b through the engine: by day the lane's `if` fails and trips are still recorded."""
    a = Automation(
        id="staircase", name="Staircase", area_id="staircase", enabled=True,
        rows=(
            Row("stairs.when", "when", triggers=(Trigger("state", entity=BOTTOM, to="on"),
                                                 Trigger("state", entity=TOP, to="on"))),
            Row("stairs.if", "if", condition=Condition("period", periods=("evening", "night"))),
            Row("stairs.direction", "block", block="direction", settings=SETTINGS),
        ),
    )
    feeds = [a_on(T0, m_=2.3), b_on(T0 + s(4))]
    day, night = run(a, feeds, period="day"), run(a, feeds, period="night")
    assert outcomes(day) == [] and [t["dir"] for t in trips(day)] == ["up"]
    assert outcomes(night) == ["up"] and [t["dir"] for t in trips(night)] == ["up"]



# --- What the staircase needs (Task 16) -----------------------------------------------------

def _admits(feeds_before, feed):
    """Whether Direction lets the lane act on `feed` after `feeds_before`."""
    from .blocktest import _ctx
    from custom_components.roomwise.house import HouseSettings
    r = run(DIR, feeds_before)
    states = {BOTTOM_M: feed.states[BOTTOM_M]} if BOTTOM_M in feed.states else {}
    ctx = _ctx(feed.at, "night", {**states, feed.inp.entity: feed.inp.new}, HouseSettings())
    return Direction().admits(SETTINGS, memory(r), feed.inp, ctx)


def test_admits_a_far_bottom_only_when_it_completes_a_passage():
    assert _admits([], a_on(T0, m_=3.9)) is False                       # a walk-past: the stairs stay dark
    assert _admits([], a_on(T0, m_=2.3)) is True
    assert _admits([b_on(T0)], a_on(T0 + s(5), m_=3.9)) is True         # top-then-bottom: going down
    assert _admits([b_on(T0)], a_on(T0 + s(40), m_=3.9)) is False       # the window had passed: a new first
    assert _admits([], b_on(T0)) is True                                 # the top has no limit


def test_passage_lit_by_the_first_sensor_still_counts_when_the_second_comes_by_day():
    r = run(DIR, [b_on(T0, period="night"), a_state(T0 + s(5), m_=2.4, period="day")])
    assert outcomes(r) == ["down"] and outcome_data(r) == [{"period": "night"}]


def test_passage_lit_by_the_second_sensor_uses_its_period():
    r = run(DIR, [b_state(T0, period="day"), a_on(T0 + s(5), m_=2.4, period="evening")])
    assert outcomes(r) == ["down"] and outcome_data(r) == [{"period": "evening"}]


def test_did_names_the_lights():
    did = {"down": {"night": "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"}}
    r = run(DIR, [b_on(T0), a_on(T0 + s(5.5), m_=2.4)], settings={"did": did})
    assert trips(r)[-1]["did"] == "Stairs 10 %, light.kitchen_led 40 % for 3 min"     # no name known: the id
    from .blocktest import NAMES
    NAMES["light.kitchen_led"] = "Kitchen LED"
    try:
        r = run(DIR, [b_on(T0), a_on(T0 + s(5.5), m_=2.4)], settings={"did": did})
    finally:
        del NAMES["light.kitchen_led"]
    assert trips(r)[-1]["did"] == "Stairs 10 %, Kitchen LED 40 % for 3 min"


SAY = {"down": {"night": {"so": "It’s night, so the stairs and handrail went to 10 % and the {light.kitchen_led} to 40 % for 3 min.",
                          "light": ["{light.kitchen_led} 40 %", "for 3 min"]}},
       "up": {"night": {"so": "Night, so the stairs and handrail went to 10 % and off 10 s after.", "light": ["Stairs 10 %", "off 10 s after"]}},
       "one_end": {"night": {"so": "It’s night, so the stairs go off 20 s later.", "light": ["Stairs 10 %", "off 20 s after"]}}}
DID = {"down": {"night": "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"}, "up": {"night": "Stairs 10 %"},
       "one_end": "One end only · stairs lit 20 s"}


def test_key_line_going_down_as_drawn():
    r = run(DIR, [b_on(T0), a_on(T0 + s(5.5), m_=2.4)], settings={"did": DID, "say": SAY})
    (line,) = log(r)
    assert (line.what, line.why, line.key) == (
        "Going down (5.5 s, 2.4 m)", "Stairs 10 %, light.kitchen_led 40 % for 3 min · night", True)
    assert line.sentence == (
        "Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later and 2.4 m away. "
        "It’s night, so the stairs and handrail went to 10 % and the light.kitchen_led to 40 % for 3 min.")
    assert [(c.cls, c.name, c.sub) for c in line.chain] == [
        ("sensor", TOP, "01:00:00 · top"), ("sensor", BOTTOM, "01:00:05 · 2.4 m"),
        ("blk", "Direction: down", "5.5 s, within 30 s"), ("cond", "Night", "from 23:00"),
        ("light", "light.kitchen_led 40 %", "for 3 min")]


def test_key_line_going_up_as_drawn():
    r = run(DIR, [a_on(T0, m_=2.3), b_on(T0 + s(2.5))], settings={"did": DID, "say": SAY})
    (line,) = log(r)
    assert (line.what, line.why) == ("Going up (2.5 s, 2.3 m)", "Stairs 10 % · night")
    assert line.sentence == ("Someone went up: the bottom sensor saw them 2.3 m away, the top one 2.5 s later. "
                             "Night, so the stairs and handrail went to 10 % and off 10 s after.")
    assert [c.name for c in line.chain][:3] == [BOTTOM, TOP, "Direction: up"]


def test_one_end_line_is_routine():
    r = run(DIR, [a_on(T0, m_=2.2), timer("window", T0 + s(30))], settings={"did": DID, "say": SAY})
    (line,) = log(r)
    assert (line.what, line.why, line.key) == ("One end only (bottom)", "One end only · stairs lit 20 s · night", False)
    assert line.sentence == ("Only the bottom sensor saw someone: nothing at the top within 30 s. "
                             "It’s night, so the stairs go off 20 s later.")


def test_no_line_by_day():
    assert log(run(DIR, [a_state(T0, m_=2.3, period="day"), b_state(T0 + s(3), period="day")])) == []


# --- the top sensor's limit (0.2) -------------------------------------------------------------

def test_top_beyond_limit_ignored_going_down():
    r = run(DIR_TOP, [b_on(T0, m_=3.4)])
    assert outcomes(r) == [] and trips(r)[-1]["did"] == "Ignored: farther than 1.5 m"
    assert trips(r)[-1] == {"at": T0, "dir": "near", "s": None, "m": None, "ignored": True,
                            "did": "Ignored: farther than 1.5 m"}  # `m` stays the bottom's distance
    assert memory(r).get("first") is None
    (line,) = log(r)
    assert (line.what, line.why) == ("Top sensor 3.4 m away", "Farther than 1.5 m · ignored")
    assert line.sentence == ("The top sensor saw someone 3.4 m away. It only counts within 1.5 m, "
                             "so this was someone walking past upstairs and nothing was lit.")


def test_top_beyond_limit_ignored_going_up_too():       # owner, 2026-12-12: it decides whether it counts at all
    r = run(DIR_TOP, [a_on(T0, m_=2.0), b_on(T0 + s(4), m_=3.4)])
    assert outcomes(r) == [] and memory(r)["first"] == "a"   # the passage stays open for a top within the limit
    assert outcomes(run(DIR_TOP, [a_on(T0, m_=2.0), b_on(T0 + s(4), m_=3.4), b_on(T0 + s(6), m_=1.2)])) == ["up"]


def test_top_without_distance_counts():
    assert outcomes(run(DIR_TOP, [a_on(T0, m_=2.0), b_on(T0 + s(4), m_=None)])) == ["up"]
    assert outcomes(run(DIR_TOP, [b_on(T0, m_=1.0), a_on(T0 + s(5), m_=2.4)])) == ["down"]
    assert outcomes(run(DIR_TOP, [b_on(T0, m_=3.4), a_on(T0 + s(5), m_=2.4)], settings={"b_max_m": 0})) == ["down"]


def test_admits_no_far_top():
    from .blocktest import _ctx
    from custom_components.roomwise.house import HouseSettings

    settings = {**SETTINGS, "b_distance": TOP_M, "b_max_m": 1.5}
    for m_, want in ((3.4, False), (1.2, True)):
        f = b_on(T0, m_=m_)
        ctx = _ctx(T0, "night", {**f.states, TOP: f.inp.new}, HouseSettings())
        assert Direction().admits(settings, {"first": "a", "at": T0.isoformat()}, f.inp, ctx) is want
