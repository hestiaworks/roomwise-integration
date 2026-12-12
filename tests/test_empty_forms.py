"""An automation whose settings are still empty is drawn, never an error: what is missing shows
as a "Pick a …" chip (0.1 showed "Unknown error" for a Fan with no fan picked)."""

from __future__ import annotations

import pytest

from custom_components.roomwise.recipes import RECIPES, new_from_recipe
from custom_components.roomwise.sentence import Part
from custom_components.roomwise.view import automation_detail, build_data

from .test_view import NOW, make


@pytest.fixture
def coordinator_with():
    return lambda *autos: make(list(autos), {})


@pytest.mark.parametrize("rid", sorted(RECIPES))
def test_empty_form_never_errors(rid, coordinator_with):
    co = coordinator_with(new_from_recipe(rid, None, {}, f"Empty {rid}"))
    d = automation_detail(co, f"empty_{rid}", NOW)                       # 0.1: "Unknown error" for Fan
    assert d["does"] and build_data(co, NOW)["areas"]
    assert not any(p["text"] in ("None", "") for p in d["does"])


@pytest.mark.parametrize("rid", sorted(RECIPES))
def test_empty_form_words_never_say_none(rid):
    r = RECIPES[rid]
    form = {f.key: None for f in r.fields}
    parts = r.describe(form, {})
    assert parts and not any(p.text in ("None", "") or "None" in p.text for p in parts)
    assert "None" not in r.line(form, {})


def test_fan_with_no_fan_shows_pick_chip(coordinator_with):
    co = coordinator_with(new_from_recipe("fan", None, {}, "Fan"))
    assert {"text": "Pick a fan", "cls": "chip ph"} in [{"text": p["text"], "cls": p["cls"]} for p in automation_detail(co, "fan", NOW)["does"]]


@pytest.mark.parametrize("kind, text", [
    ("fan", "Pick a fan"), ("light", "Pick a light"), ("lights", "Pick a light"), ("sensor", "Pick a sensor"),
    ("switch", "Pick a switch"), ("cover", "Pick curtains"), ("covers", "Pick curtains"), ("notify", "Pick who"),
    ("anything", "Pick one"),
])
def test_placeholder_words(kind, text):
    from custom_components.roomwise.sentence import placeholder
    assert placeholder(kind) == Part(text, "chip ph")
