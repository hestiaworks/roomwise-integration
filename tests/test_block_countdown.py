"""Clear the air (the toilet fan: off 15 min after the light goes off) and the general countdown."""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.base import Input, Reading
from custom_components.roomwise.blocks.countdown import ClearTheAir, CountdownAfterEvent
from custom_components.roomwise.model import Trigger

from .blocktest import T0, Feed, configured, live, log, m, memory, outcomes, run, start, timer, timers

FAN = "switch.toilet_inside_switch_fan"
LIGHT = "light.toilet_led"
SETTINGS = {"fan": FAN, "light": LIGHT, "name": "Toilet fan", "after_s": 900, "max_s": 3600}
CLEAR = configured(ClearTheAir(), SETTINGS)


def with_settings(block, **kw):
    return configured(ClearTheAir(), {**SETTINGS, **kw})


def _r(value: str, t, name: str | None = None) -> Reading:
    return Reading(value, {"friendly_name": name} if name else {}, changed=t, reported=t)


def state(entity, old, new, t, by_hand=False):
    return Feed(t, Input("state", entity=entity, old=_r(old, t), new=_r(new, t), by_hand=by_hand))


def fan_on_by_hand(t):
    return Feed(t, Input("trigger", entity=FAN, old=_r("off", t), new=_r("on", t, "Toilet fan"), by_hand=True))


def fan_on_by_roomwise(t):
    return Feed(t, Input("trigger", entity=FAN, old=_r("off", t), new=_r("on", t, "Toilet fan"), by_hand=False))


def fan_off_by_hand(t):
    return Feed(t, Input("state", entity=FAN, old=_r("on", t), new=_r("off", t, "Toilet fan"), by_hand=True))


def light_on(t):
    return Feed(t, Input("state", entity=LIGHT, old=_r("off", t), new=_r("on", t, "Toilet LED"), by_hand=True))


def light_off(t):
    return Feed(t, Input("state", entity=LIGHT, old=_r("on", t), new=_r("off", t, "Toilet LED"), by_hand=True))


# --- Clear the air ---------------------------------------------------------------------

def test_registered():
    assert blocks.REGISTRY["clear_air"].outcomes == ("done", "at_most")
    assert blocks.REGISTRY["countdown"].outcomes == ("done",)


def test_watches_fan_light_and_start_event():
    assert CLEAR.watches({}) == frozenset({FAN, LIGHT})
    presence = Trigger("state", entity="binary_sensor.toilet_presence_sensor_presence", to="off")
    assert CLEAR.watches({"start_event": presence}) == frozenset({FAN, LIGHT, presence.entity})


def test_toilet_count_starts_when_light_goes_off():
    r = run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(9))])
    assert timers(r) == {"end": T0 + m(24), "max": T0 + m(60)}
    assert (log(r)[-1].what, log(r)[-1].why) == ("Clearing the air · 15 min", "Toilet LED went off")


def test_light_on_at_start_waits_for_it_to_go_off():
    r = run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0)])
    assert timers(r) == {"max": T0 + m(60)}
    assert memory(r) == {"fan_on": T0.isoformat(), "light_seen": True, "ends": None, "from": None,
                           "by_hand": None}
    assert (log(r)[-1].what, log(r)[-1].why) == ("Turned on by hand", "Humidity didn’t rise")


def test_light_on_again_waits():
    r = run(CLEAR, [fan_on_by_hand(T0), light_on(T0 + m(1)), light_off(T0 + m(2)), light_on(T0 + m(5))])
    assert "end" not in timers(r)


def test_light_coming_on_while_counting_from_the_fan_waits_for_it_to_go_off():
    r = run(CLEAR, [fan_on_by_hand(T0), light_on(T0 + m(1))])
    assert timers(r) == {"max": T0 + m(60)}
    r = run(CLEAR, [fan_on_by_hand(T0), light_on(T0 + m(1)), light_off(T0 + m(3))])
    assert timers(r)["end"] == T0 + m(18)


def test_light_on_again_restart_setting():
    r = run(with_settings(CLEAR, on_light_back="restart"),
            [fan_on_by_hand(T0), light_on(T0 + m(1)), light_off(T0 + m(2)), light_on(T0 + m(5))])
    assert timers(r)["end"] == T0 + m(20)


def test_configured_start_event():   # e.g. presence ended instead of the light
    r = run(with_settings(CLEAR, start_event=Trigger("state", entity="binary_sensor.toilet_presence_sensor_presence", to="off")),
            [fan_on_by_hand(T0), state("binary_sensor.toilet_presence_sensor_presence", "on", "off", T0 + m(3))])
    assert timers(r)["end"] == T0 + m(18)


def test_start_event_from_storage_as_a_dict():
    r = run(with_settings(CLEAR, start_event={"kind": "state", "entity": "binary_sensor.p", "to": "off"}),
            [fan_on_by_hand(T0), state("binary_sensor.p", "on", "off", T0 + m(3))])
    assert timers(r)["end"] == T0 + m(18)


def test_light_never_on_counts_from_fan_start():      # bathroom by day
    assert timers(run(CLEAR, [fan_on_by_hand(T0)]))["end"] == T0 + m(15)


def test_fan_on_not_by_hand_is_not_clearing_the_air():
    r = run(CLEAR, [fan_on_by_roomwise(T0)])
    assert timers(r) == {} and memory(r)["fan_on"] is None


def test_done_ends_the_run():
    r = run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4)), timer("end", T0 + m(19))])
    assert outcomes(r) == ["done"] and timers(r) == {}
    assert (log(r)[-1].what, log(r)[-1].why) == ("Off · cleared the air", "15 min after the light went off")
    assert memory(r)["fan_on"] is None


def test_done_counted_from_the_fan_says_so():
    r = run(CLEAR, [fan_on_by_hand(T0), timer("end", T0 + m(15))])
    assert (log(r)[-1].what, log(r)[-1].why) == ("Off · cleared the air", "15 min after the fan started")


def test_at_most_60_min():
    assert outcomes(run(CLEAR, [light_on(T0), fan_on_by_hand(T0), timer("max", T0 + m(60))])) == ["at_most"]


def test_at_most_log_and_end_cancelled():
    r = run(CLEAR, [fan_on_by_hand(T0), light_on(T0 + m(1)), light_off(T0 + m(50)), timer("max", T0 + m(60))])
    assert outcomes(r) == ["at_most"] and timers(r) == {}
    assert (log(r)[-1].what, log(r)[-1].why) == ("Toilet fan off · 60 min limit", "Turned on by hand, humidity never rose")


def test_fan_off_by_hand_ends_quietly():
    r = run(CLEAR, [fan_on_by_hand(T0), fan_off_by_hand(T0 + m(3)), timer("end", T0 + m(15))])
    assert outcomes(r) == [] and timers(r) == {} and memory(r)["fan_on"] is None
    assert [x.what for x in log(r)] == ["Turned on by hand"]


def test_ends_while_down_fire_at_start():
    mem = memory(run(CLEAR, [fan_on_by_hand(T0)]))
    assert outcomes(run(CLEAR, [timer("end", T0 + m(15), late=True)], memory=mem)) == ["done"]


def test_restart_rearms_from_memory():
    mem = memory(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4))]))
    assert timers(run(CLEAR, [start(T0 + m(10))], memory=mem)) == {"end": T0 + m(19), "max": T0 + m(60)}


def test_live():
    assert live(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4))], now=T0 + m(10)))["live"] == "Clearing the air · 9 min left"


def test_live_sub_and_hero_as_drawn():
    v = live(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4))], now=T0 + m(10)))
    assert v["live_sub"] == "Light off 01:04 · fan off at 01:19"
    assert (v["hero"], v["hero_sub"]) == ("Clearing the air", "Light off 01:04 · 9 min left · off at 01:19")


def test_live_waiting_for_the_light():
    v = live(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0)], now=T0 + m(2)))
    assert (v["live"], v["live_sub"]) == ("Clearing the air", "15 min after the light goes off · at most 60 min")


# --- Countdown after event ---------------------------------------------------------------

RUNNING, DOOR = "binary_sensor.washer_running", "binary_sensor.washer_door"
COUNT = configured(CountdownAfterEvent(), {
    "start": Trigger("state", entity=RUNNING, to="off"),
    "restart": Trigger("state", entity=DOOR, to="on"),
    "stop": Trigger("state", entity=RUNNING, to="on"),
    "after_s": 600,
})
_EVENTS = {"start": (RUNNING, "on", "off"), "restart": (DOOR, "off", "on"), "stop": (RUNNING, "off", "on")}


def event(name, t):
    entity, old, new = _EVENTS[name]
    return state(entity, old, new, t)


def test_general_countdown_restart_and_stop():
    assert timers(run(COUNT, [event("start", T0), event("restart", T0 + m(4))]))["end"] == T0 + m(14)
    assert timers(run(COUNT, [event("start", T0), event("stop", T0 + m(4))])) == {}


def test_general_countdown_done_and_watches():
    assert COUNT.watches({}) == frozenset({RUNNING, DOOR})
    r = run(COUNT, [event("start", T0), timer("end", T0 + m(10))])
    assert outcomes(r) == ["done"] and memory(r)["ends"] is None


def test_general_countdown_restart_before_start_does_nothing():
    assert timers(run(COUNT, [event("restart", T0)])) == {}


def test_general_countdown_survives_a_restart():
    mem = memory(run(COUNT, [event("start", T0)]))
    assert timers(run(COUNT, [start(T0 + m(3))], memory=mem)) == {"end": T0 + m(10)}
    assert outcomes(run(COUNT, [timer("end", T0 + m(10), late=True)], memory=mem)) == ["done"]


def test_general_countdown_defaults_to_10_min():   # the old "Fan after event" default
    count = configured(CountdownAfterEvent(), {"start": Trigger("state", entity=RUNNING, to="off")})
    assert timers(run(count, [event("start", T0)])) == {"end": T0 + m(10)}


# --- Clear the air: carried over to Task 19 ---------------------------------------------------

def test_light_went_off_while_home_assistant_was_down_counts_from_the_start():
    mem = memory(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0)]))
    found = Feed(T0 + m(10), Input("start"), states={LIGHT: _r("off", T0 + m(5), "Toilet LED"), FAN: _r("on", T0)})
    r = run(CLEAR, [found], memory=mem)
    assert timers(r) == {"end": T0 + m(25), "max": T0 + m(60)}
    assert (log(r)[-1].what, log(r)[-1].why) == ("Clearing the air · 15 min", "Toilet LED went off")


def test_light_still_on_at_the_start_keeps_waiting():
    mem = memory(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0)]))
    found = Feed(T0 + m(10), Input("start"), states={LIGHT: _r("on", T0), FAN: _r("on", T0)})
    assert timers(run(CLEAR, [found], memory=mem)) == {"max": T0 + m(60)}


def test_light_unavailable_then_on_is_not_the_light_coming_back():
    back = Feed(T0 + m(6), Input("state", entity=LIGHT, old=_r("unavailable", T0), new=_r("on", T0 + m(6))))
    r = run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4)), back])
    assert timers(r)["end"] == T0 + m(19)


def test_started_by_fact_while_counting():   # as drawn: "Toilet LED turned off by hand, 01:04"
    v = live(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4))], now=T0 + m(10)))
    assert v["facts"] == (("Started by", "Toilet LED turned off by hand, 01:04"), ("Fan", "on since 01:00"),
                          ("If the light comes back on", "the countdown stops"))
    waiting = live(run(CLEAR, [light_on(T0 - m(1)), fan_on_by_hand(T0)], now=T0 + m(2)))
    assert [k for k, _ in waiting["facts"]] == ["Fan", "If the light comes back on"]
