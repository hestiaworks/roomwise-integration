"""The Gentle curtains recipe: a room's curtains open and close gently. Pure module.

What the `gentle_cover` module did per room: a cover entity (`cover.py`, one per automation made
from this recipe) whose open / close / position / stop — and tilt, as "go there gently", when
`tilt_gentle` — are asks to the Gentle move block, which moves the curtains in a few short moves
along the room's curves. The curve editor of `gentle_cover` becomes this form.

Form: `covers` — `[{entity, variant: "gentle"|"normal"}]`; `open_min`, `open_curve`, `close_min`,
`close_curve` (a curve: a preset name or its points); `every_s`, `min_step`; `tilt_gentle`;
`scale` (how the room counts: `open_is_100` or `closed_is_100`).

Rows: `gentle.when` (the gentle cover is asked to move: `cover_asked`) and `gentle.move` (the
Gentle move block, which sends the steps itself). Its outcomes (`done`, `stepped_aside`) lead to
nothing here; a custom copy can hang rows under them.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping

from ..gentle.block import DEFAULTS
from ..house import HouseSettings
from ..model import Row, Trigger
from ..sentence import C, P, Part, W
from . import Field, RecipeDef, register

ID = "gentle_curtains"
WHEN, MOVE = "gentle.when", "gentle.move"
NAME = "Gentle curtains"

FIELDS = (
    Field("covers", "covers", []),
    Field("open_min", "number", DEFAULTS["open_min"]),
    Field("open_curve", "curve", DEFAULTS["open_curve"]),
    Field("close_min", "number", DEFAULTS["close_min"]),
    Field("close_curve", "curve", DEFAULTS["close_curve"]),
    Field("every_s", "number", DEFAULTS["every_s"]),
    Field("min_step", "number", DEFAULTS["min_step"]),
    Field("tilt_gentle", "bool", DEFAULTS["tilt_gentle"]),
    Field("scale", "choice", DEFAULTS["scale"]),
)


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    settings = {f.key: copy.deepcopy(_v(form, f.key)) for f in FIELDS}
    settings["covers"] = [dict(c) if isinstance(c, Mapping) else c for c in form.get("covers") or ()]
    return (
        Row(WHEN, "when", triggers=(Trigger("cover_asked"),)),
        Row(MOVE, "block", block="gentle_move", settings=settings),
    )


# --- Words ---------------------------------------------------------------------

def _min(value) -> str:
    return f"{float(value):g} min"


def _curve(value) -> str:
    return value.replace("_", " ") if isinstance(value, str) else "own curve"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"Opens over *20 min*, slow start · closes over *10 min*" — the closing curve is named
    only when it is not the plain even one."""
    close = _v(form, "close_curve")
    close_words = "" if close == "even" else f", {_curve(close)}"
    return (f"Opens over *{_min(_v(form, 'open_min'))}*, {_curve(_v(form, 'open_curve'))} · "
            f"closes over *{_min(_v(form, 'close_min'))}*{close_words}")


def _curtains(form: Mapping, names: Mapping[str, str]) -> str:
    out = []
    for c in form.get("covers") or ():
        entity = c.get("entity") if isinstance(c, Mapping) else c
        if entity:
            out.append(names.get(entity) or entity)
    return ", ".join(out) or "Curtains"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    return [C(_curtains(form, names), "lt"), W("open over"), C(_min(_v(form, "open_min")), "num"),
            W("· close over"), C(_min(_v(form, "close_min")), "num"), W("gently")]


def tile() -> list[Part]:
    return [P("Curtains"), W("open over"), C(_min(DEFAULTS["open_min"]), "num"), W("· close over"),
            C(_min(DEFAULTS["close_min"]), "num"), W("gently")]


RECIPE = register(RecipeDef(ID, NAME, 1, FIELDS, build, describe, line, tile))
