"""0.3.1: dimmable lights are one section in Settings and one set of words in the Wall switch panel.

Words and layout only: the saved house, steps and start-low messages are the ones the page always sent.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from custom_components.roomwise.page import page_source

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "roomwise"
JS = page_source()
LIB = ROOT / "recipes" / "library"

TITLE = 'Dimmable lights <span class="est">— how bright a light comes on, and how a double click dims it</span>'
AUTOMATION = "Turned on by an automation"
SWITCH_ON = "Toggled on by its wall switch"
DOUBLE = "Double click on a wall switch"
PARTS = (AUTOMATION, SWITCH_ON, DOUBLE)


def _between(text: str, start: str, end: str) -> str:
    a = text.index(start)
    return text[a:text.index(end, a)]


_END = JS.index("${this._houseMore()}")
SETTINGS = JS[JS.rindex('<section><div class="sl">Time of day', 0, _END):_END]
PANEL = _between(JS, 'const stepsSub = getAt(this._draft, "form/steps")', "${this._extras(ctx)}")


def test_settings_has_one_dimmable_lights_section_with_three_parts():
    assert SETTINGS.count(TITLE) == 1
    assert SETTINGS.count('<div class="sl">Dimmable lights') == 1
    for part in PARTS:
        assert SETTINGS.count(part) == 1, part
    # the parts come in this order, all after the section title
    at = [SETTINGS.index(x) for x in (TITLE, *PARTS)]
    assert at == sorted(at)


def test_the_two_old_titles_are_gone():
    assert 'Brightness <span class="est">— dimmable lights</span>' not in JS
    assert "Dimmable lights on wall switches" not in JS


def test_the_wall_switch_panel_uses_the_same_part_wording():
    assert '<div class="sl">Dimmable lights <span class="est">' in PANEL
    assert "Brightness steps" not in PANEL
    assert SWITCH_ON in PANEL and DOUBLE in PANEL
    assert AUTOMATION not in PANEL            # a switch has no automation levels of its own
    assert PANEL.index(SWITCH_ON) < PANEL.index(DOUBLE)
    # the per-light rows say it the same way
    assert "Start at the lowest step in the evening" in JS and "Lowest step in the evening" not in JS.replace(
        "Start at the lowest step in the evening", "")


def test_the_words_say_what_the_switch_on_does():
    # blocks/button.py + coordinator: a toggle of a dimmable light that is off starts at the lowest step when
    # its period's start-low is on; otherwise (and always by day) it is the light's own toggle: as it was
    assert "comes on as it was" in SETTINGS
    assert "By day" in SETTINGS


def test_saved_messages_are_unchanged():
    # the same handlers write the same keys: house/brightness/<period>, house/steps, house.start_low
    assert "`house/brightness/${p}`" in JS
    assert '"house/steps"' in SETTINGS
    assert "h.start_low = { ...(h.start_low || {}), [p]: !h.start_low?.[p] }" in JS
    assert 'f.start_low = { ...(h.start_low || {}), ...(own || {}), [p]: !on }' in PANEL
    assert 'f.steps = clone(h.steps || [5, 25, 50, 75, 100])' in PANEL
    assert 'type: "roomwise/house/save", house: this._draft.house' in JS
    assert 'type: "roomwise/lights/save", entity, steps: own.steps || null, start_low: own.start_low || null' in JS
    assert 'setAt(this._draft, `${path}/start_low`, { ...sl, [p]: !sl[p] })' in JS


def test_defaults_list_reads_brightness_as_automation_levels():
    for old in ("Brightness by day", "Brightness in the evening", "Brightness at night"):
        assert f'"{old}"' not in JS
    for new in ("Automation brightness by day", "Automation brightness in the evening", "Automation brightness at night"):
        assert f'"{new}"' in JS
    assert '"THEN · Brightness steps"' not in JS


def test_recipe_help_strings_use_the_parts():
    ws = yaml.safe_load((LIB / "wall_switch.yaml").read_text())
    assert ws["sections"]["steps"]["title"] == "Dimmable lights"
    assert "Off, or by day: it comes on as it was" in ws["inputs"]["start_low"]["help"]
    assert "A toggle click" in ws["inputs"]["start_low"]["help"]
    assert ws["inputs"]["steps"]["default"] == "house.steps" and ws["inputs"]["start_low"]["default"] == "house.start_low"
    ml = yaml.safe_load((LIB / "motion_light.yaml").read_text())
    assert "automation" in ml["inputs"]["brightness"]["help"]
    assert ml["inputs"]["brightness"]["default"] == "house.brightness"
