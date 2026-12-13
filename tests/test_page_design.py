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
                 'class="stp s"', 'class="aexp-f"', ">Steps</button>", ">Settings</button>", 'class="confirm-row"',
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


# --- Task 36: Settings forms and the house Settings -----------------------------------------------

DECLS_36 = [
    ".form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;padding:20px}",
    ".field{display:flex;flex-direction:column;gap:6px;min-width:0}",
    ".stp{display:inline-flex;align-items:stretch;flex:none;border:1px solid var(--line);border-radius:2px;background:var(--canvas)}",
    ".inpu{display:flex;align-items:center;gap:8px}",
    ".chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".chip{display:inline-flex;align-items:center;gap:6px;min-height:30px;padding:0 10px;border:1px solid var(--line);border-radius:2px;background:var(--canvas);color:var(--ink);font:500 13px/1.2 Barlow;cursor:pointer;white-space:nowrap}",
    ".chip.lt{background:var(--wash);border-color:transparent;color:var(--accent-ink)}",
    ".chip.add{border-style:dashed;background:transparent;color:var(--muted)}",
    ".from{font:400 12px/1.4 Barlow;color:var(--muted)}",
    ".replaces{font:400 13px/1.45 Barlow;color:var(--muted)}",
    ".swgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line)}",
    ".swb{background:var(--surface);padding:14px 16px;display:flex;flex-direction:column;gap:6px;min-width:0}",
    ".swb .clk{display:grid;grid-template-columns:56px minmax(0,1fr);gap:8px;align-items:start}",
    ".tl-bar{position:relative;height:28px;background:var(--raised)}",
    ".tl-now{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink);z-index:2}",
    ".dim{opacity:.5;pointer-events:none}",
    ".lnk{padding:0;border:0;background:none;color:var(--accent-ink);font:600 13px/1.4 Barlow;cursor:pointer;text-decoration:underline;text-underline-offset:2px}",
    ".form{grid-template-columns:minmax(0,1fr);padding:16px}",
]
COPY_36 = [
    # Staircase
    'Sensors <span class="est">— the order they see you in is the direction</span>', "Bottom of the stairs",
    "Top of the stairs", "The other sensor within", "Bottom sensor counts within",
    "Farther is someone walking past on the 1st floor. 0 m: any distance.",
    'The stairs <span class="est">— both directions, by time of day</span>', "Same as Settings",
    "Off after you’ve left", "Only one end saw someone: off after", 'Going down <span class="est">— also a light on the 1st floor</span>',
    "Not picked. The stairs work without it: going down just lights the stairs.", "On for",
    "Longer while someone is seen by", "Or nobody: just the minutes.", "use its own times",
    "turned off when this was switched on.",
    # Fan, bathroom and toilet
    '<div class="sl">Devices</div>', "The room’s light", 'Turn on <span class="est">— either way, or both</span>', "By hand",
    "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
    "Automatically when the humidity rises", "A bath or shower. The humidity from before the rise is remembered.",
    "Off here: the ${room}’s sensor reports humidity too rarely to tell a rise.",
    "Rises by", "% within", "Or reaches", "Either can be off: set it to 0.",
    'Turn off <span class="est">— the rule depends on how it came on</span>', "After a humidity rise",
    "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
    "Back to before, plus", "Clear the air",
    "Turned on by hand and the humidity didn’t rise: a countdown that starts when the light goes off. A real rise meanwhile hands over to the rule above.",
    "After the light goes off", "Light never on: counted from when the fan started. Light on again: the countdown waits.",
    "At most, whatever the rule", "So a light left on can’t run the fan for ever.", "Counts as a real rise from",
    "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
    "New — no old automation did this.", "The light on again",
    # Gentle curtains
    "Which curtains", "+ curtain", 'How they move <span class="est">— a few short moves with pauses, along a curve</span>',
    "Open over", "Close over", "A move every", "Smallest move", "Smaller moves are joined into the next one.",
    "“Open gently” and “Close gently” can also be used as a step in any automation, e.g. at a wake-up time.",
    "Replaces the Gentle Cover module for this room; it is switched off for the room when this is switched on.",
    '"Slow start"', '"Even"',
    # Wall switch
    "press one on the wall to find it here",
    'Dimmable lights <span class="est">— where a light starts when this switch turns it on, and what a double click does</span>',
    "use its own for this switch", "Start at the lowest step in the evening",
    "Start at the lowest step; a double click then goes up. Off: it comes on as it was.", "By day it always comes on as it was.",
    "Start at the lowest step at night",
    "Remembers each light’s step and direction itself — no helpers. Shared by every switch that controls the light, and kept through a restart.",
    "A light turned off here counts as turned off by hand, so a motion light leaves it off until the room is empty.",
    "next brightness step", "+ step",
    # house Settings
    'Time of day <span class="est">— every automation uses these unless it has its own</span>', "Day starts",
    "Evening starts", "Night starts", 'Dimmable lights <span class="est">— how bright a light comes on, and how a double click dims it</span>', "When someone is seen",
    "Turn on after they’ve been seen for", "Turn off when nobody is seen for", "A light turned off by hand",
    "Leave it off until the room is empty",
    "Turned off while someone is there, it stays off until nobody is seen for the time below. Roomwise turning a light off never counts.",
    "Empty for", "A sensor that stops talking", "Treat it as nobody there",
    "A sensor that says “someone is here” but sends nothing at all for this long is stuck: its lights go off and it shows under Problems.",
    "Silent for", "Turned on by an automation", "Turned on by its wall switch", "Double click on a wall switch",
    "2 to 6 steps. A switch or a light can have its own.",
    "Roomwise remembers each light’s step and direction itself — no helpers needed.",
]


def test_settings_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_36 + COPY_36:
        assert d in js, d


def test_settings_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/automation/save"', 'type: "roomwise/lights/save"', 'type: "roomwise/house/save"',
                 'type: "roomwise/switch/listen"', 'type: "roomwise/switch/buttons"', "day_line", 'class="swgrid"',
                 'class="tl-bar"', 'class="replaces"', "house_from"):
        assert here in js, here


def test_the_dropped_fan_test_is_not_named():   # spec: Fan test is dropped, nothing replaces it
    assert "Fan test" not in PAGE.read_text()


# --- Task 37: the Steps editor --------------------------------------------------------------------

DECLS_37 = [
    ".rws{border:1px solid var(--line);background:var(--surface)}",
    ".rwr{display:grid;grid-template-columns:24px 66px minmax(0,1fr) auto;align-items:start;gap:10px 12px;padding:12px 16px}",
    ".rws > * + *{border-top:1px solid var(--line)}",
    ".rwr.ind{padding-left:52px;background:linear-gradient(90deg,transparent 30px,var(--line) 30px,var(--line) 31px,transparent 31px)}",
    ".grip{color:var(--disabled);font:700 14px/30px Barlow;text-align:center;cursor:grab;user-select:none}",
    ".kw{height:30px;display:flex;align-items:center;justify-content:center;border-radius:2px;font:700 11px/1 Barlow;letter-spacing:.12em}",
    ".kw.when{background:var(--raised);color:var(--c-when);box-shadow:inset 3px 0 0 var(--c-when)}",
    ".kw.if{background:var(--raised);color:var(--muted)}", ".kw.then{background:var(--wash);color:var(--accent-ink)}",
    ".kw.blk{background:var(--raised);color:var(--c-blk);box-shadow:inset 3px 0 0 var(--c-blk)}",
    ".kw.br{background:transparent;border:1px solid var(--line);color:var(--ink);letter-spacing:.02em;font-size:12px}",
    ".say{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font:400 14px/30px Barlow;min-width:0}",
    ".say .w{color:var(--muted)}", ".say b{font-weight:600}",
    ".blkset{grid-column:3 / 5;padding:8px 12px;background:var(--canvas);border:1px solid var(--line);font:400 13px/1.5 Barlow;color:var(--muted)}",
    ".ibs{display:flex;gap:2px}",
    ".ib{width:30px;height:30px;padding:0;border:1px solid transparent;border-radius:2px;background:transparent;color:var(--muted);font:600 14px/1 Barlow;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}",
    ".rwadd{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px 16px}",
    ".addmenu{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line)}",
    ".addmenu button{display:flex;flex-direction:column;gap:3px;align-items:flex-start;padding:10px 16px;border:0;background:var(--canvas);color:var(--ink);text-align:left;font:600 14px/1.3 Barlow;cursor:pointer}",
    ".addmenu button small{font:400 12px/1.4 Barlow;color:var(--muted)}",
    " .rwr .grip{display:none}", " .rwr .say{grid-column:1 / -1;grid-row:2}", " .rwr .ibs{grid-column:3;grid-row:1}",
    " .rwr.ind{padding-left:24px;background:var(--canvas)}", " .blkset{grid-column:1 / -1}", " .addmenu{grid-template-columns:minmax(0,1fr)}",
]
# The add menu's eight drawn items, word for word (the page splits "KW · rest" only to escape each half).
COPY_37 = [
    'Steps <span class="est">— when this happens, if that holds, then do this</span>', "+ Add a step", "drag ⋮⋮ to reorder",
    '"WHEN · something happens", "a sensor, a button, a light or fan, a time, Home Assistant starting"',
    '"IF · only while", "a period, a sensor clear or busy, a light on, a value above or below"',
    '"THEN · do", "lights, fans, switches, open or close curtains gently, a notification, any Home Assistant action"',
    '"BLOCK · Direction", "two sensors: which saw someone first, and how soon"',
    '"BLOCK · Humidity baseline", "remembers humidity before a rise; done when it’s back near it"',
    '"BLOCK · Clear the air", "a countdown that starts when a light goes off, or something else happens"',
    '"BLOCK · Presence light", "by period, off when nobody is seen, the turned-off-by-hand rule"',
    '"BLOCK · more", "stuck sensor, button clicks, brightness steps, appliance finished, recovery"',
    'role="menu" aria-label="Add a step"', 'role="menuitem"', 'aria-label="${label}"', '"Move up", "↑"', '"Move down", "↓"',
    '"Remove", "✕"', '<span class="grip" aria-hidden="true"',
    # 0.2 Task 23: the banner says what a chip offers now ("Staircase · Steps · make it a setting")
    '<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow">Made from the <b>${esc(name)}</b> recipe.',
]


def test_steps_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_37 + COPY_37:
        assert d in js, d


def test_steps_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/automation/save", automation_id: id, rows: this._draft.rows',
                 'type: "roomwise/automation/create", rows: d.rows, area_id: d.area_id, name: d.name',
                 'type: "roomwise/steps/view", rows', "d.steps", "d.rows", "st.kw_cls", "st.note", "st.ind", "st.ids",
                 "st.at", "p.edit", "this._rowErrors", 'draggable="true"', '"dragstart"', '"drop"', "_dropOverrideOf"):
        assert here in js, here


# --- Task 38: Activity ----------------------------------------------------------------------------

DECLS_38 = [
    ".alog{width:100%;border:0;background:transparent;color:var(--ink);text-align:left;cursor:pointer;font:400 14px/1.5 Barlow}",
    ".alog:hover{background:var(--raised)}", ".alog.sel{background:var(--wash)}",
    ".whyb{background:var(--canvas);border-top:1px solid var(--line)}",
    ".why-s{padding:14px 20px 4px 76px;font:400 15px/1.55 Barlow}",
    ".chain{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;padding:10px 20px 14px 76px}",
    ".cn{display:flex;flex-direction:column;gap:2px;padding:8px 12px;border:1px solid var(--line);border-radius:2px;background:var(--surface);min-width:0;font:400 13px/1.35 Barlow}",
    ".cn b{font:600 14px/1.3 Barlow}.cn small{color:var(--muted)}", ".cn.sensor{box-shadow:inset 3px 0 0 var(--c-occ)}",
    ".cn.blk{border-style:dashed;border-color:var(--c-blk);background:transparent}.cn.blk b{color:var(--c-blk)}",
    ".cn.light{background:var(--wash);border-color:transparent}.cn.light b{color:var(--accent-ink)}",
    ".cn.cond{box-shadow:inset 3px 0 0 var(--muted)}", ".cn.no{opacity:.6}",
    ".carr{display:flex;align-items:center;color:var(--disabled)}",
    ".logday{padding:10px 20px;background:var(--canvas);font:600 12px/1.4 Barlow;color:var(--muted)}",
    ".logfoot{display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:10px 20px}",
    " .why-s,.chain{padding-left:16px;padding-right:16px}",
]
COPY_38 = [
    '<div class="sl sl-ctl">Activity <span class="est">— what happened · tap a line for why</span>',
    '"What mattered"', '"Everything"', 'role="group" aria-label="Which entries"',
    '<span class="time">${esc(e.t)}</span><span class="grow"><span style="display:block">${esc(e.what)}</span><span class="sub" style="display:block">${esc(e.why)}</span></span><span class="small src">${esc(e.src)}</span>',
    'class="chain" aria-label="What led to it"', '<span class="carr" aria-hidden="true">→</span>',
]


def test_activity_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_38 + COPY_38:
        assert d in js, d


def test_activity_talks_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/activity", everything', "res.days", "res.foot", "e.sentence", "e.chain", "n.cls",
                 'aria-expanded="${open}"', 'class="logday"', 'class="logfoot"', "IntersectionObserver"):
        assert here in js, here


# --- Final review fixes -------------------------------------------------------------------------

def test_settings_and_steps_draft_from_a_fresh_read():   # I1: never from a cached detail
    js = PAGE.read_text()
    assert 'if (r.aid != null && (r.part === "Settings" || r.part === "Steps")) delete this._details[r.aid];' in js


def test_steps_rows_change_kind_and_presence_lights():   # I2
    js = PAGE.read_text()
    for here in ('["state", "Something turns on or off"], ["time", "A time of day"], ["ha_start", "Home Assistant starts"]',
                 '["period", "A time of day"], ["state", "Something is on or off"], ["numeric", "A value is above or below"]',
                 '["light_on", "Lights on"], ["light_off", "Lights off"], ["turn_on", "Turn on"], ["turn_off", "Turn off"]',
                 '["toggle", "Toggle"], ["notify", "Tell someone"], ["gentle_open", "Open curtains gently"], ["gentle_close", "Close curtains gently"]',
                 'this._kindEditor(e.id, path, done)', 'e.kind === "period_lights"', "this._periodLights(path)",
                 'aria-label="${esc(st.kw)}: what kind of step"', "button.kw{width:100%;padding:0;border:0;cursor:pointer}",
                 '["BLOCK · Button clicks", "a wall switch’s clicks: the Wall switch recipe sets them", "wall_switch"]',
                 'if (kind === "wall_switch") { this._go("#new/wall_switch"); return; }',
                 '/triggers/0/at" data-text', '`${path}/action/params/message`'):
        assert here in js, here


def test_settings_delete():   # I3
    js = PAGE.read_text()
    for here in ('type: "roomwise/automation/delete", automation_id: d.id, import_again: again',
                 "this._deleteSection(d)", ">Delete automation</button>",
                 "<b>Delete ${esc(d.name)}?</b> It is switched off first; the old automation stays as it is.",
                 ">Switch off, turn the old one on</button>", ">Delete, import the old one again</button>",
                 "const again = d.old && d.can_import ?",
                 'class="confirm-row" role="alertdialog" aria-label="Delete"', 'this._go("#automations")'):
        assert here in js, here


def test_settings_name_room_and_own_steps():   # I4
    js = PAGE.read_text()
    for here in ("this._nameSection({ room: true })", "(d.recipe_id && this._recipeForm(d.recipe_id, { detail: d })) || own()",
                 "area_id: d.area_id ?? null, form", "{ area_id: d.area_id ?? null }", 'if (key === "name" || key === "area_id") return key;',
                 '<div>Where</div><div class="flt" role="group" aria-label="Area"'):
        assert here in js, here


def test_subscription_ending_is_followed():   # I5
    js = PAGE.read_text()
    for here in ("if (data && data.closed) { this._reconnect(UNLOADED, 5000); return; }",
                 'this._hass.connection.addEventListener?.("ready", this._onReady)',
                 'removeEventListener?.("ready", this._onReady)', "if (ev && ev.closed) { this._stopListen(); return; }"):
        assert here in js, here


def test_fan_humidity_needs_a_sensor_and_off_shows_its_values():   # I6
    js = PAGE.read_text()
    for here in ("const humOn = !!f.humidity && !!(Number(f.auto_rise_by) || Number(f.auto_level));",
                 'if (!f.humidity) { this._openPick("form/humidity", "humidity", false); return; }',
                 "const v = raw == null || (zeroOff && Number(raw) === 0) ? fallback : raw;",
                 "fallback: was.level, zeroOff: !humOn"):
        assert here in js, here
    fixture = (ROOT / "tools/preview/make_fixture.py").read_text()
    assert '"auto_rise_by": 0' not in fixture


def test_final_minors():
    js = PAGE.read_text()
    for here in ('<small>${esc(l.dir)}',                                         # M10
                 'inputmode="numeric" pattern="([01]\\\\d|2[0-3]):[0-5]\\\\d" placeholder="23:00"',  # M2
                 "Made, switched off; its own settings weren’t saved: ${why}",  # M3
                 "for (const entity of Object.keys(was)) if (!(entity in now)) delete lights[entity];",  # M4
                 '''e.target?.matches?.('[role="button"][data-act]')''',      # M6
                 '"house/silent_min", "min"'):
        assert here in js, here
    assert js.count('type="time"') == 1 and js.index('type="time"') > js.index("  _timeInput(key, i, k, value, label) {")  # 0.3.1: only the tariff zone's fallback picker
    assert "hint: `Only one end saw someone: off after" not in js   # M8


# --- 0.2 Task 2: the list row -----------------------------------------------------------------

LIST_ROW_DECLS = [
    ".xbtn{flex:none;width:44px;height:44px;display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:2px;background:var(--surface);color:var(--ink);font:600 16px/1 Barlow;cursor:pointer}",
    ".xbtn:hover{background:var(--raised)}",
    ".xbtn[aria-expanded=true]{background:var(--wash);border-color:transparent;color:var(--accent-ink)}",
    ".xbtn:focus-visible{outline:2px solid var(--accent);outline-offset:1px}",
    ".arow2.v2{grid-template-columns:minmax(0,1fr) minmax(0,210px) auto 44px}",
    ".amain .l1 b.nmlink{text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}",
    "@container page (max-width:640px){\n .arow2.v2{grid-template-columns:minmax(0,1fr) auto 44px}\n .arow2.v2 .ast{display:none}\n}",
]


def test_list_row_as_drawn():
    js = PAGE.read_text()
    for d in (".xbtn{flex:none;width:44px;height:44px;", ".arow2.v2{grid-template-columns:minmax(0,1fr) minmax(0,210px) auto 44px}"):
        assert d in js
    assert ">Open</button>" not in js and 'aria-label="Show more of ' in js
    for d in LIST_ROW_DECLS:
        assert d in own_css(js), d
    for here in ('class="arow2 v2', 'class="xbtn" aria-expanded="${open}"', 'aria-label="Show less of ${esc(c.name)}"',
                 'b class="nmlink"', 'class="amain" data-act="go"', 'part: "Settings" }))}">Settings</button>',
                 'class="btn sm primary"'):
        assert here in js, here


# --- 0.2 Task 20: Import from Home Assistant, New automation, Recipes ---------------------------

DECLS_20 = [
    ".imp{display:grid;grid-template-columns:24px minmax(0,1.4fr) minmax(0,1fr) auto;align-items:center;gap:6px 14px;padding:12px 20px}",
    ".imp input{width:18px;height:18px;margin:0;accent-color:var(--accent)}",
    ".imp .nm{font:600 14px/1.3 Barlow}.imp .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}",
    ".imp.dim2 .nm{color:var(--muted)}",
    ".tagr{justify-self:start;padding:4px 8px;border-radius:2px;font:500 12px/1 Barlow;background:var(--ok-wash);color:var(--ok);white-space:nowrap}",
    ".tagr.no{background:var(--raised);color:var(--muted)}.tagr.done{background:var(--wash);color:var(--accent-ink)}",
    " .imp{grid-template-columns:24px minmax(0,1fr)}", " .imp .tagr,.imp .btn{grid-column:2}",
    ".lib{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 16px;padding:14px 20px}",
    ".lib b{font:600 15px/1.3 Barlow}", ".lib .say{grid-column:1}",
    ".lib .acts{grid-row:1 / 3;grid-column:2;display:flex;gap:8px;align-items:center}",
    ".upd{flex:none;padding:3px 8px;border-radius:999px;background:var(--ok-wash);color:var(--ok);font:600 11px/1 Barlow;letter-spacing:.06em}",
    " .lib{grid-template-columns:minmax(0,1fr)}", " .lib .acts{grid-row:auto;grid-column:1}",
    ".nb{flex:none;padding:3px 8px;border-radius:999px;background:var(--wash);color:var(--accent-ink);font:600 11px/1 Barlow;letter-spacing:.08em;text-transform:uppercase}",
    ".rcard{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:6px 16px;padding:14px 20px}",
    ".rcard b{font:600 15px/1.3 Barlow}", ".rcard .say{grid-column:1 / 2}",
    ".rcard .acts{grid-row:1 / 3;grid-column:2;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}",
    " .rcard{grid-template-columns:minmax(0,1fr)}", " .rcard .acts{grid-row:auto;grid-column:1;justify-content:flex-start}",
    ".legendline{display:flex;flex-wrap:wrap;gap:8px 20px;padding:12px 16px;font:400 12px/1.4 Barlow;color:var(--muted)}",
]
COPY_20 = [
    'Import from Home Assistant <span class="est">— any time, the ones you pick; each comes in switched off</span>',
    "becomes ", "already in Roomwise", "can’t be read", "Preview", "Import ",
    "They arrive switched off; the old ones keep running until you switch each one on.", "Not imported yet",
    'My recipes <span class="est">— every recipe your automations use; all of them can be changed</span>',
    'Library <span class="est">— recipes that come with Roomwise; later, shared ones too</span>',
    "Update available", "+ New recipe", "from scratch, or from an automation’s own steps",
    "Recipes your automations used at the update to 0.2 were added to My recipes by themselves. “Update available”: the Library’s version improved; you see what changed and decide.",
]


def test_import_and_recipes_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_20:
        assert d in own_css(js), d
    for c in COPY_20:
        assert c in js, c


def test_import_and_recipes_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/import/list", show', 'type: "roomwise/import/run", ids',
                 'type: "roomwise/recipe/add", recipe_id', 'type: "roomwise/recipe/new", name',
                 'type: "roomwise/recipe/update", recipe_id', '"#import"', '"#recipes"', "#r/", "From Home Assistant",
                 "From the Library", 'class="imp', 'class="lib"', 'class="tagr', "Take it", "Keep mine"):
        assert here in js, here


# --- 0.2 Task 21: the recipe screen — Settings, Steps, Words, File ------------------------------

DECLS_21 = [
    ".ihead{display:grid;grid-template-columns:24px minmax(0,1.3fr) minmax(0,1fr) minmax(0,.8fr) auto;gap:12px;padding:8px 16px;font:600 11px/1 Barlow;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}",
    ".ihead span:last-child{width:58px}",
    ".irow{display:grid;grid-template-columns:24px minmax(0,1.3fr) minmax(0,1fr) minmax(0,.8fr) auto;align-items:center;gap:12px;padding:12px 16px}",
    ".irow.new{box-shadow:inset 3px 0 0 var(--accent);background:linear-gradient(90deg,var(--wash),transparent 60%)}",
    ".irow .nm{font:600 14px/1.3 Barlow;min-width:0}",
    ".irow .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}",
    ".tt{justify-self:start;padding:4px 8px;border:1px solid var(--line);border-radius:2px;font:500 12px/1 'Roboto Mono',monospace;color:var(--muted);white-space:nowrap}",
    ".dv{font:500 13px/1.3 'Roboto Mono',monospace;color:var(--ink)}",
    ".tpl{padding:14px 16px;font:400 14px/1.9 'Roboto Mono',monospace;color:var(--ink);background:var(--canvas);border:1px solid var(--line);margin:16px;white-space:normal;overflow-wrap:anywhere}",
    ".tpl .v{color:var(--accent-ink)}", ".tpl .o{color:var(--c-blk)}",
    ".code{margin:0;padding:16px 20px;background:var(--canvas);font:400 13px/1.6 'Roboto Mono',monospace;color:var(--ink);overflow-x:auto;white-space:pre}",
    ".code .k{color:var(--c-when)}.code .s{color:var(--accent-ink)}.code .c{color:var(--muted)}.code .n{color:var(--c-fan)}",
    ".code .cl{display:block;min-height:1.6em}",
    ".pop{position:absolute;top:calc(100% + 8px);left:0;z-index:20;width:min(440px,calc(100vw - 48px));background:var(--raised);border:1px solid var(--line);border-radius:2px;box-shadow:0 12px 32px rgba(0,0,0,.4);font:400 14px/1.4 Barlow;color:var(--ink);white-space:normal}",
    ".pop > * + *{border-top:1px solid var(--line)}", ".pop .ph{padding:12px 16px;font:600 14px/1.3 Barlow}",
    ".pop .po{display:flex;align-items:center;gap:10px;width:100%;min-height:40px;padding:8px 16px;border:0;background:none;color:var(--ink);font:500 14px/1.3 Barlow;text-align:left;cursor:pointer}",
    ".pop .po.on{background:var(--wash);box-shadow:inset 3px 0 0 var(--accent)}",
    ".pop .pf{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;padding:14px 16px}",
    ".pop .pa{display:flex;flex-direction:column;gap:8px;padding:12px 16px}",
    ".chk{display:flex;align-items:flex-start;gap:10px;font:600 14px/1.35 Barlow;cursor:pointer}",
    ".chk input{width:18px;height:18px;margin:1px 0 0;accent-color:var(--accent);flex:none}",
    ".chk small{display:block;font:400 12px/1.4 Barlow;color:var(--muted)}",
    ".anchor{position:relative;display:inline-flex}", ".chip.sel{outline:2px solid var(--accent);outline-offset:1px}",
    " .irow,.ihead{grid-template-columns:20px minmax(0,1fr) auto}",
    " .irow .tt,.irow .dv,.ihead span:nth-child(3),.ihead span:nth-child(4){display:none}",
    " .pop .pf{grid-template-columns:minmax(0,1fr)}",
]
COPY_21 = [
    "Your <b>${esc(m.name)}</b> recipe, added from the Library",
    "Used by ${n} automation${n === 1 ? \"\" : \"s\"} · ${esc(rc.used_by.join(\", \"))}. When the Library’s ${esc(m.name)} improves, you’ll see what changed and decide whether to take it.",
    "All recipes", "+ Add a setting", "or click a chip on Steps and choose “Make it a setting”", "+ Add a section",
    "Preview the form",
    "The recipe’s steps. Dashed chips are blanks, filled from each automation’s settings. A plain chip is the same for every automation.",
    'Steps <span class="est">— the same editor as an automation’s</span>',
    'What it does <span class="est">— the sentence on Now and in the list</span>',
    "a setting, shown as its chip", "only when the settings inside are filled", "Type { to pick a setting",
    'Activity and Trips <span class="est">— one line per outcome</span>',
    "Leave a sentence empty and Roomwise writes a plain one from the steps, so a quick recipe still reads well.",
    'The recipe as a file <span class="est">— the same recipe as the other tabs; edit either</span>',
    ">Copy</button>", ">Download</button>",
    "Edit the file in any editor; Roomwise reads it again when it changes and shows a Problem if a line doesn’t fit.",
]


def test_recipe_screen_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_21:
        assert d in own_css(js), d
    for c in COPY_21:
        assert c in js, c


def test_recipe_screen_talks_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/recipe/get", recipe_id', 'type: "roomwise/recipe/dump", recipe_id',
                 'type: "roomwise/recipe/save", recipe_id: rid, text, confirm', '["Settings", "Steps", "Words", "File"]',
                 'class="ihead"', 'class="irow', 'class="nb"', 'class="tpl"', 'class="legendline"', 'class="code"',
                 "/config/", 'op: "set"', 'op: "move"', 'op: "remove"', 'op: "add"', "chip ph", "navigator.clipboard"):
        assert here in js, here


# --- 0.2 Task 22: the YAML editor on the File tab ---------------------------------------------

DECLS_22 = [
    ".ed{display:grid;grid-template-columns:44px minmax(0,1fr);background:var(--canvas);font:400 13px/1.7 'Roboto Mono',monospace;overflow-x:auto}",
    ".ed .gut{padding:12px 0;text-align:right;color:var(--disabled);border-right:1px solid var(--line);user-select:none}",
    ".ed .gut span{display:block;padding-right:10px}",
    ".ed .gut span.e{color:var(--danger);font-weight:500}",
    ".ed .src{padding:12px 16px;white-space:pre;color:var(--ink);position:relative}",
    ".ed .src span.cl{display:block}",
    ".ed .k{color:var(--c-when)}.ed .s{color:var(--accent-ink)}.ed .n{color:var(--c-fan)}.ed .c{color:var(--muted)}",
    ".ed .bad{text-decoration:underline wavy var(--danger);text-underline-offset:3px}",
    ".ac{position:absolute;left:236px;top:calc(12px + 1.7em * 8);z-index:5;min-width:280px;background:var(--raised);border:1px solid var(--line);box-shadow:0 8px 24px rgba(0,0,0,.35);font:400 13px/1 Barlow}",
    ".ac div{display:flex;justify-content:space-between;gap:16px;padding:8px 12px;color:var(--ink);white-space:nowrap}",
    ".ac div.on{background:var(--wash);box-shadow:inset 3px 0 0 var(--accent)}",
    ".ac small{color:var(--muted);font:400 12px/1 'Roboto Mono',monospace}",
    ".errl{display:flex;gap:10px;align-items:baseline;padding:10px 20px;background:var(--danger-wash);font:400 13px/1.45 Barlow}",
    ".errl b{color:var(--danger);font:600 12px/1 'Roboto Mono',monospace;white-space:nowrap}",
]
COPY_22 = [
    "<span class=\"est\">— checked as you type; Save stays off while anything is wrong</span>",
    "Completion offers what fits where the cursor is: setting kinds after <span class=\"mono\">type:</span>, your inputs after <span class=\"mono\">$</span>, step and block names, and entity ids from Home Assistant.",
    "The page uses Home Assistant’s own code editor, so it looks and behaves like its YAML editor.",
    "Did you mean <b style=\"font-family:Barlow\">",
]


def test_editor_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_22:
        assert d in own_css(js), d
    for c in COPY_22:
        assert c in js, c


def test_editor_checks_as_you_type_and_completes():
    js = PAGE.read_text()
    for here in ('type: "roomwise/recipe/check", recipe_id', 'type: "roomwise/recipe/complete", text',
                 'customElements.get("ha-code-editor")', "window.loadCardHelpers?.()", 'mode="yaml"', "autocomplete-entities",
                 'class="ed"', 'class="gut"', 'class="errl"', 'class="ac" role="listbox"', 'role="option"',
                 "CHECK_AFTER_MS = 300", "ArrowDown", "ArrowUp", "Escape", "value-changed"):
        assert here in js, here


# --- 0.2 Task 23: Settings from the recipe, Make it a setting, Made for Home Assistant, Washing machine

DECLS_23 = [
    ".kw.mk{background:var(--raised);color:var(--c-fan);box-shadow:inset 3px 0 0 var(--c-fan)}",
    ".ent{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.2fr) minmax(0,1fr) auto;align-items:center;gap:8px 16px;padding:12px 20px}",
    ".ent .nm{font:600 14px/1.3 Barlow;min-width:0}",
    ".ent .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}",
    ".ent .st{font:500 14px/1.3 Barlow;text-align:right}",
    ".ent .st small{display:block;font:400 12px/1.4 Barlow;color:var(--muted)}",
    ".ent.head{padding:8px 20px;font:600 11px/1 Barlow;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}",
    ".idbox{display:flex;align-items:center;gap:0;border:1px solid var(--line);border-radius:2px;background:var(--canvas);height:36px;min-width:0}",
    ".idbox span{padding:0 0 0 10px;font:400 13px/1 'Roboto Mono',monospace;color:var(--muted);white-space:nowrap}",
    ".idbox input{flex:1;min-width:0;height:34px;border:0;background:transparent;color:var(--ink);font:400 13px/1 'Roboto Mono',monospace;padding:0 10px 0 0}",
    ".pw{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line)}",
    ".pw > div{background:var(--surface);padding:12px 20px;display:flex;flex-direction:column;gap:4px}",
    ".pw .k{font:400 12px/1.3 Barlow;color:var(--muted)}", ".pw .v{font:600 18px/1.2 Barlow}",
    ".cyc{display:flex;align-items:center;gap:0;padding:4px 20px 16px}",
    ".cyc span{flex:1;text-align:center;padding:8px 4px;font:600 12px/1 Barlow;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);border:1px solid var(--line);background:var(--canvas)}",
    ".cyc span + span{border-left:0}",
    ".cyc span.on{background:var(--c-fan);border-color:var(--c-fan);color:var(--on-accent)}",
    ".pwc{padding:4px 20px 16px}", ".pwc svg{display:block;width:100%;height:90px}",
    ".pwx{display:flex;justify-content:space-between;font:400 12px/1 Barlow;color:var(--muted);padding:6px 0 0}",
    " .ent{grid-template-columns:minmax(0,1fr) auto}",
    " .ent .mono,.ent.head span:nth-child(2),.ent.head span:nth-child(3){display:none}",
    " .pw{grid-template-columns:minmax(0,1fr)}",
]
COPY_23 = [
    "Pick another sensor", "Count it only within a distance", "Only once it has seen someone for a while", "Only within",
    "Distance from", "Make it a setting of the recipe", "Every automation made from it gets this field in Settings",
    ">Label<", ">Section<", ">Help line<", "Add to the ${esc(name)} recipe", "Only this automation · it becomes your own copy",
    "${esc(name)} came from the Library, so this first makes it yours to change and keeps this automation linked. Library updates never overwrite yours.",
    "Made from the <b>${esc(name)}</b> recipe. Click any chip to change it here, or to make it a setting of the recipe.",
    "Every chip offers the same two choices: change it here only (your own copy, as today), or make it a setting of the recipe so the form shows it.",
    "Made from your <b>${esc(rf.name)}</b> recipe · ", ">edit the recipe</button>", " · a change there updates every automation made from it.",
    "Made for Home Assistant", "— lives as long as this automation", "Open in Home Assistant",
    "other automations and dashboards can use it", "Entity id", "Kept from the Appliance Cycle entry, so its history carries on.",
    "Deleting this automation removes its sensors from Home Assistant; you’re asked first and shown where they’re used.",
    "blocks that can make something list it under “MAKES”",   # Energy so far, … : the block's words (view)
    "[\"idle\", \"Idle\"], [\"running\", \"Running\"], [\"finished\", \"Finished\"]", 'class="nb">New</span>',
]


def test_automation_screens_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_23:
        assert d in own_css(js), d
    for c in COPY_23:
        assert c in js, c


def test_automation_screens_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/automation/make_setting", automation_id', 'this._mkSave(d, f, "recipe")', 'this._mkSave(d, f, "own")',
                 'type: "roomwise/helper/rename", automation_id', "object_id", 'type: "config/entity_registry/update"',
                 '"hass-more-info"', "d.sections", "info.new_inputs", "d.recipe_from", "d.chip_inputs", "info.also", "d.cycle",
                 "d.switch_on", 'class="cyc"', 'class="pwc" role="img"', 'class="pw"', 'class="ent"', 'class="idbox"',
                 "_placePops", "confirm: true"):
        assert here in js, here
    # the cycle sensor's `optional: $power` is not an on/off: no toggle is drawn for a helper itself
    assert "h.optional ? this._tog" not in js


# --- 0.2 Task 24: Settings › Electricity tariff, Made by Roomwise, No longer used, Roomwise, Health

DECLS_24 = [
    ".zones{display:flex;flex-direction:column}",
    ".zone{display:grid;grid-template-columns:14px minmax(0,1fr) minmax(0,1.6fr) minmax(0,1fr) auto;align-items:center;gap:10px 16px;padding:12px 20px}",
    ".zone + .zone{border-top:1px solid var(--line)}",
    ".zone .sw{width:12px;height:12px}",
    ".zone .zn{font:600 14px/1.3 Barlow}",
    ".zone .zt{font:400 13px/1.4 Barlow;color:var(--muted)}",
    ".zone .zp{font:500 14px/1.3 'Roboto Mono',monospace;text-align:right}",
    ".zbar{position:relative;height:28px;margin:4px 20px 0;border:1px solid var(--line);background:var(--canvas)}",
    ".zbar > div{position:absolute;top:0;bottom:0}",
    ".zax{display:flex;justify-content:space-between;padding:6px 20px 14px;font:400 12px/1 Barlow;color:var(--muted)}",
    ".clean{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) auto;align-items:center;gap:6px 16px;padding:12px 20px}",
    ".clean .nm{font:600 14px/1.3 Barlow}",
    ".clean .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}",
    " .zone{grid-template-columns:14px minmax(0,1fr) auto}",
    " .zone .zt,.zone .zp{grid-column:2 / -1;text-align:left}",
    " .clean{grid-template-columns:minmax(0,1fr) auto}",
    " .clean .mono{display:none}",
]
COPY_24 = [
    "Electricity tariff <span class=\"est\">— a house setting, like Time of day</span>",
    "<span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span>",
    "+ Add a zone", "e.g. a peak zone 08:00–11:00 and 20:00–22:00 · weekdays and weekends can differ · a price can come from a sensor",
    "Utility meters <span class=\"est\">— switched to the current zone by Roomwise</span>", "Meters that follow the zone", "+ meter",
    "Their tariff names must match the zones: ", ". Appliance automations can make these meters themselves instead.",
    "the current zone’s name", "for the Energy dashboard · takes over your sensor, history kept",
    "kept while there are exactly two zones, for anything still using it",
    "Replaces the Tariff automation, the night-tariff time sensor, the price template and the two price inputs. Roomwise lists them under “No longer used” once nothing reads them.",
    "Made by Roomwise <span class=\"est\">— entities your automations keep in Home Assistant</span>",
    "<div class=\"ent head\"><span>Name</span><span>Entity id</span><span style=\"text-align:right\">Now</span><span style=\"width:60px\"></span></div>",
    "No longer used <span class=\"est\">— helpers you made by hand that nothing reads any more</span>",
    "Each delete asks first. A helper still used anywhere in Home Assistant is never listed.",
    "Each automation’s entities sit under one device named after it, in its area. Renaming an automation leaves entity ids alone.",
    "? Nothing in Home Assistant reads it.",
    "Roomwise <span class=\"est\">— how the engine behaves for every automation</span>", "Pause all automations",
    "For maintenance, guests, or when something looks wrong. Lights and fans stay as they are; nothing new happens until you switch it back. Your old automations are not turned on.",
    "After a restart, catch up on what was missed",
    "A light due off 10 min ago goes off now; one due 3 h ago is left as it is and shows in Activity.",
    "A sensor counts as gone after", "Until then its last reading still counts.", "Keep Activity for",
    "Notices go to, unless an automation says otherwise",
    "Health <span class=\"est\">— one sensor for the panel or your phone</span>", "Roomwise problems",
    "on while anything is on the Problems list · attributes: how many, which automations, since when",
    "binary_sensor.roomwise_problems", "no problems",
    "It turns on for: an automation that can’t run as set up, a sensor gone silent, an old automation turned on again by hand, Zigbee2MQTT not heard, a step that failed (a light that didn’t answer).",
]


def test_house_settings_declarations_and_copy():
    js = PAGE.read_text()
    for d in DECLS_24:
        assert d in own_css(js), d
    for c in COPY_24:
        assert c in js, c


def test_house_settings_talk_to_the_websocket():
    js = PAGE.read_text()
    for here in ('type: "roomwise/tariff/get"', 'type: "roomwise/tariff/save", tariff', 'type: "roomwise/tariff/enable", turn_old_off',
                 'type: "roomwise/tariff/disable", turn_old_on', 'type: "roomwise/made"', 'type: "roomwise/unused"',
                 'type: "roomwise/engine/get"', 'type: "roomwise/engine/save", engine', 'callApi("DELETE", `config/config_entries/entry/',
                 "`${domain}_id`", 'class="zbar" role="img"', 'class="zones"', 'class="clean"', 
                 "settings\\/(tariff|made|roomwise)", 'data-anchor="tariff"', 'data-anchor="made"', 'data-anchor="roomwise"',
                 "scrollIntoView", 'err.code === "old_on"'):
        assert here in js, here


# --- 0.3: no new visual language --------------------------------------------------------------

_sel_spec = importlib.util.spec_from_file_location("page_selectors", ROOT / "tools/page_selectors.py")
page_selectors = importlib.util.module_from_spec(_sel_spec)
_sel_spec.loader.exec_module(page_selectors)
selectors = page_selectors.selectors
RECORDED_0_2_2 = set((ROOT / "tests/golden/page_selectors_0_2_2.txt").read_text().splitlines())


def test_selectors_reads_rules_inside_container_and_skips_font_face():
    js = ("const FONT_FACES = `\n@font-face { font-family:X; src:url(x) }`;\n"
          "const A_STYLES = `\n/* .gone{} */.a, .b  .c{x:1}\n@container page (max-width:760px){.d{y:2}"
          ".form[style*=\"repeat(3\"],.e:is(.f,.g){z:3}}\n${OTHER}.h{}\n`;\n")
    assert selectors(js) == {".a", ".b .c", ".d", '.form[style*="repeat(3"]', ".e:is(.f,.g)", ".h"}


def test_no_new_selectors():
    assert selectors(PAGE.read_text()) - RECORDED_0_2_2 == set()


# --- 0.3 Task 14: the Blocks screen -----------------------------------------------------------

COPY_BLOCKS = [
    "Blocks", "My blocks", "— blocks your recipes use as steps; all of them can be changed", "Library",
    "— blocks that come with Roomwise", "Blocks are pieces of recipes. A recipe uses one as a step.", "+ New block",
    "built from steps, or as states", "Made of", "Steps", "States", "Add to My blocks", "Added", "Remove ‘",
    "’ from My blocks? Its file is deleted. A Library block can be added again.", "— change those first.",
    "Update available", "Edit",
]


def test_blocks_screen_copy_and_routes():
    js = PAGE.read_text()
    for c in COPY_BLOCKS:
        assert c in js, c
    for here in ('Blocks: "#blocks"', 'type: "roomwise/blocks"', 'type: "roomwise/block/add", block_id',
                 'type: "roomwise/block/new", name', 'type: "roomwise/block/remove", block_id', 'type: "roomwise/block/get", block_id',
                 'type: "roomwise/block/update", block_id', "_blocksScreen()", "_newBlockForm()", '${block ? "Blocks" : "Recipes"}</button><span class="sep">/</span>',
                 "#b/"):
        assert here in js, here


def test_blocks_screen_reuses_the_recipes_markup():
    js = PAGE.read_text()
    body = js[js.index("  _blocksScreen() {"):js.index("  _newBlockForm() {")]
    for here in ('class="lib"', 'class="acts"', 'class="rwadd"', 'class="quiet-line"', 'class="replaces"', "kw br"):
        assert here in body, here
    assert "_removeRow(" in js


# --- 0.3 Task 15: the block screen --------------------------------------------------------------

COPY_BLOCK = [
    "Your <b>", "</b> block, added from the Library", "</b> block", "All blocks", "Used by ", "When the Library’s ",
    " improves, you’ll see what changed and decide whether to take it.", "Gives", "— the outcomes a recipe can branch on",
    "+ Add an outcome", "Remembers", "— kept through restarts", "Starts as", "+ Add", "start", "after", "goes to", "gives",
    "+ Add a state", "Edit in the file", "The block as a file", "— the same block as the other tabs; edit either",
    "Edit the file in any editor; Roomwise reads it again when it changes and shows a Problem if a line doesn’t fit.",
    "Blocks",
]


def test_block_screen_copy():
    js = PAGE.read_text()
    for c in COPY_BLOCK:
        assert c in js, c


def test_block_screen_talks_to_the_websocket_and_shares_the_recipe_code():
    js = PAGE.read_text()
    for here in ('type: "roomwise/block/save", block_id: rid, text, confirm', 'type: "roomwise/block/check", block_id: rc.rid, text',
                 '"roomwise/block/complete"', 'type: "roomwise/block/get", block_id', "_blockSettings()", "_blockSteps()",
                 "_blockStates()", "_saveConfirm(rc)", 'class="irow', 'class="ihead"', 'class="rwr', 'class="kw br"',
                 "textInsert", "_rcOp({ op: \"add\", at: \"\", row: { kind: \"block\", block:"):
        assert here in js, here
    for fn in ("_recipeScreen", "_blockScreen"):
        assert f"  {fn}() {{" in js
    # one editor, one save bar, one confirm row: nothing is copied for blocks
    assert js.count("  _recipeEditor() {") == 1 and js.count("  _recipeSaveBar() {") == 1


# --- 0.3 Task 16: the staircase per-light table -----------------------------------------------

COPY_LEVELS = ["Day", "Evening", "Night", "—", "On", "Same as Settings", "Own level", "+ light", "Off at that time",
               "A light off at a time of day shows —. Same as Settings follows Settings › Time of day.",
               "both directions, by time of day"]


def test_staircase_level_table_copy_and_pieces():
    js = PAGE.read_text()
    for c in COPY_LEVELS:
        assert c in js, c
    body = js[js.index("  _levelTable("):js.index("  // Fan -----")]
    for here in ('class="row tall"', 'class="form" style="grid-template-columns:repeat(3,minmax(0,1fr))"', "_pairBox(", "_num(",
                 "_ddHtml(", "_chipList(", "fallback:", "min: 1, max: 100, step: 5"):
        assert here in body, here
    stairs = js[js.index("  _stairForm(ctx) {"):js.index("  // Fan -----")]
    assert stairs.count("_levelTable(") == 2 and "_pctPair(" not in stairs and "evening_pct" not in stairs
    assert "i.per_light" in js[js.index("  _inputHtml(i, ctx) {"):js.index("  _madeFields(")]
    assert '"evening_pct"' not in js[js.index("const BESPOKE_KEYS"):js.index("const BESPOKE_KEYS") + 400]


def test_level_table_edits_only_what_it_shows():
    """The pure part: a cell's change moves one light in one time of day and nothing else."""
    import json
    import subprocess
    src = PAGE.read_text()
    fn = src[src.index("const setCell = "):src.index("const RecipeTabs")]
    out = subprocess.run(["node", "-e", "const clone = (v) => JSON.parse(JSON.stringify(v));" + fn + """
const v = {evening: {regular: [], dimmable: ["a", "b"], levels: {a: 30}}, night: {regular: ["c"], dimmable: []}};
const r = [setCell(v, "a", "evening", "off"), setCell(v, "a", "night", "own", 20), setCell(v, "c", "night", "same"),
           setCell(v, "b", "day", "on"), setCell(v, "a", "evening", "same"), setCell({}, "x", "evening", "own", 40), removeLight(v, "a")];
console.log(JSON.stringify([r, v]));"""], capture_output=True, text=True, check=True).stdout
    r, original = json.loads(out)
    assert original["evening"]["levels"] == {"a": 30}          # the draft it was given is not touched
    assert r[0]["evening"] == {"regular": [], "dimmable": ["b"]}
    assert r[1]["night"] == {"regular": ["c"], "dimmable": ["a"], "levels": {"a": 20}}
    assert r[2]["night"] == {"regular": [], "dimmable": ["c"]}
    assert r[3]["day"] == {"regular": ["b"], "dimmable": []}
    assert r[4]["evening"] == {"regular": [], "dimmable": ["a", "b"]}
    assert r[5]["evening"] == {"regular": [], "dimmable": ["x"], "levels": {"x": 40}}
    assert r[6]["evening"] == {"regular": [], "dimmable": ["b"]} and r[6]["night"] == {"regular": ["c"], "dimmable": []}
