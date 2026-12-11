"""The program runner: lanes, blocks, branches, timers."""

from dataclasses import replace

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.base import (
    Command,
    Ctx,
    Link,
    Outcome,
    Pending,
    Result,
    Timer,
)
from custom_components.roomwise.engine import EngineInput, RunState, handle, next_due, watched
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Condition, Row, Trigger

from .blocktest import T0, cmds, live, m, memory, off, on, outcomes, run, s, sensor_off, sensor_on, timer, timers


class Echo:
    """Outcome "go" on trigger; outcome "late" on its timer `late`, after settings["late_s"]."""

    kind = "echo"
    outcomes = ("go", "late")

    def __init__(self, light: str | None = None):
        self.light = light

    def watches(self, settings):
        return frozenset(x for x in (settings.get("watch"),) if x)

    def step(self, settings, memory, inp, ctx):
        mem = {**memory, "seen": [*memory.get("seen", []), inp.kind]}
        if inp.kind == "trigger":
            commands = ()
            if self.light:
                commands = (Command(Action("light_on", (self.light,), ctx.house.brightness[ctx.period]),
                                    "Echo", holds=True),)
            return Result(mem, outcomes=(Outcome("go"),), commands=commands,
                          timers=(Timer("late", ctx.now + s(settings.get("late_s", 30))),))
        if inp.kind == "timer" and inp.timer == "late":
            data = {"period": memory["period"]} if "period" in memory else {}
            return Result(mem, outcomes=(Outcome("late", data),))
        if inp.kind == "state" and settings.get("cancel_on_state"):
            return Result(mem, cancel=("late",))
        return Result(mem)

    def live(self, settings, memory, ctx):
        return {"live": f"{len(memory.get('seen', []))} seen", "live_sub": ""}


blocks.register(Echo())
ECHO_BLOCK = Echo(light="light.a")

ECHO = Automation(
    id="a_echo", name="Echo", enabled=True,
    rows=(
        Row("echo.when", "when", triggers=(Trigger("state", entity="binary_sensor.a", to="on"),)),
        Row("echo.if", "if", condition=Condition("period", periods=("evening", "night"))),
        Row("echo", "block", block="echo", settings={"watch": "binary_sensor.b"}, branches={
            "go": (Row("echo.on", "then", action=Action(
                "light_on", ("light.a",), {"day": 70, "evening": 30, "night": 10})),),
            "late": (Row("echo.off", "then", action=Action(
                "light_off", ("light.a",), keep_on_while="binary_sensor.keep")),),
        }),
    ),
)
ECHO_PERIOD = replace(ECHO, rows=(
    *ECHO.rows[:2],
    replace(ECHO.rows[2], branches={
        "late": (Row("echo.late.on", "then", action=Action(
            "light_on", ("light.a",), {"day": 70, "evening": 30, "night": 10})),),
    }),
))
RUN_WITH_EVENING_OUTCOME = RunState(memory={"echo": {"period": "evening"}}, timers={"echo:late": T0}, pending={})


def ctx(period, now=T0):
    return Ctx(now=now, period=period, states={}, house=HouseSettings(), names={})


def off_auto(a):
    return replace(a, enabled=False)


def test_trigger_runs_lane_and_branch():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert [(c.action.kind, c.action.targets, c.action.brightness) for c in eff.commands] == [("light_on", ("light.a",), 10)]


def test_if_row_stops_and_says_why():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("day"))
    assert eff.commands == () and eff.log[-1].chain[-1] == Link("cond no", "Evening or night", "no")


def test_failed_lane_still_feeds_the_block_as_state():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("day"))
    assert eff.run.memory["echo"]["seen"] == ["state"]          # once, as a state input


def test_block_timer_resumes_branch_later():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert eff.run.timers == {"echo:late": T0 + s(30)} and next_due(eff.run) == T0 + s(30)
    eff2 = handle(ECHO, ECHO.rows, eff.run, EngineInput("timer", key="echo:late"), ctx("night", now=T0 + s(30)))
    assert [c.action.kind for c in eff2.commands] == ["light_off"]
    assert eff2.run.timers == {} and next_due(eff2.run) is None


def test_outcome_period_wins_over_ctx_period():
    eff = handle(ECHO_PERIOD, ECHO_PERIOD.rows, RUN_WITH_EVENING_OUTCOME, EngineInput("timer", key="echo:late"), ctx("night"))
    assert eff.commands[0].action.brightness == 30               # evening brightness: the block said "evening"


def test_watched_includes_triggers_block_watches_and_keep_on_while():
    assert watched(ECHO, ECHO.rows) == {"binary_sensor.a", "binary_sensor.b", "binary_sensor.keep"}


def test_memory_keyed_by_row_id_and_survives_round_trip():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert RunState.from_dict(eff.run.to_dict()) == eff.run and "echo" in eff.run.memory


def test_disabled_automation_does_nothing():
    assert handle(off_auto(ECHO), ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night")).commands == ()


def test_harness_cmds_are_triples():
    assert cmds(run(ECHO_BLOCK, [sensor_on(T0)])) == [("light_on", ("light.a",), 10)]


# --- beyond the brief's list: behaviour the brief's lane rules describe ---

def test_watched_only_entity_reaches_the_block_as_state():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.b", old=off(), new=on()), ctx("night"))
    assert eff.commands == () and eff.run.memory["echo"]["seen"] == ["state"]


def test_unrelated_entity_is_ignored():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.z", old=off(), new=on()), ctx("night"))
    assert eff.commands == () and eff.run.memory == {}


def test_trigger_to_must_match():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("state", entity="binary_sensor.a", old=on(), new=off()), ctx("night"))
    assert eff.commands == () and eff.run.memory == {}


def test_handle_does_not_change_the_run_it_was_given():
    before = RunState.empty()
    handle(ECHO, ECHO.rows, before, EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert before == RunState.empty()


def test_unknown_timer_key_is_ignored():
    eff = handle(ECHO, ECHO.rows, RunState.empty(), EngineInput("timer", key="echo:late"), ctx("night"))
    assert eff.commands == () and eff.run == RunState.empty()


def test_new_action_on_target_replaces_its_pending_one():
    from custom_components.roomwise.blocks.base import Pending
    pending = Pending("act:light.a", Action("light_off", ("light.a",)), T0 + s(60), None, "Nobody")
    start = RunState(memory={}, timers={}, pending={"act:light.a": pending})
    eff = handle(ECHO, ECHO.rows, start, EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert eff.run.pending == {}


def test_pending_round_trips():
    from custom_components.roomwise.blocks.base import Pending
    pending = Pending("act:light.a", Action("light_off", ("light.a",), after_s=30), T0 + s(60), "binary_sensor.keep", "Nobody", kept=True)
    state = RunState(memory={"x": {"n": [1]}}, timers={"x:on": T0}, pending={"act:light.a": pending})
    assert RunState.from_dict(state.to_dict()) == state
    assert next_due(state) == T0                                  # kept pendings are not due


def test_harness_timers_outcomes_memory_live():
    r = run(ECHO_BLOCK, [sensor_on(T0)])
    assert timers(r) == {"late": T0 + s(30)} and outcomes(r) == ["go"]
    r = run(ECHO_BLOCK, [sensor_on(T0), timer("late", T0 + s(30))])
    assert timers(r) == {} and outcomes(r) == ["go", "late"] and memory(r)["seen"] == ["trigger", "timer"]
    assert live(r)["live"] == "2 seen"


def test_harness_block_mode_skips_a_cancelled_timer():
    r = run(ECHO_BLOCK, [sensor_on(T0), sensor_off(T0 + s(5)), timer("late", T0 + s(30))],
            settings={"cancel_on_state": True})
    assert memory(r)["seen"] == ["trigger", "state"] and outcomes(r) == ["go"] and timers(r) == {}


def test_harness_block_mode_skips_a_timer_never_armed():
    r = run(ECHO_BLOCK, [timer("late", T0)])
    assert memory(r) == {} and outcomes(r) == []


# --- Timed actions (Task 6) ---

KEEP = "binary_sensor.entryway_motion_sensor_presence"
TIMED = Automation(
    id="a_timed", name="Timed", enabled=True,
    rows=(
        Row("timed.when", "when", triggers=(Trigger("state", entity="binary_sensor.a", to="on"),)),
        Row("timed.then", "then", action=Action(
            "light_on", ("light.kitchen_led",), {"day": 70, "evening": 60, "night": 40}, for_s=180,
            keep_on_while=KEEP)),
    ),
)
RUN_WITH_PENDING_OFF_KITCHEN = RunState({}, {}, {"act:light.kitchen_led": Pending(
    "act:light.kitchen_led", Action("light_off", ("light.kitchen_led",)), T0 + s(20), None, "earlier")})
ECHO_TIMED = replace(ECHO, rows=(
    *ECHO.rows[:2],
    replace(ECHO.rows[2], branches={
        "go": (Row("echo.on", "then", action=Action("light_on", ("light.a",), 10, for_s=60)),),
    }),
))
DELAYED = replace(TIMED, rows=(
    TIMED.rows[0],
    Row("timed.then", "then", action=Action("light_on", ("light.kitchen_led",), 40, after_s=5, for_s=60)),
))


def ctx_s(period, now=T0, states=None):
    return Ctx(now=now, period=period, states=dict(states or {}), house=HouseSettings(), names={})


def a_on():
    return EngineInput("state", entity="binary_sensor.a", old=off(), new=on())


def test_new_action_on_same_target_replaces_pending():
    eff = handle(TIMED, TIMED.rows, RUN_WITH_PENDING_OFF_KITCHEN, EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert eff.run.pending["act:light.kitchen_led"].due == T0 + m(3)


def test_lane_then_for_turns_on_now_with_period_brightness():
    eff = handle(TIMED, TIMED.rows, RunState.empty(), a_on(), ctx("night"))
    assert [(c.action.kind, c.action.brightness, c.action.for_s) for c in eff.commands] == [("light_on", 40, None)]
    assert next_due(eff.run) == T0 + m(3)


def test_branch_then_goes_through_plan_too():
    eff = handle(ECHO_TIMED, ECHO_TIMED.rows, RunState.empty(), a_on(), ctx("night"))
    assert eff.run.pending["act:light.a"].due == T0 + s(60)


def test_act_timer_fires_the_off_with_holds():
    eff = handle(TIMED, TIMED.rows, RunState.empty(), a_on(), ctx("night"))
    eff2 = handle(TIMED, TIMED.rows, eff.run, EngineInput("timer", key="act:light.kitchen_led"), ctx("night", now=T0 + m(3)))
    assert [(c.action.kind, c.action.targets, c.holds) for c in eff2.commands] == [("light_off", ("light.kitchen_led",), True)]
    assert eff2.run.pending == {}


def test_act_timer_kept_while_someone_is_seen_then_off_when_clear():
    eff = handle(TIMED, TIMED.rows, RunState.empty(), a_on(), ctx("night"))
    eff2 = handle(TIMED, TIMED.rows, eff.run, EngineInput("timer", key="act:light.kitchen_led"),
                  ctx_s("night", T0 + m(4), {KEEP: on()}))
    assert eff2.commands == () and eff2.run.pending["act:light.kitchen_led"].kept is True
    assert next_due(eff2.run) is None
    eff3 = handle(TIMED, TIMED.rows, eff2.run, EngineInput("state", entity=KEEP, old=on(), new=off()),
                  ctx_s("night", T0 + m(5), {KEEP: off()}))
    assert [c.action.kind for c in eff3.commands] == ["light_off"] and eff3.run.pending == {}


def test_kept_pending_stays_while_sensor_still_on():
    kept = RunState({}, {}, {"act:light.k": Pending("act:light.k", Action("light_off", ("light.k",)), T0, KEEP, "down", kept=True)})
    eff = handle(TIMED, TIMED.rows, kept, EngineInput("state", entity=KEEP, old=off(), new=on()), ctx_s("night", T0, {KEEP: on()}))
    assert eff.commands == () and eff.run.pending == kept.pending


def test_kept_pending_is_rechecked_at_start():
    kept = RunState({}, {}, {"act:light.k": Pending("act:light.k", Action("light_off", ("light.k",)), T0, KEEP, "down", kept=True)})
    eff = handle(TIMED, TIMED.rows, kept, EngineInput("start"), ctx_s("night", T0, {KEEP: off()}))
    assert [c.action.targets for c in eff.commands] == [("light.k",)] and eff.run.pending == {}


def test_after_then_for_compose():
    eff = handle(DELAYED, DELAYED.rows, RunState.empty(), a_on(), ctx("night"))
    assert eff.commands == () and next_due(eff.run) == T0 + s(5)
    eff2 = handle(DELAYED, DELAYED.rows, eff.run, EngineInput("timer", key="act:light.kitchen_led"), ctx("night", now=T0 + s(5)))
    assert [(c.action.kind, c.action.brightness) for c in eff2.commands] == [("light_on", 40)]
    assert eff2.run.pending["act:light.kitchen_led"].due == T0 + s(65)


def test_keep_on_while_alone_acts_now_when_nobody_is_seen():
    eff = handle(ECHO, ECHO.rows, RUN_WITH_EVENING_OUTCOME, EngineInput("timer", key="echo:late"), ctx_s("night", T0, {"binary_sensor.keep": on()}))
    assert eff.commands == () and eff.run.pending["act:light.a"].kept is True


def test_harness_runs_an_automation_through_the_engine():
    r = run(ECHO, [sensor_on(T0, "binary_sensor.a"), timer("late", T0 + s(30))])
    assert cmds(r) == [("light_on", ("light.a",), 10), ("light_off", ("light.a",), None)]
    assert outcomes(r) == ["go", "late"] and timers(r) == {}


# --- Staircase needs (Task 16) ---

ECHO_HOLDS = replace(ECHO, rows=(
    replace(ECHO.rows[0]),
    Row("echo.then", "then", action=Action("light_on", ("light.b",), 10), settings={"holds": True}),
    replace(ECHO.rows[2], branches={
        "go": (Row("echo.on", "then", action=Action("light_on", ("light.a",), 10), settings={"holds": True}),
               Row("echo.plain", "then", action=Action("light_on", ("light.c",), 10))),
        "late": (Row("echo.off", "then", action=Action("light_off", ("light.a",), after_s=20)),),
    }),
))


def test_a_row_marked_holds_gives_holding_commands():
    eff = handle(ECHO_HOLDS, ECHO_HOLDS.rows, RunState.empty(), a_on(), ctx("night"))
    assert [(c.action.targets, c.holds) for c in eff.commands] == [
        (("light.b",), True), (("light.a",), True), (("light.c",), False)]


def test_timed_actions_from_a_timer_count_from_when_it_was_due():
    run_ = RunState(memory={}, timers={"echo:late": T0}, pending={})
    eff = handle(ECHO_HOLDS, ECHO_HOLDS.rows, run_, EngineInput("timer", key="echo:late"), ctx("night", now=T0 + s(19)))
    assert eff.run.pending["act:light.a"].due == T0 + s(20)
    late = handle(ECHO_HOLDS, ECHO_HOLDS.rows, run_, EngineInput("timer", key="echo:late", late=True),
                  ctx("night", now=T0 + m(10)))
    assert [c.action.kind for c in late.commands] == ["light_off"] and late.run.pending == {}


class Gate(Echo):
    """Echo that refuses (via `admits`) any trigger while settings["shut"] is set."""

    kind = "gate"

    def admits(self, settings, memory, inp, ctx):
        return not settings.get("shut")


blocks.register(Gate())
GATED = Automation(
    id="a_gate", name="Gate", enabled=True,
    rows=(
        Row("gate.when", "when", triggers=(Trigger("state", entity="binary_sensor.a", to="on"),)),
        Row("gate.then", "then", action=Action("light_on", ("light.b",), 10)),
        Row("gate", "block", block="gate", settings={"shut": True}),
    ),
)


def test_a_block_that_does_not_admit_the_trigger_keeps_the_lanes_then_rows_from_acting():
    eff = handle(GATED, GATED.rows, RunState.empty(), a_on(), ctx("night"))
    assert eff.commands == () and eff.log == ()                  # the block says why itself
    assert eff.run.memory["gate"]["seen"] == ["trigger"]          # and still sees the trigger
    open_ = replace(GATED, rows=(*GATED.rows[:2], replace(GATED.rows[2], settings={})))
    assert [c.action.targets for c in handle(open_, open_.rows, RunState.empty(), a_on(), ctx("night")).commands] == [("light.b",)]
