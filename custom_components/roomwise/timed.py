"""Timed actions: an action's "after", "for" and "keep on while". Pure module.

`plan` turns one action into what happens now and what waits: `for_s` acts now
and plans the matching off; `after_s` only plans the action; `keep_on_while`
alone plans it for now, so the sensor is asked first. Every pending is for one
target, keyed `act:<entity_id>`. `due` sorts pendings into fire and keep; one
whose `keep_on_while` sensor is on is kept with `kept=True` (out of `next_due`)
and asked again on that sensor's next change.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timedelta

from .blocks.base import Command, Pending, Reading
from .model import Action

ACT = "act:"
_OFF_OF = {"light_on": "light_off", "turn_on": "turn_off"}


def _untimed(action: Action) -> Action:
    return replace(action, after_s=None, for_s=None, keep_on_while=None)


def plan(action: Action, now: datetime, why: str) -> tuple[tuple[Command, ...], tuple[Pending, ...]]:
    """Commands to send now and pendings to wait, one pending per target."""
    if action.after_s is not None or (action.keep_on_while and action.for_s is None):
        # The delayed action keeps its `for_s`: it is planned again when it fires.
        later = replace(action, after_s=None, keep_on_while=None)
        at = now + timedelta(seconds=action.after_s or 0)
        return (), tuple(
            Pending(ACT + t, replace(later, targets=(t,)), at, action.keep_on_while, why)
            for t in action.targets
        )
    off = _OFF_OF.get(action.kind)
    if action.for_s is None or off is None:
        return (Command(_untimed(action), why),), ()
    at = now + timedelta(seconds=action.for_s)
    return (Command(_untimed(action), why),), tuple(
        Pending(ACT + t, Action(off, (t,)), at, action.keep_on_while, why) for t in action.targets
    )


def _seen(p: Pending, states: Mapping[str, Reading]) -> bool:
    r = states.get(p.keep_on_while) if p.keep_on_while else None
    return r is not None and r.state == "on"


def due(pending: Mapping[str, Pending], now: datetime,
        states: Mapping[str, Reading]) -> tuple[list[Pending], dict[str, Pending]]:
    """(to fire, to keep): not yet due stays as it is; due while its sensor sees someone is kept."""
    fire: list[Pending] = []
    keep: dict[str, Pending] = {}
    for key, p in pending.items():
        if p.due > now:
            keep[key] = p
        elif _seen(p, states):
            keep[key] = replace(p, kept=True)
        else:
            fire.append(p)
    return fire, keep
