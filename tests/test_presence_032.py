"""0.3.2: a sensor that reads unavailable or unknown is not "nobody" (F6), and a distance reading never
restarts the "turn on after" wait (F8). Real traces (generic ids): after a restart the presence sensors read
unavailable/unknown for 5-60+ s and came back `on` when someone was there; the mmWave sensors report a distance
about every 1.6 s while someone moves."""

from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.house import HouseSettings

from custom_components.roomwise.blocks.presence import PresenceLight

from .blocktest import configured, m, DISTANCE, SENSOR, T0, cmds, memory, num_r, off, on, run, s, sensor_off, sensor_on, start, state, timer, timers, trigger, unavailable
from .test_block_presence import NEAR, PRESENCE, dist_trigger, sensor_unavailable

LED = ("light_on", ("light.hallway_led",), 10)
UNKNOWN = Reading("unknown")


def _lit_then_restart(out_state):
    """The light is lit with someone there; HA restarts and the sensor reads `out_state`."""
    mem = memory(run(PRESENCE, [sensor_on(T0)]))
    return run(PRESENCE, [start(T0 + s(30))], memory=mem, states={SENSOR: out_state})


def test_a_restart_with_the_sensor_out_does_not_start_the_clear_clock():
    for out_state in (unavailable(), UNKNOWN):
        r = _lit_then_restart(out_state)
        assert "clear" not in timers(r) and cmds(r) == []
        assert memory(r)["motion.presence"]["lit"] == ["light.hallway_led"] and memory(r)["motion.presence"]["clear_since"] is None


def test_out_for_over_a_minute_then_on_does_not_turn_the_light_off_and_does_not_double_it():
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("clear", T0 + s(65)),
                       state(SENSOR, on(T0 + s(90)), T0 + s(90), old=unavailable())])
    assert cmds(r) == [LED] and "clear" not in timers(r)


def test_the_sensor_back_as_off_is_nobody_for_real_and_the_clock_starts_then():
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)),
                       state(SENSOR, off(T0 + s(90)), T0 + s(90), old=unavailable())])
    assert timers(r)["clear"] == T0 + s(150)
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)),
                       state(SENSOR, off(T0 + s(90)), T0 + s(90), old=unavailable()), timer("clear", T0 + s(150))])
    assert cmds(r)[-1][0] == "light_off"


def test_unknown_then_on_lights_a_dark_room():
    r = run(PRESENCE, [state(SENSOR, UNKNOWN, T0), sensor_on(T0 + s(40))])
    assert cmds(r) == [LED]


def test_out_while_another_sensor_shows_someone_changes_nothing():
    two = ["binary_sensor.motion_a", "binary_sensor.motion_b"]
    block = configured(PresenceLight(), {"sensors": two, "lights": {p: {"regular": [], "dimmable": ["light.hallway_led"]}
                                                                    for p in ("day", "evening", "night")}})
    r = run(block, [sensor_on(T0, two[0]), sensor_on(T0 + s(1), two[1]), sensor_unavailable(T0 + s(5), two[1])])
    assert [c[0] for c in cmds(r)] == ["light_on"] and "clear" not in timers(r)


# --- F8 ----------------------------------------------------------------------------------------------

def test_readings_every_second_never_push_the_turn_on_wait_back():
    """on_after 2 s, someone moving: the first near reading arms the wait; the readings after it leave it."""
    h = HouseSettings(on_after_s=2)
    walk = [dist_trigger(4, T0), sensor_on(T0 + s(1)), dist_trigger(2.0, T0 + s(5))]
    r = run(NEAR, [*walk, dist_trigger(1.8, T0 + s(5.9)), dist_trigger(1.5, T0 + s(6.8))], house=h)
    assert timers(r)["on"] == T0 + s(7)
    r = run(NEAR, [*walk, dist_trigger(1.8, T0 + s(5.9)), timer("on", T0 + s(7))], house=h)
    assert cmds(r) == [LED]


def test_presence_turning_on_arms_the_wait_and_the_readings_after_it_leave_it():
    h = HouseSettings(on_after_s=2)
    r = run(NEAR, [sensor_on(T0), dist_trigger(1.8, T0 + s(0.9)), dist_trigger(1.5, T0 + s(1.7))], house=h)
    assert timers(r)["on"] == T0 + s(2)


def test_a_new_arrival_restarts_the_wait():
    h = HouseSettings(on_after_s=2)
    r = run(NEAR, [sensor_on(T0), sensor_off(T0 + s(1)), sensor_on(T0 + s(5))], house=h)
    assert timers(r)["on"] == T0 + s(7)


# --- fix wave B1: an out sensor counts as nobody after 30 minutes -----------------------------------------------

def test_a_sensor_out_for_181_minutes_ends_the_doubt_and_the_light_goes_off():
    """A presence sensor out on its own for 181 min (a real outage length)."""
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5))])
    assert "clear" not in timers(r) and timers(r)["doubt"] == T0 + s(5) + m(30)
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("doubt", T0 + s(5) + m(30))])
    assert timers(r)["clear"] == T0 + s(5) + m(30) + s(60)
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("doubt", T0 + s(5) + m(30)),
                       timer("clear", T0 + s(65) + m(30))])
    assert cmds(r)[-1][0] == "light_off"


def test_a_shorter_outage_stays_not_nobody():
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("doubt", T0 + s(5) + m(29))])
    assert "clear" not in timers(r)


def test_a_dead_second_sensor_does_not_keep_the_lights_on():
    """Two sensors, one with a flat battery (out for days): the other one going off starts the clock."""
    two = ["binary_sensor.motion_a", "binary_sensor.motion_b"]
    block = configured(PresenceLight(), {"sensors": two, "lights": {p: {"regular": [], "dimmable": ["light.hallway_led"]}
                                                                    for p in ("day", "evening", "night")}})
    dead = Reading("unavailable", changed=T0 - m(3 * 24 * 60), reported=T0 - m(3 * 24 * 60))
    r = run(block, [sensor_on(T0, two[0]), sensor_off(T0 + s(30), two[0])], states={two[1]: dead})
    assert timers(r)["clear"] == T0 + s(90)
    r = run(block, [sensor_on(T0, two[0]), sensor_off(T0 + s(30), two[0]), timer("clear", T0 + s(90))], states={two[1]: dead})
    assert cmds(r)[-1][0] == "light_off"
