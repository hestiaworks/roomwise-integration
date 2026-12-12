"""Structured recipe edits keep the file's comments (fix wave, decided item 2): the Settings,
Steps and Words tabs and Make it a setting write the file again from the model; the comments the
person wrote in it are carried over to the lines they were written above (or after)."""
from __future__ import annotations

from pathlib import Path

import yaml

from custom_components.roomwise.recipes import edit
from custom_components.roomwise.recipes.fileformat import dump, keep_comments, parse

from .test_websocket import STAIRS, ask, rw_two_stairs, ws_now  # noqa: F401 - fixture

LIB = Path(__file__).parents[1] / "custom_components/roomwise/recipes/library/staircase.yaml"

TEXT = """# my stairs, tuned for the winter
recipe: stairs
name: Stairs   # what the list shows
version: 1
inputs:
  # the one at the bottom
  bottom: {type: motion sensor, label: Bottom}
  lights: {type: lights, default: [], label: Lights}
steps:
  # first: someone at the bottom
  - id: stairs.1
    when:
      - {sensor: $bottom, to: "on"}
  # then the wait
  - id: stairs.2
    then: {light_on: $lights}
"""


def _same(a: str, b: str) -> bool:
    return yaml.safe_load(a) == yaml.safe_load(b)


def test_a_dump_of_the_same_recipe_keeps_every_comment():
    r, problems = parse(TEXT, "stairs")
    assert r is not None and not problems
    out = keep_comments(TEXT, dump(r))
    assert _same(out, dump(r))
    for c in ("# my stairs, tuned for the winter", "# what the list shows", "# the one at the bottom",
              "# first: someone at the bottom", "# then the wait"):
        assert c in out, c
    assert out.index("# first: someone") < out.index("- id: stairs.1") < out.index("# then the wait") < out.index("- id: stairs.2")


def test_a_new_input_and_a_removed_step_keep_the_others_comments():
    r, _ = parse(TEXT, "stairs")
    m = edit.model_of(r)
    m["inputs"].append({"key": "a_much_longer_key", "kind": "seconds", "default": 5, "label": "Extra"})
    m = edit.apply_op(m, {"op": "remove", "row_id": "stairs.2"})
    new = dump(edit.file_of(m, "stairs"))
    out = keep_comments(TEXT, new)
    assert _same(out, new)
    assert "# the one at the bottom" in out and "# first: someone at the bottom" in out
    assert out.index("# the one at the bottom") < out.index("  bottom:")
    assert "# then the wait" not in out   # it went with its step


def test_a_hash_inside_a_block_string_is_text_not_a_comment():
    text = TEXT + "words:\n  does: |\n    # not a comment\n    turns it on\n"
    r, problems = parse(text, "stairs")
    assert r is not None and not problems
    new = dump(r)
    out = keep_comments(text, new)
    assert _same(out, new) and "# then the wait" in out


def test_the_library_staircase_keeps_its_comments():
    text = LIB.read_text(encoding="utf-8")
    r, _ = parse(text, "staircase")
    out = keep_comments(text, dump(r))
    assert _same(out, dump(r))
    wanted = [line.strip() for line in text.splitlines() if line.strip().startswith("#")]
    assert wanted and all(c in out for c in wanted)


async def test_recipe_dump_with_the_file_text_keeps_comments(hass, hass_ws_client, hass_admin_user, rw_two_stairs):  # noqa: F811
    co = rw_two_stairs.coordinator
    text = co.book.path("staircase").read_text(encoding="utf-8")
    assert "# each sensor counts" in text
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    m = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]["model"]
    m["inputs"].append({"key": "extra_s", "kind": "seconds", "default": 5, "label": "Extra", "section": "stairs"})
    r = (await ask(ws, {"type": "roomwise/recipe/dump", "recipe_id": "staircase", "model": m, "text": text}))["result"]
    assert "# each sensor counts" in r["text"] and "  extra_s:" in r["text"] and r["problems"] == []


async def test_make_it_a_setting_keeps_the_files_comments(hass, hass_ws_client, hass_admin_user, rw_two_stairs):  # noqa: F811
    book = rw_two_stairs.coordinator.book
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = (await ask(ws, {"type": "roomwise/automation/make_setting", "automation_id": STAIRS.id, "row_id": "stairs.when",
                        "path": "triggers/0/to", "value": "on", "to": "recipe",
                        "input": {"key": "bottom_to", "kind": "text", "label": "Bottom counts at", "section": "sensors"}}))["result"]
    assert r["ok"] is True
    after = book.path("staircase").read_text(encoding="utf-8")
    assert "$bottom_to" in after and "# each sensor counts" in after


def test_a_comment_above_a_step_that_changes_from_flow_to_block_stays_above_it():
    """Re-review: the Library's wall_switch.yaml writes its step as one flow line; the dump writes
    it as block lines, and the comment above it was lost."""
    text = (Path(__file__).parents[1] / "custom_components/roomwise/recipes/library/wall_switch.yaml").read_text(encoding="utf-8")
    r, _ = parse(text, "wall_switch")
    out = keep_comments(text, dump(r))
    assert _same(out, dump(r))
    comment = next(line.strip() for line in text.splitlines() if line.strip().startswith("#"))
    assert comment in out and out.index(comment) < out.index("id: switch.buttons")


def test_a_trailing_comment_after_an_apostrophe_stays():
    """Re-review: `name: Owner's stairs  # note` lost its note (the ' read as a quote)."""
    text = TEXT.replace("name: Stairs   # what the list shows", "name: Owner's stairs  # renamed by me")
    r, problems = parse(text, "stairs")
    assert r is not None and not problems and r.name == "Owner's stairs"
    out = keep_comments(text, dump(r))
    assert _same(out, dump(r)) and "# renamed by me" in out
    assert "it's a note" in keep_comments(TEXT.replace("# what the list shows", "# it's a note"), dump(parse(TEXT, "stairs")[0]))


async def test_dump_keeps_the_words_of_a_file_whose_words_are_broken(hass, hass_ws_client, hass_admin_user, rw_two_stairs):  # noqa: F811
    """0.3: a recipe whose words can't be said still runs, so the tabs show it without words; an edit
    from Settings or Steps sends the file's text, and the server writes the words block back as it was."""
    co = rw_two_stairs.coordinator
    text = yaml.safe_load(co.book.path("staircase").read_text(encoding="utf-8"))
    text["words"] = {"does": "Lights {lights|nope}"}
    broken = yaml.safe_dump(text, sort_keys=False, allow_unicode=True)
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    m = (await ask(ws, {"type": "roomwise/recipe/get", "recipe_id": "staircase"}))["result"]["model"]
    m["words"] = {}   # what the steps-first read of a file with broken words gives the tabs
    m["inputs"].append({"key": "extra_s", "kind": "seconds", "default": 5, "label": "Extra", "section": "stairs"})
    r = (await ask(ws, {"type": "roomwise/recipe/dump", "recipe_id": "staircase", "model": m, "text": broken}))["result"]
    out = yaml.safe_load(r["text"])
    assert out["words"] == {"does": "Lights {lights|nope}"} and "extra_s" in out["inputs"]
