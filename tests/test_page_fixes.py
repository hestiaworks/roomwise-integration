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
    assert 'if ((was.top === "Recipe" || was.top === "Block") && (r.top !== was.top || r.rid !== was.rid) && !this._rcDirty()) this._rc = null;' in src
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
    assert '"Pick both times of each range."' in src and '"Give it a price."' in src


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


def _body(src: str, head: str) -> str:
    start = src.index(head)
    return src[start:src.index("\n  }\n", start)]


def test_a_stale_question_sends_nothing():
    """Re-review N4: the ask row's button sent the draft as it is now, edited after the question."""
    src = PAGE.read_text(encoding="utf-8")
    row = _body(src, "  _askRow(where) {")
    assert "a.snap = this._askSnap(where)" in row and "a.snap !== this._askSnap(where)" in row
    assert "if (a.snap === this._askSnap(where)) await a.go();" in row
    snap = _body(src, "  _askSnap(where) {")
    assert "this._draft" in snap and "this._zed" in snap


def test_my_recipes_rows_can_be_removed():
    """0.2.1: a quiet Remove on each My recipes row, asked first; off with "Used by …" when in use."""
    src = PAGE.read_text(encoding="utf-8")
    screen = _body(src, "  _recipesScreen() {")
    assert 'class="btn sm quiet"${users.length ? ` disabled title=' in screen and ">Remove</button>" in screen
    assert "`Used by ${andList(users)}`" in screen                       # the row: who, once
    assert "`Used by ${andList(users)} — delete or change those first.`" in screen   # the off button says why
    ask = _body(src, "  async _askRemove(id) {")
    assert '_ws({ type: "roomwise/recipe/remove", recipe_id: id })' in ask and "res.confirm" in ask
    go = _body(src, "  async _removeRecipe(id) {")
    assert "confirm: true" in go and "this._loadRecipes(true)" in go
    assert 'class="confirm-row" role="alertdialog" aria-label="Remove' in _body(src, "  _removeRow(r, st")


def test_library_rows_say_what_adding_does():
    """0.2.1 (owner): "Add to My recipes", a line that recipes are templates, and after adding
    "Make an automation from it" to New automation's form for the copy."""
    src = PAGE.read_text(encoding="utf-8")
    screen = _body(src, "  _recipesScreen() {")
    assert ">Add to My recipes</button>" in screen and ">Added</button>" in screen
    assert '<div class="quiet-line">Recipes are templates. An automation is made from one with New automation.</div>' in screen
    assert 'data-v="#new/${esc(encodeURIComponent(copy))}">Make an automation from it</button>' in screen
    # 0.3: the copy comes from the server (`r.copy`), not from this page's session
    assert "const copy = r.copy;" in screen and "fresh" not in _body(src, "  async _addRecipe(libraryId) {")


def test_new_recipe_panel_is_one_panel_and_starts_from_is_explained():
    """0.2.1 (owner): the buttons sat on the band's divider, right of the fields; "Starts from" with
    only "From scratch" in it confused."""
    src = PAGE.read_text(encoding="utf-8")
    form = _body(src, "  _newRecipeForm() {")
    assert 'return `<div class="newrec"><div class="form">' in form and 'style="padding-top:0"' not in form
    assert ".newrec .form{padding:20px 20px 16px}" in src and ".newrec .rwadd{padding:0 20px 20px}" in src
    assert "own.length\n      ? " in form
    assert "To start from an automation’s own steps, make one with Your own steps first." in form
    assert "From scratch: an empty recipe. From an automation: a copy of its steps, which you can turn into settings." in form


def test_page_reads_copy_not_session():
    """0.3: "Make an automation from it" comes from the server's `copy`, so a reload keeps it."""
    js = PAGE.read_text()
    assert "rc.fresh" not in js and "r.copy" in js and "fresh: {}" not in js


def test_zone_editor_sends_the_zone_id_back():
    js = PAGE.read_text()
    save = js[js.index("async _zoneSave(remove)"):js.index("/** The tariff with a change")]
    assert "{ id, name:" in save and "`z${next}`" in save and "tf.zones[z.i].id" in save


def test_zone_times_are_pickers_not_text():
    """0.3.1: a zone's Times are ranges with From and To pickers; the stored spans don't change."""
    js = PAGE.read_text()
    editor = js[js.index("  _zoneEditor(z, cur) {"):js.index("  async _zoneSave(remove)")]
    assert 'data-zed="every_day"' not in editor and "e.g. 23:00–07:00" not in editor
    for words in ("+ another time range", "From", "To", "next day", "customElements.get(\"ha-time-input\")",
                  'type="time"', "From and To can’t be the same time."):
        assert words in js, words
    save = js[js.index("async _zoneSave(remove)"):js.index("/** The tariff with a change")]
    assert "every_day: z.split ? [] :" in save   # the stored shape is the same lists of [from, to]
    assert "Write the hours as 23:00–07:00." not in save and "From and To can’t be the same time." in save


def test_tariff_sync_row_and_screen_say_it_is_replaced():
    js = PAGE.read_text()
    assert "c.replaced" in js and "d.replaced" in js
