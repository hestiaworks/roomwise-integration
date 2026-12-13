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
    "binary_sensor.fixture_hall_presence": "Hallway Motion Sensor",
    "binary_sensor.fixture_stairs_low_presence": "Staircase Down Motion Sensor",
    "fan.fixture_bath_fan_switch": "Bathroom fan",
    "fan.fixture_wc_fan_switch": "Toilet fan",
    "light.bathroom_led": "Bathroom LED",
    "light.ceiling_light": "Ceiling Light",
    "light.fixture_rail_led": "Handrail LED",
    "light.kitchen_led": "Kitchen LED",
    "light.fixture_counter_led": "Kitchen Sink LED",
    "light.staircase_led": "Staircase LED",
    "light.table_light": "Table Light",
    "light.toilet_led": "Toilet LED",
    "notify.phone": "Phone",
    "sensor.fixture_bath_humidity_sensor": "Bathroom humidity",
    "sensor.fixture_heater_power": "Boiler power",
    "switch.fixture_heater_plug": "Boiler plug",
    "sensor.washer_cycle": "Washer cycle",
    "dev1": "Staircase Down Switch",
    # unnamed: sensor.fixture_stairs_low_distance, sensor.fixture_heater_voltage
}

# recipe id → the version it may now carry (0.1's name stays).
ALLOWED_VERSION_BUMP: dict[str, int] = {
    "staircase": 3,  # the top sensor's limit (0.2 Task 9); lights by time of day, a level per light (0.3)
    "appliance": 2,  # detects its own cycle from the plug's power (Task 14)
    "recovery": 2,  # makes its recovery sensor (Task 15)
    "watchdog": 2,  # can make binary_sensor.sensors_silent (Task 15)
}

# recipe id → (field key → the field it adds): fields a later version adds after 0.1's (each named here).
def _new(key: str, kind: str, default: Any = None) -> dict:
    return {"key": key, "kind": kind, "default": default, "house_key": None, "least": 0}


ALLOWED_NEW_FIELDS: dict[str, dict[str, dict]] = {
    "appliance": {f["key"]: f for f in (
        _new("power", "entity"), _new("energy", "entity"), _new("price", "entity"), _new("own_cycle", "bool", True),
        _new("start_w", "number", 10), _new("start_min", "number", 2), _new("idle_w", "number", 5),
        _new("finish_min", "number", 10), _new("finished_min", "number", 60), _new("lockout_min", "number", 5),
        _new("monthly", "bool", False))},
    "watchdog": {"sensors_silent": _new("sensors_silent", "bool", False)},
    "staircase": {
        "top_distance": {"key": "top_distance", "kind": "entity", "default": None, "house_key": None, "least": 0},
        "top_max_m": {"key": "top_max_m", "kind": "metres", "default": 1.5, "house_key": None, "least": 0},
    },
}

# recipe id → (field keys a later version removed, field key → the field it became): fields a later
# version took away or changed (each named here).
ALLOWED_CHANGED_FIELDS: dict[str, tuple[tuple[str, ...], dict[str, dict]]] = {
    # 0.3: the light lists became lights by time of day, the four levels went into them
    "staircase": (("evening_pct", "night_pct", "down_evening_pct", "down_night_pct"), {
        "lights": _new("lights", "period_lights", {}), "down_lights": _new("down_lights", "period_lights", {})}),
}


def as_now(rid: str, form: dict) -> dict:
    """A 0.1 form as the current file reads it: a staircase through version 3's `upgrade:`."""
    if rid != "staircase":
        return form
    from .test_recipe_golden_0_2 import LIBRARY_0_2_UPGRADE
    return LIBRARY_0_2_UPGRADE[rid](form)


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
def _filled(v: Any) -> bool:
    return v not in (None, "", 0, False, [], {})


def _stairs_0_2(case: dict, now: list[dict]) -> bool:
    """The staircase's rows as 0.1 built them, but each sensor's distance limit on its own trigger:
    the bottom's from the WHEN row (only when there is a bottom sensor: 0.1 kept it there even
    with none), the top's new one (`top_distance`, `top_max_m`, 1.5 m by default); Direction gets
    `b_distance` and `b_max_m`. Nothing else differs."""
    form = case["form"]
    want = json.loads(json.dumps(case["rows"]))
    when = want[0]
    (when.get("settings") or {}).pop("within_m", None)
    if not when.get("settings"):
        when.pop("settings", None)
    limits = {form.get("bottom"): (form.get("max_m", 2.6), form.get("bottom_distance")),
              form.get("top"): (form.get("top_max_m", 1.5), form.get("top_distance"))}
    for t in when.get("triggers", []):
        within, near = limits.get(t.get("entity"), (None, None))
        if _filled(within) and _filled(near):
            t.update(within_m=within, distance=near)
    block = next(r for r in want if r.get("block") == "direction")
    block["settings"].update(b_distance=form.get("top_distance"), b_max_m=form.get("top_max_m", 1.5))
    return now == plain(want)


def _stairs_0_3(case: dict, now: list[dict]) -> bool:
    """0.2's staircase rows (`_stairs_0_2`); with no stair lights, as version 3 builds them: no level
    to carry (`test_recipe_golden_0_2.no_stair_lights`)."""
    if case["form"].get("lights"):
        return _stairs_0_2(case, now)
    from .test_recipe_golden_0_2 import unlit_rows
    return _stairs_0_2({**case, "rows": unlit_rows(case["rows"])}, now)


def _appliance_0_2(case: dict, now: list[dict]) -> bool:
    """0.1's appliance rows read its cycle sensor through a WHEN row and the block told the targets;
    0.2's block comes first (it watches the sensor itself), its outcomes' branches send the notice
    (0.1's words, from the outcome's data) and it makes its own cycle sensor once a plug's power is
    picked. A 0.1 form has none: it still reads the cycle sensor and makes nothing. Nothing else differs."""
    old = next(r for r in case["rows"] if r["kind"] == "block")["settings"]
    if [r["id"] for r in now] != ["appliance.cycle", "makes.cycle", "makes.monthly"]:
        return False
    block, made = now[0], now[1:]
    s = block["settings"]
    same = all(s[k] == old[k] for k in ("sensor", "name", "emoji", "currency"))
    reads_sensor = s["own_cycle"] is True and s["power"] is None
    targets = old["targets"]
    want = {o: [{"id": f"appliance.{o}", "kind": "then", "action": {
        "kind": "notify", "targets": targets, "params": {"title": "{title}", "message": "{message}"}}}]
        for o, flag in (("started", "notify_start"), ("finished", "notify_finish")) if old[flag] and targets}
    return (block["block"] == "appliance_cycle" and same and reads_sensor and block.get("branches", {}) == want
            and all(m["settings"]["enabled"] is False for m in made))


def _plus_makes(case: dict, now: list[dict]) -> bool:
    """0.1's rows exactly, and after them the helpers 0.2 makes (MAKES rows): nothing else differs."""
    return [r for r in now if r["kind"] != "makes"] == case["rows"] and any(r["kind"] == "makes" for r in now)


ALLOWED_DIFFS: dict[str, tuple[str, str, Callable[[dict, Any], bool]]] = {
    **{f"{rid}: empty form says {says}": (rid, "describe", _only_picks) for rid, says in _PICKS.items()},
    "staircase: each sensor's distance limit is its trigger's; the top has one (0.2); no stair lights, no level (0.3)":
        ("staircase", "rows", _stairs_0_3),
    "appliance: the block comes first, branches send the notice, its own cycle once a plug is picked (0.2)":
        ("appliance", "rows", _appliance_0_2),
    "recovery: makes its recovery sensor (0.2)": ("recovery", "rows", _plus_makes),
    "watchdog: can make binary_sensor.sensors_silent (0.2)": ("watchdog", "rows", _plus_makes),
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
    form = as_now(rid, form)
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
    added = ALLOWED_NEW_FIELDS.get(rid, {})
    removed, changed = ALLOWED_CHANGED_FIELDS.get(rid, ((), {}))
    assert [field_dict(f) for f in r.fields if f.key not in added] == [
        changed.get(f["key"], f) for f in g["fields"] if f["key"] not in removed]
    assert [field_dict(f) for f in r.fields if f.key in added] == list(added.values())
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
