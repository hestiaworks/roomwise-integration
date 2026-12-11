"""Presence light: lights on while someone is seen, off once everyone has gone. Pure module.

Parity with the motion-light blueprint: on once a sensor has been `on` for
`on_after_s` (the period read at that moment; regular lights `turn_on`, dimmable
ones `light_on` at the period's brightness); off once every sensor has been clear
for `off_after_s`, and only the lights it turned on; a light of `pause_lights`
turned off by hand while someone is seen pauses it (see `pause.py`). Only an
`off -> on` counts as someone arriving: `unavailable`/`unknown -> on` never does.

Settings: `{sensors, lights: {period: {regular, dimmable}}, ranges, distance_sensors,
max_distance_m, pause_lights, on_after_s?, off_after_s?, brightness?}` (`ranges` and
the distance filter come with Task 11). Memory: `{lit, clear_since, paused, seen_off,
pct}` — `lit` is what this block asked for; the HoldBook decides whether an off happens.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from ..model import Action
from . import pause, register
from .base import Command, Ctx, Input, Link, LogLine, Result, Timer
from .gates import present

ON, CLEAR = "on", "clear"
_NOT_A_READING = ("unavailable", "unknown")


def _lights(settings: Mapping, period: str) -> tuple[list[str], list[str]]:
    p = (settings.get("lights") or {}).get(period) or {}
    return list(p.get("regular") or ()), list(p.get("dimmable") or ())


def _all_lights(settings: Mapping) -> list[str]:
    out: list[str] = []
    for p in (settings.get("lights") or {}).values():
        for e in [*(p.get("regular") or ()), *(p.get("dimmable") or ())]:
            if e not in out:
                out.append(e)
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
        sensors = list(settings.get("sensors", ()))
        anyone = any(present(ctx.states.get(x), ctx.now, ctx.house) for x in sensors)
        commands: list[Command] = []
        lines: list[LogLine] = []
        timers: list[Timer] = []
        cancel: list[str] = []

        if inp.kind in ("trigger", "state") and inp.entity in sensors and inp.new is not None:
            if self._arrived(mem, inp) and inp.kind == "trigger" and anyone:
                on_after = _own(settings, "on_after_s", ctx.house.on_after_s)
                if on_after <= 0:
                    self._light(settings, mem, ctx, inp.entity, commands, lines)
                else:
                    timers.append(Timer(ON, ctx.now + timedelta(seconds=on_after)))
        elif inp.kind in ("trigger", "state") and inp.entity in _all_lights(settings) + _pause_lights(settings):
            if inp.new is not None and inp.new.state == "off" and inp.by_hand:
                self._off_by_hand(settings, mem, inp.entity, anyone, ctx, lines, cancel)
        elif inp.kind == "timer" and inp.timer == ON and anyone:
            seen = next(x for x in sensors if present(ctx.states.get(x), ctx.now, ctx.house))
            self._light(settings, mem, ctx, seen, commands, lines)
        elif inp.kind == "timer" and inp.timer == CLEAR and not anyone and mem["lit"]:
            self._clear(settings, mem, ctx, commands, lines)
        elif inp.kind == "timer" and inp.timer == pause.PAUSE and not anyone:
            paused = mem["paused"]
            mem, ended = pause.on_clear(mem, ctx.now, pause.since(mem))
            if ended:
                lines.append(pause.over_line(ctx, paused))

        self._settle(settings, mem, anyone, ctx, timers, cancel)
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
            seen[inp.entity] = False
            return False
        if state != "on":
            return False
        was_off = seen.get(inp.entity, True) and (inp.old is None or inp.old.state == "off")
        seen[inp.entity] = False
        return was_off

    def _light(self, settings, mem, ctx: Ctx, sensor: str, commands, lines) -> None:
        if pause.blocks(mem) or mem["lit"]:
            return
        regular, dimmable = _lights(settings, ctx.period)
        pct = _pct(settings, ctx) if dimmable else None
        if regular:
            commands.append(Command(Action("turn_on", tuple(regular)), "Someone seen", holds=True))
        if dimmable:
            commands.append(Command(Action("light_on", tuple(dimmable), pct), "Someone seen", holds=True))
        if not commands:
            return
        mem["lit"], mem["pct"] = [*regular, *dimmable], pct
        names = _and([pause.name_of(ctx, e) for e in mem["lit"]])
        what = f"{names} on" + (f" · {pct} %" if pct is not None else "")
        who = pause.name_of(ctx, sensor)
        why = f"{who} sees someone"
        lines.append(LogLine(ctx.now, what, why, f"{what}: {why[:1].lower() + why[1:]}.",
                             (Link("sensor", who, "on"), Link("light", names, "on")), key=False))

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

    def _settle(self, settings, mem, anyone: bool, ctx: Ctx, timers, cancel) -> None:
        """Keep `clear_since` and the clear/pause timers in step with who is there."""
        if anyone:
            mem["clear_since"] = None
            cancel.extend((CLEAR, pause.PAUSE))
            return
        cancel.append(ON)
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
