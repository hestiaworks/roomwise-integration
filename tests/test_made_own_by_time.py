from custom_components.roomwise.blocks.base import Ctx
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.model import Automation, RecipeLink, automation_from_dict, automation_to_dict
from custom_components.roomwise.recipes import edit_steps, rows_of
from .blocktest import T0, on, off
from .test_staircase_v3 import UPGRADED, with_day, BOTTOM, TOP, HOUSE

FORM3 = {**with_day(UPGRADED, {"light.stairs": 20}),
         "down_lights": {"evening": {"regular": [], "dimmable": ["light.kitchen"], "levels": {"light.kitchen": 60}},
                         "night": {"regular": [], "dimmable": ["light.kitchen"], "levels": {"light.kitchen": 40}}}}


def sent(a, rows):
    from datetime import timedelta
    t1 = T0 + timedelta(seconds=5)
    ctx = Ctx(T0, "day", {BOTTOM: off(T0), TOP: on(T0)}, HOUSE, {})
    eff = handle(a, rows, RunState.empty(), EngineInput("state", TOP, off(T0), on(T0)), ctx)
    out = [(c.action.kind, c.action.targets, c.action.brightness) for c in eff.commands]
    ctx2 = Ctx(t1, "day", {BOTTOM: on(t1), TOP: on(T0)}, HOUSE, {})
    eff2 = handle(a, rows, eff.run, EngineInput("state", BOTTOM, off(t1), on(t1)), ctx2)
    return out + ["|"] + [(c.action.kind, c.action.targets, c.action.brightness) for c in eff2.commands]


def test_n1_made_own_then_reloaded_sends_what_the_recipe_sent():
    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    linked = sent(a, rows_of(a, HOUSE))
    own = edit_steps(a, HOUSE)
    own_mem = sent(own, own.rows)
    stored = automation_from_dict(automation_to_dict(own))
    own_stored = sent(stored, stored.rows)
    print("\nlinked:", linked, "\nown (in memory):", own_mem, "\nown (after store reload):", own_stored)
    assert own_stored == linked


def test_n1_make_it_a_setting_here_only_keeps_the_rule_after_a_reload():
    from custom_components.roomwise.recipes.apply import set_row_value

    a = Automation("staircase", "Staircase", enabled=True, recipe=RecipeLink("staircase", 3, FORM3))
    linked = [x for x in sent(a, rows_of(a, HOUSE)) if x == "|" or x[0] == "light_on"]
    rows = set_row_value(rows_of(a, HOUSE), "stairs.up", "action/after_s", 5)
    own = Automation("staircase", "Staircase", enabled=True, rows=rows)
    stored = automation_from_dict(automation_to_dict(own))
    assert [x for x in sent(stored, stored.rows) if x == "|" or x[0] == "light_on"] == linked
