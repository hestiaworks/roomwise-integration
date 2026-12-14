"""0.3.3 page copy and wiring (the page is one file, so these read it)."""
from pathlib import Path

PAGE = (Path(__file__).parents[1] / "custom_components/roomwise/frontend/roomwise-page.js").read_text()


def test_copy_and_commands():
    for here in ("Own steps</b> · made from ${esc(o.name)}. Changes to the recipe don’t reach it.",
                 "Follow ${esc(o.name)} again", "Save as a new recipe", "Its own steps and every change you made to them are dropped.",
                 "+ sensor", "roomwise/automation/dump", "roomwise/automation/load", "roomwise/automation/follow",
                 "Pick the distance sensor first.", "made from it, with own steps", "row_problems"):
        assert here in PAGE, here


def test_within_is_set_only_with_its_distance_sensor():
    assert 'if (getAt(this._draft, `${base}/${trig}/within_m`) == null) setAt(this._draft, `${base}/${trig}/within_m`, 1.5);' not in PAGE
    assert "a distance limit is offered only with its distance sensor" in PAGE


def test_fix_wave_page_wiring():
    for here in ("Remove the distance limit",                                   # M5: one click on a bad row's line
                 "has_trips",                                                   # I2: the Trips tab and the card
                 "onCancel",                                                    # M6: a dismissed "+ sensor" picker
                 "missing",                                                     # M8: what the old Follow couldn't read
                 "rev: y.rev"):                                                 # M4: the text's revision
        assert here in PAGE, here
    assert 'recipe_id || this._details[r.aid]?.recipe_id) === "staircase"' not in PAGE
    assert "const settable = !!d.recipe_id && !d.chip_inputs?.[`${e.id}/${f.path}`] && !f.distance;" in PAGE   # I4


def test_limit_fix_only_for_a_sensor_that_cant_see_someone():
    """The one-click fix never offers itself for a working limit whose line is about something else."""
    src = (ROOT / "custom_components/roomwise/frontend/roomwise-page.js").read_text(encoding="utf-8") if "ROOT" in globals() else \
        __import__("pathlib").Path(__file__).resolve().parents[1].joinpath("custom_components/roomwise/frontend/roomwise-page.js").read_text(encoding="utf-8")
    fix = src[src.index("_limitFix(st, err) {"):]
    fix = fix[:fix.index("Remove the distance limit")]
    assert "is not a motion, occupancy or presence sensor" in fix
    assert "String(err).includes(t.entity)" not in fix
