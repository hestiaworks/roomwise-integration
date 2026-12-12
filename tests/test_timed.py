"""Timed actions: "after", "for" and "keep on while"."""

from custom_components.roomwise.blocks.base import Pending
from custom_components.roomwise.engine import RunState, next_due
from custom_components.roomwise.model import Action
from custom_components.roomwise.timed import due, plan

from .blocktest import T0, m, off, on, s, unavailable

OFF_KITCHEN = Action("light_off", ("light.kitchen_led",))


def test_for_turns_on_now_and_plans_off_per_target():
    cmds_, ps = plan(Action("light_on", ("light.kitchen_led",), brightness=40, for_s=180), T0, "going down")
    assert [c.action.kind for c in cmds_] == ["light_on"] and [(p.key, p.action.kind, p.due) for p in ps] == [("act:light.kitchen_led", "light_off", T0 + m(3))]


def test_after_plans_one_pending_per_target():
    cmds_, ps = plan(Action("light_off", ("light.staircase_led", "light.fixture_rail_led"), after_s=10), T0, "up")
    assert cmds_ == () and [p.key for p in ps] == ["act:light.staircase_led", "act:light.fixture_rail_led"]
    assert all(p.due == T0 + s(10) for p in ps)


def test_keep_on_while_someone_is_seen():
    p = Pending("act:light.kitchen_led", OFF_KITCHEN, T0, "binary_sensor.entryway_motion_sensor_presence", "down")
    fire, keep = due({p.key: p}, T0, {"binary_sensor.entryway_motion_sensor_presence": on()})
    assert fire == [] and keep[p.key].kept is True
    fire, keep = due(keep, T0 + s(5), {"binary_sensor.entryway_motion_sensor_presence": off()})
    assert [f.key for f in fire] == [p.key] and keep == {}


def test_kept_pending_is_not_due_again():
    run_ = RunState({}, {}, {"act:light.k": Pending("act:light.k", OFF_KITCHEN, T0, "binary_sensor.e", "down", kept=True)})
    assert next_due(run_) is None


def test_keep_on_while_unavailable_does_not_keep():
    p = Pending("act:light.k", OFF_KITCHEN, T0, "binary_sensor.e", "down")
    assert due({p.key: p}, T0, {"binary_sensor.e": unavailable()})[0] == [p]


# --- beyond the brief's list ---

def test_untimed_action_is_a_command_now():
    a = Action("light_on", ("light.a",), brightness=30)
    cmds_, ps = plan(a, T0, "why")
    assert [(c.action, c.why) for c in cmds_] == [(a, "why")] and ps == ()


def test_for_plans_an_off_per_target_and_command_has_no_timing():
    cmds_, ps = plan(Action("light_on", ("light.a", "light.b"), brightness=40, for_s=60,
                            keep_on_while="binary_sensor.e"), T0, "w")
    assert cmds_[0].action == Action("light_on", ("light.a", "light.b"), brightness=40)
    assert [(p.key, p.action, p.keep_on_while, p.why) for p in ps] == [
        ("act:light.a", Action("light_off", ("light.a",)), "binary_sensor.e", "w"),
        ("act:light.b", Action("light_off", ("light.b",)), "binary_sensor.e", "w"),
    ]


def test_turn_on_for_plans_turn_off():
    _, ps = plan(Action("turn_on", ("switch.fan",), for_s=60), T0, "w")
    assert [p.action.kind for p in ps] == ["turn_off"]


def test_after_keeps_the_action_for_its_target_only():
    _, ps = plan(Action("light_on", ("light.a", "light.b"), brightness=10, after_s=5), T0, "w")
    assert [p.action for p in ps] == [Action("light_on", ("light.a",), brightness=10),
                                      Action("light_on", ("light.b",), brightness=10)]


def test_after_and_for_keep_for_on_the_delayed_action():
    _, ps = plan(Action("light_on", ("light.a",), brightness=10, after_s=5, for_s=60), T0, "w")
    assert ps[0].due == T0 + s(5) and ps[0].action.for_s == 60 and ps[0].action.after_s is None


def test_keep_on_while_alone_is_a_pending_due_now():
    _, ps = plan(Action("light_off", ("light.a",), keep_on_while="binary_sensor.e"), T0, "w")
    assert [(p.key, p.due, p.keep_on_while) for p in ps] == [("act:light.a", T0, "binary_sensor.e")]


def test_not_yet_due_is_kept_as_it_is():
    p = Pending("act:light.k", OFF_KITCHEN, T0 + s(10), "binary_sensor.e", "down")
    assert due({p.key: p}, T0, {"binary_sensor.e": off()}) == ([], {p.key: p})


def test_missing_keep_on_while_reading_does_not_keep():
    p = Pending("act:light.k", OFF_KITCHEN, T0, "binary_sensor.e", "down")
    assert due({p.key: p}, T0, {})[0] == [p]
