"""Humidity rise and baseline: the drawn bath, 51 → 63 % in 6 min, off at ≤ 56 %."""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.humidity import (
    HumidityBaseline,
    Sample,
    add_sample,
    baseline_done,
    limit_line,
    off_line,
    on_line,
    reached,
    rise,
)

from .blocktest import (
    T0,
    configured,
    live,
    log,
    m,
    memory,
    num_r,
    outcomes,
    run,
    start,
    state,
    timer,
    timers,
    unavailable,
)

HUM = "sensor.bathroom_temp_sensor_humidity"
SETTINGS = {"humidity": HUM, "name": "Bath fan", "by": 8, "within_s": 600, "level": 75, "margin": 5,
            "max_s": 3600}
HB = configured(HumidityBaseline(), SETTINGS)


def series(points) -> tuple[Sample, ...]:
    return tuple(Sample(T0 + m(t), float(v)) for t, v in points)


def hum(t, v):
    return state(HUM, num_r(v, "%", t), t)


def hum_unavailable(t):
    return state(HUM, unavailable(t), t)


# --- the pure functions ------------------------------------------------------------

def test_rise_8_in_10_min_gives_baseline_51():
    assert rise(series([(0, 51), (2, 52), (4, 58), (6, 63)]), T0 + m(6), 8, 600) == (True, 51.0)


def test_creep_below_threshold_is_not_a_rise():
    assert rise(series([(0, 60), (5, 63), (10, 66)]), T0 + m(10), 8, 600) == (False, None)


def test_slow_rise_outside_window_is_not_a_rise():
    assert rise(series([(0, 51), (11, 60)]), T0 + m(11), 8, 600)[0] is False


def test_rise_off_at_zero_and_on_no_samples():
    assert rise(series([(0, 51), (6, 63)]), T0 + m(6), 0, 600) == (False, None)
    assert rise((), T0, 8, 600) == (False, None)


def test_a_fall_is_not_a_rise():
    assert rise(series([(0, 70), (6, 55)]), T0 + m(6), 8, 600) == (False, None)


def test_reaches_level():
    assert reached(series([(0, 74), (1, 75)]), 75) is True and reached(series([(0, 99)]), 0) is False
    assert reached(series([(0, 74)]), 75) is False and reached((), 75) is False


def test_done_at_baseline_plus_margin():
    assert baseline_done(56.0, 51.0, 5) is True and baseline_done(57.0, 51.0, 5) is False
    assert baseline_done(None, 51.0, 5) is False      # unavailable: not done
    assert baseline_done(56.3, 51.3, 5) is True       # no float fuzz at the edge


def test_add_sample_keeps_only_the_window():
    kept = add_sample(series([(0, 51), (5, 52)]), Sample(T0 + m(12), 60.0), 600)
    assert kept == series([(5, 52), (12, 60)])


def test_log_builders():
    assert off_line("Bath fan", 56, 51, 5) == ("Bath fan off · humidity 56 %", "started at 51 % · margin +5")
    assert limit_line("Bath fan", 63) == ("Bath fan off · 60 min limit", "humidity still 63 %")
    assert limit_line("Bath fan", 63, minutes=45) == ("Bath fan off · 45 min limit", "humidity still 63 %")
    assert on_line("Bath fan", 51, 63, 6, 5, "01:52") == (
        "Bath fan on · humidity 51 → 63 % in 6 min", "51 % remembered · off at ≤ 56 % or 01:52")


# --- the block ---------------------------------------------------------------------

def test_registered():
    assert blocks.REGISTRY["humidity_baseline"].outcomes == ("on", "done")


def test_watches_the_humidity_sensor():
    assert HB.watches({}) == frozenset({HUM})


def test_block_on_then_done_and_log():
    r = run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(40), 56)])
    assert outcomes(r) == ["on", "done"]
    assert (log(r)[-1].what, log(r)[-1].why) == off_line("Bath fan", 56, 51, 5) == ("Bath fan off · humidity 56 %", "started at 51 % · margin +5")


def test_on_line_as_drawn():
    r = run(HB, [hum(T0, 51), hum(T0 + m(2), 52), hum(T0 + m(4), 58), hum(T0 + m(6), 63)])
    on = log(r)[-1]
    assert (on.what, on.why) == ("Bath fan on · humidity 51 → 63 % in 6 min", "51 % remembered · off at ≤ 56 % or 02:06")
    assert memory(r)["baseline"] == 51.0 and memory(r)["started"] == (T0 + m(6)).isoformat()
    assert timers(r) == {"max": T0 + m(66)}


def test_no_second_on_while_running():
    r = run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(9), 72)])
    assert outcomes(r) == ["on"] and memory(r)["baseline"] == 51.0


def test_level_turns_on_without_a_rise():
    r = run(HB, [hum(T0, 70), hum(T0 + m(20), 75)])
    assert outcomes(r) == ["on"] and log(r)[-1].what == "Bath fan on · humidity reached 75 %"


def test_creep_gives_nothing():
    assert outcomes(run(HB, [hum(T0, 60), hum(T0 + m(5), 63), hum(T0 + m(10), 66)])) == []


def test_max_time_ends_it_with_the_limit_line():
    r = run(HB, [hum(T0, 51), hum(T0 + m(6), 63), timer("max", T0 + m(66))])
    assert outcomes(r) == ["on", "done"]
    assert (log(r)[-1].what, log(r)[-1].why) == limit_line("Bath fan", 63)
    assert memory(r)["baseline"] is None and memory(r)["started"] is None


def test_unavailable_leaves_only_max():
    r = run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum_unavailable(T0 + m(7)), timer("max", T0 + m(66))])
    assert outcomes(r) == ["on", "done"] and log(r)[-1].what == "Bath fan off · 60 min limit"


def test_done_cancels_max():
    r = run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(40), 56), timer("max", T0 + m(66))])
    assert outcomes(r) == ["on", "done"] and timers(r) == {}


def test_baseline_survives_restart():
    mem = memory(run(HB, [hum(T0, 51), hum(T0 + m(6), 63)]))
    assert outcomes(run(HB, [start(T0 + m(20)), hum(T0 + m(30), 55)], memory=mem)) == ["done"]


def test_restart_rearms_max_from_the_start():
    mem = memory(run(HB, [hum(T0, 51), hum(T0 + m(6), 63)]))
    assert timers(run(HB, [start(T0 + m(20))], memory=mem)) == {"max": T0 + m(66)}


def test_live():
    assert live(run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(18), 66)]))["live"] == "66 % → off at ≤ 56 %"


def test_live_sub_and_idle():
    running = live(run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(18), 66)]))
    assert running["live_sub"] == "On 12 min · 51 % before the rise · at most until 02:06"
    assert live(run(HB, [hum(T0, 51)])) == {"live": "51 %", "live_sub": "waiting for a rise of 8 % in 10 min"}
    assert live(run(HB, [start(T0)])) == {"live": "No reading yet", "live_sub": "waiting for a rise of 8 % in 10 min"}
