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
