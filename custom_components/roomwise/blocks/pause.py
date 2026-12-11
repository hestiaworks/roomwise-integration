"""Manual-off pause: a light turned off by hand while someone is seen keeps the
automation from turning it on again until the room has been empty for N s. Pure module.

The helpers (`start`, `blocks`, `on_clear`) work on a block's memory and are shared
by the presence light; `ManualOffPause` is the same rule as a block of its own.
Memory: `{"paused": {"since": iso, "until_clear_s": int, "light": entity}|null,
"clear_since": iso|null}`.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from . import register
from .base import Ctx, Input, Link, LogLine, Outcome, Result, Timer
from .gates import present

PAUSE = "pause"


# --- Words -------------------------------------------------------------------------

def name_of(ctx: Ctx, entity: str) -> str:
    """The entity's friendly name: from the names map, else its reading, else its id."""
    name = ctx.names.get(entity)
    if name:
        return name
    r = ctx.states.get(entity)
    if r is not None and r.attrs.get("friendly_name"):
        return str(r.attrs["friendly_name"])
    return entity


def room_of(ctx: Ctx) -> str:
    return f"the {ctx.area.lower()}" if ctx.area else "the room"


def hhmm(ctx: Ctx, at: datetime) -> str:
    return at.astimezone(ctx.tz).strftime("%H:%M")


def started_line(ctx: Ctx, light: str, pause_s: int) -> LogLine:
    name = name_of(ctx, light)
    what = f"{name} turned off by hand"
    why = f"Left off until {room_of(ctx)} is empty for {pause_s} s"
    return LogLine(ctx.now, what, why, f"{what}: {why[:1].lower() + why[1:]}.",
                   (Link("light", name, "off by hand"), Link("blk", "Manual-off pause", "paused")), key=True)


def over_line(ctx: Ctx, paused: Mapping[str, Any]) -> LogLine:
    name = name_of(ctx, str(paused.get("light", "")))
    what = f"{name} back to automatic"
    why = f"{room_of(ctx)[:1].upper() + room_of(ctx)[1:]} was empty for {paused['until_clear_s']} s"
    return LogLine(ctx.now, what, why, f"{what}: {why[:1].lower() + why[1:]}.",
                   (Link("blk", "Manual-off pause", "over"),), key=True)


# --- The helpers ---------------------------------------------------------------------

def start(memory: Mapping, now: datetime, light: str, pause_s: int) -> dict:
    """The pause starts now (a light of the block turned off by hand while someone is seen)."""
    return {**memory, "paused": {"since": now.isoformat(), "until_clear_s": int(pause_s), "light": light}}


def blocks(memory: Mapping) -> bool:
    """True while paused: no automatic on."""
    return memory.get("paused") is not None


def on_clear(memory: Mapping, now: datetime, clear_since: datetime | None) -> tuple[dict, bool]:
    """Ends the pause once everything has been clear `until_clear_s`. True = it ended now."""
    paused = memory.get("paused")
    if paused is None or clear_since is None:
        return dict(memory), False
    if now - clear_since < timedelta(seconds=paused["until_clear_s"]):
        return dict(memory), False
    return {**memory, "paused": None}, True


def due(memory: Mapping, clear_since: datetime | None) -> datetime | None:
    """When the pause can end: clear since + its seconds (None = not paused or not clear)."""
    paused = memory.get("paused")
    if paused is None or clear_since is None:
        return None
    return clear_since + timedelta(seconds=paused["until_clear_s"])


def since(memory: Mapping, key: str = "clear_since") -> datetime | None:
    v = memory.get(key)
    return datetime.fromisoformat(v) if v else None


# --- The block -------------------------------------------------------------------------

class ManualOffPause:
    """Settings `{sensors: [..], lights: [..]}`; outcomes `paused` and `over`."""

    kind = "manual_off_pause"
    outcomes = ("paused", "over")

    start = staticmethod(start)
    blocks = staticmethod(blocks)
    on_clear = staticmethod(on_clear)

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset([*settings.get("sensors", ()), *settings.get("lights", ())])

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem: dict = {"paused": None, "clear_since": None, **memory}
        sensors = list(settings.get("sensors", ()))
        anyone = any(present(ctx.states.get(x), ctx.now, ctx.house) for x in sensors)
        outs: list[Outcome] = []
        lines: list[LogLine] = []
        if (inp.kind in ("trigger", "state") and inp.entity in settings.get("lights", ())
                and inp.new is not None and inp.new.state == "off" and inp.by_hand
                and ctx.house.pause and anyone and not blocks(mem)):
            mem = start(mem, ctx.now, inp.entity, ctx.house.pause_s)
            outs.append(Outcome("paused"))
            lines.append(started_line(ctx, inp.entity, ctx.house.pause_s))
        if inp.kind == "timer" and inp.timer == PAUSE and not anyone:
            paused = mem["paused"]
            mem, ended = on_clear(mem, ctx.now, since(mem))
            if ended:
                outs.append(Outcome("over"))
                lines.append(over_line(ctx, paused))
        return _settle(mem, anyone, ctx, outcomes=tuple(outs), log=tuple(lines))

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        paused = memory.get("paused")
        if paused is None:
            return {"live": "Not paused", "live_sub": ""}
        at = datetime.fromisoformat(paused["since"])
        return {"live": f"Left off by hand at {hhmm(ctx, at)}",
                "live_sub": f"back once empty for {paused['until_clear_s']} s"}


def _settle(mem: dict, anyone: bool, ctx: Ctx, **result: Any) -> Result:
    """Keep `clear_since` and the pause timer in step with who is there."""
    if anyone:
        mem["clear_since"] = None
        return Result(mem, cancel=(PAUSE,), **result)
    if mem.get("clear_since") is None:
        mem["clear_since"] = ctx.now.isoformat()
    at = due(mem, since(mem))
    if at is None:
        return Result(mem, cancel=(PAUSE,), **result)
    return Result(mem, timers=(Timer(PAUSE, at),), **result)


register(ManualOffPause())
