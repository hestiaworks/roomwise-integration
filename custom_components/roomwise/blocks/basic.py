"""Basic triggers and conditions: a state, a time of day, Home Assistant's start. Pure module.

The engine asks here whether a WHEN row's trigger fires on an input (`matches`), whether it
fires later instead (`waits`: a state held `for_s`, Home Assistant started `wait_min` ago),
whether a waiting one still may (`still`), when a time of day comes next (`next_at`) and
whether an IF row holds (`check`).

- `state`: `to` / `from` (a value or a list); `for_s` — the new state has to hold that long
  (a later change cancels it; the engine names the wait `for_<i>`, i = the trigger's place);
  `within_m` with `distance` — it counts only while that distance sensor reads within the limit
  (`gates.within`: 0 or None is any distance, a sensor with no value counts, a reading of 0 is
  nobody seen, not within); a reading that comes
  within the limit while the sensor is already in its `to` state fires it too (`comes_near`, also
  from 0: a sensor that turns on while its distance still reads 0 fires at its first near reading).
- `time`: `at` is local "HH:MM" (or "HH:MM:SS"). The input carries the moment the clock
  reached (`data["at"]`). In the autumn's repeated hour it fires once, at the first
  occurrence; a time the spring change leaves out doesn't come that day (as Home Assistant).
- `ha_start`: Home Assistant itself started — the coordinator sends `ha_start` only then,
  never for a Roomwise reload. With `wait_min` it fires after that wait (the timer `wait`).
"""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone, tzinfo
from typing import Any

from ..model import Condition, Trigger
from .base import Ctx
from .gates import within

WAIT = "wait"
FOR = "for_"


def _is(value: Any, wanted: Any) -> bool:
    if isinstance(wanted, (list, tuple, set, frozenset)):
        return value in wanted
    return value == wanted


def _state_matches(t: Trigger, inp) -> bool:
    if inp.kind != "state" or t.entity != inp.entity or inp.new is None:
        return False
    if t.to is not None and not _is(inp.new.state, t.to):
        return False
    if t.from_ is not None and (inp.old is None or not _is(inp.old.state, t.from_)):
        return False
    return t.by_hand is None or bool(t.by_hand) == inp.by_hand


def clock_time(at: str) -> time | None:
    """"03:30" or "03:30:00" as a time; None when it isn't one."""
    try:
        parts = [int(x) for x in str(at).split(":")]
        return time(*parts[:3]) if 2 <= len(parts) <= 3 else None
    except (TypeError, ValueError):
        return None


def _at(t: Trigger, moment: Any, tz: tzinfo) -> bool:
    wanted = clock_time(t.at or "")
    if wanted is None or not isinstance(moment, datetime):
        return False
    local = moment.astimezone(tz)
    return local.fold == 0 and local.time().replace(microsecond=0) == wanted


def near(trigger: Trigger, ctx: Ctx) -> bool:
    """A state trigger's distance limit: within it, or no limit, or no reading to say otherwise
    (a reading of 0 is nobody seen: not within)."""
    if not trigger.within_m or not trigger.distance:
        return True
    return within({trigger.distance: ctx.states.get(trigger.distance)}, trigger.within_m) is not False


def comes_near(distance: str | None, max_m: float | None, sensor: str | None, wanted: Any, inp, ctx: Ctx) -> bool:
    """A reading of the distance sensor that comes within the limit while the sensor already shows
    `wanted` (an mmWave sensor that stays on while someone walks closer): that is someone arriving,
    as much as the sensor turning on would be. Farther (or 0, nobody) to nearer only: a second near
    reading is not."""
    if inp.kind not in ("state", "trigger") or not max_m or not distance or not sensor or inp.entity != distance or inp.new is None:
        return False
    if within({distance: inp.old}, max_m) is not False or within({distance: inp.new}, max_m) is not True:
        return False
    r = ctx.states.get(sensor)
    return r is not None and (wanted is None or _is(r.state, wanted))


def matches(trigger: Trigger, inp, ctx: Ctx) -> bool:
    """Whether the trigger fires on this input now (a `state` with `for_s` or an `ha_start`
    with `wait_min` fires later, through `waits`). A `state` with a distance limit also fires on
    a reading that comes within the limit while its sensor is already in the `to` state."""
    if trigger.kind == "state":
        if trigger.for_s:
            return False
        if _state_matches(trigger, inp):
            return near(trigger, ctx)
        return trigger.by_hand is None and comes_near(trigger.distance, trigger.within_m, trigger.entity,
                                                      trigger.to, inp, ctx)
    if trigger.kind == "time":
        return inp.kind == "time" and _at(trigger, inp.data.get("at"), ctx.tz)
    if trigger.kind == "ha_start":
        return inp.kind == "ha_start" and not trigger.wait_min
    return False


def waits(trigger: Trigger, inp) -> timedelta | None:
    """How long until the trigger fires, when this input starts its wait."""
    if trigger.kind == "state" and trigger.for_s and _state_matches(trigger, inp):
        return timedelta(seconds=float(trigger.for_s))
    if trigger.kind == "ha_start" and trigger.wait_min and inp.kind == "ha_start":
        return timedelta(minutes=float(trigger.wait_min))
    return None


def timer_name(trigger: Trigger, index: int) -> str:
    """The WHEN row's timer for this trigger's wait (bare)."""
    return WAIT if trigger.kind == "ha_start" else f"{FOR}{index}"


def still(trigger: Trigger, ctx: Ctx) -> bool:
    """A `state` trigger's wait is over: does its entity still read as it should? (A change in
    between already cancelled the wait.)"""
    if trigger.kind != "state":
        return True
    r = ctx.states.get(trigger.entity or "")
    return r is not None and (trigger.to is None or _is(r.state, trigger.to)) and near(trigger, ctx)


def next_at(trigger: Trigger, after: datetime, tz: tzinfo) -> datetime | None:
    """The next moment (UTC, strictly after `after`) a `time` trigger fires."""
    wanted = clock_time(trigger.at or "") if trigger.kind == "time" else None
    if wanted is None:
        return None
    day = after.astimezone(tz).date()
    for d in range(-1, 3):
        local = datetime.combine(day + timedelta(days=d), wanted, tz)  # fold 0: the first of a repeated hour
        utc = local.astimezone(timezone.utc)
        if utc.astimezone(tz).replace(tzinfo=None) != local.replace(tzinfo=None):
            continue  # left out by the spring change
        if utc > after:
            return utc
    return None


def check(cond: Condition, ctx: Ctx, fired: str | None) -> bool:
    """Whether an IF row holds. `fired`: the kind of the WHEN row's trigger that fired."""
    if cond.kind == "period":
        return ctx.period in cond.periods
    if cond.kind == "state":
        r = ctx.states.get(cond.entity or "")
        return r is not None and _is(r.state, cond.is_)
    if cond.kind == "numeric":
        r = ctx.states.get(cond.entity or "")
        n = r.number() if r is not None else None
        if n is None:
            return False
        return (cond.above is None or n > cond.above) and (cond.below is None or n < cond.below)
    if cond.kind == "trigger":
        return fired is not None and fired in cond.triggers
    return False
