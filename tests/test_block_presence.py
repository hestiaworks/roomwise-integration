"""Presence light and manual-off pause: parity with the motion-light blueprint."""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks import pause
from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.blocks.gates import present
from custom_components.roomwise.blocks.presence import PresenceLight
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation, Row, Trigger

from .blocktest import (
    DISTANCE,
    SENSOR,
    T0,
    cmds,
    distance,
    live,
    log,
    m,
    memory,
    num_r,
    off,
    on,
    run,
    s,
    sensor_off,
    sensor_on,
    start,
    state,
    timer,
    timers,
    trigger,
    unavailable,
)

WARDROBE_LED = "light.wardrobe_led"


def _all(regular=(), dimmable=()):
    return {p: {"regular": list(regular), "dimmable": list(dimmable)} for p in ("day", "evening", "night")}


def _light(id_, name, area, **settings):
    base = {"sensors": [SENSOR], "lights": _all(), "ranges": [], "distance_sensors": [],
            "max_distance_m": None, "pause_lights": []}
    # as the recipe will (Task 12): distance sensors are triggers too (the blueprint's `id: distance`)
    distance = tuple(Trigger("state", entity=e) for e in settings.get("distance_sensors", ()))
    return Automation(
        id=id_, name=name, area_id=area, enabled=True,
        rows=(
            Row("motion.when", "when", triggers=(Trigger("state", entity=SENSOR, to="on"), *distance)),
            Row("motion.presence", "block", block="presence_light", settings={**base, **settings}),
        ),
    )


PRESENCE = _light("hallway_light", "Hallway light", "hallway", lights=_all(dimmable=["light.hallway_led"]))
ENTRYWAY = _light("entryway_light", "Entryway light", "entryway", lights={
    "day": {"regular": ["light.entryway_door_switch_left"], "dimmable": []},
    "evening": {"regular": [], "dimmable": ["light.entryway_led"]},
    "night": {"regular": [], "dimmable": ["light.entryway_led"]},
})
TOILET = _light("toilet_light", "Toilet light", "toilet", lights=_all(dimmable=["light.toilet_led"]), on_after_s=1)
WARDROBE = _light("wardrobe_light", "Wardrobe light", "wardrobe", lights=_all(dimmable=[WARDROBE_LED]),
                  pause_lights=[WARDROBE_LED], brightness={"night": 75})


def light_off_by_hand(t, entity=WARDROBE_LED, name="Wardrobe LED"):
    return state(entity, Reading("off", {"friendly_name": name}, changed=t, reported=t), t,
                 old=on(), by_hand=True)


def light_off_by_roomwise(t, entity=WARDROBE_LED, name="Wardrobe LED"):
    return state(entity, Reading("off", {"friendly_name": name}, changed=t, reported=t), t, old=on())


def sensor_unavailable(t, entity=SENSOR):
    return state(entity, unavailable(t), t)


# --- the brief's tests --------------------------------------------------------------

def test_on_by_period_and_off_after_clear():
    assert cmds(run(PRESENCE, [sensor_on(T0)], period="night")) == [("light_on", ("light.hallway_led",), 10)]
    r = run(PRESENCE, [sensor_on(T0), sensor_off(T0 + s(5)), timer("clear", T0 + s(65))], period="night")
    assert cmds(r)[-1] == ("light_off", ("light.hallway_led",), None)


def test_regular_by_day_dimmable_by_evening():   # Entryway: door switch light by day, LED evening/night
    assert cmds(run(ENTRYWAY, [sensor_on(T0)], period="day")) == [("turn_on", ("light.entryway_door_switch_left",), None)]
    assert cmds(run(ENTRYWAY, [sensor_on(T0)], period="evening")) == [("light_on", ("light.entryway_led",), 30)]


def test_on_after_waits():
    r = run(TOILET, [sensor_on(T0)])            # occupied_delay 1 s
    assert cmds(r) == [] and timers(r) == {"on": T0 + s(1), "guard": T0 + m(20)}   # + the stuck guard (Task 11)


def test_manual_off_pause_until_empty():
    r = run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(30)), sensor_off(T0 + s(40)), sensor_on(T0 + s(50))])
    assert cmds(r) == [("light_on", ("light.wardrobe_led",), 75)]              # only the first
    assert log(r)[1].what == "Wardrobe LED turned off by hand" and log(r)[1].why == "Left off until the wardrobe is empty for 60 s"
    r2 = run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(30)), sensor_off(T0 + s(40)),
                        timer("pause", T0 + s(100)), sensor_on(T0 + s(110))])
    assert cmds(r2)[-1] == ("light_on", ("light.wardrobe_led",), 75) and memory(r2)["motion.presence"]["paused"] is None


def test_roomwise_off_never_pauses():
    r = run(WARDROBE, [sensor_on(T0), light_off_by_roomwise(T0 + s(30)), sensor_on(T0 + s(31))])
    assert memory(r)["motion.presence"]["paused"] is None


def test_unavailable_is_never_nobody_and_never_lights_by_itself():
    """0.3.2 (F6): a lit light keeps its state while the sensor is out, and no clear timer starts."""
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("clear", T0 + s(65))])
    assert [c[0] for c in cmds(r)] == ["light_on"] and "clear" not in timers(r)
    assert cmds(run(PRESENCE, [sensor_unavailable(T0)])) == []


def test_unavailable_then_on_counts_as_arriving():
    assert cmds(run(PRESENCE, [sensor_unavailable(T0), sensor_on(T0 + s(2))])) == [("light_on", ("light.hallway_led",), 10)]


def test_flap_off_unavailable_on_lights():
    r = run(PRESENCE, [sensor_off(T0), sensor_unavailable(T0 + s(10)), sensor_on(T0 + s(20))])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)]


def test_restart_keeps_pause():
    mem = memory(run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(30))]))
    assert cmds(run(WARDROBE, [start(T0 + s(40)), sensor_on(T0 + s(41))], memory=mem)) == []


def test_live():
    assert live(run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(30))]))["live"] == "Left off by hand at 01:00"
    assert live(run(PRESENCE, [sensor_on(T0)], period="night"))["live"] == "On · 10 %"


# --- beyond the brief: behaviour its rules describe ---------------------------------

def test_commands_hold_and_lit_is_what_it_asked_for():
    r = run(PRESENCE, [sensor_on(T0)])
    assert all(c.holds for c in r.commands) and memory(r)["motion.presence"]["lit"] == ["light.hallway_led"]


def test_someone_back_before_off_after_keeps_lights_on():
    r = run(PRESENCE, [sensor_on(T0), sensor_off(T0 + s(5)), sensor_on(T0 + s(30)), timer("clear", T0 + s(65))])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)] and "clear" not in timers(r)


def test_on_after_fires_only_if_still_there():
    assert cmds(run(TOILET, [sensor_on(T0), timer("on", T0 + s(1))])) == [("light_on", ("light.toilet_led",), 10)]
    r = run(TOILET, [sensor_on(T0), sensor_off(T0 + s(0.5)), timer("on", T0 + s(1))])
    assert cmds(r) == [] and "on" not in timers(r)


def test_pause_needs_someone_seen_and_the_house_setting():
    r = run(WARDROBE, [sensor_on(T0), sensor_off(T0 + s(5)), light_off_by_hand(T0 + s(10))])
    assert memory(r)["motion.presence"]["paused"] is None                       # nobody seen
    r = run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(10))], house=HouseSettings(pause=False))
    assert memory(r)["motion.presence"]["paused"] is None


def test_off_by_hand_leaves_nothing_to_turn_off():
    r = run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(10)), sensor_off(T0 + s(20))])
    assert "clear" not in timers(r) and memory(r)["motion.presence"]["lit"] == []


def test_watches_sensors_and_its_lights():
    w = PresenceLight().watches(WARDROBE.rows[1].settings)
    assert {SENSOR, WARDROBE_LED} <= w


def test_room_word_falls_back():
    r = run(WARDROBE, [sensor_on(T0), light_off_by_hand(T0 + s(30))], area="")
    assert log(r)[1].why == "Left off until the room is empty for 60 s"


def test_registered():
    assert isinstance(blocks.REGISTRY["presence_light"], PresenceLight)
    assert PresenceLight.outcomes == ()


def test_gates_plain_readings():
    h = HouseSettings()
    assert [present(on(), T0, h), present(off(), T0, h), present(unavailable(), T0, h), present(None, T0, h)] == [
        True, False, False, False]


# --- distance filter and ranges (Task 11) -------------------------------------------

NEAR = _light("near_light", "Near light", "hallway", lights=_all(dimmable=["light.hallway_led"]),
              distance_sensors=[DISTANCE], max_distance_m=2.6)
STEPS = _light("steps_light", "Steps light", "hallway", lights=_all(dimmable=["light.hallway_led"]),
               distance_sensors=[DISTANCE], ranges=[
                   {"name": "Stairs Step", "from_m": 1.0, "to_m": 2.0,
                    "lights": {"evening": {"regular": ["switch.step_lamp"], "dimmable": ["light.staircase_led"]}}}])


def test_presence_counts_only_within_max_distance():
    assert cmds(run(NEAR, [distance(3.9, "m"), sensor_on(T0)])) == []
    assert cmds(run(NEAR, [distance(240, "cm"), sensor_on(T0)])) == [("light_on", ("light.hallway_led",), 10)]
    assert cmds(run(NEAR, [sensor_on(T0)])) == [("light_on", ("light.hallway_led",), 10)]    # no reading: counts


def test_walking_out_of_range_clears_and_back_keeps():
    r = run(NEAR, [distance(1, "m"), sensor_on(T0), distance(3.9, "m", T0 + s(5))])
    assert timers(r)["clear"] == T0 + s(65)
    r = run(NEAR, [distance(1, "m"), sensor_on(T0), distance(3.9, "m", T0 + s(5)), distance(2, "m", T0 + s(30)),
                   timer("clear", T0 + s(65))])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)] and "clear" not in timers(r)
    r = run(NEAR, [distance(1, "m"), sensor_on(T0), distance(3.9, "m", T0 + s(5)), timer("clear", T0 + s(65))])
    assert cmds(r)[-1] == ("light_off", ("light.hallway_led",), None)


def dist_trigger(v, t, unit="m"):
    return trigger(DISTANCE, num_r(v, unit, t), t)


def test_coming_within_the_distance_lights():   # blueprint trigger `id: distance`
    walk_in = [dist_trigger(4, T0), sensor_on(T0 + s(1))]
    assert cmds(run(NEAR, walk_in)) == []
    r = run(NEAR, [*walk_in, dist_trigger(2.0, T0 + s(5))])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)]
    r = run(NEAR, [*walk_in, dist_trigger(2.0, T0 + s(5)), dist_trigger(1.5, T0 + s(6)),
                   dist_trigger(1.0, T0 + s(7))])
    assert cmds(r) == [("light_on", ("light.hallway_led",), 10)]                 # no duplicate
    assert cmds(run(NEAR, [dist_trigger(2.0, T0)])) == []                         # nobody on
    r = run(NEAR, [*walk_in, dist_trigger(2.0, T0 + s(5))], house=HouseSettings(on_after_s=2))
    assert cmds(r) == [] and timers(r)["on"] == T0 + s(7)


def test_coming_within_the_distance_respects_the_pause():
    near = _light("near_pause", "Near light", "wardrobe", lights=_all(dimmable=[WARDROBE_LED]),
                  pause_lights=[WARDROBE_LED], distance_sensors=[DISTANCE], max_distance_m=2.6)
    r = run(near, [dist_trigger(1, T0), sensor_on(T0 + s(1)), light_off_by_hand(T0 + s(5)),
                   dist_trigger(4, T0 + s(6)), dist_trigger(1, T0 + s(7))])
    assert cmds(r) == [("light_on", (WARDROBE_LED,), 10)]


def test_range_adds_its_period_lights():
    r = run(STEPS, [distance(1.5, "m"), sensor_on(T0)], period="evening")
    assert cmds(r) == [("turn_on", ("switch.step_lamp",), None),
                       ("light_on", ("light.hallway_led", "light.staircase_led"), 30)]
    assert memory(r)["motion.presence"]["lit"] == ["switch.step_lamp", "light.hallway_led", "light.staircase_led"]
    assert cmds(run(STEPS, [distance(2.5, "m"), sensor_on(T0)], period="evening")) == [
        ("light_on", ("light.hallway_led",), 30)]                                   # outside the range
    assert cmds(run(STEPS, [distance(1.5, "m"), sensor_on(T0)], period="night")) == [
        ("light_on", ("light.hallway_led",), 10)]                                   # range has no night lights
    assert cmds(run(STEPS, [sensor_on(T0)], period="evening")) == [("light_on", ("light.hallway_led",), 30)]


def test_range_lights_turn_off_with_the_rest():
    r = run(STEPS, [distance(1.5, "m"), sensor_on(T0), sensor_off(T0 + s(5)), timer("clear", T0 + s(65))],
            period="evening")
    assert cmds(r)[-2:] == [("light_off", ("light.hallway_led", "light.staircase_led"), None),
                            ("turn_off", ("switch.step_lamp",), None)]


def test_watches_distance_sensors_and_range_lights():
    w = PresenceLight().watches(STEPS.rows[1].settings)
    assert {DISTANCE, "light.staircase_led", "switch.step_lamp"} <= w


# --- stuck guard (Task 11) ----------------------------------------------------------

def test_guard_timer_follows_the_last_report():
    r = run(PRESENCE, [sensor_on(T0)])
    assert timers(r)["guard"] == T0 + m(20)
    r = run(PRESENCE, [sensor_on(T0), state(SENSOR, on(T0, reported=T0 + m(10)), T0 + m(10), old=on(T0))])
    assert timers(r)["guard"] == T0 + m(30)
    r = run(PRESENCE, [sensor_on(T0), timer("guard", T0 + m(10)), sensor_off(T0 + m(15))])
    assert "guard" not in timers(r)
    assert "guard" not in timers(run(PRESENCE, [sensor_on(T0)], house=HouseSettings(guard=False)))


def test_stuck_logged_once_and_kept_in_memory():
    r = run(PRESENCE, [sensor_on(T0), timer("guard", T0 + m(20)), timer("clear", T0 + m(21))])
    stuck_lines = [x for x in log(r) if "stuck" in x.what]
    assert len(stuck_lines) == 1 and stuck_lines[0].key
    assert stuck_lines[0].why == "No update for 20 min"
    assert stuck_lines[0].sentence == "Hallway Motion Sensor stuck: no update for 20 min, treated as nobody there."
    assert memory(r)["motion.presence"]["stuck"] == {SENSOR: (T0 + m(20)).isoformat()}
    r = run(PRESENCE, [sensor_on(T0), timer("guard", T0 + m(20)), sensor_off(T0 + m(40))])
    assert memory(r)["motion.presence"]["stuck"] == {}


def test_stuck_sensor_never_lights():
    r = run(PRESENCE, [state(SENSOR, off(T0), T0), trigger(SENSOR, on(T0 + m(30), reported=T0), T0 + m(30),
                                                              old=off(T0))])
    assert cmds(r) == []


def test_pause_helpers():
    mem = pause.start({}, T0, WARDROBE_LED, 60)
    assert pause.blocks(mem) and mem["paused"]["since"] == T0.isoformat() and mem["paused"]["until_clear_s"] == 60
    assert pause.on_clear(mem, T0 + s(59), T0) == (mem, False)
    mem2, ended = pause.on_clear(mem, T0 + s(60), T0)
    assert ended and not pause.blocks(mem2)
    assert pause.on_clear(mem, T0 + s(600), None) == (mem, False)               # not clear: never ends


# --- Task 38: the Activity line, in the canvas's words ---------------------------------------------

def test_the_activity_line_in_the_canvas_words():   # "Hallway LED 10 %" · "Someone seen · night"
    line = log(run(PRESENCE, [sensor_on(T0)], period="night"))[0]
    assert (line.what, line.why) == ("light.hallway_led 10 %", "Someone seen · night")
    assert line.sentence == "Hallway Motion Sensor saw someone at night, so light.hallway_led came on at its night brightness."
    assert [(c.cls, c.name, c.sub) for c in line.chain] == [
        ("sensor", "Hallway Motion Sensor", "01:00"), ("cond", "Night", "from 23:00"), ("light", "light.hallway_led 10 %", "")]
    day = log(run(ENTRYWAY, [sensor_on(T0)], period="day"))[0]
    assert (day.what, day.why) == ("light.entryway_door_switch_left on", "Someone seen · day")
    assert day.sentence.endswith("so light.entryway_door_switch_left came on.")
    assert day.chain[1].sub == "from sunrise"
