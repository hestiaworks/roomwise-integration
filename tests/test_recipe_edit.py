"""The page's recipe tabs: the model, a Steps-tab edit, the steps in words with blanks."""

from __future__ import annotations

import re

import pytest

from custom_components.roomwise.recipes import LIBRARY
from custom_components.roomwise.recipes.edit import apply_op, file_of, labels, model_of, worded_steps
from custom_components.roomwise.recipes.fileformat import dump, parse

STAIRS = LIBRARY["staircase"]


def words(st: dict) -> str:
    return " ".join(f"[{p['text']}]" if p["cls"].startswith("chip") else p["text"] for p in st["parts"])


def test_model_round_trips_through_dump():
    m = model_of(STAIRS)
    again, problems = parse(dump(file_of(m, "staircase")), "staircase")
    assert problems == [] and model_of(again) == m


def test_a_label_two_inputs_share_gets_its_section():
    names = labels(STAIRS)
    assert names["lights"] == "Lights" and names["down_lights"] == "Going down · Lights"
    assert names["bottom"] == "Bottom of the stairs"


def test_blanks_are_dashed_chips_named_by_their_input():   # row_parts used to crash on "$window_s"
    steps = worded_steps(STAIRS)
    assert words(steps[0]) == ("[Bottom of the stairs] sees someone within [Bottom sensor counts within] · or "
                               "[Top of the stairs] sees someone within [Top sensor counts within]")
    block = next(s for s in steps if s["kw"] == "BLOCK")
    assert words(block) == "Direction — bottom then top within [The other sensor within] is up, the other way down"
    window = next(p for p in block["parts"] if p["cls"] == "chip ph")
    assert window["edit"] == {**window["edit"], "id": "stairs.direction", "path": "settings/window_s", "blank": "window_s"}
    # a fixed value is a plain chip (0.2's staircase: evening and night written in its IF)
    from .test_recipe_golden_0_2 import STAIRS_V2_FILE
    assert [p["cls"] for p in worded_steps(STAIRS_V2_FILE)[1]["parts"] if p["text"] == "evening"] == ["chip"]
    # 0.3: the periods come from its lights, a setting's chip
    assert [(p["text"], p["cls"]) for p in steps[1]["parts"]] == [("it is a time of day with lights in", "w"), ("Lights", "chip ph")]


@pytest.mark.parametrize("rid", sorted(LIBRARY))
def test_every_library_recipe_is_worded(rid):
    steps = worded_steps(LIBRARY[rid])
    assert steps and all(s["parts"] for s in steps)
    assert not any(re.search(r"\$[a-z_]", p["text"]) for s in steps for p in s["parts"])


def test_set_a_chip_to_a_value_and_back_to_a_setting():
    m = model_of(STAIRS)
    fixed = apply_op(m, {"op": "set", "row_id": "stairs.direction", "path": "settings/window_s", "value": 40})
    assert fixed["steps"][3]["with"]["window_s"] == 40 and m["steps"][3]["with"]["window_s"] == "$window_s"
    r, problems = parse(dump(file_of(fixed, "staircase")), "staircase")
    assert r is not None, problems
    back = apply_op(fixed, {"op": "set", "row_id": "stairs.direction", "path": "settings/window_s", "value": "$one_end_s"})
    assert back["steps"][3]["with"]["window_s"] == "$one_end_s"
    trig = apply_op(m, {"op": "set", "row_id": "stairs.when", "path": "triggers/1/within_m", "value": 2})
    assert trig["steps"][0]["when"][1]["within"] == 2


def test_move_place_remove_and_add():
    m = model_of(STAIRS)
    ids = lambda x: [s["id"] for s in x["steps"]]  # noqa: E731
    assert ids(apply_op(m, {"op": "move", "row_id": "stairs.if", "dir": -1}))[:2] == ["stairs.if", "stairs.when"]
    assert ids(apply_op(m, {"op": "place", "row_id": "stairs.direction", "before": "stairs.if"}))[1] == "stairs.direction"
    gone = apply_op(m, {"op": "remove", "row_id": "stairs.one_end"})
    assert "one_end" in gone["steps"][3]["branches"] and gone["steps"][3]["branches"]["one_end"] == []
    added = apply_op(m, {"op": "add", "at": "", "row": {"kind": "if", "condition": {"kind": "period", "periods": ["night"]}}})
    assert added["steps"][-1] == {"id": "step.1", "if": {"period": ["night"]}} and added["next_id"] == 2
    into = apply_op(added, {"op": "add", "at": "stairs.direction/up", "row": {"kind": "then", "action": {"kind": "light_off", "targets": []}}})
    assert into["steps"][3]["branches"]["up"][-1]["id"] == "step.2"
    with pytest.raises(KeyError):
        apply_op(m, {"op": "remove", "row_id": "nope"})


def test_the_model_keeps_upgrade_and_per_light_through_json():   # 0.3: the page edits a model over the websocket
    import json

    m = json.loads(json.dumps(model_of(STAIRS)))
    r, problems = parse(dump(file_of(m, "staircase")), "staircase")
    assert r is not None, problems
    assert r.upgrade == STAIRS.upgrade and [i.per_light for i in r.inputs] == [i.per_light for i in STAIRS.inputs]
