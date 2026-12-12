"""Problems: the warnings at the top of the Now page. Made-up ids throughout."""

from dataclasses import replace
from datetime import timedelta

from custom_components.roomwise import blocks
from custom_components.roomwise.activity import old_back_on
from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.engine import RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Known, Replaced, Row, Trigger, validate_rows
from custom_components.roomwise.problems import Problem, evaluate
from custom_components.roomwise.recipes import new_from_recipe, rows_of

from .blocktest import T0, m, on

NOW = T0
HOUSE = HouseSettings()
HUMIDITY = "sensor.fixture_bath_humidity_sensor"
MOTION = "binary_sensor.fixture_hall_presence"
LAMP = "light.hallway_lamp"
PLUG = "switch.boiler_plug"
POWER = "sensor.boiler_power"
NAMES = {HUMIDITY: "Bathroom Temp Sensor", MOTION: "Hallway Motion Sensor", LAMP: "Hallway Lamp",
         PLUG: "Boiler plug", "switch.bath_fan": "Bath fan"}
KNOWN = Known(entities=frozenset({HUMIDITY, MOTION, LAMP, PLUG, POWER, "switch.bath_fan", "light.bath",
                                  "cover.living", "cover.living_old"}),
              blocks={k: b.outcomes for k, b in blocks.REGISTRY.items()})


def rows_of_house(a):
    return rows_of(a, HOUSE)


def made(recipe, name, form, **kw) -> Automation:
    return replace(new_from_recipe(recipe, None, form, name), enabled=True, **kw)


BATH_FAN = made("fan", "Bath fan", {"fan": "switch.bath_fan", "humidity": HUMIDITY})
HALLWAY = made("motion_light", "Hallway light",
               {"sensors": [MOTION], "lights": {"day": {"regular": [LAMP], "dimmable": []}}})
KITCHEN_SWITCH = made("wall_switch", "Kitchen switch", {
    "devices": [{"device_id": "dev1", "topic": "zigbee2mqtt/Kitchen Switch/action"}],
    "buttons": {"dev1|Top left": {"single": {"do": "toggle", "targets": [LAMP]}}},
})
RECOVERY = made("recovery", "Boiler recovery",
                {"device_name": "Boiler", "plug_switch": PLUG, "power_sensor": POWER})
HEALTHY = {HUMIDITY: Reading("50", reported=NOW - m(5)), MOTION: Reading("off", reported=NOW - m(5)),
           LAMP: Reading("off"), PLUG: Reading("on"), POWER: Reading("0"), "switch.bath_fan": Reading("off")}


def run_(autos, states=HEALTHY, mqtt_ok=True, runs=None, **kw):
    return evaluate(autos, rows_of_house, runs or {}, states, NOW, NAMES, mqtt_ok, KNOWN, house=HOUSE, **kw)


def off_auto(a):
    return replace(a, enabled=False)


def test_silent_humidity_as_drawn():
    (p,) = run_([BATH_FAN], {**HEALTHY, HUMIDITY: Reading("50", reported=NOW - m(190))})
    assert (p.severity, p.title) == ("warning", "Bathroom Temp Sensor silent for 3 h 10 min")
    assert p.detail == ("Until it reports again, Bath fan stops only at its 60 min limit. "
                        "Press the sensor’s button if it stays silent.")
    assert p.automation_id == BATH_FAN.id and p.since == NOW - m(190)


def test_stuck_presence():
    (p,) = run_([HALLWAY], {**HEALTHY, MOTION: on(reported=NOW - m(25))})
    assert p.title == "Hallway Motion Sensor stuck for 25 min"
    assert p.detail == "Treated as nobody there, so Hallway light turned its lights off."


def test_presence_not_stuck_yet_or_guard_off():
    assert run_([HALLWAY], {**HEALTHY, MOTION: on(reported=NOW - m(5))}) == []
    ovr = replace(HALLWAY, overrides={"guard": False})
    assert run_([ovr], {**HEALTHY, MOTION: on(reported=NOW - m(25))}) == []


def test_old_back_on():
    pantry = replace(made("motion_light", "Pantry light", {"sensors": [MOTION]}), enabled=False,
                     paused_reason="old_on", replaces=(Replaced("automation", "automation.pantry_light", "Pantry Light"),))
    (p,) = run_([pantry])
    assert p.detail == ("‘Pantry Light’ was turned on again in Home Assistant. "
                        "Pantry light is paused so the two never run together.")
    assert p.detail == old_back_on("Pantry Light", "Pantry light")[2]
    assert p.automation_id == pantry.id


def test_old_back_on_names_the_old_one_that_is_on():
    a = replace(HALLWAY, enabled=False, paused_reason="old_on", replaces=(
        Replaced("automation", "automation.one", "One"), Replaced("automation", "automation.two", "Two")))
    (p,) = run_([a], {**HEALTHY, "automation.two": Reading("on")})
    assert "‘Two’" in p.detail


def test_mqtt_down():
    assert [p.title for p in run_([KITCHEN_SWITCH], mqtt_ok=False)] == [
        "Wall switches can’t be heard: MQTT is not connected"]


def test_mqtt_down_without_a_button_lane_or_with_it_off_raises_nothing():
    assert run_([HALLWAY, BATH_FAN], mqtt_ok=False) == []
    assert run_([off_auto(KITCHEN_SWITCH)], mqtt_ok=False) == []


def test_recipe_linked_automation_has_no_false_row_problem():
    assert run_([BATH_FAN]) == []
    assert run_([HALLWAY, KITCHEN_SWITCH, RECOVERY]) == []


def with_light(a, light):
    return replace(a, recipe=replace(a.recipe, form={**a.recipe.form, "lights": {"day": {"regular": [light], "dimmable": []}}}))


def test_missing_target():
    p = run_([with_light(HALLWAY, "light.gone")])[0]
    assert p.detail == "light.gone is not in Home Assistant any more." and p.severity == "warning"


def test_missing_entity_inside_block_settings():
    gone = replace(BATH_FAN, recipe=replace(BATH_FAN.recipe, form={**BATH_FAN.recipe.form, "humidity": "sensor.gone"}))
    assert "sensor.gone is not in Home Assistant any more." in [p.detail for p in run_([gone])]


def test_unavailable_target():
    (p,) = run_([HALLWAY], {**HEALTHY, LAMP: Reading("unavailable", changed=NOW - m(3))})
    assert p.title == "Hallway Lamp is unavailable" and p.since == NOW - m(3)
    assert p.detail == "Hallway light can’t switch it until it is back."


def test_switched_off_automations_raise_nothing():
    silent = {**HEALTHY, HUMIDITY: Reading("50", reported=NOW - m(190)), MOTION: on(reported=NOW - m(25)),
              LAMP: Reading("unavailable")}
    assert run_([off_auto(BATH_FAN), off_auto(HALLWAY)], silent) == []


def test_unknown_row_and_action_kinds():
    bad = replace(HALLWAY, recipe=None, rows=(
        Row("w", "when", triggers=(Trigger("state", entity=MOTION),)),
        Row("t", "then", action=Action("explode", (LAMP,))),
        Row("x", "banana")))
    texts = [p.detail for p in run_([bad])]
    assert any("explode" in t for t in texts) and any("banana" in t for t in texts)


def test_a_non_numeric_time_does_not_crash_the_validator():
    rows = (Row("w", "when", triggers=(Trigger("state", entity=MOTION, for_s="soon"),)),)
    assert validate_rows(rows, KNOWN)  # a problem, not an exception


def test_failed_calls_are_surfaced_until_they_clear():
    failed = {LAMP: (NOW - m(2), "Couldn't turn Hallway Lamp on")}
    (p,) = run_([HALLWAY], failed=failed)
    assert p.title == "Couldn't turn Hallway Lamp on" and p.since == NOW - m(2)
    assert p.automation_id == HALLWAY.id
    assert run_([HALLWAY], failed={}) == []
    assert run_([off_auto(HALLWAY)], failed=failed) == []


def test_failed_call_of_an_unknown_owner_still_shows():
    (p,) = run_([], failed={"light.orphan": (NOW, "Couldn't turn Orphan on")})
    assert p.automation_id is None


def test_stuck_plug_of_a_switched_off_recovery_shows():
    off = off_auto(RECOVERY)
    row = next(r for r in rows_of_house(off) if r.kind == "block")
    runs = {off.id: RunState(memory={row.id: {"in_progress": True}}, timers={}, pending={})}
    (p,) = run_([off], {**HEALTHY, PLUG: Reading("off")}, runs=runs)
    assert p.severity == "critical" and p.title == "Boiler plug is off"
    assert "Check it now" in p.detail and p.automation_id == off.id
    assert run_([off], HEALTHY, runs=runs) == []                       # plug back on
    assert run_([off], {**HEALTHY, PLUG: Reading("off")}, runs={}) == []  # not in progress


def test_pending_cover_id_give_back_shows():
    off = off_auto(HALLWAY)
    ids = {off.id: {"own": "cover.living_gentle", "old": "cover.living"}}
    (p,) = run_([off], cover_ids=ids)
    assert p.automation_id == off.id and "cover.living" in p.detail
    assert p.detail.endswith("switch the room back on in the Gentle Cover module.")  # the canvas's name for it
    assert run_([HALLWAY], cover_ids={HALLWAY.id: ids[off.id]}) == []  # switched on: it holds them rightly
    assert run_([off], cover_ids={}) == []


def test_critical_first():
    off = off_auto(RECOVERY)
    row = next(r for r in rows_of_house(off) if r.kind == "block")
    runs = {off.id: RunState(memory={row.id: {"in_progress": True}}, timers={}, pending={})}
    out = run_([HALLWAY, off], {**HEALTHY, MOTION: on(reported=NOW - m(25)), PLUG: Reading("off")}, runs=runs)
    assert [p.severity for p in out] == ["critical", "warning"]
    assert isinstance(out[0], Problem) and len({p.key for p in out}) == 2


def test_silent_after_is_a_house_setting():
    """Final review I8: how long a humidity sensor may be silent is Settings', not fixed (2 h)."""
    quiet = {**HEALTHY, HUMIDITY: Reading("50", reported=NOW - m(40))}
    assert run_([BATH_FAN], quiet) == []
    (p,) = run_([replace(BATH_FAN, overrides={"silent_min": 30})], quiet)
    assert p.title == "Bathroom Temp Sensor silent for 40 min"


def test_pause_all_is_an_info_line_last():
    found = run_([HALLWAY], {**HEALTHY, MOTION: on(reported=NOW - m(25))}, paused=True)
    assert [(p.key, p.severity, p.title) for p in found][-1] == ("paused", "info", "Roomwise is paused")
    assert found[0].severity == "warning"
