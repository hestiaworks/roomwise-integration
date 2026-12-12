"""House settings: the defaults every room and automation starts from. Pure module."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from typing import Any

from .periods import Start

_STARTS = ("day", "evening", "night")
_MAPS = ("brightness", "start_low")
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass(frozen=True)
class HouseSettings:
    day: Start = Start("sunrise")
    evening: Start = Start("sunset")
    night: Start = Start("fixed", "23:00")
    brightness: Mapping[str, int] = field(default_factory=lambda: {"day": 70, "evening": 30, "night": 10})
    on_after_s: int = 0
    off_after_s: int = 60
    pause: bool = True
    pause_s: int = 60
    guard: bool = True
    guard_min: int = 20
    silent_min: int = 120  # a humidity sensor with no report for this long shows under Problems
    steps: tuple[int, ...] = (5, 25, 50, 75, 100)
    start_low: Mapping[str, bool] = field(default_factory=lambda: {"evening": False, "night": True})

    def to_dict(self) -> dict:
        out: dict[str, Any] = {}
        for f in fields(self):
            v = getattr(self, f.name)
            if f.name in _STARTS:
                v = v.to_dict()
            elif f.name in _MAPS:
                v = dict(v)
            elif f.name == "steps":
                v = list(v)
            out[f.name] = v
        return out

    @classmethod
    def from_dict(cls, d: Mapping) -> HouseSettings:
        """Missing keys take the defaults; unknown keys are ignored."""
        base = cls()
        kw: dict[str, Any] = {}
        for f in fields(cls):
            if f.name not in d or d[f.name] is None:
                continue
            v = d[f.name]
            if f.name in _STARTS:
                v = v if isinstance(v, Start) else Start.from_dict(v)
            elif f.name in _MAPS:
                v = {**getattr(base, f.name), **v}
            elif f.name == "steps":
                v = tuple(int(x) for x in v)
            kw[f.name] = v
        return cls(**kw)


_NAMES = frozenset(f.name for f in fields(HouseSettings))


def _plain(key: str, value: Any) -> Any:
    """A value in its stored (JSON) shape, for comparison."""
    if isinstance(value, Start):
        return value.to_dict()
    if key in _STARTS and isinstance(value, Mapping):
        return Start.from_dict(value).to_dict()
    if key == "steps":
        return [int(x) for x in value]
    return value


def resolve(house: HouseSettings, overrides: Mapping[str, Any]) -> HouseSettings:
    """House settings with an automation's own values on top (`None` = same as house)."""
    merged = house.to_dict()
    for key, value in overrides.items():
        if key not in _NAMES or value is None:
            continue
        if key in _MAPS:
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = _plain(key, value)
    return HouseSettings.from_dict(merged)


def own_keys(overrides: Mapping[str, Any]) -> frozenset[str]:
    """The settings this automation sets itself (shown with "This room · reset")."""
    return frozenset(
        k for k, v in overrides.items()
        if v is not None and not (isinstance(v, Mapping) and not v)
    )


def diff(house: HouseSettings, values: Mapping) -> dict:
    """Only the values that differ from the house, in stored shape."""
    base = house.to_dict()
    out: dict[str, Any] = {}
    for key, value in values.items():
        if key not in _NAMES or value is None:
            continue
        if key in _MAPS:
            sub = {k: v for k, v in value.items() if base[key].get(k) != v}
            if sub:
                out[key] = sub
            continue
        plain = _plain(key, value)
        if plain != base[key]:
            out[key] = plain
    return out


def _whole(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _check(key: str, v: Any) -> str | None:
    if key in _STARTS:
        if not isinstance(v, Mapping) or v.get("kind") not in ("fixed", "sunrise", "sunset"):
            return "Pick a time, sunrise or sunset."
        if v["kind"] == "fixed" and not _HHMM.match(str(v.get("time", ""))):
            return "A time like 23:00."
        if not _whole(v.get("offset_min", 0)):
            return "A whole number of minutes."
        return None
    if key == "brightness":
        if not isinstance(v, Mapping) or not all(_whole(x) and 1 <= x <= 100 for x in v.values()):
            return "Brightness goes from 1 to 100 %."
        return None
    if key == "steps":
        if not isinstance(v, (list, tuple)) or not 2 <= len(v) <= 6:
            return "2 to 6 steps."
        if not all(_whole(x) and 1 <= x <= 100 for x in v):
            return "Steps go from 1 to 100 %."
        if any(b <= a for a, b in zip(v, v[1:])):
            return "Each step brighter than the one before."
        return None
    if key in ("pause", "guard"):
        return None if isinstance(v, bool) else "On or off."
    if key == "start_low":
        if not isinstance(v, Mapping) or not all(isinstance(x, bool) for x in v.values()):
            return "On or off."
        return None
    if key in ("on_after_s", "off_after_s", "pause_s"):
        if not _whole(v):
            return "A whole number of seconds."
        return None if v >= 0 else "Can't be less than zero."
    if key in ("guard_min", "silent_min"):
        if not _whole(v):
            return "A whole number of minutes."
        return None if v >= 1 else "At least 1 minute."
    return None


def validate_house(d: Mapping) -> dict[str, str]:
    """Field → plain-word error, for the fields present in `d`."""
    errors: dict[str, str] = {}
    for key, value in d.items():
        if key in _NAMES and (err := _check(key, value)):
            errors[key] = err
    return errors


# --- Engine settings (Settings › Roomwise) -------------------------------------------------

@dataclass(frozen=True)
class EngineSettings:
    """How Roomwise itself runs: `paused` (Pause all: only Wall switch automations still act),
    catch up after a restart on what was missed up to `catch_up_min`, a sensor counts as gone after
    `gone_after_min`, keep Activity for `keep_days`, the default notify targets ("Same as
    Settings" on an automation; `persistent` is drawn as "Home Assistant"), and `overdue_off`:
    "After a restart, turn off what should already be off" (on by default; `catch_up`)."""

    paused: bool = False
    catch_up_min: int = 30
    gone_after_min: int = 10
    keep_days: int = 14
    notify_targets: tuple[str, ...] = ("persistent",)
    overdue_off: bool = True

    def to_dict(self) -> dict:
        return {"paused": self.paused, "catch_up_min": self.catch_up_min, "gone_after_min": self.gone_after_min,
                "keep_days": self.keep_days, "notify_targets": list(self.notify_targets),
                "overdue_off": self.overdue_off}

    @classmethod
    def from_dict(cls, d: Mapping | None) -> EngineSettings:
        """Missing keys take the defaults; unknown keys are ignored."""
        d = d or {}
        kw: dict[str, Any] = {}
        for f in fields(cls):
            if d.get(f.name) is None:
                continue
            v = d[f.name]
            kw[f.name] = tuple(str(x) for x in v) if f.name == "notify_targets" else v
        return cls(**kw)


_ENGINE_RANGES = {"catch_up_min": (0, 1440), "gone_after_min": (0, 120), "keep_days": (1, 90)}
_ENGINE_NAMES = frozenset(f.name for f in fields(EngineSettings))


def validate_engine(d: Mapping) -> dict[str, str]:
    """Field → plain-word error, for the engine settings present in `d`."""
    errors: dict[str, str] = {}
    for key, v in d.items():
        if key not in _ENGINE_NAMES:
            continue
        if key in ("paused", "overdue_off"):
            if not isinstance(v, bool):
                errors[key] = "On or off."
        elif key == "notify_targets":
            if not isinstance(v, (list, tuple)) or not all(isinstance(x, str) and x for x in v):
                errors[key] = "Pick them from the list."
        else:
            lo, hi = _ENGINE_RANGES[key]
            unit = "days" if key == "keep_days" else "minutes"
            if not _whole(v):
                errors[key] = f"A whole number of {unit}."
            elif not lo <= v <= hi:
                errors[key] = f"From {lo} to {hi} {unit}."
    return errors
