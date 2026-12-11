"""Humidity rise and the baseline: what counts as a real rise, and when the air is back. Pure module.

The pure functions are shared with the fan's off rule (`blocks/fan.py`), so both say
the same thing in the same words:

The sensor reports only on a change (the bathroom's: every 1 %, else about hourly),
so its silence means "unchanged": the newest reading before any window still holds
at the window's start (the carry-in).

- `add_sample` keeps the readings of the last `keep_s` seconds plus the carry-in;
- `rise` — a real rise is the latest reading at least `by` % above the lowest one
  inside the last `within_s` seconds, the carry-in included; that lowest reading is
  the baseline, the humidity "before" (`by = 0` = off). `rise_from` is that reading,
  timed no earlier than the window's start ("in 10 min", never "in 50 min"). A slow
  creep — a person in a small room — never adds up to a rise within one window;
- `reached` — the latest reading is at or above `level` (`level = 0` = off); its
  baseline is `lowest`, the lowest reading kept;
- `baseline_done` — the humidity is back to the baseline plus the margin (an
  unavailable sensor is never done: only the time limit can end the run then);
  `ends` adds "and below the level", so the level can't turn it straight back on;
- `on_line`, `handover_line`, `off_line`, `limit_line` — the Activity's "what" and "why";
  `on_entry`, `handover_entry`, `off_entry`, `limit_entry` the whole lines, and
  `idle_live`/`running_live` the card — one builder each, the fan's off rule included.

`HumidityBaseline` is the block built on them (the Steps add-menu's "Humidity
baseline": remembers humidity before a rise; done when it's back near it). It
watches the humidity sensor — the `rise`/`level` triggers are its to match — and
gives "on" on a rise (or the level reached), then "done" when the run `ends`, or at
its time limit (timer `max`), whichever comes first. While it runs, a further rise
changes nothing. Stopped by the time limit while still at or above the level, the
level counts again only once the humidity has dropped below it (`level_wait`).
Readings are kept for the time limit, and at least 35 min (the drawn chart).

Settings: `{humidity, name?, by: 8, within_s: 600, level: 75, margin: 5, max_s: 3600}`
(`name`: the automation's, for the log; "Fan" without one). Memory:
`{"baseline": float|null, "started": iso|null, "samples": [{"at": iso, "value": float}],
"level_wait": bool}`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from . import register
from .base import Ctx, Input, Link, LogLine, Outcome, Result, Timer
from .pause import hhmm, name_of

MAX = "max"
LOOK_BACK_S = 35 * 60  # the drawn humidity chart's span


@dataclass(frozen=True)
class Sample:
    at: datetime
    value: float


# --- The pure functions ------------------------------------------------------------

def add_sample(samples: tuple[Sample, ...], s: Sample, keep_s: int) -> tuple[Sample, ...]:
    """`samples` with `s` added, keeping those of the last `keep_s` seconds (up to `s`) plus
    the newest one before them: the sensor reports only on a change, so its silence means
    that value still held (the carry-in)."""
    since = s.at - timedelta(seconds=keep_s)
    every = (*samples, s)
    older = [x for x in every if x.at < since]
    return (*older[-1:], *(x for x in every if x.at >= since))


def _window(samples: Iterable[Sample], now: datetime, within_s: int) -> list[Sample]:
    """The readings inside the window, the carry-in first, moved to the window's start
    (the value it held there)."""
    since = now - timedelta(seconds=within_s)
    every = [x for x in samples if x.at <= now]
    older = [x for x in every if x.at < since]
    carry = [Sample(since, older[-1].value)] if older else []
    return [*carry, *(x for x in every if x.at >= since)]


def rise_from(samples: tuple[Sample, ...], now: datetime, within_s: int) -> Sample | None:
    """The lowest reading inside the window, the carry-in included (the earliest of equal
    ones). Its `at` is when the rise counts from: never before the window's start."""
    return min(_window(samples, now, within_s), key=lambda x: x.value, default=None)


def rise(samples: tuple[Sample, ...], now: datetime, by: float, within_s: int) -> tuple[bool, float | None]:
    """(True, the baseline) when the latest reading is `by` or more above the lowest one
    inside the window (the value carried into it included); else (False, None). `by = 0` = off."""
    if not by or not samples:
        return False, None
    low = rise_from(samples, now, within_s)
    latest = samples[-1]
    if low is None or latest.at > now or _rounded(latest.value - low.value) < by:
        return False, None
    return True, low.value


def lowest(samples: tuple[Sample, ...]) -> float | None:
    """The lowest reading kept: the baseline when the level was reached without a rise."""
    return min((x.value for x in samples), default=None)


def ends(value: float | None, baseline: float, margin: float, level: float) -> bool:
    """A run is over: back to the baseline plus the margin, and below the level (while at or
    above it the level would turn it straight back on). `level = 0` = off."""
    return baseline_done(value, baseline, margin) and not (level and value >= level)


def reached(samples: tuple[Sample, ...], level: float) -> bool:
    """The latest reading is at or above `level`. `level = 0` = off."""
    return bool(level) and bool(samples) and samples[-1].value >= level


def baseline_done(value: float | None, baseline: float, margin: float) -> bool:
    """Back to the baseline plus the margin. An unavailable reading (None) is never done."""
    return value is not None and _rounded(value - baseline) <= margin


def _rounded(v: float) -> float:
    return round(v, 6)  # 56.3 − 51.3 is 5 here, not 4.999…


def _pct(v: float) -> str:
    return f"{round(float(v), 1):g}"


def on_line(name: str, before: float, value: float, minutes: int | None, margin: float,
            until: str) -> tuple[str, str]:
    """As drawn: "Bath fan on · humidity 51 → 63 % in 6 min" / "51 % remembered · off at ≤ 56 % or 01:52".
    `minutes = None`: the level was reached ("Bath fan on · humidity reached 75 %")."""
    what = (f"{name} on · humidity reached {_pct(value)} %" if minutes is None
            else f"{name} on · humidity {_pct(before)} → {_pct(value)} % in {minutes} min")
    return what, f"{_pct(before)} % remembered · off at ≤ {_pct(before + margin)} % or {until}"


def off_line(name: str, value: float, baseline: float, margin: float) -> tuple[str, str]:
    """"Bath fan off · humidity 56 %" / "started at 51 % · margin +5"."""
    return f"{name} off · humidity {_pct(value)} %", f"started at {_pct(baseline)} % · margin +{_pct(margin)}"


def limit_line(name: str, value: float | None, minutes: float = 60) -> tuple[str, str]:
    """"Bath fan off · 60 min limit" / "humidity still 63 %" ("humidity unknown" without a reading)."""
    still = f"humidity still {_pct(value)} %" if value is not None else "humidity unknown"
    return f"{name} off · {_pct(minutes)} min limit", still


def handover_line(before: float, value: float, margin: float, until: str,
                  rose: bool = True) -> tuple[str, str]:
    """A by-hand run handed over on a real rise: "Humidity rose 53 → 62 % · now off at ≤ 58 %" /
    "53 % remembered · off at ≤ 58 % or 02:00"; `rose = False`: the level reached
    ("Humidity reached 76 % · now off at ≤ 57 %")."""
    head = f"Humidity rose {_pct(before)} → {_pct(value)} %" if rose else f"Humidity reached {_pct(value)} %"
    return (f"{head} · now off at ≤ {_pct(before + margin)} %",
            f"{_pct(before)} % remembered · off at ≤ {_pct(before + margin)} % or {until}")


# --- Settings, memory and the Activity, shared with the fan's off rule ---------------------
#
# `settings` here are the block's: `{humidity, name?, by, within_s, level, margin, max_s}`.

def by_of(settings: Mapping) -> float:
    v = settings.get("by")
    return 8.0 if v is None else float(v)


def within_of(settings: Mapping) -> int:
    return int(settings.get("within_s") or 600)


def level_of(settings: Mapping) -> float:
    v = settings.get("level")
    return 75.0 if v is None else float(v)


def margin_of(settings: Mapping) -> float:
    v = settings.get("margin")
    return 5.0 if v is None else float(v)


def max_s_of(settings: Mapping) -> int:
    return int(settings.get("max_s") or 3600)


def keep_s(settings: Mapping, *windows_s: int) -> int:
    """How far back readings are kept: the time limit, the rise window(s), and at least 35 min."""
    return max(max_s_of(settings), within_of(settings), LOOK_BACK_S, *windows_s)


def _name(settings: Mapping) -> str:
    return str(settings.get("name") or "Fan")


def samples_of(memory: Mapping) -> tuple[Sample, ...]:
    return tuple(Sample(datetime.fromisoformat(x["at"]), float(x["value"])) for x in memory.get("samples") or ())


def stored(samples: tuple[Sample, ...]) -> list[dict]:
    return [{"at": x.at.isoformat(), "value": x.value} for x in samples]


def until_of(settings: Mapping, memory: Mapping) -> datetime:
    """When a running humidity run's time limit ends."""
    return datetime.fromisoformat(memory["started"]) + timedelta(seconds=max_s_of(settings))


def value_now(settings: Mapping, memory: Mapping, ctx: Ctx) -> float | None:
    """The humidity now: the sensor's reading, else the last one remembered."""
    r = ctx.states.get(settings.get("humidity") or "")
    v = r.number() if r is not None else None
    if v is None and memory.get("samples"):
        v = float(memory["samples"][-1]["value"])
    return v


def rise_minutes(samples: tuple[Sample, ...], now: datetime, within_s: int) -> int:
    """How long the rise took, as the Activity says it ("in 6 min"; never more than the window)."""
    low = rise_from(samples, now, within_s)
    return round((now - low.at).total_seconds() / 60)


def _humidity(settings: Mapping, ctx: Ctx) -> str:
    return f"{ctx.area} humidity" if ctx.area else name_of(ctx, settings["humidity"])


def _line(ctx: Ctx, what: str, why: str, sentence: str, chain: tuple[Link, ...]) -> LogLine:
    return LogLine(ctx.now, what, why, sentence, chain, key=True)


def _before_link(baseline: float) -> Link:
    return Link("blk", "Humidity baseline", f"before = {_pct(baseline)} %")


def _remembered(settings: Mapping, baseline: float, until: datetime, ctx: Ctx) -> str:
    return (f"{_pct(baseline)} % is remembered as “before”: the fan goes off at "
            f"{_pct(baseline + margin_of(settings))} % or at {hhmm(ctx, until)}, whichever comes first.")


def on_entry(settings: Mapping, ctx: Ctx, baseline: float, value: float, minutes: int | None,
             until: datetime) -> LogLine:
    """The fan came on: a rise (`minutes`) or the level reached (`minutes = None`). As drawn: "Bathroom
    humidity rose from 51 % to 63 % in 6 min — more than 8 % within 10 min — so the fan came on. 51 % is
    remembered as “before”: the fan goes off at 56 % or at 01:52, whichever comes first." """
    what, why = on_line(_name(settings), baseline, value, minutes, margin_of(settings), hhmm(ctx, until))
    if minutes is None:
        head = (f"{_humidity(settings, ctx)} reached {_pct(value)} % — at or above "
                f"{_pct(level_of(settings))} % — so the fan came on.")
    else:
        head = (f"{_humidity(settings, ctx)} rose from {_pct(baseline)} % to {_pct(value)} % in "
                f"{minutes} min — more than {_pct(by_of(settings))} % within {_pct(within_of(settings) / 60)} min"
                " — so the fan came on.")
    sensor = Link("sensor", name_of(ctx, settings["humidity"]),
                  f"{_pct(baseline)} → {_pct(value)} % in {minutes} min" if minutes is not None else f"{_pct(value)} %")
    return _line(ctx, what, why, f"{head} {_remembered(settings, baseline, until, ctx)}", (sensor, _before_link(baseline)))


def handover_entry(settings: Mapping, ctx: Ctx, baseline: float, value: float, minutes: int | None,
                   until: datetime) -> LogLine:
    """A by-hand run handed over to the humidity rule on a real rise (`by`/`within_s`: the hand-over's)
    or the level reached (`minutes = None`)."""
    what, why = handover_line(baseline, value, margin_of(settings), hhmm(ctx, until), rose=minutes is not None)
    if minutes is None:
        head = (f"{_humidity(settings, ctx)} reached {_pct(value)} % — at or above {_pct(level_of(settings))} % —"
                " so the humidity rule took over from clearing the air.")
        sub = f"{_pct(value)} %"
    else:
        head = (f"{_humidity(settings, ctx)} rose from {_pct(baseline)} % to {_pct(value)} % in {minutes} min — "
                f"at least {_pct(by_of(settings))} % within {_pct(within_of(settings) / 60)} min — so the humidity "
                "rule took over from clearing the air.")
        sub = f"{_pct(baseline)} → {_pct(value)} % in {minutes} min"
    sensor = Link("sensor", name_of(ctx, settings["humidity"]), sub)
    return _line(ctx, what, why, f"{head} {_remembered(settings, baseline, until, ctx)}", (sensor, _before_link(baseline)))


def off_entry(settings: Mapping, ctx: Ctx, value: float, baseline: float) -> LogLine:
    what, why = off_line(_name(settings), value, baseline, margin_of(settings))
    sentence = (f"{_humidity(settings, ctx)} is back to {_pct(value)} %: {_pct(baseline)} % before, "
                f"plus the {_pct(margin_of(settings))} % margin, so the fan went off.")
    return _line(ctx, what, why, sentence,
                 (Link("sensor", name_of(ctx, settings["humidity"]), f"{_pct(value)} %"), _before_link(baseline)))


def limit_entry(settings: Mapping, ctx: Ctx, value: float | None) -> LogLine:
    minutes = max_s_of(settings) / 60
    what, why = limit_line(_name(settings), value, minutes)
    now = f"; the humidity is still {_pct(value)} %" if value is not None else ""
    return _line(ctx, what, why, f"The fan went off at its {_pct(minutes)} min limit{now}.",
                 (Link("blk", f"At most {_pct(minutes)} min", ""),))


def idle_live(settings: Mapping, memory: Mapping) -> dict[str, Any]:
    samples = samples_of(memory)
    return {"live": f"{_pct(samples[-1].value)} %" if samples else "No reading yet",
            "live_sub": f"waiting for a rise of {_pct(by_of(settings))} % in {_pct(within_of(settings) / 60)} min"}


def running_live(settings: Mapping, memory: Mapping, ctx: Ctx) -> dict[str, Any]:
    """As the canvas: "66 % → off at ≤ 56 % or 01:52" / "On 18 min · 51 % before the bath"."""
    samples = samples_of(memory)
    now = f"{_pct(samples[-1].value)} %" if samples else None
    baseline = memory["baseline"]
    on_min = int((ctx.now - datetime.fromisoformat(memory["started"])).total_seconds() // 60)
    off_at = f"off at ≤ {_pct(baseline + margin_of(settings))} % or {hhmm(ctx, until_of(settings, memory))}"
    return {"live": f"{now} → {off_at}" if now else off_at.capitalize(),
            "live_sub": f"On {on_min} min · {_pct(baseline)} % before the bath"}


# --- The block ---------------------------------------------------------------------

class HumidityBaseline:
    kind = "humidity_baseline"
    outcomes: tuple[str, ...] = ("on", "done")

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset(e for e in (settings.get("humidity"),) if e)

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = {"baseline": memory.get("baseline"), "started": memory.get("started"),
               "samples": list(memory.get("samples") or ()), "level_wait": bool(memory.get("level_wait"))}
        running = mem["baseline"] is not None

        if inp.kind == "start":
            if running:
                return Result(mem, timers=(Timer(MAX, until_of(settings, mem)),))
            return Result(mem)

        if inp.kind == "timer" and inp.timer == MAX:
            if not running:
                return Result(mem)
            line = limit_entry(settings, ctx, value_now(settings, mem, ctx))
            # still at or above the level: reaching it again needs a drop below it first
            over = {**self._over(mem), "level_wait": reached(samples_of(mem), level_of(settings))}
            return Result(over, outcomes=(Outcome("done"),), log=(line,))

        if inp.kind not in ("trigger", "state") or inp.entity != settings.get("humidity"):
            return Result(mem)
        value = inp.new.number() if inp.new is not None else None
        if value is None:
            return Result(mem)  # unavailable: only the time limit can end a run now
        samples = add_sample(samples_of(mem), Sample(ctx.now, value), keep_s(settings))
        mem["samples"] = stored(samples)
        if mem["level_wait"] and not reached(samples, level_of(settings)):
            mem["level_wait"] = False

        if running:
            if not ends(value, mem["baseline"], margin_of(settings), level_of(settings)):
                return Result(mem)
            line = off_entry(settings, ctx, value, mem["baseline"])
            return Result(self._over(mem), outcomes=(Outcome("done"),), cancel=(MAX,), log=(line,))

        rose, baseline = rise(samples, ctx.now, by_of(settings), within_of(settings))
        minutes: int | None = None
        if rose:
            minutes = rise_minutes(samples, ctx.now, within_of(settings))
        elif reached(samples, level_of(settings)) and not mem["level_wait"]:
            baseline = lowest(samples)
        else:
            return Result(mem)
        mem.update(baseline=baseline, started=ctx.now.isoformat())
        until = until_of(settings, mem)
        line = on_entry(settings, ctx, baseline, value, minutes, until)
        return Result(mem, outcomes=(Outcome("on"),), timers=(Timer(MAX, until),), log=(line,))

    @staticmethod
    def _over(mem: dict) -> dict:
        return {**mem, "baseline": None, "started": None}

    # ---- what the card shows -------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        if memory.get("baseline") is None:
            return idle_live(settings, memory)
        return running_live(settings, memory, ctx)


register(HumidityBaseline())
