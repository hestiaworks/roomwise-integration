"""Design fidelity: the canvas page "Roomwise" (project/Roomwise.dc.html) is the source.

Its CSS declarations and its words are copied into the page verbatim; these tests grep for the
copies. They prove copying, not rendering — tools/preview/preview.mjs is the look.
"""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "custom_components/roomwise/frontend/roomwise-page.js"
_spec = importlib.util.spec_from_file_location("check_kits", ROOT / "tools/check_kits.py")
check_kits = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_kits)


def own_css(src: str) -> str:
    """The page source with every shared kit block cut out: what this page defines itself."""
    for name in check_kits.KITS:
        src = src.replace(check_kits.block(src, name), "")
    return src


# --- Task 31: the shell ---------------------------------------------------------------------

DECLS = [
    "main{max-width:1180px;margin:0 auto;padding:32px;display:flex;flex-direction:column;gap:32px}",
    ".tabs{height:44px;display:flex;padding:0 32px;border-bottom:1px solid var(--line);overflow-x:auto}",
    ".arow2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,210px) auto 16px;align-items:center;gap:4px 16px;padding:10px 20px;min-height:64px}",
    ".rwr{display:grid;grid-template-columns:24px 66px minmax(0,1fr) auto;align-items:start;gap:10px 12px;padding:12px 16px}",
    ".ct{display:grid;grid-template-columns:60px 128px 70px 82px minmax(0,1fr);align-items:center;gap:12px;padding:10px 20px;font:400 14px/1.4 Barlow}",
]

COPY: list[str] = []


def test_canvas_declarations_present():
    css = PAGE.read_text()
    for d in DECLS:
        assert d in css, d


def test_canvas_copy_present():
    js = PAGE.read_text()
    for c in COPY:
        assert c in js, c


def test_no_class_collisions_with_kits():   # the UFH 0.6.0 lesson: .ck is the chart kit's
    assert ".ck{" not in own_css(PAGE.read_text())


def test_routes_in_the_address():
    js = PAGE.read_text()
    for here in ('"#automations"', "#a/", "/steps", "hashchange", "popstate", "history.pushState"):
        assert here in js, here


def test_tabs_and_app_bar():
    js = PAGE.read_text()
    for here in ('["Now", "Automations", "Activity", "Settings"]', '["Now", "Settings", "Steps"]', '"Trips"',
                 "New automation", 'class="crumb"', "period_word", 'class="mark"'):
        assert here in js, here
