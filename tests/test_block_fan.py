"""The fan's off rule and the Fan recipe: one automation per fan, humidity and clear the air.

The drawn bath: 51 → 63 % in 6 min, off at ≤ 56 %; the toilet: off 15 min after its light goes off.
"""

from dataclasses import replace

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.base import Input, Reading
from custom_components.roomwise.blocks.fan import FanOffRule
from custom_components.roomwise.blocks.humidity import limit_line
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Condition, Trigger
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

from .blocktest import (
    T0, Feed, cmds, configured, live, log, m, memory, num_r, outcomes, run, start, state, timer, timers, unavailable,
)

FAN = "fan.bathroom_inside_switch_right"
HUM = "sensor.bathroom_temp_sensor_humidity"
LIGHT = "light.bathroom_led"
TOILET_FAN, TOILET_LED = "fan.toilet_inside_switch_left", "light.toilet_led"
SETTINGS = {"fan": FAN, "humidity": HUM, "light": LIGHT, "name": "Bath fan"}
RULE = configured(FanOffRule(), SETTINGS)
NAMES = {FAN: "Bathroom fan", HUM: "Bathroom humidity", LIGHT: "Bathroom LED",
         TOILET_FAN: "Toilet fan", TOILET_LED: "Toilet LED"}
BATH_FORM = {"fan": FAN, "humidity": HUM, "light": LIGHT}
TOILET_FORM = {"fan": TOILET_FAN, "light": TOILET_LED}


def with_settings(block, **kw):
    return configured(FanOffRule(), {**SETTINGS, **kw})


def fan_automation(form=BATH_FORM, name="Bath fan", area="bathroom"):
    a = new_from_recipe("fan", area, form, name)
    return replace(a, enabled=True, rows=rows_of(a, HouseSettings()), recipe=None)


FAN_RECIPE_ROWS = fan_automation()


def _r(value: str, t, name: str | None = None) -> Reading:
    return Reading(value, {"friendly_name": name} if name else {}, changed=t, reported=t)


def hum(t, v):
    return state(HUM, num_r(v, "%", t), t)


def hum_unavailable(t):
    return state(HUM, unavailable(t), t)


def fan_on_by_hand(t, fan=FAN):
    return Feed(t, Input("trigger", entity=fan, old=_r("off", t), new=_r("on", t), by_hand=True))


def fan_on_by_roomwise(t, fan=FAN):
    return Feed(t, Input("state", entity=fan, old=_r("off", t), new=_r("on", t), by_hand=False))


def fan_off_by_hand(t, fan=FAN):
    return Feed(t, Input("state", entity=fan, old=_r("on", t), new=_r("off", t), by_hand=True))


def light_on(t, light=LIGHT):
    return Feed(t, Input("state", entity=light, old=_r("off", t), new=_r("on", t, "Bathroom LED"), by_hand=True))


def light_off(t, light=LIGHT):
    return Feed(t, Input("state", entity=light, old=_r("on", t), new=_r("off", t, "Bathroom LED"), by_hand=True))


# --- the brief's tests ------------------------------------------------------------------

def test_rise_triggers_lane_block_gives_no_fan_on():
    r = run(FAN_RECIPE_ROWS, [hum(T0, 51), hum(T0 + m(6), 63)])
    assert cmds(r) == [("turn_on", ("fan.bathroom_inside_switch_right",), None)]          # from fan.then, once
    assert memory(r)["fan.rule"]["baseline"] == 51


def test_by_hand_start_sends_no_fan_on():
    assert cmds(run(FAN_RECIPE_ROWS, [hum(T0, 52), fan_on_by_hand(T0)])) == []


def test_humidity_rule_off_at_margin():
    r = run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(40), 56)])
    assert outcomes(r)[-1] == "rise" and log(r)[-1].what == "Bath fan off · humidity 56 %"


def test_by_hand_no_rise_clears_the_air():
    r = run(RULE, [hum(T0, 52), light_on(T0), fan_on_by_hand(T0 + m(1)), light_off(T0 + m(5)), timer("end", T0 + m(20))])
    assert outcomes(r) == ["by_hand"] and memory(r)["rule"] is None


def test_creep_below_handover_threshold_stays_clear_the_air():   # a person in a small room
    r = run(RULE, [hum(T0, 60), fan_on_by_hand(T0), hum(T0 + m(5), 64), hum(T0 + m(9), 67)])
    assert memory(r)["rule"] == "clear_air"


def test_real_rise_hands_over_with_baseline_from_before_the_rise():
    # 53 from T0+12 (not the brief's T0+20): the quiet value at the window's start is "before"
    # (Task 17 carry-in ruling), so 53 must already hold 10 min before the 62; not 52, the fan-start value
    r = run(RULE, [hum(T0, 52), fan_on_by_hand(T0), hum(T0 + m(12), 53), hum(T0 + m(24), 62)])
    assert memory(r)["rule"] == "humidity" and memory(r)["baseline"] == 53
    assert log(r)[-1].what == "Humidity rose 53 → 62 % · now off at ≤ 58 %"


def test_handover_threshold_is_its_own_setting():   # automatic start off, hand-over at 6 %
    r = run(with_settings(RULE, auto_rise_by=0, handover_by=6), [hum(T0, 60), fan_on_by_hand(T0), hum(T0 + m(4), 66)])
    assert memory(r)["rule"] == "humidity"


def test_at_most_whatever_the_rule():
    r = run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), timer("max", T0 + m(66))])
    assert outcomes(r)[-1] == "at_most" and (log(r)[-1].what, log(r)[-1].why) == limit_line("Bath fan", 63)


def test_humidity_unavailable_leaves_only_max():
    r = run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), hum_unavailable(T0 + m(7)), timer("max", T0 + m(66))])
    assert outcomes(r) == ["at_most"]


def test_fan_off_by_hand_ends_run_quietly():
    assert outcomes(run(RULE, [fan_on_by_hand(T0), fan_off_by_hand(T0 + m(3))])) == []


def test_live():   # the card as drawn: "66 % → off at ≤ 56 % or 01:52" (Task 17 ruling: design wins)
    assert live(run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(18), 66)]))["live"] == "66 % → off at ≤ 56 % or 02:06"


# --- the block, further ---------------------------------------------------------------

def test_registered_and_watches():
    assert blocks.REGISTRY["fan_rule"].outcomes == ("rise", "by_hand", "at_most")
    assert RULE.watches({}) == frozenset({FAN, HUM, LIGHT})
    ev = Trigger("state", entity="binary_sensor.bathroom_presence", to="off")
    assert RULE.watches({"start_event": ev}) == frozenset({FAN, HUM, LIGHT, ev.entity})
    assert configured(FanOffRule(), {"fan": TOILET_FAN, "light": TOILET_LED}).watches({}) == {TOILET_FAN, TOILET_LED}


def test_matches_a_rise_or_the_level_only_when_idle():
    rule = FanOffRule()
    ctx = run(RULE, [hum(T0, 51)]).ctx
    mem = memory(run(RULE, [hum(T0, 51)]))
    rising = Input("state", entity=HUM, new=num_r(63, "%", T0 + m(6)))
    rise_t, level_t = Trigger("rise", entity=HUM), Trigger("level", entity=HUM)
    later = replace(ctx, now=T0 + m(6))
    assert rule.matches(SETTINGS, mem, rise_t, rising, later) is True
    assert rule.matches(SETTINGS, mem, level_t, rising, later) is False
    assert rule.matches(SETTINGS, mem, level_t, Input("state", entity=HUM, new=num_r(76, "%")), later) is False  # a rise first
    assert rule.matches(SETTINGS, {**mem, "rule": "clear_air"}, rise_t, rising, later) is False
    assert rule.matches(SETTINGS, mem, rise_t, Input("state", entity=HUM, new=unavailable()), later) is False
    high = memory(run(RULE, [hum(T0, 70)]))
    assert rule.matches(SETTINGS, high, level_t, Input("state", entity=HUM, new=num_r(75, "%")), ctx) is True


def test_automatic_start_line_and_max():
    r = run(RULE, [hum(T0, 51), hum(T0 + m(6), 63)])
    assert (log(r)[-1].what, log(r)[-1].why) == ("Bath fan on · humidity 51 → 63 % in 6 min",
                                                  "51 % remembered · off at ≤ 56 % or 02:06")
    assert outcomes(r) == [] and timers(r) == {"max": T0 + m(66)} and memory(r)["rule"] == "humidity"


def test_level_start_and_no_restart_after_max_until_below_it():
    feeds = [hum(T0, 70), hum(T0 + m(20), 75), timer("max", T0 + m(80))]
    r = run(RULE, [*feeds, hum(T0 + m(81), 77)])
    assert outcomes(r) == ["at_most"] and memory(r)["rule"] is None
    assert run(RULE, [*feeds, hum(T0 + m(81), 74), hum(T0 + m(90), 76)]).memory["rule"] == "humidity"


def test_handover_cancels_clear_the_air_and_keeps_the_limit_from_the_fans_start():   # at most, whatever the rule
    r = run(RULE, [hum(T0, 52), light_on(T0), fan_on_by_hand(T0), light_off(T0 + m(2)),
                   hum(T0 + m(12), 53), hum(T0 + m(24), 62)])
    assert timers(r) == {"max": T0 + m(60)} and memory(r)["clear"]["fan_on"] is None
    assert memory(r)["started"] == T0.isoformat()
    assert log(r)[-1].why == "53 % remembered · off at ≤ 58 % or 02:00"
    r = run(RULE, [hum(T0, 52), fan_on_by_hand(T0), hum(T0 + m(12), 53), hum(T0 + m(24), 62), hum(T0 + m(40), 58)])
    assert outcomes(r) == ["rise"]


def test_handed_over_run_stops_at_the_limit_from_the_fans_start():
    r = run(RULE, [hum(T0, 52), fan_on_by_hand(T0), hum(T0 + m(12), 53), hum(T0 + m(24), 62), timer("max", T0 + m(60))])
    assert outcomes(r) == ["at_most"] and (log(r)[-1].what, log(r)[-1].why) == limit_line("Bath fan", 62)


def test_handed_over_card_counts_from_the_fans_start():
    v = live(run(RULE, [hum(T0, 52), fan_on_by_hand(T0), hum(T0 + m(12), 53), hum(T0 + m(24), 62)], now=T0 + m(30)))
    assert v["hero"] == "On 30 min" and v["live"] == "62 % → off at ≤ 58 % or 02:00"


def test_level_reached_while_clearing_the_air_hands_over():   # a slow creep up to the level: no rise, the level
    creep = [hum(T0, 60), hum(T0 + m(12), 64), hum(T0 + m(24), 68), hum(T0 + m(36), 72)]
    r = run(RULE, [*creep, fan_on_by_hand(T0 + m(40)), hum(T0 + m(48), 75)])
    assert memory(r)["rule"] == "humidity" and memory(r)["baseline"] == 60       # the lowest kept, as Task 17
    assert log(r)[-1].what == "Humidity reached 75 % · now off at ≤ 65 %"
    assert timers(r) == {"max": T0 + m(100)}


def test_by_hand_start_at_the_level_is_the_humidity_rule():
    r = run(RULE, [hum(T0, 70), hum(T0 + m(20), 76), fan_off_by_hand(T0 + m(25)), fan_on_by_hand(T0 + m(30))])
    assert memory(r)["rule"] == "humidity" and memory(r)["baseline"] == 70
    assert timers(r) == {"max": T0 + m(90)}


def test_level_does_not_hand_over_again_after_a_limit_stop_until_below_it():   # anti-flap, as Task 17
    feeds = [hum(T0, 70), hum(T0 + m(20), 75), timer("max", T0 + m(80))]
    r = run(RULE, [*feeds, fan_on_by_hand(T0 + m(81)), hum(T0 + m(85), 76)])
    assert memory(r)["rule"] == "clear_air"
    r = run(RULE, [*feeds, fan_on_by_hand(T0 + m(81)), hum(T0 + m(85), 74), hum(T0 + m(90), 75)])
    assert memory(r)["rule"] == "humidity"


def test_by_hand_start_during_a_real_rise_is_the_humidity_rule():   # automatic start off, a shower
    r = run(with_settings(RULE, auto_rise_by=0, auto_level=0), [hum(T0, 52), hum(T0 + m(5), 61), fan_on_by_hand(T0 + m(6))])
    assert memory(r)["rule"] == "humidity" and memory(r)["baseline"] == 52
    assert timers(r) == {"max": T0 + m(66)}


def test_by_hand_start_line_says_humidity_didnt_rise():
    r = run(RULE, [hum(T0, 52), fan_on_by_hand(T0)])
    assert (log(r)[-1].what, log(r)[-1].why) == ("Turned on by hand", "Humidity didn’t rise")
    assert timers(r) == {"end": T0 + m(15), "max": T0 + m(60)}


def test_clear_the_air_at_most_says_humidity_never_rose():
    r = run(RULE, [light_on(T0), fan_on_by_hand(T0), timer("max", T0 + m(60))])
    assert outcomes(r) == ["at_most"]
    assert (log(r)[-1].what, log(r)[-1].why) == ("Bath fan off · 60 min limit", "Turned on by hand, humidity never rose")


def test_by_hand_switched_off_in_the_form():
    r = run(with_settings(RULE, by_hand=False), [fan_on_by_hand(T0)])
    assert memory(r)["rule"] is None and timers(r) == {} and log(r) == []


def test_roomwise_turning_the_fan_on_starts_nothing():
    r = run(RULE, [fan_on_by_roomwise(T0)])
    assert memory(r)["rule"] is None and timers(r) == {}


def test_humidity_run_ended_by_hand_quietly():
    r = run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), fan_off_by_hand(T0 + m(9)), timer("max", T0 + m(66))])
    assert outcomes(r) == [] and timers(r) == {} and memory(r)["rule"] is None


def test_restart_rearms_the_humidity_limit_and_drops_a_fan_found_off():
    mem = memory(run(RULE, [hum(T0, 51), hum(T0 + m(6), 63)]))
    assert timers(run(RULE, [start(T0 + m(20))], memory=mem)) == {"max": T0 + m(66)}
    found_off = Feed(T0 + m(20), Input("start"), states={FAN: _r("off", T0)})
    r = run(RULE, [found_off], memory=mem)
    assert memory(r)["rule"] is None and timers(r) == {}


def test_restart_rearms_clear_the_air():
    mem = memory(run(RULE, [light_on(T0), fan_on_by_hand(T0), light_off(T0 + m(4))]))
    assert timers(run(RULE, [start(T0 + m(10))], memory=mem)) == {"end": T0 + m(19), "max": T0 + m(60)}
    assert outcomes(run(RULE, [timer("end", T0 + m(19), late=True)], memory=mem)) == ["by_hand"]


def test_toilet_no_humidity_clears_the_air():
    toilet = configured(FanOffRule(), {"fan": TOILET_FAN, "light": TOILET_LED, "name": "Toilet fan"})
    r = run(toilet, [light_on(T0 - m(1), TOILET_LED), fan_on_by_hand(T0, TOILET_FAN), light_off(T0 + m(4), TOILET_LED),
                     timer("end", T0 + m(19))])
    assert outcomes(r) == ["by_hand"]
    assert (log(r)[-1].what, log(r)[-1].why) == ("Off · cleared the air", "15 min after the light went off")


def test_live_clearing_the_air_and_idle():
    v = live(run(RULE, [light_on(T0 - m(1)), fan_on_by_hand(T0), light_off(T0 + m(4))], now=T0 + m(10)))
    assert (v["live"], v["live_sub"]) == ("Clearing the air · 9 min left", "Light off 01:04 · fan off at 01:19")
    assert live(run(RULE, [hum(T0, 51)]))["live"] == "51 %"
    toilet = configured(FanOffRule(), {"fan": TOILET_FAN, "light": TOILET_LED})
    assert live(run(toilet, [start(T0)]))["live"] == "Off"


def test_live_hero_and_facts_while_the_humidity_rule_runs():   # Bath fan · Now, as drawn
    v = live(run(RULE, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(24), 66)]))
    assert v["live_sub"] == "On 18 min · 51 % before the bath"
    assert (v["hero"], v["hero_sub"]) == ("On 18 min", "Humidity 66 %, started at 51 % · off at ≤ 56 % or 02:06")
    assert v["facts"] == (("Why it’s on", "humidity rose 51 → 63 % in 6 min"), ("Before the bath", "51 % · remembered"),
                          ("Off at", "≤ 56 % (51 + 5), or 02:06"))


# --- the recipe ------------------------------------------------------------------------

R = RECIPES["fan"]


def _rows(form=BATH_FORM, name="Bath fan"):
    return R.build(form, HouseSettings(), name=name)


def test_template_rows_as_drawn():
    rows = _rows()
    assert [r.id for r in rows] == ["fan.when", "fan.if_rose", "fan.then", "fan.rule"]
    when, if_rose, then, rule = rows
    assert when.triggers == (Trigger("state", entity=FAN, to="on", by_hand=True),
                             Trigger("rise", entity=HUM, by=8, within_s=600),
                             Trigger("level", entity=HUM, above=75))
    assert if_rose.condition == Condition("trigger", triggers=("rise", "level"))
    assert then.action == Action("turn_on", (FAN,)) and then.settings == {"holds": True}
    assert rule.block == "fan_rule" and rule.settings["name"] == "Bath fan"
    assert {k: [x.id for x in v] for k, v in rule.branches.items()} == {
        "rise": ["fan.rise"], "by_hand": ["fan.by_hand"], "at_most": ["fan.at_most"]}
    for (branch,) in rule.branches.values():
        assert branch.action == Action("turn_off", (FAN,)) and branch.settings == {"holds": True}


def test_rule_settings_from_the_form():
    s = _rows({**BATH_FORM, "handover_by": 6, "on_light_back": "restart"})[-1].settings
    assert {k: s[k] for k in ("auto_rise_by", "auto_within_s", "auto_level", "by_hand", "margin", "after_s", "max_s",
                              "handover_by", "handover_within_s", "start_event", "on_light_back")} == {
        "auto_rise_by": 8, "auto_within_s": 600, "auto_level": 75, "by_hand": True, "margin": 5, "after_s": 900,
        "max_s": 3600, "handover_by": 6, "handover_within_s": None, "start_event": None, "on_light_back": "restart"}


def test_rise_or_level_off_leaves_its_trigger_out():
    assert [t.kind for t in _rows({**BATH_FORM, "auto_level": 0})[0].triggers] == ["state", "rise"]
    assert [t.kind for t in _rows({**BATH_FORM, "by_hand": False})[0].triggers] == ["rise", "level"]


def test_toilet_has_no_fan_on_rows():
    rows = _rows(TOILET_FORM, "Toilet fan")
    assert [r.id for r in rows] == ["fan.when", "fan.rule"]
    assert rows[0].triggers == (Trigger("state", entity=TOILET_FAN, to="on", by_hand=True),)


def test_name_comes_from_the_automation():
    a = new_from_recipe("fan", "toilet", TOILET_FORM, "Toilet fan")
    assert rows_of(a, HouseSettings())[-1].settings["name"] == "Toilet fan"


def test_form_defaults():
    a = new_from_recipe("fan", "bathroom", BATH_FORM, "Bath fan")
    assert a.recipe.form == {**BATH_FORM, "by_hand": True, "auto_rise_by": 8, "auto_within_s": 600, "auto_level": 75,
                             "margin": 5, "after_s": 900, "max_s": 3600, "handover_by": None,
                             "handover_within_s": None, "start_event": None, "on_light_back": "cancel"}


def test_lines_as_drawn():
    assert R.line(BATH_FORM, NAMES) == ("By hand, or humidity rises *8 %* in *10 min* → fan on · off at *+5 %*, "
                                        "or *15 min* after the light goes off")
    assert R.line(TOILET_FORM, NAMES) == "By hand → off *15 min* after the light goes off · at most *60 min*"


def test_describe_as_drawn():
    assert [(p.text, p.cls) for p in R.describe(BATH_FORM, NAMES)] == [
        ("By hand, or when", "w"), ("Bathroom humidity", "chip sn"), ("rises", "w"), ("8 %", "chip num"),
        ("within", "w"), ("10 min", "chip num"), ("→", "w"), ("Bathroom fan", "chip fn"), ("on · off at", "w"),
        ("+5 %", "chip num"), ("above before, or", "w"), ("15 min", "chip num"),
        ("after the light goes off · at most", "w"), ("60 min", "chip num")]
    assert [(p.text, p.cls) for p in R.describe(TOILET_FORM, NAMES)] == [
        ("Turned on by hand →", "w"), ("Toilet fan", "chip fn"), ("off", "w"), ("15 min", "chip num"), ("after", "w"),
        ("Toilet LED", "chip lt"), ("goes off · at most", "w"), ("60 min", "chip num")]


def test_tile_as_drawn():
    assert [p.text for p in R.tile()] == [
        "By hand, or when", "humidity", "rises", "8 %", "within", "10 min", "→", "fan", "on · off at", "+5 %",
        "above before, or", "15 min", "after", "the light", "goes off"]


# --- through the engine -------------------------------------------------------------------

def test_by_hand_start_is_routed_quietly():   # the IF row is routing, not "nothing happened"
    r = run(FAN_RECIPE_ROWS, [hum(T0, 52), fan_on_by_hand(T0)])
    assert [x.what for x in log(r)] == ["Turned on by hand"]


def test_full_bath_through_the_engine():
    r = run(FAN_RECIPE_ROWS, [hum(T0, 51), hum(T0 + m(6), 63), hum(T0 + m(40), 56)])
    assert cmds(r) == [("turn_on", (FAN,), None), ("turn_off", (FAN,), None)]
    assert outcomes(r) == ["rise"]


def test_toilet_through_the_engine():
    toilet = fan_automation(TOILET_FORM, "Toilet fan", "toilet")
    r = run(toilet, [light_on(T0 - m(1), TOILET_LED), fan_on_by_hand(T0, TOILET_FAN),
                     light_off(T0 + m(4), TOILET_LED), timer("end", T0 + m(19))])
    assert cmds(r) == [("turn_off", (TOILET_FAN,), None)] and outcomes(r) == ["by_hand"]
