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

# --- Task 32: Now -----------------------------------------------------------------------------

DECLS += [
    ".nrow{display:grid;grid-template-columns:12px minmax(0,1fr) minmax(0,1.3fr) 16px;align-items:center;gap:12px;width:100%;min-height:52px;padding:10px 20px;border:0;background:transparent;color:var(--ink);text-align:left;font:400 14px/1.4 Barlow;cursor:pointer}",
    ".quiet-line{padding:14px 20px;font:400 14px/1.45 Barlow;color:var(--muted)}",
    ".dot.on{background:var(--ok)}.dot.warn{background:var(--pending)}.dot.down{background:var(--c-down)}",
    ".nrow{grid-template-columns:12px minmax(0,1fr) 16px;padding:10px 16px}",
]
# "· 1 open" on the canvas: the count is the number of problems
COPY += ["Problems <span class=\"est\">· ${probs.length} open</span>", "Happening now",
         "Today <span class=\"est\">— what mattered</span>", "All activity", "<b>Nothing running.</b>"]

# --- Task 33: Automations ---------------------------------------------------------------------

DECLS += [
    ".flt.quiet .fbtn{height:26px;padding:0 10px;font-size:12px;font-weight:500;background:transparent;border-color:transparent}",
    ".flt.quiet .fbtn.on{background:var(--raised);border-color:var(--line);color:var(--ink)}",
    ".grp .gst{margin-left:auto;padding-left:16px;letter-spacing:0;text-transform:none;font:400 12px/1.3 Barlow;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}",
    ".arow2.run{box-shadow:inset 3px 0 0 var(--ok)}", ".arow2.isopen{background:var(--raised)}", ".arow2.isoff .amain{opacity:.62}",
    ".amain{display:flex;flex-direction:column;gap:3px;min-width:0;border:0;background:none;padding:0;color:var(--ink);text-align:left;cursor:pointer}",
    ".amain .l2{font:400 13px/1.4 Barlow;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}",
    ".ast{font:400 13px/1.35 Barlow;color:var(--muted);text-align:right;min-width:0}", ".ast.run{color:var(--ok);font-weight:600}",
    ".aexp{background:var(--canvas)}", ".aexp-f{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:10px 20px;border-top:1px solid var(--line)}",
    ".bmap{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:4px 16px 12px}",
    ".bm{background:var(--canvas);padding:8px 10px;font:400 12px/1.4 Barlow;color:var(--muted);min-width:0}",
    ".card-live{display:flex;align-items:center;gap:14px;padding:10px 16px;border-top:1px solid var(--line);background:var(--canvas)}",
    ".spark{flex:none;width:120px;height:36px}",
    ".card-q{display:flex;flex-wrap:wrap;gap:8px 18px;padding:10px 16px;border-top:1px solid var(--line)}",
    ".stp.s .inp{width:44px;height:28px;font-size:13px}", ".stp.s .sb{width:26px;height:28px;font-size:15px}",
    ".confirm-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:12px 20px;background:var(--wash);box-shadow:inset 3px 0 0 var(--accent);font:400 13px/1.45 Barlow}",
    ".rl{display:grid;grid-template-columns:minmax(0,230px) 26px minmax(0,250px) 26px minmax(0,1fr);align-items:center;padding:12px 20px}",
    ".node{display:flex;flex-direction:column;gap:2px;padding:8px 12px;border:1px solid var(--line);border-radius:2px;background:var(--canvas);color:var(--ink);text-align:left;font:400 14px/1.3 Barlow;cursor:pointer;min-width:0}",
    ".node.blk{background:transparent;border-style:dashed;border-color:var(--c-blk)}",
    ".arr{display:flex;justify-content:center;color:var(--disabled)}", ".outs{display:flex;flex-wrap:wrap;gap:6px}",
    ".arow2{grid-template-columns:minmax(0,1fr) auto;padding:10px 16px}",
]
# {n}, {name} and {old} on the canvas are the page's values
COPY += ["● Running now · ${n}", '"List", "Relations"',
         "<b>Switch on ${esc(c.name)}?</b> The old automation “${esc(c.old)}” does the same job. It is turned off in the same step, so the two never run together.",
         "Switch on, turn the old one off",
         "What makes each light and fan run. Click anything to open the automation that does it."]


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


def test_now_reads_the_page_data():
    js = PAGE.read_text()
    for here in ("d.problems", "d.now_rows", "d.nothing_line", "d.today", "d.today_line", 'class="nrow"',
                 'class="row tall"', "SEV[p.severity]", 'class="row log"', 'class="logfoot"', 'data-v="#activity"',
                 'part: "Settings"'):
        assert here in js, here


def test_automations_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/automation/enable", automation_id: id, turn_old_off: old',
                 'type: "roomwise/automation/disable", automation_id: id, turn_old_on: old',
                 'type: "roomwise/automation/quick", automation_id: id, field, value',
                 'role="switch"', 'aria-expanded="${open}"', 'class="spark"', 'class="bmap"', 'class="card-q"',
                 'class="stp s"', 'class="aexp-f"', ">Steps</button>", ">Open</button>", 'class="confirm-row"',
                 'role="alertdialog"', "this._data.relations", 'class="node blk"', "c.held", "c.live_cls"):
        assert here in js, here


# --- Task 34: New automation --------------------------------------------------------------------

DECLS_34 = [
    ".tiles2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}",
    ".tilepick{display:flex;flex-direction:column;gap:6px;padding:14px 16px;border:1px solid var(--line);background:var(--surface);color:var(--ink);text-align:left;cursor:pointer;min-width:0}",
    ".tilepick > b{font:600 16px/1.25 Barlow}",
    ".cards,.tiles2{grid-template-columns:minmax(0,1fr)}",
]
COPY_34 = ["1 · Where", "2 · What should it do", "— pick one; the dashed parts are what you fill in next", "Your own steps"]


def test_new_automation_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_34 + COPY_34:
        assert d in js, d


def test_new_automation_talks_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/recipes"', 'type: "roomwise/automation/create"', 'class="tilepick"',
                 'class="tiles2"', '"#new/"', 'role: "light"', '"House"'):
        assert here in js, here


# --- Task 35: an automation's Now and Trips --------------------------------------------------------

DECLS_35 = [
    ".hero{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;padding:16px 20px}",
    ".hero b.down{color:var(--c-down)}.hero b.up{color:var(--c-up)}",
    ".facts > div{min-height:40px;display:flex;align-items:center;gap:12px;padding:8px 20px;font:400 14px/1.35 Barlow}",
    ".hc-p{position:relative;height:110px;margin:0 64px 0 30px}",
    ".hc-r{position:absolute;left:calc(100% + 6px);transform:translateY(-50%);font:600 11px/1 Barlow;white-space:nowrap}",
    ".pass{display:grid;grid-template-columns:minmax(0,1fr) 130px minmax(0,1fr);align-items:center;gap:12px;padding:14px 20px}",
    ".pend{display:flex;flex-direction:column;gap:2px;padding:10px 12px;border:1px solid var(--line);background:var(--canvas);box-shadow:inset 3px 0 0 var(--c-occ);font:400 13px/1.35 Barlow}",
    ".parrow{display:flex;flex-direction:column;align-items:center;gap:4px;font:700 20px/1 Barlow;color:var(--c-down)}",
    ".cd-p{position:relative;height:54px;margin:0 8px;background:var(--canvas);border:1px solid var(--line)}",
    ".cd-win{position:absolute;top:-6px;bottom:-6px;width:2px;background:var(--ink)}",
    ".ct.head{min-height:34px;font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}",
    ".dir.up i{background:var(--c-up)}.dir.down i{background:var(--c-down)}.dir.near i{background:var(--disabled)}",
    ".meter{height:6px;background:var(--raised);position:relative;margin-top:4px}",
    ".ct{grid-template-columns:52px minmax(0,1fr) auto;gap:4px 10px;padding:10px 16px}",
]
# "30 s" on the canvas is the automation's window
COPY_35 = ['<div class="sl">What it does</div>', '<div class="sl">Now</div>', '<div class="sl">Its activity</div>',
           "Last 24 h", "Change in Settings", "Today’s trips, seconds between the sensors. Orange: up. Blue: down.",
           "Seconds between the two sensors. Orange: up. Blue: down. The line is the ${win} s window.",
           '<span>Time</span><span>Direction</span><span class="n">Seconds</span><span class="n dist">Bottom</span><span>What it did</span>']


def test_automation_now_and_trips_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_35 + COPY_35:
        assert d in js, d


def test_automation_now_reads_its_detail():
    js = PAGE.read_text()
    for here in ("d.does", "d.hero_cls", "d.chart", "c.aria", "c.points", "d.trip", "t.dots", "t.rows",
                 "t.calibration", "t.summary", "d.cdown", "d.facts", "d.log", 'class="cd-win"', 'class="hc-p" role="img"',
                 'class="pass" role="img"', 'class="meter" role="img"'):
        assert here in js, here
