"""Sensor watchdog: a sensor unavailable (or silent) for a while is reported. Pure module.

Parity with the old "Battery Zigbee sensor stopped reporting" automation: a sensor that stays
`unavailable` or `unknown` for `for_min` (120) gives the outcome `silent` and, for each sensor, a persistent
notification ("Zigbee sensor stopped reporting" / "{name} has been silent since {since}. Press
the button on the device.") and a short message to the phones ("Check the disconnected
sensors"). `{since}` is when its last reading came (the old one used the reading's last
change; Roomwise takes its last report, which is the same or later), as "11 Dec 01:00".

`when: "silent"` instead watches for no report at all for `for_min` (a sensor that still reads
its last value but stopped sending): checked against the reading's last report on a timer.

Settings: `{entities, when: "unavailable"|"silent", for_min: 120, title, message, phone_message,
notify_targets: ["persistent", notify.* ...]}` — "persistent" gets the title and the message,
every other target the phone message. Memory: `{entity: since}` (iso) for each sensor out now.
Published (`helpers()["silent"]`, 0.2's `binary_sensor.sensors_silent`): on while any sensor has been
out for `for_min`, with `sensors` (their names) and `since` (the earliest, iso).
Timers: one per sensor, named by its entity id.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from ..gone import GONE
from ..model import Action
from . import register
from .base import Command, Ctx, HelperValue, Input, Link, LogLine, Outcome, Reading, Result, Timer
from .pause import name_of

PERSISTENT = "persistent"
DEFAULTS: Mapping[str, Any] = {
    "when": "unavailable",
    "for_min": 120,
    "title": "Zigbee sensor stopped reporting",
    "message": "{name} has been silent since {since}. Press the button on the device.",
    "phone_message": "Check the disconnected sensors",
    "notify_targets": (PERSISTENT,),
}
SINCE_FORMAT = "%d %b %H:%M"


def setting(settings: Mapping, key: str) -> Any:
    v = settings.get(key)
    return DEFAULTS[key] if v is None else v


def _for(settings: Mapping) -> timedelta:
    return timedelta(minutes=float(setting(settings, "for_min")))


def duration(d: timedelta) -> str:
    """"3 h 10 min", "2 h", "40 min"."""
    minutes = max(0, int(d.total_seconds() // 60))
    h, mi = divmod(minutes, 60)
    if not h:
        return f"{mi} min"
    return f"{h} h {mi} min" if mi else f"{h} h"


def _when(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _last(r: Reading | None) -> datetime | None:
    """When the reading last came: its last report, else its last change."""
    return None if r is None else (r.reported or r.changed)


def _out(r: Reading | None) -> bool:
    """Out of reach: `unavailable` or `unknown` (a dead device flips between the two)."""
    return r is not None and str(r.state).lower() in GONE


def _words(template: str, name: str, since: str) -> str:
    try:
        return str(template).format(name=name, since=since)
    except (KeyError, IndexError, ValueError):
        return str(template)  # a message with other braces in it is sent as written


class Watchdog:
    kind = "watchdog"
    outcomes: tuple[str, ...] = ("silent",)

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset(settings.get("entities") or ())

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        entities = list(settings.get("entities") or ())
        mem = {e: v for e, v in memory.items() if e in entities}
        silent_mode = setting(settings, "when") == "silent"
        if inp.kind == "start":
            return self._start(settings, mem, entities, ctx, silent_mode)
        if inp.kind == "timer" and inp.timer in entities:
            return self._due(settings, mem, inp.timer, ctx, silent_mode)
        if inp.kind not in ("trigger", "state") or inp.entity not in entities or inp.new is None:
            return Result(mem)
        e = inp.entity
        if silent_mode:  # it reported: not silent (any more); wait again from now
            mem.pop(e, None)
            return Result(mem, timers=(Timer(e, ctx.now + _for(settings)),))
        if not _out(inp.new):  # only a real value ends it: unavailable <-> unknown keeps the count
            back = mem.pop(e, None) is not None
            return Result(mem, cancel=(e,) if back else ())
        if e in mem:
            return Result(mem)
        since = (inp.old.changed if _out(inp.old) else _last(inp.old)) or inp.new.changed or ctx.now
        mem[e] = since.isoformat()
        # counted from when it went out: a change held back while a sensor counts as gone
        # (Settings › Roomwise, 10 min) arrives late
        went = min(inp.new.changed or ctx.now, ctx.now)
        return Result(mem, timers=(Timer(e, went + _for(settings)),))

    def switched_on(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Switched on: what it remembered from before is stale (its timers were dropped), so it
        looks afresh — a sensor out now is told once it has been out `for_min` (at once, if longer)."""
        entities = list(settings.get("entities") or ())
        return self._start(settings, {}, entities, ctx, setting(settings, "when") == "silent")

    def _start(self, settings: Mapping, mem: dict, entities: list[str], ctx: Ctx, silent_mode: bool) -> Result:
        """Roomwise started: sensors that went out while it was off are watched from now on, those
        back meanwhile are forgotten. One already out keeps its timer (or was told at catch-up)."""
        timers: list[Timer] = []
        cancel: list[str] = []
        for e in entities:
            r = ctx.states.get(e)
            if silent_mode:
                if e not in mem:
                    timers.append(Timer(e, (_last(r) or ctx.now) + _for(settings)))
                continue
            out = _out(r)
            if out and e not in mem:
                since = r.changed or ctx.now
                mem[e] = since.isoformat()
                timers.append(Timer(e, since + _for(settings)))
            elif not out and e in mem:
                del mem[e]
                cancel.append(e)
        return Result(mem, timers=tuple(timers), cancel=tuple(cancel))

    def _due(self, settings: Mapping, mem: dict, e: str, ctx: Ctx, silent_mode: bool) -> Result:
        r = ctx.states.get(e)
        if silent_mode:
            last = _last(r) or ctx.now
            if ctx.now - last < _for(settings):  # it reported meanwhile
                mem.pop(e, None)
                return Result(mem, timers=(Timer(e, last + _for(settings)),))
            again = (Timer(e, ctx.now + _for(settings)),)  # look again later: a report clears it
            if e in mem:
                return Result(mem, timers=again)
            mem[e] = last.isoformat()
            return self._tell(settings, mem, e, last, ctx, again)
        if not _out(r):  # back while Home Assistant was off
            mem.pop(e, None)
            return Result(mem)
        since = _when(mem.get(e)) or r.changed or ctx.now
        mem[e] = since.isoformat()
        return self._tell(settings, mem, e, since, ctx, ())

    def _tell(self, settings: Mapping, mem: dict, e: str, since: datetime, ctx: Ctx,
              timers: tuple[Timer, ...]) -> Result:
        name = name_of(ctx, e)
        at = since.astimezone(ctx.tz).strftime(SINCE_FORMAT)
        message = _words(setting(settings, "message"), name, at)
        targets = tuple(setting(settings, "notify_targets"))
        commands: list[Command] = []
        why = f"{name} silent"
        if PERSISTENT in targets:
            commands.append(Command(Action("notify", (PERSISTENT,), params={
                "title": str(setting(settings, "title")), "message": message}), why))
        phones = tuple(t for t in targets if t != PERSISTENT)
        if phones:
            commands.append(Command(Action("notify", phones, params={
                "message": _words(setting(settings, "phone_message"), name, at)}), why))
        state = "Unavailable" if setting(settings, "when") != "silent" else "No report"
        line = LogLine(ctx.now, why, f"{state} for {duration(_for(settings))}", message,
                       (Link("sensor", name, "silent"),), key=True)
        return Result(mem, outcomes=(Outcome("silent"),), commands=tuple(commands), timers=timers, log=(line,))

    def helpers(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, HelperValue]:
        entities = list(settings.get("entities") or ())
        out = [(e, since) for e in entities if (since := _when(memory.get(e))) is not None
               and ctx.now - since >= _for(settings)]
        out.sort(key=lambda x: x[1])
        return {"silent": HelperValue(bool(out), {"sensors": [name_of(ctx, e) for e, _ in out],
                                                  "since": out[0][1].isoformat() if out else None})}

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        entities = list(settings.get("entities") or ())
        out = [(e, _when(memory.get(e))) for e in entities if e in memory]
        out = [(e, since) for e, since in out if since is not None]
        n = len(entities)
        sub = f"Watching {n} sensor{'s' if n != 1 else ''} · tells after {duration(_for(settings))}"
        if not out:
            return {"live": "All reporting", "live_sub": sub}
        parts = [f"{name_of(ctx, e)}, {duration(ctx.now - since)}" for e, since in sorted(out, key=lambda x: x[1])]
        return {"live": f"{len(out)} silent · " + " · ".join(parts), "live_sub": sub}


register(Watchdog())
