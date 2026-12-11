"""Gentle move: the curtains open or close in a few short moves along a curve.

Parity with gentle_cover 0.5.2's move: the whole plan is made before the first command and never
revised; curtains sharing a step get it in one command; a person commanding one of the curtains,
or a curtain settling well off the path it was sent along (after a grace), stops the move. Normal-
variant curtains move at once; by tilt (when the room allows it) they too move gently. New here:
the move survives a restart from where the curve is now. Made-up ids throughout.
"""

from custom_components.roomwise import blocks
from custom_components.roomwise.blocks.base import Input, Reading
from custom_components.roomwise.gentle.block import (
    COMMANDED,
    GENTLE_MOVE,
    SETTLE_GRACE_S,
    SETTLE_TOLERANCE,
    asked,
    follow,
)
from custom_components.roomwise.gentle.room_moves import RoomMoves
from custom_components.roomwise.model import Action

from .blocktest import (
    Feed,
    T0,
    configured,
    cmds,
    live,
    log,
    m,
    memory,
    outcomes,
    run,
    s,
    start,
    timer,
    timers,
)

LEFT = "cover.living_room_curtains_left"
RIGHT = "cover.living_room_curtains_right"
SETTINGS = {"covers": [{"entity": LEFT, "variant": "gentle"}, {"entity": RIGHT, "variant": "gentle"}]}
GM = configured(GENTLE_MOVE, SETTINGS)
ALL = (LEFT, RIGHT, "cover.left", "cover.right")


def curtain(pos, t=None, state=None) -> Reading:
    return Reading(state or ("closed" if pos == 0 else "open"), {"current_position": pos}, changed=t, reported=t)


def gentle_asked(to, t, from_pos=None, tilt=False, **positions) -> Feed:
    """Asked to open/close/go to a position gently; every curtain stands at `from_pos` (or its own)."""
    states = {e: curtain(from_pos, t) for e in ALL} if from_pos is not None else {}
    states.update({e: curtain(p, t) for e, p in positions.get("at", {}).items()})
    data = {"to": to, **({"tilt": True} if tilt else {})}
    return Feed(t, Input("trigger", data=data), states)


def other_command(t, entity=LEFT, service="stop_cover") -> Feed:
    """Someone else (the HA interface, HomeKit, another automation) commanded a curtain."""
    return Feed(t, Input("state", entity=entity, by_hand=True, data={COMMANDED: service}))


def reports(entity, pos, t, state=None) -> Feed:
    return Feed(t, Input("state", entity=entity, new=curtain(pos, t, state)))


def with_covers(gm, pairs, **more):
    return configured(GENTLE_MOVE, {**SETTINGS, **more, "covers": [{"entity": e, "variant": v} for e, v in pairs]})


def test_registered_with_its_outcomes():
    assert blocks.REGISTRY["gentle_move"] is GENTLE_MOVE
    assert GENTLE_MOVE.outcomes == ("open", "close", "done", "stepped_aside")
    assert GM.watches({}) == frozenset({LEFT, RIGHT})


def test_block_steps_on_its_timers():
    r = run(GM, [gentle_asked("open", T0, from_pos=0)])
    assert cmds(r) == [("set_cover_position", (LEFT, RIGHT), {"position": 6})]
    assert timers(r)["next"] == T0 + s(450)


def test_each_step_comes_on_its_timer_and_the_last_is_done():
    r = run(GM, [gentle_asked("open", T0, from_pos=0), timer("next", T0 + s(450))])
    assert cmds(r)[-1] == ("set_cover_position", (LEFT, RIGHT), {"position": 14})
    assert timers(r)["next"] == T0 + s(600)
    feeds = [gentle_asked("open", T0, from_pos=0)] + [timer("next", T0 + s(x)) for x in (450, 600, 750, 900, 1050, 1200)]
    r = run(GM, feeds)
    assert [c[2]["position"] for c in cmds(r)] == [6, 14, 25, 39, 56, 77, 100]
    assert outcomes(r) == ["open", "done"] and timers(r) == {} and memory(r) == {}


def test_memory_holds_the_plan():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    assert [x[:2] for x in mem["plan"]] == [[0.0, 6], [450.0, 14], [600.0, 25], [750.0, 39],
                                            [900.0, 56], [1050.0, 77], [1200.0, 100]]
    assert (mem["started"], mem["target"], mem["sent"]) == (T0.isoformat(), 100, 1)


def test_closing_uses_the_close_curve_and_duration():
    r = run(GM, [gentle_asked("close", T0, from_pos=100)])
    assert cmds(r) == [("set_cover_position", (LEFT, RIGHT), {"position": 75})]
    assert timers(r)["next"] == T0 + s(300)


def test_a_position_in_the_rooms_scale():
    r = run(GM, [Feed(T0, asked(Action("gentle", (LEFT, RIGHT), params={"to": 30})),
                      {e: curtain(100, T0) for e in ALL})],
            settings={"scale": "closed_is_100"})
    assert memory(r)["target"] == 70


def test_the_gentle_action_moves_only_its_curtains():
    r = run(GM, [Feed(T0, asked(Action("gentle", (RIGHT,), params={"to": "open"})), {e: curtain(0, T0) for e in ALL})])
    assert cmds(r) == [("set_cover_position", (RIGHT,), {"position": 6})]


def test_normal_variant_moves_at_once():
    r = run(with_covers(GM, [("cover.left", "gentle"), ("cover.right", "normal")]), [gentle_asked("open", T0, from_pos=0)])
    assert ("set_cover_position", ("cover.right",), {"position": 100}) in cmds(r)
    assert ("set_cover_position", ("cover.left",), {"position": 6}) in cmds(r)


def test_only_normal_curtains_is_done_at_once():
    r = run(with_covers(GM, [("cover.left", "normal")]), [gentle_asked("open", T0, from_pos=0)])
    assert cmds(r) == [("set_cover_position", ("cover.left",), {"position": 100})]
    assert outcomes(r) == ["open", "done"] and timers(r) == {}


def test_by_tilt_normal_curtains_move_gently_too():
    gm = with_covers(GM, [("cover.left", "gentle"), ("cover.right", "normal")])
    r = run(gm, [gentle_asked(100, T0, from_pos=0, tilt=True)])
    assert cmds(r) == [("set_cover_position", ("cover.left", "cover.right"), {"position": 6})]


def test_tilt_does_nothing_when_the_room_does_not_allow_it():
    r = run(GM, [gentle_asked(100, T0, from_pos=0, tilt=True)], settings={"tilt_gentle": False})
    assert cmds(r) == [] and timers(r) == {} and memory(r) == {}


def test_curtains_at_different_places_each_get_their_own_plan():
    r = run(GM, [gentle_asked("open", T0, at={LEFT: 0, RIGHT: 60})])
    assert cmds(r) == [("set_cover_position", (LEFT,), {"position": 6}),
                       ("set_cover_position", (RIGHT,), {"position": 80})]
    assert timers(r)["next"] == T0 + s(269)


def test_a_curtain_that_cannot_say_where_it_is_is_left_out():
    r = run(GM, [gentle_asked("open", T0, at={LEFT: 0}), ])
    assert cmds(r) == [("set_cover_position", (LEFT,), {"position": 6})]
    r = run(GM, [gentle_asked("open", T0)])
    assert cmds(r) == [] and outcomes(r) == ["open", "done"]


def test_someone_else_moves_it_steps_aside():
    r = run(GM, [gentle_asked("open", T0, from_pos=0), other_command(T0 + m(3))])
    assert outcomes(r) == ["open", "stepped_aside"] and timers(r) == {}
    assert memory(r) == {}
    assert any(line.key and "stopped" in line.what for line in log(r))


def test_a_command_to_another_curtain_is_ignored():
    r = run(GM, [gentle_asked("open", T0, from_pos=0), other_command(T0 + m(3), entity="cover.office")])
    assert outcomes(r) == ["open"] and "next" in timers(r)


def test_settling_off_its_path_after_the_grace_steps_aside():
    assert (SETTLE_TOLERANCE, SETTLE_GRACE_S) == (10, 30)
    sent = [gentle_asked("open", T0, from_pos=0)]
    # Within the grace, a far report is still the controller catching up.
    assert outcomes(run(GM, sent + [reports(LEFT, 40, T0 + s(20))])) == ["open"]
    # Late report of where it was, on the way, arrived, a little past: ours.
    for pos in (0, 3, 6, 16):
        assert outcomes(run(GM, sent + [reports(LEFT, pos, T0 + s(60))])) == ["open"], pos
    # Moving still: not judged.
    assert outcomes(run(GM, sent + [reports(LEFT, 40, T0 + s(60), state="opening")])) == ["open"]
    r = run(GM, sent + [reports(LEFT, 40, T0 + s(60))])
    assert outcomes(r) == ["open", "stepped_aside"] and timers(r) == {}


def test_a_new_ask_replaces_the_running_move():
    r = run(GM, [gentle_asked("open", T0, from_pos=0), gentle_asked("close", T0 + m(1), from_pos=6)])
    # The open move is replaced, not stepped aside; 6 → 0 is one short step, done at once.
    assert outcomes(r) == ["open", "close", "done"]
    assert cmds(r)[-1] == ("set_cover_position", (LEFT, RIGHT), {"position": 0})


def test_resumes_after_restart_where_the_curve_is():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    r = run(GM, [start(T0 + s(700))], memory=mem)
    assert cmds(r)[0][2] == {"position": 25}
    assert len(cmds(r)) == 1 and timers(r)["next"] == T0 + s(750)


def test_a_late_timer_and_the_start_after_it_send_once():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    r = run(GM, [timer("next", T0 + s(700), late=True), start(T0 + s(700))], memory=mem)
    assert cmds(r) == [("set_cover_position", (LEFT, RIGHT), {"position": 25})]


def test_back_after_the_move_would_have_ended_drops_it():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    # A 20 min open, every 150 s: back later than 22:30 after the start drops it.
    for feeds in ([start(T0 + m(40))], [timer("next", T0 + m(40), late=True), start(T0 + m(40))]):
        r = run(GM, feeds, memory=mem)
        assert cmds(r) == [] and outcomes(r) == [] and timers(r) == {} and memory(r) == {}
        assert [(x.what, x.why, x.key) for x in log(r)] == \
            [("Gentle move dropped", "Home Assistant was down past its end", True)]


def test_back_within_the_move_resumes_even_past_its_last_step():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    r = run(GM, [start(T0 + s(1200 + 120))], memory=mem)
    assert cmds(r) == [("set_cover_position", (LEFT, RIGHT), {"position": 100})]
    assert outcomes(r) == ["done"]


def test_an_unreadable_start_time_is_dropped_and_said():
    mem = {**memory(run(GM, [gentle_asked("open", T0, from_pos=0)])), "started": "not a time"}
    r = run(GM, [timer("next", T0 + s(450), late=True)], memory=mem)
    assert cmds(r) == [] and memory(r) == {} and [x.what for x in log(r)] == ["Gentle move dropped"]


def test_a_close_with_only_normal_curtains_is_a_close():
    r = run(with_covers(GM, [("cover.left", "normal")]), [gentle_asked("close", T0, from_pos=100)])
    assert [(x.what, x.why) for x in log(r)] == [("Closing", "Asked to close")]
    assert [c.why for c in r.commands] == ["Closing"]
    r = run(with_covers(GM, [("cover.left", "normal")]), [gentle_asked("close", T0)])  # no position known
    assert [x.what for x in log(r)] == ["Closing"]
    r = run(with_covers(GM, [("cover.left", "normal")]), [gentle_asked(0, T0)])
    assert [x.what for x in log(r)] == ["Closing"]


def test_switched_off_mid_move_forgets_it():
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    res = GENTLE_MOVE.stop(SETTINGS, mem, run(GM, [start(T0 + m(1))], memory=mem).ctx)
    assert dict(res.memory) == {} and res.cancel == ("next",) and res.commands == ()


def test_live():
    assert live(run(GM, [gentle_asked("open", T0, from_pos=0)], now=T0 + m(5)))["live"] == "Opening gently · 6 % · until 01:20"


def test_live_when_still():
    view = live(run(GM, [], now=T0))
    assert view["live"] == "Not moving"
    assert view["live_sub"] == "Opens over 20 min, slow start · closes over 10 min, even"


def test_follow_claims_a_new_move_and_releases_an_ended_one():
    rm, stopped = RoomMoves(), []
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    follow(rm, "a", {}, mem, lambda: stopped.append("a"))
    follow(rm, "b", {}, mem, lambda: stopped.append("b"))
    assert stopped == ["a"]
    follow(rm, "b", mem, {}, lambda: stopped.append("b"))  # b's move ended: released
    follow(rm, "c", {}, mem, lambda: stopped.append("c"))
    assert stopped == ["a"]
    follow(rm, "c", mem, mem, lambda: stopped.append("c"))  # same move going on: no new claim
    assert stopped == ["a"]


def test_in_an_automation_a_command_from_elsewhere_reaches_the_move():
    from custom_components.roomwise.model import Automation, Row, Trigger
    a = Automation("gc1", "Gentle curtains", "living_room", enabled=True, rows=(
        Row("gentle.when", "when", triggers=(Trigger("cover_asked"),)),
        Row("gentle.move", "block", block="gentle_move", settings=SETTINGS),
    ))
    mem = memory(run(GM, [gentle_asked("open", T0, from_pos=0)]))
    r = run(a, [other_command(T0 + m(3))], memory={"gentle.move": mem})
    assert outcomes(r) == ["stepped_aside"] and timers(r) == {} and memory(r)["gentle.move"] == {}
