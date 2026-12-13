"""The appliance cycle moves into Roomwise: the Appliance Cycle module's detector (`blocks/cycle.py`)
and the Appliance block detecting its own cycle from the plug's power (made-up ids throughout).

The detector had no tests upstream; its rules are written down here."""

from datetime import datetime, timezone

from custom_components.roomwise.blocks.appliance import Appliance
from custom_components.roomwise.blocks.base import HelperValue, Reading
from custom_components.roomwise.blocks.cycle import FINISHED, IDLE, RUNNING, CycleDetector, Settings, next_check

from .blocktest import T0, TZ, Feed, at, cmds, configured, helper, live, log, m, memory, outcomes, run, start, state, timer, timers

S = Settings(10, 2, 5, 3, 60, 5, True)

POWER = "sensor.washer_plug_power"
ENERGY = "sensor.washer_plug_energy"
PRICE = "sensor.electricity_price_now"
OWN = {"power": POWER, "energy": ENERGY, "own_cycle": True, "name": "Washing machine", "emoji": "🧺",
       "currency": "UAH", "targets": ["notify.phone"], "notify_start": True, "notify_finish": True,
       "start_w": 10, "start_min": 2, "idle_w": 5, "finish_min": 3, "finished_min": 60, "lockout_min": 5}
APP_OWN = configured(Appliance(), OWN)
APP_OWN_MONTHLY = configured(Appliance(), {**OWN, "monthly": True})


def running(s: Settings) -> CycleDetector:
    """Running since T0 - 8 min, still drawing 1800 W."""
    d = CycleDetector(s)
    d.power(1800, T0 - m(10))
    d.tick(T0 - m(8))
    assert d.state == RUNNING
    return d


def finished_at(s: Settings, t: datetime) -> CycleDetector:
    d = CycleDetector(s)
    d.power(1800, t - m(20))
    d.tick(t - m(18))
    d.power(2, t - m(3))
    d.tick(t)
    assert d.state == FINISHED and d.finished_at == t
    return d


def power(t: datetime, w: float | None) -> Feed:
    return state(POWER, Reading("unavailable" if w is None else str(w), {"unit_of_measurement": "W"}, changed=t), t)


def energy(t: datetime, kwh: float) -> Feed:
    return state(ENERGY, Reading(str(kwh), {"unit_of_measurement": "kWh"}, changed=t), t)


# --- The detector, as Appliance Cycle had it ----------------------------------------------------

def test_starts_after_power_above_for_2_min():
    d = CycleDetector(S); d.power(1800, T0); d.tick(T0 + m(1))
    assert d.state == IDLE; d.tick(T0 + m(2)); assert d.state == RUNNING and d.started_at == T0 + m(2)


def test_pause_mid_wash_does_not_finish():
    d = running(S); d.power(2, T0); d.power(300, T0 + m(2)); d.tick(T0 + m(4))
    assert d.state == RUNNING


def test_finishes_then_idle_after_60_min():
    d = running(S); d.power(2, T0); d.tick(T0 + m(3)); assert d.state == FINISHED
    d.tick(T0 + m(63)); assert d.state == IDLE


def test_door_opened_after_finish_is_ignored_within_5_min():
    d = finished_at(S, T0); d.power(50, T0 + m(1)); d.tick(T0 + m(4)); assert d.state == FINISHED


def test_energy_and_cost_at_the_price_of_the_moment():
    d = running(S); d.energy(10.0, 4.32, T0); d.energy(10.5, 4.32, T0 + m(10)); d.energy(10.6, 7.20, T0 + m(20))
    assert (d.energy_kwh, d.cost) == (0.6, round(0.5 * 4.32 + 0.1 * 7.20, 4))


def test_counter_glitch_ignored():
    d = running(S); d.energy(10.0, 4.0, T0); d.energy(99.0, 4.0, T0 + m(1)); assert d.energy_kwh == 0.0


def test_snapshot_round_trip_and_bad_snapshot_ignored():
    d = running(S); assert CycleDetector(S, d.snapshot()).snapshot() == d.snapshot()
    assert CycleDetector(S, {"state": "weird"}).state == IDLE


def test_unavailable_power_freezes():
    d = running(S); d.power(None, T0); d.tick(T0 + m(29)); assert d.state == RUNNING and d.paused


# --- next_check -----------------------------------------------------------------------------------

def test_next_check_is_the_earliest_instant_tick_could_change_it():
    d = CycleDetector(S)
    assert next_check(d, T0) is None                       # nothing read yet
    d.power(1800, T0)
    assert next_check(d, T0) == T0 + m(2)                  # start duration
    d.tick(T0 + m(2))
    assert next_check(d, T0 + m(2)) is None                # running, drawing
    d.power(2, T0 + m(50))
    assert next_check(d, T0 + m(50)) == T0 + m(53)         # finish duration
    d.tick(T0 + m(53))
    assert next_check(d, T0 + m(53)) == T0 + m(113)        # "finished" shown for 60 min
    d.power(50, T0 + m(54))                                # the door opened: a restart is ignored for 5 min
    assert next_check(d, T0 + m(54)) == T0 + m(58)


# --- The Appliance block detecting its own cycle ----------------------------------------------------

def test_block_outcomes_at_the_detectors_instants():
    r = run(APP_OWN, [power(T0, 1800), timer("check", T0 + m(2)), power(T0 + m(90), 2), timer("check", T0 + m(93))])
    assert outcomes(r) == ["started", "finished"] and timers(r) == {"check": T0 + m(153)}


def test_block_sends_the_0_1_notices_from_the_detectors_attributes():
    r = run(APP_OWN, [power(at("17:36"), 1800), timer("check", at("17:38")), energy(at("17:40"), 10.0),
                      energy(at("19:00"), 10.9), power(at("19:17"), 2), timer("check", at("19:20"))],
            tariff_at={at("00:00"): ("Day", 4.8)})
    assert cmds(r) == [
        ("notify", ("notify.phone",), {"title": "Washing machine", "message": "🧺 Washing machine started · 17:38"}),
        ("notify", ("notify.phone",), {"title": "Washing machine",
                                       "message": "🧺 Washing machine finished · 1 h 42 min · 0.90 kWh · 4.32 UAH"}),
    ]


def test_without_targets_the_outcome_carries_the_notice_for_its_branch():
    r = run(APP_OWN, [power(T0, 1800), timer("check", T0 + m(2))], settings={"targets": []})
    assert cmds(r) == [] and outcomes(r) == ["started"]
    assert [line.what for line in log(r)] == ["🧺 Washing machine started · 01:02"]
    assert log(r)[0].why == "Above 10 W for 2 min"


def test_price_from_a_price_sensor_setting():
    r = run(APP_OWN, [power(T0, 1800), timer("check", T0 + m(2)), energy(T0 + m(3), 1.0),
                      Feed(T0 + m(4), energy(T0 + m(4), 1.5).inp, {PRICE: Reading("2.0")})],
            settings={"price": PRICE}, tariff_at={T0: ("Day", 9.0)})
    assert memory(r)["cycle"]["cost"] == 1.0


def test_monthly_split_by_zone():
    b = at("22:30")
    feeds = [power(b, 1800), timer("check", b + m(2)), energy(b + m(2), 10.0), energy(b + m(20), 10.4),
             energy(b + m(40), 10.6)]
    r = run(APP_OWN_MONTHLY, feeds, tariff_at={b: ("Day", 7.2), b + m(30): ("Night", 4.32)})
    assert memory(r)["monthly"]["2026-12"] == {"Day": 0.4, "Night": 0.2}
    assert helper(r, "monthly_night") == HelperValue(0.2, {"last_reset": "2026-12-01T00:00:00+02:00"})
    assert helper(r, "monthly_day").state == 0.4


def test_monthly_every_zone_is_published_and_a_new_month_starts_at_0():
    b = at("22:30")
    r = run(APP_OWN_MONTHLY, [energy(b, 10.0), energy(b + m(10), 10.1)], tariff_at={b: ("Day", 7.2), b + m(90): ("Night", 4.32)})
    assert helper(r, "monthly_night").state == 0.0
    jan = datetime.fromisoformat("2027-01-01T00:30:00+02:00")
    r = run(APP_OWN_MONTHLY, [energy(jan, 10.3)], memory=memory(r), tariff_at={b: ("Night", 4.32)})
    assert memory(r)["monthly"] == {"2027-01": {"Night": 0.2}}


def test_cycle_helper_is_the_detectors_state_and_attributes():
    r = run(APP_OWN, [power(T0, 1800), timer("check", T0 + m(2))])
    assert helper(r, "cycle") == HelperValue("running", {"started_at": (T0 + m(2)).astimezone(TZ).isoformat(), "finished_at": None,
                                                         "energy_kwh": 0.0, "cost": None})


def test_cycle_times_are_written_in_local_time_as_appliance_cycle_wrote_them():
    """Engine M5: `started_at` reads 03:02+02:00, not 01:02+00:00 (the 0.1 sensor wrote local time)."""
    r = run(APP_OWN, [power(T0.astimezone(timezone.utc), 1800), timer("check", (T0 + m(2)).astimezone(timezone.utc))])
    started = helper(r, "cycle").attrs["started_at"]
    assert started == (T0 + m(2)).astimezone(TZ).isoformat() and started.endswith("+02:00")


def test_restart_keeps_the_cycle():
    mem = memory(run(APP_OWN, [power(T0, 1800), timer("check", T0 + m(2))]))
    assert live(run(APP_OWN, [start(T0 + m(40))], memory=mem,
                    states={POWER: Reading("1800", {"unit_of_measurement": "W"})}))["hero"] == "Running · 38 min"


def test_live_says_what_it_draws():
    r = run(APP_OWN, [power(at("18:40"), 1840), timer("check", at("18:42"))], now=at("19:20"))
    v = live(r)
    assert (v["live"], v["live_sub"]) == ("Running · 38 min", "started 18:42 · drawing 1,840 W")


def test_without_own_cycle_it_reads_the_cycle_sensor_as_0_1():
    r = run(configured(Appliance(), {**OWN, "own_cycle": False, "sensor": "sensor.washer_cycle"}),
            [state("sensor.washer_cycle", Reading("running"), T0, old=Reading("idle")), power(T0, 1800)])
    assert outcomes(r) == ["started"] and timers(r) == {}
    assert helper(r, "cycle").available is False


# --- 0.2 Task 23: what Washing machine · Now draws ---------------------------------------------

def test_power_samples_of_the_cycle_are_kept_for_the_chart():
    r = run(APP_OWN, [power(at("18:40"), 1840), timer("check", at("18:42")), power(at("18:50"), 300),
                      power(at("18:50") + m(0.2), 310), power(at("19:10"), 1900)], now=at("19:20"))
    # a reading under 30 s after the last one is left out; the cycle's start is the first point
    assert [w for _, w in memory(r)["power"]] == [1840, 300, 1900]
    v = live(r)
    assert v["cycle"]["state"] == "running" and v["cycle"]["power"] == memory(r)["power"]
    assert [k for k, _ in v["pw"]] == ["Energy so far", "Cost so far", "Last cycle"]


def test_a_new_cycle_starts_a_new_chart_and_the_last_one_is_remembered():
    r = run(APP_OWN, [power(at("17:36"), 1800), timer("check", at("17:38")), power(at("19:17"), 2),
                      timer("check", at("19:20"))])
    assert memory(r)["last"] == {"started": at("17:38").astimezone(TZ).isoformat(), "finished": at("19:20").astimezone(TZ).isoformat()}
    assert dict(live(r)["pw"])["Last cycle"] == "1 h 42 min"
    r = run(APP_OWN, [power(at("21:00"), 1800), timer("check", at("21:02"))], memory=memory(r))
    assert [w for _, w in memory(r)["power"]] == [1800]
