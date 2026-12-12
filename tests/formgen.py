"""Made-up forms for any recipe file: a value per input, by its kind.

`random_form(r, rng)` gives each input one of three: empty, its default, or a made-up value of its
kind's shape. Entities are fixtures (`light.fixture_<n>`, `binary_sensor.fixture_<n>`, …), so the
words name them through `tests/test_recipe_golden_0_2.py`'s `NAMES` (some named, some not, and the
lights in three areas). Used to record and check the 0.2 golden (`tools/golden_recipes.py`).
"""

from __future__ import annotations

import copy
import random
from typing import Any

from custom_components.roomwise.recipes.fileformat import Input, RecipeFile, house_key
from custom_components.roomwise.recipes.kinds import KINDS

PERIODS = ("day", "evening", "night")
_DOMAIN = {"light": "light", "lights": "light", "motion sensor": "binary_sensor", "sensor": "sensor",
           "sensors": "sensor", "fan": "fan", "switch": "switch", "plug": "switch", "entity": "sensor",
           "entities": "sensor", "meters": "sensor", "notify targets": "notify"}
LIGHTS = 8  # light.fixture_1 … _8: _1–_3 in the kitchen, _4–_5 the hallway, _6 a bedroom; _7, _8 unnamed


def _entity(rng: random.Random, domain: str) -> str:
    return f"{domain}.fixture_{rng.randint(1, LIGHTS if domain == 'light' else 4)}"


def _entities(rng: random.Random, domain: str, most: int = 3) -> list[str]:
    out: list[str] = []
    for _ in range(rng.randint(1, most)):
        e = _entity(rng, domain)
        if e not in out:
            out.append(e)
    return out


def _period_lights(rng: random.Random) -> dict:
    out = {}
    for p in PERIODS:
        out[p] = {"regular": _entities(rng, "light", 2) if rng.random() < 0.3 else [],
                  "dimmable": _entities(rng, "light", 2) if rng.random() < 0.6 else []}
    return out


def _clicks(rng: random.Random) -> dict:
    out = {}
    for click in ("single", "double", "long")[:rng.randint(1, 3)]:
        do = rng.choice(["toggle", "on", "off", "step", None])
        if do == "step":
            out[click] = {"do": "step", "light": _entity(rng, "light")}
        else:
            area = rng.choice([["light.fixture_1", "light.fixture_2", "light.fixture_3"],
                               ["light.fixture_4", "light.fixture_5", "light.fixture_6"], None])
            out[click] = {"do": do, "targets": (area or _entities(rng, "light", 4)) if do else []}
    return out


_LABELS = ("Top left", "Top right", "Bottom left", "Bottom right")


def _buttons(rng: random.Random, form: dict) -> dict:
    devices = [d.get("device_id") or d.get("topic") for d in form.get("devices") or ()] or ["dev_fixture_1"]
    # buttons on the switches picked (one not picked is never pressed: it builds nothing)
    return {f"{rng.choice(devices)}|{label}": _clicks(rng) for label in _LABELS[:rng.randint(1, 4)]}


def _number(rng: random.Random, kind: str, i: Input) -> Any:
    least = i.least or 0
    pick = {
        "seconds": lambda: rng.choice([5, 10, 30, 45, 60, 90, 120, 180, 300, 600, 900]),
        "minutes": lambda: rng.choice([1, 2, 5, 10, 20, 45, 90, 180]),
        "hours": lambda: rng.choice([1, 2, 12, 24, 48]),
        "metres": lambda: rng.choice([0, 0.5, 1.5, 2.6, 4]),
        "percent": lambda: rng.choice([0, 1, 5, 20, 30, 47, 60, 100]),
        "watts": lambda: rng.choice([2, 5, 10, 150, 2000]),
        "price": lambda: rng.choice([0.5, 2.64, 4.32]),
    }.get(kind, lambda: rng.choice([1, 3, 10, 75, 207]))
    v = pick()
    return v if v >= least else least


def made_up(i: Input, rng: random.Random, form: dict) -> Any:
    """A made-up value of the input's kind."""
    k = i.kind
    kind = KINDS[k]
    if kind.number:
        return _number(rng, k, i)
    if k in ("motion sensor", "sensor", "light", "fan", "switch", "plug", "entity"):
        return _entity(rng, _DOMAIN[k])
    if k == "notify targets":
        return rng.choice([["persistent"], ["notify.fixture_1"], ["persistent", "notify.fixture_2"]])
    if kind.field_kind == "entities":
        return _entities(rng, _DOMAIN.get(k, "sensor"))
    if k == "on/off":
        return rng.random() < 0.5
    if k == "text":
        return rng.choice(["", "Fixture words", "{name} went quiet"])
    if k == "choice":
        return rng.choice(list(i.options))
    if k == "lights by time of day":
        return _period_lights(rng)
    if k == "distance ranges":
        return [{"name": f"Range {n}", "from_m": n, "to_m": n + 1.5, "lights": _period_lights(rng)}
                for n in range(rng.randint(1, 2))]
    if k == "switches":
        return [{"device_id": "dev_fixture_1"}] if rng.random() < 0.5 else [
            {"device_id": "dev_fixture_1"}, {"topic": "zigbee2mqtt/Fixture switch 2/action"}]
    if k == "buttons":
        return _buttons(rng, form)
    if k == "brightness steps":
        return sorted(rng.sample([5, 10, 25, 50, 75, 100], rng.randint(2, 6)))
    if k == "start low":
        return {"evening": rng.random() < 0.5, "night": rng.random() < 0.5}
    if k == "light settings":
        return {_entity(rng, "light"): {"steps": sorted(rng.sample([5, 20, 50, 100], 2))}}
    if k == "brightness by time of day":
        return {p: rng.choice([1, 10, 40, 70, 100]) for p in PERIODS}
    if k == "covers":
        return [{"entity": f"cover.fixture_{n}", "variant": rng.choice(["gentle", "normal"])}
                for n in range(1, rng.randint(1, 3) + 1)]
    if k == "curve":
        return rng.choice(["slow_start", "even", "hold_then_open", [[0, 0], [0.5, 20], [1, 100]]])
    if k == "trigger":
        return {"kind": "state", "entity": _entity(rng, rng.choice(["light", "binary_sensor"])),
                "to": rng.choice(["off", "on", None])}
    if k == "action":
        return rng.choice([{"kind": "addon_restart", "params": {"addon": "abcd1234_fixture"}},
                           {"kind": "turn_on", "targets": _entities(rng, "light", 2)}])
    raise ValueError(f"formgen has no made-up value for {k!r}")


def empty(i: Input) -> Any:
    """What an empty input holds: `None` (house-linked: "Same as Settings"), else its default's
    empty shape."""
    if house_key(i.default) or i.default is None:
        return None
    if isinstance(i.default, list):
        return []
    if isinstance(i.default, dict):
        return {}
    if isinstance(i.default, str):
        return ""
    return None


def random_form(r: RecipeFile, rng: random.Random) -> dict:
    """A value per input: empty, its default, or a made-up one (buttons and the switches they are
    on mostly made up, or nothing they say would be heard)."""
    form: dict = {}
    for i in r.inputs:
        made = 0.8 if i.kind in ("switches", "buttons") else 1 / 3
        how = "made up" if rng.random() < made else rng.choice(("empty", "default"))
        if how == "empty":
            form[i.key] = empty(i)
        elif how == "default":
            form[i.key] = None if house_key(i.default) else copy.deepcopy(i.default)
        else:
            form[i.key] = made_up(i, rng, form)
    return form
