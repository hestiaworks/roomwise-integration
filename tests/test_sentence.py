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
