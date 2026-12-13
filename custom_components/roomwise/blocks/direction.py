"""Direction (passage): two sensors tell which way someone went. Pure module.

`a` is the bottom sensor, `b` the top: `a` then `b` within `window_s` is "up", `b`
then `a` is "down"; a first sensor with no second within the window is "one_end".
Only an `off -> on` counts as someone there. The bottom's distance filter
(`a_distance`, `a_max_m`; None or 0 = off, a sensor without a value counts, a reading of 0 is
"nobody seen": not within) keeps
walk-pasts at the bottom from starting a passage; a bottom reading that completes
top-then-bottom is never filtered. The top's (`b_distance`, `b_max_m`, the same rules)
decides whether the top counts at all: a far top reading neither starts nor ends a
passage, going up too (someone walking past upstairs). A sensor that turns on while its distance
(with a limit) still reads 0 has not arrived yet: its first reading within the limit is the arrival
(`basic.comes_near`), and a trip's `m` is that reading. The same sensor firing again
before the window ends restarts it.

Every passage, one-end and ignored reading becomes a trip `{at, dir, s, m, ignored,
did}` (`at` = the first sensor's time, `m` = the bottom distance in metres). Trips
are recorded whether or not the lane's `if` passed (state inputs, F5b); outcomes
are given only when a sensor of the trip came as a trigger (the lane lit the
stairs) — the window's one-end only when its first sensor did. Each outcome
carries `data["period"]`: the period the stairs were lit in (read at the first
sensor, or at the second when only the second came as a trigger).

`admits` tells the engine whether the lane may act on a trigger: a bottom reading
that would start a passage counts only within the limit, so a far walk-past
neither lights nor counts (the same decision `step` makes).

A passage (and a one-end) given as an outcome writes its Activity line: "Going down
(5.5 s, 2.4 m)" with the trip's "what it did" and the period. Texts from the recipe
(`did`, `say`) may name entities as `{light.kitchen_led}`: they read as their names.

Settings: `{a, b, a_distance?, a_max_m, b_distance?, b_max_m?, window_s, did?, say?}` (`did`: see `_did`;
`say`: `{outcome: {period: {"so": the sentence after the trip's, "light": [name, sub]}}}`). Memory:
`{first: "a"|"b", at: iso, a_m, period, live}` while a passage is open (`live`: the
first came as a trigger), plus `last`: the last trip that was not ignored (for the card).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from . import register
from .base import Ctx, Input, Link, LogLine, Outcome, Result, Timer
from .basic import comes_near
from .gates import nobody, to_cm, within
from .pause import hhmm, name_of

WINDOW = "window"
_FLIGHT = ("first", "at", "a_m", "period", "live")
_END = {"a": "bottom", "b": "top"}
_ARROW = {"up": "↑ Going up", "down": "↓ Going down", "near": "One end only"}
_DID = {"up": "Going up", "down": "Going down", "one_end": "One end only"}
_ENTITY = re.compile(r"\{([a-z0-9_]+\.[a-z0-9_]+)\}")


def _window(settings: Mapping) -> float:
    return float(settings.get("window_s") or 30)


def _distance(settings: Mapping, end: str, ctx: Ctx) -> tuple[float | None, bool]:
    """One end's distance in metres (None: no sensor or no value) and whether it counts."""
    sensor = settings.get(f"{end}_distance")
    r = ctx.states.get(sensor) if sensor else None
    v = r.number() if r is not None else None
    m = round(to_cm(v, r.attrs.get("unit_of_measurement")) / 100, 2) if v else None  # 0: nobody seen
    counts = within({sensor: r} if sensor else {}, settings.get(f"{end}_max_m")) is not False
    return m, counts


def _bottom(settings: Mapping, ctx: Ctx) -> tuple[float | None, bool]:
    return _distance(settings, "a", ctx)


def _num(v: float) -> str:
    return f"{v:g}"


def _trip(at: datetime, dir_: str, s: float | None, m: float | None, did: str, ignored: bool = False) -> dict:
    return {"at": at, "dir": dir_, "s": s, "m": m, "ignored": ignored, "did": did}


def _named(text: str, ctx: Ctx) -> str:
    """`{light.kitchen_led}` in a recipe's text becomes the light's name."""
    return _ENTITY.sub(lambda m: name_of(ctx, m.group(1)), text)


def _did(settings: Mapping, outcome: str, period: str, gave: bool, ctx: Ctx) -> str:
    """A trip's "What it did". Seam for the recipe: `settings["did"]` maps an outcome to its
    text, or to a text per period ("Stairs 10 %, Kitchen LED 40 % for 3 min"; one end:
    "One end only · stairs lit 20 s"); without one, the outcome in words."""
    if not gave:
        return f"{period.capitalize()} · nothing to do"
    own = (settings.get("did") or {}).get(outcome)
    if isinstance(own, Mapping):
        own = own.get(period)
    return _named(own, ctx) if own else _DID[outcome]


def _say(settings: Mapping, outcome: str, period: str, ctx: Ctx) -> tuple[str, list[str] | None]:
    said = ((settings.get("say") or {}).get(outcome) or {}).get(period) or {}
    light = said.get("light")
    return _named(said.get("so") or "", ctx), [_named(x, ctx) for x in light] if light else None


def _from(ctx: Ctx, period: str) -> str:
    """"from 23:00", "from sunset", "from sunset + 130 min" — when the period starts."""
    start = getattr(ctx.house, period, None)
    if start is None:
        return ""
    if start.kind == "fixed":
        return f"from {start.time}"
    off = start.offset_min
    return f"from {start.kind}" + (f" {'+' if off > 0 else '−'} {abs(off)} min" if off else "")


class Direction:
    kind = "direction"
    outcomes: tuple[str, ...] = ("up", "down", "one_end")

    def watches(self, settings: Mapping) -> frozenset[str]:
        """Both sensors, and each one's distance sensor when it has a limit (a reading coming
        within it while the sensor stays on is an arrival)."""
        return frozenset(e for e in (settings.get("a"), settings.get("b"),
                                     settings.get("a_distance") if settings.get("a_max_m") else None,
                                     settings.get("b_distance") if settings.get("b_max_m") else None) if e)

    def _end(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> str | None:
        """Which end someone arrived at with this input: its sensor turning on, or its distance
        coming within the limit while the sensor stays on (`basic.comes_near`); None: neither."""
        for end in ("a", "b"):
            if inp.entity == settings.get(end) and inp.entity is not None and self._arrived(inp):
                if self._unseen(settings, end, ctx) and not (end == "a" and self._completes(settings, memory, end, ctx)):
                    continue    # its distance still reads 0: the first near reading is the arrival
                    # (the bottom completing an open passage is never filtered; the top keeps its rule)
                return end
        for end in ("a", "b"):
            if (memory.get("arrived") or {}).get(end):
                continue    # it has arrived in this presence episode: its near readings are the same person
            if comes_near(settings.get(f"{end}_distance"), settings.get(f"{end}_max_m"), settings.get(end), "on", inp, ctx):
                return end
        return None

    @staticmethod
    def _unseen(settings: Mapping, end: str, ctx: Ctx) -> bool:
        """This end has a distance limit and its distance sensor reads 0: nobody seen yet."""
        sensor = settings.get(f"{end}_distance")
        return bool(sensor and settings.get(f"{end}_max_m") and nobody(ctx.states.get(sensor)))

    def admits(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> bool:
        """False for a bottom reading farther than the limit that would start a passage, and for
        any top reading farther than its limit."""
        end = self._end(settings, memory, inp, ctx)
        if end is None:
            return True
        if end == "b":
            return _distance(settings, "b", ctx)[1]
        return self._completes(settings, memory, "a", ctx) or _bottom(settings, ctx)[1]

    @staticmethod
    def _completes(settings: Mapping, memory: Mapping, end: str, ctx: Ctx) -> bool:
        """This sensor ends an open passage (the other end saw someone within the window)."""
        first = memory.get("first")
        return bool(first) and first != end and (
            ctx.now - datetime.fromisoformat(memory["at"]) <= timedelta(seconds=_window(settings)))

    # ---- one input ------------------------------------------------------------------

    def step(self, settings: Mapping, memory: Mapping, inp: Input, ctx: Ctx) -> Result:
        mem = dict(memory)
        out: list[Outcome] = []
        trips: list[dict] = []
        timers: list[Timer] = []
        cancel: list[str] = []
        lines: list[LogLine] = []
        window = timedelta(seconds=_window(settings))
        self._episodes(settings, mem, inp, ctx)

        if inp.kind == "start" and mem.get("first"):
            timers.append(Timer(WINDOW, datetime.fromisoformat(mem["at"]) + window))
        elif inp.kind == "timer" and inp.timer == WINDOW and mem.get("first"):
            self._one_end(settings, mem, ctx, out, trips, lines)
        elif inp.kind in ("trigger", "state") and (end := self._end(settings, mem, inp, ctx)) is not None:
            live = inp.kind == "trigger"
            if mem.get("first") and ctx.now - datetime.fromisoformat(mem["at"]) > window:
                self._one_end(settings, mem, ctx, out, trips, lines)  # its window passed while nobody could say so
            if end == "b" and not _distance(settings, "b", ctx)[1]:
                self._ignored(settings, "b", ctx, trips, lines)  # walking past upstairs: the passage stays as it was
            elif self._completes(settings, mem, end, ctx):
                self._passage(settings, mem, end, live, ctx, out, trips, lines)
                cancel.append(WINDOW)
            else:
                self._first(settings, mem, end, live, ctx, trips, timers, lines)

        if not mem.get("first") and not timers:
            cancel.append(WINDOW)
        return Result(mem, outcomes=tuple(out), timers=tuple(timers), cancel=tuple(dict.fromkeys(cancel)),
                      log=tuple(lines), trips=tuple(trips))

    @staticmethod
    def _episodes(settings: Mapping, mem: dict, inp: Input, ctx: Ctx) -> None:
        """`arrived`: the ends that have counted in their sensor's current presence episode; an end's sensor
        turning off (or not being on at a start) ends its episode."""
        arrived = dict(mem.get("arrived") or {})
        for end in ("a", "b"):
            sensor = settings.get(end)
            if not arrived.get(end) or not sensor:
                continue
            if inp.kind == "start":
                r = ctx.states.get(sensor)
                gone = r is None or r.state != "on"
            else:
                gone = inp.entity == sensor and inp.new is not None and inp.new.state != "on"
            if gone:
                arrived.pop(end)
        if arrived:
            mem["arrived"] = arrived
        else:
            mem.pop("arrived", None)

    def _arrived(self, inp: Input) -> bool:
        return (inp.new is not None and inp.new.state == "on"
                and (inp.old is None or inp.old.state == "off"))

    def _first(self, settings, mem: dict, end: str, live: bool, ctx: Ctx, trips, timers, lines) -> None:
        m = None
        if end == "a":
            m, counts = _bottom(settings, ctx)
            if not counts:
                self._ignored(settings, "a", ctx, trips, lines)
                return
        again = mem.get("first") == end
        mem["arrived"] = {**(mem.get("arrived") or {}), end: True}
        mem.update(first=end, at=ctx.now.isoformat(), a_m=m,
                   period=mem["period"] if again else ctx.period,
                   live=(bool(mem.get("live")) or live) if again else live)
        timers.append(Timer(WINDOW, ctx.now + timedelta(seconds=_window(settings))))

    def _ignored(self, settings, end: str, ctx: Ctx, trips, lines) -> None:
        """A reading farther than its end's limit: a trip marked ignored (`m` is the bottom's
        distance, so a top one has none) and its Activity line."""
        m = _distance(settings, end, ctx)[0]
        limit = _num(float(settings[f"{end}_max_m"]))
        trips.append(_trip(ctx.now, "near", None, m if end == "a" else None, f"Ignored: farther than {limit} m",
                           ignored=True))
        lines.append(self._ignored_line(settings, ctx, m, limit, end))

    def _passage(self, settings, mem: dict, end: str, live: bool, ctx: Ctx, out, trips, lines) -> None:
        at = datetime.fromisoformat(mem["at"])
        mem["arrived"] = {**(mem.get("arrived") or {}), end: True}
        dir_ = "up" if mem["first"] == "a" else "down"
        m = mem.get("a_m") if dir_ == "up" else _bottom(settings, ctx)[0]
        # The stairs were lit by the first sensor if it came as a trigger, else by this one.
        period = ctx.period if live and not mem.get("live") else mem["period"]
        gave = live or bool(mem.get("live"))
        trip = _trip(at, dir_, round((ctx.now - at).total_seconds(), 1), m, _did(settings, dir_, period, gave, ctx))
        trips.append(trip)
        if gave:
            out.append(Outcome(dir_, {"period": period}))
            lines.append(self._passage_line(settings, ctx, trip, period, at))
        self._done(mem, trip)

    def _one_end(self, settings, mem: dict, ctx: Ctx, out, trips, lines) -> None:
        live = bool(mem.get("live"))
        trip = _trip(datetime.fromisoformat(mem["at"]), "near", None, mem.get("a_m"),
                     _did(settings, "one_end", mem["period"], live, ctx))
        trips.append(trip)
        if live:
            out.append(Outcome("one_end", {"period": mem["period"]}))
            lines.append(self._one_end_line(settings, ctx, trip, mem["first"], mem["period"]))
        self._done(mem, trip)

    def _done(self, mem: dict, trip: dict) -> None:
        for k in _FLIGHT:
            mem.pop(k, None)
        mem["last"] = {**trip, "at": trip["at"].isoformat()}

    # ---- Activity -------------------------------------------------------------------------

    def _passage_line(self, settings, ctx: Ctx, trip: dict, period: str, at: datetime) -> LogLine:
        """As the canvas: "Going down (5.5 s, 2.4 m)" · "Stairs 10 %, Kitchen LED 40 % for 3 min · night"."""
        dir_, secs, m = trip["dir"], _num(trip["s"]), trip["m"]
        away = f"{_num(m)} m" if m is not None else None
        what = f"{_DID[dir_]} ({secs} s" + (f", {away})" if away else ")")
        if dir_ == "down":
            head = (f"Someone came down the stairs: the top sensor saw them first, the bottom one {secs} s later"
                    + (f" and {away} away." if away else "."))
            sensors = [Link("sensor", name_of(ctx, settings["b"]), f"{at.astimezone(ctx.tz):%H:%M:%S} · top"),
                       Link("sensor", name_of(ctx, settings["a"]),
                            f"{ctx.now.astimezone(ctx.tz):%H:%M:%S}" + (f" · {away}" if away else ""))]
        else:
            head = (f"Someone went up: the bottom sensor saw them" + (f" {away} away" if away else "")
                    + f", the top one {secs} s later.")
            sensors = [Link("sensor", name_of(ctx, settings["a"]),
                            f"{at.astimezone(ctx.tz):%H:%M:%S}" + (f" · {away}" if away else "")),
                       Link("sensor", name_of(ctx, settings["b"]), f"{ctx.now.astimezone(ctx.tz):%H:%M:%S}")]
        block = Link("blk", f"Direction: {dir_}", f"{secs} s, within {_num(_window(settings))} s")
        return self._line(settings, ctx, dir_, period, what, trip["did"], head, [*sensors, block], key=True)

    def _one_end_line(self, settings, ctx: Ctx, trip: dict, first: str, period: str) -> LogLine:
        end, other = _END[first], _END["b" if first == "a" else "a"]
        window = _num(_window(settings))
        head = f"Only the {end} sensor saw someone: nothing at the {other} within {window} s."
        chain = [Link("sensor", name_of(ctx, settings[first]), end),
                 Link("blk", "Direction: one end", f"nothing at the {other} within {window} s")]
        return self._line(settings, ctx, "one_end", period, f"One end only ({end})", trip["did"], head, chain,
                          key=False)

    def _line(self, settings, ctx: Ctx, outcome: str, period: str, what: str, did: str, head: str,
              chain: list[Link], key: bool) -> LogLine:
        so, light = _say(settings, outcome, period, ctx)
        sentence = head + (f" {so}" if so else "")
        chain = [*chain, Link("cond", period.capitalize(), _from(ctx, period))]
        if light:
            chain.append(Link("light", light[0], light[1]))
        return LogLine(ctx.now, what, f"{did} · {period}", sentence, tuple(chain), key=key)

    def _ignored_line(self, settings, ctx: Ctx, m: float, limit: str, end: str = "a") -> LogLine:
        """As the canvas: the log view puts the automation's name in front of `what`."""
        name, away = name_of(ctx, settings[end]), f"{_num(m)} m"
        where = "downstairs" if end == "a" else "upstairs"
        return LogLine(ctx.now, f"{_END[end].capitalize()} sensor {away} away", f"Farther than {limit} m · ignored",
                       f"The {_END[end]} sensor saw someone {away} away. It only counts within {limit} m, "
                       f"so this was someone walking past {where} and nothing was lit.",
                       (Link("sensor", name, away), Link("cond no", f"Within {limit} m", "no"),
                        Link("light no", "Nothing lit", "")), key=False)

    # ---- what the card shows -------------------------------------------------------------

    def live(self, settings: Mapping, memory: Mapping, ctx: Ctx) -> Mapping[str, Any]:
        first = memory.get("first")
        if first:
            until = datetime.fromisoformat(memory["at"]) + timedelta(seconds=_window(settings))
            other = _END["b" if first == "a" else "a"]
            return {"live": f"Someone at the {_END[first]}",
                    "live_sub": f"waiting for the {other} until {until.astimezone(ctx.tz):%H:%M:%S}"}
        last = memory.get("last")
        if not last:
            return {"live": "No trips yet", "live_sub": ""}
        head = _ARROW[last["dir"]]
        parts = [head, *((f"{_num(last['s'])} s",) if last.get("s") is not None else ()),
                 *((f"{_num(last['m'])} m",) if last.get("m") is not None else ())]
        return {"live": " · ".join(parts), "live_sub": f"at {hhmm(ctx, datetime.fromisoformat(last['at']))}"}


register(Direction())
