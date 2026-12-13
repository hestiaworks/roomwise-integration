"""Sensor watchdog: a sensor unavailable (or silent) for 2 h is reported, in the old automation's
words — a persistent notification with the sensor's name and since when, and a short phone
message. Made-up ids throughout."""

from datetime import datetime

from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.blocks.watchdog import Watchdog
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

from .blocktest import T0, Feed, cmds, configured, helper, live, log, m, memory, outcomes, run, start, timer, timers
from .blocktest import state as state_feed
from .blocktest import trigger as trigger_feed

E = "sensor.fixture_bath_temperature_sensor"
E2 = "sensor.office_temp_sensor_temperature"
NAME = "Bathroom Temp Sensor"
SETTINGS = {"entities": [E, E2], "when": "unavailable", "for_min": 120}
WD = configured(Watchdog(), SETTINGS)
TOLD = ("notify", ("persistent",), {
    "title": "Zigbee sensor stopped reporting",
    "message": "Bathroom Temp Sensor has been silent since 11 Dec 01:00. Press the button on the device."})


def unavailable_at(entity: str, t: datetime, last: datetime | None = None) -> Feed:
    """The sensor goes unavailable at `t`; `last`: when its last reading came (unknown: None)."""
    old = Reading("21.5", {"friendly_name": NAME}, changed=last, reported=last)
    return trigger_feed(entity, Reading("unavailable", {"friendly_name": NAME}, changed=t, reported=t), t, old=old)


def back_at(entity: str, t: datetime) -> Feed:
    return state_feed(entity, Reading("21.7", {"friendly_name": NAME}, changed=t, reported=t), t,
                      old=Reading("unavailable"))


def test_watchdog_after_2_h_unavailable():
    r = run(WD, [unavailable_at("sensor.fixture_bath_temperature_sensor", T0), timer("sensor.fixture_bath_temperature_sensor", T0 + m(120))])
    assert outcomes(r) == ["silent"] and memory(r)["sensor.fixture_bath_temperature_sensor"] == T0.isoformat()
    assert cmds(r)[0] == ("notify", ("persistent",), {"title": "Zigbee sensor stopped reporting", "message": "Bathroom Temp Sensor has been silent since 11 Dec 01:00. Press the button on the device."})


def test_watchdog_back_before_2_h_cancels():
    assert outcomes(run(WD, [unavailable_at(E, T0), back_at(E, T0 + m(30))])) == []


def test_watchdog_live():
    assert live(run(WD, [unavailable_at(E, T0)], now=T0 + m(190)))["live"] == "1 silent · Bathroom Temp Sensor, 3 h 10 min"


def test_back_clears_memory_and_timer():
    r = run(WD, [unavailable_at(E, T0), back_at(E, T0 + m(30))])
    assert memory(r) == {} and timers(r) == {}


def test_timer_is_named_by_entity_and_counts_from_going_unavailable():
    r = run(WD, [unavailable_at(E, T0, last=T0 - m(40))])
    assert timers(r) == {E: T0 + m(120)}


def test_since_is_its_last_reading_as_the_old_automation_said():
    r = run(WD, [unavailable_at(E, T0, last=T0 - m(40)), timer(E, T0 + m(120))])
    assert memory(r)[E] == (T0 - m(40)).isoformat()
    assert "silent since 11 Dec 00:20." in cmds(r)[0][2]["message"]


def test_phone_targets_get_the_short_message():
    r = run(WD, [unavailable_at(E, T0), timer(E, T0 + m(120))],
            settings={"notify_targets": ["persistent", "notify.phone"]})
    assert cmds(r) == [TOLD, ("notify", ("notify.phone",), {"message": "Check the disconnected sensors"})]


def test_each_silent_sensor_is_told_once():
    r = run(WD, [unavailable_at(E, T0), unavailable_at(E2, T0 + m(10)), timer(E, T0 + m(120)),
                 timer(E2, T0 + m(130))])
    assert outcomes(r) == ["silent", "silent"] and len(cmds(r)) == 2
    assert live(r)["live"].startswith("2 silent · ")


def test_back_while_home_assistant_was_off_is_not_told():
    """The timer fires late at the restart; the sensor reads again by then."""
    r = run(WD, [unavailable_at(E, T0), Feed(T0 + m(200), timer(E, T0 + m(200), late=True).inp,
                                             {E: Reading("21.7", changed=T0 + m(199))})])
    assert outcomes(r) == [] and memory(r) == {}


def test_start_picks_up_a_sensor_already_unavailable():
    r = run(WD, [Feed(T0, start(T0).inp, {E: Reading("unavailable", {"friendly_name": NAME}, changed=T0 - m(30))})])
    assert memory(r) == {E: (T0 - m(30)).isoformat()} and timers(r) == {E: T0 + m(90)}


def test_start_forgets_a_sensor_back_meanwhile():
    r = run(WD, [unavailable_at(E, T0), Feed(T0 + m(60), start(T0 + m(60)).inp, {E: Reading("21.7")})])
    assert memory(r) == {} and timers(r) == {}


def test_switched_on_looks_afresh():
    from custom_components.roomwise.blocks.base import Ctx

    states = {E: Reading("unavailable", changed=T0 - m(30)), E2: Reading("20.1")}
    ctx = Ctx(now=T0, period="night", states=states, house=HouseSettings(), names={})
    res = Watchdog().switched_on(SETTINGS, {E2: (T0 - m(500)).isoformat()}, ctx)   # E2's memory is stale
    assert dict(res.memory) == {E: (T0 - m(30)).isoformat()}
    assert [(t.name, t.at) for t in res.timers] == [(E, T0 + m(90))]


def test_the_activity_line_is_key():
    r = run(WD, [unavailable_at(E, T0), timer(E, T0 + m(120))])
    (line,) = log(r)
    assert line.key and line.what == "Bathroom Temp Sensor silent" and line.why == "Unavailable for 2 h"


def test_silent_mode_tells_when_a_sensor_stops_reporting():
    wd = configured(Watchdog(), {**SETTINGS, "when": "silent"})
    reading = Reading("21.5", {"friendly_name": NAME}, changed=T0 - m(300), reported=T0 - m(10))
    r = run(wd, [Feed(T0, start(T0).inp, {E: reading})])
    assert timers(r)[E] == T0 + m(110)
    r = run(wd, [Feed(T0, start(T0).inp, {E: reading}), timer(E, T0 + m(110))])
    assert outcomes(r) == ["silent"] and memory(r) == {E: (T0 - m(10)).isoformat()}
    assert "silent since 11 Dec 00:50." in cmds(r)[0][2]["message"]


def test_silent_mode_a_report_meanwhile_waits_again():
    wd = configured(Watchdog(), {**SETTINGS, "when": "silent"})
    r = run(wd, [Feed(T0, start(T0).inp, {E: Reading("21.5", reported=T0)}),
                 Feed(T0 + m(120), timer(E, T0 + m(120)).inp, {E: Reading("21.5", reported=T0 + m(100))})])
    assert outcomes(r) == [] and timers(r)[E] == T0 + m(220)


def test_recipe_builds_a_lane_on_every_sensor_and_the_block():
    a = new_from_recipe("watchdog", None, {"entities": [E, E2]}, "Battery sensors")
    when, block = [r for r in rows_of(a, HouseSettings()) if r.kind != "makes"]  # 0.2: and its MAKES row
    assert [(t.entity, t.to) for t in when.triggers] == [(E, "unavailable"), (E2, "unavailable")]
    assert block.block == "watchdog" and block.settings["for_min"] == 120
    assert block.settings["title"] == "Zigbee sensor stopped reporting"
    assert block.settings["notify_targets"] == ["persistent"]


def test_recipe_runs_end_to_end():
    a = new_from_recipe("watchdog", None, {"entities": [E]}, "Battery sensors")
    a = Automation(a.id, a.name, enabled=True, rows=rows_of(a, HouseSettings()))
    r = run(a, [unavailable_at(E, T0), timer(E, T0 + m(120))])
    assert cmds(r) == [TOLD]


def test_recipe_words():
    names = {E: NAME, E2: "Office Temp Sensor", "notify.phone": "Phone"}
    form = {"entities": [E, E2], "when": "unavailable", "for_min": 120, "notify_targets": ["persistent", "notify.phone"]}
    assert RECIPES["watchdog"].line(form, names) == "2 sensors unavailable for *2 h* → tell Home Assistant, Phone"


# --- 0.2: binary_sensor.sensors_silent ------------------------------------------------------------

def test_sensors_silent_binary():
    v = helper(run(WD, [unavailable_at(E, T0), timer(E, T0 + m(120))]), "silent")
    assert v.state is True and v.attrs == {"sensors": ["Bathroom Temp Sensor"], "since": T0.isoformat()}


def test_sensors_silent_is_off_until_the_wait_is_over():
    v = helper(run(WD, [unavailable_at(E, T0)], now=T0 + m(30)), "silent")
    assert v.state is False and v.attrs == {"sensors": [], "since": None}


def test_sensors_silent_is_made_only_when_asked():
    a = new_from_recipe("watchdog", None, {"entities": [E]}, "Sensor watchdog")
    (made,) = [r for r in rows_of(a, HouseSettings()) if r.kind == "makes"]
    assert (made.settings["id"], made.settings["domain"], made.settings["enabled"]) == (
        "binary_sensor.sensors_silent", "binary_sensor", False)
    a = new_from_recipe("watchdog", None, {"entities": [E], "sensors_silent": True}, "Sensor watchdog")
    (made,) = [r for r in rows_of(a, HouseSettings()) if r.kind == "makes"]
    assert made.settings["enabled"] is True


# --- 0.3.2 (F3): `unknown` is out too, and flipping between the two keeps the count -----------------

def _flip(entity, state_, t, old_state):
    return state_feed(entity, Reading(state_, {"friendly_name": NAME}, changed=t, reported=t), t,
                      old=Reading(old_state, {}, changed=t - m(1), reported=t - m(1)))


def test_a_real_outage_flipping_between_unavailable_and_unknown_is_told_once_after_the_limit():
    """The real trace (2.8 h, mostly `unknown`): every flip used to restart the 120 min."""
    flips = [(1, "unknown", "unavailable"), (3, "unavailable", "unknown"), (5, "unknown", "unavailable"),
             (60, "unavailable", "unknown"), (61, "unknown", "unavailable"), (110, "unavailable", "unknown")]
    r = run(WD, [unavailable_at(E, T0, last=T0 - m(5)), *[_flip(E, s_, T0 + m(at), o) for at, s_, o in flips],
                 timer(E, T0 + m(120))])
    assert outcomes(r) == ["silent"]
    assert memory(r)[E] == (T0 - m(5)).isoformat()                    # counted from the first time it went out


def test_unknown_alone_counts_as_out():
    r = run(WD, [_flip(E, "unknown", T0, "21.5"), timer(E, T0 + m(120))])
    assert outcomes(r) == ["silent"]


def test_a_flip_keeps_the_timer():
    r = run(WD, [unavailable_at(E, T0), _flip(E, "unknown", T0 + m(30), "unavailable")])
    assert timers(r) == {E: T0 + m(120)} and memory(r)[E] == T0.isoformat()


def test_only_a_real_value_ends_it():
    r = run(WD, [unavailable_at(E, T0), _flip(E, "unknown", T0 + m(30), "unavailable"), back_at(E, T0 + m(40))])
    assert memory(r) == {} and timers(r) == {} and outcomes(r) == []


def test_start_with_the_sensor_unknown_watches_it():
    r = run(WD, [start(T0)], states={E: Reading("unknown", changed=T0 - m(10), reported=T0 - m(10))})
    assert memory(r)[E] == (T0 - m(10)).isoformat() and timers(r) == {E: T0 + m(110)}
