"""A recipe's words: its sentence, list row line, tile and outcome words. Pure module.

Templates (`words.does`, `words.line`, `words.tile`, `words.outcomes`):
- `{key}` — the input by its kind: an entity is its name chip (`lt` for a light, `fn` for a fan,
  else `sn`), numbers carry their unit ("8 %", "1.5 m"; seconds as minutes when whole minutes
  from 2 min: "3 min", "60 s"), an empty input is its "Pick …" chip;
- `{key|filter}`, `{key|filter:arg}`, chained `{key|a|b}` — `filters.FILTERS`, given the value
  (a house-linked one read with the house's setting) and the form as it reads (defaults filled
  in); text a filter gives (and a `W`) joins the words around it, chips go in as they are, `None`
  leaves the input's empty words ("Pick …");
- `[ … ]` — shown only while every input inside is set (a tile shows it, with its chips; a 0 is
  set here, as 0.1 said "for 0 s");
  `[ … | … ]` — the part after `|` instead while not (a tile shows the first);
- a kind with words of its own (`kinds.KIND_WORDS`) says them for a bare `{key}`: a switch its
  name chip, curtains a chip each, an action "restart …" (a chip), a trigger "Porch Light goes
  off", a curve "slow start";
- test filters (`is:`, `not`, `same:`, `any`) say nothing: inside `[ … ]` a hole whose last filter
  is one counts as set by its answer (every other hole by its input's value, as in 0.2);
- `{x|items|each:<part>[/<sep>[/once]]}` — `words.parts.<part>` said once per record, its fields as
  `{.field}` holes, joined by `sep` (" · "); a filter's argument keeps its spaces (`join:, `);
- `*…*` — the list row's keys (`line` keeps them; `does` drops them);
- in outcomes, `{period}`, `{Period}` and `{name@period}` (`pct@period` → `evening_pct`,
  `down_pct@period` → `down_evening_pct`, a bare number: the words carry the unit); entities
  are written `{entity_id}`, which the block reads as their names when it speaks.
No `does`: `sentence.generic` writes one from the built rows. No `line`: `does` as plain text,
else the generic line. No `tile`: `does` for an empty form.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..house import HouseSettings
from ..model import Automation
from ..sentence import C, P, Part, W, num
from ..sentence import generic as _generic
from .compile import Values, build_rows
from .fileformat import PERIODS, Input, RecipeFile, house_key, period_keys
from .filters import FILTERS, TEST_FILTERS, Answer
from .kinds import KIND_CHIP, KIND_WORDS, KINDS, kind_items, kind_words, no_lights, with_house_levels

_DOMAIN_CLS = {"light": "lt", "fan": "fn"}


def _set(v: Any) -> bool:
    """Whether `[ … ]` may say a value: anything but `None`, `""`, `False`, an empty list or map, or
    lights by time of day with no light."""
    return not (v is None or v is False or v == "" or (isinstance(v, (list, tuple, Mapping)) and not v)
                or no_lights(v))


def _fname(f: str) -> str:
    """A filter's name, without its argument."""
    return f.partition(":")[0].strip()


def _entity_list(v: Any) -> bool:
    """A filter chain's answer that is entity ids (`{down_lights|lights_of}`): said as an entities
    input says them."""
    return isinstance(v, list) and all(isinstance(x, str) and "." in x for x in v)


# --- Templates -----------------------------------------------------------------------------

@dataclass(frozen=True)
class _Hole:
    name: str
    filters: tuple[str, ...]


@dataclass(frozen=True)
class _Opt:
    nodes: tuple
    other: tuple | None = None  # `[ … | other ]`: said instead while `nodes` can't be


def _opt(alts: list[list]) -> _Opt:
    other = [x for alt in alts[1:] for x in alt] if len(alts) > 1 else None
    return _Opt(tuple(alts[0]), None if other is None else tuple(other))


def _parse(text: str) -> tuple:
    """Literal text, holes and optional `[ … ]` / `[ … | … ]` groups (nested)."""
    stack: list[list[list]] = [[[]]]  # each open group: its alternatives
    i = 0
    buf = ""

    def flush() -> None:
        nonlocal buf
        if buf:
            stack[-1][-1].append(buf)
            buf = ""

    while i < len(text):
        ch = text[i]
        if ch == "{":
            end = text.find("}", i)
            if end < 0:
                buf += text[i:]
                break
            flush()
            name, *filters = text[i + 1:end].split("|")
            # a filter's argument keeps its spaces (`join:, `); its name doesn't
            stack[-1][-1].append(_Hole(name.strip(), tuple(f.lstrip() for f in filters)))
            i = end + 1
            continue
        if ch == "[":
            flush()
            stack.append([[]])
        elif ch == "|" and len(stack) > 1:
            flush()
            stack[-1].append([])
        elif ch == "]" and len(stack) > 1:
            flush()
            alts = stack.pop()
            stack[-1][-1].append(_opt(alts))
        else:
            buf += ch
        i += 1
    flush()
    while len(stack) > 1:  # an unclosed `[` (the file check refuses it): read as if closed
        alts = stack.pop()
        stack[-1][-1].append(_opt(alts))
    return tuple(stack[0][0])


def uses_period(template: Any) -> bool:
    """Whether outcome words change with the period."""
    if isinstance(template, Mapping):
        return any(uses_period(v) for v in template.values())
    if isinstance(template, list):
        return any(uses_period(v) for v in template)
    return isinstance(template, str) and any(
        x in template for x in ("{period", "{Period", "@period"))


# --- Values as words -----------------------------------------------------------------------

def _seconds(v: float) -> str:
    return num(v, "s→min") if v and v % 60 == 0 and v >= 120 else num(v, "s")


def number_words(kind: str, v: Any) -> str:
    k = KINDS.get(kind)
    if k is None or not k.number or isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if k.name == "seconds":
        return _seconds(v)
    return num(v, k.unit) if k.unit else f"{v:g}"


def _entities(v: Any) -> list[str]:
    if v is None or v == "":
        return []
    return [e for e in (v if isinstance(v, (list, tuple)) else [v]) if e]


class _Render:
    """One template for one form. `mode`: "parts" (does, tile), "text" (line), "refs" (outcomes)."""

    def __init__(self, r: RecipeFile, form: Mapping, names: Mapping[str, str], mode: str, *,
                 house: HouseSettings | None = None, period: str | None = None, tile: bool = False):
        self.inputs = {i.key: i for i in r.inputs}
        self.parts_of = (r.words or {}).get("parts") or {}  # `words: parts:`, said by `each:`
        self.record: Mapping | None = None  # the record `each:` is saying (its `{.field}` holes)
        self.vals = Values(r, form, house or HouseSettings())
        self.form = form
        self.names = names
        self.mode = mode
        self.house = house
        self.period = period
        self.tile = tile
        self._as_read: dict | None = None

    def as_read(self) -> dict:
        """The form as it reads, for filters: every input's value, defaults filled in."""
        if self._as_read is None:
            self._as_read = {k: self.vals.get(k) for k in self.inputs}
        return self._as_read

    # what a hole names

    def key_of(self, hole: _Hole) -> str | None:
        if hole.name.startswith("."):
            return None
        base, at, what = hole.name.partition("@")
        if at and what == "period" and self.period:
            return next((k for k in period_keys(base, self.period) if k in self.inputs), None)
        return hole.name if hole.name in self.inputs else None

    def value(self, key: str) -> Any:
        inp = self.inputs[key]
        if self.form.get(key) is None and house_key(inp.default) and self.house is None:
            return None  # "Same as Settings" with no house to read it from
        return self.vals.get(key)

    def shown(self, nodes) -> bool:
        """Whether every hole in `[ … ]` is set: one whose last filter is a test filter by its
        answer, a record's `{.field}` by the field's value, any other by its input's value."""
        if self.tile:
            return True
        for n in nodes:
            if not isinstance(n, _Hole):
                continue
            if n.filters and _fname(n.filters[-1]) in TEST_FILTERS:
                if not self.chain(n).answer:
                    return False
            elif n.name.startswith("."):
                if not _set((self.record or {}).get(n.name[1:])):
                    return False
            elif (key := self.key_of(n)) is not None:
                inp = self.inputs[key]
                if not (_set(self.value(key)) or (house_key(inp.default) and self.form.get(key) is None)):
                    return False
        return True

    # a hole as words

    def chain(self, h: _Hole) -> Any:
        """A hole's value through its filters: an input's (or a record's field), as the filters
        say it; `items` reads the input's kind, `each:` says a part per record."""
        key = self.key_of(h)
        kind = self.inputs[key].kind if key is not None else ""
        if h.name.startswith("."):
            v = (self.record or {}).get(h.name[1:])
        else:
            v = self.vals.get(key)
            if kind == "lights by time of day" and self.house is not None:
                v = with_house_levels(v, self.house.brightness)  # "Same as Settings": the house's level
        form = self.as_read()
        for f in h.filters:
            fname, _, arg = f.partition(":")
            fname = _fname(fname)
            if fname not in ("join", "each"):
                arg = arg.strip()  # a separator keeps its spaces
            if self.period:
                arg = arg.replace("@period", self.period)  # `{lights|level:@period}`
            if fname == "items":
                v = kind_items(kind, v)
            elif fname == "each":
                v = self.each(v, arg)
            else:
                fn = FILTERS[fname]
                v = fn(v, form, self.names, arg) if arg else fn(v, form, self.names)
            kind = ""  # after the first filter the value is no longer the input's kind
        return v

    def each(self, records: Any, arg: str) -> Any:
        """`each:<part>[/<sep>[/once]]`: the part said once per record, joined by `sep`."""
        name, _, rest = arg.partition("/")
        sep, _, once = rest.partition("/") if rest else (" · ", "", "")
        template = _parse(str(self.parts_of.get(name.strip()) or ""))
        outer, said, out = self.record, [], []
        try:
            for r in records if isinstance(records, (list, tuple)) else ([] if records is None else [records]):
                self.record = r if isinstance(r, Mapping) else {"value": r}
                flat = self.flat(template)
                text = "".join(x.text if isinstance(x, Part) else x for x in flat)
                if once.strip() == "once" and text in said:
                    continue
                said.append(text)
                out += ([sep] if out else []) + flat
        finally:
            self.record = outer
        if any(isinstance(x, Part) for x in out):
            return self.as_parts(out) if self.mode == "parts" else self.as_text(out)
        return "".join(out)

    def hole(self, h: _Hole) -> list:
        if h.name in ("period", "Period") and self.period:
            return [self.period if h.name == "period" else self.period.capitalize()]
        key = self.key_of(h)
        if key is None and not h.name.startswith("."):
            return [""]
        if h.name.startswith(".") and not h.filters:
            return self.field(h.name[1:], (self.record or {}).get(h.name[1:]))
        inp = self.inputs[key] if key is not None else None
        if h.filters:
            v = self.chain(h)
            if isinstance(v, Answer):
                return [""]  # a test says nothing
            if v is None:
                return self.plain(inp, None) if inp is not None else [""]
            if _entity_list(v):
                return self.entities(inp, v)
            if isinstance(v, Part):
                v = [v]
            if isinstance(v, list) and all(isinstance(x, Part) for x in v):
                return [f" {x.text} " if x.cls == "w" else x for x in v]  # a filter's words join the words around
            return [str(v)]
        v = self.value(key)
        if "@" in h.name:
            return [f"{v:g}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)]
        return self.plain(inp, v)

    def field(self, name: str, v: Any) -> list:
        """A record's `{.field}`: entities as an entities input says them, a number as a number,
        on/off, else its text; nothing when it has none."""
        if _entity_list(v) or (name in ("light", "entity", "targets") and isinstance(v, str) and v):
            return self.entities(None, v)
        if v is None:
            return [""]
        if isinstance(v, bool):
            return ["on" if v else "off"]
        if isinstance(v, (int, float)):
            return [f"{v:g}"]
        if isinstance(v, (list, tuple)):
            return [", ".join(str(x) for x in v)]
        return [str(v)]

    def entities(self, inp: Input | None, v: Any) -> list:
        """Entities as an entity input says them: `{id}` refs (outcomes), names (line), chips."""
        empty = (inp.placeholder or KINDS[inp.kind].placeholder) if inp is not None else ""
        ents = _entities(v)
        if self.mode == "refs":
            return [", ".join(f"{{{e}}}" for e in ents)]
        if self.mode == "text":
            return [", ".join(self.names.get(e) or e for e in ents) or empty]
        if not ents:
            return [P(empty)]
        return [C(self.names.get(e) or e, _DOMAIN_CLS.get(e.split(".", 1)[0], "sn")) for e in ents]

    def plain(self, inp: Input, v: Any) -> list:
        kind = KINDS[inp.kind]
        empty = inp.placeholder or kind.placeholder
        if kind.field_kind in ("entity", "entities"):
            return self.entities(inp, v)
        if inp.kind in KIND_WORDS:  # a switch is its name, an action "restart …", a curve "slow start"
            said = kind_words(inp.kind, v, self.names)
            if said is None:
                return [empty] if self.mode != "parts" else [P(empty)]
            if isinstance(said, list):
                return said if self.mode == "parts" else [self.as_text(said)]
            chip_cls = KIND_CHIP.get(inp.kind)
            return [C(said, chip_cls)] if chip_cls and self.mode == "parts" else [said]
        if v is None or v == "":
            if house_key(inp.default) and self.house is None:
                return ["as in Settings"] if self.mode != "parts" else [C("as in Settings", "num")]
            return [empty] if self.mode != "parts" else [P(empty)]
        if kind.number:
            text = number_words(inp.kind, v)
            return [text] if self.mode != "parts" else [C(text, "num")]
        if isinstance(v, bool):
            text = "on" if v else "off"
        else:
            text = str(v)
        return [text] if self.mode != "parts" else [C(text)]

    # the whole template

    def flat(self, nodes) -> list:
        out: list = []
        for n in nodes:
            if isinstance(n, str):
                out.append(n if self.mode == "text" else n.replace("*", ""))
            elif isinstance(n, _Hole):
                out += self.hole(n)
            elif self.shown(n.nodes):
                out += self.flat(n.nodes)
            elif n.other is not None:
                out += self.flat(n.other)
        return out

    def parts(self, nodes) -> list[Part]:
        return self.as_parts(self.flat(nodes))

    def as_parts(self, flat: list) -> list[Part]:
        out: list[Part] = []
        buf = ""
        for x in flat:
            if isinstance(x, Part):
                if buf.strip():
                    out.append(W(" ".join(buf.split())))
                buf = ""
                out.append(x)
            else:
                buf += x
        if buf.strip():
            out.append(W(" ".join(buf.split())))
        return out

    def text(self, nodes) -> str:
        return self.as_text(self.flat(nodes))

    @staticmethod
    def as_text(flat: list) -> str:
        out = ""
        prev_chip = False
        for x in flat:
            if isinstance(x, Part):
                chip = x.cls.startswith("chip")
                out += (", " if chip and prev_chip else "") + x.text
                prev_chip = chip
            else:
                out += x
                prev_chip = False
        return out


# --- The four -------------------------------------------------------------------------------

def _words(r: RecipeFile) -> Mapping:
    return r.words or {}


def _plain(r: RecipeFile, form: Mapping, names: Mapping[str, str]) -> tuple[list[Part], str]:
    a = Automation(id=r.id, name=r.name)
    return _generic(a, build_rows(r, form, HouseSettings()), names)


def does(r: RecipeFile, form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """The automation's sentence, as chips and words."""
    template = _words(r).get("does")
    if not template:
        return _plain(r, form, names)[0]
    return _Render(r, form, names, "parts").parts(_parse(template))


def line(r: RecipeFile, form: Mapping, names: Mapping[str, str]) -> str:
    """The list row's second line, its keys in `*…*`."""
    w = _words(r)
    if w.get("line"):
        return _Render(r, form, names, "text").text(_parse(w["line"]))
    if w.get("does"):
        return _Render(r, form, names, "text").text(_parse(w["does"].replace("*", "")))
    return _plain(r, form, names)[1]


def tile(r: RecipeFile) -> list[Part]:
    """The recipe's card: its `tile` words, else `does` for an empty form (placeholders, defaults)."""
    w = _words(r)
    template = w.get("tile") or w.get("does")
    if not template:
        return _plain(r, {}, {})[0]
    return _Render(r, {}, {}, "parts", tile=True).parts(_parse(template))


def _outcome(render: _Render, template: Any) -> Any:
    if isinstance(template, Mapping):
        return {k: _outcome(render, v) for k, v in template.items()}
    if isinstance(template, list):
        return [_outcome(render, v) for v in template]
    if isinstance(template, str):
        return render.text(_parse(template))
    return template


def outcome_words(r: RecipeFile, form: Mapping, house: HouseSettings, step: Mapping) -> dict[str, dict[str, Any]]:
    """{outcome: {period: words}} for a block step's outcomes that have words, per period of its
    `words_for:` (all three when it names none); entities as `{entity_id}`."""
    from .. import blocks

    templates = _words(r).get("outcomes") or {}
    block = blocks.REGISTRY.get(step.get("block") or "")
    if not templates or block is None:
        return {}
    words_for = step.get("words_for")
    if isinstance(words_for, str):  # `"$lights|periods:evening,night"`: the periods the lights are on in
        words_for = Values(r, form, house).sub(words_for)
    periods = tuple(words_for or PERIODS)
    out: dict[str, dict[str, Any]] = {}
    for outcome, template in templates.items():
        if outcome not in block.outcomes:
            continue
        out[outcome] = {p: _outcome(_Render(r, form, {}, "refs", house=house, period=p), template) for p in periods}
    return out
