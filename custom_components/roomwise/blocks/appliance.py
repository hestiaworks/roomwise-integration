"""Appliance cycle: tell someone when a washer or dryer starts and finishes. Pure module.

Two ways to know the cycle:

- **Its own** (`own_cycle` on and a `power` sensor set; 0.2): the cycle detector that came from the
  Appliance Cycle module (`blocks/cycle.py`) is fed the plug's power and energy counter, and its timer
  `check` wakes it at `cycle.next_check`. Running above `start_w` W for `start_min` min, finished below
  `idle_w` W for `finish_min` min (10), "finished" shown for `finished_min` min, a restart ignored within
  `lockout_min` min. The price of each kWh is the `price` sensor's, else the electricity tariff's
  (`Ctx.tariff`). With `monthly` on, the energy counter's steps add up per month and tariff zone.
  The block publishes the cycle (`helpers()["cycle"]`: idle, running, finished, with Appliance Cycle's
  attributes) and the month's kWh per zone (`monthly_<zone slug>`). While the plug is unavailable or
  unknown mid-cycle the cycle is `paused` (not running, not finished, the gap not in its duration);
  gone more than 30 min it ends with an Activity line and no "finished". A restart soon after
  "finished" is the same cycle going on: it is never told finished twice.
- **A cycle sensor** (0.1, and an imported automation until it takes the old sensor over): watches
  `sensor` (the Appliance Cycle sensor: states `idle`, `running`, `finished`; attributes `started_at`,
  `finished_at`, `energy_kwh`, `cost`). Only real transitions count, as in the old `appliance_notify`
  blueprint: `idle`/`finished` → `running` is "started", `running` → `finished` is "finished"; anything
  through `unavailable` or `unknown` is neither.

Each gives an outcome whose data carries the notice (`title`, `message`: a recipe's branch sends it)
and, when targets are set and its notice is switched on, one `notify` command itself (0.1's rows).
The blueprint's wording is kept: "🧺 Washing machine started · 19:20" and "🧺 Washing machine finished
· 1h 42m · 0.90 kWh · 4.32 UAH" (energy and cost only when known; the duration runs from `started_at`
to `finished_at`, else to now; without `started_at` there is none).

Settings: `{sensor, name, emoji: "🧺", currency: "UAH", targets: [notify...], notify_start: true,
notify_finish: true, power, energy, price, start_w: 10, start_min: 2, idle_w: 5, finish_min: 10,
finished_min: 60, lockout_min: 5, own_cycle, monthly}`. Memory: `{"since": iso|null}` (a cycle
sensor's running cycle, for the card); its own: `{"cycle": the detector's snapshot, "monthly":
{"YYYY-MM": {zone: kWh}}}` (this month only). Timer: `check`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, tzinfo
from typing import Any, Literal

from ..model import Action
from . import register
from .base import Command, Ctx, HelperValue, Input, Link, LogLine, Outcome, Result, Timer
from .cycle import FINISHED, IDLE, MAX_ENERGY_STEP, OFFLINE_LIMIT, RUNNING, STATES, CycleDetector, Settings, next_check
from .pause import hhmm, name_of

STARTED_FROM = ("idle", "finished")
EMOJI, CURRENCY = "🧺", "UAH"
CHECK = "check"
# The cycle's defaults (the Appliance Cycle module's, but finished after 10 min: real washers and dryers
# pause 6-7 min mid-cycle): running above 10 W for 2 min, finished below 5 W for 10 min, "finished"
# shown for 60 min, a restart ignored within 5 min.
DEFAULTS: Mapping[str, float] = {"start_w": 10, "start_min": 2, "idle_w": 5, "finish_min": 10,
                                 "finished_min": 60, "lockout_min": 5}


def _moment(value: Any, tz: tzinfo) -> datetime | None:
    """An attribute holding an ISO time; a time without an offset is local."""
    if not value or not isinstance(value, str):
        return None
    try:
        at = datetime.fromisoformat(value)
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=tz)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def _local(ctx) -> datetime:
    """Now in the house's time zone: the cycle's `started_at` / `finished_at` read local time, as
    the Appliance Cycle sensor wrote them (dashboards that print them show the same hour)."""
    return ctx.now.astimezone(ctx.tz)


def _duration(attrs: Mapping, now: datetime, tz: tzinfo) -> str:
    started = _moment(attrs.get("started_at"), tz)
    if started is None:
        return ""
    end = _moment(attrs.get("finished_at"), tz) or now
    out = (end - started).total_seconds() / 60 - (_number(attrs.get("paused_min")) or 0.0)  # the plug's gaps don't count
    return _minutes(max(0, round(out)))


def message(kind: Literal["started", "finished"], name: str, emoji: str, currency: str,
            attrs: Mapping, now: datetime, tz: tzinfo) -> str:
    """The notice's text, word for word as the old blueprint sent it."""
    if kind == "started":
        return f"{emoji} {name} started · {now.astimezone(tz).strftime('%H:%M')}"
    parts = [f"{emoji} {name} finished"]
    if duration := _duration(attrs, now, tz):
        parts.append(duration)
    if (kwh := _number(attrs.get("energy_kwh"))) is not None:
        parts.append(f"{kwh:.2f} kWh")
    if (cost := _number(attrs.get("cost"))) is not None:
        parts.append(f"{cost:.2f} {currency}")
    return " · ".join(parts)


def _transition(inp: Input) -> Literal["started", "finished"] | None:
    if inp.new is None or inp.old is None:
        return None
    if inp.new.state == "running" and inp.old.state in STARTED_FROM:
        return "started"
    if inp.new.state == "finished" and inp.old.state == "running":
        return "finished"
    return None


def own_cycle(settings: Mapping) -> bool:
    """Whether the block detects the cycle itself (from the plug's power)."""
    return bool(settings.get("own_cycle")) and bool(settings.get("power"))


def _setting(settings: Mapping, key: str) -> float:
    v = settings.get(key)
    return float(DEFAULTS[key] if v is None or isinstance(v, bool) else v)


def zone_key(zone: str) -> str:
    """A zone's name as a helper key: "monthly_<zone slug>"."""
    return "monthly_" + (re.sub(r"[^a-z0-9]+", "_", str(zone).lower()).strip("_") or "zone")


def _reading(ctx: Ctx, entity: Any) -> float | None:
    r = ctx.states.get(entity) if entity else None
    return r.number() if r is not None else None


_WATTS = {"kw": 1000.0, "mw": 0.001, "w": 1.0}


def _watts(r) -> float | None:
    """A power reading in watts: a plug that reports kW (or mW) is converted; no unit means W."""
    v = r.number() if r is not None else None
    if v is None:
        return None
    return v * _WATTS.get(str(r.attrs.get("unit_of_measurement") or "").lower(), 1.0)


def _price(settings: Mapping, ctx: Ctx) -> float | None:
    if settings.get("price"):
        return _reading(ctx, settings["price"])
    return ctx.tariff.price if ctx.tariff is not None else None


def _settings(settings: Mapping, ctx: Ctx) -> Settings:
    has_price = bool(settings.get("price")) or (ctx.tariff is not None and ctx.tariff.price is not None)
    return Settings(_setting(settings, "start_w"), _setting(settings, "start_min"), _setting(settings, "idle_w"),
                    _setting(settings, "finish_min"), _setting(settings, "finished_min"),
                    _setting(settings, "lockout_min"), has_price)


def detector(settings: Mapping, memory: Mapping, ctx: Ctx) -> CycleDetector:
    """The detector as it was after the last input: its snapshot, and the plug's power as it reads
    now (Appliance Cycle's entity kept its detector alive between readings; a block is rebuilt each
    time, and the snapshot has no power reading in it)."""
    snapshot = memory.get("cycle")
    d = CycleDetector(_settings(settings, ctx), dict(snapshot) if isinstance(snapshot, Mapping) else None)
    d._power = _watts(ctx.states.get(settings["power"])) if settings.get("power") else None  # noqa: SLF001 - the reading the detector last had
    return d


def _month(ctx: Ctx) -> str:
    return ctx.now.astimezone(ctx.tz).strftime("%Y-%m")


def _first_of_month(ctx: Ctx) -> str:
    local = ctx.now.astimezone(ctx.tz)
    first = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return datetime.combine(first.date(), first.time(), tzinfo=ctx.tz).isoformat()


def seed(state: str | None, attrs: Mapping, energy_now: float | None) -> dict[str, Any]:
    """The detector's snapshot taken from an Appliance Cycle sensor's last state and attributes, so
    the cycle carries on where it is: a running one keeps its start, energy and cost (its start
    counted as the moment power went above), the energy counter read from now on."""
    st = state if state in STATES else IDLE
    started = attrs.get("started_at") if isinstance(attrs.get("started_at"), str) else None
    finished = attrs.get("finished_at") if isinstance(attrs.get("finished_at"), str) else None
    if st == RUNNING and started is None:
        st = IDLE  # a running cycle nobody knows the start of: watched afresh
    return {
        "state": st,
        "started_at": started if st != IDLE else None,
        "finished_at": finished if st == FINISHED else None,
        "energy_kwh": _number(attrs.get("energy_kwh")) if st != IDLE else None,
        "cost": _number(attrs.get("cost")) if st != IDLE else None,
        "busy_since": started if st == RUNNING else None,
        "quiet_since": None,
        "last_energy": energy_now,
        "finish_told": st == FINISHED,  # the old sensor already told it: a resume never tells it again
    }


class Appliance:
    kind = "appliance_cycle"
    outcomes: tuple[str, ...] = ("started", "finished")
    starts_itself = True  # watches its own sensors: its row may come first, with no WHEN above it
    quiet_timers = (CHECK,)  # dropped at catch-up without a word: `start` reads the plug again at once

    def watches(self, settings: Mapping) -> frozenset[str]:
        if own_cycle(settings):
            return frozenset(str(settings[k]) for k in ("power", "energy", "price") if settings.get(k))
        return frozenset([settings["sensor"]]) if settings.get("sensor") else frozenset()

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        if own_cycle(settings):
            return self._own(settings, memory, inp, ctx)
        mem = {"since": memory.get("since")}
        if inp.kind not in ("trigger", "state") or inp.entity != settings.get("sensor"):
            return Result(mem)
        what = _transition(inp)
        if what is None:
            return Result(mem)
        mem["since"] = ctx.now.isoformat() if what == "started" else None
        name = str(settings.get("name") or name_of(ctx, settings["sensor"]))
        why = f"{name_of(ctx, settings['sensor'])} {inp.new.state}"
        return self._tell(settings, mem, what, name, inp.new.attrs, why, ctx)

    def switched_on(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Result:
        """Just switched on (taking over from Appliance Cycle, say): the plug read now, the check armed."""
        if not own_cycle(settings):
            return Result(dict(memory))
        return self._own(settings, memory, Input("start"), ctx)

    # ---- its own cycle --------------------------------------------------------------------------

    def _own(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        d = detector(settings, memory, ctx)
        monthly = {k: dict(v) for k, v in (memory.get("monthly") or {}).items() if k == _month(ctx)}
        before = d.state
        if inp.kind == "start":
            d.power(_watts(ctx.states.get(settings["power"])), _local(ctx))
            if settings.get("energy"):
                self._energy(settings, d, _reading(ctx, settings["energy"]), monthly, ctx)
        elif inp.kind in ("trigger", "state") and inp.new is not None:
            if inp.entity == settings["power"]:
                watts = _watts(inp.new)
                went = _local(ctx) if watts is not None or inp.new.changed is None else \
                    min(inp.new.changed, ctx.now).astimezone(ctx.tz)  # out since it went, not since it was told
                d.power(watts, went)
            elif inp.entity == settings.get("energy"):
                self._energy(settings, d, inp.new.number(), monthly, ctx)
            else:
                d.tick(_local(ctx))
        else:
            d.tick(_local(ctx))
        mem: dict[str, Any] = {"cycle": d.snapshot(), "monthly": monthly,
                               **_chart_memory(memory, before, d, inp, settings, ctx)}
        due = next_check(d, ctx.now)
        timers = (Timer(CHECK, due),) if due is not None else ()
        cancel = (CHECK,) if due is None else ()
        name = str(settings.get("name") or name_of(ctx, settings["power"]))
        outcomes: list[Outcome] = []
        commands: list[Command] = []
        lines: list[LogLine] = []
        for what in (e for e in d.events if e in ("started", "finished")):
            if what == "started":
                why = f"Above {_setting(settings, 'start_w'):g} W for {_setting(settings, 'start_min'):g} min"
            else:
                why = f"Below {_setting(settings, 'idle_w'):g} W for {_setting(settings, 'finish_min'):g} min"
            told = self._tell(settings, mem, what, name, d.attributes(), why, ctx)
            outcomes += told.outcomes
            commands += told.commands
            lines += told.log
        lines += self._notes(d, name, ctx)
        return Result(mem, outcomes=tuple(outcomes), commands=tuple(commands), timers=timers, cancel=cancel,
                      log=tuple(lines))

    @staticmethod
    def _notes(d: CycleDetector, name: str, ctx: Ctx) -> list[LogLine]:
        """Activity for what the cycle did without telling anyone: the plug lost mid-cycle, a cycle that
        carried on after a long pause, and its second finish."""
        chain = (Link("sensor", name, "cycle"),)
        out: list[LogLine] = []
        for event in d.events:
            if event == "lost" and d.lost is not None:
                since, gave_up = (hhmm(ctx, t) for t in d.lost)
                out.append(LogLine(ctx.now, f"{name}: the plug went offline mid-cycle",
                                   f"Offline since {since}, over {_minutes(int(OFFLINE_LIMIT / timedelta(minutes=1)))}",
                                   f"The plug went offline at {since}, in the middle of a cycle, and was still gone at "
                                   f"{gave_up}. The cycle ended there without a “finished” notice.", chain, key=True))
            elif event == "resumed":
                out.append(LogLine(ctx.now, f"{name} carried on", "Drawing power again after “finished”",
                                   f"{name} drew power again soon after it was told finished: the same cycle, "
                                   "not a new one.", chain))
            elif event == "finished_again":
                out.append(LogLine(ctx.now, f"{name} finished again", "Already told", 
                                   f"{name} finished a second time: it was told once for this cycle.", chain))
        return out

    @staticmethod
    def _energy(settings: Mapping, d: CycleDetector, kwh: float | None, monthly: dict, ctx: Ctx) -> None:
        last = d.snapshot().get("last_energy")
        d.energy(kwh, _price(settings, ctx), _local(ctx))
        if not settings.get("monthly") or ctx.tariff is None or kwh is None or last is None:
            return
        step = kwh - float(last)
        if not 0 < step < MAX_ENERGY_STEP:
            return
        month = monthly.setdefault(_month(ctx), {})
        month[ctx.tariff.zone] = round(month.get(ctx.tariff.zone, 0.0) + step, 3)

    # ---- telling ----------------------------------------------------------------------------------

    @staticmethod
    def _tell(settings: Mapping, mem: Mapping, what: Literal["started", "finished"], name: str, attrs: Mapping,
              why: str, ctx: Ctx) -> Result:
        text = message(what, name, str(settings.get("emoji") or EMOJI), str(settings.get("currency") or CURRENCY),
                       attrs, ctx.now, ctx.tz)
        outcome = Outcome(what, {"title": name, "message": text})
        targets = tuple(settings.get("targets") or ())
        chain = (Link("sensor", name, what),)
        if not settings.get(f"notify_{'start' if what == 'started' else 'finish'}", True) or not targets:
            # a recipe's branch sends the notice (it has the words in the outcome's data)
            return Result(mem, outcomes=(outcome,), log=(LogLine(ctx.now, text, why, f"{text}.", chain),))
        who = ", ".join(name_of(ctx, t) for t in targets)
        line = LogLine(ctx.now, text, f"Told {who}", f"{text}: told {who}.", chain)
        action = Action("notify", targets, params={"title": name, "message": text})
        return Result(mem, outcomes=(outcome,), commands=(Command(action, f"{name} {what}"),), log=(line,))

    # ---- what it shows ----------------------------------------------------------------------------

    def helpers(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, HelperValue]:
        """`cycle`: idle, running or finished with Appliance Cycle's attributes (unavailable while it
        reads a cycle sensor instead); `monthly_<zone>`: this month's kWh in each tariff zone."""
        if not own_cycle(settings):
            return {"cycle": HelperValue(None, available=False)}
        d = detector(settings, memory, ctx)
        out: dict[str, HelperValue] = {"cycle": HelperValue("paused" if d.paused_shown(_local(ctx)) else d.state, d.attributes())}
        if settings.get("monthly") and ctx.tariff is not None:
            month = (memory.get("monthly") or {}).get(_month(ctx)) or {}
            reset = {"last_reset": _first_of_month(ctx)}
            for zone in ctx.tariff.zones or (ctx.tariff.zone,):
                out[zone_key(zone)] = HelperValue(float(month.get(zone, 0.0)), reset)
        return out

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        if own_cycle(settings):
            return self._live_own(settings, memory, ctx)
        since = _moment(memory.get("since"), ctx.tz)
        if since is not None:
            return {"live": f"Running since {hhmm(ctx, since)}", "live_sub": "Tells you when it finishes"}
        return {"live": "Not running", "live_sub": "Tells you when a cycle starts or finishes"}

    @staticmethod
    def _live_own(settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        d = detector(settings, memory, ctx)
        currency = str(settings.get("currency") or CURRENCY)
        last = memory.get("last") or {}
        began, ended = _moment(last.get("started"), ctx.tz), _moment(last.get("finished"), ctx.tz)
        facts = [("Energy so far", f"{d.energy_kwh:.2f} kWh" if d.energy_kwh is not None else "—"),
                 ("Cost so far", f"{d.cost:.2f} {currency}" if d.cost is not None else "—"),
                 ("Last cycle", _minutes(int((ended - began) / timedelta(minutes=1))) if began and ended else "—")]
        chart = {"state": "paused" if d.paused_shown(_local(ctx)) else d.state, "power": [list(x) for x in memory.get("power") or ()],
                 "idle_w": _setting(settings, "idle_w")}
        watts = _watts(ctx.states.get(settings["power"])) if settings.get("power") else None
        drawing = f"drawing {watts:,.0f} W" if watts is not None else ""
        if d.paused_shown(_local(ctx)) and d.started_at is not None:
            hero = f"Paused · plug offline since {hhmm(ctx, d.offline_since)}"
            sub = f"started {hhmm(ctx, d.started_at)} · the cycle carries on when it is back"
        elif d.state == RUNNING and d.started_at is not None:
            minutes = max(0, int((ctx.now - d.started_at).total_seconds() / 60 - d.paused_s / 60))
            hero = f"Running · {_minutes(minutes)}"
            sub = " · ".join(p for p in (f"started {hhmm(ctx, d.started_at)}", drawing) if p)
        elif d.state == FINISHED and d.finished_at is not None:
            hero = f"Finished at {hhmm(ctx, d.finished_at)}"
            sub = " · ".join(p for p in (_duration(d.attributes(), ctx.now, ctx.tz),
                                         f"{d.energy_kwh:.2f} kWh" if d.energy_kwh is not None else "") if p)
        else:
            hero, sub = "Not running", drawing or "Tells you when a cycle starts or finishes"
        return {"live": hero, "live_sub": sub, "hero": hero, "hero_sub": sub, "cycle": chart, "pw": facts}


# The power chart on Washing machine · Now: the plug's readings since the cycle started, at least
# 30 s apart, at most this many (the oldest go first); kept after it finishes until the next starts.
CHART_POINTS = 240
CHART_EVERY = timedelta(seconds=30)


def _chart_memory(memory: Mapping, before: str, d: CycleDetector, inp: Input, settings: Mapping, ctx: Ctx) -> dict:
    """`power`: [[iso, W], …] of the cycle on show; `last`: the last finished cycle's start and end."""
    samples = [list(x) for x in memory.get("power") or ()]
    last = dict(memory.get("last") or {})
    if "started" in d.events:
        busy = _moment(d.snapshot().get("busy_since"), ctx.tz)
        first = [x for x in samples if busy and (t := _moment(x[0], ctx.tz)) is not None and t >= busy]
        samples = first[-1:] if first else []
    if {"finished", "finished_again"} & set(d.events) and d.started_at is not None and d.finished_at is not None:
        last = {"started": d.started_at.isoformat(), "finished": d.finished_at.isoformat()}
    reading = None
    if inp.kind in ("trigger", "state") and inp.new is not None and inp.entity == settings.get("power"):
        reading = _watts(inp.new)
    elif inp.kind == "start":
        reading = _watts(ctx.states.get(settings["power"])) if settings.get("power") else None
    busy_now = d.state == RUNNING or d.snapshot().get("busy_since") is not None
    if reading is not None and busy_now:
        when = _moment(samples[-1][0], ctx.tz) if samples else None
        if when is None or ctx.now - when >= CHART_EVERY:
            samples.append([ctx.now.isoformat(), round(reading, 1) if reading % 1 else int(reading)])
    out: dict[str, Any] = {"power": samples[-CHART_POINTS:]}
    if last:
        out["last"] = last
    return out


def _minutes(n: int) -> str:
    """"38 min", "1 h 42 min"."""
    h, mi = divmod(n, 60)
    return f"{h} h {mi} min" if h else f"{mi} min"


register(Appliance())
