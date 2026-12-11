"""Clear the air, and the general countdown after an event. Pure module.

`ClearTheAir` (the Steps add-menu's "Clear the air": a countdown that starts when a light
goes off, or something else happens). A fan turned on **by hand** clears the air:

- the room's light on when the fan starts, or coming on while it runs: the count starts
  at the start event (default: the light going off);
- the light on again while counting: `on_light_back = "cancel"` waits for the next start
  event, `"restart"` starts the count again from that moment;
- the light never on (the bathroom by day): the count runs from the fan's start;
- at most `max_s` from the fan's start, whatever happens (outcome "at_most");
- the fan turned off ends the run quietly (no outcome, no line).

Settings: `{fan, light, name?, after_s: 900, max_s: 3600, start_event: Trigger|dict|None,
on_light_back: "cancel"|"restart"}`. Memory: `{"fan_on": iso|null, "light_seen": bool,
"ends": iso|null, "from": "fan"|"event"|"light_back"|null, "by_hand": bool|null}` (`from`:
what the count runs from, for the words; `by_hand`: whether that change was by hand, for
"Started by"). Timers `end` (outcome "done") and `max`.

Only the light turning on from off counts as it coming (back) on — not a light coming
back from unavailable. Waiting for the light at a restart, a light that now reads off
went off while Home Assistant was down: the count starts then.

The fan's off rule (`blocks/fan.py`) reuses it whole: `step` and `live` are pure, so it
feeds this block its own sub-memory; a real rise hands over by dropping that memory
(`IDLE`) and cancelling `TIMERS`.

`CountdownAfterEvent` (kind "countdown"): `{start: Trigger, after_s: 600, stop: Trigger|null,
restart: Trigger|null}` (10 min: the old "Fan after event" default); memory `{"ends": iso|null}`; timer `end` → "done".
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from ..model import Trigger, _flat_from
from . import register
from .base import Ctx, Input, Link, LogLine, Outcome, Result, Timer
from .pause import hhmm, name_of

END, MAX = "end", "max"
TIMERS = (END, MAX)
IDLE: Mapping[str, Any] = {"fan_on": None, "light_seen": False, "ends": None, "from": None, "by_hand": None}


# --- Triggers ------------------------------------------------------------------------

def as_trigger(t: Trigger | Mapping | None) -> Trigger | None:
    """A setting's trigger: a `Trigger`, or its stored dict."""
    if t is None or isinstance(t, Trigger):
        return t
    return _flat_from(Trigger, t)


def fires(t: Trigger | None, inp: Input) -> bool:
    """A `state` trigger matching a state change (to/from, and by hand when it asks)."""
    if t is None or t.kind != "state" or inp.kind not in ("trigger", "state"):
        return False
    if inp.entity != t.entity or inp.new is None:
        return False
    if t.to is not None and not _is(inp.new.state, t.to):
        return False
    if t.from_ is not None and (inp.old is None or not _is(inp.old.state, t.from_)):
        return False
    return t.by_hand is None or bool(t.by_hand) == inp.by_hand


def _is(value: Any, wanted: Any) -> bool:
    return value in wanted if isinstance(wanted, (list, tuple, set, frozenset)) else value == wanted


_VERBS = {"off": ("went off", "goes off", "going off"), "on": ("came on", "comes on", "coming on")}


def _went(state: Any, past: bool = True, ing: bool = False) -> str:
    """"went off" / "goes off" / "going off", "came on" / …, else "changed" / "changes" / "changing"."""
    verbs = _VERBS.get(state, ("changed", "changes", "changing"))
    return verbs[2] if ing else verbs[0] if past else verbs[1]


def _min(seconds: float) -> str:
    return f"{round(seconds / 60, 1):g}"


def turned(inp: Input, to: str) -> bool:
    """The entity changed to `to` (from anything else)."""
    return (inp.new is not None and inp.new.state == to
            and (inp.old is None or inp.old.state != to))


def _at(v: str | None) -> datetime | None:
    return datetime.fromisoformat(v) if v else None


# --- Clear the air ---------------------------------------------------------------------

class ClearTheAir:
    kind = "clear_air"
    outcomes: tuple[str, ...] = ("done", "at_most")

    def watches(self, settings: Mapping) -> frozenset[str]:
        ev = self._event(settings)
        return frozenset(e for e in (settings.get("fan"), settings.get("light"), ev.entity if ev else None) if e)

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = {**IDLE, **{k: memory.get(k) for k in IDLE if k in memory}}
        mem["light_seen"] = bool(mem["light_seen"])
        running = mem["fan_on"] is not None
        fan, light = settings.get("fan"), settings.get("light")

        if inp.kind == "start":
            if not running:
                return Result(mem)
            r = ctx.states.get(fan or "")
            if r is not None and r.state == "off":  # turned off while Home Assistant was down
                return Result(dict(IDLE), cancel=TIMERS)
            lamp = ctx.states.get(light or "")
            if (not mem["ends"] and mem["light_seen"] and lamp is not None and lamp.state == "off"
                    and self._light_is_the_event(settings)):  # it went off while Home Assistant was down
                counted = self._count(settings, mem, ctx, "event", light, "off", None)
                return Result(counted.memory, timers=self._armed(settings, counted.memory), log=counted.log)
            return Result(mem, timers=self._armed(settings, mem))

        if inp.kind == "timer":
            if not running or inp.timer not in TIMERS:
                return Result(mem)
            if inp.timer == END:
                line = self._done_line(settings, mem, ctx)
                return Result(dict(IDLE), outcomes=(Outcome("done"),), cancel=(MAX,), log=(line,))
            line = self._limit_line(settings, mem, ctx)
            return Result(dict(IDLE), outcomes=(Outcome("at_most"),), cancel=(END,), log=(line,))

        if inp.kind not in ("trigger", "state") or inp.new is None:
            return Result(mem)

        if inp.entity == fan:
            if running and turned(inp, "off"):
                return Result(dict(IDLE), cancel=TIMERS)  # quietly
            if not running and turned(inp, "on") and inp.by_hand:
                return self._begin(settings, ctx)
            return Result(mem)

        if not running:
            return Result(mem)
        if fires(self._event(settings), inp):
            return self._count(settings, mem, ctx, "event", inp.entity, inp.new.state, inp.by_hand)
        if inp.entity == light and light and inp.new.state == "on" and inp.old is not None and inp.old.state == "off":
            seen_before = mem["light_seen"]
            mem["light_seen"] = True
            if seen_before and mem["ends"] and settings.get("on_light_back") == "restart":
                return self._count(settings, mem, ctx, "light_back", light, "on", inp.by_hand)
            if mem["ends"]:
                return Result({**mem, "ends": None, "from": None}, cancel=(END,))
        return Result(mem)

    # ---- the run --------------------------------------------------------------------------

    def _begin(self, settings: Mapping, ctx: Ctx) -> Result:
        light = settings.get("light")
        r = ctx.states.get(light or "")
        lit = r is not None and r.state == "on"
        mem = {**IDLE, "fan_on": ctx.now.isoformat(), "light_seen": lit}
        if not lit:
            mem.update(ends=(ctx.now + timedelta(seconds=_after(settings))).isoformat(), **{"from": "fan"})
        sentence = (f"The fan was turned on by hand, so it is clearing the air: off "
                    f"{_min(_after(settings))} min after {self._event_words(settings, ctx, past=False)}"
                    + ("" if lit else " — the light is off, so counted from now")
                    + f", at most {_min(_max(settings))} min.")
        line = LogLine(ctx.now, "Turned on by hand", "Humidity didn’t rise", sentence,
                       (Link("light", self._fan_name(settings, ctx), "on by hand"),
                        Link("blk", "Clear the air", f"{_min(_after(settings))} min")), key=True)
        return Result(mem, timers=self._armed(settings, mem), log=(line,))

    def _count(self, settings: Mapping, mem: dict, ctx: Ctx, source: str, entity: str | None, state: str,
               by_hand: bool | None) -> Result:
        ends = ctx.now + timedelta(seconds=_after(settings))
        mem = {**mem, "ends": ends.isoformat(), "from": source, "by_hand": by_hand}
        name = name_of(ctx, entity or "")
        what = f"Clearing the air · {_min(_after(settings))} min"
        why = f"{name} {_went(state, past=True)}"
        back = ("the light coming back on would start it again" if settings.get("on_light_back") == "restart"
                else "the light coming back on would make it wait")
        sentence = (f"The fan was turned on by hand and the humidity didn’t rise, so it is clearing the air. "
                    f"The {name} {_went(state, ing=True)}"
                    f" at {hhmm(ctx, ctx.now)} started its {_min(_after(settings))} min countdown"
                    + (f"; {back}." if settings.get("light") else "."))
        line = LogLine(ctx.now, what, why, sentence,
                       (Link("light" if entity == settings.get("light") else "sensor", name,
                             f"{state} {hhmm(ctx, ctx.now)}"),
                        Link("cond", self._fan_name(settings, ctx), "on by hand · no rise"),
                        Link("blk", "Clear the air", f"{_min(_after(settings))} min"),
                        Link("light", f"{self._fan_name(settings, ctx)} off", f"at {hhmm(ctx, ends)}")), key=True)
        return Result(mem, timers=(Timer(END, ends),), log=(line,))

    def _armed(self, settings: Mapping, mem: Mapping) -> tuple[Timer, ...]:
        out = [Timer(MAX, _at(mem["fan_on"]) + timedelta(seconds=_max(settings)))]
        if mem.get("ends"):
            out.insert(0, Timer(END, _at(mem["ends"])))
        return tuple(out)

    # ---- words ----------------------------------------------------------------------------

    @staticmethod
    def _event(settings: Mapping) -> Trigger | None:
        """The start event: the setting, else the light turning off."""
        ev = as_trigger(settings.get("start_event"))
        if ev is None and settings.get("light"):
            ev = Trigger("state", entity=settings["light"], to="off", from_="on")
        return ev

    def _light_is_the_event(self, settings: Mapping) -> bool:
        ev = self._event(settings)
        return ev is not None and ev.entity == settings.get("light") and ev.to == "off"

    def _event_words(self, settings: Mapping, ctx: Ctx, past: bool) -> str:
        ev = self._event(settings)
        if ev is None:
            return "the fan started"
        if ev.entity == settings.get("light"):
            return f"the light {_went(ev.to, past)}"
        return f"{name_of(ctx, ev.entity or '')} {_went(ev.to, past)}"

    @staticmethod
    def _fan_name(settings: Mapping, ctx: Ctx) -> str:
        return str(settings.get("name") or name_of(ctx, settings.get("fan") or "") or "Fan")

    def _from_words(self, settings: Mapping, mem: Mapping, ctx: Ctx) -> str:
        source = mem.get("from")
        if source == "fan":
            return "the fan started"
        if source == "light_back":
            return "the light came back on"
        return self._event_words(settings, ctx, past=True)

    def _done_line(self, settings: Mapping, mem: Mapping, ctx: Ctx) -> LogLine:
        why = f"{_min(_after(settings))} min after {self._from_words(settings, mem, ctx)}"
        return LogLine(ctx.now, "Off · cleared the air", why,
                       f"The fan cleared the air: off {why}.",
                       (Link("blk", "Clear the air", f"{_min(_after(settings))} min"),
                        Link("light", f"{self._fan_name(settings, ctx)} off", hhmm(ctx, ctx.now))), key=True)

    def _limit_line(self, settings: Mapping, mem: Mapping, ctx: Ctx) -> LogLine:
        limit = _min(_max(settings))
        fan_on = hhmm(ctx, _at(mem["fan_on"]))
        return LogLine(ctx.now, f"{self._fan_name(settings, ctx)} off · {limit} min limit",
                       "Turned on by hand, humidity never rose",
                       f"The fan was turned on by hand at {fan_on} and the humidity never rose, so only the "
                       f"time limit applied: off after {limit} min.",
                       (Link("light", self._fan_name(settings, ctx), f"on by hand {fan_on}"),
                        Link("cond no", "Humidity rise", "none"),
                        Link("blk", f"At most {limit} min", "")), key=True)

    # ---- what the card shows -----------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        fan_on = _at(memory.get("fan_on"))
        if fan_on is None:
            return {"live": "Off", "live_sub": f"Turned on by hand → off {_min(_after(settings))} min after "
                                               f"{self._event_words(settings, ctx, past=False)}"}
        ends = _at(memory.get("ends"))
        if ends is None:  # waiting for the start event
            return {"live": "Clearing the air", "hero": "Clearing the air",
                    "live_sub": f"{_min(_after(settings))} min after {self._event_words(settings, ctx, past=False)}"
                                f" · at most {_min(_max(settings))} min",
                    "hero_sub": f"Fan on since {hhmm(ctx, fan_on)} · off at {hhmm(ctx, self._max_at(settings, fan_on))}"
                                " at the latest",
                    "facts": self._facts(settings, memory, fan_on, ctx)}
        left = max(0, math.ceil((ends - ctx.now).total_seconds() / 60))
        since = hhmm(ctx, ends - timedelta(seconds=_after(settings)))
        label = {"fan": "Fan on", "light_back": "Light back on"}.get(memory.get("from") or "", "")
        if not label:
            ev = self._event(settings)
            label = (f"Light {ev.to}" if ev is not None and ev.entity == settings.get("light")
                     else "Counting since")
        return {"live": f"Clearing the air · {left} min left",
                "live_sub": f"{label} {since} · fan off at {hhmm(ctx, ends)}",
                "hero": "Clearing the air",
                "hero_sub": f"{label} {since} · {left} min left · off at {hhmm(ctx, ends)}",
                "facts": self._facts(settings, memory, fan_on, ctx)}

    @staticmethod
    def _max_at(settings: Mapping, fan_on: datetime) -> datetime:
        return fan_on + timedelta(seconds=_max(settings))

    def _facts(self, settings: Mapping, memory: Mapping, fan_on: datetime, ctx: Ctx) -> tuple[tuple[str, str], ...]:
        back = ("the countdown starts again" if settings.get("on_light_back") == "restart"
                else "the countdown stops")
        facts = (("Fan", f"on since {hhmm(ctx, fan_on)}"), ("If the light comes back on", back))
        started = self._started_by(settings, memory, ctx)
        return ((("Started by", started),) if started else ()) + facts

    def _started_by(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> str | None:
        """As drawn: "Toilet LED turned off by hand, 01:04" — while a count runs from an event."""
        ends, source = _at(memory.get("ends")), memory.get("from")
        if ends is None or source not in ("event", "light_back"):
            return None
        if source == "light_back":
            entity, state = settings.get("light"), "on"
        else:
            ev = self._event(settings)
            entity, state = (ev.entity, ev.to) if ev is not None else (None, None)
        how = {True: " by hand", False: " by Roomwise"}.get(memory.get("by_hand"), "")
        verb = {"off": "turned off", "on": "turned on"}.get(state, "changed")
        since = hhmm(ctx, ends - timedelta(seconds=_after(settings)))
        return f"{name_of(ctx, entity or '')} {verb}{how}, {since}"


def _after(settings: Mapping) -> int:
    return int(settings.get("after_s") or 900)


def _max(settings: Mapping) -> int:
    return int(settings.get("max_s") or 3600)


# --- Countdown after event -------------------------------------------------------------------

class CountdownAfterEvent:
    kind = "countdown"
    outcomes: tuple[str, ...] = ("done",)

    def watches(self, settings: Mapping) -> frozenset[str]:
        ts = (as_trigger(settings.get(k)) for k in ("start", "stop", "restart"))
        return frozenset(t.entity for t in ts if t is not None and t.entity)

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        ends = _at(memory.get("ends"))
        mem = {"ends": memory.get("ends")}
        after = _countdown_s(settings)
        if inp.kind == "start":
            return Result(mem, timers=(Timer(END, ends),) if ends else ())
        if inp.kind == "timer":
            if inp.timer != END or ends is None:
                return Result(mem)
            line = LogLine(ctx.now, "Countdown over", f"{_min(after)} min", f"The {_min(after)} min countdown is over.",
                           (Link("blk", "Countdown", "done"),), key=True)
            return Result({"ends": None}, outcomes=(Outcome("done"),), log=(line,))
        if ends is not None:
            if fires(as_trigger(settings.get("stop")), inp):
                return Result({"ends": None}, cancel=(END,), log=(self._line(ctx, inp, "Countdown stopped", after),))
            if fires(as_trigger(settings.get("restart")), inp):
                return self._count(ctx, inp, after, "Countdown again")
            return Result(mem)
        if fires(as_trigger(settings.get("start")), inp):
            return self._count(ctx, inp, after, "Countdown")
        return Result(mem)

    def _count(self, ctx: Ctx, inp: Input, after: int, what: str) -> Result:
        ends = ctx.now + timedelta(seconds=after)
        return Result({"ends": ends.isoformat()}, timers=(Timer(END, ends),),
                      log=(self._line(ctx, inp, f"{what} · {_min(after)} min", after, ends),))

    @staticmethod
    def _line(ctx: Ctx, inp: Input, what: str, after: int, ends: datetime | None = None) -> LogLine:
        name = name_of(ctx, inp.entity or "")
        why = f"{name} {_went(inp.new.state if inp.new else None, past=True)}"
        tail = f": done at {hhmm(ctx, ends)}" if ends else ""
        return LogLine(ctx.now, what, why, f"{why}{tail}.",
                       (Link("sensor", name, inp.new.state if inp.new else ""), Link("blk", "Countdown", what)), key=True)

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        ends = _at(memory.get("ends"))
        if ends is None:
            return {"live": "Waiting", "live_sub": f"{_min(_countdown_s(settings))} min after it starts"}
        left = max(0, math.ceil((ends - ctx.now).total_seconds() / 60))
        return {"live": f"{left} min left", "live_sub": f"done at {hhmm(ctx, ends)}"}


def _countdown_s(settings: Mapping) -> int:
    v = settings.get("after_s")
    return 600 if v is None else int(v)


register(ClearTheAir())
register(CountdownAfterEvent())
