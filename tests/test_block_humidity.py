"""Humidity rise and baseline: the drawn bath, 51 → 63 % in 6 min, off at ≤ 56 %."""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.humidity import (
    HumidityBaseline,
    Sample,
    add_sample,
    baseline_done,
    ends,
    limit_line,
    lowest,
    off_line,
    on_line,
    reached,
    rise,
    rise_from,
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


def test_slow_rise_in_1_percent_steps_over_20_min_is_not_a_rise():
    steps = [(i * 20 / 9, 51 + i) for i in range(10)]          # 51 → 60, no 10 min rises 8 %
    assert not any(rise(series(steps[:k + 1]), T0 + m(t), 8, 600)[0] for k, (t, _) in enumerate(steps))


# The sensor reports only on a change: a quiet 51 % still holds when the bath starts.

def test_quiet_value_carries_into_the_window():          # 51 reported 50 min ago, then 52…60 in 6 min
    s = series([(0, 51), (50, 52), (52, 54), (54, 57), (56, 60)])
    assert rise(s, T0 + m(56), 8, 600) == (True, 51.0)


def test_bath_peaking_at_59_still_rises():
    assert rise(series([(0, 51), (50, 52), (52, 54), (54, 57), (56, 59)]), T0 + m(56), 8, 600) == (True, 51.0)


def test_baseline_is_the_quiet_value_not_the_first_report():   # not 55: that would end 4 % early
    assert rise(series([(0, 51), (50, 55), (53, 63)]), T0 + m(53), 8, 600) == (True, 51.0)


def test_single_jump_after_quiet_is_a_rise_counted_from_the_window_start():
    s = series([(0, 51), (50, 63)])
    assert rise(s, T0 + m(50), 8, 600) == (True, 51.0)
    assert rise_from(s, T0 + m(50), 600) == Sample(T0 + m(40), 51.0)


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


def test_add_sample_keeps_the_window_and_the_carry_in():
    kept = add_sample(series([(-5, 50), (0, 51), (5, 52)]), Sample(T0 + m(12), 60.0), 600)
    assert kept == series([(0, 51), (5, 52), (12, 60)])         # the newest older one carries in


def test_lowest_and_ends():
    assert lowest(series([(0, 70), (20, 75)])) == 70.0 and lowest(()) is None
    assert ends(56.0, 51.0, 5, 75) is True and ends(None, 51.0, 5, 75) is False
    assert ends(75.0, 72.0, 5, 75) is False and ends(74.0, 72.0, 5, 75) is True   # not while at the level
    assert ends(76.0, 72.0, 5, 0) is True                                         # level off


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


def test_quiet_then_jump_in_the_block():
    r = run(HB, [hum(T0, 51), hum(T0 + m(50), 63)])
    assert outcomes(r) == ["on"] and memory(r)["baseline"] == 51.0
    assert log(r)[-1].what == "Bath fan on · humidity 51 → 63 % in 10 min"


def test_quiet_then_bath_in_the_block():
    r = run(HB, [hum(T0, 51), hum(T0 + m(50), 52), hum(T0 + m(52), 54), hum(T0 + m(54), 57), hum(T0 + m(56), 59)])
    assert outcomes(r) == ["on"] and memory(r)["baseline"] == 51.0


def test_readings_kept_for_the_time_limit():
    r = run(HB, [hum(T0, 51), hum(T0 + m(30), 52), hum(T0 + m(50), 53)])
    assert [x["value"] for x in memory(r)["samples"]] == [51.0, 52.0, 53.0]


def test_level_run_not_done_while_still_at_the_level():   # was on, done, on
    r = run(HB, [hum(T0, 70), hum(T0 + m(20), 75), hum(T0 + m(25), 76), hum(T0 + m(30), 75)])
    assert outcomes(r) == ["on"] and memory(r)["baseline"] == 70.0
    r = run(HB, [hum(T0, 70), hum(T0 + m(20), 75), hum(T0 + m(25), 76), hum(T0 + m(40), 74)])
    assert outcomes(r) == ["on", "done"]


def test_no_level_restart_after_max_until_below_the_level():
    feeds = [hum(T0, 70), hum(T0 + m(20), 75), hum(T0 + m(30), 78), timer("max", T0 + m(80))]
    r = run(HB, [*feeds, hum(T0 + m(81), 77), hum(T0 + m(90), 76)])
    assert outcomes(r) == ["on", "done"]
    r = run(HB, [*feeds, hum(T0 + m(81), 74), hum(T0 + m(90), 76)])
    assert outcomes(r) == ["on", "done", "on"]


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
    assert live(run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(18), 66)]))["live"] == "66 % → off at ≤ 56 % or 02:06"


def test_live_sub_and_idle():
    running = live(run(HB, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(18), 66)]))
    assert running["live_sub"] == "On 12 min · 51 % before the bath"      # as the canvas
    assert live(run(HB, [hum(T0, 51)])) == {"live": "51 %", "live_sub": "waiting for a rise of 8 % in 10 min"}
    assert live(run(HB, [start(T0)])) == {"live": "No reading yet", "live_sub": "waiting for a rise of 8 % in 10 min"}
