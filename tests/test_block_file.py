"""The block file: parse, check, write back, complete (`recipes/blockfile.py`)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.roomwise import blocks
from custom_components.roomwise.recipes.blockfile import (
    State, Transition, complete_block, dump_block, duration_s, parse_block, parse_block_steps_first)
from custom_components.roomwise.recipes.fileformat import Input

from .blockfiles import CYCLE_STATES, LIGHT_FOR_A_WHILE, Edit, edit


def text_with_id(bid: str) -> str:
    return LIGHT_FOR_A_WHILE.replace("block: light_for_a_while", f"block: {bid}")


ADD_STUCK = edit(CYCLE_STATES.replace("options: [idle, running, finished]", "options: [idle, running, finished, stuck]"),
                 "  finished:\n", "  stuck:\n    after: {in: 5 min, go: idle}\n  finished:\n", "  stuck:")
GO_RUNING = edit(CYCLE_STATES, "go: running", "go: runing", "go: runing")
AFTER_WITHOUT_GO = edit(CYCLE_STATES, "after: {in: $finished_min, go: idle}", "after: {in: $finished_min}", "after:")
IDLE_RUNNING_NO_FOR = edit(
    CYCLE_STATES,
    "        for: $start_min\n        if: {memory: finished_at, older_than: $lockout_min}\n",
    "        if: {memory: finished_at, older_than: $lockout_min}\n",
    "    on:\n      - when: {sensor: $power, above")
IDLE_RUNNING_NO_FOR = edit(
    IDLE_RUNNING_NO_FOR.text, "  finished:\n", "      - {when: {sensor: $power, below: $start_w}, go: idle}\n  finished:\n",
    "      - when: {sensor: $power, above")
GIVE_FINISH = edit(CYCLE_STATES, "give: finished}", "give: finish}", "give: finish}")
SET_COUNT = edit(CYCLE_STATES, "set: {finished_at: now}", "set: {finished_at: now, count: 1}", "count: 1")
FOR_START_W = edit(CYCLE_STATES, "for: $finish_min", "for: $start_w", "for: $start_w")
STEPS_WITH_WHEN = edit(LIGHT_FOR_A_WHILE, "steps:\n", "steps:\n  - {id: w, when: [{sensor: $lights, to: \"on\"}]}\n",
                       "id: w, when")
DONE_TWICE = edit(LIGHT_FOR_A_WHILE, "  - {id: done, give: done}\n",
                  "  - {id: done, give: done}\n  - {id: again, give: done}\n", "id: again")

A_ALONE = text_with_id("a")
B_USES_A = text_with_id("b").replace("  - {id: done, give: done}\n",
                                     "  - {id: inner, block: a, with: {lights: $lights}}\n  - {id: done, give: done}\n")
B = parse_block(B_USES_A, "b", known={"a": parse_block(A_ALONE, "a")[0]})[0]
A_USES_B_USES_A = edit(A_ALONE, "  - {id: done, give: done}\n",
                       "  - {id: inner, block: b, with: {lights: $lights}}\n  - {id: done, give: done}\n",
                       "block: b", known={"b": B})


def test_steps_block_parses():
    b, probs = parse_block(LIGHT_FOR_A_WHILE, "light_for_a_while")
    assert probs == [] and b.kind == "steps" and b.outputs == ("done",)
    assert [s["id"] for s in b.steps] == ["on", "off", "done"]
    assert [i.key for i in b.inputs] == ["lights", "for_s"] and b.words["does"].startswith("{lights}")


def test_states_block_parses():
    b, probs = parse_block(CYCLE_STATES, "cycle_states")
    assert probs == [] and b.start == "idle" and set(b.states) == {"idle", "running", "finished"}
    idle = b.states["idle"].on[0]
    assert (idle.when, idle.for_, idle.go, idle.give, idle.set) == (
        {"sensor": "$power", "above": "$start_w"}, "$start_min", "running", "started", {"started_at": "now"})
    assert idle.if_ == {"memory": "finished_at", "older_than": "$lockout_min"}
    assert b.states["finished"].after == Transition(None, "$finished_min", go="idle")
    assert b.remember == {"started_at": None, "finished_at": None} and b.outputs == ("started", "finished")
    assert b.makes["state"]["value"] == "state"


def test_builtin_ids_are_the_registry_at_import():
    assert {"direction", "presence_light", "appliance_cycle"} <= blocks.BUILTIN
    assert isinstance(blocks.BUILTIN, frozenset)


def test_builtin_id_refused():
    assert parse_block(text_with_id("direction"), "direction")[1][0].text == \
        "“direction” is a built-in block. Pick another name."


def test_an_id_that_isnt_one():
    probs = parse_block(text_with_id("Hall-Light"), None)[1]
    assert probs[0].text == "block: is the id: a small letter first, then small letters, digits and _."
    probs = parse_block(text_with_id("hall"), "porch")[1]
    assert probs[0].text == "block: is “hall” but the file is porch.yaml — they have to be the same."


@pytest.mark.parametrize("name,edit,words,suggestion", [
    ("unreachable_state", ADD_STUCK, "No way leads to “stuck”. Add one, or remove the state.", None),
    ("go_suggests_a_state", GO_RUNING, "There’s no state “runing”. Did you mean running?", "running"),
    ("after_needs_go", AFTER_WITHOUT_GO, "“after:” has to say where it goes (go:).", None),
    ("zero_time_cycle_refused", IDLE_RUNNING_NO_FOR,
     "“idle” and “running” can switch back and forth at once, for ever. Give one of the ways a for: or an after:.", None),
    ("give_must_be_an_output", GIVE_FINISH, "“finish” isn’t one of this block’s outputs: started, finished.", "finished"),
    ("set_key_must_be_remembered", SET_COUNT, "“count” isn’t remembered. Add it under remember:.", None),
    ("duration_needs_a_time_kind", FOR_START_W, "“start_w” is watts; for: needs seconds, minutes or hours.", None),
    ("steps_block_has_no_when", STEPS_WITH_WHEN, "A block built from steps can’t have a when: step; the recipe says when.", None),
    ("output_given_once", DONE_TWICE, "“done” is given twice; a block built from steps gives each output once.", None),
    ("circle_refused", A_USES_B_USES_A, "Blocks use each other in a circle: a → b → a.", None),
])
def test_block_file_problem(name, edit, words, suggestion):
    p = parse_block(*edit)[1][0]
    assert (p.text, p.suggestion, p.line) == (words, suggestion, edit.line)


def test_each_edit_is_its_only_error():
    for e in (ADD_STUCK, GO_RUNING, AFTER_WITHOUT_GO, IDLE_RUNNING_NO_FOR, GIVE_FINISH, SET_COUNT, FOR_START_W,
              STEPS_WITH_WHEN, DONE_TWICE, A_USES_B_USES_A):
        b, probs = parse_block(*e)
        assert b is None and len([p for p in probs if p.severity == "error"]) == 1, (e.at, probs)


def test_a_self_loop_with_no_wait_is_refused():
    e = edit(CYCLE_STATES, "for: $finish_min, go: finished", "go: running", "{when: {sensor: $power, below")
    p = parse_block(*e)[1][0]
    assert (p.text, p.line) == ("“running” can go back to itself at once, for ever. Give that way a for:.", e.line)


def test_a_way_with_no_go_stays_and_is_no_loop():
    e = edit(CYCLE_STATES, "for: $finish_min, go: finished, set: {finished_at: now}, give: finished",
             "set: {finished_at: now}", "set: {finished_at: now}}")
    e = edit(e.text, "  finished:\n", "  finished:\n    on:\n      - {when: {sensor: $power, above: $start_w}, go: idle}\n",
             "x", )
    b, probs = parse_block(e.text, "cycle_states")
    assert [p.text for p in probs] == ["No way leads to “finished”. Add one, or remove the state."]


def test_memory_since_is_always_there():
    e = edit(CYCLE_STATES, "{memory: finished_at,", "{memory: since,", "since")
    assert parse_block(*e)[1] == []
    e = edit(CYCLE_STATES, "{memory: finished_at,", "{memory: count,", "count")
    assert parse_block(*e)[1][0].text == "“count” isn’t remembered. Add it under remember:."


def test_bad_durations_and_unknown_keys():
    e = edit(CYCLE_STATES, "for: $finish_min", "for: 5 mins", "5 mins")
    assert parse_block(*e)[1][0].text == "“5 mins” isn’t a time. Write it like 30 s, 5 min or 1 h."
    e = edit(CYCLE_STATES, "go: running\n", "goes: running\n", "goes:")
    p = parse_block(*e)[1][0]
    assert (p.text, p.suggestion) == ("“goes” isn’t part of a way out. Did you mean go?", "go")
    e = edit(CYCLE_STATES, "$power, below", "$powr, below", "$powr")
    assert parse_block(*e)[1][0].text == "There’s no setting “powr”. Did you mean power?"


def test_start_has_to_be_a_state():
    e = edit(CYCLE_STATES, "start: idle", "start: idl", "start:")
    p = parse_block(*e)[1][0]
    assert (p.text, p.suggestion, p.line) == ("There’s no state “idl”. Did you mean idle?", "idle", e.line)


def test_a_bare_on_id_says_to_quote_it():
    e = edit(LIGHT_FOR_A_WHILE, '{id: "on",', "{id: on,", "{id: on,")
    p = parse_block(*e)[1][0]
    assert p.text == "Write this id in quotes, id: \"on\": on and off alone read as yes and no."


def test_do_is_a_list_of_actions():
    e = edit(CYCLE_STATES, "after: {in: $finished_min, go: idle}",
             "after: {in: $finished_min, go: idle, do: [{light_of: [light.a]}]}", "light_of")
    p = parse_block(*e)[1][0]
    assert (p.text, p.suggestion) == ("There is no “light of” action. Did you mean light_off?", "light_off")
    ok = edit(CYCLE_STATES, "after: {in: $finished_min, go: idle}",
              "after: {in: $finished_min, go: idle, do: [{light_off: [light.a], holds: true}]}", "light_off")
    b, probs = parse_block(*ok)
    assert probs == [] and b.states["finished"].after.do == ({"light_off": ["light.a"], "holds": True},)


def test_a_state_block_needs_its_parts():
    probs = parse_block("block: x\nname: X\nkind: states\n", "x")[1]
    assert [p.text for p in probs] == ["start: names the state it begins in, like idle.",
                                       "states: is each state and its ways out: idle: {on: […], after: {…}}."]
    probs = parse_block("block: x\nname: X\nkind: machine\n", "x")[1]
    assert probs[0].text == "kind: is steps or states."


def test_complete_after_go_and_give():
    text = CYCLE_STATES.replace("go: running\n", "go: \n")
    line = next(i for i, ln in enumerate(text.split("\n"), 1) if ln.strip() == "go:")
    at_go = (line, len(text.split("\n")[line - 1]))
    assert [s.text for s in complete_block(text, *at_go)] == ["finished", "idle", "running"]
    text = CYCLE_STATES.replace("give: started\n", "give: \n")
    line = next(i for i, ln in enumerate(text.split("\n"), 1) if ln.strip() == "give:")
    assert [s.text for s in complete_block(text, line, len(text.split("\n")[line - 1]))] == ["started", "finished"]


def test_complete_memory_set_dollar_type_block():
    text = CYCLE_STATES.replace("{memory: finished_at,", "{memory: f")
    line = next(i for i, ln in enumerate(text.split("\n"), 1) if "{memory: f" in ln)
    col = text.split("\n")[line - 1].index("{memory: f") + len("{memory: f")
    assert [s.text for s in complete_block(text, line, col)] == ["finished_at", "started_at", "since"]
    text = CYCLE_STATES.replace("set: {started_at: now}", "set: {s")
    line = next(i for i, ln in enumerate(text.split("\n"), 1) if "set: {s" in ln)
    col = text.split("\n")[line - 1].index("set: {s") + len("set: {s")
    assert [s.text for s in complete_block(text, line, col)] == ["started_at", "finished_at"]
    text = CYCLE_STATES.replace("for: $finish_min", "for: $")
    line = next(i for i, ln in enumerate(text.split("\n"), 1) if "for: $," in ln)
    col = text.split("\n")[line - 1].index("for: $") + len("for: $")
    assert [s.text for s in complete_block(text, line, col)][:3] == ["$start_min", "$finish_min", "$finished_min"]
    assert complete_block("inputs:\n  x: {type: watt", 2, len("  x: {type: watt"))[0].text == "watts"
    found = {s.text: s.detail for s in complete_block("steps:\n  - {id: x, block: ", 2, len("  - {id: x, block: "))}
    assert found["direction"] == "built in"


def test_dump_round_trip():
    b = parse_block(CYCLE_STATES, "cycle_states")[0]
    assert parse_block(dump_block(b), "cycle_states")[0] == replace(b, text=dump_block(b))
    s = parse_block(LIGHT_FOR_A_WHILE, "light_for_a_while")[0]
    assert parse_block(dump_block(s), "light_for_a_while")[0] == replace(s, text=dump_block(s))


def test_dump_reads_as_written():
    out = dump_block(parse_block(CYCLE_STATES, "cycle_states")[0])
    assert "  finished:\n    after: {in: $finished_min, go: idle}\n" in out
    assert "start: idle\n" in out and "remember: {started_at: null, finished_at: null}\n" in out


def test_durations():
    inputs = {"m": Input("m", "minutes", 2), "s": Input("s", "seconds", 30), "w": Input("w", "watts", 10),
              "h": Input("h", "hours", None)}
    assert [duration_s(x, inputs, {"h": 1.5}) for x in ("30 s", "5 min", "1 h", 45, "$m", "$s", "$h", "$w", "soon")] \
        == [30, 300, 3600, 45, 120, 30, 5400, None, None]
    assert duration_s("$m", inputs, {"m": 3}) == 180 and duration_s(True, inputs, {}) is None


def test_state_and_transition_shapes():
    assert State("idle") == State("idle", (), None)
    assert Transition({"sensor": "x"}, line=3) == Transition({"sensor": "x"}, line=9)  # lines don't count


def test_problems_only_in_its_words_never_discard_its_steps():
    text = LIGHT_FOR_A_WHILE.replace("{for_s|minutes}", "{for_s|minuts}")
    assert parse_block(text, "light_for_a_while")[0] is None
    b, probs = parse_block_steps_first(text, "light_for_a_while")
    assert b is not None and b.words == {} and [s["id"] for s in b.steps] == ["on", "off", "done"]
    assert len(probs) == 1 and probs[0].words_only and probs[0].text.startswith("There’s no word filter “minuts”")
    assert parse_block_steps_first(text.replace("give: done", "give: dun"), "light_for_a_while")[0] is None
