"""The Motion light recipe: lights by time of day while someone is seen. Pure module.

Rows: `motion.when` — every motion sensor turning on and every distance sensor changing
is a lane trigger (the presence block lights only on a trigger; a distance reading
coming within the limit is how the blueprint reacts to someone coming closer);
`motion.presence` — the presence light block with the form as its settings.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping

from ..house import HouseSettings
from ..model import Row, Trigger
from ..periods import PERIODS
from ..sentence import C, P, Part, W, num, placeholder
from . import Field, RecipeDef, register

ID = "motion_light"
WHEN, PRESENCE = "motion.when", "motion.presence"
_HOUSE = HouseSettings()
_HOUSE_KEYS = ("on_after_s", "off_after_s", "brightness")

FIELDS = (
    Field("sensors", "entities", []),
    Field("lights", "period_lights", {p: {"regular": [], "dimmable": []} for p in PERIODS}),
    Field("distance_sensors", "entities", []),
    Field("max_distance_m", "metres", None),
    Field("ranges", "ranges", []),
    Field("pause_lights", "entities", None),          # None: the automation's own lights
    Field("on_after_s", "seconds", None, house_key="on_after_s"),
    Field("off_after_s", "seconds", None, house_key="off_after_s"),
    Field("brightness", "brightness", None, house_key="brightness"),
)


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    sensors = list(form.get("sensors") or ())
    distance = list(form.get("distance_sensors") or ())
    triggers = (*(Trigger("state", entity=s, to="on") for s in sensors),
                *(Trigger("state", entity=d) for d in distance))
    settings = {
        "sensors": sensors,
        "lights": copy.deepcopy(dict(form.get("lights") or {})),
        "distance_sensors": distance,
        "max_distance_m": form.get("max_distance_m"),
        "ranges": copy.deepcopy(list(form.get("ranges") or ())),
        "pause_lights": None if form.get("pause_lights") is None else list(form["pause_lights"]),
    }
    for key in _HOUSE_KEYS:              # None: the block reads the (resolved) house setting
        if form.get(key) is not None:
            settings[key] = copy.deepcopy(form[key])
    return (Row(WHEN, "when", triggers=triggers),
            Row(PRESENCE, "block", block="presence_light", settings=settings))


# --- Words ---------------------------------------------------------------------

def _lights(form: Mapping) -> list[str]:
    out: list[str] = []
    for period in PERIODS:
        p = (form.get("lights") or {}).get(period) or {}
        for e in [*(p.get("regular") or ()), *(p.get("dimmable") or ())]:
            if e not in out:
                out.append(e)
    return out


def _same_all_day(form: Mapping) -> bool:
    """The same lights in every period, none of them dimmed by time of day."""
    lights = form.get("lights") or {}
    sets = [frozenset((lights.get(p) or {}).get("regular") or ()) for p in PERIODS]
    dimmable = any((lights.get(p) or {}).get("dimmable") for p in PERIODS)
    return not dimmable and len(set(sets)) == 1


def _names(entities: list[str], names: Mapping[str, str], fallback: str) -> str:
    return ", ".join(names.get(e) or e for e in entities) or fallback


def _how(form: Mapping) -> str:
    return "on" if _same_all_day(form) else "by time of day"


def _off_after(form: Mapping) -> str:
    v = form.get("off_after_s")
    return num(_HOUSE.off_after_s if v is None else v, "s")


def line(form: Mapping, names: Mapping[str, str]) -> str:
    lights = _names(_lights(form), names, "lights")
    return f"Someone seen → {lights} {_how(form)} · off after *{_off_after(form)}* empty"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    sensors, lights = [e for e in form.get("sensors") or () if e], _lights(form)
    return [W("While"), C(_names(sensors, names, ""), "sn") if sensors else placeholder("sensor"),
            W("sees someone →"), C(_names(lights, names, ""), "lt") if lights else placeholder("lights"),
            W(f"{_how(form)} · off after nobody for"), C(_off_after(form), "num")]


def tile() -> list[Part]:
    return [W("While"), P("a sensor"), W("sees someone →"), P("lights"),
            W("by time of day · off after nobody for"), C(num(_HOUSE.off_after_s, "s"), "num")]


RECIPE = register(RecipeDef(ID, "Motion light", 1, FIELDS, build, describe, line, tile))
