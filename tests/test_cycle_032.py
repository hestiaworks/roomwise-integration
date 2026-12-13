"""0.3.2 (F4, F5): a pause mid-cycle is not the end, and a plug that drops out pauses the cycle.

Real traces, generic ids: a washer drew 0-3.3 W for 6.6 min mid-wash and went back to 66-135 W; a dryer
sat at 1.5 W for 5.7 min; a plug was gone 16 h with the cycle running, and read 25 W, then 0 on return."""

from custom_components.roomwise.blocks.appliance import DEFAULTS, Appliance
from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.blocks.cycle import FINISHED, IDLE, RUNNING, CycleDetector, Settings, next_check
from custom_components.roomwise.recipes import LIBRARY

from .blocktest import T0, TZ, cmds, configured, helper, live, log, m, memory, outcomes, run, start, state, timer, timers
from .test_cycle_detector import ENERGY, OWN, POWER, energy, power

# no "finish_min" of its own: the default counts
DEFAULT_ONLY = {k: v for k, v in OWN.items() if k not in ("finish_min", "start_w", "start_min", "idle_w", "finished_min", "lockout_min")}
APP = configured(Appliance(), DEFAULT_ONLY)
APP_3 = configured(Appliance(), OWN)                    # the old default, set explicitly

S10 = Settings(10, 2, 5, 10, 60, 5, True)


def _wash(feeds_after_pause, pause_min=6.6):
    """Running 20 min at 100 W, a pause at ~1 W, then whatever follows."""
    t = T0
    feeds = [power(t, 100), timer("check", t + m(2)), power(t + m(20), 3.3), power(t + m(20 + pause_min) - m(0.1), 0.5)]
    return feeds, t + m(20 + pause_min)


def test_the_default_finished_after_is_10_minutes():
    assert DEFAULTS["finish_min"] == 10
    fields = {f.key: f.default for f in LIBRARY["appliance"].inputs}
    assert fields["finish_min"] == 10


def test_a_washer_pause_of_6_6_min_does_not_finish_the_cycle():
    feeds, back = _wash([])
    r = run(APP, [*feeds, power(back, 66), power(back + m(10), 135), power(back + m(40), 2),
                  timer("check", back + m(50))])
    # the quiet at the end lasts 10 min: finished once, at the real end
    assert outcomes(r) == ["started", "finished"]


def test_the_washer_pause_is_not_finished_at_any_moment_in_it():
    feeds, back = _wash([])
    r = run(APP, [*feeds, timer("check", T0 + m(20 + 6.6))] if False else feeds)
    assert outcomes(r) == ["started"]
    assert helper(r, "cycle").state == "running"


def test_a_dryer_pause_of_5_7_min_does_not_finish_the_cycle():
    r = run(APP, [power(T0, 1800), timer("check", T0 + m(2)), power(T0 + m(30), 1.5), power(T0 + m(35.7), 1500)])
    assert outcomes(r) == ["started"] and memory(r)["cycle"]["state"] == RUNNING


def test_the_old_default_set_by_hand_still_finishes_after_3_min():
    r = run(APP_3, [power(T0, 1800), timer("check", T0 + m(2)), power(T0 + m(30), 1.5), timer("check", T0 + m(33))])
    assert outcomes(r) == ["started", "finished"]


# --- never two "finished" for one cycle -------------------------------------------------------------------

def test_a_restart_after_a_long_pause_is_the_same_cycle_and_is_told_finished_once():
    """Quiet 12 min: finished at 10 min as the settings say; the machine goes on at 12 min (the 5 min lockout ends at 45)."""
    d = CycleDetector(S10)
    d.power(100, T0); d.tick(T0 + m(2))
    d.power(1, T0 + m(30)); d.tick(T0 + m(40))
    assert d.state == FINISHED and d.events == ["started", "finished"]
    d.power(120, T0 + m(42)); d.tick(T0 + m(45))
    assert d.state == RUNNING and d.started_at == T0 + m(2) and d.events[2:] == ["resumed"]
    d.power(1, T0 + m(80)); d.tick(T0 + m(90))
    assert d.state == FINISHED and d.events[3:] == ["finished_again"]
    assert d.events.count("finished") == 1 and d.events.count("started") == 1


def test_the_block_tells_the_resumed_cycle_once_and_says_so_in_activity():
    f = [power(T0, 100), timer("check", T0 + m(2)), power(T0 + m(30), 1), timer("check", T0 + m(40)),
         power(T0 + m(42), 120), timer("check", T0 + m(45)), power(T0 + m(80), 1), timer("check", T0 + m(90))]
    r = run(APP, f)
    assert outcomes(r) == ["started", "finished"]
    assert len(cmds(r)) == 2
    whats = [line.what for line in log(r)]
    assert any("carried on" in w for w in whats) and any("finished again" in w for w in whats)


def test_a_restart_long_after_finishing_is_a_new_cycle():
    d = CycleDetector(S10)
    d.power(100, T0); d.tick(T0 + m(2)); d.power(1, T0 + m(30)); d.tick(T0 + m(40))
    d.power(100, T0 + m(120)); d.tick(T0 + m(122))
    assert d.events == ["started", "finished", "started"]


# --- F5: the plug is out ---------------------------------------------------------------------------------

def _out(t, state="unavailable"):
    from .blocktest import state as state_feed
    return state_feed(POWER, Reading(state, {}, changed=t, reported=t), t, old=Reading("100"))


def test_while_the_plug_is_out_the_cycle_is_paused_not_running_not_finished():
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20))], now=T0 + m(25))
    assert helper(r, "cycle").state == "paused"
    assert outcomes(r) == ["started"]
    assert live(r)["hero"] == "Paused · plug offline since 01:20"
    assert timers(r)["check"] == T0 + m(50)                       # gives up 30 min after it went out


def test_unknown_is_out_too():
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20), "unknown")], now=T0 + m(25))
    assert helper(r, "cycle").state == "paused"


def test_back_within_30_min_the_cycle_continues_and_the_gap_is_not_in_the_duration():
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20)), power(T0 + m(38), 90),
                  power(T0 + m(60), 1), timer("check", T0 + m(70))])
    assert outcomes(r) == ["started", "finished"]
    # started 01:02, finished 02:10 = 68 min, 18 of them out
    assert "50 min" in cmds(r)[1][2]["message"], cmds(r)[1]
    assert memory(r)["cycle"]["paused_s"] == 18 * 60


def test_finishing_needs_the_quiet_to_last_after_the_plug_is_back():
    """It went out quiet and came back quiet: the 10 min count from the return, not from before."""
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), power(T0 + m(20), 1), _out(T0 + m(22)),
                  power(T0 + m(40), 1)])
    assert outcomes(r) == ["started"] and timers(r)["check"] == T0 + m(50)


def test_out_longer_than_30_min_ends_the_cycle_without_a_finished_and_activity_says_when():
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20)), timer("check", T0 + m(50))])
    assert outcomes(r) == ["started"] and len(cmds(r)) == 1
    assert helper(r, "cycle").state == "idle"
    (line,) = [x for x in log(r) if "offline" in x.what]
    assert "01:20" in line.sentence and "01:50" in line.sentence and "without" in line.sentence
    assert timers(r) == {}


def test_the_16_hour_outage_is_not_a_17_hour_cycle_and_the_return_is_not_a_finish():
    """Real: out 22:17 -> 14:18, back at 25 W then 0. Nothing called finished."""
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20)), timer("check", T0 + m(50)),
                  power(T0 + m(20 + 16 * 60), 25), power(T0 + m(21 + 16 * 60), 0)])
    assert outcomes(r) == ["started"]
    assert helper(r, "cycle").state == "idle"
    assert [c for c in cmds(r) if "finished" in str(c)] == []


def test_a_late_return_with_no_timer_between_is_still_lost():
    """HA was off: the first input is the return itself, 16 h later."""
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20)), power(T0 + m(20 + 16 * 60), 25)])
    assert outcomes(r) == ["started"] and helper(r, "cycle").state == "idle"
    assert any("offline" in x.what for x in log(r))


def test_a_plug_out_when_nothing_runs_does_not_pause_anything():
    r = run(APP, [_out(T0), timer("check", T0 + m(40))])
    assert outcomes(r) == [] and helper(r, "cycle").state == "idle"


def test_start_with_the_plug_out_pauses_a_running_cycle():
    mem = memory(run(APP, [power(T0, 100), timer("check", T0 + m(2))]))
    r = run(APP, [start(T0 + m(20))], memory=mem, states={POWER: Reading("unavailable")}, now=T0 + m(25))
    assert helper(r, "cycle").state == "paused"


def test_pause_is_not_a_new_start_on_return():
    r = run(APP, [power(T0, 100), timer("check", T0 + m(2)), _out(T0 + m(20)), power(T0 + m(25), 100)])
    assert outcomes(r) == ["started"] and helper(r, "cycle").state == "running"


def test_the_detector_alone_pauses_and_counts_the_gap():
    d = CycleDetector(S10)
    d.power(100, T0); d.tick(T0 + m(2))
    d.power(None, T0 + m(10))
    assert d.paused and d.state == RUNNING and next_check(d, T0 + m(10)) == T0 + m(40)
    d.power(80, T0 + m(15))
    assert not d.paused and d.paused_s == 300 and d.attributes()["paused_min"] == 5.0


def test_a_plug_that_reports_kw_is_read_in_watts():
    """F17: 0.4 kW is 400 W, above the 10 W start power."""
    r = run(APP, [state(POWER, Reading("0.4", {"unit_of_measurement": "kW"}, changed=T0), T0), timer("check", T0 + m(2))])
    assert outcomes(r) == ["started"]


# --- fix wave N3 -------------------------------------------------------------------------------------------

def test_a_cycle_taken_over_finished_never_tells_finished_again():
    from custom_components.roomwise.blocks.appliance import seed
    snap = seed("finished", {"started_at": (T0).isoformat(), "finished_at": (T0 + m(60)).isoformat(),
                             "energy_kwh": 0.9, "cost": 4.0}, None)
    d = CycleDetector(S10, snap)
    d.power(100, T0 + m(70)); d.tick(T0 + m(72))
    assert d.events == ["resumed"]
    d.power(1, T0 + m(100)); d.tick(T0 + m(110))
    assert d.events == ["resumed", "finished_again"]


# --- fix wave N7: no "Paused" for the start-up grace -----------------------------------------------------------

def test_a_plug_out_for_40_seconds_after_a_restart_is_not_shown_as_paused():
    mem = memory(run(APP, [power(T0, 100), timer("check", T0 + m(2))]))
    r = run(APP, [start(T0 + m(20))], memory=mem, states={POWER: Reading("unavailable")}, now=T0 + m(20) + m(0.7))
    assert helper(r, "cycle").state == "running" and live(r)["hero"].startswith("Running")
    r = run(APP, [start(T0 + m(20))], memory=mem, states={POWER: Reading("unavailable")}, now=T0 + m(23))
    assert helper(r, "cycle").state == "paused" and live(r)["hero"].startswith("Paused")
