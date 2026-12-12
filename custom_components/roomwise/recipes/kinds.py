"""Input kinds: what a recipe file's `type:` may name. Pure module.

Each kind owns its 0.1 field kind (what the form, the page and `_field_error` know), the words for
an empty value ("Pick a sensor", …), whether it is a number and the unit its words carry. Kinds are
code, like blocks: a file names one, it cannot make one.

The first six are listed in a problem's words ("Kinds: seconds, minutes, metres, percent, lights,
motion sensor, …"), so their order here is the order a person reads.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..house import EngineSettings
from ..model import Action


@dataclass(frozen=True)
class Kind:
    name: str
    field_kind: str
    placeholder: str
    number: bool = False
    unit: str | None = None


def _k(*args: Any, **kw: Any) -> tuple[str, Kind]:
    k = Kind(*args, **kw)
    return k.name, k


KINDS: dict[str, Kind] = dict((
    _k("seconds", "seconds", "Pick a time", number=True, unit="s"),
    _k("minutes", "number", "Pick a time", number=True, unit="min"),
    _k("metres", "metres", "Pick a distance", number=True, unit="m"),
    _k("percent", "percent", "Pick a level", number=True, unit="%"),
    _k("lights", "entities", "Pick a light"),
    _k("motion sensor", "entity", "Pick a sensor"),
    _k("hours", "number", "Pick a time", number=True, unit="h"),
    _k("watts", "number", "Pick a value", number=True, unit="W"),
    _k("number", "number", "Pick a value", number=True),
    _k("on/off", "bool", "Pick one"),
    _k("text", "text", "Pick one"),
    _k("choice", "choice", "Pick one"),
    _k("sensor", "entity", "Pick a sensor"),
    _k("light", "entity", "Pick a light"),
    _k("fan", "entity", "Pick a fan"),
    _k("switch", "entity", "Pick a switch"),
    _k("plug", "entity", "Pick a switch"),
    _k("entity", "entity", "Pick one"),
    _k("sensors", "entities", "Pick a sensor"),
    _k("entities", "entities", "Pick one"),
    _k("notify targets", "entities", "Pick who"),
    _k("meters", "entities", "Pick one"),
    _k("lights by time of day", "period_lights", "Pick a light"),
    _k("distance ranges", "ranges", "Pick one"),
    _k("switches", "switches", "Pick a switch"),
    _k("buttons", "buttons", "Pick one"),
    _k("brightness steps", "steps", "Pick one"),
    _k("start low", "start_low", "Pick one"),
    _k("light settings", "light_settings", "Pick one"),
    _k("brightness by time of day", "brightness", "Pick one"),
    _k("covers", "covers", "Pick curtains"),
    _k("curve", "curve", "Pick one"),
    _k("trigger", "trigger", "Pick one"),
    _k("action", "action", "Pick one"),
    _k("price", "price", "Pick one", number=True),
))

# 0.1 field kinds whose values are numbers.
NUMBER_FIELDS = ("seconds", "percent", "number", "metres")


def _number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def field_error(field_kind: str, v: Any, least: float | None = 0) -> str | None:
    """A value a 0.1 field kind can't take, in plain words (0.1's `_field_error` rules; the kinds with
    their own editors are left to the dry run that builds and steps the rows). `None` is not checked."""
    least = least or 0
    if v is None:
        return None
    if field_kind == "entity" and not isinstance(v, str):
        return "Pick one from the list."
    if field_kind == "entities" and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
        return "Pick them from the list."
    if field_kind in NUMBER_FIELDS:
        if not _number(v):
            return "Has to be a number."
        if v < least:
            return "Can't be less than zero." if least == 0 else f"Can't be less than {least:g}."
        if field_kind == "percent" and v > 100:
            return "From 0 to 100 %."
    if field_kind == "bool" and not isinstance(v, bool):
        return "On or off."
    if field_kind in ("text", "choice") and not isinstance(v, str):
        return "Has to be text."
    if field_kind == "period_lights" and not isinstance(v, Mapping):
        return "Pick them from the list."
    if field_kind == "period_lights" and not _levels_fit(v):
        return "From 1 to 100 %."
    return None


def _levels_fit(v: Any) -> bool:
    """Lights by time of day: every light's own level (`levels`) a whole 1–100 (or none)."""
    if not isinstance(v, Mapping):
        return True
    for p in v.values():
        levels = p.get("levels") if isinstance(p, Mapping) else None
        for pct in (levels or {}).values() if isinstance(levels, Mapping) else ():
            if pct is not None and not (_number(pct) and 1 <= pct <= 100):
                return False
    return True


def validate_value(kind: str, value: Any, least: float | None) -> str | None:
    """A value an input of this kind can't take, in 0.1's words; `None` when it fits (or is empty)."""
    k = KINDS.get(kind)
    if k is None:
        return None
    if k.field_kind == "price" and value is not None and not _number(value):
        return "Has to be a number."
    return field_error(k.field_kind, value, least)


def filled(v: Any) -> bool:
    """Whether a value counts as set: not `None`, `""`, `False`, `0` or an empty list or map (0.1's
    recipes read 0 as "off": a fan's rise of 0 %, a staircase's limit of 0 m), nor lights by time
    of day with no light in any period."""
    if v is None or v is False or v == "":
        return False
    if isinstance(v, (int, float)):
        return v != 0
    if no_lights(v):
        return False
    return not (isinstance(v, (list, tuple, Mapping)) and not v)


_PERIODS = ("day", "evening", "night")


def no_lights(v: Any) -> bool:
    """Lights by time of day (`{period: {regular, dimmable, levels?}}`) with no light in any period."""
    if not isinstance(v, Mapping) or not v or not set(v) <= set(_PERIODS):
        return False
    return all(isinstance(p, Mapping) and not p.get("regular") and not p.get("dimmable") for p in v.values())


def with_house_levels(v: Any, brightness: Mapping[str, int]) -> Any:
    """Lights by time of day with every dimmable light's level filled in: its own, else the
    house's for the period (`brightness`, as the rows have it)."""
    if not isinstance(v, Mapping):
        return v
    out: dict[str, Any] = {}
    for period, p in v.items():
        if not isinstance(p, Mapping) or not p.get("dimmable") or brightness.get(period) is None:
            out[period] = p
            continue
        own = dict(p.get("levels") or {})
        out[period] = {**p, "levels": {**{e: brightness[period] for e in p["dimmable"]},
                                       **{e: x for e, x in own.items() if x is not None}}}
    return out


def action_of(spec: Any) -> Action | None:
    """An `action` input's value (`{kind, targets, params}`) as a row's action: an add-on restart
    names its add-on (`params.addon`) as the target. Nothing picked: None."""
    if not isinstance(spec, Mapping) or not spec.get("kind"):
        return None
    params = dict(spec.get("params") or {})
    if spec["kind"] == "addon_restart":
        addon = params.pop("addon", None)
        return Action("addon_restart", (str(addon),) if addon else (), params=params)
    return Action(str(spec["kind"]), tuple(spec.get("targets") or ()), params=params)


# House-linked defaults read from the engine settings (Settings › Roomwise), not `HouseSettings`.
ENGINE_KEYS = ("notify_targets",)


def resolve_notify(value: Any, engine: EngineSettings | None = None) -> tuple[str, ...]:
    """A `notify targets` value as it runs: `None` (never set: "Same as Settings") is the house's
    default targets; a stored list, even an empty one ("nobody", as 0.1 kept it), is itself."""
    if value is None:
        return tuple((engine or EngineSettings()).notify_targets)
    return tuple(str(x) for x in value)
