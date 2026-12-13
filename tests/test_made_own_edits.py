"""rr-check: N1 beyond the fixer's tests."""
from datetime import timedelta

from custom_components.roomwise.blocks.base import Ctx
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.model import (
    Automation, RecipeLink, automation_from_dict, automation_to_dict, row_from_dict, row_to_dict,
)
from custom_components.roomwise.recipes import edit_steps, rows_of
from custom_components.roomwise.recipes.apply import set_row_value
from .blocktest import T0, on, off
from .test_staircase_v3 import UPGRADED, with_day, BOTTOM, TOP, HOUSE
from .test_made_own_by_time import FORM3


def walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from walk(sub)


def trip(a, rows, period, direction):
    t1 = T0 + timedelta(seconds=5)
    first, second = (BOTTOM, TOP) if direction == "up" else (TOP, BOTTOM)
    ctx = Ctx(T0, period, {second: off(T0), first: on(T0)}, HOUSE, {})
    eff = handle(a, rows, RunState.empty(), EngineInput("state", first, off(T0), on(T0)), ctx)
    out = [(c.action.kind, c.action.targets, c.action.brightness) for c in eff.commands]
    ctx2 = Ctx(t1, period, {second: on(t1), first: on(T0)}, HOUSE, {})
    eff2 = handle(a, rows, eff.run, EngineInput("state", second, off(t1), on(t1)), ctx2)
    return [x for x in out + ["|"] + [(c.action.kind, c.action.targets, c.action.brightness) for c in eff2.commands]
            if x == "|" or x[0] == "light_on"]


def rt(a):
    return automation_from_dict(automation_to_dict(a))


NO_DAY = {**UPGRADED, "down_lights": {"night": {"regular": [], "dimmable": ["light.kitchen"], "levels": {"light.kitchen": 40}}}}


def test_by_time_rows_in_form3():
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    print()
    for r in walk(rows_of(a, HOUSE)):
        if r.action is not None and r.action.kind == "light_on":
            print(r.id, r.action.targets, r.action.brightness, r.action.levels, r.action.by_time)


def test_every_period_both_directions_after_edit_steps_and_reload():
    for form in (FORM3, NO_DAY):
        a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, form))
        own = rt(edit_steps(a, HOUSE))
        for p in ("day", "evening", "night"):
            for d in ("up", "down"):
                assert trip(own, own.rows, p, d) == trip(a, rows_of(a, HOUSE), p, d), (p, d)


def test_here_only_brightness_change_of_a_by_time_row():
    """'Make it a setting -> here only' on a linked staircase's own brightness chip (path from the linked sentence)."""
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    linked = rows_of(a, HOUSE)
    hits = [r for r in walk(linked) if r.action is not None and r.action.by_time]
    assert hits
    r = hits[0]
    period = next(iter(r.action.brightness))
    print("\nrow", r.id, "period", period, "was", r.action.brightness)
    try:
        rows = set_row_value(linked, r.id, f"action/brightness/{period}", 77)
    except Exception as err:  # noqa: BLE001
        print("refused:", type(err).__name__, err)
        raise
    own = rt(Automation("staircase", "Staircase", enabled=True, rows=rows))
    after = next(x for x in walk(own.rows) if x.id == r.id)
    print("stored action:", after.action.brightness, after.action.levels)
    sent = trip(own, own.rows, period, "up") + trip(own, own.rows, period, "down")
    print("sent:", sent)
    assert any(x != "|" and x[2] == 77 for x in sent)


def test_here_only_steps_words_after_the_change():
    from custom_components.roomwise import sentence
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    rows = set_row_value(rows_of(a, HOUSE), "stairs.down", "action/brightness/evening", 77)
    own = rt(Automation("staircase", "Staircase", enabled=True, rows=rows))
    for st in sentence.steps(own.rows, {}):
        if "stairs.down" in st["ids"]:
            print("\nSteps:", " ".join(p.text for p in st["parts"]))
    plain = rt(edit_steps(a, HOUSE))
    for st in sentence.steps(plain.rows, {}):
        if "stairs.down" in st["ids"]:
            print("Steps (Edit steps only):", " ".join(p.text for p in st["parts"]),
                  [getattr(p, "path", None) for p in st["parts"] if getattr(p, "path", None)])


def test_a_0_2_own_row_without_by_time_keeps_0_2_rule_through_own_rows():
    from custom_components.roomwise.engine import _for_period
    from custom_components.roomwise.model import own_rows
    d = {"id": "stairs.then", "kind": "then",
         "action": {"kind": "light_on", "targets": ["light.stairs"], "brightness": {"evening": 30, "night": 5}}}
    r = row_from_dict(d)
    assert r.action.by_time is False
    (r2,) = own_rows((r,))
    assert r2 == r and r2.action.levels in ({}, None)
    rows = set_row_value((r,), "stairs.then", "action/brightness/night", 7)
    act = rows[0].action
    print("\n0.2 own row day:", _for_period(act, "day"), "\nnight:", _for_period(act, "night"))
    assert [x.brightness for x in _for_period(act, "day")] == [None]
    assert [x.brightness for x in _for_period(act, "night")] == [7]


def test_upgraded_0_2_staircase_stairs_evening_here_only():
    from custom_components.roomwise import sentence
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, UPGRADED))
    linked = rows_of(a, HOUSE)
    r = next(x for x in walk(linked) if x.id == "stairs.then")
    print("\nlinked stairs.then:", r.action.brightness, r.action.levels, r.action.by_time)
    for st in sentence.steps(linked, {}):
        if "stairs.then" in st["ids"]:
            print("linked chips:", [(p.text, (p.edit or {}).get("path")) for p in st["parts"] if p.edit])
    rows = set_row_value(linked, "stairs.then", "action/brightness/evening", 77)
    own = rt(Automation("staircase", "Staircase", enabled=True, rows=rows))
    sent = trip(own, own.rows, "evening", "up")
    print("sent evening after here-only 77:", sent)
    for st in sentence.steps(own.rows, {}):
        if "stairs.then" in st["ids"]:
            print("own words:", " ".join(p.text for p in st["parts"]))


def _steps_text(rows, row_id):
    from custom_components.roomwise import sentence
    for st in sentence.steps(rows, {}):
        if row_id in st["ids"]:
            return " ".join(p.text for p in st["parts"])


def test_r1_here_only_on_a_by_time_chip_is_sent_shown_and_keeps_the_other_periods():
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    rows = set_row_value(rows_of(a, HOUSE), "stairs.down", "action/brightness/evening", 77)
    own = rt(Automation("staircase", "Staircase", enabled=True, rows=rows))
    down = next(x for x in walk(own.rows) if x.id == "stairs.down")
    assert down.action.levels == {"evening": {"light.kitchen": 77}, "night": {"light.kitchen": 40}}
    assert [x[2] for x in trip(own, own.rows, "evening", "down") if x != "|" and x[1] == ("light.kitchen",)] == [77]
    assert [x[2] for x in trip(own, own.rows, "night", "down") if x != "|" and x[1] == ("light.kitchen",)] == [40]
    assert trip(own, own.rows, "day", "down") == [x for x in trip(a, rows_of(a, HOUSE), "day", "down")]
    said = _steps_text(own.rows, "stairs.down")
    assert "77 %" in said and "40 %" in said


def test_r2_edit_steps_still_shows_a_by_time_lights_levels():
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    linked, own = _steps_text(rows_of(a, HOUSE), "stairs.down"), _steps_text(rt(edit_steps(a, HOUSE)).rows, "stairs.down")
    assert "60 %" in linked and "40 %" in linked and "60 %" in own and "40 %" in own
    then = _steps_text(rt(edit_steps(a, HOUSE)).rows, "stairs.then")
    assert "20 %" in then


def test_r2_a_shared_level_chip_edits_every_light_of_its_period():
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    own = rt(edit_steps(a, HOUSE))
    rows = set_row_value(own.rows, "stairs.then", "action/levels/evening", 55)
    row = next(x for x in walk(rows) if x.id == "stairs.then")
    assert set(row.action.levels["evening"].values()) == {55} and set(row.action.levels["night"].values()) != {55}
