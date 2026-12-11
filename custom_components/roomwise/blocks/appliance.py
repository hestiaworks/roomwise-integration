"""Appliance cycle: tell someone when a washer or dryer starts and finishes. Pure module.

Watches a cycle sensor (the Appliance Cycle template sensor: states `idle`, `running`,
`finished`; attributes `started_at`, `finished_at`, `energy_kwh`, `cost`). Only real
transitions count, as in the old `appliance_notify` blueprint: `idle`/`finished` →
`running` is "started", `running` → `finished` is "finished"; anything through
`unavailable` or `unknown` is neither.

Each gives an outcome and, when its notice is switched on, one `notify` command
(title: the appliance's name; message: `message()`). The blueprint's wording is kept:
"🧺 Washing machine started · 19:20" and "🧺 Washing machine finished · 1h 42m · 0.90 kWh
· 4.32 UAH" (energy and cost only when the sensor gives numbers; the duration runs from
`started_at` to `finished_at`, else to now; without `started_at` there is none).

Settings: `{sensor, name, emoji: "🧺", currency: "UAH", targets: [notify...],
notify_start: true, notify_finish: true}`. Memory: `{"since": iso|null}` (when the
running cycle was seen to start, for the card).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import datetime, tzinfo
from typing import Any, Literal

from ..model import Action
from . import register
from .base import Command, Ctx, Input, Link, LogLine, Outcome, Result
from .pause import hhmm, name_of

STARTED_FROM = ("idle", "finished")
EMOJI, CURRENCY = "🧺", "UAH"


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


def _duration(attrs: Mapping, now: datetime, tz: tzinfo) -> str:
    started = _moment(attrs.get("started_at"), tz)
    if started is None:
        return ""
    end = _moment(attrs.get("finished_at"), tz) or now
    minutes = max(0, round((end - started).total_seconds() / 60))
    return f"{minutes // 60}h {minutes % 60}m" if minutes >= 60 else f"{minutes}m"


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


class Appliance:
    kind = "appliance_cycle"
    outcomes: tuple[str, ...] = ("started", "finished")

    def watches(self, settings: Mapping) -> frozenset[str]:
        return frozenset([settings["sensor"]]) if settings.get("sensor") else frozenset()

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = {"since": memory.get("since")}
        if inp.kind not in ("trigger", "state") or inp.entity != settings.get("sensor"):
            return Result(mem)
        what = _transition(inp)
        if what is None:
            return Result(mem)
        mem["since"] = ctx.now.isoformat() if what == "started" else None
        name = str(settings.get("name") or name_of(ctx, settings["sensor"]))
        text = message(what, name, str(settings.get("emoji") or EMOJI), str(settings.get("currency") or CURRENCY),
                       inp.new.attrs, ctx.now, ctx.tz)
        targets = tuple(settings.get("targets") or ())
        if not settings.get(f"notify_{'start' if what == 'started' else 'finish'}", True) or not targets:
            return Result(mem, outcomes=(Outcome(what),))
        who = ", ".join(name_of(ctx, t) for t in targets)
        chain = (Link("sensor", name, what),)
        line = LogLine(ctx.now, text, f"Told {who}", f"{text}: told {who}.", chain)
        action = Action("notify", targets, params={"title": name, "message": text})
        return Result(mem, outcomes=(Outcome(what),), commands=(Command(action, f"{name} {what}"),), log=(line,))

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        since = _moment(memory.get("since"), ctx.tz)
        if since is not None:
            return {"live": f"Running since {hhmm(ctx, since)}", "live_sub": "Tells you when it finishes"}
        return {"live": "Not running", "live_sub": "Tells you when a cycle starts or finishes"}


register(Appliance())
