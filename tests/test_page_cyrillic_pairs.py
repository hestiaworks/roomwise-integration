"""Owner testing after 0.2.1: a label over each box of a pair, Cyrillic in a sans face, even outcome tags."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from tests.test_page_fixes import _run
from custom_components.roomwise.page import page_source

ROOT = Path(__file__).resolve().parents[1] / "custom_components/roomwise/frontend"
NODE = shutil.which("node")


def _src() -> str:
    return page_source()


# -- 1. paired number fields ------------------------------------------------------------------------

@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(("first", "second", "want"), [
    # the period, from the key
    ({"key": "evening_pct", "label": "Evening · night"}, {"key": "night_pct"}, ["Evening", "Night"]),
    ({"key": "down_evening_pct", "label": "Evening · night"}, {"key": "down_night_pct"}, ["Evening", "Night"]),
    ({"key": "day_pct", "label": "Brightness"}, {"key": "evening_pct"}, ["Day", "Evening"]),
    # the halves of "A · b" when the second has no label of its own
    ({"key": "start_w", "label": "Running above · for"}, {"key": "start_min"}, ["Running above", "For"]),
    # the paired input's own label
    ({"key": "auto_rise_by", "label": "Rises by"}, {"key": "auto_within_s", "label": "Within"}, ["Rises by", "Within"]),
    # nothing to go on: the keys in words
    ({"key": "low", "label": "Between"}, {"key": "high_value"}, ["Low", "High value"]),
])
def test_each_box_of_a_pair_gets_its_own_label(first, second, want):
    import json
    assert _run(["human", "PERIOD_WORDS", "pairLabels"], f"pairLabels({json.dumps(first)}, {json.dumps(second)})") == want


def test_pairs_are_drawn_with_a_label_over_each_stepper():
    src = _src()
    # the recipe-driven form (any recipe with `pair:`) and the 0.1 Staircase form both use it
    assert src.count("this._pairBox(") >= 3
    gen = src[src.index("  _inputHtml(i, ctx) {"):src.index("  /** \"Made for Home Assistant\" on Settings")]
    assert "pairLabels(i, pair)" in gen
    stair = src[src.index("  _pctPair(label"):src.index("  // Staircase ---")]
    assert "this._pairBox(" in stair
    assert '["Evening", "Night"]' in src
    assert re.search(r"\.pr\{[^}]*flex-direction:column", src) and ".prl{" in src
    # 0.3: the Staircase has no evening/night pair any more (a level per light, Task 16)
    assert 'this._fromLine(["form/evening_pct", "form/night_pct"]' not in src


# -- 2. Cyrillic -----------------------------------------------------------------------------------

CYR = "U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116"


def test_cyrillic_faces_for_every_weight():
    src = _src()
    faces = src[src.index("const FONT_FACES = `"):src.index("`;", src.index("const FONT_FACES = `"))]
    for w in (400, 500, 600, 700):
        assert re.search(rf"font-family:Barlow; font-style:normal; font-weight:{w}; font-display:swap;\s*"
                         rf"src:url\('/roomwise/frontend/fonts/roboto-cyrillic\.woff2'\) format\('woff2'\);\s*"
                         rf"unicode-range:{re.escape(CYR)};", faces), w
    assert re.search(r"font-family:'Roboto Mono'; font-style:normal; font-weight:400 500; font-display:swap;\s*"
                     r"src:url\('/roomwise/frontend/fonts/roboto-mono-cyrillic\.woff2'\) format\('woff2'\);\s*"
                     rf"unicode-range:{re.escape(CYR)};", faces)
    # after the Latin faces: the last face is checked first for a character in its range
    assert faces.index("roboto-cyrillic") > faces.index("barlow-700.woff2")


def test_cyrillic_files_are_bundled_and_small():
    for n in ("roboto-cyrillic.woff2", "roboto-mono-cyrillic.woff2"):
        b = (ROOT / "fonts" / n).read_bytes()
        assert b[:4] == b"wOF2" and len(b) < 40_000, n
    assert "Roboto Project Authors" in (ROOT / "fonts/OFL.txt").read_text(encoding="utf-8")


# -- 3. outcome tags on the Words tab ------------------------------------------------------------------

def test_outcome_tags_are_one_line_and_share_a_column():
    src = _src()
    words = src[src.index("  _recipeWords() {"):src.index("  // -- File: the same recipe as YAML")]
    assert '<div class="irow wl">' in words and '<div class="band wl">' in words
    assert "grid-column:2 / 5" not in words
    assert re.search(r"\.band\.wl\{[^}]*display:grid[^}]*grid-template-columns:max-content minmax\(0,1fr\) auto", src)
    assert re.search(r"\.band\.wl > \.irow\{[^}]*grid-template-columns:subgrid", src)
    assert re.search(r"\.irow\.wl \.kw\{[^}]*white-space:nowrap", src)
