"""Catching up after a restart (and after Pause all): what came due meanwhile. Pure module.

Timers and timed actions due less than Settings › Roomwise "catch up after a restart" (30 min) ago
fire, late, as in 0.1; older ones are dropped, their holds let go without an off, and each says so
in Activity: "Left as it was: Hall LED off was due at 01:12, 3 h ago" (a key line).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta

from .blocks.base import Link, LogLine
from .blocks.watchdog import duration
from .engine import RunState
from .timed import ACT

HA_OFF = "while Home Assistant was off"
PAUSED = "while Roomwise was paused"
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
    """What was due, in words: "Hall LED off" (a timed action), "Stairs off timer" (a block's timer)."""
    if key.startswith(ACT) and (p := run.pending.get(key)) is not None:
        names = _and([name_of(t) for t in p.action.targets]) or automation_name
        return f"{names} {_STATE.get(p.action.kind, p.action.kind.replace('_', ' '))}"
    name = key.rpartition(":")[2].replace("_", " ")
    return f"{automation_name} {name} timer"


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
