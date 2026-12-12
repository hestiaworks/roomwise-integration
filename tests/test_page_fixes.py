"""The final review's page fixes that are plain functions: run in node from the page's own source."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAGE = Path(__file__).resolve().parents[1] / "custom_components/roomwise/frontend/roomwise-page.js"
NODE = shutil.which("node")


def _const(src: str, name: str) -> str:
    """`const name = …;` from the page: up to the first line that closes it at the left margin."""
    start = src.index(f"const {name} = ")
    end = src.index("\n};\n", start) + 4 if src[start:].split("\n", 1)[0].rstrip().endswith("{") else src.index(";\n", start) + 2
    return src[start:end]


def _run(names: list[str], expr: str):
    src = PAGE.read_text(encoding="utf-8")
    code = "\n".join(_const(src, n) for n in names) + f"\nprocess.stdout.write(JSON.stringify({expr}));"
    out = subprocess.run([NODE, "-e", code], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def test_a_recipe_id_with_digits_opens_its_new_automation():
    """Page I1: "#new/kitchen_lights_1" fell through to Now."""
    r = _run(["TOP_HASH", "PARTS", "RTABS", "routeOf"], 'routeOf("#new/kitchen_lights_1")')
    assert r["top"] == "New" and r["recipe"] == "kitchen_lights_1"


def test_a_taken_key_from_a_label_starting_with_a_digit_keeps_its_prefix():
    """Page M4: "15 min hold" taken → s_15_min_hold_2, never 15_min_hold_2."""
    k = _run(["keyFrom"], 'keyFrom("15 min hold", [{key: "s_15_min_hold"}])')
    assert k == "s_15_min_hold_2" and re.match(r"^[a-z][a-z0-9_]*$", k)


def test_leaving_a_recipe_with_nothing_unsaved_reads_it_again_next_time():
    """Page I2: the recipe screen is read again when entered (a Take it or Make it a setting in between)."""
    src = PAGE.read_text(encoding="utf-8")
    assert 'if (was.top === "Recipe" && (r.top !== "Recipe" || r.rid !== was.rid) && !this._rcDirty()) this._rc = null;' in src
    assert src.count("if (this._rc?.rid === rid) this._rc = null;") == 1      # _mkSave to the recipe
    assert src.count("if (this._rc?.rid === id) this._rc = null;") == 1       # _takeUpdate


def test_the_page_shows_every_save_question():
    """Fix-wave item 1: `_tariffSave` and `_saveAutomation` show the server's {confirm, used}."""
    src = PAGE.read_text(encoding="utf-8")
    assert 'this._saveAsk = { where: `a:${id}`, ...res, go: () => this._saveAutomation(id, true) }' in src
    assert 'this._saveAsk = { where: "tariff", ...res' in src
    assert 'this._saveAsk = { where: `update:${id}`' in src
    assert src.count('this._askRow("tariff")') == 2 and "this._askRow(`a:${d.id}`)" in src


def test_a_zone_with_half_hours_or_no_price_is_refused_in_words():
    src = PAGE.read_text(encoding="utf-8")
    assert '"Write the hours as 23:00–07:00."' in src and '"Give it a price."' in src


def test_own_steps_save_shows_the_question():
    """Re-review N2: `_saveSteps` said "Saved" and reverted the edit when the server asked first."""
    src = PAGE.read_text(encoding="utf-8")
    body = src[src.index("  async _saveSteps(id"):src.index("  async _saveNewSteps(")]
    assert "res.confirm" in body and "this._saveSteps(id, true)" in body and "confirm: true" in body
    assert "this._askRow(`s:${d.id}`)" in src


def test_no_save_swallows_a_question():
    """Every page call to a command that can answer `{confirm}` reads `res.confirm`."""
    src = PAGE.read_text(encoding="utf-8")
    asking = ("roomwise/automation/save", "roomwise/automation/quick", "roomwise/automation/delete",
              "roomwise/automation/make_setting", "roomwise/recipe/save", "roomwise/recipe/update",
              "roomwise/tariff/save", "roomwise/helper/rename")
    for m in re.finditer(r"async (_\w+)\([^)]*\) \{", src):
        end = src.find("\n  }\n", m.end())
        body = src[m.end():end]
        for cmd in asking:
            if f'_ws({{ type: "{cmd}"' in body:
                # a follow-up call sent with confirm already, or one whose answer is read
                assert "confirm" in body, (m.group(1), cmd)
    send = src[src.index("  async _mkSend("):]
    assert "res.confirm" in send[:send.index("\n  }\n")]   # make_setting built in _mkSave, sent here
