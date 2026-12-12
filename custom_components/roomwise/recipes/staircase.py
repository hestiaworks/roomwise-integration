"""The Staircase recipe: the owner's rules for the stairs. Pure module.

By day nothing. Evening and night, either sensor seeing someone lights the stairs (and
handrail) at the evening or night brightness; the Direction block then tells the way:
up — the stairs go off a little after; down — the chosen 1st-floor light(s) also come on
for a set time (optionally longer while a sensor sees someone) and the stairs go off a
little after; one end only — the stairs go off a short time after the window. The
upstairs hallway light is not touched. Every command holds its lights, so a motion light
turning the same light off leaves it on while the staircase still holds it.

Rows, as drawn on the Steps screen: `stairs.when` (either sensor turns on; the bottom's
limit kept in its settings for the words), `stairs.if` (evening or night), `stairs.then`
(stairs on), `stairs.direction` (the block, the bottom's distance filter included) with
branches `up` → `stairs.up`; `down` → `stairs.down` (the 1st-floor light, left out when
none is picked) and `stairs.down_stairs`; `one_end` → `stairs.one_end`. The block's
`did`/`say` texts give the trips' "what it did" and the Activity line.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..house import HouseSettings
from ..model import Action, Condition, Row, Trigger
from ..sentence import C, P, Part, W, num, placeholder
from . import Field, RecipeDef, register

ID = "staircase"
WHEN, IF, THEN, DIRECTION = "stairs.when", "stairs.if", "stairs.then", "stairs.direction"
UP, DOWN, DOWN_STAIRS, ONE_END = "stairs.up", "stairs.down", "stairs.down_stairs", "stairs.one_end"
LIT = ("evening", "night")
_HOLDS = {"holds": True}

FIELDS = (
    Field("bottom", "entity", None),
    Field("top", "entity", None),
    Field("bottom_distance", "entity", None),
    Field("max_m", "metres", 2.6),
    Field("window_s", "seconds", 30, least=1),
    Field("lights", "entities", []),
    Field("evening_pct", "percent", None, house_key="brightness.evening"),
    Field("night_pct", "percent", None, house_key="brightness.night"),
    Field("off_after_s", "seconds", 10),
    Field("one_end_s", "seconds", 20),
    Field("down_lights", "entities", []),
    Field("down_evening_pct", "percent", 60),
    Field("down_night_pct", "percent", 40),
    Field("down_for_s", "seconds", 180),
    Field("keep_on_while", "entity", None),
)


def _secs(seconds: float) -> str:
    return num(seconds, "s→min") if seconds and seconds % 60 == 0 else num(seconds, "s")


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def _stairs_pct(form: Mapping, house: HouseSettings) -> dict[str, int]:
    return {p: house.brightness[p] if form.get(f"{p}_pct") is None else form[f"{p}_pct"] for p in LIT}


def _down_pct(form: Mapping) -> dict[str, int]:
    return {p: _v(form, f"down_{p}_pct") for p in LIT}


def _refs(entities) -> str:
    """Entities as `{entity_id}`: Direction reads them as their names."""
    return ", ".join(f"{{{e}}}" for e in entities)


def _texts(form: Mapping, stairs: Mapping[str, int]) -> tuple[dict, dict]:
    """The trips' "what it did" and the Activity sentence's end and light, per outcome and period."""
    down, keep = list(form.get("down_lights") or ()), form.get("keep_on_while")
    off, one, dur = _secs(_v(form, "off_after_s")), _secs(_v(form, "one_end_s")), _secs(_v(form, "down_for_s"))
    pct = _down_pct(form)
    did: dict = {"up": {}, "down": {}, "one_end": f"One end only · stairs lit {one}"}
    say: dict = {"up": {}, "down": {}, "one_end": {}}
    for p in LIT:
        s = stairs[p]
        # As the canvas words each: going up "Night, so …", going down "It’s night, so …".
        went = f"the stairs and handrail went to {s} %"
        off_after = f"{went} and off {off} after."
        light_off = [f"Stairs {s} %", f"off {off} after"]
        did["up"][p] = f"Stairs {s} %"
        say["up"][p] = {"so": f"{p.capitalize()}, so {off_after}", "light": light_off}
        if down:
            did["down"][p] = f"Stairs {s} %, {_refs(down)} {pct[p]} % for {dur}"
            longer = f", longer while {{{keep}}} sees someone" if keep else ""
            say["down"][p] = {"so": f"It’s {p}, so {went} and the {_refs(down)} to {pct[p]} % for {dur}{longer}.",
                              "light": [f"{_refs(down)} {pct[p]} %", f"for {dur}"]}
        else:
            did["down"][p] = f"Stairs {s} %"
            say["down"][p] = {"so": f"It’s {p}, so {off_after}", "light": light_off}
        say["one_end"][p] = {"so": f"It’s {p}, so the stairs go off {one} later.",
                             "light": [f"Stairs {s} %", f"off {one} after"]}
    return did, say


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    bottom, top, distance = form.get("bottom"), form.get("top"), form.get("bottom_distance")
    lights = tuple(form.get("lights") or ())
    down = tuple(form.get("down_lights") or ())
    max_m = _v(form, "max_m")
    stairs = _stairs_pct(form, house)
    did, say = _texts(form, stairs)
    off_stairs = Action("light_off", lights, after_s=_v(form, "off_after_s"))

    when = Row(WHEN, "when", triggers=tuple(Trigger("state", entity=e, to="on", from_="off") for e in (bottom, top) if e),
               settings={"within_m": max_m} if distance and max_m else {})
    branches = {
        "up": (Row(UP, "then", action=off_stairs, settings=_HOLDS),),
        "down": (*((Row(DOWN, "then", settings=_HOLDS, action=Action(
            "light_on", down, _down_pct(form), for_s=_v(form, "down_for_s"),
            keep_on_while=form.get("keep_on_while"))),) if down else ()),
                 Row(DOWN_STAIRS, "then", action=off_stairs, settings=_HOLDS)),
        "one_end": (Row(ONE_END, "then", settings=_HOLDS,
                        action=Action("light_off", lights, after_s=_v(form, "one_end_s"))),),
    }
    settings = {"a": bottom, "b": top, "a_distance": distance, "a_max_m": max_m,
                "window_s": _v(form, "window_s"), "did": did, "say": say}
    return (when,
            Row(IF, "if", condition=Condition("period", periods=LIT)),
            Row(THEN, "then", action=Action("light_on", lights, stairs), settings=_HOLDS),
            Row(DIRECTION, "block", block="direction", settings=settings, branches=branches))


# --- Words ---------------------------------------------------------------------

def _names(entities, names: Mapping[str, str]) -> list[str]:
    return [names.get(e) or e for e in entities]


def line(form: Mapping, names: Mapping[str, str]) -> str:
    out = "Evening and night: stairs + handrail on"
    down = _names(form.get("down_lights") or (), names)
    if down:
        out += f" · going down also *{', '.join(down)}* for *{_secs(_v(form, 'down_for_s'))}*"
    return out


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    lights = [C(n, "lt") for n in _names(form.get("lights") or (), names)] or [placeholder("lights")]
    out = [W("Evening and night:"), C("bottom", "sn"), W("or"), C("top", "sn"), W("sensor sees someone →"), *lights]
    down = _names(form.get("down_lights") or (), names)
    if not down:
        return [*out, W("on")]
    return [*out, W("on · going down also"), *(C(n, "lt") for n in down),
            W("for"), C(_secs(_v(form, "down_for_s")), "num")]


def tile() -> list[Part]:
    return [W("Evening and night:"), P("bottom sensor"), W("or"), P("top sensor"), W("→"), P("stair lights"),
            W("on · going down also"), P("a light below"), W("for"), C(_secs(_v({}, "down_for_s")), "num")]


RECIPE = register(RecipeDef(ID, "Staircase", 1, FIELDS, build, describe, line, tile))
