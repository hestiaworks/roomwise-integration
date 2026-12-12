"""A recipe file's words: its sentence, line, tile, outcome words; the engine speaking them."""

from __future__ import annotations

from custom_components.roomwise import blocks, sentence
from custom_components.roomwise.blocks.base import Ctx, Outcome, Result
from custom_components.roomwise.blocks.direction import _named
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse
from custom_components.roomwise.recipes.words import does, line, outcome_words, tile

from .blocktest import T0, off, on
from .test_recipe_compile import FORM, MINI, recipe


class EchoWords:
    """Outcome "go" on its trigger; nothing of its own to say."""

    kind = "echo_words"
    outcomes = ("go",)

    def watches(self, settings):
        return frozenset()

    def step(self, settings, memory, inp, ctx):
        return Result(memory, outcomes=(Outcome("go"),) if inp.kind == "trigger" else ())

    def live(self, settings, memory, ctx):
        return {"live": "", "live_sub": ""}


blocks.register(EchoWords())

NAMES = {"light.hall_led": "Hall LED", "light.b": "Porch Light", "binary_sensor.a": "Hall motion",
         "light.a": "Light A", "light.kitchen_led": "Kitchen LED"}

MINI_DIR = recipe("""\
recipe: mini_dir
name: Mini direction
inputs:
  bottom:           {type: motion sensor}
  top:              {type: motion sensor}
  lights:           {type: lights, default: []}
  evening_pct:      {type: percent, default: house.brightness.evening}
  night_pct:        {type: percent, default: house.brightness.night}
  down_lights:      {type: lights, default: []}
  down_evening_pct: {type: percent, default: 60}
  down_night_pct:   {type: percent, default: 40}
  off_after_s:      {type: seconds, default: 10}
  one_end_s:        {type: seconds, default: 20}
  down_for_s:       {type: seconds, default: 180}
steps:
  - {id: dir.when, when: [{sensor: $bottom, only_if: $bottom}, {sensor: $top, only_if: $top}]}
  - id: dir.direction
    block: direction
    with: {a: $bottom, b: $top, window_s: 30}
    words_for: [evening, night]
    branches:
      down: [{id: dir.down, then: {light_on: $down_lights, for: $down_for_s}, only_if: $down_lights}]
words:
  outcomes:
    up: {did: "Stairs {pct@period} %", say: {so: "{Period}, so the stairs went to {pct@period} %.", light: ["Stairs {pct@period} %", "off {off_after_s} after"]}}
    down: {did: "Stairs {pct@period} %[, {down_lights} {down_pct@period} % for {down_for_s}]"}
    one_end: {did: "One end only · stairs lit {one_end_s}"}
""", "mini_dir")

FORM_DIR = {"bottom": "binary_sensor.bottom", "top": "binary_sensor.top", "lights": ["light.stairs"],
            "down_lights": ["light.kitchen_led"]}

ECHO_WORDS_FILE = recipe("""\
recipe: echo
name: Echo
inputs:
  sensor: {type: motion sensor}
  light:  {type: light}
steps:
  - {id: echo.when, when: [{sensor: $sensor, to: "on"}]}
  - id: echo.block
    block: echo_words
    branches:
      go: [{id: echo.on, then: {light_on: $light}}]
words:
  outcomes:
    go: {say: "It’s {period}, so {light} went on."}
""", "echo")

ECHO_WORDS = Automation(id="a_echo_words", name="Echo words", enabled=True,
                        rows=build_rows(ECHO_WORDS_FILE, {"sensor": "binary_sensor.a", "light": "light.a"}, HouseSettings()))
RUN = RunState.empty()


def ctx(period, now=T0):
    return Ctx(now=now, period=period, states={}, house=HouseSettings(), names=NAMES)


MINI_NO_WORDS = parse(MINI.text.split("words:")[0], "mini")[0]


def auto_of(r):
    return Automation(id=r.id, name=r.name)


# --- The plan's tests ---------------------------------------------------------------------------

def test_words_brackets_and_filters():
    assert line(MINI, {**FORM, "extra": []}, NAMES) == "Someone seen → Hall LED · off after *60 s*"
    assert line(MINI, {**FORM, "extra": ["light.b"]}, NAMES) == "Someone seen → Hall LED · off after *60 s* · also *Porch Light*"
    assert [p.cls for p in tile(MINI)][:2] == ["w", "chip ph"]


def test_outcome_words_per_period():
    w = outcome_words(MINI_DIR, FORM_DIR, HouseSettings(), MINI_DIR.steps[-1])
    # entities stay `{entity_id}` (as 0.1's staircase wrote them); Direction reads them as names
    assert w["down"]["night"]["did"] == "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"
    assert _named(w["down"]["night"]["did"], ctx("night")) == "Stairs 10 %, Kitchen LED 40 % for 3 min"


def test_branch_sentence_from_words_in_engine():
    eff = handle(ECHO_WORDS, ECHO_WORDS.rows, RUN, EngineInput("state", entity="binary_sensor.a", old=off(), new=on()),
                 ctx("night"))
    assert eff.log[-1].sentence == "It’s night, so Light A went on."


def test_no_does_writes_a_plain_one():
    assert does(MINI_NO_WORDS, FORM, NAMES) == sentence.generic(
        auto_of(MINI_NO_WORDS), build_rows(MINI_NO_WORDS, FORM, HouseSettings()), NAMES)[0]


# --- More ---------------------------------------------------------------------------------------

def test_does_parts():
    got = [(p.text, p.cls) for p in does(MINI, {**FORM, "extra": ["light.b"]}, NAMES)]
    assert got == [("While", "w"), ("Hall motion", "chip sn"), ("sees someone →", "w"), ("Hall LED", "chip lt"),
                   ("on · off after", "w"), ("60 s", "chip num"), ("· also", "w"), ("Porch Light", "chip lt")]
    empty = [(p.text, p.cls) for p in does(MINI, {}, NAMES)]
    assert empty[:4] == [("While", "w"), ("Pick a sensor", "chip ph"), ("sees someone →", "w"), ("Pick a light", "chip ph")]


def test_tile_shows_the_optional_part_with_placeholders():
    assert [(p.text, p.cls) for p in tile(MINI)] == [
        ("While", "w"), ("Pick a sensor", "chip ph"), ("sees someone →", "w"), ("Pick a light", "chip ph"),
        ("on · off after", "w"), ("60 s", "chip num"), ("· also", "w"), ("Pick a light", "chip ph")]


def test_seconds_read_as_minutes_from_two():
    assert line(MINI, {**FORM, "off_s": 180}, NAMES) == "Someone seen → Hall LED · off after *3 min*"
    assert line(MINI, {**FORM, "off_s": 90}, NAMES) == "Someone seen → Hall LED · off after *90 s*"


def test_no_line_reads_does_and_no_words_reads_generic():
    r = parse(MINI.text.replace("  line:", "  #line:"), "mini")[0]
    assert line(r, FORM, NAMES) == "While Hall motion sees someone → Hall LED on · off after 60 s"
    assert line(MINI_NO_WORDS, FORM, NAMES) == sentence.generic(
        auto_of(MINI_NO_WORDS), build_rows(MINI_NO_WORDS, FORM, HouseSettings()), NAMES)[1]


def test_direction_gets_0_1_did_and_say():
    rows = build_rows(MINI_DIR, FORM_DIR, HouseSettings())
    s = rows[1].settings
    assert s["did"] == {"up": {"evening": "Stairs 30 %", "night": "Stairs 10 %"},
                        "down": {"evening": "Stairs 30 %, {light.kitchen_led} 60 % for 3 min",
                                 "night": "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"},
                        "one_end": "One end only · stairs lit 20 s"}
    assert s["say"] == {"up": {p: {"so": f"{p.capitalize()}, so the stairs went to {pct} %.",
                                   "light": [f"Stairs {pct} %", "off 10 s after"]}
                               for p, pct in (("evening", 30), ("night", 10))}}
    assert "words" not in s
    no_down = build_rows(MINI_DIR, {**FORM_DIR, "down_lights": []}, HouseSettings())[1].settings
    assert no_down["did"]["down"]["night"] == "Stairs 10 %"


def test_other_blocks_get_words_per_period():
    s = ECHO_WORDS.rows[1].settings
    assert s["words"] == {"go": {p: {"say": f"It’s {p}, so {{light.a}} went on."} for p in ("day", "evening", "night")}}


def test_branch_stopped_by_its_if_says_nothing():
    r = recipe(ECHO_WORDS_FILE.text.replace("go: [{id: echo.on,", "go: [{id: echo.if, if: {period: day}}, {id: echo.on,"),
               "echo")
    a = Automation(id="a", name="A", enabled=True, rows=build_rows(r, {"sensor": "binary_sensor.a", "light": "light.a"},
                                                                    HouseSettings()))
    eff = handle(a, a.rows, RUN, EngineInput("state", entity="binary_sensor.a", old=off(), new=on()), ctx("night"))
    assert all("went on" not in x.sentence for x in eff.log)


# --- What the Library's files need (Tasks 5–6) --------------------------------------------------

ELSE = recipe("""\
recipe: else
name: Else
inputs:
  lights: {type: lights, default: []}
  down:   {type: lights, default: []}
  off_s:  {type: seconds, default: house.off_after_s}
steps:
  - {id: else.then, then: {light_on: $lights}}
words:
  does: "{lights|chip:lt} on[ · also {down|chips:lt}| · alone] · off after {off_s|seconds|chip:num}"
  line: "[{down|names} too{lights|hide}|just the lights]"
""", "else")


def test_bracket_else_and_hide():
    assert line(ELSE, {"lights": ["light.a"], "down": ["light.b"]}, NAMES) == "Porch Light too"
    assert line(ELSE, {"lights": ["light.a"]}, NAMES) == "just the lights"
    assert line(ELSE, {"down": ["light.b"]}, NAMES) == "just the lights"


def test_filter_chips_and_a_house_linked_value_read_with_the_house_default():
    got = [(p.text, p.cls) for p in does(ELSE, {"lights": ["light.a", "light.hall_led"]}, NAMES)]
    assert got == [("Light A, Hall LED", "chip lt"), ("on · alone · off after", "w"), ("60 s", "chip num")]
    got = [(p.text, p.cls) for p in does(ELSE, {"down": ["light.b", "light.a"]}, NAMES)]
    # a filter with nothing to show leaves the input's "Pick …" chip
    assert got[:4] == [("Pick a light", "chip ph"), ("on · also", "w"), ("Porch Light", "chip lt"), ("Light A", "chip lt")]
    # the tile shows the first of `[ … | … ]`
    assert [p.text for p in tile(ELSE)][1] == "on · also"
