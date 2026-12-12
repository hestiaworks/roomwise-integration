"""The recipe file: parse, checks with line and suggestion, sections, writing back, completion."""

from __future__ import annotations

import re
from dataclasses import replace

from custom_components.roomwise.recipes.fileformat import (
    FileProblem,
    Input,
    Section,
    complete,
    dump,
    form_sections,
    parse,
)
from custom_components.roomwise.recipes.kinds import KINDS, validate_value

# The canvas's File tab ("Roomwise 0.2", recipe screen › File), written in the plan's format with
# 0.1's form keys: sections declared, step ids, the block's settings under `with:`.
CANVAS_FILE_TEXT_WITH_0_1_KEYS = """\
recipe: staircase
name: Staircase
from: {recipe: staircase, version: 1}   # added from the Library, version 1

sections:
  sensors: {title: Sensors, sub: the order they see you in is the direction}
  stairs:  {title: The stairs}
  down:    {title: Going down, sub: also a light on the 1st floor}

inputs:
  bottom:      { type: motion sensor, label: Bottom of the stairs, section: sensors }
  top:         { type: motion sensor, label: Top of the stairs, section: sensors }
  window_s:    { type: seconds, default: 30, label: The other sensor within, section: sensors }
  max_m:       { type: metres, default: 2.6, label: Bottom sensor counts within, section: sensors }
  top_max_m:   { type: metres, default: 1.5, label: Top sensor counts within, section: sensors,
                 help: "Farther is someone walking past upstairs, not going down." }
  lights:      { type: lights, section: stairs }
  evening_pct: { type: percent, default: house.brightness.evening, section: stairs, pair: night_pct }
  night_pct:   { type: percent, default: house.brightness.night, section: stairs }
  down_lights: { type: lights, optional: true, section: down }
  down_for_s:  { type: seconds, default: 180, label: On for, section: down }

steps:
  - id: stairs.when
    when:
      - { sensor: $bottom, within: $max_m }
      - { sensor: $top,    within: $top_max_m }
  - { id: stairs.if, if: { period: [evening, night] } }
  - { id: stairs.then, then: { light_on: $lights, brightness: { evening: $evening_pct, night: $night_pct } } }
  - id: stairs.direction
    block: direction
    with: { a: $bottom, b: $top, window_s: $window_s }
    branches:
      down:
        - { id: stairs.down, then: { light_on: $down_lights, for: $down_for_s }, only_if: $down_lights }

words:
  does: "Evening and night: {bottom} or {top} sensor sees someone → {lights} on[ · going down also {down_lights} for {down_for_s}]"
"""

# The canvas's YAML editor ("staircase.yaml — checked as you type"), as drawn: line 8 has the problem.
CANVAS_EDITOR_TEXT = """\
recipe: staircase
name: Staircase
inputs:
  bottom:     { type: motion sensor, label: Bottom of the stairs }
  top:        { type: motion sensor, label: Top of the stairs }
  top_max:    { type: metres, default: 1.5 }
  lights:     { type: lights }
  down_for:   { type: minuets, default: 3 }

steps:
  - when:
      - { sensor: $top, within: $to }
  - if: { period: [evening, night] }
"""

# The same editor with 0.1's keys, and the bottom sensor's limit the drawn suggestions list.
EDITOR_TEXT_0_1_KEYS = """\
recipe: staircase
name: Staircase
inputs:
  bottom:     { type: motion sensor, label: Bottom of the stairs }
  top:        { type: motion sensor, label: Top of the stairs }
  max_m:      { type: metres, default: 2.6 }
  top_max_m:  { type: metres, default: 1.5 }
  lights:     { type: lights }
  down_for_s: { type: seconds, default: 180 }
steps:
  - when:
      - { sensor: $top, within: $to }
  - if: { period: [evening, night] }
"""

# The staircase as the plan's Decisions write it, with every 0.1 form key.
STAIRS = """\
recipe: staircase
name: Staircase
version: 2
sections:
  sensors: {title: Sensors, sub: the order they see you in is the direction}
  stairs:  {title: The stairs, sub: "evening and night, both directions"}
  down:    {title: Going down, sub: also a light on the 1st floor}
inputs:
  bottom:           {type: motion sensor, label: Bottom of the stairs, section: sensors, placeholder: bottom sensor}
  top:              {type: motion sensor, label: Top of the stairs, section: sensors, placeholder: top sensor}
  bottom_distance:  {type: sensor, label: Bottom sensor distance, section: sensors, optional: true}
  max_m:            {type: metres, default: 2.6, label: Bottom sensor counts within, section: sensors,
                     help: "Farther is someone walking past on the 1st floor. 0 m: any distance."}
  window_s:         {type: seconds, default: 30, least: 1, label: The other sensor within, section: sensors}
  lights:           {type: lights, default: [], section: stairs, placeholder: stair lights}
  evening_pct:      {type: percent, default: house.brightness.evening, label: Evening · night, pair: night_pct, section: stairs}
  night_pct:        {type: percent, default: house.brightness.night, section: stairs}
  off_after_s:      {type: seconds, default: 10, section: stairs}
  one_end_s:        {type: seconds, default: 20, section: stairs}
  down_lights:      {type: lights, default: [], optional: true, section: down, placeholder: a light below}
  down_evening_pct: {type: percent, default: 60, pair: down_night_pct, section: down}
  down_night_pct:   {type: percent, default: 40, section: down}
  down_for_s:       {type: seconds, default: 180, section: down}
  keep_on_while:    {type: sensor, optional: true, section: down}
steps:
  - id: stairs.when
    when:
      - {sensor: $bottom, to: "on", from: "off", within: $max_m, distance: $bottom_distance, only_if: $bottom}
      - {sensor: $top, to: "on", from: "off", only_if: $top}
  - {id: stairs.if, if: {period: [evening, night]}}
  - {id: stairs.then, then: {light_on: $lights, brightness: {evening: $evening_pct, night: $night_pct}}, holds: true}
  - id: stairs.direction
    block: direction
    with: {a: $bottom, b: $top, a_distance: $bottom_distance, a_max_m: $max_m, window_s: $window_s}
    words_for: [evening, night]
    branches:
      up:
        - {id: stairs.up, then: {light_off: $lights, after: $off_after_s}, holds: true}
      down:
        - {id: stairs.down, then: {light_on: $down_lights, brightness: {evening: $down_evening_pct, night: $down_night_pct},
           for: $down_for_s, keep_on_while: $keep_on_while}, holds: true, only_if: $down_lights}
        - {id: stairs.down_stairs, then: {light_off: $lights, after: $off_after_s}, holds: true}
      one_end:
        - {id: stairs.one_end, then: {light_off: $lights, after: $one_end_s}, holds: true}
words:
  does: "Evening and night: {bottom} or {top} sensor sees someone → {lights} on[ · going down also {down_lights} for {down_for_s}]"
  line: "Evening and night: stairs + handrail on[ · going down also *{down_lights}* for *{down_for_s}*]"
  outcomes:
    down: {did: "Stairs {pct@period} %[, {down_lights} {down_pct@period} % for {down_for_s}]", say: "It’s {period}."}
"""

# A small recipe with two sections; `text_with` swaps one of its lines for another.
TWO_SECTIONS = """\
recipe: x
name: X
sections:
  sensors: {title: Sensors}
  lights:  {title: Lights}
inputs:
  top:   {type: motion sensor, section: sensors}
  max_m: {type: metres, default: 2.6, section: sensors}
  light: {type: light, section: lights}
steps:
  - id: x.when
    when:
      - {sensor: $top, within: $max_m}
  - {id: x.then, then: {light_on: $light}}
"""

TWO_SECTIONS_ONE_UNSECTIONED = TWO_SECTIONS.replace("  light: {type: light, section: lights}",
                                                    "  light: {type: light, section: lights}\n  lamps: {type: lights}")

NO_SECTIONS = """\
recipe: x
name: X
inputs:
  top:   {type: motion sensor}
  light: {type: light}
steps:
  - {id: x.when, when: [{sensor: $top}]}
  - {id: x.then, then: {light_on: $light}}
"""


def text_with(snippet: str) -> str:
    """TWO_SECTIONS with the first `key: value` of the snippet's key replaced by the snippet."""
    key = snippet.split(":", 1)[0]
    out, n = re.subn(rf"\b{key}: [^,}}\n]+", snippet, TWO_SECTIONS, count=1)
    assert n == 1, snippet
    return out


# --- The plan's tests ---------------------------------------------------------------------------

def test_drawn_file_parses():
    r, probs = parse(CANVAS_FILE_TEXT_WITH_0_1_KEYS, "staircase")
    assert probs == [] and r.id == "staircase" and r.from_ == ("staircase", 1)
    assert [i.key for i in r.inputs][:3] == ["bottom", "top", "window_s"]


def test_minuets_on_line_8_as_drawn():
    _, probs = parse(CANVAS_EDITOR_TEXT, "staircase")
    assert (probs[0].line, probs[0].suggestion) == (8, "minutes")
    assert probs[0].text.startswith("“minuets” isn’t a kind of setting.")
    assert probs[0].text == ("“minuets” isn’t a kind of setting. Did you mean minutes? "
                             "Kinds: seconds, minutes, metres, percent, lights, motion sensor, …")


def test_unknown_dollar_and_section_suggest():
    assert parse(text_with("within: $to"), "x")[1][0].suggestion == "top"
    assert parse(text_with("section: Sensor"), "x")[1][0].suggestion == "sensors"


def test_input_without_section_is_a_warning_and_goes_last():
    r, probs = parse(TWO_SECTIONS_ONE_UNSECTIONED, "x")
    assert [p.severity for p in probs] == ["warning"] and form_sections(r)[-1][0].title == "Other"


def test_no_sections_means_one_settings_section():
    assert [s.title for s, _ in form_sections(parse(NO_SECTIONS, "x")[0])] == ["Settings"]


def test_house_default_and_pair():
    i = {x.key: x for x in parse(STAIRS, "staircase")[0].inputs}["evening_pct"]
    assert (i.default, i.pair) == ("house.brightness.evening", "night_pct")


def test_complete_after_dollar_as_drawn():
    # `within: $to|` — the drawn list: the prefix and the kind that fits (within → metres) first,
    # then the prefix, then the kind. The cursor is after "$to" (col = characters before it).
    col = EDITOR_TEXT_0_1_KEYS.split("\n")[11].rindex("$to") + 3
    assert [s.text for s in complete(EDITOR_TEXT_0_1_KEYS, 12, col)][:3] == ["$top_max_m", "$top", "$max_m"]
    assert complete("inputs:\n  a: { type: ", 2, 15)[0].text in KINDS


def test_dump_round_trip():
    r = parse(STAIRS, "staircase")[0]
    assert parse(dump(r), "staircase")[0] == replace(r, text=dump(r))


# --- More of the same -------------------------------------------------------------------------

def test_messages_word_for_word():
    _, probs = parse(text_with("within: $to"), "x")
    assert probs == [FileProblem(13, "There’s no setting “to”. Did you mean top?", "top")]
    _, probs = parse(text_with("section: Sensor"), "x")
    assert probs[0].text == "There’s no section “Sensor”. Did you mean sensors?"
    r, probs = parse(TWO_SECTIONS_ONE_UNSECTIONED, "x")
    assert probs == [FileProblem(10, "“lamps” has no section; it shows under Other.", None, "warning")]
    assert r is not None  # a warning leaves the file usable


def test_complete_detail_is_kind_and_default():
    col = EDITOR_TEXT_0_1_KEYS.split("\n")[11].rindex("$to") + 3
    got = complete(EDITOR_TEXT_0_1_KEYS, 12, col)
    assert [(s.text, s.detail) for s in got[:3]] == [
        ("$top_max_m", "metres · 1.5"), ("$top", "motion sensor"), ("$max_m", "metres · 2.6")]


def test_complete_works_on_the_broken_drawn_text():
    col = CANVAS_EDITOR_TEXT.split("\n")[11].rindex("$to") + 3
    assert [s.text for s in complete(CANVAS_EDITOR_TEXT, 12, col)][:2] == ["$top_max", "$top"]


def test_complete_after_type_section_block_and_step_start():
    assert [s.text for s in complete("inputs:\n  a: { type: min", 2, 24)][:1] == ["minutes"]
    assert [s.text for s in complete(TWO_SECTIONS + "  x: {type: light, section: li", 15, 32)][:1] == ["lights"]
    text = TWO_SECTIONS + "  - {id: x.b, block: dir"
    assert complete(text, 15, len(text.split("\n")[14]))[0].text == "direction"
    text = TWO_SECTIONS + "  - th"
    assert complete(text, 15, 6)[0].text == "then"
    assert complete("inputs:\n  a: { label: x }", 2, 10) == []


def test_recipe_must_be_the_file_name():
    _, probs = parse(NO_SECTIONS, "y")
    assert probs[0].line == 1 and probs[0].text == "recipe: is “x” but the file is y.yaml — they have to be the same."


def test_yaml_syntax_error_has_its_line():
    r, probs = parse("recipe: x\nname: X\ninputs:\n  a: {type: light\nsteps: []\n", "x")
    assert r is None and len(probs) == 1 and probs[0].text.startswith("This line can’t be read:")
    assert probs[0].line in (4, 5)


def test_step_ids_missing_and_duplicate():
    _, probs = parse(NO_SECTIONS.replace("id: x.then", "id: x.when"), "x")
    assert [(p.line, p.text) for p in probs] == [(8, "Two steps have the id “x.when”.")]
    _, probs = parse(NO_SECTIONS.replace("{id: x.then, ", "{"), "x")
    assert [(p.line, p.text) for p in probs] == [(8, "This step needs an id: — a name no other step has.")]


def test_unknown_step_kind_and_block():
    _, probs = parse(NO_SECTIONS.replace("then: {light_on", "thne: {light_on"), "x")
    assert (probs[0].line, probs[0].suggestion) == (8, "then")
    assert probs[0].text == "“thne” isn’t a kind of step. Did you mean then? Steps: when, if, then, block, buttons."
    _, probs = parse(NO_SECTIONS + "  - {id: x.d, block: dirction}\n", "x")
    assert (probs[0].text, probs[0].suggestion) == ("There is no “dirction” block. Did you mean direction?", "direction")


def test_branch_the_block_does_not_give():
    text = NO_SECTIONS + "  - id: x.d\n    block: direction\n    branches:\n      sideways:\n        - {id: x.s, then: {light_off: $light}}\n"
    _, probs = parse(text, "x")
    assert [(p.line, p.text) for p in probs] == [(12, "Direction has no “sideways” — it gives up, down or one end.")]


def test_words_unknown_name_filter_and_brackets():
    base = NO_SECTIONS + "words:\n  does: \"{text}\"\n"
    assert parse(base.replace("{text}", "{top} → {light}[ also {light|names}]"), "x")[1] == []
    _, probs = parse(base.replace("{text}", "{topp} on"), "x")
    assert (probs[0].line, probs[0].text, probs[0].suggestion) == (10, "There’s no setting “topp”. Did you mean top?", "top")
    _, probs = parse(base.replace("{text}", "{light|nmes}"), "x")
    assert probs[0].suggestion == "names" and probs[0].text.startswith("There’s no word filter “nmes”. Did you mean names?")
    assert parse(base.replace("{text}", "{top} [on"), "x")[1][0].text == "A “[” here has no “]” after it."
    assert parse(base.replace("{text}", "{top} on]"), "x")[1][0].text == "A “]” here has no “[” before it."
    assert parse(base.replace("{text}", "It’s {period}, {Period}"), "x")[1] == []


def test_period_words_read_the_period_inputs():
    r, probs = parse(STAIRS, "staircase")
    assert probs == [] and r.words["outcomes"]["down"]["did"].startswith("Stairs {pct@period} %")
    _, probs = parse(STAIRS.replace("{pct@period}", "{lvl@period}"), "staircase")
    assert probs[0].text.startswith("There’s no setting “lvl@period”.")


def test_default_that_does_not_fit():
    _, probs = parse(NO_SECTIONS.replace("{type: light}", "{type: percent, default: 120}"), "x")
    assert probs[0].text == "The default of “light” doesn’t fit: From 0 to 100 %."
    _, probs = parse(NO_SECTIONS.replace("{type: light}", "{type: percent, default: house.brightness.dusk}"), "x")
    assert probs[0].text == "There’s no house setting “brightness.dusk”."


def test_sections_in_declared_order():
    r = parse(STAIRS, "staircase")[0]
    got = [(s.title, [i.key for i in ins][:2]) for s, ins in form_sections(r)]
    assert got == [("Sensors", ["bottom", "top"]), ("The stairs", ["lights", "evening_pct"]),
                   ("Going down", ["down_lights", "down_evening_pct"])]
    assert r.sections[1] == Section("stairs", "The stairs", "evening and night, both directions")


def test_input_fields_parse():
    i = {x.key: x for x in parse(STAIRS, "staircase")[0].inputs}
    assert i["window_s"] == Input("window_s", "seconds", 30, "The other sensor within", section="sensors", least=1)
    assert i["down_lights"].optional and i["down_lights"].placeholder == "a light below"


def test_dump_writes_inputs_one_per_line():
    text = dump(parse(STAIRS, "staircase")[0])
    assert "  window_s:         {type: seconds, default: 30, label: The other sensor within, section: sensors, least: 1}" in text
    assert text.startswith("recipe: staircase\nname: Staircase\nversion: 2\nsections:\n")
    r = parse(CANVAS_FILE_TEXT_WITH_0_1_KEYS, "staircase")[0]
    assert "from: {recipe: staircase, version: 1}\n" in dump(r)
    assert parse(dump(r), "staircase")[0] == replace(r, text=dump(r))


def test_validate_value_uses_0_1_words():
    assert validate_value("seconds", -1, None) == "Can't be less than zero."
    assert validate_value("seconds", 0, 1) == "Can't be less than 1."
    assert validate_value("motion sensor", 3, None) == "Pick one from the list."
    assert validate_value("lights", ["light.a"], None) is None
    assert validate_value("on/off", "yes", None) == "On or off."
    assert KINDS["minutes"].field_kind == "number" and KINDS["notify targets"].field_kind == "entities"
