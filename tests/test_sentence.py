from custom_components.roomwise.model import Action, Automation, Condition, Row, Trigger
from custom_components.roomwise.sentence import B, C, P, W, Part, generic, line, num, row_parts

NAMES = {
    "binary_sensor.stairs_down_motion": "Staircase Down Motion Sensor",
    "binary_sensor.hallway_motion": "Hallway Motion Sensor",
    "media_player.living_room_tv": "Living Room TV",
    "light.living_room_led": "Living Room LED",
}

STAIRCASE = Automation(
    id="1000000000001", name="Staircase",
    rows=(Row(
        "w1", "when", settings={"within_m": 2.6},
        triggers=(Trigger("state", entity="binary_sensor.stairs_down_motion", to="on"),
                  Trigger("state", entity="binary_sensor.hallway_motion", to="on")),
    ),),
)

CUSTOM_TV_OFF = Automation(
    id="1000000000002", name="TV off",
    rows=(
        Row("w1", "when", triggers=(Trigger("state", entity="media_player.living_room_tv", to="off"),)),
        Row("t1", "then", action=Action("light_off", targets=("light.living_room_led",))),
    ),
)


def test_line_marks_keys():
    assert line("Someone seen → Toilet LED by time of day · off after *60 s* empty") == [
        {"text": "Someone seen → Toilet LED by time of day · off after ", "cls": ""},
        {"text": "60 s", "cls": "k"}, {"text": " empty", "cls": ""}]


def test_num():
    assert [num(8, "%"), num(600, "s→min"), num(2.6, "m"), num(7200, "s→h"), num(60, "s")] == [
        "8 %", "10 min", "2.6 m", "2 h", "60 s"]


def test_constructors():
    assert [W("a"), B("b"), C("c"), C("d", "lt"), P("e")] == [
        Part("a", "w"), Part("b", ""), Part("c", "chip"), Part("d", "chip lt"), Part("e", "chip ph")]


def test_staircase_steps_rows_as_drawn():
    parts = row_parts(STAIRCASE.rows[0], NAMES)
    assert [p.text for p in parts] == [
        "Staircase Down Motion Sensor", "sees someone within", "2.6 m", "· or", "Hallway Motion Sensor", "does"]
    assert [p.cls for p in parts] == ["chip sn", "w", "chip num", "w", "chip sn", "w"]


def test_generic_custom():
    parts, l2 = generic(CUSTOM_TV_OFF, CUSTOM_TV_OFF.rows, NAMES)
    assert l2 == "When *Living Room TV* turns off → *Living Room LED* off"
    assert parts[0] == W("When")
    assert Part("Living Room LED", "chip lt") in parts


def test_generic_with_period_condition():
    rows = (CUSTOM_TV_OFF.rows[0],
            Row("i1", "if", condition=Condition("period", periods=("evening", "night"))),
            CUSTOM_TV_OFF.rows[1])
    _, l2 = generic(CUSTOM_TV_OFF, rows, NAMES)
    assert l2 == "When *Living Room TV* turns off it is *evening* or *night* → *Living Room LED* off"


def test_unknown_entity_falls_back_to_id():
    r = Row("w1", "when", triggers=(Trigger("state", entity="sensor.x", to="on"),))
    assert [p.text for p in row_parts(r, {})] == ["sensor.x", "turns on"]


def test_period_condition_chips_as_drawn():
    parts = row_parts(Row("i1", "if", condition=Condition("period", periods=("evening", "night"))), NAMES)
    assert parts == [W("it is"), C("evening"), W("or"), C("night")]


# --- Task 37: rows the Steps editor adds, before anything is picked ------------------------------

from custom_components.roomwise.model import row_from_dict  # noqa: E402
from custom_components.roomwise.sentence import steps  # noqa: E402

# As the page's NEW_ROWS put them in.
NEW_ROWS = {
    "when": {"kind": "when", "triggers": [{"kind": "state", "to": "on"}]},
    "if": {"kind": "if", "condition": {"kind": "period", "periods": ["evening", "night"]}},
    "then": {"kind": "then", "action": {"kind": "light_on", "targets": []}},
    "step": {"kind": "then", "action": {"kind": "step", "targets": []}},
    "direction": {"kind": "block", "block": "direction", "settings": {"window_s": 30}, "branches": {"up": [], "down": [], "one_end": []}},
    "humidity_baseline": {"kind": "block", "block": "humidity_baseline", "settings": {"by": 8, "within_s": 600, "margin": 5, "max_s": 3600}, "branches": {"on": [], "done": []}},
    "clear_air": {"kind": "block", "block": "clear_air", "settings": {"after_s": 900, "max_s": 3600, "on_light_back": "cancel"}, "branches": {"done": [], "at_most": []}},
    "presence_light": {"kind": "block", "block": "presence_light", "settings": {"sensors": [], "lights": {}}},
    "watchdog": {"kind": "block", "block": "watchdog", "settings": {"entities": [], "for_min": 120, "notify_targets": []}, "branches": {"silent": []}},
    "appliance_cycle": {"kind": "block", "block": "appliance_cycle", "settings": {"targets": []}, "branches": {"started": [], "finished": []}},
    "power_cycle": {"kind": "block", "block": "power_cycle", "settings": {"max_attempts": 3}},
    "countdown": {"kind": "block", "block": "countdown", "settings": {"after_s": 600}, "branches": {"done": []}},
}


def test_every_new_row_reads_with_its_blanks_to_fill():
    rows = [row_from_dict({"id": k, **d}) for k, d in NEW_ROWS.items()]
    st = steps(rows, {}, (5, 50, 100))
    assert len(st) == len(rows)
    said = {r.id: " ".join(p.text for p in s["parts"]) for r, s in zip(rows, st)}
    assert said["when"] == "something turns on"
    assert said["then"] == "lights on"
    assert said["step"] == "a light next of 5 % 50 % 100 % and back down"
    assert said["direction"] == "Direction — bottom sensor then top sensor within 30 s is up, the other way down"
    assert said["watchdog"] == "Sensor watchdog — sensors silent or unavailable for 2 h → tell someone"
    # every blank opens what fills it, a presence light's lights by time of day too
    blanks = [p for s in st for p in s["parts"] if p.cls == "chip ph"]
    assert [p.text for p in blanks if not p.edit] == []
    lights = next(p for s in st for p in s["parts"] if p.text == "lights" and p.edit["id"] == "presence_light")
    assert lights.edit == {"id": "presence_light", "path": "settings/lights", "kind": "period_lights"}


def test_a_presence_lights_chips_are_its_lights_by_time_of_day():
    r = row_from_dict({"id": "p", "kind": "block", "block": "presence_light", "settings": {
        "sensors": ["binary_sensor.hall"], "lights": {
            "evening": {"regular": ["light.living_room_led"], "dimmable": ["light.lamp"]},
            "night": {"regular": [], "dimmable": ["light.lamp"]}}}})
    parts = row_parts(r, NAMES)
    chips = [p.text for p in parts if p.edit and p.edit["kind"] == "period_lights"]
    assert chips == ["Living Room LED", "light.lamp"]


def test_gentle_reads_open_or_close_and_an_empty_target_picks_its_kind():
    close = Row("g", "then", action=Action("gentle", targets=("cover.bedroom",), params={"to": "close"}))
    assert [p.text for p in row_parts(close, {})][-1] == "close gently"
    opens = Row("g", "then", action=Action("gentle", params={"to": "open"}))
    parts = row_parts(opens, {})
    assert [p.text for p in parts] == ["curtains", "open gently"]
    assert parts[0].edit["role"] == "cover"
    on = Row("s", "then", action=Action("turn_on"))
    assert row_parts(on, {})[0].edit["role"] == "plug"


def test_a_toggle_reads_verb_first_and_a_level_in_percent():
    r = Row("t", "then", action=Action("toggle", targets=("light.living_room_led",)))
    assert [p.text for p in row_parts(r, NAMES)] == ["toggle", "Living Room LED"]
    lv = Row("w", "when", triggers=(Trigger("level", entity="sensor.h", above=75),))
    assert [p.text for p in row_parts(lv, {})] == ["sensor.h", "reaches", "75 %"]
