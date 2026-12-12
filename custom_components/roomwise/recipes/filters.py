"""Filters: the phrases and values that need logic. Pure module.

Word filters — `{key|filter}` / `{key|filter:arg}` in a recipe's words. A filter is code, like a
block. Each takes the value (the input's, a house-linked one read with the house's setting; or the
previous filter's when chained: `{a|names|lower}`), the form as it reads (every input, defaults
filled in) and the names (entity id → name), plus the `arg` after `:` when the words give one. It
returns text (words in the sentence: they join the words around them), a `sentence.Part` or a list
of them (chips as they are; a `W` joins the words around it), or `None`: nothing to show, so the
input reads as empty (its "Pick …" chip).

Value filters — `"$key|filter"` / `"$key|filter:arg"` in a recipe's steps. Each takes the value,
the input's key, the recipe's values (`compile.Values`: `.form`, `.inputs`, `.get(key)`) and the
`arg`, and returns the value the row gets; `OMIT` leaves a `with:` key out.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from ..blocks.countdown import as_trigger
from ..blocks.watchdog import PERSISTENT, duration as _duration
from ..periods import PERIODS
from ..sentence import C, P, Part, W, num
from . import kinds_buttons
from .kinds import action_of, filled, kind_items


def _list(value: Any) -> list:
    if value is None or value == "":
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _text_of(value: Any, names: Mapping[str, str]) -> str:
    """An entity (or entities) by name, any other value as it is."""
    if isinstance(value, (list, tuple)):
        return ", ".join(names.get(e) or str(e) for e in value if e)
    if value is None or value is False:
        return ""
    if isinstance(value, str):
        return names.get(value) or value
    return str(value)


def _t(seconds: float) -> str:
    """0.1's time words: whole minutes as minutes ("1 min", "15 min"), else seconds."""
    v = seconds or 0
    return num(v, "s→min") if v and v % 60 == 0 else num(v, "s")


# --- Word filters: general -------------------------------------------------------------------

def names(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Entities by their names, "Hall LED, Porch Light"."""
    return ", ".join(names.get(e) or str(e) for e in _list(value))


def lower(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    return str(value if value is not None else "").lower()


def slug(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """"Washing machine" → "washing_machine" (for entity ids)."""
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").lower()).strip("_")


def count(value: Any, form: Mapping, names: Mapping[str, str], arg: str | None = None) -> str:
    """How many: "3", or with a word "3 lights" (`{x|count:light}`, "1 light"); a map counts its
    entries (a switch's buttons)."""
    n = len(value) if isinstance(value, Mapping) else len(_list(value))
    if not arg:
        return str(n)
    return f"{n} {arg}" if n == 1 else f"{n} {arg}s"


def minutes(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Seconds as minutes whenever they are whole minutes ("1 min", "3 min"), else "45 s"."""
    return _t(value)


def seconds(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Seconds as seconds, always: "60 s", "300 s"."""
    return num(value or 0, "s")


def text(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """The value as words, not a chip."""
    return "" if value is None else str(value)


def hide(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Nothing: the input only decides whether the `[ … ]` around it shows."""
    return ""


def say(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str:
    """These words whatever the value (`{bottom|say:bottom}`)."""
    return arg


def ph(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Part:
    """A dashed chip with these words whatever the value: a tile's "a sensor"."""
    return P(arg)


def or_(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Any:
    """These words when the value is empty (`{selects|names|or:the selects}`)."""
    return value if filled(value) else arg


def either(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str:
    """`{x|either:yes words/no words}`: the first while the value is set, else the second."""
    yes, _, no = arg.partition("/")
    return yes if filled(value) else no


def chip(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Part | None:
    """One chip of this kind (`{lights|chip:lt}`: "Hall LED, Porch Light"); nothing when empty."""
    words = _text_of(value, names)
    return C(words, arg) if words else None


def chips(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> list[Part] | None:
    """A chip of this kind per entity; nothing when empty."""
    ents = [e for e in _list(value) if e]
    return [C(names.get(e) or e, arg) for e in ents] or None


def num_(value: Any, form: Mapping, names: Mapping[str, str]) -> Part:
    """The value as it is in a number-style chip, an empty one too (a tariff's option)."""
    return C("" if value is None else str(value), "num")


def plural(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str:
    """`{max_attempts|plural:attempt}` → "3 attempts", "1 attempt"."""
    n = int(value or 0)
    return f"{n} {arg}{'s' if n != 1 else ''}"


def duration(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Minutes as hours and minutes: "2 h", "3 h 10 min", "40 min"."""
    return _duration(timedelta(minutes=float(value or 0)))


def plus(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """A percent with its sign: "+5 %"."""
    return f"+{num(value or 0, '%')}"


def or_name(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Any:
    """The value, else the name of the entity in input `arg` (nothing when it has none)."""
    if filled(value):
        return value
    return names.get(form.get(arg) or "") or None


def name_or_count(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str | None:
    """One entity by its name, more as "2 sensors"; nothing when none."""
    ents = _list(value)
    if not ents:
        return None
    return names.get(ents[0]) or ents[0] if len(ents) == 1 else f"{len(ents)} {arg}s"


def and_(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """A list as words: "a, b and c"."""
    items = [str(x) for x in _list(value)]
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


def cap(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """The first letter a capital: "evening and night" → "Evening and night"."""
    text = "" if value is None else str(value)
    return text[:1].upper() + text[1:]


def who(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Notify targets: "Home Assistant, Phone" (a Home Assistant notification is `persistent`)."""
    targets = ["Home Assistant" if t == PERSISTENT else names.get(t) or t for t in _list(value)]
    return ", ".join(targets) or "no one"


# --- Word filters: records, lists and words (0.3) ---------------------------------------------

def items(value: Any, form: Mapping, names: Mapping[str, str]) -> list:
    """The value's records (`kinds.kind_items`): the words pass the input's kind (buttons → a
    record per click that does something, covers, lights by time of day, a trigger); a value
    with no kind (a record's field) is a list."""
    return kind_items("", value)


def _word(v: Any) -> str:
    """A value as `is:` and `where:` compare it: "true", "false", "" (none), "8" (8.0), else its text."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        return f"{v:g}"
    return str(v)


def _field_and_values(arg: str) -> tuple[str, set[str]]:
    field_, _, values = arg.partition("=")
    return field_.strip(), {x.strip() for x in values.split(",")}


def where(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> list:
    """The records whose field is one of these (`where:do=on,off`; `where:dimmable=true`)."""
    field_, values = _field_and_values(arg)
    return [r for r in _list(value) if isinstance(r, Mapping) and _word(r.get(field_)) in values]


def pluck(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> list:
    """One field of every record (`pluck:targets`), lists flattened, each once in first-seen order;
    a record without it adds nothing."""
    out: list = []
    for r in _list(value):
        v = r.get(arg.strip()) if isinstance(r, Mapping) else None
        for x in v if isinstance(v, (list, tuple)) else [v]:
            if x is not None and x not in out:
                out.append(x)
    return out


def map_(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Any:
    """Words for values (`map:slow_start=slow at first/even=evenly/*=along its own curve`): a value
    not named says the `*` words, else its own with `_` as a space ("hold then open"); no value
    says nothing."""
    table: dict[str, str] = {}
    for pair in arg.split("/"):
        k, eq, v = pair.partition("=")
        if eq:
            table[k.strip()] = v.strip()
    if isinstance(value, (str, bool, int, float)) and _word(value) in table and _word(value) != "*":
        return table[_word(value)]
    if "*" in table:
        return table["*"]
    if value is None or value == "":
        return None
    return value.replace("_", " ") if isinstance(value, str) else str(value)


def join(value: Any, form: Mapping, names: Mapping[str, str], arg: str = ", ") -> str:
    """A list as one text, with this between (`join: + `; `, ` when none is given)."""
    return arg.join(str(x) for x in _list(value))


def area_names(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Lights by name ("Hall LED, Porch Light"); more than two lights all in one area are that
    area's lights ("kitchen lights")."""
    ents = [e for e in _list(value) if e]
    area = kinds_buttons._area_lights(ents, names)
    return f"{area} lights" if area else ", ".join(names.get(e) or str(e) for e in ents)


def each(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str:
    """`{x|items|each:<part>[/<sep>[/once]]}`: the part under `words: parts:` said once per record,
    its fields as `{.field}` holes, joined by `sep` (" · " when none is given); `once` says words
    that repeat only the first time. The words render it (`words._Render.each`): a part needs the
    words around it, so on its own this says nothing."""
    return ""


# --- Test filters: they say nothing; they decide whether a `[ … ]` shows ---------------------

@dataclass(frozen=True)
class Answer:
    """A test filter's answer: a hole whose last filter is a test counts as set by `answer`."""

    answer: bool


def is_(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Answer:
    """`is:off`, `is:on,off`, `is:false`: the value is one of these (`true`/`false` for on/off)."""
    return Answer(_word(value) in {x.strip() for x in arg.split(",")})


def not_(value: Any, form: Mapping, names: Mapping[str, str]) -> Answer:
    """The previous test turned round (`{x|is:single|not}`); after a value: the value is not set
    (nothing, off, 0, an empty list)."""
    return Answer(not value.answer) if isinstance(value, Answer) else Answer(not filled(value))


def same(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Answer:
    """`same:light`: the value is the input `light`'s (a list of one is its item, an empty list nothing)."""
    if isinstance(value, (list, tuple)) and len(value) <= 1:
        value = value[0] if value else None
    return Answer(value == form.get(arg.strip()))


def any_(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> Answer:
    """The value is set — anything but nothing, off, 0 or an empty list (`{x|where:do=step|any}`);
    `any:a,b`: it, or input `a` or `b`, is."""
    return Answer(filled(value) or any(filled(form.get(k.strip())) for k in arg.split(",") if k.strip()))


# --- Word filters: one recipe's phrases ------------------------------------------------------

def lights_of(value: Any, form: Mapping, names: Mapping[str, str]) -> list[str]:
    """Lights by time of day → every light once, day first: regular, then dimmable (a plain light
    list, as an older form holds, is itself)."""
    if not isinstance(value, Mapping):
        return [e for e in _list(value) if e]
    out: list[str] = []
    for period in PERIODS:
        p = (value or {}).get(period) or {}
        for e in [*(p.get("regular") or ()), *(p.get("dimmable") or ())]:
            if e not in out:
                out.append(e)
    return out


def _lit(value: Any, period: str) -> list[str]:
    """The lights on in a period of a lights-by-time-of-day value (regular and dimmable)."""
    p = (value or {}).get(period) if isinstance(value, Mapping) else None
    p = p if isinstance(p, Mapping) else {}
    return [*(p.get("regular") or ()), *(p.get("dimmable") or ())]


def lit_periods(value: Any, fallback: str = "") -> list[str]:
    """The periods with any light on, else the fallback's ("evening,night")."""
    out = [p for p in PERIODS if _lit(value, p)]
    return out or [p.strip() for p in fallback.split(",") if p.strip()]


def periods(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> list[str]:
    """Lights by time of day → the periods with any light (`{lights|periods:evening,night}`: those
    when none has a light)."""
    return lit_periods(value, arg)


def level(value: Any, form: Mapping, names: Mapping[str, str], arg: str = "") -> str | None:
    """Lights by time of day → a period's level (`{lights|level:@period}`): "30", or "20–30" when
    its lights differ. A regular light counts as 100; a dimmable one without a level (the house's,
    not known here) doesn't count. Nothing when the period has no lights."""
    p = (value or {}).get(arg) if isinstance(value, Mapping) else None
    p = p if isinstance(p, Mapping) else {}
    own = p.get("levels") or {}
    pcts = [100 for _ in p.get("regular") or ()] + [own[e] for e in p.get("dimmable") or () if own.get(e) is not None]
    if not pcts:
        return None
    lo, hi = min(pcts), max(pcts)
    return f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"


def how(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Lights by time of day: "on" — the same lights all day, none dimmed — else "by time of day"."""
    lights = value or {}
    sets = [frozenset((lights.get(p) or {}).get("regular") or ()) for p in PERIODS]
    dimmable = any((lights.get(p) or {}).get("dimmable") for p in PERIODS)
    return "on" if not dimmable and len(set(sets)) == 1 else "by time of day"


def curtains(value: Any, form: Mapping, names: Mapping[str, str]) -> list[str]:
    """Covers (`[{entity, variant}]`) → their entities."""
    out = []
    for c in _list(value):
        entity = c.get("entity") if isinstance(c, Mapping) else c
        if entity:
            out.append(entity)
    return out


def curve(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """A curve in a list row: "slow start", "even", "own curve"."""
    return value.replace("_", " ") if isinstance(value, str) else "own curve"


def curve_unless_even(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """", slow start" — nothing for the plain even curve."""
    return "" if value == "even" else f", {curve(value, form, names)}"


_HOW = {"slow_start": "slow at first", "even": "evenly", "hold_then_open": "after a pause"}


def curve_how(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """A curve in a sentence: "slow at first", "evenly", "along its own curve"."""
    return _HOW.get(value, value.replace("_", " ")) if isinstance(value, str) else "along its own curve"


_VERB = {"off": "goes off", "on": "comes on"}


def _fan_rises(form: Mapping) -> bool:
    return bool(form.get("humidity")) and bool(form.get("auto_rise_by"))


def _fan_auto(form: Mapping) -> bool:
    return _fan_rises(form) or (bool(form.get("humidity")) and bool(form.get("auto_level")))


def _fan_by_hand(form: Mapping) -> bool:
    return form.get("by_hand") is not False


def _fan_after(form: Mapping, names: Mapping[str, str]) -> str:
    """What the clear-the-air countdown waits for: "the light goes off" (the default)."""
    ev, light = as_trigger(form.get("start_event")), form.get("light")
    if ev is None or ev.entity == light:
        if not light:
            return "the fan starts"
        subject, to = "the light", ev.to if ev is not None else "off"
    else:
        subject, to = (names.get(ev.entity) or ev.entity) if ev.entity else "it", ev.to
    return f"{subject} {_VERB.get(to, 'changes')}"


def fan_start(value: Any, form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """How the fan comes on, up to its chip: "Turned on by hand →", or "By hand, or when
    [Bathroom humidity] rises [8 %] within [10 min] →"."""
    if not _fan_auto(form):
        return [W("Turned on by hand →")]
    hum = C((names.get(form["humidity"]) or form["humidity"]) if form.get("humidity") else "humidity", "sn")
    if _fan_rises(form):
        how_ = [W("rises"), C(num(form["auto_rise_by"], "%"), "num"), W("within"), C(_t(form["auto_within_s"]), "num")]
    else:
        how_ = [W("reaches"), C(num(form["auto_level"], "%"), "num")]
    return [W("By hand, or when" if _fan_by_hand(form) else "When"), hum, *how_, W("→")]


def fan_off(value: Any, form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """How it goes off, after the fan's chip (the words then say "· at most …")."""
    after = C(_t(form["after_s"]), "num")
    if not _fan_auto(form):
        light = form.get("light")
        if light and not form.get("start_event"):
            return [W("off"), after, W("after"), C(names.get(light) or light, "lt"), W("goes off")]
        return [W("off"), after, W(f"after {_fan_after(form, names)}")]
    out = [W("on · off at"), C(f"+{num(form['margin'], '%')}", "num")]
    if _fan_by_hand(form):
        return [*out, W("above before, or"), after, W(f"after {_fan_after(form, names)}")]
    return [*out, W("above before")]


def fan_line(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """The Fan's list row line: "By hand, or humidity rises *8 %* in *10 min* → fan on · off at
    *+5 %*, or *15 min* after the light goes off"."""
    clear = f"*{_t(form['after_s'])}* after {_fan_after(form, names)}"
    if not _fan_auto(form):
        return f"By hand → off {clear} · at most *{_t(form['max_s'])}*"
    if _fan_rises(form):
        auto = f"humidity rises *{num(form['auto_rise_by'], '%')}* in *{_t(form['auto_within_s'])}*"
    else:
        auto = f"humidity reaches *{num(form['auto_level'], '%')}*"
    start = f"By hand, or {auto}" if _fan_by_hand(form) else auto.capitalize()
    out = f"{start} → fan on · off at *+{num(form['margin'], '%')}*"
    return f"{out}, or {clear}" if _fan_by_hand(form) else out


def switch_name(value: Any, form: Mapping, names: Mapping[str, str]) -> str | None:
    """A wall switch's name (its devices'); nothing while no switch is picked."""
    return kinds_buttons.named({"devices": value}, names)


def switch_does(value: Any, form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """What a wall switch's buttons do: "→ toggle [Kitchen LED] · double click: brightness steps"."""
    return kinds_buttons.does({"buttons": value}, names)


def switch_line(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """A wall switch's list row line: "*4 buttons* · Kitchen LED, kitchen lights off"."""
    return kinds_buttons.line({"buttons": value}, names)


def appliance(value: Any, form: Mapping, names: Mapping[str, str]) -> str | None:
    """The appliance (its cycle sensor the value): its name, else its sensor's, else "The
    appliance"; nothing while none of them nor its plug's power is set."""
    if not (form.get("appliance_name") or value or form.get("power")):
        return None
    return form.get("appliance_name") or names.get(value or "") or "The appliance"


def appliance_when(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Which notices: "starts and finishes", "starts", "finishes"."""
    start, finish = form.get("notify_start") is not False, form.get("notify_finish") is not False
    return "starts and finishes" if start and finish else "starts" if start else "finishes"


def action_words(value: Any, form: Mapping, names: Mapping[str, str]) -> str | None:
    """An action input: "restart abcd1234_zigbee2mqtt", "turn on Porch Light"; nothing when none."""
    action = action_of(value)
    if action is None:
        return None
    targets = ", ".join(names.get(t) or t for t in action.targets)
    verb = "restart" if action.kind == "addon_restart" else action.kind.replace("_", " ")
    return f"{verb} {targets}".strip()


FILTERS: dict[str, Callable[..., Any]] = {
    "names": names,
    "lower": lower,
    "slug": slug,
    "count": count,
    "minutes": minutes,
    "seconds": seconds,
    "text": text,
    "hide": hide,
    "say": say,
    "ph": ph,
    "or": or_,
    "either": either,
    "chip": chip,
    "chips": chips,
    "num": num_,
    "plural": plural,
    "duration": duration,
    "plus": plus,
    "or_name": or_name,
    "name_or_count": name_or_count,
    "who": who,
    "and": and_,
    "cap": cap,
    "lights_of": lights_of,
    "how": how,
    "periods": periods,
    "level": level,
    "curtains": curtains,
    "curve": curve,
    "curve_unless_even": curve_unless_even,
    "curve_how": curve_how,
    "fan_start": fan_start,
    "fan_off": fan_off,
    "fan_line": fan_line,
    "switch_name": switch_name,
    "switch_does": switch_does,
    "switch_line": switch_line,
    "appliance": appliance,
    "appliance_when": appliance_when,
    "action_words": action_words,
    "items": items,
    "where": where,
    "pluck": pluck,
    "map": map_,
    "join": join,
    "area_names": area_names,
    "each": each,
    "is": is_,
    "not": not_,
    "same": same,
    "any": any_,
}

# Filters that say nothing and decide whether a `[ … ]` shows.
TEST_FILTERS = frozenset({"is", "not", "same", "any"})

# The words language's filters: none names a recipe's inputs (another input only through its
# argument), or each reads one input kind's value.
GENERAL_FILTERS = frozenset({
    "names", "lower", "slug", "count", "minutes", "seconds", "text", "hide", "say", "ph", "or", "either",
    "chip", "chips", "num", "plural", "duration", "plus", "or_name", "name_or_count", "who",
    "lights_of", "how", "periods", "level",
    "items", "where", "pluck", "map", "join", "and", "cap", "area_names", "each", *TEST_FILTERS,
})


# --- Value filters ---------------------------------------------------------------------------

OMIT = object()  # a value filter's answer: leave this `with:` key out


def _own(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """The form's own value; left out when it has none (the block reads the house setting)."""
    v = vals.form.get(key)
    return OMIT if v is None else copy.deepcopy(v)


def _stored(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """The form's own value; when it has none, an empty one of the default's shape (`{}`, `[]`),
    not the default (0.1's motion light: lights `{}`)."""
    v = vals.form.get(key)
    if v is not None:
        return copy.deepcopy(v)
    inp = vals.inputs.get(key)
    default = inp.default if inp is not None else None
    return {} if isinstance(default, Mapping) else [] if isinstance(default, list) else None


def _or(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """The value, else input `arg`'s (`automation_name`: the automation's), else None."""
    if filled(value):
        return value
    other = vals.get(arg)
    return other if filled(other) else None


def _or_none(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """The value, None when it is empty (0, "", [])."""
    return value if filled(value) else None


def _unless(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """None when the value is `arg` (`$when|unless:silent`), else the value."""
    return None if str(value) == arg else value


def _by_period(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """A light list → lights by time of day (`by_period:evening=evening_pct,night=night_pct`): the
    lights dimmable in each period named, each at the level its key holds (`None`: no level, the
    house's); the other periods without lights."""
    lights = [e for e in _list(value) if e]
    named = dict(x.split("=", 1) for x in (y.strip() for y in arg.split(",")) if "=" in x)
    out: dict[str, Any] = {}
    for p in PERIODS:
        out[p] = {"regular": [], "dimmable": list(lights) if p in named else []}
        pct = vals.get(named[p].strip()) if p in named else None
        if lights and pct is not None:
            out[p]["levels"] = {e: pct for e in lights}
    return out


def _periods(value: Any, key: str, vals: Any, arg: str = "") -> Any:
    """Lights by time of day → the periods with any light, else the fallback (`periods:evening,night`)."""
    return lit_periods(value, arg)


VALUE_FILTERS: dict[str, Callable[..., Any]] = {
    "own": _own,
    "stored": _stored,
    "or": _or,
    "or_none": _or_none,
    "unless": _unless,
    "by_period": _by_period,
    "periods": _periods,
}
