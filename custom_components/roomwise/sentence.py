"""The plain sentence for an automation: the list row's second line and the Steps chips. Pure module.

Recipe-specific sentences live in each recipe and build on these helpers. `steps(rows, names)` is
the Steps screen: one entry per row as the canvas words it (a recipe's rows keep their words when
they become the owner's own copy, because the words come from the rows, not from the form). A chip
the Steps editor can change carries `edit`: which row (`id`), where in it (`path`, "/"-separated),
and what kind of value (`entity`, `entities`, `number`, `periods`).
"""

from __future__ import annotations

from collections import ChainMap
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from .model import Automation, Row, Trigger, lanes


@dataclass(frozen=True)
class Part:
    text: str
    cls: str  # "w" word, "" plain, "chip sn" | "chip lt" | "chip fn" | "chip num" | "chip ph" | "chip"
    edit: Mapping[str, Any] | None = field(default=None, compare=False)


def W(text: str) -> Part:
    return Part(text, "w")


def B(text: str) -> Part:
    return Part(text, "")


def C(text: str, kind: str = "") -> Part:
    return Part(text, f"chip {kind}" if kind else "chip")


def P(text: str) -> Part:
    return Part(text, "chip ph")


_PICK = {"fan": "Pick a fan", "light": "Pick a light", "lights": "Pick a light", "sensor": "Pick a sensor",
         "switch": "Pick a switch", "cover": "Pick curtains", "covers": "Pick curtains", "notify": "Pick who"}


def placeholder(kind: str) -> Part:
    """A dashed chip for a setting still empty: "Pick a fan", "Pick who", …, else "Pick one"."""
    return P(_PICK.get(kind, "Pick one"))


def line(parts_with_keys: str) -> list[dict]:
    """Split on `*`: the odd pieces are the key values (`cls "k"`). Empty pieces are dropped."""
    return [
        {"text": piece, "cls": "k" if i % 2 else ""}
        for i, piece in enumerate(parts_with_keys.split("*"))
        if piece
    ]


def _trim(value: float) -> str:
    return f"{value:g}"


def num(value: float, unit: str) -> str:
    """`num(8, "%")` -> "8 %"; `num(600, "s→min")` -> "10 min"; `num(7200, "s→h")` -> "2 h"."""
    if "→" in unit:
        src, dst = unit.split("→")
        if src != "s":
            raise ValueError(f"unknown unit {unit!r}")
        divisor = {"min": 60, "h": 3600}[dst]
        return f"{_trim(value / divisor)} {dst}"
    return f"{_trim(value)} {unit}"


def _secs(seconds: float) -> str:
    if seconds and seconds % 3600 == 0:
        return num(seconds, "s→h")
    if seconds and seconds % 60 == 0:
        return num(seconds, "s→min")
    return num(seconds, "s")


def _name(entity: str, names: Mapping[str, str]) -> str:
    return names.get(entity) or entity


def _or(s: Mapping, key: str, default: Any) -> Any:
    """A setting, or its default when it isn't set (a 0 that is set is shown as 0)."""
    v = s.get(key)
    return default if v is None else v


def _kind(entity: str, default: str) -> str:
    domain = entity.split(".", 1)[0]
    return {"light": "lt", "fan": "fn"}.get(domain, default)


def _words(text: str) -> str:
    return text.replace("_", " ")


def _chip(entity: str, names: Mapping[str, str], default: str) -> Part:
    return C(_name(entity, names), _kind(entity, default))


# --- what the Steps editor can change -----------------------------------------------------

_ROLE = {"light": "light", "fan": "fan", "switch": "plug", "cover": "cover", "select": "select", "notify": "notify"}


def _ed(part: Part, rid: str | None, path: str, kind: str, **more: Any) -> Part:
    """The part, marked as the value at `path` of row `rid` (no row id: not editable)."""
    if rid is None:
        return part
    return Part(part.text, part.cls, {"id": rid, "path": path, "kind": kind, **more})


def _role(entity: str | None, default: str) -> str:
    return _ROLE.get(entity.split(".", 1)[0], default) if entity else default


def _ent(entity: str | None, names: Mapping[str, str], default: str, rid: str | None, path: str,
         role: str, empty: str) -> Part:
    """One entity as a chip; none yet: a dashed chip to fill in."""
    if not entity:
        return _ed(P(empty), rid, path, "entity", role=role)
    return _ed(_chip(entity, names, default), rid, path, "entity", role=_role(entity, role))


def _ents(entities, names: Mapping[str, str], default: str, rid: str | None, path: str, role: str,
          empty: str) -> list[Part]:
    """A list of entities as chips that all open the same list editor (an empty one, `None`, is left out)."""
    entities = [e for e in entities or () if e]
    role = _role(entities[0], role) if entities else role
    if not entities:
        return [_ed(P(empty), rid, path, "entities", role=role)]
    return [_ed(_chip(e, names, default), rid, path, "entities", role=role) for e in entities]


def _unit_of(seconds: float) -> tuple[str, int]:
    """The Steps' unit for a time: hours from 2 h ("60 min", as the canvas writes the fan's limit)."""
    if seconds and seconds % 3600 == 0 and seconds >= 7200:
        return "h", 3600
    if seconds and seconds % 60 == 0:
        return "min", 60
    return "s", 1


def _sec(seconds: float | None, rid: str | None, path: str) -> Part:
    v = seconds or 0
    unit, scale = _unit_of(v)
    return _ed(C(num(v / scale, unit), "num"), rid, path, "number", unit=unit, scale=scale)


def _numc(text: str, rid: str | None, path: str, unit: str, *, scale: float = 1, whole: bool = True,
          lo: float | None = 0, hi: float | None = None) -> Part:
    return _ed(C(text, "num"), rid, path, "number", unit=unit, scale=scale, int=whole, min=lo, max=hi)


def _pct(v: float, rid: str | None, path: str, *, lo: float = 1) -> Part:
    return _numc(num(v, "%"), rid, path, "%", lo=lo, hi=100)


# --- one row -----------------------------------------------------------------------------

def _state_verb(t: Trigger) -> str:
    if t.to in ("on", True):
        return "turns on"
    if t.to in ("off", False):
        return "turns off"
    if t.to is not None:
        return f"becomes {_words(str(t.to))}"
    return "changes"


def _switch_name(t: Trigger, names: Mapping[str, str]) -> str:
    """A button's switch: its device's name, else the middle of its action topic."""
    if t.device_id and names.get(t.device_id):
        return names[t.device_id]
    topic = str(t.topic or "").strip("/")
    if topic:
        parts = topic.split("/")
        return parts[-2] if len(parts) >= 2 and parts[-1] == "action" else parts[-1]
    return ""


def _trigger_parts(t: Trigger, names: Mapping[str, str], within: tuple[float, str] | None, after_within: bool,
                   rid: str | None = None, i: int = 0) -> list[Part]:
    """`within`: this trigger's distance limit and its edit path; `after_within`: one before it in
    the row had one (this one then "does" the same, as 0.1 said it)."""
    at = f"triggers/{i}"
    if t.kind == "state":
        # a trigger that "sees someone within" a distance picks among sensors that can see someone
        subject = _ent(t.entity, names, "fn" if t.by_hand else "sn", rid, f"{at}/entity",
                       "fan" if t.by_hand else "presence" if within is not None else "sensor", "something")
        if within is not None and t.entity:
            return [subject, W("sees someone within"), _numc(num(within[0], "m"), rid, within[1], "m", whole=False)]
        if after_within and t.entity:
            return [subject, W("does")]
        if t.by_hand and t.to in ("on", True):
            return [subject, W("is turned on by hand")]
        out = [subject, W(_state_verb(t))]
        if t.for_s:
            out += [W("for"), _sec(t.for_s, rid, f"{at}/for_s")]
        return out
    if t.kind == "rise":
        out = [_ent(t.entity, names, "sn", rid, f"{at}/entity", "humidity", "humidity"), W("rises")]
        if t.by is not None:
            out.append(_pct(t.by, rid, f"{at}/by"))
        if t.within_s:
            out += [W("within"), _sec(t.within_s, rid, f"{at}/within_s")]
        return out
    if t.kind == "level":
        out = [_ent(t.entity, names, "sn", rid, f"{at}/entity", "humidity", "humidity"), W("reaches")]
        if t.above is not None:
            out.append(_pct(t.above, rid, f"{at}/above"))
        return out
    if t.kind == "button":
        switch = _switch_name(t, names)
        label = " ".join(x for x in ((t.button or "").lower() if switch else t.button, t.click) if x)
        if switch:
            return [C(switch, "sn"), W("·"), C(label or "any button"), W("is pressed")]
        return [C(label or "button"), W("is pressed")]
    if t.kind == "time" and t.at:
        return [W("at"), C(t.at, "num")]
    if t.kind == "ha_start":
        out = [W("Home Assistant starts")]
        if t.wait_min is not None:
            out += [W("· wait"), _numc(num(t.wait_min, "min"), rid, f"{at}/wait_min", "min")]
        return out
    if t.kind == "cover_asked":
        return [W("a cover is asked to move")]
    return [W(_words(t.kind))]


def _when_parts(row: Row, names: Mapping[str, str], rid: str | None = None) -> list[Part]:
    """Each state trigger with its own distance limit "sees someone within" it (edit path
    `triggers/<i>/within_m`); a row written before 0.2 may still keep one limit in its settings,
    said on its first trigger."""
    legacy = row.settings.get("within_m")
    out: list[Part] = []
    seen = False
    for i, t in enumerate(row.triggers):
        if i:
            out.append(W("· or"))
        within = ((t.within_m, f"triggers/{i}/within_m") if t.within_m
                  else (legacy, "settings/within_m") if i == 0 and legacy is not None else None)
        out += _trigger_parts(t, names, within, seen, rid, i)
        seen = seen or within is not None
    return out


def _if_parts(row: Row, names: Mapping[str, str], rid: str | None = None) -> list[Part]:
    c = row.condition
    if c is None:
        return []
    if c.kind == "period":
        out = [W("it is")]
        for i, period in enumerate(c.periods):
            out += ([W("or")] if i else []) + [_ed(C(_words(period)), rid, "condition/periods", "periods")]
        if not c.periods:
            out.append(_ed(P("a time of day"), rid, "condition/periods", "periods"))
        return out
    if c.kind == "state":
        return [W("only if"), _ent(c.entity, names, "sn", rid, "condition/entity", "sensor", "something"), W("is"),
                C(_words(str(c.is_)))]
    if c.kind == "numeric":
        out = [W("only if"), _ent(c.entity, names, "sn", rid, "condition/entity", "sensor", "something"), W("is")]
        if c.above is not None:
            out += [W("above"), _numc(_trim(c.above), rid, "condition/above", "", whole=False, lo=None)]
        if c.below is not None:
            out += [W("below"), _numc(_trim(c.below), rid, "condition/below", "", whole=False, lo=None)]
        return out
    if c.kind == "trigger":
        return [W("only if it was started by"), C(" or ".join(_words(x) for x in c.triggers) or "a trigger")]
    return [W("only if"), C(" or ".join(_words(x) for x in c.triggers) or _words(c.kind))]


_ACTION_WORDS = {
    "light_on": "on", "turn_on": "on", "light_off": "off", "turn_off": "off",
    "select": "set",
}
_PERIODS = ("day", "evening", "night")


def _brightness(b, rid: str | None) -> list[Part]:
    """"on at 30 % evening, 10 % night" (a map by time of day) or "on at 30 %"."""
    if isinstance(b, Mapping):
        keys = [p for p in _PERIODS if b.get(p) is not None]
        out: list[Part] = [W("on at")]
        for i, p in enumerate(keys):
            out += [_pct(b[p], rid, f"action/brightness/{p}"), W(p + ("," if i < len(keys) - 1 else ""))]
        return out
    return [W("on at"), _pct(b, rid, "action/brightness")]


def _levels(levels: Mapping, rid: str | None) -> list[Part]:
    """"on at 30 % evening, 5 % night" for a level per light: one chip per period when its lights share a
    level (editing it sets them all), else one per light. A light with no level is just on."""
    out: list[Part] = []
    keys = [p for p in _PERIODS if any(v is not None for v in (levels.get(p) or {}).values())]
    for i, p in enumerate(keys):
        lv = levels[p]
        shared = {v for v in lv.values() if v is not None}
        chips = ([_pct(next(iter(shared)), rid, f"action/levels/{p}")] if len(shared) == 1 and None not in lv.values()
                 else [_pct(v, rid, f"action/levels/{p}/{light}") for light, v in lv.items() if v is not None])
        out += [*chips, W(p + ("," if i < len(keys) - 1 else ""))]
    return [W("on at"), *out] if out else [W("on")]


def _then_parts(row: Row, names: Mapping[str, str], rid: str | None = None, house_steps=()) -> list[Part]:
    a = row.action
    if a is None:
        return []
    # a fan that is a switch is still drawn as the fan (`steps` marks the automation's fans)
    role = "fn" if a.targets and all(names.get(f"role:{t}") == "fn" for t in a.targets) else ""
    pick = {"gentle": "cover", "turn_on": "plug", "turn_off": "plug"}.get(a.kind, "light")  # none picked yet
    targets = lambda empty: _ents(a.targets, names, role, rid, "action/targets", pick, empty)  # noqa: E731
    if a.kind == "notify":
        return [W("tell"), *_ents(a.targets, names, "", rid, "action/targets", "notify", "someone")]
    if a.kind == "addon_restart":
        return [W("restart the add-on"), C(a.targets[0] if a.targets else "…")]
    if a.kind == "service":
        return [W("calls a service")]
    if a.kind == "toggle":
        return [W("toggle"), *targets("a light")]
    if a.kind == "step":
        steps = list((a.params or {}).get("steps") or house_steps or ())
        return [*targets("a light"), W("next of"), *(C(num(s, "%"), "num") for s in steps), W("and back down")]
    out: list[Part] = targets("lights" if a.kind.startswith("light") else "curtains" if a.kind == "gentle" else "something")
    if a.kind == "light_on" and a.levels and a.brightness is None:
        out += _levels(a.levels, rid)
    elif a.kind == "light_on" and a.brightness is not None:
        out += _brightness(a.brightness, rid)
    elif a.kind == "gentle":
        to = (a.params or {}).get("to")
        out.append(W("close gently" if to == "close" else "open gently" if to in (None, "open") else f"move gently to {to} %"))
    elif a.kind == "select":
        out += [W("set to"), C(str((a.params or {}).get("option") or "…"))]
    else:
        out.append(W(_ACTION_WORDS.get(a.kind, _words(a.kind))))
    if a.after_s:
        out += [W("after"), _sec(a.after_s, rid, "action/after_s")]
    if a.for_s:
        out += [W("for"), _sec(a.for_s, rid, "action/for_s")]
    if a.keep_on_while:
        out += [W("· longer while"), _ent(a.keep_on_while, names, "sn", rid, "action/keep_on_while", "presence", "someone"),
                W("sees someone")]
    return out


def row_parts(row: Row, names: Mapping[str, str]) -> list[Part]:
    """The Steps screen's chips for one row."""
    if row.kind == "when":
        return _when_parts(row, names, row.id)
    if row.kind == "if":
        return _if_parts(row, names, row.id)
    if row.kind == "then":
        return _then_parts(row, names, row.id)
    if row.kind == "block":
        return _block(row, names)[0]
    return []


# --- blocks, in the canvas's words ---------------------------------------------------------

_CURVE = {"slow_start": "slow start", "even": "even", "hold_then_open": "hold then open"}


def _curve(v) -> str:
    return _CURVE.get(v, _words(v)) if isinstance(v, str) else "own curve"


def _start_words(s: Mapping, names: Mapping[str, str], rid: str) -> list[Part]:
    """What the clear-the-air countdown waits for: the light going off, unless something else is set."""
    ev = s.get("start_event")
    ev = ev if isinstance(ev, Mapping) else ({"entity": ev.entity, "to": ev.to} if ev is not None else None)
    light = s.get("light")
    if ev is None or ev.get("entity") == light:
        if not light:
            return [W("after the fan started")]
        to = (ev or {}).get("to") or "off"
        return [W("after"), _ent(light, names, "lt", rid, "settings/light", "light", "the light"),
                W("goes off" if to == "off" else "comes on")]
    verb = {"off": "goes off", "on": "comes on"}.get(ev.get("to"), "changes")
    return [W("after"), C(_name(ev.get("entity") or "", names) or "something", "sn"), W(verb)]


def _block(r: Row, names: Mapping[str, str]) -> tuple[list[Part], str]:
    """A block row: its name in bold, what it does, and the note under it."""
    s, rid, k = r.settings, r.id, r.block or ""
    if k == "direction":
        window = _sec(_or(s, "window_s", 30), rid, "settings/window_s")
        if not (s.get("a") and s.get("b")):   # a new one: its two sensors to pick first
            return ([B("Direction"), W("—"), _ent(s.get("a"), names, "sn", rid, "settings/a", "presence", "bottom sensor"),
                     W("then"), _ent(s.get("b"), names, "sn", rid, "settings/b", "presence", "top sensor"), W("within"),
                     window, W("is up, the other way down")],
                    "Remembers which end saw someone first, through a restart.")
        return ([B("Direction"), W("— bottom then top within"), window, W("is up, the other way down")],
                "Remembers which end saw someone first, through a restart. Every trip shows in Trips.")
    if k == "fan_rule":
        if not s.get("humidity"):
            return ([B("Clear the air"), W("— off"), _sec(_or(s, "after_s", 900), rid, "settings/after_s"),
                     *_start_words(s, names, rid)],
                    "Light never on: counted from when the fan started. Remembers when it ends, through a restart.")
        return ([B("Fan off rule"), W("— which way did it come on?")],
                "Remembers the humidity from before a rise, and when the light went off, through a restart.")
    if k == "clear_air":
        return ([B("Clear the air"), W("—"), _ent(s.get("fan"), names, "fn", rid, "settings/fan", "fan", "the fan"),
                 W("off"), _sec(_or(s, "after_s", 900), rid, "settings/after_s"),
                 *_start_words(s, names, rid)],
                "Light never on: counted from when the fan started. Remembers when it ends, through a restart.")
    if k == "gentle_move":
        return ([B("Gentle move"), W("— a move every"), _sec(_or(s, "every_s", 150), rid, "settings/every_s"),
                 W("· smallest"), _pct(_or(s, "min_step", 5), rid, "settings/min_step")],
                "Plans the moves along the curve and remembers where it is, through a restart.")
    if k == "button":
        clicks = [c for c in ("single", "double", "long") if c in r.branches]
        said = " or ".join(clicks) if clicks else "any"
        return [B("Button"), W(f"— {said} click")], "Reads the click types from the device; reacts at once."
    if k == "humidity_baseline":
        return ([B("Humidity baseline"), W("—"), _ent(s.get("humidity"), names, "sn", rid, "settings/humidity", "humidity", "humidity"),
                 W("rises"), _pct(_or(s, "by", 8), rid, "settings/by"), W("within"),
                 _sec(_or(s, "within_s", 600), rid, "settings/within_s"), W("· done back at before"),
                 _numc(f"+{num(s.get('margin') if s.get('margin') is not None else 5, '%')}", rid, "settings/margin", "%")],
                "Remembers the humidity from before a rise, through a restart.")
    if k == "presence_light":
        lights: list[str] = []
        for p in _PERIODS:  # {period: {regular, dimmable}}
            group = (s.get("lights") or {}).get(p) or {}
            for e in [*(group.get("regular") or ()), *(group.get("dimmable") or ())]:
                if e not in lights:
                    lights.append(e)
        chips = [_ed(_chip(e, names, "lt"), rid, "settings/lights", "period_lights") for e in lights] or [
            _ed(P("lights"), rid, "settings/lights", "period_lights")]
        return ([B("Presence light"), W("—"), *chips, W("by time of day, off when nobody is seen by"),
                 *_ents(s.get("sensors"), names, "sn", rid, "settings/sensors", "presence", "a sensor")],
                "A light turned off by hand stays off until the room is empty.")
    if k == "appliance_cycle":
        return ([B("Appliance finished"), W("—"), _ent(s.get("sensor"), names, "sn", rid, "settings/sensor", "sensor", "a cycle sensor"),
                 W("starts and finishes → tell"), *_ents(s.get("targets"), names, "", rid, "settings/targets", "notify", "someone")],
                "")
    if k == "power_cycle":
        return ([B("Recovery"), W("— power-cycle"), _ent(s.get("plug_switch"), names, "", rid, "settings/plug_switch", "plug", "a plug"),
                 W("when"), _ent(s.get("power_sensor"), names, "sn", rid, "settings/power_sensor", "power", "its power"),
                 W("says it’s stuck · at most"),
                 _numc(f"{_or(s, 'max_attempts', 3)} times", rid, "settings/max_attempts", "times", lo=1)],
                "Remembers the attempts, through a restart.")
    if k == "watchdog":
        mins = _or(s, "for_min", 120)
        return ([B("Sensor watchdog"), W("—"),
                 *_ents(s.get("entities"), names, "sn", rid, "settings/entities", "sensor", "sensors"),
                 W("silent or unavailable for"),
                 _numc(num(mins, "min") if mins % 60 else num(mins * 60, "s→h"), rid, "settings/for_min",
                       "min" if mins % 60 else "h", scale=1 if mins % 60 else 60),
                 W("→ tell"), *_ents(s.get("notify_targets"), names, "", rid, "settings/notify_targets", "notify", "someone")],
                "")
    if k == "countdown":
        return ([B("Countdown"), W("— done"), _sec(_or(s, "after_s", 600), rid, "settings/after_s"), W("after it starts")], "")
    return [B(_words(k or "block").capitalize())], ""


def _gentle_curtains(s: Mapping, names: Mapping[str, str]) -> str:
    out = []
    for c in s.get("covers") or ():
        entity = c.get("entity") if isinstance(c, Mapping) else c
        if entity:
            out.append(_name(entity, names))
    return ", ".join(out) or "Curtains"


def _branch_parts(block: Row, outcome: str, row: Row, names: Mapping[str, str], house_steps) -> list[Part] | None:
    """A branch row the block words itself (the recipe's shape); None: the row's own words."""
    s, bid, k = block.settings, block.id, block.block
    if k == "fan_rule" and row.kind == "then" and row.action is not None and row.action.kind == "turn_off" \
            and tuple(row.action.targets) == (s.get("fan"),) and s.get("humidity"):
        if outcome == "rise":
            margin = s.get("margin") if s.get("margin") is not None else 5
            return [W("then off at the humidity before"), _numc(f"+{num(margin, '%')}", bid, "settings/margin", "%")]
        if outcome == "by_hand":
            after = _sec(_or(s, "after_s", 900), bid, "settings/after_s")
            if not s.get("light"):
                return [W("then off"), after, W("after the fan started")]
            return [W("then off"), after, *_start_words(s, names, bid), W("· light never on: after the fan started")]
        if outcome == "at_most":
            return [W("then off after"), _sec(_or(s, "max_s", 3600), bid, "settings/max_s"), W("whatever the rule")]
    if k == "fan_rule" and outcome == "at_most" and not s.get("humidity"):
        return [W("then off after"), _sec(_or(s, "max_s", 3600), bid, "settings/max_s")]
    if k == "gentle_move" and row.kind == "then" and row.action is None and outcome in ("open", "close"):
        mins = s.get(f"{outcome}_min") or (20 if outcome == "open" else 10)
        return [W("then"), C(_gentle_curtains(s, names)), W(f"{outcome} gently over"),
                _numc(num(mins, "min"), bid, f"settings/{outcome}_min", "min", whole=False),
                W("·"), C(_curve(s.get(f"{outcome}_curve")))]
    return None


def _row_step(r: Row, names: Mapping[str, str], house_steps) -> tuple[list[Part], str]:
    if r.kind == "when":
        return _when_parts(r, names, r.id), ""
    if r.kind == "if":
        return _if_parts(r, names, r.id), ""
    if r.kind == "then":
        return _then_parts(r, names, r.id, house_steps), ""
    if r.kind == "block":
        return _block(r, names)
    if r.kind == "makes":
        return _makes_parts(r), ""
    return [W(_words(r.kind))], ""


def _makes_parts(r: Row) -> list[Part]:
    """A helper the block above fills, as drawn: the entity id Home Assistant knows it by, then what it is."""
    s = r.settings
    return [C(str(s.get("id") or s.get("name") or s.get("key") or ""), "fn"), W("its state and attributes, for Home Assistant")]


_KW = {"when": ("WHEN", "when"), "if": ("IF", "if"), "then": ("THEN", "then"), "block": ("BLOCK", "blk"),
       "makes": ("MAKES", "mk")}


def _step(kw: str, cls: str, parts: list[Part], ids: list[str], at: str, note: str = "", ind: bool = False) -> dict:
    return {"kw": kw, "kw_cls": f"kw {cls}", "parts": parts, "note": note, "ind": ind, "ids": ids, "at": at}


def _branches(block: Row, names: Mapping[str, str], house_steps) -> list[dict]:
    order = list(block.branches)
    labels = {o: _words(o) for o in order}
    if block.block == "fan_rule" and not block.settings.get("humidity"):
        # the toilet's: no rise to wait for; the by-hand branch is when the countdown is done
        order = [o for o in ("at_most", "by_hand") if o in block.branches]
        labels["by_hand"] = "done"
    out: list[dict] = []
    for outcome in order:
        at = f"{block.id}/{outcome}"
        rows = list(block.branches[outcome])
        j = 0
        while j < len(rows):
            r = rows[j]
            nxt = rows[j + 1] if j + 1 < len(rows) else None
            # the staircase going down: the light below and the stairs going off, as one line
            if (block.block == "direction" and nxt is not None and r.action is not None and nxt.action is not None
                    and r.action.kind == "light_on" and r.action.for_s and nxt.action.kind == "light_off"):
                b = r.action.brightness
                pcts = ([_pct(b[p], r.id, f"action/brightness/{p}") for p in _PERIODS if b.get(p) is not None]
                        if isinstance(b, Mapping) else [_pct(b, r.id, "action/brightness")] if b is not None else [])
                parts = [W("then"), *_ents(r.action.targets, names, "", r.id, "action/targets", "light", "a light"),
                         *(_levels(r.action.levels, r.id) if r.action.levels and b is None
                           else [W("on at"), *pcts] if pcts else [W("on")]), W("for"), _sec(r.action.for_s, r.id, "action/for_s")]
                if r.action.keep_on_while:
                    parts += [W("· longer while"),
                              _ent(r.action.keep_on_while, names, "sn", r.id, "action/keep_on_while", "presence", "someone"),
                              W("sees someone · stairs off after")]
                else:
                    parts.append(W("· stairs off after"))
                parts.append(_sec(nxt.action.after_s or 0, nxt.id, "action/after_s"))
                out.append(_step(labels[outcome], "br", parts, [r.id, nxt.id], at, ind=True))
                j += 2
                continue
            parts = _branch_parts(block, outcome, r, names, house_steps)
            if parts is None:
                own, _ = _row_step(r, names, house_steps)
                parts = [W("then"), *own] if r.kind == "then" else own
            out.append(_step(labels[outcome], "br", parts, [r.id], at, ind=True))
            j += 1
    return out


def _walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def steps(rows, names: Mapping[str, str], house_steps=()) -> list[dict]:
    """The Steps screen: each row (a few drawn together, as the canvas does) with its keyword, its
    words and chips, the note under a block, the row ids it shows (`ids`) and where they are
    (`at`: "" for the top level, "<block row id>/<outcome>" for a branch)."""
    rows = tuple(rows)
    fans = {r.settings.get("fan") for r in _walk(rows) if r.kind == "block" and r.block in ("fan_rule", "clear_air")}
    fans |= {t.entity for r in rows if r.kind == "when" for t in r.triggers if t.by_hand}
    names = ChainMap({f"role:{f}": "fn" for f in fans if f}, names)
    gentle = next((r for r in _walk(rows) if r.kind == "block" and r.block == "gentle_move"), None)
    out: list[dict] = []
    i = 0
    while i < len(rows):
        r = rows[i]
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        # "only if a rise started it" before a THEN: the canvas draws the THEN alone
        if (r.kind == "if" and r.condition is not None and r.condition.kind == "trigger"
                and nxt is not None and nxt.kind == "then"):
            out.append(_step("THEN", "then", _then_parts(nxt, names, nxt.id, house_steps), [r.id, nxt.id], ""))
            i += 2
            continue
        kw, cls = _KW.get(r.kind, (r.kind.upper(), "if"))
        if r.kind == "when" and gentle is not None and any(t.kind == "cover_asked" for t in r.triggers):
            parts, note = [C(f"{_gentle_curtains(gentle.settings, names)} · gentle"), W("is asked to open or close")], ""
        else:
            parts, note = _row_step(r, names, house_steps)
        out.append(_step(kw, cls, parts, [r.id], "", note))
        if r.kind == "block":
            out += _branches(r, names, house_steps)
        i += 1
    return out


# --- the list row's line -------------------------------------------------------------------

def _starred(parts: list[Part]) -> str:
    """Chips become `*key*` values, words stay plain."""
    out = ""
    for p in parts:
        piece = f"*{p.text}*" if p.cls.startswith("chip") else p.text
        out += ("" if not out or out.endswith(" ") else " ") + piece
    return out


def _generic_lane(when: Row, rest, names) -> tuple[list[Part], str]:
    head = [W("When")] + _when_parts(when, names)
    conds: list[Part] = []
    acts: list[Part] = []
    for r in rest:
        if r.kind == "if":
            conds += _if_parts(r, names)
        elif r.kind in ("then", "block"):
            acts += ([W("and")] if acts else []) + row_parts(r, names)
    parts = head + conds
    if acts:
        parts += [W("→")] + acts
    return parts, _starred(parts)


def generic(a: Automation, rows, names: Mapping[str, str]) -> tuple[list[Part], str]:
    """A custom automation as "When … → …": the Parts and the starred list-row line."""
    parts: list[Part] = []
    texts: list[str] = []
    for when, rest in lanes(rows):
        p, s = _generic_lane(when, rest, names)
        if parts:
            parts.append(W("·"))
        parts += p
        texts.append(s)
    return parts, " · ".join(texts)
