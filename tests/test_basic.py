"""Basic triggers and conditions (state with `for`, time of day, Home Assistant start), and the
two recipes built on them: After Home Assistant starts and Tariff sync. Made-up ids throughout."""

from dataclasses import replace
from datetime import UTC, datetime

from custom_components.roomwise.blocks.base import Ctx, Reading
from custom_components.roomwise.blocks.basic import check, matches, next_at
from custom_components.roomwise.engine import EngineInput
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Condition, Row, Trigger
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

from .blocktest import TZ, T0, Feed, clock, cmds, ha_started, m, off, on, run, s, timer, timers
from .blocktest import trigger as trigger_feed

CTX = Ctx(now=T0, period="night", states={}, house=HouseSettings(), names={}, tz=TZ)
NIGHT = "binary_sensor.night_tariff"
SELECTS = ("select.washing_machine_monthly", "select.drying_machine_monthly")
ADDON = "abcd1234_zigbee2mqtt"


def recipe_automation(recipe_id: str, form: dict, name: str) -> Automation:
    a = new_from_recipe(recipe_id, None, form, name)
    return Automation(a.id, a.name, enabled=True, rows=rows_of(a, HouseSettings()))


HA_START = recipe_automation("ha_start", {"wait_min": 5, "action": {"kind": "addon_restart",
                                                                    "params": {"addon": ADDON}}},
                             "Restart Zigbee2MQTT after power loss")
TARIFF = recipe_automation("tariff", {"source": NIGHT, "selects": list(SELECTS), "on_option": "night",
                                      "off_option": "day", "at_start": True}, "Electricity tariff switch")


def state(entity: str, old: str, new: str, t: datetime = T0) -> Feed:
    return trigger_feed(entity, Reading(new, changed=t), t, old=Reading(old))


def time_in(t: datetime) -> EngineInput:
    return EngineInput("time", data={"at": t})


def change(entity: str, old: str, new: str) -> EngineInput:
    return EngineInput("state", entity=entity, old=Reading(old), new=Reading(new))


# --- After Home Assistant starts -----------------------------------------------------------

def test_ha_start_waits_5_min():
    assert timers(run(HA_START, [ha_started(T0)])) == {"wait": T0 + m(5)}


def test_ha_start_restarts_the_addon_after_the_wait():
    r = run(HA_START, [ha_started(T0), timer("wait", T0 + m(5))])
    assert cmds(r) == [("addon_restart", (ADDON,), None)] and timers(r) == {}


def test_a_roomwise_start_is_not_a_home_assistant_start():
    from .blocktest import start
    assert timers(run(HA_START, [start(T0)])) == {} and cmds(run(HA_START, [start(T0)])) == []


def test_a_late_wait_is_dropped_home_assistant_started_again_meanwhile():
    """The old automation's delay died with Home Assistant; the new start brings its own wait."""
    r = run(HA_START, [ha_started(T0), timer("wait", T0 + m(60), late=True)])
    assert cmds(r) == [] and timers(r) == {}


def test_ha_start_without_a_wait_acts_at_once():
    a = recipe_automation("ha_start", {"wait_min": 0, "action": {"kind": "addon_restart", "params": {"addon": ADDON}}}, "X")
    assert cmds(run(a, [ha_started(T0)])) == [("addon_restart", (ADDON,), None)]


def test_ha_start_words():
    form = {"wait_min": 5, "action": {"kind": "addon_restart", "params": {"addon": ADDON}}}
    assert RECIPES["ha_start"].line(form, {}) == f"Home Assistant starts → wait *5 min* → restart {ADDON}"


# --- Tariff sync ---------------------------------------------------------------------------

def test_tariff_sync():
    assert cmds(run(TARIFF, [state("binary_sensor.night_tariff", "off", "on")])) == [("select", ("select.washing_machine_monthly", "select.drying_machine_monthly"), {"option": "night"})]
    assert cmds(run(TARIFF, [state("binary_sensor.night_tariff", "on", "unavailable")])) == []    # has_value


def test_tariff_back_from_unavailable_selects_again():
    assert cmds(run(TARIFF, [state(NIGHT, "unavailable", "off")])) == [("select", SELECTS, {"option": "day"})]


def test_tariff_at_start():
    assert cmds(run(TARIFF, [ha_started(T0)], states={"binary_sensor.night_tariff": off()}))[0][2] == {"option": "day"}


def test_tariff_at_start_without_a_value_does_nothing():
    r = run(TARIFF, [ha_started(T0)], states={NIGHT: Reading("unavailable")})
    assert cmds(r) == []


def test_tariff_at_start_switched_off_waits_for_the_next_change():
    a = recipe_automation("tariff", {"source": NIGHT, "selects": list(SELECTS), "at_start": False}, "T")
    assert cmds(run(a, [ha_started(T0)], states={NIGHT: on()})) == []
    assert cmds(run(a, [state(NIGHT, "off", "on")])) == [("select", SELECTS, {"option": "night"})]


def test_tariff_words():
    names = {NIGHT: "Night tariff", SELECTS[0]: "Washing machine monthly", SELECTS[1]: "Drying machine monthly"}
    form = {"source": NIGHT, "selects": list(SELECTS), "on_option": "night", "off_option": "day", "at_start": True}
    assert RECIPES["tariff"].line(form, names) == (
        "Night tariff on → *night*, off → *day* · Washing machine monthly, Drying machine monthly")


# --- Time of day ---------------------------------------------------------------------------

def test_time_trigger_in_repeated_hour_fires_once():   # 2026-10-25, 03:30 occurs twice in Kyiv
    t = Trigger("time", at="03:30")
    assert matches(t, time_in(datetime(2026, 10, 25, 0, 30, tzinfo=UTC)), CTX) is True
    assert matches(t, time_in(datetime(2026, 10, 25, 1, 30, tzinfo=UTC)), CTX) is False


def test_time_trigger_matches_its_minute_only():
    t = Trigger("time", at="01:40:00")
    assert matches(t, time_in(datetime(2026, 12, 10, 23, 40, tzinfo=UTC)), CTX) is True     # 01:40 Kyiv
    assert matches(t, time_in(datetime(2026, 12, 10, 23, 41, tzinfo=UTC)), CTX) is False
    assert matches(t, change("binary_sensor.a", "off", "on"), CTX) is False


def test_next_time_crosses_the_autumn_change_once():
    t = Trigger("time", at="03:30")
    first = next_at(t, datetime(2026, 10, 24, 22, 0, tzinfo=UTC), TZ)
    assert first == datetime(2026, 10, 25, 0, 30, tzinfo=UTC)                      # 03:30 EEST
    assert next_at(t, first, TZ) == datetime(2026, 10, 26, 1, 30, tzinfo=UTC)       # the next day, not 03:30 EET


def test_next_time_skips_a_time_the_spring_change_leaves_out():   # 2026-03-29: 03:00 → 04:00 in Kyiv
    t = Trigger("time", at="03:30")
    assert next_at(t, datetime(2026, 3, 28, 22, 0, tzinfo=UTC), TZ) == datetime(2026, 3, 30, 0, 30, tzinfo=UTC)


def test_a_time_lane_runs_its_then_rows():
    a = Automation("t", "Fan off at night", enabled=True, rows=(
        Row("t.when", "when", triggers=(Trigger("time", at="01:40"),)),
        Row("t.off", "then", action=Action("turn_off", ("fan.bath",))),
    ))
    at_0140 = datetime(2026, 12, 10, 23, 40, tzinfo=UTC)
    assert cmds(run(a, [clock(at_0140)])) == [("turn_off", ("fan.bath",), None)]
    assert cmds(run(a, [clock(at_0140 + m(1))])) == []


# --- State with `for` ----------------------------------------------------------------------

FOR = Automation("f", "Door open", enabled=True, rows=(
    Row("f.when", "when", triggers=(Trigger("state", entity="binary_sensor.door", to="on", for_s=600),)),
    Row("f.on", "then", action=Action("turn_on", ("switch.alarm",))),
))


def door(old: str, new: str, t: datetime) -> Feed:
    return trigger_feed("binary_sensor.door", Reading(new, changed=t), t, old=Reading(old))


def test_state_for_waits_then_acts():
    r = run(FOR, [door("off", "on", T0)])
    assert cmds(r) == [] and timers(r) == {"for_0": T0 + s(600)}
    r = run(FOR, [door("off", "on", T0), timer("for_0", T0 + s(600))])
    assert cmds(r) == [("turn_on", ("switch.alarm",), None)]


def test_state_for_is_cancelled_by_a_change_away():
    r = run(FOR, [door("off", "on", T0), door("on", "off", T0 + s(60)), timer("for_0", T0 + s(600))])
    assert cmds(r) == [] and timers(r) == {}


def test_state_for_late_still_acts_when_the_state_held():
    r = run(FOR, [door("off", "on", T0), timer("for_0", T0 + m(30), late=True)])
    assert cmds(r) == [("turn_on", ("switch.alarm",), None)]


def test_state_matcher_without_for():
    assert matches(Trigger("state", entity="binary_sensor.a", to="on"), change("binary_sensor.a", "off", "on"), CTX)
    assert not matches(Trigger("state", entity="binary_sensor.a", to="on"), change("binary_sensor.a", "on", "off"), CTX)
    assert not matches(Trigger("state", entity="binary_sensor.a", from_="on"), change("binary_sensor.a", "off", "on"), CTX)
    assert not matches(Trigger("state", entity="binary_sensor.a", to="on", for_s=60), change("binary_sensor.a", "off", "on"), CTX)


def test_ha_start_matcher():
    assert matches(Trigger("ha_start"), EngineInput("ha_start"), CTX)
    assert not matches(Trigger("ha_start", wait_min=5), EngineInput("ha_start"), CTX)   # its wait fires it
    assert not matches(Trigger("ha_start"), EngineInput("start"), CTX)


# --- Conditions ----------------------------------------------------------------------------

def test_check_conditions():
    states = {"binary_sensor.a": on(), "sensor.t": Reading("21.5")}
    c = Ctx(now=T0, period="evening", states=states, house=HouseSettings(), names={}, tz=TZ)
    assert check(Condition("period", periods=("evening", "night")), c, None)
    assert not check(Condition("period", periods=("day",)), c, None)
    assert check(Condition("state", entity="binary_sensor.a", is_="on"), c, None)
    assert check(Condition("state", entity="binary_sensor.a", is_=["on", "off"]), c, None)
    assert not check(Condition("state", entity="binary_sensor.gone", is_="on"), c, None)
    assert check(Condition("numeric", entity="sensor.t", above=20, below=22), c, None)
    assert not check(Condition("numeric", entity="sensor.t", above=22), c, None)
    assert check(Condition("trigger", triggers=("ha_start",)), c, "ha_start")
    assert not check(Condition("trigger", triggers=("ha_start",)), c, "state")



# --- a state trigger's distance limit (0.2) ------------------------------------------------

def _ctx_with(states: dict) -> Ctx:
    return Ctx(now=T0, period="night", states=states, house=HouseSettings(), names={}, area="", tz=TZ)


def test_state_trigger_within_distance():               # any automation, not only the staircase
    from .blocktest import num_r

    t = Trigger("state", entity="binary_sensor.a", to="on", within_m=1.5, distance="sensor.d")
    on_input = change("binary_sensor.a", "off", "on")
    assert matches(t, on_input, _ctx_with({"sensor.d": num_r(2.0, "m")})) is False
    assert matches(t, on_input, _ctx_with({"sensor.d": num_r(1.2, "m")})) is True
    assert matches(t, on_input, _ctx_with({"sensor.d": Reading("unavailable")})) is True   # no reading counts
    assert matches(t, on_input, _ctx_with({})) is True
    assert matches(replace(t, within_m=0), on_input, _ctx_with({"sensor.d": num_r(9.0, "m")})) is True  # 0: any


def test_a_far_reading_keeps_the_lane_quiet():
    from .blocktest import num_r

    a = Automation("near", "Near", enabled=True, rows=(
        Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.a", to="on", within_m=1.5, distance="sensor.d"),)),
        Row("t", "then", action=Action("light_on", ("light.a",)))))
    far = Feed(T0, change("binary_sensor.a", "off", "on"), {"sensor.d": num_r(3.0, "m")})
    near = Feed(T0, change("binary_sensor.a", "off", "on"), {"sensor.d": num_r(1.0, "m")})
    assert cmds(run(a, [far])) == [] and len(cmds(run(a, [near]))) == 1
