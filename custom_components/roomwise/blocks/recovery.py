"""Power-cycle recovery: restart a device stuck after a power glitch by power-cycling its plug. Pure module.

As the old `power_cycle_recovery` blueprint did (a voltage stabilizer that stays in protection
mode, the boiler behind it unpowered). "Stuck" = the plug is on, its power is at or below the
protection power (0 turns detection off) and the voltage is normal (when a voltage sensor is
set), for `confirm_min`. Then, when auto-recovery is on and attempts are left: the plug goes
off for `off_s`, is turned on again (up to 5 tries, 30 s apart), and power is re-checked
after `settle_min` — power above protection is "recovered" (at once, if it rises sooner),
else the next attempt follows at once, up to `max_attempts`. Attempts count until power has
been normal for `reset_after_h`. With the limit used up, a new stuck episode is reported
once (until the attempts reset); with auto-recovery off it is only logged.

The plug is never left off: `in_progress` is true from the moment the plug is switched off
until it reads on again, and every `start` (an HA restart, a reload) with `in_progress`
turns it back on first. A timer that came due while Home Assistant was down never judges
the device on start-up readings: a late `confirm` or `settle` hands over to `start`, which
waits the confirm delay again (as the blueprint did at startup).

Settings: `{device_name, plug_switch, power_sensor, voltage_sensor|None, protection_power,
confirm_min, min_voltage, max_voltage, auto_recovery, off_s, settle_min, max_attempts,
reset_after_h, notify_targets: [notify...], notify_recovered}`.
Published (`helpers()["status"]`, 0.2: the sensor that replaces the old in-progress boolean and
attempts counter): `watching`, `cycling` (a power-cycle under way: the plug off, being turned back
on, or the settle wait) or `gave up` (every attempt used and reported), with `attempts` "n of m".

Memory: `{"attempts": int, "in_progress": bool, "stuck_since": iso|null, "healthy_since":
iso|null, "reported": bool, "phase": "watching"|"off"|"on"|"settle", "tries": int}`
(`tries`: turn-ons sent in this power-on). Timers: `confirm`, `off`, `retry`, `settle`, `healthy`.

Also here, for an automation made from the Power-cycle recovery recipe that replaced an old
automation (`old_cycling`, `old_helper`, `old_cycle_longest`): the old one's in-progress helper,
which the recipe's form keeps as `in_progress_entity`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from ..model import Action, Automation
from . import register
from .base import Command, Ctx, HelperValue, Input, Link, LogLine, Result, Timer
from .pause import hhmm, name_of

DEFAULTS: Mapping[str, Any] = {
    "protection_power": 0, "confirm_min": 5, "min_voltage": 207, "max_voltage": 253,
    "auto_recovery": False, "off_s": 15, "settle_min": 3, "max_attempts": 3, "reset_after_h": 24,
    "notify_recovered": False,
}
TRIES, TRY_EVERY = 5, timedelta(seconds=30)
PHASES = ("watching", "off", "on", "settle")
RECIPE, BLOCK = "recovery", "recovery.block"  # the recipe and its block row (memory is seeded there)


def _get(settings: Mapping, key: str) -> Any:
    v = settings.get(key)
    return DEFAULTS[key] if v is None else v


def _when(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _shown(value: float) -> str:
    return f"{value:g}"


def plug_off_text(name: str) -> str:
    return f"⚠️ {name} plug is OFF and could not be turned back on. Check it now."


@dataclass(frozen=True)
class PlugWatch:
    """A plug that must come back on while its automation is off: checked every 30 s, turned
    on up to `TRIES` times; then `notice` goes to `targets` (title `name`) and `line` is logged."""

    plug: str
    targets: tuple[str, ...]
    name: str
    notice: str
    line: str


class _Step:
    """One input's worth of work: the memory as it changes and what comes out."""

    def __init__(self, settings: Mapping, memory: Mapping, ctx: Ctx):
        self.s, self.ctx = settings, ctx
        phase = memory.get("phase")
        self.mem: dict[str, Any] = {
            "attempts": int(memory.get("attempts") or 0),
            "in_progress": bool(memory.get("in_progress")),
            "stuck_since": memory.get("stuck_since"),
            "healthy_since": memory.get("healthy_since"),
            "reported": bool(memory.get("reported")),
            "phase": phase if phase in PHASES else "watching",
            "tries": int(memory.get("tries") or 0),
        }
        self.commands: list[Command] = []
        self.timers: list[Timer] = []
        self.cancel: list[str] = []
        self.log: list[LogLine] = []

    # --- readings ---------------------------------------------------------------

    @property
    def name(self) -> str:
        return str(self.s.get("device_name") or name_of(self.ctx, self.s.get("plug_switch") or ""))

    def _number(self, key: str) -> float | None:
        entity = self.s.get(key)
        r = self.ctx.states.get(entity) if entity else None
        return r.number() if r is not None else None

    def plug_on(self) -> bool:
        r = self.ctx.states.get(self.s.get("plug_switch") or "")
        return r is not None and r.state == "on"

    def power_normal(self) -> bool:
        w = self._number("power_sensor")
        return w is not None and w > float(_get(self.s, "protection_power"))

    def stuck_now(self) -> bool:
        protection = float(_get(self.s, "protection_power"))
        w = self._number("power_sensor")
        if protection <= 0 or not self.plug_on() or w is None or w > protection:
            return False
        if not self.s.get("voltage_sensor"):
            return True
        v = self._number("voltage_sensor")
        return v is not None and float(_get(self.s, "min_voltage")) <= v <= float(_get(self.s, "max_voltage"))

    def readings(self) -> str:
        def one(key: str, unit: str) -> str:
            entity = self.s.get(key)
            r = self.ctx.states.get(entity) if entity else None
            n = r.number() if r is not None else None
            return f"{_shown(n) if n is not None else (r.state if r is not None else 'unknown')} {unit}"

        parts = [one("power_sensor", "W")]
        if self.s.get("voltage_sensor"):
            parts.append(one("voltage_sensor", "V"))
        return ", ".join(parts)

    # --- out --------------------------------------------------------------------

    def say(self, message: str, why: str, key: bool = True) -> None:
        what = f"{self.name} {message}"
        chain = (Link("sensor", self.name, "recovery"),)
        self.log.append(LogLine(self.ctx.now, what, why, f"{what}.", chain, key))

    def notify(self, text: str) -> None:
        targets = tuple(self.s.get("notify_targets") or ())
        if not targets:
            return
        who = ", ".join(name_of(self.ctx, t) for t in targets)
        self.log.append(LogLine(self.ctx.now, text, f"Told {who}", f"{text}: told {who}."))
        action = Action("notify", targets, params={"title": self.name, "message": text})
        self.commands.append(Command(action, f"{self.name} recovery"))

    def switch(self, kind: str, why: str) -> None:
        self.commands.append(Command(Action(kind, (str(self.s["plug_switch"]),)), why))

    def arm(self, name: str, after: timedelta) -> None:
        self.timers.append(Timer(name, self.ctx.now + after))

    def drop(self, *names: str) -> None:
        self.cancel.extend(names)

    def result(self) -> Result:
        return Result(self.mem, commands=tuple(self.commands), timers=tuple(self.timers),
                      cancel=tuple(self.cancel), log=tuple(self.log))

    # --- watching ---------------------------------------------------------------

    def watch(self) -> None:
        """Healthy time in every phase; stuck detection only while watching."""
        if self.power_normal():
            if self.mem["healthy_since"] is None:
                self.mem["healthy_since"] = self.ctx.now.isoformat()
                self.arm("healthy", timedelta(hours=float(_get(self.s, "reset_after_h"))))
        elif self.mem["healthy_since"] is not None:
            self.mem["healthy_since"] = None
            self.drop("healthy")
        if self.mem["phase"] != "watching":
            return
        if self.mem["in_progress"] and self.plug_on():
            self.mem["in_progress"] = False  # back on after a failed turn-on (by hand, say)
        if self.stuck_now():
            if self.mem["stuck_since"] is None:
                self.mem["stuck_since"] = self.ctx.now.isoformat()
                self.arm("confirm", timedelta(minutes=float(_get(self.s, "confirm_min"))))
        elif self.mem["stuck_since"] is not None:
            self.mem["stuck_since"] = None
            self.drop("confirm")

    def confirmed(self) -> None:
        if self.mem["phase"] != "watching" or self.mem["stuck_since"] is None or not self.stuck_now():
            self.mem["stuck_since"] = None
            return
        readings, limit = self.readings(), int(_get(self.s, "max_attempts"))
        if not _get(self.s, "auto_recovery"):
            self.say(f"looks stuck ({readings}), auto-recovery is off", "Detection only: nothing is switched")
        elif self.mem["attempts"] >= limit:
            if not self.mem["reported"]:
                self.mem["reported"] = True
                self.say(f"stuck again ({readings}), attempt limit reached, no action",
                         f"{limit} attempts used; they reset after "
                         f"{_shown(float(_get(self.s, 'reset_after_h')))} h of normal power")
                self.notify(f"🛠️ {self.name} looks stuck again, but the automatic recovery limit ({limit}) "
                            "is used up. Manual inspection required.")
        else:
            self.attempt()

    # --- the cycle --------------------------------------------------------------

    def attempt(self) -> None:
        self.mem["attempts"] += 1
        self.mem.update(in_progress=True, phase="off", stuck_since=None, tries=0)
        limit = int(_get(self.s, "max_attempts"))
        self.say(f"stuck ({self.readings()}); power-cycling, attempt {self.mem['attempts']} of {limit}",
                 f"Plug off for {_shown(float(_get(self.s, 'off_s')))} s")
        self.switch("turn_off", f"{self.name} stuck: power-cycling")
        self.arm("off", timedelta(seconds=float(_get(self.s, "off_s"))))

    def turn_on(self) -> None:
        self.mem.update(phase="on", tries=self.mem["tries"] + 1)
        self.switch("turn_on", f"{self.name} power-cycle: plug back on")
        self.arm("retry", TRY_EVERY)

    def back_on(self) -> None:
        self.mem.update(in_progress=False, phase="settle", tries=0)
        self.drop("retry")
        self.arm("settle", timedelta(minutes=float(_get(self.s, "settle_min"))))

    def retry(self) -> None:
        if self.mem["phase"] != "on":
            return
        if self.plug_on():
            self.back_on()
        elif self.mem["tries"] < TRIES:
            self.turn_on()
        else:
            self.mem.update(phase="watching", tries=0)  # in_progress stays: the next start tries again
            self.say("failed to turn the plug back on", f"Tried {TRIES} times, 30 s apart")
            self.notify(plug_off_text(self.name))

    def recovered(self) -> None:
        self.mem.update(phase="watching", stuck_since=None)
        self.drop("settle")
        n = self.mem["attempts"]
        self.say(f"recovered after attempt {n} ({self.readings()})", "Power is back above the protection power")
        if _get(self.s, "notify_recovered"):
            self.notify(f"✅ {self.name} recovered after power-cycle (attempt {n})")

    def settled(self) -> None:
        if self.mem["phase"] != "settle":
            return
        if self.power_normal():
            self.recovered()
            return
        limit = int(_get(self.s, "max_attempts"))
        if self.mem["attempts"] < limit:
            self.attempt()
            return
        self.mem.update(phase="watching", stuck_since=self.ctx.now.isoformat(), reported=True)
        self.say(f"still stuck after {limit} attempts ({self.readings()}), automatic recovery stopped",
                 "Manual inspection required")
        self.notify(f"🛠️ {self.name}: still stuck after {limit} power-cycles. Manual inspection required. "
                    "Automatic recovery is paused until power is normal for the reset period.")

    def healthy(self) -> None:
        if not self.power_normal():
            return
        if self.mem["attempts"] > 0:
            self.say("power normal for a full reset period, attempts counter reset",
                     f"{_shown(float(_get(self.s, 'reset_after_h')))} h of normal power")
        self.mem.update(attempts=0, reported=False)

    # --- start ------------------------------------------------------------------

    def started(self) -> None:
        if self.mem["in_progress"] and self.mem["phase"] == "watching" and self.plug_on():
            self.mem["in_progress"] = False  # no cycle running and the plug is on: nothing to restore
        if self.mem["in_progress"]:
            self.drop("off", "settle", "confirm")
            self.mem.update(stuck_since=None, tries=0)
            self.say("power-cycle interrupted by Home Assistant restart, turning plug back on",
                     "The plug is never left off")
            self.turn_on()
            return
        if self.mem["phase"] in ("settle", "off", "on"):
            self.drop("settle", "off", "retry")
            self.mem.update(phase="watching", tries=0)
        # Wait the confirm delay again: start-up readings settle first (the blueprint did the same).
        self.mem["stuck_since"] = None
        self.drop("confirm")
        healthy = _when(self.mem["healthy_since"])
        if healthy is not None and self.power_normal():
            due = healthy + timedelta(hours=float(_get(self.s, "reset_after_h")))
            self.timers.append(Timer("healthy", max(due, self.ctx.now)))
        self.watch()


class Recovery:
    kind = "power_cycle"
    outcomes: tuple[str, ...] = ()

    def watches(self, settings: Mapping) -> frozenset[str]:
        keys = ("plug_switch", "power_sensor", "voltage_sensor")
        return frozenset(str(settings[k]) for k in keys if settings.get(k))

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        w = _Step(settings, memory, ctx)
        if not settings.get("plug_switch") or not settings.get("power_sensor"):
            return w.result()
        if inp.kind in ("trigger", "state"):
            if (w.mem["in_progress"] and w.mem["phase"] != "off" and inp.entity == settings["plug_switch"]
                    and inp.old is not None and str(inp.old.state).lower() in ("unavailable", "unknown")
                    and inp.new is not None and inp.new.state == "off"):
                # back from unavailable, still off: one more turn-on (it may have missed the last)
                w.switch("turn_on", f"{w.name} plug back, still off: on again")
            if w.mem["phase"] == "on" and inp.entity == settings["plug_switch"] and w.plug_on():
                w.back_on()
            elif w.mem["phase"] == "settle" and w.power_normal():
                w.recovered()
            w.watch()
        elif inp.kind == "start":
            w.started()
        elif inp.kind == "timer":
            if inp.late and inp.timer in ("confirm", "settle"):
                # judged at `start` instead: readings right after a restart are not to be trusted
                if inp.timer == "settle":
                    w.mem.update(phase="watching")
                w.mem["stuck_since"] = None
            elif inp.timer == "confirm":
                w.confirmed()
            elif inp.timer == "off" and w.mem["phase"] == "off":
                w.turn_on()
            elif inp.timer == "retry":
                w.retry()
            elif inp.timer == "settle":
                w.settled()
            elif inp.timer == "healthy":
                w.healthy()
        return w.result()

    def stop(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Switched off or paused: its timers go, so a cycle in progress turns the plug back on now.
        `in_progress` stays until the plug is seen on (at the next start): a turn-on that fails
        here is tried again then."""
        w = _Step(settings, memory, ctx)
        if w.mem["in_progress"] and settings.get("plug_switch"):
            w.say("power-cycle stopped by switching off, turning plug back on", "The plug is never left off")
            w.switch("turn_on", f"{w.name} power-cycle stopped: plug back on")
        w.mem.update(phase="watching", stuck_since=None, tries=0)
        return w.result()

    def switched_on(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Just switched on: as at a start (an in-progress cycle turns the plug back on first)."""
        w = _Step(settings, memory, ctx)
        if settings.get("plug_switch") and settings.get("power_sensor"):
            w.started()
        return w.result()

    def plug_watch(self, settings: Mapping, memory: Mapping) -> PlugWatch | None:
        """What the coordinator keeps checking after a stop left `in_progress` set (the
        automation is off, so nothing else is watching the plug)."""
        if not memory.get("in_progress") or not settings.get("plug_switch"):
            return None
        name = str(settings.get("device_name") or settings["plug_switch"])
        return PlugWatch(str(settings["plug_switch"]), tuple(settings.get("notify_targets") or ()), name,
                         plug_off_text(name), f"{name} failed to turn the plug back on")

    def helpers(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, HelperValue]:
        w = _Step(settings, memory, ctx)
        m, limit = w.mem, int(_get(settings, "max_attempts"))
        if m["phase"] in ("off", "on", "settle") or m["in_progress"]:
            status = "cycling"
        elif m["attempts"] >= limit and m["reported"]:
            status = "gave up"
        else:
            status = "watching"
        return {"status": HelperValue(status, {"attempts": f"{m['attempts']} of {limit}"})}

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        w = _Step(settings, memory, ctx)
        m, name = w.mem, w.name
        limit, reset_h = int(_get(settings, "max_attempts")), _shown(float(_get(settings, "reset_after_h")))
        attempt = f"attempt {m['attempts']} of {limit}"
        if m["phase"] == "off":
            return {"live": f"Power-cycling · {attempt}", "live_sub": f"Plug off for {_shown(float(_get(settings, 'off_s')))} s"}
        if m["phase"] == "on":
            return {"live": f"Power-cycling · {attempt}", "live_sub": "Turning the plug back on"}
        if m["phase"] == "settle":
            return {"live": f"Checking · {attempt}",
                    "live_sub": f"Waiting {_shown(float(_get(settings, 'settle_min')))} min for {name} to start"}
        if m["in_progress"] and not w.plug_on():
            return {"live": "Plug is off", "live_sub": "Could not turn it back on: check it now"}
        if m["attempts"] >= limit and m["reported"]:
            return {"live": f"Limit reached · {limit} attempts",
                    "live_sub": f"Manual inspection required; attempts reset after {reset_h} h of normal power"}
        stuck = _when(m["stuck_since"])
        if stuck is not None:
            if not _get(settings, "auto_recovery"):
                return {"live": f"Looks stuck since {hhmm(ctx, stuck)}", "live_sub": "Auto-recovery is off: nothing is switched"}
            at = stuck + timedelta(minutes=float(_get(settings, "confirm_min")))
            return {"live": f"Looks stuck since {hhmm(ctx, stuck)}", "live_sub": f"Power-cycles at {hhmm(ctx, at)} if it stays so"}
        n = m["attempts"]
        text = "Normal" if n == 0 else f"Normal · {n} attempt{'s' if n != 1 else ''} in the last {reset_h} h"
        sub = (f"Power-cycles {name} if it looks stuck" if _get(settings, "auto_recovery")
               else f"Watches {name}; auto-recovery is off")
        return {"live": text, "live_sub": sub}


register(Recovery())


# --- An imported recovery and the old automation it replaced ----------------------------------

def old_helper(a: Automation) -> str | None:
    """The old automation's in-progress helper an imported recovery keeps, if any."""
    if a.recipe is None or a.recipe.id != RECIPE:
        return None
    helper = a.recipe.form.get("in_progress_entity")
    return str(helper) if helper else None


def old_cycling(a: Automation, state_of: Callable[[str], str | None]) -> bool:
    """An imported recovery whose old automation's in-progress helper is on: the old one is
    (or was, when it stopped) in the middle of a power-cycle."""
    helper = old_helper(a)
    return helper is not None and state_of(helper) == "on"


def old_cycle_longest(a: Automation) -> timedelta:
    """The longest one run of the old automation keeps its helper on: its off window, 5 turn-ons
    30 s apart, a 2 min margin, and at least 10 min. A helper on for longer was left on by the
    old one's failure path (it never clears it), not by a run still going."""
    off_s = float(_get(a.recipe.form if a.recipe is not None else {}, "off_s"))
    return max(timedelta(seconds=off_s) + TRIES * TRY_EVERY + timedelta(minutes=2), timedelta(minutes=10))
