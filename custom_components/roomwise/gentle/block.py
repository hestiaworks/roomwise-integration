"""Gentle move: open or close curtains in a few short moves along a curve. Pure module.

The move of gentle_cover 0.5.2 as a block. Asked (a `trigger` whose data says `to`: "open",
"close" or a position), it plans every gentle curtain from where it is now — the whole plan made
before the first command and never revised — and sends each step on its timer `next`; curtains
sharing a step get it in one command, so they stay together. Normal-variant curtains go to the
target at once; asked by tilt (`tilt`: true, when `tilt_gentle` allows it) they move gently too.
A new ask replaces the move. When a move starts the outcome is its direction (`open` or `close`,
the branch the recipe draws); when the last step is sent it is `done`.

It is asked through a `cover_asked` trigger (`matches`): the gentle cover entity and the `gentle`
action send data with `to`, or `stop` (the move ends where it is; nothing more is sent).

It steps aside (outcome `stepped_aside`) when someone else commands one of its moving curtains —
a `state` input carrying `data[COMMANDED]`, which the HA half (`mover.py`) sends for every cover
command not sent by this automation — or when a curtain settles more than `SETTLE_TOLERANCE` off
the path it was sent along, `SETTLE_GRACE_S` or more after the step. A newer gentle move of the
same curtains elsewhere stops this one the same way, through `RoomMoves` (`follow`).

A move survives a restart: at `start` (and on a late timer) the latest step that came due is sent
and the earlier ones are skipped, so the curtains go where the curve is now. Back only after the
move would have ended (plus one `every_s`), the move is dropped: nothing is sent, no outcome.

Settings: `{covers: [{entity, variant: "gentle"|"normal"}], open_min, open_curve, close_min,
close_curve, every_s, min_step, tilt_gentle, scale}` (a curve is a preset name or its points).
Asking: data `{to, tilt?, covers?: [entity ids] (only these), room_scale?: a position in the
room's scale}`; positions are otherwise 100 = open. `{stop: why}` ends a move — as an ask, or on a
`state` input for one of its curtains (the HA half: a step failed, a newer move took the curtain).
Memory while moving: `{"plan": [[t, pos, [entities]]], "started": iso, "target": int,
"direction": "open"|"close", "sent": int (steps sent), "at": {entity: [sent pos, pos before,
iso]}}`; `{}` when still.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping
from datetime import datetime, timedelta
from typing import Any

from ..blocks import register
from ..blocks.base import Command, Ctx, Input, Link, LogLine, Outcome, Reading, Result, Timer
from ..blocks.pause import hhmm, name_of
from ..model import Action, Trigger
from .curve import CLOSE, OPEN, PRESETS, Curve
from .options import SCALE_OPEN_IS_100, from_room_scale, to_room_scale
from .planner import off_course, plan
from .room_moves import RoomMoves

# How far from the position we sent a curtain may settle before we decide a person moved it, and
# how long after our command before we start judging: the controller reports its position late.
SETTLE_TOLERANCE = 10
SETTLE_GRACE_S = 30.0

COMMANDED = "commanded"  # an input's data key: the cover service someone else called
STOP = "stop"  # an input's data key: the move is to end here, and why ("Asked to stop")
ASK_KEYS = ("to", STOP)  # what makes an input an ask (the `cover_asked` trigger)
NEXT = "next"
SET_POSITION = "set_cover_position"
GENTLE, NORMAL = "gentle", "normal"
_MOVING = ("opening", "closing")

DEFAULTS: Mapping[str, Any] = {
    "covers": (),
    "open_min": 20,
    "open_curve": "slow_start",
    "close_min": 10,
    "close_curve": "even",
    "every_s": 150,
    "min_step": 5,
    "tilt_gentle": True,
    "scale": SCALE_OPEN_IS_100,
}


def _get(settings: Mapping, key: str) -> Any:
    v = settings.get(key)
    return DEFAULTS[key] if v is None else v


def covers_of(settings: Mapping) -> list[str]:
    """The curtains a Gentle move drives, in the settings' order."""
    return [e for e, _ in _covers(settings)]


def _covers(settings: Mapping) -> list[tuple[str, str]]:
    """(entity, variant) in the settings' order."""
    out = []
    for c in _get(settings, "covers"):
        if isinstance(c, Mapping) and c.get("entity"):
            out.append((str(c["entity"]), NORMAL if c.get("variant") == NORMAL else GENTLE))
        elif isinstance(c, str):
            out.append((c, GENTLE))
    return out


def _curve(settings: Mapping, direction: str) -> Curve:
    value = _get(settings, f"{direction}_curve")
    points = PRESETS[direction].get(value) if isinstance(value, str) else value
    try:
        return Curve(points, direction)
    except ValueError:  # a curve the page let through but can't be drawn: the default one
        return Curve(PRESETS[direction][DEFAULTS[f"{direction}_curve"]], direction)


def _curve_words(settings: Mapping, direction: str) -> str:
    value = _get(settings, f"{direction}_curve")
    return value.replace("_", " ") if isinstance(value, str) else "own curve"


def position(r: Reading | None) -> float | None:
    """A curtain's reported position (100 = open), or None when it has none."""
    if r is None:
        return None
    p = r.attrs.get("current_position")
    return float(p) if isinstance(p, (int, float)) and not isinstance(p, bool) else None


def _target(data: Mapping, scale: str) -> int | None:
    to = data.get("to")
    if to == "open":
        return 100
    if to == "close":
        return 0
    if isinstance(to, bool) or not isinstance(to, (int, float)):
        return None
    pct = min(100.0, max(0.0, float(to)))
    return round(from_room_scale(pct, scale) if data.get("room_scale") else pct)


def _when(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _shown(x: float) -> str:
    return f"{x:g}"


def asked(action: Action) -> Input:
    """A `gentle` action (`params {"to": "open"|"close"|pct}`, pct in the room's scale) as the
    ask a Gentle move takes: only the action's curtains move."""
    data: dict[str, Any] = {"to": action.params.get("to"), "room_scale": True}
    if action.targets:
        data["covers"] = list(action.targets)
    return Input("trigger", data=data)


def moving(memory: Mapping) -> bool:
    return bool(memory.get("plan"))


def follow(moves: RoomMoves, owner: Hashable, before: Mapping, after: Mapping,
           cancel: Callable[[], None]) -> None:
    """Keep `RoomMoves` in step with one block's memory across a run: a move that began claims
    its curtains (stopping any older move of them, through its `cancel`); one that ended lets go."""
    if not moving(after):
        if moving(before):
            moves.release(owner)
        return
    if moving(before) and before.get("started") == after.get("started") and before.get("plan") == after.get("plan"):
        return
    covers = {e for step in after["plan"] for e in step[2]}
    moves.claim(owner, covers, cancel)


class GentleMove:
    kind = "gentle_move"
    outcomes: tuple[str, ...] = ("open", "close", "done", "stepped_aside")

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset(e for e, _ in _covers(settings))

    def matches(self, settings: Mapping, memory: Mapping, trigger: Trigger, inp: Input, ctx: Ctx) -> bool:
        """A `cover_asked` trigger fires on an ask (the gentle cover entity, or a `gentle` action):
        an input carrying `to` or `stop`."""
        return trigger.kind == "cover_asked" and any(k in inp.data for k in ASK_KEYS)

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = dict(memory)
        if inp.kind == "trigger" and inp.data.get(STOP):
            return self._aside(mem, ctx, str(inp.data[STOP])) if moving(mem) else Result(mem)
        if inp.kind == "trigger" and "to" in inp.data:
            return self._ask(settings, mem, inp.data, ctx)
        if not moving(mem):
            return Result(mem)
        if (inp.kind == "timer" and inp.timer == NEXT) or inp.kind == "start":
            if (inp.kind == "start" or inp.late) and _stale(settings, mem, ctx):
                return _dropped(ctx, "Home Assistant was down past its end")
            return self._advance(mem, ctx)
        if inp.kind == "state" and inp.entity in _moving_covers(mem):
            if inp.data.get(STOP):  # the HA half: a step failed, or a newer move took the curtain
                return self._aside(mem, ctx, str(inp.data[STOP]))
            if inp.data.get(COMMANDED):
                return self._aside(mem, ctx, f"{name_of(ctx, inp.entity)} was moved by someone else")
            return self._settled(mem, inp.entity, inp.new, ctx)
        return Result(mem)

    def stop(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Switched off: a move in flight ends here (the curtains stay where the last step put them)."""
        return Result({}, cancel=(NEXT,))

    # --- asking ---------------------------------------------------------------------

    def _ask(self, settings: Mapping, mem: dict, data: Mapping, ctx: Ctx) -> Result:
        tilt = bool(data.get("tilt"))
        if tilt and not _get(settings, "tilt_gentle"):
            return Result(mem)
        target = _target(data, str(_get(settings, "scale")))
        if target is None:
            return Result(mem)
        only = data.get("covers")
        covers = [(e, v) for e, v in _covers(settings) if only is None or e in only]
        gentle = [e for e, v in covers if v == GENTLE or tilt]
        normal = [e for e, v in covers if not (v == GENTLE or tilt)]
        known = {e: p for e in gentle if (p := position(ctx.states.get(e))) is not None}
        if not known:  # no gentle curtain says where it is: judge by the normal ones
            known_all = {e: p for e in normal if (p := position(ctx.states.get(e))) is not None}
        else:
            known_all = known
        current = sum(known_all.values()) / len(known_all) if known_all else None
        if current is None:
            direction = CLOSE if target == 0 else OPEN
        else:
            direction = OPEN if target >= current else CLOSE
        curve = _curve(settings, direction)
        duration_s = float(_get(settings, f"{direction}_min")) * 60
        timeline: dict[float, dict[int, list[str]]] = {}
        for e, start in known.items():
            for at, pos in plan(start, target, curve, duration_s, float(_get(settings, "min_step")),
                                float(_get(settings, "every_s"))).steps:
                timeline.setdefault(at, {}).setdefault(pos, []).append(e)
        commands = []
        if normal:
            commands.append(Command(Action(SET_POSITION, tuple(normal), params={"position": target}),
                                    "Opening" if direction == OPEN else "Closing"))
        verb = "Opening" if direction == OPEN else "Closing"
        what = f"{verb} gently" if timeline else verb
        scale = str(_get(settings, "scale"))
        why = f"Asked to {data.get('to')}" if isinstance(data.get("to"), str) else \
            f"Asked to go to {_shown(to_room_scale(target, scale))} %"
        line = LogLine(ctx.now, what, why, f"{what}: {why[:1].lower() + why[1:]}.",
                       (Link("blk", "Gentle move", direction),), key=True)
        new = {
            "plan": [[at, pos, ents] for at, groups in sorted(timeline.items()) for pos, ents in groups.items()],
            "started": ctx.now.isoformat(), "target": target, "direction": direction, "sent": 0, "at": {},
        }
        asked_out = Outcome(direction)  # the move starts: its direction's branch runs
        if not timeline:
            return Result({}, outcomes=(asked_out, Outcome("done")), commands=tuple(commands), cancel=(NEXT,),
                          log=(line,))
        res = self._advance(new, ctx)
        return Result(res.memory, (asked_out, *res.outcomes), tuple(commands) + res.commands, res.timers,
                      () if res.timers else (NEXT,), (line, *res.log))

    # --- stepping -------------------------------------------------------------------

    def _advance(self, mem: dict, ctx: Ctx) -> Result:
        """Send the latest step each curtain has come due for (earlier ones are skipped: after a
        restart within the move's time the curtains go where the curve is now), then wait for the next."""
        started = _when(mem.get("started"))
        steps = mem["plan"]
        if started is None:
            return _dropped(ctx, "its start time could not be read")
        sent = int(mem.get("sent", 0))
        due = sent
        while due < len(steps) and started + timedelta(seconds=steps[due][0]) <= ctx.now:
            due += 1
        latest: dict[str, int] = {}
        for _, pos, ents in steps[sent:due]:
            for e in ents:
                latest[e] = pos
        groups: dict[int, list[str]] = {}
        for e, pos in latest.items():
            groups.setdefault(pos, []).append(e)
        why = "Opening gently" if mem.get("direction") == OPEN else "Closing gently"
        commands = tuple(Command(Action(SET_POSITION, tuple(ents), params={"position": pos}), why)
                         for pos, ents in groups.items())
        at = dict(mem.get("at") or {})
        for e, pos in latest.items():
            at[e] = [pos, position(ctx.states.get(e)), ctx.now.isoformat()]
        mem = {**mem, "sent": due, "at": at}
        if due >= len(steps):
            done = LogLine(ctx.now, "Gentle move done", f"At {mem.get('target')} %",
                           f"Gentle move done: the curtains are at {mem.get('target')} %.",
                           (Link("blk", "Gentle move", "done"),), key=False)
            return Result({}, outcomes=(Outcome("done"),), commands=commands, cancel=(NEXT,), log=(done,))
        return Result(mem, commands=commands, timers=(Timer(NEXT, started + timedelta(seconds=steps[due][0])),))

    def _settled(self, mem: dict, entity: str, new: Reading | None, ctx: Ctx) -> Result:
        sent = (mem.get("at") or {}).get(entity)
        reported = position(new)
        if sent is None or new is None or reported is None or str(new.state) in _MOVING:
            return Result(mem)
        sent_pos, origin, when = sent
        sent_at = _when(when)
        if sent_at is None or (ctx.now - sent_at).total_seconds() < SETTLE_GRACE_S:
            return Result(mem)
        # These curtains report late and rarely say "opening", so a report is only a person's
        # doing when it is off the path we sent it along.
        if not off_course(origin, sent_pos, reported, SETTLE_TOLERANCE):
            return Result(mem)
        return self._aside(mem, ctx, f"{name_of(ctx, entity)} settled at {_shown(reported)} %, sent {sent_pos} %")

    def _aside(self, mem: dict, ctx: Ctx, why: str) -> Result:
        line = LogLine(ctx.now, "Gentle move stopped", why, f"Gentle move stopped: {why[:1].lower() + why[1:]}.",
                       (Link("blk", "Gentle move", "stepped aside"),), key=True)
        return Result({}, outcomes=(Outcome("stepped_aside"),), cancel=(NEXT,), log=(line,))

    # --- the live view --------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        sub = (f"Opens over {_shown(float(_get(settings, 'open_min')))} min, {_curve_words(settings, OPEN)} · "
               f"closes over {_shown(float(_get(settings, 'close_min')))} min, {_curve_words(settings, CLOSE)}")
        started = _when(memory.get("started"))
        if not moving(memory) or started is None:
            return {"live": "Not moving", "live_sub": sub}
        scale = str(_get(settings, "scale"))
        sent = [v[0] for v in (memory.get("at") or {}).values()]
        verb = "Opening" if memory.get("direction") == OPEN else "Closing"
        until = hhmm(ctx, started + timedelta(seconds=memory["plan"][-1][0]))
        if not sent:
            return {"live": f"{verb} gently · until {until}", "live_sub": sub}
        now_pct = round(to_room_scale(sum(sent) / len(sent), scale))
        return {"live": f"{verb} gently · {now_pct} % · until {until}",
                "live_sub": f"To {_shown(to_room_scale(memory.get('target', 0), scale))} % · {sub}"}


def _stale(settings: Mapping, mem: Mapping, ctx: Ctx) -> bool:
    """Back after the move would have ended (with one step's grace): gentle_cover's move did not
    outlive a restart, so a move that ran out while Home Assistant was down is not finished late."""
    started = _when(mem.get("started"))
    if started is None or not mem.get("plan"):
        return False
    end = started + timedelta(seconds=float(mem["plan"][-1][0]) + float(_get(settings, "every_s")))
    return ctx.now > end


def _dropped(ctx: Ctx, why: str) -> Result:
    """Forget the move without moving anything (no outcome: it neither finished nor was stopped)."""
    line = LogLine(ctx.now, "Gentle move dropped", why[:1].upper() + why[1:],
                   f"Gentle move dropped: {why}.", (Link("blk", "Gentle move", "dropped"),), key=True)
    return Result({}, cancel=(NEXT,), log=(line,))


def moving_covers(mem: Mapping) -> set[str]:
    """The curtains a move in flight drives (none when still)."""
    return {e for step in mem.get("plan") or () for e in step[2]}


_moving_covers = moving_covers


GENTLE_MOVE = register(GentleMove())
