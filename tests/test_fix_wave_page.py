"""Fix wave after the 0.3 whole-branch review: the page, its words and the README."""

from __future__ import annotations

import re
from pathlib import Path

from custom_components.roomwise import sentence
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Row
from custom_components.roomwise.recipes import LIBRARY
from custom_components.roomwise.recipes.compile import build_rows

PAGE = Path(__file__).parent.parent / "custom_components" / "roomwise" / "frontend" / "roomwise-page.js"
README = Path(__file__).parent.parent / "README.md"


def test_page_2_the_blocks_heading_spans_the_menu_on_the_canvas_colour():
    js = PAGE.read_text(encoding="utf-8")
    assert 'style="grid-column:1 / -1;height:auto;margin:0;padding:12px 16px 4px;background:var(--canvas)">Blocks</div>' in js


def test_page_3_going_down_with_levels_does_not_read_on_at_for():
    form = {"bottom": "binary_sensor.b", "top": "binary_sensor.t",
            "lights": {"evening": {"dimmable": ["light.s"]}},
            "down_lights": {"evening": {"regular": ["light.k"], "dimmable": ["light.d"], "levels": {"light.d": 40}}}}
    rows = build_rows(LIBRARY["staircase"], form, HouseSettings())
    text = " ".join(" ".join(p.text for p in st["parts"]) for st in sentence.steps(rows, {"light.k": "Kitchen", "light.d": "Desk"}))
    assert "on at for" not in text and "on at 40 % evening for" in text  # the level is said, not dropped


def _node_text_insert(text: str, what: str, times: int) -> str:
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        import pytest
        pytest.skip("node is not installed")
    js = PAGE.read_text(encoding="utf-8")
    start = js.index("const textInsert = ")
    end = js.index("/** A lights-by-time-of-day value with one light's cell changed", start)
    code = js[start:end] + (f"let t = {json.dumps(text)};\nfor (let i = 0; i < {times}; i++) t = textInsert(t, {json.dumps(what)}).text;\n"
                            "process.stdout.write(t);")
    return subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout


def test_page_5_adding_a_setting_or_outcome_twice_names_the_second_one_afresh():
    from .blockfiles import CYCLE_STATES, LIGHT_FOR_A_WHILE
    import yaml

    got = yaml.safe_load(_node_text_insert(LIGHT_FOR_A_WHILE, "input", 2))
    assert "new_setting" in got["inputs"] and "new_setting_2" in got["inputs"]
    got = yaml.safe_load(_node_text_insert(LIGHT_FOR_A_WHILE, "output", 2))
    assert got["outputs"].count("new_outcome") == 1 and "new_outcome_2" in got["outputs"]
    got = yaml.safe_load(_node_text_insert(CYCLE_STATES, "remember", 2))
    assert "new_key" in got["remember"] and "new_key_2" in got["remember"]


def test_page_6_a_refused_remove_is_said_on_the_page():
    js = PAGE.read_text(encoding="utf-8")
    assert "an iPhone has no button title" in js


def test_page_4_the_states_tab_names_a_ways_if():
    js = PAGE.read_text(encoding="utf-8")
    assert 'w("· only if")' in js and "cond.older_than" in js


def test_page_8_a_light_stays_in_the_table_until_its_cross_is_pressed():
    js = PAGE.read_text(encoding="utf-8")
    assert "for (const e of keep) if (!lights.includes(e)) lights.push(e);" in js
    assert '"form/down_lights", house, true' in js


def test_n4_the_v2_staircase_form_keeps_its_times_of_day_and_replaces_line():
    js = PAGE.read_text(encoding="utf-8")
    i = js.index("const v2stairs = ")
    j = js.index("\n  }\n", i)
    body = js[i:j]
    assert "this._periodsLine()" in body and "this._replaces([periods.line], ctx)" in body
