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
ALLOWED_DIFFS: dict[str, tuple[str, str, Callable[[dict, Any], bool]]] = {}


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
