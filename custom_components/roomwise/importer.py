"""Moving over: old Home Assistant automations become Roomwise automations. Pure module.

Each recognised automation (today: the `motion_time_based_lights` blueprint) becomes
a recipe-linked automation, switched off, that replaces its old one. Values equal to
the house settings are not stored as the automation's own. Unrecognised automations
are left alone.

The owner's old attempt at the stairs, the motion light "Staircase Down Light" (with
distance ranges), becomes a Staircase: its sensor the bottom, the hallway sensor the top.
Every other motion light, with ranges or not, stays a Motion light.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .house import HouseSettings, diff
from .model import Automation, Replaced
from .periods import PERIODS, Start
from .recipes import new_from_recipe

MOTION_BLUEPRINT = "motion_time_based_lights"
STAIRCASE_ALIAS = "staircase down light"  # the old automation's name, compared ignoring case
STAIRCASE_NAME = "Staircase lights"
STAIRCASE_TOP = "binary_sensor.hallway_motion_sensor_presence"  # the top of the stairs, also the hallway's
_STAIRCASE_INPUTS = frozenset({"motion_entities", "distance_sensors", "occupancy_max_distance", "distance_ranges"})

_MOTION_INPUTS = frozenset({
    "motion_entities", "distance_sensors", "occupancy_max_distance", "occupied_delay", "clear_delay",
    "manual_off_entities", "manual_off_enabled", "manual_off_reset_delay", "distance_ranges",
    *(f"{p}_{x}" for p in PERIODS for x in ("schedule", "regular_target", "dimmable_target", "brightness_pct")),
})


# What Home Assistant runs when the blueprint input is left out (the blueprint's own defaults).
_MOTION_DEFAULTS: Mapping[str, Any] = {
    "occupancy_max_distance": 0,
    "occupied_delay": 1,
    "clear_delay": 60,
    "manual_off_enabled": False,
    "manual_off_reset_delay": 300,
    "day_schedule": {"active_choice": "Fixed time", "Fixed time": "07:00:00", "Sunrise": 0, "Sunset": 0},
    "evening_schedule": {"active_choice": "Fixed time", "Fixed time": "18:00:00", "Sunrise": 0, "Sunset": 0},
    "night_schedule": {"active_choice": "Fixed time", "Fixed time": "23:00:00", "Sunrise": 0, "Sunset": 0},
    "day_brightness_pct": 100,
    "evening_brightness_pct": 30,
    "night_brightness_pct": 5,
}


@dataclass(frozen=True)
class Imported:
    ha_id: str
    entity_id: str
    alias: str
    automation: Automation
    ignored_inputs: tuple[str, ...] = ()
    seed: Mapping[str, Any] = field(default_factory=dict)  # {"lights": {entity: {...}}, "memory": {row_id: {...}}}


# --- Motion light ----------------------------------------------------------------

def _entities(v: Any) -> list[str]:
    """Entity ids from an entity list, a single id, or a target already expanded to `entity_id`."""
    if v is None:
        return []
    if isinstance(v, Mapping):
        v = v.get("entity_id")
        if v is None:
            return []
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v]


def _number(v: Any) -> int | float:
    n = float(v or 0)
    return int(n) if n.is_integer() else n


def _period_lights(source: Mapping, regular: str, dimmable: str, p: str) -> dict:
    return {"regular": _entities(source.get(regular.format(p))),
            "dimmable": _entities(source.get(dimmable.format(p)))}


def _range(r: Mapping) -> dict:
    lights = {p: _period_lights(r, "{}_regular", "{}_dimmable", p)
              for p in PERIODS if f"{p}_regular" in r or f"{p}_dimmable" in r}
    return {"name": str(r.get("name", "")), "from_m": _number(r.get("from")) / 100,
            "to_m": _number(r.get("to")) / 100, "lights": lights}


def motion_light_form(inputs: Mapping, house: HouseSettings) -> tuple[dict, dict]:
    """The Motion light form and the automation's own settings (only those not equal to the house).
    An input left out means the blueprint's default, as Home Assistant runs it."""
    inputs = {**_MOTION_DEFAULTS, **{k: v for k, v in inputs.items() if v is not None}}
    lights = {p: _period_lights(inputs, "{}_regular_target", "{}_dimmable_target", p) for p in PERIODS}
    ranges = [_range(r) for r in inputs.get("distance_ranges") or ()]
    max_cm = _number(inputs.get("occupancy_max_distance"))
    own = [e for p in lights.values() for e in (*p["regular"], *p["dimmable"])]
    pause_lights = _entities(inputs.get("manual_off_entities"))
    form = {
        "sensors": _entities(inputs.get("motion_entities")),
        "lights": lights,
        "distance_sensors": _entities(inputs.get("distance_sensors")),
        "max_distance_m": max_cm / 100 if max_cm else None,
        "ranges": ranges,
        "pause_lights": pause_lights if pause_lights and set(pause_lights) != set(own) else None,
    }
    values: dict[str, Any] = {
        "on_after_s": int(_number(inputs["occupied_delay"])),
        "off_after_s": int(_number(inputs["clear_delay"])),
        "pause_s": int(_number(inputs["manual_off_reset_delay"])),
        "pause": bool(inputs["manual_off_enabled"]),
        **{p: Start.from_blueprint(inputs[f"{p}_schedule"]) for p in PERIODS},
    }
    # Brightness only matters in a period with a dimmable light.
    dimmed = {p for p in PERIODS if lights[p]["dimmable"]
              or any((r["lights"].get(p) or {}).get("dimmable") for r in ranges)}
    brightness = {p: int(_number(inputs[f"{p}_brightness_pct"])) for p in sorted(dimmed)}
    if brightness:
        values["brightness"] = brightness
    return form, diff(house, values)


# --- Staircase ----------------------------------------------------------------------

def staircase_form(inputs: Mapping, top_entity: str | None) -> dict:
    """The Staircase form from the old ranged motion light: its first sensor is the bottom,
    its first distance sensor the bottom's distance, its range lights the stairs. The rest
    takes the recipe's defaults (no 1st-floor light: the owner picks one)."""
    sensors, distances = _entities(inputs.get("motion_entities")), _entities(inputs.get("distance_sensors"))
    lights: list[str] = []
    for r in inputs.get("distance_ranges") or ():
        for p in _range(r)["lights"].values():
            lights += [e for e in (*p["regular"], *p["dimmable"]) if e not in lights]
    max_cm = _number(inputs.get("occupancy_max_distance"))
    form = {
        "bottom": sensors[0] if sensors else None,
        "top": top_entity,
        "bottom_distance": distances[0] if distances else None,
        "lights": lights,
        "down_lights": [],
    }
    if max_cm:
        form["max_m"] = max_cm / 100
    return form


def _is_staircase(alias: str, inputs: Mapping) -> bool:
    return alias.strip().casefold() == STAIRCASE_ALIAS and bool(inputs.get("distance_ranges"))


# --- All of them -------------------------------------------------------------------

_TARGETS = ("_regular_target", "_dimmable_target")


def _expanded(inputs: Mapping, expand: Callable[[dict], list[str]]) -> dict:
    """The inputs with every light target (and range light target) turned into `{"entity_id": [...]}`."""
    def one(v: Any) -> Any:
        return {"entity_id": list(expand(dict(v)))} if isinstance(v, Mapping) else v

    out = {k: one(v) if k.endswith(_TARGETS) else v for k, v in inputs.items()}
    if inputs.get("distance_ranges"):
        out["distance_ranges"] = [
            {k: one(v) if k.endswith(("_regular", "_dimmable")) else v for k, v in r.items()}
            for r in inputs["distance_ranges"]]
    return out


def _sentence_case(alias: str) -> str:
    """"Toilet Light" -> "Toilet light"; words in capitals ("LED") stay."""
    words = alias.split(" ")
    rest = [w.lower() if w[:1].isupper() and w[1:].islower() else w for w in words[1:]]
    return " ".join([words[0], *rest])


def _blueprint(config: Mapping) -> str | None:
    path = ((config.get("use_blueprint") or {}).get("path")) or ""
    return path.rsplit("/", 1)[-1].removesuffix(".yaml") or None


def _all_lights(form: Mapping) -> list[str]:
    out: list[str] = []
    groups = [form["lights"], *(r["lights"] for r in form["ranges"])]
    for lights in groups:
        for p in lights.values():
            out += [e for e in (*p["regular"], *p["dimmable"]) if e not in out]
    return out


def _unique(a: Automation, taken: set[str]) -> Automation:
    aid, n = a.id, 2
    while aid in taken:
        aid, n = f"{a.id}_{n}", n + 1
    taken.add(aid)
    return replace(a, id=aid)


def import_all(configs: list[dict], entity_of: Mapping[str, str], area_of: Callable[[list[str]], str | None],
               expand: Callable[[dict], list[str]], house: HouseSettings,
               topic_to_device: Mapping[str, str], helper_states: Mapping[str, str],
               exists: Callable[[str], bool] = lambda _: False) -> list[Imported]:
    """Every recognised automation as a Roomwise automation, switched off, replacing its old one.
    (`topic_to_device` and `helper_states` are for the wall-switch and recovery imports;
    `exists` says whether an entity is in Home Assistant: the staircase's top sensor.)"""
    out: list[Imported] = []
    taken: set[str] = set()
    for config in configs:
        ha_id = str(config.get("id", ""))
        entity_id = entity_of.get(ha_id)
        if entity_id is None or _blueprint(config) != MOTION_BLUEPRINT:
            continue
        alias = str(config.get("alias") or ha_id)
        inputs = dict((config.get("use_blueprint") or {}).get("input") or {})
        if _is_staircase(alias, inputs):
            form = staircase_form(_expanded(inputs, expand), STAIRCASE_TOP if exists(STAIRCASE_TOP) else None)
            a = new_from_recipe("staircase", area_of(form["lights"]), form, STAIRCASE_NAME)
            overrides, known = {}, _STAIRCASE_INPUTS
        else:
            form, overrides = motion_light_form(_expanded(inputs, expand), house)
            a = new_from_recipe("motion_light", area_of(_all_lights(form)), form, _sentence_case(alias))
            known = _MOTION_INPUTS
        a = replace(_unique(a, taken), enabled=False, overrides=overrides,
                    replaces=(Replaced("automation", entity_id, alias),))
        ignored = tuple(sorted(k for k in inputs if k not in known))
        out.append(Imported(ha_id, entity_id, alias, a, ignored))
    return out

