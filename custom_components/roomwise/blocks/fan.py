"""The fan's off rule: one per fan, the off side of the Fan recipe. Pure module.

How the fan came on decides how it goes off:

- **a rise** (or the level reached) — the humidity rule: off when the humidity is back to
  where it was before the rise plus the margin (`humidity.ends`), outcome "rise";
- **by hand** with no real rise — clear the air (`countdown.ClearTheAir`, fed its own
  memory under `"clear"`): off after the light goes off, outcome "by_hand". A real rise
  meanwhile — at least the hand-over threshold within its window, the baseline from
  before that rise — or the humidity reaching the level (the baseline the lowest reading
  kept, as `HumidityBaseline`; not again after a time-limit stop until it drops below)
  hands over to the humidity rule. Smaller changes (a person in a small room) are
  ignored. A fan turned on by hand during a real rise, or at or above the level, starts
  on the humidity rule straight away;
- at most `max_s` whatever the rule (outcome "at_most"), counted from when the fan came
  on — a hand-over keeps that moment (`started` = the by-hand start), so the card's
  "On N min" counts from it too.

The block itself turns nothing on: the recipe's THEN row does, and only on a `rise` or
`level` trigger. Those triggers are the block's to match (`matches`): one fires when this
reading starts a humidity run from idle — the very decision `step` takes. The fan turned
off ends any run quietly. The humidity words, Activity lines and card are
`blocks/humidity.py`'s, the clear-the-air ones `ClearTheAir`'s; a line says which rule ended
the run.

Settings: `{fan, humidity, light, name, auto_rise_by: 8, auto_within_s: 600, auto_level: 75,
by_hand: true, margin: 5, after_s: 900, max_s: 3600, handover_by: null, handover_within_s:
null, start_event: null, on_light_back: "cancel"}` (`auto_rise_by`/`auto_level` 0 = off;
`handover_by: null` = the automatic rise, 8 % when that is off; `start_event: null` = the
light turns off; `name`: the automation's, for the log). Memory: `{"rule":
"humidity"|"clear_air"|null, "baseline", "started", "samples", "level_wait", "why",
"clear": {…}}` (`why`: how the humidity run began, for the card). Timers: `max` (either
rule) and `end` (clear the air), bare under this row's id.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from ..model import Trigger
from . import register
from .base import Ctx, Input, Outcome, Result, Timer
from .countdown import IDLE, TIMERS, ClearTheAir, turned
from .humidity import (
    MAX,
    Sample,
    _pct,
    add_sample,
    by_of,
    ends,
    handover_entry,
    idle_live,
    keep_s,
    level_of,
    limit_entry,
    lowest,
    margin_of,
    off_entry,
    on_entry,
    reached,
    rise,
    rise_minutes,
    running_live,
    samples_of,
    stored,
    until_of,
    value_now,
    within_of,
)
from .pause import hhmm

HUMIDITY, CLEAR_AIR = "humidity", "clear_air"
_CLEAR = ClearTheAir()
_OUTCOME = {"done": "by_hand", "at_most": "at_most"}


# --- Settings, as each part reads them ----------------------------------------------------

def _hum(settings: Mapping) -> dict:
    """The humidity rule's settings (the automatic start's rise)."""
    return {"humidity": settings.get("humidity"), "name": settings.get("name"),
            "by": settings.get("auto_rise_by"), "within_s": settings.get("auto_within_s"),
            "level": settings.get("auto_level"), "margin": settings.get("margin"), "max_s": settings.get("max_s")}


def _handover(settings: Mapping) -> dict:
    """The hand-over's rise: its own threshold, else the automatic rise's (8 % when that is off)."""
    hum = _hum(settings)
    by = settings.get("handover_by")
    if by is None:
        by = hum["by"] or None  # None: by_of's 8 %
    within = settings.get("handover_within_s")
    return {**hum, "by": by, "within_s": within if within is not None else hum["within_s"]}


def _clear(settings: Mapping) -> dict:
    return {k: settings.get(k) for k in ("fan", "light", "name", "after_s", "max_s", "start_event", "on_light_back")}


def _by_hand_on(settings: Mapping) -> bool:
    return settings.get("by_hand") is not False


def _kept(settings: Mapping) -> int:
    return keep_s(_hum(settings), within_of(_handover(settings)))


# --- Memory ---------------------------------------------------------------------------------

def _mem(memory: Mapping) -> dict:
    return {"rule": memory.get("rule"), "baseline": memory.get("baseline"), "started": memory.get("started"),
            "samples": list(memory.get("samples") or ()), "level_wait": bool(memory.get("level_wait")),
            "why": memory.get("why"), "clear": {**IDLE, **dict(memory.get("clear") or {})}}


def _idle(mem: Mapping) -> dict:
    """No run: the readings and the level's wait stay."""
    return {**mem, "rule": None, "baseline": None, "started": None, "why": None, "clear": dict(IDLE)}


def _rose_why(baseline: float, value: float, minutes: int | None) -> str:
    if minutes is None:
        return f"humidity reached {_pct(value)} %"
    return f"humidity rose {_pct(baseline)} → {_pct(value)} % in {minutes} min"


class FanOffRule:
    kind = "fan_rule"
    outcomes: tuple[str, ...] = ("rise", "by_hand", "at_most")

    def watches(self, settings: Mapping) -> frozenset[str]:
        hum = settings.get("humidity")
        return _CLEAR.watches(_clear(settings)) | frozenset(e for e in (hum,) if e)

    # ---- the lane's rise / level triggers ------------------------------------------------------

    def matches(self, settings: Mapping, memory: Mapping, trigger: Trigger, inp: Input, ctx: Ctx) -> bool:
        """A `rise` or `level` trigger fires when this reading starts a humidity run from idle."""
        if trigger.kind not in ("rise", "level") or not settings.get("humidity"):
            return False
        if inp.entity != settings["humidity"] or inp.new is None:
            return False
        value = inp.new.number()
        mem = _mem(memory)
        if value is None or mem["rule"] is not None:
            return False
        samples = add_sample(samples_of(mem), Sample(ctx.now, value), _kept(settings))
        wait = mem["level_wait"] and reached(samples, level_of(_hum(settings)))
        return self._auto(settings, samples, wait, ctx.now)[0] == trigger.kind

    @staticmethod
    def _auto(settings: Mapping, samples: tuple[Sample, ...], level_wait: bool,
              now: datetime) -> tuple[str | None, float | None, int | None]:
        """("rise" | "level" | None, the baseline, the rise's minutes) for the automatic start."""
        hum = _hum(settings)
        rose, baseline = rise(samples, now, by_of(hum), within_of(hum))
        if rose:
            return "rise", baseline, rise_minutes(samples, now, within_of(hum))
        if reached(samples, level_of(hum)) and not level_wait:
            return "level", lowest(samples), None
        return None, None, None

    # ---- one input ----------------------------------------------------------------------------

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = _mem(memory)
        rule = mem["rule"]
        fan = settings.get("fan")

        if inp.kind == "start":
            if rule is None:
                return Result(mem)
            r = ctx.states.get(fan or "")
            if r is not None and r.state == "off":  # turned off while Home Assistant was down
                return Result(_idle(mem), cancel=TIMERS)
            if rule == CLEAR_AIR:
                return self._clear_step(settings, mem, inp, ctx)
            return Result(mem, timers=(Timer(MAX, until_of(_hum(settings), mem)),))

        if inp.kind == "timer":
            if rule == CLEAR_AIR:
                return self._clear_step(settings, mem, inp, ctx)
            if rule == HUMIDITY and inp.timer == MAX:
                hum = _hum(settings)
                line = limit_entry(hum, ctx, value_now(hum, mem, ctx))
                # still at or above the level: reaching it again needs a drop below it first
                wait = reached(samples_of(mem), level_of(hum))
                return Result({**_idle(mem), "level_wait": wait}, outcomes=(Outcome("at_most"),), log=(line,))
            return Result(mem)

        if inp.kind not in ("trigger", "state") or inp.new is None:
            return Result(mem)
        if settings.get("humidity") and inp.entity == settings["humidity"]:
            return self._reading(settings, mem, inp, ctx)
        if inp.entity == fan:
            if rule is not None and turned(inp, "off"):
                return Result(_idle(mem), cancel=TIMERS)  # quietly
            if rule is None and turned(inp, "on") and inp.by_hand and _by_hand_on(settings):
                return self._by_hand(settings, mem, inp, ctx)
            return Result(mem)
        if rule == CLEAR_AIR:  # the light, the start event
            return self._clear_step(settings, mem, inp, ctx)
        return Result(mem)

    def _reading(self, settings: Mapping, mem: dict, inp: Input, ctx: Ctx) -> Result:
        value = inp.new.number()
        if value is None:
            return Result(mem)  # unavailable: only the time limit can end a run now
        hum = _hum(settings)
        samples = add_sample(samples_of(mem), Sample(ctx.now, value), _kept(settings))
        mem["samples"] = stored(samples)
        if mem["level_wait"] and not reached(samples, level_of(hum)):
            mem["level_wait"] = False

        if mem["rule"] == HUMIDITY:
            if not ends(value, mem["baseline"], margin_of(hum), level_of(hum)):
                return Result(mem)
            line = off_entry(hum, ctx, value, mem["baseline"])
            return Result(_idle(mem), outcomes=(Outcome("rise"),), cancel=(MAX,), log=(line,))

        if mem["rule"] == CLEAR_AIR:
            real = self._real(settings, samples, mem["level_wait"], ctx.now)
            if real is None:
                return Result(mem)
            baseline, minutes = real
            fan_on = datetime.fromisoformat(mem["clear"]["fan_on"])  # the limit counts from the fan's start
            started = self._humidity_run(settings, mem, baseline, value, minutes, fan_on)
            until = until_of(hum, started)
            line = handover_entry(_handover(settings), ctx, baseline, value, minutes, until)
            return Result(started, cancel=TIMERS, timers=(Timer(MAX, until),), log=(line,))

        kind, baseline, minutes = self._auto(settings, samples, mem["level_wait"], ctx.now)
        if kind is None:
            return Result(mem)
        started = self._humidity_run(settings, mem, baseline, value, minutes, ctx.now)
        until = until_of(hum, started)
        return Result(started, timers=(Timer(MAX, until),), log=(on_entry(hum, ctx, baseline, value, minutes, until),))

    def _by_hand(self, settings: Mapping, mem: dict, inp: Input, ctx: Ctx) -> Result:
        """Turned on by hand: clear the air — unless the humidity is rising for real, or at or
        above the level, right now."""
        samples = samples_of(mem)
        real = self._real(settings, samples, mem["level_wait"], ctx.now) if settings.get("humidity") else None
        if real is None:
            return self._clear_step(settings, mem, inp, ctx)
        baseline, minutes = real
        value = samples[-1].value
        started = self._humidity_run(settings, mem, baseline, value, minutes, ctx.now)
        until = until_of(_hum(settings), started)
        return Result(started, timers=(Timer(MAX, until),),
                      log=(on_entry(_handover(settings), ctx, baseline, value, minutes, until),))

    @staticmethod
    def _real(settings: Mapping, samples: tuple[Sample, ...], level_wait: bool,
              now: datetime) -> tuple[float, int | None] | None:
        """What hands a by-hand run to the humidity rule: (the baseline, the rise's minutes) for a
        real rise (the hand-over threshold), (the lowest reading kept, None) for the level reached."""
        hand = _handover(settings)
        rose, baseline = rise(samples, now, by_of(hand), within_of(hand))
        if rose:
            return baseline, rise_minutes(samples, now, within_of(hand))
        if reached(samples, level_of(hand)) and not level_wait:
            return lowest(samples), None
        return None

    @staticmethod
    def _humidity_run(settings: Mapping, mem: dict, baseline: float, value: float, minutes: int | None,
                      started: datetime) -> dict:
        return {**mem, "rule": HUMIDITY, "baseline": baseline, "started": started.isoformat(),
                "why": _rose_why(baseline, value, minutes), "clear": dict(IDLE)}

    @staticmethod
    def _clear_step(settings: Mapping, mem: dict, inp: Input, ctx: Ctx) -> Result:
        """Clear the air on its own memory; its "done" is this rule's "by_hand"."""
        res = _CLEAR.step(_clear(settings), mem["clear"], inp, ctx)
        clear = dict(res.memory)
        out = {**mem, "clear": clear, "rule": CLEAR_AIR if clear.get("fan_on") else None}
        return Result(out, outcomes=tuple(Outcome(_OUTCOME[o.name], o.data) for o in res.outcomes),
                      commands=res.commands, timers=res.timers, cancel=res.cancel, log=res.log, trips=res.trips)

    # ---- what the card shows ------------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        mem = _mem(memory)
        hum = _hum(settings)
        if mem["rule"] == CLEAR_AIR or (mem["rule"] is None and not settings.get("humidity")):
            return _CLEAR.live(_clear(settings), mem["clear"], ctx)
        if mem["rule"] is None:
            return idle_live(hum, mem)
        out = dict(running_live(hum, mem, ctx))
        baseline, margin = mem["baseline"], margin_of(hum)
        until = hhmm(ctx, until_of(hum, mem))
        on_min = int((ctx.now - datetime.fromisoformat(mem["started"])).total_seconds() // 60)
        now = value_now(hum, mem, ctx)
        humidity = f"Humidity {_pct(now)} %, " if now is not None else ""
        out["hero"] = f"On {on_min} min"
        out["hero_sub"] = f"{humidity}started at {_pct(baseline)} % · off at ≤ {_pct(baseline + margin)} % or {until}"
        facts = (("Before the bath", f"{_pct(baseline)} % · remembered"),
                 ("Off at", f"≤ {_pct(baseline + margin)} % ({_pct(baseline)} + {_pct(margin)}), or {until}"))
        out["facts"] = ((("Why it’s on", mem["why"]),) if mem["why"] else ()) + facts
        return out


register(FanOffRule())
