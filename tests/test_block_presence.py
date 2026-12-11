"""Presence light and manual-off pause: parity with the motion-light blueprint."""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks import pause
from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.blocks.gates import present
from custom_components.roomwise.blocks.pause import ManualOffPause
from custom_components.roomwise.blocks.presence import PresenceLight
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation, Row, Trigger

from .blocktest import (
    SENSOR,
    T0,
    cmds,
    live,
    log,
    memory,
    off,
    on,
    outcomes,
    run,
    s,
    sensor_off,
    sensor_on,
    start,
    state,
    timer,
    timers,
    unavailable,
)

WARDROBE_LED = "light.wardrobe_led"


def _all(regular=(), dimmable=()):
    return {p: {"regular": list(regular), "dimmable": list(dimmable)} for p in ("day", "evening", "night")}


def _light(id_, name, area, **settings):
    base = {"sensors": [SENSOR], "lights": _all(), "ranges": [], "distance_sensors": [],
            "max_distance_m": None, "pause_lights": []}
    return Automation(
        id=id_, name=name, area_id=area, enabled=True,
        rows=(
            Row("motion.when", "when", triggers=(Trigger("state", entity=SENSOR, to="on"),)),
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
    assert cmds(r) == [] and timers(r) == {"on": T0 + s(1)}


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


def test_unavailable_counts_as_nobody_and_never_lights():
    r = run(PRESENCE, [sensor_on(T0), sensor_unavailable(T0 + s(5)), timer("clear", T0 + s(65))])
    assert cmds(r)[-1][0] == "light_off"
    assert cmds(run(PRESENCE, [sensor_unavailable(T0), sensor_on(T0 + s(2))])) == []


def test_flap_off_unavailable_on_does_not_light():
    r = run(PRESENCE, [sensor_off(T0), sensor_unavailable(T0 + s(10)), sensor_on(T0 + s(20))])   # within off_after_s
    assert cmds(r) == []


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
    assert isinstance(blocks.REGISTRY["manual_off_pause"], ManualOffPause)
    assert PresenceLight.outcomes == ()


def test_gates_stub():
    h = HouseSettings()
    assert [present(on(), T0, h), present(off(), T0, h), present(unavailable(), T0, h), present(None, T0, h)] == [
        True, False, False, False]


def test_pause_helpers():
    mem = pause.start({}, T0, WARDROBE_LED, 60)
    assert pause.blocks(mem) and mem["paused"]["since"] == T0.isoformat() and mem["paused"]["until_clear_s"] == 60
    assert pause.on_clear(mem, T0 + s(59), T0) == (mem, False)
    mem2, ended = pause.on_clear(mem, T0 + s(60), T0)
    assert ended and not pause.blocks(mem2)
    assert pause.on_clear(mem, T0 + s(600), None) == (mem, False)               # not clear: never ends


def test_manual_off_pause_block():
    settings = {"sensors": [SENSOR], "lights": [WARDROBE_LED]}
    r = run(ManualOffPause(), [sensor_on(T0), light_off_by_hand(T0 + s(30)), sensor_off(T0 + s(40)),
                               timer("pause", T0 + s(100))], settings=settings, area="Wardrobe")
    assert outcomes(r) == ["paused", "over"] and memory(r)["paused"] is None
    assert log(r)[0].why == "Left off until the wardrobe is empty for 60 s"
    assert live(r)["live"] == "Not paused"
