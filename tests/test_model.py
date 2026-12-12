import dataclasses

from custom_components.roomwise.model import (
    Action,
    Automation,
    Condition,
    Known,
    RecipeLink,
    Replaced,
    Row,
    RowProblem,
    Trigger,
    automation_from_dict,
    automation_to_dict,
    lanes,
    validate_rows,
)

DOWN = "binary_sensor.fixture_stairs_low_sensor_presence"
UP = "binary_sensor.fixture_hall_presence"
LIGHT = "light.staircase"

STAIRCASE_ROWS = {
    "id": "a_staircase",
    "name": "Staircase",
    "area_id": "staircase",
    "enabled": True,
    "paused_reason": None,
    "recipe": None,
    "made_from": "staircase",
    "replaces": [],
    "overrides": {},
    "schema": 1,
    "rows": [
        {"id": "stairs.when", "kind": "when", "triggers": [
            {"kind": "state", "entity": DOWN, "to": "on"},
            {"kind": "state", "entity": UP, "to": "on"},
        ]},
        {"id": "stairs.if", "kind": "if", "condition": {"kind": "period", "periods": ["evening", "night"]}},
        {"id": "stairs.on", "kind": "then", "action": {
            "kind": "light_on", "targets": [LIGHT], "brightness": {"evening": 40, "night": 10}}},
        {"id": "stairs.direction", "kind": "block", "block": "direction",
         "settings": {"first": DOWN, "second": UP, "window_s": 20},
         "branches": {
             "up": [{"id": "stairs.up.off", "kind": "then", "action": {
                 "kind": "light_off", "targets": [LIGHT], "after_s": 20}}],
             "down": [{"id": "stairs.down.off", "kind": "then", "action": {
                 "kind": "light_off", "targets": [LIGHT], "after_s": 30, "keep_on_while": DOWN}}],
             "one_end": [{"id": "stairs.end.off", "kind": "then", "action": {
                 "kind": "light_off", "targets": [LIGHT], "after_s": 20}}],
         }},
    ],
}
STAIRCASE = automation_from_dict(STAIRCASE_ROWS)

PANTRY = {
    "id": "a_pantry",
    "name": "Pantry light",
    "area_id": "pantry",
    "enabled": False,
    "recipe": {"id": "motion_light", "version": 1, "form": {"sensors": ["binary_sensor.pantry_motion"], "lights": ["light.pantry"], "off_after_s": None}},
    "made_from": None,
    "overrides": {"off_after_s": 15},
    "schema": 1,
}

KNOWN = Known(
    entities=frozenset({DOWN, UP, LIGHT}),
    blocks={"direction": ("up", "down", "one_end"), "presence_light": ("on", "off")},
)


def replace_row(rows, row_id, **changes):
    return tuple(dataclasses.replace(r, **changes) if r.id == row_id else r for r in rows)


def with_target(rows, entity):
    return tuple(
        dataclasses.replace(r, action=dataclasses.replace(r.action, targets=(*r.action.targets, entity)))
        if r.kind == "then" else r
        for r in rows
    )


def test_round_trip_and_lanes():
    a = automation_from_dict(STAIRCASE_ROWS)     # the drawn Staircase steps as rows
    assert automation_from_dict(automation_to_dict(a)) == a
    (when, rest), = lanes(a.rows)
    assert [t.entity for t in when.triggers] == ["binary_sensor.fixture_stairs_low_sensor_presence", "binary_sensor.fixture_hall_presence"]
    assert [r.kind for r in rest] == ["if", "then", "block"]
    assert set(rest[2].branches) == {"up", "down", "one_end"}


def test_to_dict_matches_the_stored_json():
    assert automation_to_dict(STAIRCASE) == STAIRCASE_ROWS


def test_parsed_types():
    a = STAIRCASE
    assert isinstance(a, Automation) and a.rows[0].triggers[0] == Trigger("state", entity=DOWN, to="on")
    assert a.rows[1].condition == Condition("period", periods=("evening", "night"))
    assert a.rows[2].action == Action("light_on", (LIGHT,), brightness={"evening": 40, "night": 10})
    down = a.rows[3].branches["down"]
    assert down == (Row("stairs.down.off", "then", action=Action("light_off", (LIGHT,), after_s=30, keep_on_while=DOWN)),)


def test_json_keyword_fields():
    t = automation_from_dict({"id": "x", "name": "x", "rows": [
        {"id": "w", "kind": "when", "triggers": [{"kind": "state", "entity": DOWN, "from": "off", "to": "on"}]},
        {"id": "i", "kind": "if", "condition": {"kind": "state", "entity": UP, "is": "off"}},
    ]})
    assert t.rows[0].triggers[0].from_ == "off" and t.rows[1].condition.is_ == "off"
    d = automation_to_dict(t)
    assert d["rows"][0]["triggers"][0]["from"] == "off" and d["rows"][1]["condition"]["is"] == "off"


def test_defaults_for_a_new_automation():
    a = automation_from_dict({"id": "x", "name": "X"})
    assert (a.area_id, a.enabled, a.paused_reason, a.recipe, a.made_from) == (None, False, None, None, None)
    assert (a.replaces, dict(a.overrides), a.rows, a.schema) == ((), {}, (), 1)


def test_recipe_link_and_rows_only_without_recipe():
    a = automation_from_dict(PANTRY)
    assert a.recipe == RecipeLink("motion_light", 1, PANTRY["recipe"]["form"])
    assert dict(a.overrides) == {"off_after_s": 15}
    d = automation_to_dict(dataclasses.replace(a, rows=STAIRCASE.rows))
    assert "rows" not in d and d["recipe"]["form"]["off_after_s"] is None
    assert automation_from_dict(automation_to_dict(a)) == a


def test_replaced_round_trip():
    a = automation_from_dict({**PANTRY, "replaces": [{"kind": "automation", "id": "automation.pantry_light", "name": "Pantry Light"}]})
    assert a.replaces == (Replaced("automation", "automation.pantry_light", "Pantry Light"),)
    assert automation_to_dict(a)["replaces"] == [{"kind": "automation", "id": "automation.pantry_light", "name": "Pantry Light"}]


def test_lanes_split_on_every_when():
    rows = (
        Row("w1", "when", triggers=(Trigger("state", entity=DOWN),)),
        Row("t1", "then", action=Action("light_on", (LIGHT,))),
        Row("w2", "when", triggers=(Trigger("time", at="01:00"),)),
        Row("t2", "then", action=Action("light_off", (LIGHT,))),
        Row("t3", "then", action=Action("light_off", (LIGHT,))),
    )
    assert [(w.id, [r.id for r in rest]) for w, rest in lanes(rows)] == [("w1", ["t1"]), ("w2", ["t2", "t3"])]
    assert lanes(()) == []


def test_validate_in_plain_words():
    bad = replace_row(STAIRCASE.rows, "stairs.direction", branches={"sideways": ()})
    assert validate_rows(bad, KNOWN) == [RowProblem("stairs.direction", "Direction has no “sideways” — it gives up, down or one end.")]
    assert validate_rows(with_target(STAIRCASE.rows, "light.gone"), KNOWN)[0].text == "light.gone is not in Home Assistant any more."
    assert validate_rows(STAIRCASE.rows[1:], KNOWN)[0].text == "Start with WHEN: something has to happen first."


def test_the_drawn_staircase_is_clean():
    assert validate_rows(STAIRCASE.rows, KNOWN) == []


def test_validate_other_checks():
    rows = STAIRCASE.rows
    assert validate_rows(replace_row(rows, "stairs.direction", block="teleport"), KNOWN) == [
        RowProblem("stairs.direction", "There is no “teleport” block.")]
    nested = replace_row(rows, "stairs.direction", branches={"up": (Row("x", "block", block="direction"),)})
    assert validate_rows(nested, KNOWN) == [RowProblem("x", "Under “up” only IF and THEN rows can go.")]
    neg = replace_row(rows, "stairs.on", action=Action("light_on", (LIGHT,), after_s=-5))
    assert validate_rows(neg, KNOWN) == [RowProblem("stairs.on", "A time can't be less than zero.")]
    neg_trigger = replace_row(rows, "stairs.when", triggers=(Trigger("state", entity=DOWN, for_s=-1),))
    assert validate_rows(neg_trigger, KNOWN) == [RowProblem("stairs.when", "A time can't be less than zero.")]
    gone_cond = replace_row(rows, "stairs.if", condition=Condition("state", entity="input_boolean.gone", is_="on"))
    assert validate_rows(gone_cond, KNOWN)[0].text == "input_boolean.gone is not in Home Assistant any more."
    assert validate_rows((), KNOWN) == [RowProblem("", "Start with WHEN: something has to happen first.")]


def test_notify_targets_are_not_entities():
    rows = STAIRCASE.rows + (Row("n", "then", action=Action("notify", ("notify.mobile_app_phone",))),)
    assert validate_rows(rows, KNOWN) == []


def test_mapping_fields_have_fresh_defaults():
    assert Row("a", "then").settings is not Row("b", "then").settings
    assert Automation("a", "A").overrides is not Automation("b", "B").overrides


# --- the final review: rows from any client are checked before they are stored ------------------

W = Row("w", "when", triggers=(Trigger("state", entity=DOWN, to="on"),))
T = Row("t", "then", action=Action("light_on", (LIGHT,)))


def test_validate_refuses_unknown_trigger_and_condition_kinds():
    rows = (Row("w", "when", triggers=(Trigger("teleport", entity=DOWN),)),
            Row("i", "if", condition=Condition("moon")), T)
    assert validate_rows(rows, KNOWN) == [RowProblem("w", "There is no “teleport” trigger."),
                                          RowProblem("i", "There is no “moon” condition.")]


def test_validate_refuses_an_entity_that_is_not_a_name():
    rows = (Row("w", "when", triggers=(Trigger("state", entity=[DOWN], to="on"),)),
            Row("t", "then", action=Action("light_on", (LIGHT, 5))))
    assert validate_rows(rows, KNOWN) == [RowProblem("w", "Pick an entity: [‘binary_sensor.fixture_stairs_low_sensor_presence’] is not one."),
                                          RowProblem("t", "Pick an entity: 5 is not one.")]


def test_validate_refuses_a_time_of_day_that_is_not_one():
    rows = (Row("w", "when", triggers=(Trigger("time", at="25:99"),)), T)
    assert validate_rows(rows, KNOWN) == [RowProblem("w", "A time of day is written as 23:00.")]
    ok = (Row("w", "when", triggers=(Trigger("time", at="23:00"),)), T)
    assert validate_rows(ok, KNOWN) == []


def test_validate_refuses_two_steps_with_one_id():
    rows = (W, T, Row("t", "then", action=Action("light_off", (LIGHT,))))
    assert validate_rows(rows, KNOWN) == [RowProblem("t", "Two steps have the id “t”.")]
    nested = replace_row(STAIRCASE.rows, "stairs.direction", branches={"up": (Row("stairs.on", "then", action=Action("light_off", (LIGHT,))),)})
    assert validate_rows(nested, KNOWN) == [RowProblem("stairs.on", "Two steps have the id “stairs.on”.")]


def test_validate_a_when_with_nothing_after_it():
    rows = (W, T, Row("w2", "when", triggers=(Trigger("state", entity=UP, to="on"),)))
    assert validate_rows(rows, KNOWN) == [RowProblem("w2", "Nothing happens after this WHEN.")]


def test_validate_an_if_below_the_then_it_should_guard():
    rows = (W, T, Row("i", "if", condition=Condition("period", periods=("night",))))
    assert validate_rows(rows, KNOWN) == [RowProblem("i", "Put IF above the THEN it should guard.")]


def test_validate_numbers_and_periods():
    rows = (W, Row("i", "if", condition=Condition("numeric", entity=DOWN, above="x")),
            Row("j", "if", condition=Condition("period", periods=("noon",))), T)
    assert validate_rows(rows, KNOWN) == [RowProblem("i", "A level has to be a number."),
                                          RowProblem("j", "There is no “noon” time of day.")]


def test_every_recipe_builds_clean_rows():
    """The new checks never fault what a recipe builds."""
    from custom_components.roomwise import blocks
    from custom_components.roomwise.house import HouseSettings
    from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

    known = Known(entities=frozenset(), blocks={k: b.outcomes for k, b in blocks.REGISTRY.items()})
    for rid in RECIPES:
        form = {"action": {"kind": "turn_on", "targets": [LIGHT]}} if rid == "ha_start" else {}  # one with nothing to do is flagged
        rows = rows_of(new_from_recipe(rid, None, form, "x"), HouseSettings()) or (W, T)  # a wall switch with no button
        structural = [p for p in validate_rows(rows, known)
                      if "Home Assistant" not in p.text]
        assert structural == [], rid
