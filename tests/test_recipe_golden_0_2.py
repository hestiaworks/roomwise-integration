"""Every Library recipe still says and builds what 0.2 did (`tests/golden/recipes_0_2.json`).

The golden is written by `tools/golden_recipes.py --release 0_2 --random 30` from 0.2's code: per
recipe its name, version, fields and tile, and per case (the 0.1 golden's forms, `{}`, every input
at its default and 30 seeded random forms from `tests/formgen.py`) the rows it builds with the
default house, its list line, its sentence and the outcome words of every block step that has
words.

The Library is read as of 0.2 for each id through `LIBRARY_0_2_UPGRADE[rid]`: a 0.2 form becomes
the form the current file reads (identity for every recipe but the staircase, whose version 3
converts it with its own `upgrade:`). A case that differs on purpose is named in
`ALLOWED_DIFFS_0_2`: only staircase forms that use version 3's new freedoms, never an upgraded form.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import row_to_dict
from custom_components.roomwise.recipes import LIBRARY
from custom_components.roomwise.recipes.apply import upgrade_form
from custom_components.roomwise.recipes.compile import build_rows, fields_of
from custom_components.roomwise.recipes.fileformat import RecipeFile, parse
from custom_components.roomwise.recipes.words import does, line, outcome_words, tile

from .test_recipe_golden import NAMES as NAMES_0_1
from .test_recipe_golden import field_dict, parts, plain

GOLDEN_0_2_PATH = Path(__file__).parent / "golden" / "recipes_0_2.json"
SEED = 2026_12_12

# 0.1's names, the formgen fixtures' (two lights and a sensor left unnamed on purpose) and the
# lights' areas, so the words that name an area ("kitchen lights off") are exercised.
NAMES: dict[str, str] = {
    **NAMES_0_1,
    **{f"light.fixture_{n}": f"Fixture light {n}" for n in range(1, 7)},
    **{f"binary_sensor.fixture_{n}": f"Fixture motion {n}" for n in range(1, 5)},
    **{f"sensor.fixture_{n}": f"Fixture sensor {n}" for n in range(1, 4)},
    **{f"switch.fixture_{n}": f"Fixture plug {n}" for n in range(1, 5)},
    **{f"fan.fixture_{n}": f"Fixture fan {n}" for n in range(1, 5)},
    **{f"cover.fixture_{n}": f"Fixture curtain {n}" for n in range(1, 4)},
    "notify.fixture_1": "Fixture phone",
    "dev_fixture_1": "Fixture switch 1",
    **{f"area:light.fixture_{n}": area for n, area in
       ((1, "Kitchen"), (2, "Kitchen"), (3, "Kitchen"), (4, "Hallway"), (5, "Hallway"), (6, "Bedroom"))},
    "area:light.kitchen_led": "Kitchen", "area:light.fixture_counter_led": "Kitchen",
    "area:light.table_light": "Kitchen", "area:light.ceiling_light": "Kitchen",
}


def case_key(case: Mapping) -> str:
    """A case's lasting name: its form's hash."""
    return hashlib.sha1(json.dumps(case["form"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def rows_dicts(rows) -> list[dict]:
    return plain([row_to_dict(r) for r in rows])


def _block_steps(steps) -> list[Mapping]:
    out: list[Mapping] = []
    for step in steps:
        if "block" in step:
            out.append(step)
        for sub in (step.get("branches") or {}).values():
            out += _block_steps(sub)
    return out


def outcomes_of(r: RecipeFile, form: Mapping) -> dict:
    """{step id: its outcome words} for every block step that has words (default house)."""
    out = {}
    for step in _block_steps(r.steps):
        said = outcome_words(r, form, HouseSettings(), step)
        if said:
            out[step["id"]] = said
    return plain(out)


def outputs(r: RecipeFile, form: Mapping) -> dict:
    """What a case records: rows, line, sentence and outcome words."""
    return {"rows": rows_dicts(build_rows(r, form, HouseSettings())), "line": line(r, form, NAMES),
            "describe": parts(does(r, form, NAMES)), "outcomes": outcomes_of(r, form)}


def record(r: RecipeFile, forms: list[dict]) -> dict:
    return {"name": r.name, "version": r.version, "fields": [field_dict(f) for f in fields_of(r)],
            "tile": parts(tile(r)), "cases": [{"form": form, **outputs(r, form)} for form in forms]}


GOLDEN_0_2: dict = json.loads(GOLDEN_0_2_PATH.read_text(encoding="utf-8")) if GOLDEN_0_2_PATH.exists() else {}


def _same(form: Mapping) -> dict:
    return dict(form)


def _file_0_2(rid: str) -> RecipeFile:
    """A Library file as 0.2 shipped it (`tests/fixtures/library_0_2/`)."""
    r, problems = parse((Path(__file__).parent / "fixtures" / "library_0_2" / f"{rid}.yaml").read_text(encoding="utf-8"), rid)
    assert r is not None, problems
    return r


STAIRS_V2_FILE = _file_0_2("staircase")


def _staircase(form: Mapping) -> dict:
    """A 0.2 staircase form as version 3 reads it: its own `upgrade:` from version 2."""
    return upgrade_form(STAIRS_V2_FILE, LIBRARY["staircase"], form, 2)


# recipe id → a 0.2 form as the current Library file reads it.
LIBRARY_0_2_UPGRADE: dict[str, Callable[[Mapping], dict]] = {
    **{rid: _same for rid in GOLDEN_0_2}, "staircase": _staircase}

# (recipe id, case_key) → why it differs on purpose.
ALLOWED_DIFFS_0_2: dict[tuple[str, str], str] = {}

_STAIRS_LEVEL = re.compile(r"(Stairs|went to) \d+(\.\d+)? %")


def _unsaid(value: Any) -> Any:
    return json.loads(_STAIRS_LEVEL.sub(r"\1 Pick a light %", json.dumps(value, ensure_ascii=False)))


def unlit_rows(rows: list) -> list:
    """A 0.2 staircase's rows with no stair lights as version 3 builds them (`no_stair_lights`)."""
    out = _unsaid(rows)  # Direction's row carries the outcome words too
    for r in out:
        if r["id"] == "stairs.then" and not r["action"].get("targets"):
            r["action"].pop("brightness", None)
    return out


def no_stair_lights(case: Mapping, now: Mapping) -> bool:
    """A 0.2 staircase with no stair lights, upgraded: its evening and night levels had no light to
    go with, so version 3 has none to carry. Everything is as 0.2 had it but the stairs' level:
    STAIRS.then lights nothing at no level (0.2: nothing at the house's or its own), and the outcome
    words (on Direction's row too) say the level as an empty setting ("Stairs Pick a light %")."""
    if case["form"].get("lights"):
        return False
    rows, said = unlit_rows(case["rows"]), _unsaid(case["outcomes"])
    return (now["rows"], now["line"], now["describe"], now["outcomes"]) == (rows, case["line"], case["describe"], said)


def test_every_library_recipe_has_a_0_2_record():
    assert sorted(GOLDEN_0_2) == sorted(LIBRARY)
    assert all(len(g["cases"]) >= 10 for g in GOLDEN_0_2.values())


def _as_0_3_2(rid: str, case: Mapping) -> list:
    """0.3.2 on purpose, Appliance only: a form with no "finished after" of its own takes the new default,
    10 min (washers pause 6-7 min mid-cycle), where 0.2's rows said 3; its cycle sensor may also read
    "paused" (the plug is out). Every sentence is the same."""
    if rid != "appliance":
        return case["rows"]
    out = json.loads(json.dumps(case["rows"]))
    for row in out:
        settings = row.get("settings", {})
        if case["form"].get("finish_min") is None and settings.get("finish_min") == 3:
            settings["finish_min"] = 10
        if row.get("id") == "makes.cycle":
            settings["options"] = ["idle", "running", "paused", "finished"]
    return out


@pytest.mark.parametrize("rid", sorted(GOLDEN_0_2))
def test_recipe_matches_0_2(rid):
    r, g = LIBRARY[rid], GOLDEN_0_2[rid]
    for case in g["cases"]:
        if (rid, case_key(case)) in ALLOWED_DIFFS_0_2:
            continue
        form = LIBRARY_0_2_UPGRADE[rid](case["form"])
        if rid == "staircase" and not case["form"].get("lights"):
            assert no_stair_lights(case, outputs(r, form)), case["form"]
            continue
        assert rows_dicts(build_rows(r, form, HouseSettings())) == _as_0_3_2(rid, case), case["form"]
        assert (line(r, form, NAMES), parts(does(r, form, NAMES))) == (case["line"], case["describe"]), case["form"]
        assert outcomes_of(r, form) == case["outcomes"], case["form"]
    assert parts(tile(r)) == g["tile"]


def test_formgen_is_seeded():
    import random

    from .formgen import random_form

    r = LIBRARY["wall_switch"]
    assert random_form(r, random.Random(1)) == random_form(r, random.Random(1))


@pytest.mark.parametrize("rid", sorted(set(GOLDEN_0_2) - {"staircase"}))
def test_no_0_2_form_key_is_renamed(rid):
    """Form keys are never renamed: every key 0.2's fields had is still a field of the Library file (the
    staircase's four retired keys are pinned in test_staircase_v3)."""
    assert {f["key"] for f in GOLDEN_0_2[rid]["fields"]} <= {i.key for i in LIBRARY[rid].inputs}
