"""Catching up after a restart (and after Pause all): what came due meanwhile. Pure module.

Timers and timed actions due less than Settings › Roomwise "catch up after a restart" (30 min) ago
fire, late, as in 0.1. Older ones:

- with "After a restart, turn off what should already be off" on (the default), one whose run only
  turns things off (`only_turns_off`) still runs: a thing already off gets nothing sent ("Already
  off: Hall LED"), one that is on is turned off ("Turned off late after a restart: Hall LED");
- everything else — and everything, with the switch off — is dropped, its holds let go without
  an off, and says so: "Left as it was: Hall LED off was due at 01:12, 3 h ago" (a key line).

A thing that reads `unavailable` or `unknown` (a light Zigbee hasn't reported yet) is not decided: its
off waits, hold and all, until it reports (up to 5 min), then runs as above; after 5 min with no
state it is dropped with a line (`silent_line`).

After `start` (`after_start`): a timer a block re-armed from memory that catch-up had left as it
was is left again, silently; a timer a block armed in the past for the first time (a sensor that
went out while nothing heard it) fires, late. The coordinator and the random-sequence simulation
both follow this order through these functions.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta

from . import blocks
from .blocks.base import Link, LogLine
from .blocks.watchdog import duration
from .engine import RunState
from .timed import ACT

HA_OFF = "while Home Assistant was off"
PAUSED = "while Roomwise was paused"
OFF_KINDS = ("light_off", "turn_off")
_AFTER = {HA_OFF: "after a restart", PAUSED: "after the pause"}
_STATE = {"light_on": "on", "turn_on": "on", "light_off": "off", "turn_off": "off", "toggle": "toggled",
          "select": "set", "notify": "notice", "service": "call"}


def overdue(runs: Mapping[str, RunState], now: datetime) -> list[tuple[datetime, str, str]]:
    """(due, automation id, key) of every timer and (not kept) timed action due by `now`, in due order."""
    out = []
    for aid, run in runs.items():
        out += [(t, aid, k) for k, t in run.timers.items() if t <= now]
        out += [(p.due, aid, k) for k, p in run.pending.items() if not p.kept and p.due <= now]
    return sorted(out)


def split(due: list[tuple[datetime, str, str]], now: datetime, limit: timedelta
          ) -> tuple[list[tuple[datetime, str, str]], list[tuple[datetime, str, str]]]:
    """(fire late, drop): due less than `limit` ago fires; the rest is left as it was."""
    return [d for d in due if now - d[0] < limit], [d for d in due if now - d[0] >= limit]


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def thing(automation_name: str, run: RunState, key: str, name_of: Callable[[str], str]) -> str:
    """What was due, in words: "Hall LED off" (a timed action), "Stairs off timer" (a block's timer;
    a state machine's `for.<state>.<n>`: "Washer running timer")."""
    if key.startswith(ACT) and (p := run.pending.get(key)) is not None:
        names = _and([name_of(t) for t in p.action.targets]) or automation_name
        return f"{names} {_STATE.get(p.action.kind, p.action.kind.replace('_', ' '))}"
    name = key.rpartition(":")[2]
    if name.startswith("for.") and name.count(".") == 2:
        name = name.split(".")[1]
    return f"{automation_name} {name.replace('_', ' ')} timer"


def empty_counts(rows, key: str) -> bool:
    """Whether a run of this timer that sends nothing counts as only turning off: not for a block
    that says so (`empty_is_off = False`: a state machine — its state change is more than an off)."""
    row_id, _, _name = key.rpartition(":")
    row = next((r for r in _walk(rows) if r.kind == "block" and r.id == row_id), None)
    block = blocks.REGISTRY.get(row.block or "") if row is not None else None
    return bool(getattr(block, "empty_is_off", True))


def _walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def drop(run: RunState, key: str) -> tuple[RunState, tuple[str, ...] | None]:
    """The run without that timer or timed action, and the lights whose holds it lets go (a timed
    action: its targets; a block's timer: None, meaning every light the automation holds)."""
    if key.startswith(ACT):
        p = run.pending.get(key)
        pending = {k: v for k, v in run.pending.items() if k != key}
        return RunState(run.memory, dict(run.timers), pending), tuple(p.action.targets) if p is not None else ()
    timers = {k: v for k, v in run.timers.items() if k != key}
    return RunState(run.memory, timers, dict(run.pending)), None


def left_line(what: str, due: datetime, now: datetime, tz, automation_name: str) -> LogLine:
    """The key Activity line for something dropped."""
    ago = duration(now - due + timedelta(seconds=30))  # to the nearest minute
    at = due.astimezone(tz).strftime("%H:%M")
    words = f"Left as it was: {what} was due at {at}, {ago} ago"
    return LogLine(now, words, "Catch up after a restart · older ones are dropped",
                   f"{words}; it is older than Settings › Roomwise lets Roomwise catch up on.",
                   (Link("blk", automation_name, "left"),), key=True)


def silent_line(what: str, names: str, due: datetime, now: datetime, tz, automation_name: str) -> LogLine:
    """The key Activity line for an overdue off that waited for a light which never reported."""
    ago = duration(now - due + timedelta(seconds=30))
    at = due.astimezone(tz).strftime("%H:%M")
    words = f"Left as it was: {what} was due at {at}, {ago} ago"
    return LogLine(now, words, "Catch up after a restart · the light never reported",
                   f"{words}; {names} never reported after the restart, so nobody could say whether it was on.",
                   (Link("blk", automation_name, "left"),), key=True)


def only_turns_off(before: RunState, commands, after: RunState, *, empty: bool = True) -> bool:
    """A run (its commands, the run state it leaves) that only turns things off: every command an
    off, and every timed action it sets an off too. A run that sends nothing counts — unless
    `empty` is False (`empty_counts`)."""
    if any(c.action.kind not in OFF_KINDS for c in commands):
        return False
    new = [p for k, p in after.pending.items() if before.pending.get(k) != p]
    if not commands and not new:
        return empty
    return all(p.action.kind in OFF_KINDS for p in new)


def after_start(runs: Mapping[str, RunState], now: datetime, limit: timedelta, left: set[tuple[str, str]]
                ) -> tuple[list[tuple[datetime, str, str]], list[tuple[datetime, str, str]]]:
    """After `start`, what is due longer ago than the limit: (left again silently — re-armed from
    memory, catch-up left it —, fired late — armed in the past for the first time)."""
    _fire, drop = split(overdue(runs, now), now, limit)
    return [d for d in drop if (d[1], d[2]) in left], [d for d in drop if (d[1], d[2]) not in left]


def late_off_line(names: str, already: bool, due: datetime, now: datetime, tz, automation_name: str,
                  late: str = HA_OFF) -> LogLine:
    """The key Activity line for an overdue turn-off done at start (or as a pause ends)."""
    ago = duration(now - due + timedelta(seconds=30))
    at = due.astimezone(tz).strftime("%H:%M")
    after = _AFTER.get(late, "after a restart")
    what = f"Already off: {names}" if already else f"Turned off late {after}: {names}"
    did = "nothing was sent" if already else "turned off now"
    return LogLine(now, what, f"Was due at {at}, {ago} ago · {did}",
                   f"{names} off was due at {at}, {ago} ago, {late}; {did}. Settings › Roomwise turns off what "
                   "should already be off after a restart.",
                   (Link("blk", automation_name, "late"), Link("light", names, "off")), key=True)
