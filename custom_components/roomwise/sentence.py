"""The plain sentence for an automation: the list row's second line and the Steps chips. Pure module.

Recipe-specific sentences live in each recipe and build on these helpers.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .model import Automation, Row, Trigger, lanes


@dataclass(frozen=True)
class Part:
    text: str
    cls: str  # "w" word, "" plain, "chip sn" | "chip lt" | "chip fn" | "chip num" | "chip ph" | "chip"


def W(text: str) -> Part:
    return Part(text, "w")


def B(text: str) -> Part:
    return Part(text, "")


def C(text: str, kind: str = "") -> Part:
    return Part(text, f"chip {kind}" if kind else "chip")


def P(text: str) -> Part:
    return Part(text, "chip ph")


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


def _kind(entity: str, default: str) -> str:
    domain = entity.split(".", 1)[0]
    return {"light": "lt", "fan": "fn"}.get(domain, default)


def _words(text: str) -> str:
    return text.replace("_", " ")


def _chip(entity: str, names: Mapping[str, str], default: str) -> Part:
    return C(_name(entity, names), _kind(entity, default))


def _state_verb(t: Trigger) -> str:
    if t.to in ("on", True):
        return "turns on"
    if t.to in ("off", False):
        return "turns off"
    if t.to is not None:
        return f"becomes {_words(str(t.to))}"
    return "changes"


def _trigger_parts(t: Trigger, names: Mapping[str, str], first: bool, within_m) -> list[Part]:
    if t.kind == "state" and t.entity:
        subject = _chip(t.entity, names, "sn")
        if within_m is not None:
            if first:
                return [subject, W("sees someone within"), C(num(within_m, "m"), "num")]
            return [subject, W("does")]
        out = [subject, W(_state_verb(t))]
        if t.for_s:
            out += [W("for"), C(_secs(t.for_s), "num")]
        return out
    if t.kind == "rise" and t.entity:
        out = [_chip(t.entity, names, "sn"), W("rises")]
        if t.by is not None:
            out.append(C(num(t.by, "%"), "num"))
        if t.within_s:
            out += [W("in"), C(_secs(t.within_s), "num")]
        return out
    if t.kind == "level" and t.entity:
        out = [_chip(t.entity, names, "sn"), W("is above")]
        if t.above is not None:
            out.append(C(_trim(t.above), "num"))
        return out
    if t.kind == "button":
        label = " ".join(x for x in (t.button, t.click) if x) or "button"
        return [C(label), W("is pressed")]
    if t.kind == "time" and t.at:
        return [W("at"), C(t.at, "num")]
    if t.kind == "ha_start":
        return [W("Home Assistant starts")]
    if t.kind == "cover_asked":
        return [W("a cover is asked to move")]
    return [W(_words(t.kind))]


def _when_parts(row: Row, names: Mapping[str, str]) -> list[Part]:
    within_m = row.settings.get("within_m")
    out: list[Part] = []
    for i, t in enumerate(row.triggers):
        if i:
            out.append(W("· or"))
        out += _trigger_parts(t, names, i == 0, within_m)
    return out


def _if_parts(row: Row, names: Mapping[str, str]) -> list[Part]:
    c = row.condition
    if c is None:
        return []
    if c.kind == "period":
        out = [W("it is")]
        for i, period in enumerate(c.periods):
            out += ([W("or")] if i else []) + [C(_words(period))]
        return out
    if c.kind == "state" and c.entity:
        return [W("only if"), _chip(c.entity, names, "sn"), W("is"), C(_words(str(c.is_)))]
    if c.kind == "numeric" and c.entity:
        out = [W("only if"), _chip(c.entity, names, "sn"), W("is")]
        if c.above is not None:
            out += [W("above"), C(_trim(c.above), "num")]
        if c.below is not None:
            out += [W("below"), C(_trim(c.below), "num")]
        return out
    return [W("only if"), C(" or ".join(_words(x) for x in c.triggers) or _words(c.kind))]


_ACTION_WORDS = {
    "light_on": "on", "turn_on": "on", "light_off": "off", "turn_off": "off",
    "toggle": "toggled", "select": "set", "gentle": "opens gently",
}


def _then_parts(row: Row, names: Mapping[str, str]) -> list[Part]:
    a = row.action
    if a is None:
        return []
    if a.kind == "notify":
        return [W("sends a notice")]
    if a.kind == "addon_restart":
        return [W("restarts an add-on")]
    if a.kind == "service":
        return [W("calls a service")]
    out: list[Part] = []
    for i, target in enumerate(a.targets):
        if i:
            out.append(W("+"))
        out.append(_chip(target, names, ""))
    out.append(W(_ACTION_WORDS.get(a.kind, _words(a.kind))))
    if a.after_s:
        out += [W("after"), C(_secs(a.after_s), "num")]
    if a.for_s:
        out += [W("for"), C(_secs(a.for_s), "num")]
    return out


def row_parts(row: Row, names: Mapping[str, str]) -> list[Part]:
    """The Steps screen's chips for one row."""
    if row.kind == "when":
        return _when_parts(row, names)
    if row.kind == "if":
        return _if_parts(row, names)
    if row.kind == "then":
        return _then_parts(row, names)
    if row.kind == "block":
        return [W(_words(row.block or "block"))]
    return []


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
