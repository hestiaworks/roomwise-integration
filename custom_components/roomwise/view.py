"""The data the sidebar page reads: Now, Automations, Settings' day line, one automation. Pure module.

`build_data(coordinator, now)` is what the coordinator keeps as `data` and pushes to the page on every
change; `automation_detail` is one automation's screens; `day_line_view` is Settings' timeline.

The coordinator is used through a small surface (a test passes a stand-in): `config` (`house`,
`automations`, `taken_ids`), `runtime.runs`, `history` (`entries`, `trips`), `failed`, `buttons_heard`,
`rows_of(a)`, `ctx(now, a=None)` (period, readings, names, tz, house), `area_name(a)`, `entity_area(id)`,
`sun_for(day)`, `known()`.

What is "happening now": a staircase passage still lit, a fan run (humidity or clearing the air), a
light left off by hand, a gentle move, an appliance cycle. A motion light that is simply lit counts as
running (the Automations filter) but is routine, so it is left out of "Happening now".
"""

from __future__ import annotations

import re
from collections import ChainMap
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any

from . import blocks, periods, problems, recipes, sentence, trips
from .activity import today_key
from .blocks.gates import NEVER_DISTANCE, limited_distances, never_distance
from .blocks.humidity import LOOK_BACK_S, margin_of, samples_of
from .blocks.pause import hhmm
from .blocks.presence import _all_lights
from .house import HouseSettings, own_keys, resolve
from .importer import switch_on_words
from .gentle.block import covers_of
from .model import Automation, lanes, row_to_dict, validate_rows
from .recipes import kinds_buttons
from .recipes.kinds import kind_words, with_house_levels
from .sentence import C, W

_ARROW = {"up": "↑ Going up", "down": "↓ Going down", "near": "One end only"}
_WORD = {"up": "Going up", "down": "Going down", "near": "One end only"}
_BAR = 14  # the humidity chart: the margin band is 14 units tall, the baseline at y = 80
_BASE_Y, _OFF_Y = 80, 66
_NOTHING = "Nothing running."


# --- small helpers ------------------------------------------------------------------

def _walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def _parts(parts) -> list[dict]:
    """Parts as the page reads them; a chip the Steps editor can change also says what it edits."""
    return [{"text": p.text, "cls": p.cls, **({"edit": dict(p.edit)} if p.edit else {})} for p in parts]


def _g(v: float) -> str:
    return f"{v:g}"


def _first_lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def _when(at: datetime, now: datetime, tz) -> str:
    """"01:09" today, "yesterday 19:20", "Mon 9 Dec 19:20"."""
    day, today = at.astimezone(tz).date(), now.astimezone(tz).date()
    t = at.astimezone(tz).strftime("%H:%M")
    if day == today:
        return t
    if day == today - timedelta(days=1):
        return f"yesterday {t}"
    return f"{day:%a} {day.day} {day:%b} {t}"


def _starts(h: HouseSettings) -> dict:
    return {"day": h.day, "evening": h.evening, "night": h.night}


def _day_start(now: datetime, tz) -> datetime:
    local = now.astimezone(tz)
    return datetime.combine(local.date(), datetime.min.time(), tz).astimezone(timezone.utc)


def _period_until(co, now: datetime, ctx) -> tuple[str, str]:
    """("night", "07:58"): the period now and when it ends."""
    h = co.config.house
    at = periods.next_change(now, _starts(h), co.sun_for, ctx.tz)
    return ctx.period, at.astimezone(ctx.tz).strftime("%H:%M")


def names_for(co, ctx, rows) -> Mapping[str, str]:
    """The names, plus `area:<entity_id>` for what a wall switch acts on ("kitchen lights off")."""
    extra: dict[str, str] = {}
    for r in _walk(rows):
        if r.action is not None:
            for t in r.action.targets:
                area = co.entity_area(t)
                if area:
                    extra[f"area:{t}"] = area
    return ChainMap(extra, ctx.names) if extra else ctx.names


# --- one automation's live state ---------------------------------------------------------

def stair_form(rows, form: Mapping) -> Mapping | None:
    """What the staircase screens read, as the Staircase form names it: the form itself, or (an own
    copy, your own steps) the Direction block's settings and the lights its lane and its "down"
    branch turn on. None without a Direction block. A form with lights by time of day (0.3) reads its
    lights and their levels from the rows as an own copy does: a period's level while its lights
    share one."""
    row = next((r for r in _walk(rows) if r.kind == "block" and r.block == "direction"), None)
    if row is None:
        return None
    if "window_s" in form and not isinstance(form.get("lights"), Mapping):
        return form
    s = row.settings
    lit = next((r.action for _w, lane in lanes(rows) if row in lane for r in lane
                if r.kind == "then" and r.action is not None and r.action.kind == "light_on"), None)
    down = next((r.action for r in row.branches.get("down", ()) if r.action is not None and r.action.kind == "light_on"), None)
    if "window_s" in form:
        return {**form, "lights": list(lit.targets) if lit is not None else [],
                "down_lights": list(down.targets) if down is not None else [],
                **{f"{p}_pct": _stair_pct(lit, p) for p in ("evening", "night")},
                **{f"down_{p}_pct": _stair_pct(down, p) for p in ("evening", "night")}}
    pct = _stair_pct
    return {"bottom": s.get("a"), "top": s.get("b"), "bottom_distance": s.get("a_distance"), "max_m": s.get("a_max_m"),
            "window_s": s.get("window_s"), "lights": list(lit.targets) if lit is not None else [],
            "down_lights": list(down.targets) if down is not None else [],
            "keep_on_while": down.keep_on_while if down is not None else None,
            **{f"{p}_pct": pct(lit, p) for p in ("evening", "night")},
            **{f"down_{p}_pct": pct(down, p) for p in ("evening", "night")}}


def _stair_pct(act, period: str) -> int | None:
    """A light_on's level in a period: its brightness for it, or the one level its lights share."""
    if act is None:
        return None
    if act.levels:
        pcts = set((act.levels.get(period) or {}).values())
        return pcts.pop() if len(pcts) == 1 else None
    return act.brightness.get(period) if isinstance(act.brightness, Mapping) else None


def _primary(rows, run):
    """(row, block, memory) of the block whose live state the card shows: the first block with a
    `live`; of a wall switch's buttons, the one pressed last."""
    found = []
    for r in _walk(rows):
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        if block is not None and hasattr(block, "live"):
            found.append((r, block, dict(run.memory.get(r.id, {})) if run is not None else {}))
    if found and found[0][1].kind == "button":
        return max(found, key=lambda f: f[2].get("at") or "")
    return found[0] if found else None


def _spark(samples, baseline: float, margin: float, now: datetime) -> tuple[str, list[tuple[float, float]]]:
    """The humidity polyline for a 100 x 100 box: the last 35 min on x, the baseline at y 80 and the
    point the fan goes off at y 66; one more point at the right edge (a sensor reports on change)."""
    start = now - timedelta(seconds=LOOK_BACK_S)
    scale = _BAR / max(margin, 1)
    pts: list[tuple[float, float]] = []
    carry = None
    for s in samples:
        if s.at < start:
            carry = s
            continue
        pts.append((s.at, s.value))
    if carry is not None:
        pts.insert(0, (start, carry.value))
    if not pts:
        return "", []
    pts.append((now, pts[-1][1]))
    out = [(round(min(max((t - start).total_seconds() / LOOK_BACK_S * 100, 0), 100), 1),
            round(min(max(_BASE_Y - (v - baseline) * scale, 0), 100), 1)) for t, v in pts]
    return " ".join(f"{_g(x)},{_g(y)}" for x, y in out), out


def _live_of(co, a: Automation, rows, run, ctx, now: datetime, form: Mapping) -> dict:
    """The card's live part for an automation that is switched on."""
    out: dict[str, Any] = {"running": False, "held": False, "live": "", "live_sub": "", "short": "",
                           "state": None, "dot": "on", "word": None, "idle": None, "spark": "", "spark_aria": "",
                           "hero": "", "hero_sub": "", "hero_cls": "", "facts": [], "extra": {}}
    picked = _primary(rows, run)
    if picked is None:
        return out
    row, block, mem = picked
    live = dict(block.live(row.settings, mem, ctx))
    out["live"], out["live_sub"] = live.get("live", ""), live.get("live_sub", "")
    out["hero"], out["hero_sub"] = live.get("hero", out["live"]), live.get("hero_sub", out["live_sub"])
    out["facts"] = [{"k": k, "v": v} for k, v in live.get("facts", ())]
    out["short"] = out["live"]
    handler = _HANDLERS.get(block.kind)
    if handler is not None:
        handler(out, co, a, row, mem, run, ctx, now, stair_form(rows, form) or form, live)
    return out


def _direction(out, co, a, row, mem, run, ctx, now, form, live) -> None:
    last, tz = mem.get("last"), ctx.tz
    if mem.get("first"):
        out.update(running=True, state=live["live"] + (f" · {live['live_sub']}" if live["live_sub"] else ""))
        return
    if not last:
        return
    d, period = last["dir"], ctx.period
    lit_period = period in ("evening", "night")
    stairs, down = list(form.get("lights") or ()), list(form.get("down_lights") or ())
    waiting = [p for p in run.pending.values() if p.due > now and not p.kept and p.action.targets]
    # the passage is "on" while its longest light is: the going-down light(s), else the stairs
    longest = [p for p in waiting if p.action.targets[0] in (down if d == "down" and down else stairs)]
    if not longest:
        return
    until = hhmm(ctx, max(p.due for p in longest))
    name = lambda e: ctx.names.get(e) or e  # noqa: E731
    if d == "down" and down:
        pct = form.get(f"down_{period}_pct") if lit_period else None
        what = f"{', '.join(name(e) for e in down)}{f' {_g(pct)} %' if pct is not None else ''} until {until}"
    else:
        what = f"stairs lit until {until}"
    off_in = [p.due for p in waiting if p.action.targets[0] in stairs]
    hero_sub = what + (f" · stairs off in {int((min(off_in) - now).total_seconds())} s" if off_in and down and d == "down" else "")
    day = co.history.trips(a.id, _day_start(now, tz), now + timedelta(days=1))
    real = [t for t in day if not t.get("ignored")]
    count = f"today {sum(t['dir'] == 'up' for t in real)} up, {sum(t['dir'] == 'down' for t in real)} down"
    stairs_pct = f"Stairs {_g(form[f'{period}_pct'])} %" if lit_period and form.get(f"{period}_pct") is not None else ""
    out.update(running=True, state=f"{_WORD[d]} · {what}", dot="down" if d == "down" else "on",
               short=f"{_ARROW[d]} · until {until}",
               live_sub=" · ".join(x for x in (stairs_pct, what, count) if x),
               hero=_ARROW[d], hero_cls="down" if d == "down" else "", hero_sub=hero_sub,
               word=f"{_first_lower(_WORD[d])} · {datetime.fromisoformat(last['at']).astimezone(tz):%H:%M} · {period}")


def _fan(out, co, a, row, mem, run, ctx, now, form, live) -> None:
    clear = mem.get("clear") or {}
    if mem.get("rule") == "humidity":
        state = f"{out['hero']} · {out['hero_sub'].removeprefix('Humidity ')}"
        samples = samples_of(mem)
        spark, _pts = _spark(samples, float(mem["baseline"]), margin_of(row.settings), now)
        if samples:
            lo, hi = min(s.value for s in samples), max(s.value for s in samples)
            out["spark_aria"] = (f"Humidity: {_g(mem['baseline'])} % before, up to {_g(hi)} %, now "
                                 f"{_g(samples[-1].value)} %" if hi > lo else f"Humidity {_g(samples[-1].value)} %")
        out.update(running=True, state=state, spark=spark,
                   word=f"fan on · humidity {_g(samples[-1].value)} %" if samples else "fan on")
        out["extra"] = {"samples": samples, "baseline": float(mem["baseline"]), "margin": margin_of(row.settings),
                        "started": mem.get("started")}
    elif mem.get("rule") == "clear_air" or clear.get("fan_on"):
        sub = re.sub(r" · off at \d\d:\d\d$", "", live.get("hero_sub", ""))
        ends = clear.get("ends")
        out.update(running=True, state=f"{live.get('hero', live['live'])} · {_first_lower(sub)}",
                   word=f"clearing the air · fan off at {hhmm(ctx, datetime.fromisoformat(ends))}" if ends
                   else "clearing the air")
        out["extra"] = {"clear": clear, "after_s": row.settings.get("after_s")}


def _seen(row, ctx, now: datetime) -> str:
    """"someone there", "someone seen 2 min ago" (the last sensor to go clear), "nobody"."""
    readings = [r for e in row.settings.get("sensors") or () if (r := ctx.states.get(e)) is not None]
    if any(r.state == "on" for r in readings):
        return "someone there"
    last = max((r.changed for r in readings if r.changed is not None), default=None)
    if last is None:
        return "nobody"
    mins = int((now - last).total_seconds() // 60)
    return "someone seen just now" if mins < 1 else f"someone seen {mins} min ago" if mins < 60 else "nobody"


def _presence(out, co, a, row, mem, run, ctx, now, form, live) -> None:
    if mem.get("paused") is not None:
        out.update(running=True, held=True, dot="warn", short="Left off by hand",
                   state=f"Left off by hand · {live['live_sub']}", word="someone there · light left off by hand")
    elif mem.get("lit"):
        pct = mem.get("pct")
        seen = _seen(row, ctx, now)
        out.update(running=True, word=(f"lit {pct} %" if pct is not None else "lit") + ("" if seen == "nobody" else f" · {seen}"))
    else:
        if out["live"] == "Off":
            out["short"] = ""
        lit = any((r := ctx.states.get(e)) is not None and r.state == "on" for e in _all_lights(row.settings))
        seen = _seen(row, ctx, now)
        out["idle"] = f"{'lit' if lit else 'dark'} · {'nobody' if seen.startswith('someone seen') else seen}"


def _gentle(out, co, a, row, mem, run, ctx, now, form, live) -> None:
    if "gently" in out["live"]:
        out.update(running=True, state=f"{out['live']} · {out['live_sub']}", word=_first_lower(out["live"]))
        return
    # at rest: where the curtains are
    said = {(ctx.states.get(c) or _NO_READING).state for c in covers_of(row.settings)}
    if said == {"closed"}:
        out["idle"] = "curtains closed"
    elif said == {"open"}:
        out["idle"] = "curtains open"
    elif said & {"open", "closed"}:
        out["idle"] = "curtains partly open"


def _appliance(out, co, a, row, mem, run, ctx, now, form, live) -> None:
    if out["live"].startswith(("Running since", "Running ·")):
        out.update(running=True, state=f"{out['live']} · {out['live_sub']}", word=_first_lower(out["live"]))
    if live.get("cycle") is not None:
        out["extra"] = {"cycle": live["cycle"], "pw": live.get("pw", ())}


_NO_READING = blocks.base.Reading("unknown")

_HANDLERS = {"direction": _direction, "fan_rule": _fan, "presence_light": _presence, "gentle_move": _gentle,
             "appliance_cycle": _appliance}


# --- the card -----------------------------------------------------------------------------

def _last_ran(co, a: Automation, now: datetime, tz, entries=None) -> tuple[str, int]:
    """("Last ran 01:09" | "", the key entries today). `entries`: its own, when the caller has them."""
    if entries is None:
        entries = co.history.entries(now - timedelta(days=14), now + timedelta(days=1), a.id)
    if not entries:
        return "", 0
    last = max(entries, key=lambda e: e.at)
    today = _day_start(now, tz)
    return f"Last ran {_when(last.at, now, tz)}", sum(1 for e in entries if e.key and e.at >= today)


def _q(field: str, label: str, val: float, unit: str, step: float, scale: float = 1) -> dict:
    return {"field": field, "label": label, "val": _g(val / scale if scale != 1 else val), "unit": unit,
            "step": step, "scale": scale}


def _level_of(lights: Any, period: str, house: HouseSettings) -> int | None:
    """The one level a period's dimmable lights share (their own, else the house's); None when
    they differ or it has none."""
    lv = with_house_levels(lights, house.brightness).get(period) if isinstance(lights, Mapping) else None
    pcts = {(lv.get("levels") or {}).get(e) for e in lv.get("dimmable") or ()} if isinstance(lv, Mapping) else set()
    return pcts.pop() if len(pcts) == 1 and None not in pcts else None


def quick(a: Automation, form: Mapping, names: Mapping[str, str], house: HouseSettings | None = None) -> list[dict]:
    """The expanded row's steppers (`house`: the automation's, for a light's "Same as Settings" level)."""
    if a.recipe is None:
        return []
    house = house or HouseSettings()
    r = a.recipe.id
    if r == "motion_light":
        b = form.get("brightness") or {}
        return [_q(f"brightness.{p}", label, b[p], "%", 5)
                for p, label in (("day", "Day"), ("evening", "evening"), ("night", "night")) if p in b]
    if r == "fan":
        out = [_q("margin", "Margin", form["margin"], "%", 1)] if form.get("humidity") and form.get("margin") else []
        return [*out, _q("after_s", "After the light goes off", form["after_s"], "min", 1, 60),
                _q("max_s", "At most", form["max_s"], "min", 5, 60)]
    if r == "staircase" and isinstance(form.get("lights"), (list, tuple)):  # a version 2 copy: 0.2's fields
        out = [_q("evening_pct", "Stairs evening", form["evening_pct"], "%", 5), _q("night_pct", "night", form["night_pct"], "%", 5)]
        if form.get("down_lights"):
            light = names.get(form["down_lights"][0]) or form["down_lights"][0]
            out.append(_q("down_night_pct", f"{light} night", form["down_night_pct"], "%", 5))
        return [*out, _q("window_s", "Other sensor within", form["window_s"], "s", 5)]
    if r == "staircase":
        # a level per time of day while the period's lights share one (lights by time of day)
        shown = [(p, pct) for p in ("day", "evening", "night") if (pct := _level_of(form.get("lights"), p, house)) is not None]
        out = [_q(f"lights.{p}", f"Stairs {p}" if n == 0 else p, pct, "%", 5) for n, (p, pct) in enumerate(shown)]
        down = form.get("down_lights")
        if (pct := _level_of(down, "night", house)) is not None:
            light = down["night"]["dimmable"][0]
            out.append(_q("down_lights.night", f"{names.get(light) or light} night", pct, "%", 5))
        return [*out, _q("window_s", "Other sensor within", form["window_s"], "s", 5)]
    if r == "gentle_curtains":
        return [_q("open_min", "Open over", form["open_min"], "min", 5), _q("close_min", "Close over", form["close_min"], "min", 5)]
    if r == "watchdog":
        return [_q("for_min", "Silent for", form["for_min"], "h", 1, 60)]
    return []


def _line(a: Automation, form: Mapping, rows, names) -> list[dict]:
    if a.recipe is not None and a.recipe.id in recipes.RECIPES:
        text = recipes.RECIPES[a.recipe.id].line(form, names)
    else:
        text = sentence.generic(a, rows, names)[1]
    return sentence.line(text)


def preview(a: Automation, names: Mapping[str, str], house: HouseSettings) -> list[dict]:
    """What an automation does, as the Import list shows it under each one (the card's line)."""
    rows = recipes.rows_of(a, house)
    form = recipes.effective_form(a, house) if a.recipe is not None else {}
    return _line(a, form, rows, names)


CANT_RUN = "can’t run as set up — open its Settings"


REPLACED_BY_TARIFF = "Replaced by Electricity tariff — delete it when you like"
is_tariff_sync = recipes.is_tariff_sync  # one test, shared with electricity.py


def tariff_steps_aside(co) -> bool:
    """While the Electricity tariff setting is on, Tariff sync is not offered (what exists stays)."""
    return bool(getattr(getattr(co.config, "tariff", None), "enabled", False))


def _replaced(co, a: Automation) -> str:
    """The note on a Tariff sync the tariff replaces: it sets selects, and every one is a meter the tariff sets."""
    if a.recipe is None or not is_tariff_sync(a.recipe.id) or not tariff_steps_aside(co):
        return ""
    selects = set(a.recipe.form.get("selects") or ())
    return REPLACED_BY_TARIFF if selects and selects <= set(co.config.tariff.meters) else ""


def _bare_card(a: Automation) -> dict:
    recipe = recipes.RECIPES[a.recipe.id].name if a.recipe is not None and a.recipe.id in recipes.RECIPES else "Your own steps"
    return {"id": a.id, "name": a.name, "recipe": recipe, "recipe_id": a.recipe.id if a.recipe is not None else None,
            "on": a.enabled, "old": a.replaces[0].name if a.replaces else "", "line": [], "running": False,
            "held": False, "live": "", "live_sub": "", "live_cls": "", "spark": "", "map": [], "quick": [],
            "short": "Off", "foot": "Off"}


def _broken_card(a: Automation) -> dict:
    """The card of an automation whose data can't be made: the others are still drawn."""
    return {**_bare_card(a), "line": [{"text": f"It {CANT_RUN}.", "cls": ""}], "short": "",
            "foot": "Can’t run as set up"}


def _card(co, a: Automation, rows, run, ctx, now: datetime, entries=None) -> tuple[dict, dict]:
    h = co.config.house
    form = recipes.effective_form(a, h)
    names = names_for(co, ctx, rows)
    old = a.replaces[0].name if a.replaces else ""
    line = _line(a, form, rows, names)
    ran, today_n = _last_ran(co, a, now, ctx.tz, entries)
    # Trips are a Direction block's, so an own copy of the staircase has them too
    stairs = stair_form(rows, form) is not None
    card = {**_bare_card(a), "line": line, "replaced": _replaced(co, a), "has_trips": stairs}
    if (words := _switch_on(co, a)) is not None:
        card["switch_on"] = words
    live: dict[str, Any] = {"running": False, "held": False, "state": None, "word": None, "dot": "on", "extra": {}}
    if a.enabled:
        live = _live_of(co, a, rows, run, ctx, now, form)
        short = live["short"] if live["live"] not in ("", "Off") or live["running"] else ""
        card.update(running=live["running"], held=live["held"], live=live["live"], live_sub=live["live_sub"],
                    live_cls=live["hero_cls"], spark=live["spark"],
                    spark_aria=live["spark_aria"], short=short or ran,
                    quick=quick(a, form, names, resolve(h, a.overrides)))
        foot = ran or "Not run yet"
        wall = a.recipe is not None and a.recipe.id == "wall_switch"
        if today_n and (stairs or wall):
            word = ("press", "presses") if wall else ("time", "times")
            foot += f" · {today_n} {word[today_n != 1]} today"
        card["foot"] = foot
        if a.recipe is not None and a.recipe.id == "wall_switch":
            card["map"] = [{"pos": p, "act": t} for p, t in kinds_buttons.map(form, names)]
    else:
        card["foot"] = (f"Off · the old automation “{old}” still runs until this is switched on" if old else "Off")
        if old:
            card["line"] = line + [{"text": f" · replaces the old ‘{old}’", "cls": ""}]
    return card, live


# --- problems ---------------------------------------------------------------------------

def _recipe_files(co) -> dict[str, tuple[str, list]]:
    """My recipes files that can't be used now: {id: (name, errors)}."""
    book = getattr(co, "book", None)
    if book is None:
        return {}
    used = {a.recipe.id for a in co.config.automations.values() if a.recipe is not None}
    out = {rid: (book.mine[rid].name if rid in book.mine else rid, found, rid in book.mine and rid in used)
           for rid, found in book.broken().items()}
    for name in getattr(book, "bad_names", ()):
        out[f"file:{name}"] = (name, [], False)
    if getattr(book, "folder_error", None):
        from .recipes.fileformat import FileProblem
        out[""] = ("My recipes", [FileProblem(1, f"{book.folder_error}.")], True)
    return out


def _block_files(co) -> dict[str, tuple[str, list]]:
    """My blocks files that can't be used now: {id: (name, errors, a last good version runs)}."""
    book = getattr(co, "block_book", None)
    if book is None:
        return {}
    used = book.in_use()
    out = {bid: (book.mine[bid].name if bid in book.mine else bid, found, bid in book.mine and bid in used)
           for bid, found in book.broken().items()}
    for name in getattr(book, "bad_names", ()):
        out[f"file:{name}"] = (name, [], False)
    if getattr(book, "folder_error", None):
        from .recipes.fileformat import FileProblem
        out[""] = ("My blocks", [FileProblem(1, f"{book.folder_error}.")], True)
    return out


def _covers(taken: Mapping[str, Mapping]) -> dict[str, Mapping]:
    """The gentle covers' records in `taken_ids`: automation id → {"own", "old"}."""
    return {aid: held["cover"] for aid, held in taken.items() if "cover" in held}


def problem_list(co, now: datetime, ctx=None, autos=None) -> list[problems.Problem]:
    """Everything on the Problems list now (the page's, and the health sensor's)."""
    ctx = ctx if ctx is not None else co.ctx(now)
    autos = autos if autos is not None else list(co.config.automations.values())
    engine = getattr(co.config, "engine", None)
    return problems.evaluate(
        autos, co.rows_of, co.runtime.runs, ctx.states, now, ctx.names, co.buttons_heard is not False,
        co.known(), house=co.config.house, failed=co.failed, cover_ids=_covers(co.config.taken_ids),
        broken=getattr(co, "broken", None), recipe_files=_recipe_files(co),
        extra=el.problems() if (el := getattr(co, "electricity", None)) is not None else (),
        paused=bool(getattr(engine, "paused", False)), runaways=getattr(co, "runaway", None),
        block_files=_block_files(co), distance_seen=getattr(co.runtime, "distance_seen", None))


def _problems(co, now: datetime, ctx, autos) -> list[dict]:
    found = problem_list(co, now, ctx, autos)
    by_id = {a.id: a.name for a in autos}
    return [{"key": p.key, "severity": p.severity, "title": p.title, "detail": p.detail,
             "automation_id": p.automation_id, "automation": by_id.get(p.automation_id or "", ""),
             "since": p.since.isoformat() if p.since else None} for p in found]


# --- relations --------------------------------------------------------------------------

def _node(cls: str, name: str, sub: str) -> dict:
    return {"cls": f"node {cls}", "name": name, "sub": sub}


def _chip(name: str, fan: bool = False) -> dict:
    return {"cls": "chip fn" if fan else "chip lt", "name": name}


_RUNS = ("light.", "fan.", "switch.")  # what Relations draws: what makes a light or a fan run


def _own_lane(a: Automation, rows, names: Mapping[str, str], room: str) -> dict | None:
    """Your own steps: what its WHEN rows watch → "Your own steps" → the lights and fans it switches."""
    n = lambda e: names.get(e) or e  # noqa: E731
    outs: list[str] = []
    for r in _walk(rows):
        if r.action is not None and r.action.kind in _SWITCHES:
            outs += [t for t in r.action.targets if t.startswith(_RUNS) and t not in outs]
    if not outs:
        return None
    srcs, seen = [], set()
    for when, _rest in sentence.lanes(rows):
        for t in when.triggers:
            key = t.entity or t.device_id or t.topic or t.kind
            if key in seen:
                continue
            seen.add(key)
            if t.kind == "button":
                srcs.append(_node("button", n(t.device_id or t.topic or ""), " · ".join(x for x in (t.button, t.click) if x)))
            elif t.entity:
                cls = "sensor" if t.entity.startswith(("binary_sensor.", "sensor.")) else "event"
                sub = {"on": "turns on", "off": "turns off"}.get(str(t.to), "changes")
                srcs.append(_node(cls, n(t.entity), sub))
            else:
                srcs.append(_node("event", sentence._words(t.kind).capitalize(), t.at or ""))
    return {"room": f"{room} · {a.name}", "srcs": srcs, "block": "Your own steps", "sub": f"{len(rows)} steps",
            "outs": [_chip(n(e), not e.startswith("light.")) for e in outs], "open": a.id}


_SWITCHES = ("light_on", "light_off", "toggle", "turn_on", "turn_off", "step")


def _lane(a: Automation, form: Mapping, names: Mapping[str, str], room: str, h: HouseSettings, rows=()) -> dict | None:
    if a.recipe is None:
        return _own_lane(a, rows, names, room)
    n = lambda e: names.get(e) or e  # noqa: E731
    r = a.recipe.id
    srcs: list[dict] = []
    outs: list[dict] = []
    if r == "staircase":
        form = stair_form(rows, form) or form
        far = form.get("bottom_distance") and form.get("max_m")
        srcs = [_node("sensor", n(form["bottom"]), f"within {_g(form['max_m'])} m" if far else "presence"),
                _node("sensor", n(form["top"]), "presence")]
        block, sub = "Direction", f"evening and night · {_g(form['window_s'])} s"
        outs = [_chip(n(e)) for e in form.get("lights") or ()] + [_chip(f"{n(e)} · going down") for e in form.get("down_lights") or ()]
    elif r == "motion_light":
        srcs = [_node("sensor", n(e), "presence") for e in form.get("sensors") or ()]
        block, sub = "Presence light", f"off when nobody for {sentence.num(form['off_after_s'], 's')}"
        seen: list[str] = []
        for p in (form.get("lights") or {}).values():
            for e in [*(p.get("regular") or ()), *(p.get("dimmable") or ())]:
                if e not in seen:
                    seen.append(e)
        outs = [_chip(n(e)) for e in seen]
    elif r == "fan":
        if form.get("humidity"):
            srcs = [_node("sensor", n(form["humidity"]), "humidity")]
            block = "Humidity baseline"
            sub = (f"+{_g(form['auto_rise_by'])} % in {_g(form['auto_within_s'] / 60)} min · back to "
                   f"+{_g(form['margin'])} % or {_g(form['max_s'] / 60)} min")
        else:
            srcs = [_node("event", n(form["light"]), "turns off")] if form.get("light") else []
            block, sub = "Clear the air", f"{_g(form['after_s'] / 60)} min after the light goes off"
        outs = [_chip(n(form["fan"]), True)] if form.get("fan") else []
    elif r == "wall_switch":
        srcs = [_node("button", kind_words("switches", form.get("devices"), names) or "a switch",
                      f"{len(form.get('buttons') or {})} buttons · single, double")]
        block, sub = "Button", "toggle · off · brightness steps"
        seen = []
        for clicks in (form.get("buttons") or {}).values():
            for click in (clicks or {}).values():
                for e in [*(click or {}).get("targets", ()), *([click["light"]] if (click or {}).get("light") else [])]:
                    if e not in seen:
                        seen.append(e)
        outs = [_chip(n(e), not e.startswith("light.")) for e in seen]  # a fan on a switch, too
    else:
        return None
    return {"room": f"{room} · {a.name}", "srcs": srcs, "block": block, "sub": sub, "outs": outs, "open": a.id}


# --- the page --------------------------------------------------------------------------

def build_data(co, now: datetime) -> dict:
    """Everything the page's Now and Automations screens read."""
    ctx = co.ctx(now)
    autos = list(co.config.automations.values())
    runs = co.runtime.runs
    rooms: dict[str, dict] = {}
    now_rows: list[dict] = []
    relations: list[dict] = []
    by_automation: dict[str, list] = {}  # the 14 days read once, not once per automation
    for e in co.history.entries(now - timedelta(days=14), now + timedelta(days=1)):
        by_automation.setdefault(e.automation_id, []).append(e)
    for a in autos:
        room = co.area_name(a)
        g = rooms.setdefault(room, {"room": room, "state": "", "cards": [], "_words": [], "_idle": []})
        try:  # each on its own: one that can't be drawn gets an error line, the others are drawn
            actx = co.ctx(now, a)
            rows = co.rows_of(a)
            card, live = _card(co, a, rows, runs.get(a.id), actx, now, by_automation.get(a.id, []))
            lane = _lane(a, recipes.effective_form(a, co.config.house), names_for(co, actx, rows), room,
                         co.config.house, rows) if a.enabled else None
        except Exception:  # noqa: BLE001
            g["cards"].append(_broken_card(a))
            continue
        g["cards"].append(card)
        if live["word"]:
            g["_words"].append(live["word"])
        if live.get("idle"):
            g["_idle"].append(live["idle"])
        if a.enabled and live["state"]:
            now_rows.append({"id": a.id, "name": a.name, "room": room, "state": live["state"], "dot": live["dot"]})
        if lane:
            relations.append(lane)
    areas = []
    for room, g in sorted(rooms.items(), key=lambda kv: (kv[0] == "House", kv[0].casefold())):
        # what is happening; else how the room is at rest ("dark · nobody"); the House is about no room
        words, idle = g.pop("_words"), g.pop("_idle")
        g["state"] = " · ".join(words or idle[:1]) or ("not about a room" if room == "House" else "")
        areas.append(g)
    period, until = _period_until(co, now, ctx)
    waiting = sum(1 for a in autos if a.enabled)
    rest = (f"{waiting} automation{'s are' if waiting != 1 else ' is'} waiting" if waiting
            else "No automation is switched on")
    tz = ctx.tz
    day_start = _day_start(now, tz)
    today, today_line = _today(co, now, tz, day_start)
    return {
        "period_word": f"{period.capitalize()} · until {until}",
        "problems": _problems(co, now, ctx, autos),
        "now_rows": now_rows,
        "nothing_line": f"{_NOTHING} {rest} · {period} until {until}." if not now_rows else "",
        "today": today,
        "today_line": today_line,
        "areas": areas,
        "running_count": sum(c["running"] for g in areas for c in g["cards"]),
        "relations": relations,
        "day_line": day_line_view(co.config.house, co.sun_for, now, tz),
        "made": _made(co),
        "tariff": el.view() if (el := getattr(co, "electricity", None)) is not None else None,
    }


def _made(co, automation_id: str | None = None) -> list[dict]:
    """The helpers Roomwise makes ("Made by Roomwise"), or one automation's ("Made for Home
    Assistant"); a stand-in coordinator without helpers has none."""
    hub = getattr(co, "helpers", None)
    return hub.made(automation_id) if hub is not None else []


def _today(co, now: datetime, tz, day_start: datetime):
    entries = co.history.entries(day_start, now + timedelta(days=1))
    return today_key(entries, now, tz)


# --- Settings' time of day ------------------------------------------------------------------

def day_line_view(house: HouseSettings, sun_for, now: datetime, tz=None) -> dict:
    """The day as a bar: each period's span in percent of the local day, the sun's times, the words."""
    tz = tz or now.tzinfo or timezone.utc
    spans = periods.day_line(now, _starts(house), sun_for, tz)
    lo, hi = spans[0].start, spans[-1].end
    total = (hi - lo).total_seconds()
    pct = lambda t: round((t - lo).total_seconds() / total * 100, 1)  # noqa: E731
    clock = lambda t: t.astimezone(tz).strftime("%H:%M")  # noqa: E731
    out, parts, aria = [], [], []
    for i, s in enumerate(spans):
        first, last = i == 0, i == len(spans) - 1
        if first and not last:
            when, said = f"until {clock(s.end)}", f"until {clock(s.end)}"
        elif last and not first:
            when, said = f"from {clock(s.start)}", f"from {clock(s.start)}"
        elif first and last:
            when = said = "all day"
        else:
            when, said = f"{clock(s.start)}–{clock(s.end)}", f"{clock(s.start)} to {clock(s.end)}"
        out.append({"period": s.period, "from": clock(s.start), "to": "24:00" if last else clock(s.end),
                    "left": pct(s.start), "width": round(pct(s.end) - pct(s.start), 1)})
        parts.append({"name": s.period.capitalize(), "when": when})
        aria.append(f"{s.period} {said}")
    sun = sun_for(now.astimezone(tz).date())
    return {"day": "Today", "sun": f"sunrise {clock(sun.sunrise)} · sunset {clock(sun.sunset)}", "spans": out,
            "now_pct": min(max(pct(now), 0), 100), "parts": parts,
            "aria": ", ".join(aria[:1] + [x for x in aria[1:]]).capitalize(),
            "text": " · ".join(f"{p['name']} {p['when']}" for p in parts)}


# --- One automation ------------------------------------------------------------------------

def steps_view(rows, names, house: HouseSettings) -> list[dict]:
    """The Steps screen, from the rows (so an own copy keeps the recipe's words)."""
    return [{**st, "parts": _parts(st["parts"])} for st in sentence.steps(rows, names, tuple(house.steps or ()))]


def _follows_house(a: Automation, f: recipes.Field) -> bool:
    if f.house_key is None or a.recipe is None or a.recipe.form.get(f.key) is not None:
        return False
    key, _, sub = f.house_key.partition(".")
    own = a.overrides.get(key)
    return not (isinstance(own, Mapping) and own.get(sub) is not None) if sub else key not in own_keys(a.overrides)


def _log(co, a: Automation, now: datetime, tz, limit: int = 8) -> list[dict]:
    entries = sorted((e for e in co.history.entries(now - timedelta(days=14), now + timedelta(days=1), a.id) if e.key),
                     key=lambda e: e.at, reverse=True)[:limit]
    return [{"t": (lambda w: w[:1].upper() + w[1:])(_when(e.at, now, tz)), "what": e.what, "why": e.why} for e in entries]


def _chart(extra: Mapping, now: datetime, tz, started: str | None) -> dict | None:
    samples = extra.get("samples")
    if not samples:
        return None
    base, margin = extra["baseline"], extra["margin"]
    points, _ = _spark(samples, base, margin, now)
    scale = _BAR / max(margin, 1)
    start = now - timedelta(seconds=LOOK_BACK_S)
    hi = max(s.value for s in samples)
    on = datetime.fromisoformat(started) if started else None
    fan_left = round(min(max((on - start).total_seconds() / LOOK_BACK_S * 100, 0), 100), 1) if on else None
    x = [{"left": 0, "text": f"{start.astimezone(tz):%H:%M}"}]
    if fan_left is not None:
        x.append({"left": fan_left, "text": f"fan on {on.astimezone(tz):%H:%M}"})
    x.append({"left": 90, "text": f"now {now.astimezone(tz):%H:%M}"})
    return {"points": points, "base_y": _BASE_Y, "off_y": _OFF_Y, "baseline": base, "off_at": base + margin,
            "y_labels": [{"top": t, "text": _g(round(base + (_BASE_Y - t) / scale))} for t in (0, 50, 100)],
            "x": x, "fan_left": fan_left,
            "aria": (f"Humidity over the last 35 minutes: {_g(base)} % before, up to {_g(hi)} %, now "
                     f"{_g(samples[-1].value)} %; the fan goes off at {_g(base + margin)} %")}


def _trip_view(co, a: Automation, mem: Mapping, form: Mapping, ctx, now: datetime) -> dict:
    tz = ctx.tz
    day = co.history.trips(a.id, now - timedelta(hours=24), now + timedelta(days=1))
    window = form["window_s"]
    last = None
    if mem.get("last") and mem["last"].get("dir") in ("up", "down"):
        t = mem["last"]
        at = datetime.fromisoformat(t["at"])
        first, second = (("top", "bottom") if t["dir"] == "down" else ("bottom", "top"))
        sensor = {"top": form.get("top"), "bottom": form.get("bottom")}
        last = {"dir": t["dir"], "s": t.get("s"), "m": t.get("m"),
                "first": {"end": first, "name": ctx.names.get(sensor[first]) or sensor[first],
                          "at": f"{at.astimezone(tz):%H:%M:%S}"},
                "second": {"end": second, "name": ctx.names.get(sensor[second]) or sensor[second],
                           "at": f"{(at + timedelta(seconds=t.get('s') or 0)).astimezone(tz):%H:%M:%S}"}}
    return {"last": last, "dots": trips.dots(day, window), "rows": trips.rows(day, tz),
            "summary": trips.summary(day, now, 24), "calibration": trips.calibration_line(day, window, form.get("max_m")),
            "window_s": window}


def _stair_facts(co, a, form, ctx, now, live) -> list[dict]:
    period, until = _period_until(co, now, ctx)
    tz = ctx.tz
    day = co.history.trips(a.id, _day_start(now, tz), now + timedelta(days=1))
    real = [t for t in day if not t.get("ignored")]
    up, down = sum(t["dir"] == "up" for t in real), sum(t["dir"] == "down" for t in real)
    ignored = sum(1 for t in day if t.get("ignored"))
    n = lambda e: ctx.names.get(e) or e  # noqa: E731
    facts = [{"k": "Time of day", "v": f"{period.capitalize()} · until {until}"}]
    if period in ("evening", "night") and form.get(f"{period}_pct") is not None:
        facts.append({"k": " · ".join(n(e) for e in form.get("lights") or ()), "v": f"{form[f'{period}_pct']} %"})
        if form.get("down_lights") and form.get(f"down_{period}_pct") is not None:
            facts.append({"k": " · ".join(n(e) for e in form["down_lights"]), "v": f"{form[f'down_{period}_pct']} %"})
    if form.get("keep_on_while"):
        r = ctx.states.get(form["keep_on_while"])
        facts.append({"k": n(form["keep_on_while"]),
                      "v": "someone · keeping it on" if r is not None and r.state == "on" else "nobody · not keeping it on"})
    facts.append({"k": "Today", "v": f"{up} up · {down} down" + (f" · {ignored} walk-past{'' if ignored == 1 else 's'} ignored" if ignored else "")})
    return facts


def _form_names(form: Any, names: Mapping[str, str]) -> dict[str, str]:
    """Every entity id in a form (at any depth) with its name, for the Settings rows and chips."""
    out: dict[str, str] = {}

    def walk(v: Any) -> None:
        if isinstance(v, str):
            if "." in v and " " not in v and names.get(v):
                out[v] = names[v]
        elif isinstance(v, Mapping):
            for k, x in v.items():
                walk(k)
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
    walk(form)
    return out


# --- one automation's Settings from its recipe, Washing machine · Now ------------------------

def _switch_on(co, a: Automation) -> dict | None:
    """The switch-on question of one replacing an Appliance Cycle entry (its cycle sensor's id, as made)."""
    if not any(r.kind == "appliance_cycle" for r in a.replaces):
        return None
    cycle = next((h["id"] for h in _made(co, a.id) if h.get("key") == "cycle"), None)
    return switch_on_words(a, cycle)


def _input_dict(i) -> dict:
    from dataclasses import asdict
    return {**asdict(i), "options": list(i.options)}


def _recipe_parts(co, a: Automation) -> dict:
    """The form's sections and inputs as the recipe file lays them out, which inputs came since the
    automation was last saved, where the recipe came from, and which input fills each chip."""
    out: dict[str, Any] = {"sections": [], "inputs": [], "new_inputs": [], "recipe_from": None, "chip_inputs": {}}
    r = recipes.RECIPES.get(a.recipe.id).file if a.recipe is not None and a.recipe.id in recipes.RECIPES else None
    if r is None:
        return out
    from .recipes.compile import blanks
    from .recipes.fileformat import form_sections

    keys = [i.key for i in r.inputs]
    out["sections"] = [{"key": sec.key, "title": sec.title, "sub": sec.sub, "inputs": [_input_dict(i) for i in inputs]}
                       for sec, inputs in form_sections(r)]
    out["inputs"] = [_input_dict(i) for i in r.inputs]
    seen = (getattr(co.config, "new_inputs", None) or {}).get(a.id, ())
    out["new_inputs"] = [k for k in keys if k in seen]
    out["recipe_from"] = {"id": r.id, "name": r.name,
                          "library": r.from_ is not None or recipes.LIBRARY.get(r.id) is r}
    out["chip_inputs"] = {f"{rid}/{path}": key for rid, paths in blanks(r).items() for path, key in paths.items()}
    return out


def _flat(v: Any) -> set[str]:
    if isinstance(v, str):
        return {v}
    if isinstance(v, Mapping):
        return set().union(*(_flat(x) for x in v.values())) if v else set()
    if isinstance(v, (list, tuple)):
        return set().union(*(_flat(x) for x in v)) if v else set()
    return set()


def _also(co, a: Automation, form: Mapping) -> dict[str, str]:
    """A line under a sensor in Settings: a distance sensor with a limit that has never reported a distance;
    a motion sensor this automation reads that another one also uses, and what that one does with it."""
    out: dict[str, str] = {e: NEVER_DISTANCE for e in limited_distances(co.rows_of(a))
                           if never_distance(getattr(co.runtime, "distance_seen", None) or {}, e)}
    if a.recipe is None or a.recipe.id not in recipes.RECIPES or recipes.RECIPES[a.recipe.id].file is None:
        return out
    mine = {form.get(i.key) for i in recipes.RECIPES[a.recipe.id].file.inputs if i.kind == "motion sensor"}
    for other in co.config.automations.values():
        if other.id == a.id or other.recipe is None:
            continue
        used = _flat(dict(other.recipe.form))
        for e in sorted(x for x in mine if isinstance(x, str) and x in used):
            if e in out:
                continue
            room = co.area_name(other)
            does = (f"lights the {room.lower()}" if other.recipe.id == "motion_light" and room != "House"
                    else f"runs “{other.name}”")
            out[e] = f"it also {does}, in its own automation"
    return out


def _power_chart(cycle: Mapping, now: datetime, tz) -> dict | None:
    """The cycle's power since it started, in the chart's 0–100 box: the line, the dashed idle line."""
    pts = [(datetime.fromisoformat(t), float(w)) for t, w in cycle.get("power") or () if w is not None]
    if not pts:
        return None
    t0, idle = pts[0][0], float(cycle.get("idle_w") or 0)
    span = max((now - t0).total_seconds(), 60.0)
    top = max([w for _, w in pts] + [idle, 1.0]) * 1.08
    y = lambda w: round(98 - w / top * 90, 1)  # noqa: E731
    line = " ".join(f"{round((t - t0).total_seconds() / span * 100, 1)},{y(w)}" for t, w in pts)
    ws = [w for _, w in pts]
    num = lambda w: f"{w:,.0f}"  # noqa: E731
    return {"state": cycle.get("state"), "points": line, "idle_y": y(idle),
            "start": f"{hhmm_tz(t0, tz)} start", "now": f"now {hhmm_tz(now, tz)}", "idle": f"dashed: {_g(idle)} W idle line",
            "aria": f"Power over the cycle so far: between {num(min(ws))} and {num(max(ws))} W, now {num(ws[-1])} W"}


def hhmm_tz(t: datetime, tz) -> str:
    return t.astimezone(tz).strftime("%H:%M")


def _own_steps(a: Automation) -> dict | None:
    """What the "Own steps · made from …" line needs: an automation that took its own steps from a recipe."""
    if a.recipe is not None or a.made_from is None:
        return None
    known = a.made_from in recipes.RECIPES
    return {"recipe_id": a.made_from, "name": recipes.RECIPES[a.made_from].name if known else a.made_from,
            "can_follow": known, "stored": a.made_from_form is not None}


def _row_problems(co, rows) -> dict[str, str]:
    """{row id: what is wrong with the step}, for the problem line under a stored step that can't run as set."""
    out: dict[str, str] = {}
    try:
        found = validate_rows(rows, co.known())
    except Exception:  # noqa: BLE001 - a step that can't be checked shows no line, never an error
        return out
    for p in found:
        out[p.row_id] = f"{out[p.row_id]} {p.text}" if p.row_id in out else p.text
    return out


def automation_detail(co, automation_id: str, now: datetime) -> dict:
    """One automation's screens: its sentence, what it is doing, its Steps and its form. Raises
    KeyError for an unknown id."""
    a = co.config.automations[automation_id]
    h = co.config.house
    ctx = co.ctx(now, a)
    rows = co.rows_of(a)
    form = recipes.effective_form(a, h)
    names = names_for(co, ctx, rows)
    run = co.runtime.runs.get(a.id)
    live = _live_of(co, a, rows, run, ctx, now, form) if a.enabled else {"hero": "Off", "hero_sub": "", "hero_cls": "",
                                                                        "facts": [], "extra": {}, "running": False}
    if a.recipe is not None and a.recipe.id in recipes.RECIPES:
        does = _parts(recipes.RECIPES[a.recipe.id].describe(form, names))
        fields = [{"key": f.key, "kind": f.kind, "default": f.default, "house_key": f.house_key}
                  for f in recipes.RECIPES[a.recipe.id].fields]
        note = recipes.recipe_note(a.recipe.id)
    else:
        does, fields, note = _parts(sentence.generic(a, rows, names)[0]), [], ""
    mem_of = lambda rid: dict(run.memory.get(rid, {})) if run is not None else {}  # noqa: E731
    facts, trip, cdown, chart = live["facts"], None, None, None
    stairs = stair_form(rows, form)
    if stairs is not None:
        direction = next(r for r in _walk(rows) if r.kind == "block" and r.block == "direction")
        trip = _trip_view(co, a, mem_of(direction.id), stairs, ctx, now)
        facts = _stair_facts(co, a, stairs, ctx, now, live)
    extra = live.get("extra") or {}
    if extra.get("samples"):
        chart = _chart(extra, now, ctx.tz, extra.get("started"))
    if extra.get("clear", {}).get("ends") and extra.get("after_s"):
        ends = datetime.fromisoformat(extra["clear"]["ends"])
        total = extra["after_s"] / 60
        left = max(0, -(-int((ends - now).total_seconds()) // 60))
        gone = max(0, min(total, total - left))
        cdown = {"total_min": total, "left_min": left, "gone_min": gone, "pct": round(gone / total * 100, 1),
                 "aria": f"{_g(gone)} of {_g(total)} minutes gone"}
    cycle = _power_chart(extra["cycle"], now, ctx.tz) if extra.get("cycle") else None
    if extra.get("cycle") and cycle is None:
        cycle = {"state": extra["cycle"].get("state")}
    return {
        **_recipe_parts(co, a), "also": _also(co, a, form), "cycle": cycle,
        "pw": [{"k": k, "v": v} for k, v in extra.get("pw", ())], "switch_on": _switch_on(co, a),
        "replaced": _replaced(co, a), "id": a.id, "name": a.name, "room": co.area_name(a), "on": a.enabled, "area_id": a.area_id,
        "recipe_id": a.recipe.id if a.recipe is not None else None, "old": a.replaces[0].name if a.replaces else "",
        "overrides": {k: v.to_dict() if hasattr(v, "to_dict") else v for k, v in a.overrides.items()},
        "names": _form_names(form, names),
        "does": does, "hero": live["hero"], "hero_sub": live["hero_sub"], "hero_cls": live["hero_cls"],
        "facts": facts, "log": _log(co, a, now, ctx.tz), "chart": chart, "trip": trip, "cdown": cdown,
        "has_trips": stairs is not None, "own_steps": _own_steps(a), "row_problems": _row_problems(co, rows),
        "steps": steps_view(rows, names, h), "rows": [row_to_dict(r) for r in rows], "recipe_note": note, "form": form, "fields": fields,
        "made_for_ha": _made(co, a.id), "house_brightness": dict(resolve(h, a.overrides).brightness),
        "house_from": [f.key for f in recipes.RECIPES[a.recipe.id].fields if _follows_house(a, f)]
        if a.recipe is not None and a.recipe.id in recipes.RECIPES else [],
    }
