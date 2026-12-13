"""Presence light: lights on while someone is seen, off once everyone has gone. Pure module.

Parity with the motion-light blueprint: on once a sensor has been `on` for
`on_after_s` (the period read at that moment; regular lights `turn_on`, dimmable
ones `light_on` at the period's brightness); off once every sensor has been clear
for `off_after_s`, and only the lights it turned on; a light of `pause_lights`
turned off by hand while someone is seen pauses it (see `pause.py`). An `off -> on` counts as
someone arriving, and so does `unavailable`/`unknown -> on` (the sensor says someone is there now).
A sensor that reads `unavailable` or `unknown` is not "nobody": while no sensor shows anyone and one
is out, a lit light keeps its state and no timer is started or stopped by it (0.3.2, a restart).
A trigger from a distance sensor (the blueprint's `distance` trigger) also counts
as arriving while a sensor is on, the distance counts, and nothing is lit or paused; it never
restarts or extends the "turn on after" timer (only the presence sensor's own state does).

Sensor gates (see `gates.py`): a sensor `on` with no report for the house's
`guard_min` counts as nobody (timer `guard`, logged once per episode); with
`max_distance_m` set, presence counts only while a distance sensor reads within it
(no value counts; a reading of 0 is nobody seen, not within, and a range ignores it); each of `ranges` `{name, from_m, to_m, lights: {period: {regular,
dimmable}}}` whose distance holds a reading adds its period's lights when lighting.

Settings: `{sensors, lights: {period: {regular, dimmable}}, ranges, distance_sensors,
max_distance_m, pause_lights, on_after_s?, off_after_s?, brightness?}`. Memory: `{lit,
clear_since, paused, seen_off, pct, on_at, stuck: {sensor: stuck since iso}}` — `lit` is what
this block asked for; the HoldBook decides whether an off happens.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from ..model import Action
from . import pause, register
from .base import Command, Ctx, Input, Link, LogLine, Result, Timer
from .gates import in_range, present, stuck_at, within

ON, CLEAR, GUARD, DOUBT = "on", "clear", "guard", "doubt"
# A sensor out longer than this counts as nobody after all (the Settings "gone after" hold comes first).
OUT_LIMIT = timedelta(minutes=30)
_NOT_A_READING = ("unavailable", "unknown")


def _lights(settings: Mapping, period: str) -> tuple[list[str], list[str]]:
    p = (settings.get("lights") or {}).get(period) or {}
    return list(p.get("regular") or ()), list(p.get("dimmable") or ())


def _out(r) -> bool:
    """A sensor that reads `unavailable` or `unknown`: it says nothing, neither someone nor nobody."""
    return r is not None and str(r.state).lower() in _NOT_A_READING


def _add(into: list[str], entities) -> None:
    for e in entities or ():
        if e not in into:
            into.append(e)


def _distances(settings: Mapping, ctx: Ctx) -> dict:
    return {e: ctx.states.get(e) for e in settings.get("distance_sensors") or ()}


def _period_lights(settings: Mapping, ctx: Ctx) -> tuple[list[str], list[str]]:
    """The period's lights, plus those of every range whose distance holds a reading."""
    regular, dimmable = _lights(settings, ctx.period)
    distances = _distances(settings, ctx)
    for rng in settings.get("ranges") or ():
        if in_range(distances, rng["from_m"], rng["to_m"]):
            p = (rng.get("lights") or {}).get(ctx.period) or {}
            _add(regular, p.get("regular"))
            _add(dimmable, p.get("dimmable"))
    return regular, dimmable


_AT = {"day": "by day", "evening": "in the evening", "night": "at night"}


def _from(start) -> str:
    """When a period starts, for the why chain: "from 23:00", "from sunset", "from 30 min after sunrise"."""
    if start is None:
        return ""
    if start.kind == "fixed":
        return f"from {start.time}"
    if not start.offset_min:
        return f"from {start.kind}"
    return f"from {abs(start.offset_min)} min {'after' if start.offset_min > 0 else 'before'} {start.kind}"


def _all_lights(settings: Mapping) -> list[str]:
    out: list[str] = []
    groups = [settings.get("lights") or {}, *((r.get("lights") or {}) for r in settings.get("ranges") or ())]
    for lights in groups:
        for p in lights.values():
            _add(out, [*(p.get("regular") or ()), *(p.get("dimmable") or ())])
    return out


def _pause_lights(settings: Mapping) -> list[str]:
    chosen = settings.get("pause_lights")
    return _all_lights(settings) if chosen is None else list(chosen)


def _own(settings: Mapping, key: str, house_value: int) -> int:
    v = settings.get(key)
    return house_value if v is None else int(v)


def _pct(settings: Mapping, ctx: Ctx) -> int | None:
    own = settings.get("brightness") or {}
    v = own.get(ctx.period)
    return int(v) if v is not None else ctx.house.brightness.get(ctx.period)


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


class PresenceLight:
    kind = "presence_light"
    outcomes: tuple[str, ...] = ()

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset([*settings.get("sensors", ()), *settings.get("distance_sensors", ()),
                          *_all_lights(settings), *_pause_lights(settings)])

    # ---- one input ------------------------------------------------------------------

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem: dict = {"lit": [], "clear_since": None, "paused": None, "seen_off": {}, "pct": None,
                     **memory}
        mem["lit"], mem["seen_off"] = list(mem["lit"]), dict(mem["seen_off"])
        mem["stuck"] = dict(mem.get("stuck") or {})
        sensors = list(settings.get("sensors", ()))
        shown = any(present(ctx.states.get(x), ctx.now, ctx.house) for x in sensors)
        anyone = shown and within(_distances(settings, ctx), settings.get("max_distance_m")) is not False
        # an out sensor is not "nobody": it may be out, for OUT_LIMIT after it went
        ends = [r.changed + OUT_LIMIT if r.changed is not None else ctx.now + OUT_LIMIT
                for x in sensors if _out(r := ctx.states.get(x))]
        ends = [e for e in ends if e > ctx.now]
        doubt = not shown and bool(ends)
        mem["doubt_until"] = min(ends).isoformat() if doubt else None
        commands: list[Command] = []
        lines: list[LogLine] = []
        timers: list[Timer] = []
        cancel: list[str] = []
        self._guard(sensors, mem, ctx, lines, timers, cancel)

        if inp.kind in ("trigger", "state") and inp.entity in sensors and inp.new is not None:
            if self._arrived(mem, inp) and inp.kind == "trigger" and anyone:
                on_after = _own(settings, "on_after_s", ctx.house.on_after_s)
                if on_after <= 0:
                    self._light(settings, mem, ctx, inp.entity, commands, lines)
                else:
                    timers.append(Timer(ON, ctx.now + timedelta(seconds=on_after)))
                    mem["on_at"] = (ctx.now + timedelta(seconds=on_after)).isoformat()
        elif inp.kind == "trigger" and inp.entity in (settings.get("distance_sensors") or ()):
            if anyone and not mem["lit"] and not pause.blocks(mem):     # came within the distance
                seen = next(x for x in sensors if present(ctx.states.get(x), ctx.now, ctx.house))
                on_after = _own(settings, "on_after_s", ctx.house.on_after_s)
                if on_after <= 0:
                    self._light(settings, mem, ctx, seen, commands, lines)
                elif not self._waiting(mem, ctx):    # a reading never restarts or extends the wait
                    timers.append(Timer(ON, ctx.now + timedelta(seconds=on_after)))
                    mem["on_at"] = (ctx.now + timedelta(seconds=on_after)).isoformat()
        elif inp.kind in ("trigger", "state") and inp.entity in _all_lights(settings) + _pause_lights(settings):
            if inp.new is not None and inp.new.state == "off" and inp.by_hand:
                self._off_by_hand(settings, mem, inp.entity, anyone, ctx, lines, cancel)
        elif inp.kind == "timer" and inp.timer == ON and anyone:
            mem["on_at"] = None
            seen = next(x for x in sensors if present(ctx.states.get(x), ctx.now, ctx.house))
            self._light(settings, mem, ctx, seen, commands, lines)
        elif inp.kind == "timer" and inp.timer == CLEAR and not anyone and not doubt and mem["lit"]:
            self._clear(settings, mem, ctx, commands, lines)
        elif inp.kind == "timer" and inp.timer == pause.PAUSE and not anyone and not doubt:
            paused = mem["paused"]
            mem, ended = pause.on_clear(mem, ctx.now, pause.since(mem))
            if ended:
                lines.append(pause.over_line(ctx, paused))

        self._settle(settings, mem, anyone, doubt, ctx, timers, cancel)
        return Result(mem, commands=tuple(commands), timers=tuple(timers), cancel=tuple(cancel),
                      log=tuple(lines))

    def _arrived(self, mem: dict, inp: Input) -> bool:
        """Remembers whether each sensor was last seen `off`; True only for `off -> on`."""
        state = inp.new.state
        seen = mem["seen_off"]
        if state == "off":
            seen[inp.entity] = True
            return False
        if state in _NOT_A_READING:
            seen[inp.entity] = True      # it says nothing: its next `on` is someone arriving
            return False
        if state != "on":
            return False
        was_off = seen.get(inp.entity, True) and (inp.old is None or inp.old.state == "off"
                                                  or inp.old.state in _NOT_A_READING)
        seen[inp.entity] = False
        return was_off

    def _light(self, settings, mem, ctx: Ctx, sensor: str, commands, lines) -> None:
        if pause.blocks(mem) or mem["lit"]:
            return
        regular, dimmable = _period_lights(settings, ctx)
        pct = _pct(settings, ctx) if dimmable else None
        if regular:
            commands.append(Command(Action("turn_on", tuple(regular)), "Someone seen", holds=True))
        if dimmable:
            commands.append(Command(Action("light_on", tuple(dimmable), pct), "Someone seen", holds=True))
        if not commands:
            return
        mem["lit"], mem["pct"] = [*regular, *dimmable], pct
        names = _and([pause.name_of(ctx, e) for e in mem["lit"]])
        # As the canvas: "Hallway LED 10 %" · "Someone seen · night", and why in a sentence
        what = f"{names} {pct} %" if pct is not None else f"{names} on"
        who = pause.name_of(ctx, sensor)
        how = f", so {names} came on at its {ctx.period} brightness." if pct is not None else f", so {names} came on."
        lines.append(LogLine(ctx.now, what, f"Someone seen · {ctx.period}",
                             f"{who} saw someone {_AT.get(ctx.period, ctx.period)}{how}",
                             (Link("sensor", who, pause.hhmm(ctx, ctx.now)),
                              Link("cond", ctx.period.capitalize(), _from(getattr(ctx.house, ctx.period, None))),
                              Link("light", what if pct is not None else names, "")), key=False))

    def _clear(self, settings, mem, ctx: Ctx, commands, lines) -> None:
        lit = mem["lit"]
        lights = tuple(e for e in lit if e.startswith("light."))
        others = tuple(e for e in lit if not e.startswith("light."))
        off_after = _own(settings, "off_after_s", ctx.house.off_after_s)
        why = f"Nobody for {off_after} s"
        if lights:
            commands.append(Command(Action("light_off", lights), why, holds=True))
        if others:
            commands.append(Command(Action("turn_off", others), why, holds=True))
        names = _and([pause.name_of(ctx, e) for e in lit])
        lines.append(LogLine(ctx.now, f"{names} off", why, f"{names} off: nobody for {off_after} s.",
                             (Link("blk", "Presence light", "nobody"), Link("light", names, "off")), key=False))
        mem["lit"], mem["pct"] = [], None

    def _off_by_hand(self, settings, mem, light: str, anyone: bool, ctx: Ctx, lines, cancel) -> None:
        """Its holds are gone (the coordinator dropped them); start the pause if someone is seen."""
        if light in mem["lit"]:
            mem["lit"] = [e for e in mem["lit"] if e != light]
            if not mem["lit"]:
                mem["pct"] = None
        if light in _pause_lights(settings) and ctx.house.pause and anyone and not pause.blocks(mem):
            mem.update(pause.start(mem, ctx.now, light, ctx.house.pause_s))
            cancel.append(ON)
            lines.append(pause.started_line(ctx, light, ctx.house.pause_s))

    def _guard(self, sensors: list[str], mem: dict, ctx: Ctx, lines, timers, cancel) -> None:
        """Note sensors that have gone stuck (one line each) and arm `guard` for the next one."""
        nxt = None
        for x in sensors:
            at = stuck_at(ctx.states.get(x), ctx.house)
            if at is None:
                mem["stuck"].pop(x, None)
            elif at > ctx.now:
                mem["stuck"].pop(x, None)
                nxt = at if nxt is None else min(nxt, at)
            elif x not in mem["stuck"]:
                mem["stuck"][x] = at.isoformat()
                lines.append(self._stuck_line(ctx, x))
        if nxt is None:
            cancel.append(GUARD)
        else:
            timers.append(Timer(GUARD, nxt))

    def _stuck_line(self, ctx: Ctx, sensor: str) -> LogLine:
        name = pause.name_of(ctx, sensor)
        what = f"{name} stuck — treated as nobody there"
        why = f"No update for {ctx.house.guard_min} min"
        return LogLine(ctx.now, what, why,
                       f"{name} stuck: no update for {ctx.house.guard_min} min, treated as nobody there.",
                       (Link("sensor", name, "stuck"), Link("blk", "Stuck guard", "nobody")), key=True)

    @staticmethod
    def _waiting(mem: Mapping, ctx: Ctx) -> bool:
        """A "turn on after" wait is running (its time is still to come)."""
        at = mem.get("on_at")
        return bool(at) and datetime.fromisoformat(at) > ctx.now

    def _settle(self, settings, mem, anyone: bool, doubt: bool, ctx: Ctx, timers, cancel) -> None:
        """Keep `clear_since` and the clear/pause timers in step with who is there. A sensor that is
        out says neither: nothing is started or stopped while it is the only word."""
        if doubt:
            timers.append(Timer(DOUBT, datetime.fromisoformat(mem["doubt_until"])))
            return
        cancel.append(DOUBT)
        if anyone:
            mem["clear_since"] = None
            cancel.extend((CLEAR, pause.PAUSE))
            return
        cancel.append(ON)
        mem["on_at"] = None
        if mem["clear_since"] is None:
            mem["clear_since"] = ctx.now.isoformat()
        clear_since = pause.since(mem)
        if mem["lit"]:
            off_after = _own(settings, "off_after_s", ctx.house.off_after_s)
            timers.append(Timer(CLEAR, clear_since + timedelta(seconds=off_after)))
        else:
            cancel.append(CLEAR)
        at = pause.due(mem, clear_since)
        if at is not None:
            timers.append(Timer(pause.PAUSE, at))
        else:
            cancel.append(pause.PAUSE)

    # ---- what the card shows -------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        paused = memory.get("paused")
        if paused is not None:
            at = datetime.fromisoformat(paused["since"])
            return {"live": f"Left off by hand at {pause.hhmm(ctx, at)}",
                    "live_sub": f"back once empty for {paused['until_clear_s']} s"}
        if memory.get("lit"):
            pct = memory.get("pct")
            sub = ""
            if (clear_since := pause.since(memory)) is not None:
                off_after = _own(settings, "off_after_s", ctx.house.off_after_s)
                sub = f"off at {pause.hhmm(ctx, clear_since + timedelta(seconds=off_after))}"
            return {"live": "On" + (f" · {pct} %" if pct is not None else ""), "live_sub": sub}
        return {"live": "Off", "live_sub": ""}


register(PresenceLight())
