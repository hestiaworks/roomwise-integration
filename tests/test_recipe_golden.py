"""Every recipe still says and builds what 0.1 did (`tests/golden/recipes_0_1.json`).

The golden file is written by `tools/golden_recipes.py` from 0.1's own code. A later change that
means to differ names itself here: a recipe whose version goes up in `ALLOWED_VERSION_BUMP`
(recipe id → its new version), a case whose output changes on purpose in `ALLOWED_DIFFS`
(a plain-words name → the check that tells it apart). Anything else that differs fails.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pytest

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import row_to_dict
from custom_components.roomwise.recipes import RECIPES

GOLDEN_PATH = Path(__file__).parent / "golden" / "recipes_0_1.json"

# The names the words are made with: most of the forms' entities, two left unnamed on purpose
# (the words then show the entity id, as 0.1 does for an entity without a name).
NAMES = {
    "binary_sensor.hallway_presence": "Hallway Motion Sensor",
    "binary_sensor.staircase_down_motion_presence": "Staircase Down Motion Sensor",
    "fan.bathroom_inside_switch_right": "Bathroom fan",
    "fan.toilet_inside_switch_left": "Toilet fan",
    "light.bathroom_led": "Bathroom LED",
    "light.ceiling_light": "Ceiling Light",
    "light.handrail_led": "Handrail LED",
    "light.kitchen_led": "Kitchen LED",
    "light.kitchen_sink_led": "Kitchen Sink LED",
    "light.staircase_led": "Staircase LED",
    "light.table_light": "Table Light",
    "light.toilet_led": "Toilet LED",
    "notify.phone": "Phone",
    "sensor.bathroom_temp_sensor_humidity": "Bathroom humidity",
    "sensor.boiler_stabilizer_power": "Boiler power",
    "switch.boiler_stabilizer_plug": "Boiler plug",
    "sensor.washer_cycle": "Washer cycle",
    "dev1": "Staircase Down Switch",
    # unnamed: sensor.staircase_down_motion_distance, sensor.boiler_stabilizer_voltage
}

# recipe id → the version it may now carry (0.1's name stays).
ALLOWED_VERSION_BUMP: dict[str, int] = {}

# "<rid>: what changed" → (recipe id, which output, is_allowed(case, now) -> bool). An allowed
# difference is checked by its own rule instead of equality; every other output still must match.
# What 0.1's chips said for a setting still empty.
_EMPTY_WORDS = {"The appliance", "someone", "the fan", "Curtains", "nothing yet", "a sensor", "lights", "its plug",
                "The tariff", "the selects", "a switch", "0 sensors"}


def _only_picks(case: dict, now: list[dict]) -> bool:
    """The sentence 0.1 said, but with "Pick a …" chips where a setting is still empty: each either
    stands in for 0.1's chip for that empty setting, or is added where 0.1 had none. Nothing else differs."""
    old, i, picks = case["describe"], 0, 0
    for j, part in enumerate(now):
        if i < len(old) and old[i] == part:
            i += 1
        elif part["cls"] == "chip ph" and part["text"].startswith("Pick "):
            picks += 1
            nxt = now[j + 1] if j + 1 < len(now) else None
            if i < len(old) and old[i]["text"] in _EMPTY_WORDS and (i + 1 == len(old) or old[i + 1] == nxt):
                i += 1  # in place of 0.1's chip for an empty setting
        else:
            return False
    return picks > 0 and i == len(old)


_PICKS = {"appliance": "Pick a sensor, Pick who", "fan": "Pick a fan", "gentle_curtains": "Pick curtains",
          "ha_start": "Pick one", "motion_light": "Pick a sensor, Pick a light", "recovery": "Pick a switch",
          "staircase": "Pick a light", "tariff": "Pick a sensor, Pick one", "wall_switch": "Pick a switch",
          "watchdog": "Pick a sensor"}
ALLOWED_DIFFS: dict[str, tuple[str, str, Callable[[dict, Any], bool]]] = {
    f"{rid}: empty form says {says}": (rid, "describe", _only_picks) for rid, says in _PICKS.items()
}


def plain(value: Any) -> Any:
    """As JSON keeps it: tuples become lists, keys strings."""
    return json.loads(json.dumps(value, ensure_ascii=False))


def field_dict(f) -> dict:
    return plain(asdict(f))


def parts(ps) -> list[dict]:
    return [plain({"text": p.text, "cls": p.cls, **({"edit": dict(p.edit)} if p.edit is not None else {})})
            for p in ps]


def rows_dicts(rows) -> list[dict]:
    return plain([row_to_dict(r) for r in rows])


def outputs(rid: str, form: dict) -> dict:
    """What 0.1 recorded for one form: its rows (built with the default house), line and describe."""
    r = RECIPES[rid]
    return {"rows": rows_dicts(r.build(form, HouseSettings())),
            "line": r.line(form, NAMES),
            "describe": parts(r.describe(form, NAMES))}


GOLDEN: dict = json.loads(GOLDEN_PATH.read_text(encoding="utf-8")) if GOLDEN_PATH.exists() else {}


def _allowed(rid: str, what: str, case: dict, now: Any) -> bool:
    return any(r == rid and w == what and ok(case, now) for r, w, ok in ALLOWED_DIFFS.values())


def test_every_recipe_has_a_golden_record():
    assert sorted(GOLDEN) == sorted(RECIPES)


@pytest.mark.parametrize("rid", sorted(GOLDEN))
def test_recipe_matches_0_1(rid):
    r, g = RECIPES[rid], GOLDEN[rid]
    assert (r.name, r.version) == (g["name"], g["version"]) or (
        r.name == g["name"] and ALLOWED_VERSION_BUMP.get(rid) == r.version)
    assert [field_dict(f) for f in r.fields] == g["fields"]
    assert parts(r.tile()) == g["tile"]
    assert g["cases"]
    for case in g["cases"]:
        now = outputs(rid, case["form"])
        for what in ("rows", "line", "describe"):
            assert now[what] == case[what] or _allowed(rid, what, case, now[what]), (what, case["form"])


def test_an_allowed_difference_is_only_a_pick_chip_for_an_empty_setting():
    old = {"describe": [{"text": "the fan", "cls": "chip fn"}, {"text": "off", "cls": "w"}]}
    assert _only_picks(old, [{"text": "Pick a fan", "cls": "chip ph"}, {"text": "off", "cls": "w"}])
    named = {"describe": [{"text": "Bathroom fan", "cls": "chip fn"}, {"text": "off", "cls": "w"}]}
    assert not _only_picks(named, [{"text": "Pick a fan", "cls": "chip ph"}, {"text": "off", "cls": "w"}])
    assert not _only_picks(old, [{"text": "Pick a fan", "cls": "chip ph"}, {"text": "on", "cls": "w"}])
