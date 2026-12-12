"""The words language's general filters, kind words, repeated parts (`each:`) and test filters."""

from __future__ import annotations

import pytest

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.recipes import filters as F
from custom_components.roomwise.recipes.fileformat import parse
from custom_components.roomwise.recipes.filters import FILTERS, GENERAL_FILTERS, TEST_FILTERS, Answer
from custom_components.roomwise.recipes.kinds import kind_items, kind_words
from custom_components.roomwise.recipes.words import does, line, outcome_words

from .test_recipe_compile import recipe as _recipe

STEPS = "steps:\n  - {id: m.when, when: [{ha_start: true}]}\n"


def recipe(text: str, rid: str):
    """A mini recipe file; one that has no steps gets one that does nothing to the words."""
    return _recipe(text if "\nsteps:" in text else text.replace("\nwords:", "\n" + STEPS + "words:", 1), rid)

NAMES = {"light.hall_led": "Hall LED", "light.porch": "Porch", "light.a": "Light A",
         "sensor.hum": "Bath humidity", "dev1": "Hall switch"}
NAMES_WITH_AREAS = {**NAMES, "light.k1": "K1", "light.k2": "K2", "light.k3": "K3",
                    "area:light.k1": "Kitchen", "area:light.k2": "Kitchen", "area:light.k3": "Kitchen"}


def does_text(r, form, names=NAMES) -> str:
    return " ".join(p.text for p in does(r, form, names))


MINI = recipe("""\
recipe: mini_test
name: Mini test
inputs:
  by_hand: {type: on/off, default: true}
  rise:    {type: percent, default: 8}
  level:   {type: percent, default: 75}
words:
  does: "[By hand, or when{by_hand|hide}|When] it rises"
  line: "[{by_hand|is:false}When|By hand, or when] it rises[{rise|any:level} (auto)][{rise|not}{level|not} (never)]"
""", "mini_test")


def test_test_filter_decides_brackets():
    assert line(MINI, {"by_hand": False}, NAMES).startswith("When it rises")          # "[By hand, or when{by_hand|hide}|When] it rises"
    assert line(MINI, {"by_hand": True}, NAMES).startswith("By hand, or when it rises")
    assert does_text(MINI, {"by_hand": False}) == "When it rises"
    assert does_text(MINI, {"by_hand": True}) == "By hand, or when it rises"


def test_any_and_not_read_zero_as_off():
    assert line(MINI, {"by_hand": True}, NAMES) == "By hand, or when it rises (auto)"
    assert line(MINI, {"rise": 0}, NAMES) == "By hand, or when it rises (auto)"            # any:level — the level is on
    assert line(MINI, {"rise": 0, "level": 0}, NAMES) == "By hand, or when it rises (never)"


MINI_EV = recipe("""\
recipe: mini_ev
name: Mini event
inputs:
  start_event: {type: trigger, optional: true}
  light:       {type: light}
words:
  parts:
    light_turns: "the light {.to|map:off=goes off/on=comes on/*=changes}"
  line: "after [{start_event|items|pluck:entity|same:light}{start_event|items|each:light_turns}|{start_event}]"
""", "mini_ev")


def test_same_compares_inputs():
    assert line(MINI_EV, {"start_event": {"entity": "light.a", "to": "off"}, "light": "light.a"}, NAMES) == "after the light goes off"
    assert line(MINI_EV, {"start_event": {"entity": "light.porch", "to": "on"}, "light": "light.a"}, NAMES) == "after Porch comes on"
    assert line(MINI_EV, {"start_event": {"entity": "light.a"}, "light": "light.a"}, NAMES) == "after the light changes"


BUTTONS_INPUTS = """\
inputs:
  devices: {type: switches, default: []}
  buttons: {type: buttons, default: {}}
"""

MINI_BTN = recipe(f"""\
recipe: mini_btn
name: Mini buttons
{BUTTONS_INPUTS}words:
  parts:
    onoff: "{{.label|lower}}[{{.click|is:single|not}} {{.click}}]: {{.targets|area_names}} {{.do}}"
  line: "{{buttons|items|where:do=on,off|each:onoff}}"
  does: "Each button of {{devices}} [{{buttons|items|where:do=on,off|any}}→ {{buttons|items|where:do=on,off|each:onoff}}|→ nothing yet]"
""", "mini_btn")

TWO_BUTTONS = {
    "dev1|Top left": {"single": {"do": "off", "targets": ["light.k1", "light.k2", "light.k3"]},
                      "double": {"do": None, "targets": []}},
    "dev1|Bottom": {"single": {"do": "on", "targets": ["light.hall_led"]}},
}


def test_each_part_over_items():
    assert line(MINI_BTN, {"buttons": TWO_BUTTONS}, NAMES_WITH_AREAS) == "top left: kitchen lights off · bottom: Hall LED on"


def test_each_in_a_sentence_and_with_nothing():
    got = [(p.text, p.cls) for p in does(MINI_BTN, {"devices": [{"device_id": "dev1"}], "buttons": TWO_BUTTONS}, NAMES_WITH_AREAS)]
    assert got == [("Each button of", "w"), ("Hall switch", "chip sn"),
                   ("→ top left: kitchen lights off · bottom: Hall LED on", "w")]
    got = [(p.text, p.cls) for p in does(MINI_BTN, {}, NAMES)]
    assert got == [("Each button of", "w"), ("Pick a switch", "chip ph"), ("→ nothing yet", "w")]


def test_each_separator_and_once():
    r = recipe(f"""\
recipe: mini_once
name: Mini once
{BUTTONS_INPUTS}words:
  parts:
    what: "{{.targets|area_names}} {{.do}}"
  line: "[{{buttons|items|each:what/, }}] / [{{buttons|items|each:what/, /once}}]"
""", "mini_once")
    twice = {"dev1|A": {"single": {"do": "off", "targets": ["light.k1", "light.k2", "light.k3"]}},
             "dev1|B": {"single": {"do": "off", "targets": ["light.k3", "light.k2", "light.k1"]},
                        "long": {"do": "on", "targets": ["light.porch"]}}}
    assert line(r, {"buttons": twice}, NAMES_WITH_AREAS) == (
        "kitchen lights off, kitchen lights off, Porch on / kitchen lights off, Porch on")


MINI_TOGGLE = recipe(f"""\
recipe: mini_toggle
name: Mini toggle
{BUTTONS_INPUTS}words:
  does: "→ toggle {{buttons|items|where:do=toggle|pluck:targets|chips:lt}}"
  line: "{{buttons|count:button}}: {{buttons|items|where:do=toggle|pluck:targets|names}}"
""", "mini_toggle")

TOGGLES_TWICE = {"dev1|Top": {"single": {"do": "toggle", "targets": ["light.hall_led", "light.porch"]},
                              "double": {"do": "step", "light": "light.hall_led"}},
                 "dev1|Bottom": {"single": {"do": "toggle", "targets": ["light.porch"]}},
                 "dev1|Idle": {"single": {"do": None, "targets": []}}}


def test_where_pluck_unique():
    assert does_text(MINI_TOGGLE, {"buttons": TOGGLES_TWICE}) == "→ toggle Hall LED Porch"


def test_count_counts_a_map_by_its_entries():
    assert line(MINI_TOGGLE, {"buttons": TOGGLES_TWICE}, NAMES) == "3 buttons: Hall LED, Porch"
    assert line(MINI_TOGGLE, {}, NAMES) == "0 buttons: "


RENDER = recipe("""\
recipe: mini_render
name: Mini render
inputs:
  x: {type: text}
  p: {type: entities}
words:
  line: "{x}"
""", "mini_render")


def render(template: str, value) -> str:
    from dataclasses import replace

    r = replace(RENDER, words={"line": template})
    return line(r, {"x": value, "p": value}, NAMES)


def test_map_join_and_cap():
    assert render("{x|map:slow_start=slow at first/even=evenly}", "slow_start") == "slow at first"
    assert render("{p|and|cap}", ["evening", "night"]) == "Evening and night"


def test_map_unmapped():
    assert render("{x|map:even=evenly}", "hold_then_open") == "hold then open"
    assert render("{x|map:even=evenly/*=its own way}", "hold_then_open") == "hold then open"  # text says itself
    assert render("{x|map:even=evenly/*=its own way}", [[0, 0], [1, 100]]) == "its own way"   # `*`: no text
    assert render("{x|map:even=evenly/*=its own way}", "") == ""
    assert F.map_(None, {}, {}, "on=comes on/*=changes") == "changes"
    assert F.map_(None, {}, {}, "on=comes on") is None


def test_join():
    assert render("{p|join: + }", ["a", "b", "c"]) == "a + b + c"
    assert render("{p|join:, }", ["a"]) == "a"


def test_area_names():
    assert F.area_names(["light.k1", "light.k2", "light.k3"], {}, NAMES_WITH_AREAS) == "kitchen lights"
    assert F.area_names(["light.k1", "light.k2"], {}, NAMES_WITH_AREAS) == "K1, K2"
    assert F.area_names(["light.k1", "light.k2", "light.porch"], {}, NAMES_WITH_AREAS) == "K1, K2, Porch"


def test_where_and_pluck():
    recs = [{"do": "on", "targets": ["a", "b"]}, {"do": "off", "targets": ["b"]}, {"do": "toggle", "targets": ["c"]}]
    assert F.where(recs, {}, {}, "do=on,off") == recs[:2]
    assert F.pluck(recs, {}, {}, "targets") == ["a", "b", "c"]
    assert F.pluck([{"x": None}, {"x": "q"}], {}, {}, "x") == ["q"]
    assert F.where([{"dimmable": True}, {"dimmable": False}], {}, {}, "dimmable=false") == [{"dimmable": False}]


def test_test_filters():
    assert F.is_("off", {}, {}, "on,off") == Answer(True)
    assert F.is_(False, {}, {}, "false") == Answer(True)
    assert F.is_(None, {}, {}, "false") == Answer(False)
    assert F.not_(Answer(True), {}, {}) == Answer(False)
    assert F.not_(0, {}, {}) == Answer(True)
    assert F.not_(["a"], {}, {}) == Answer(False)
    assert F.any_([], {}, {}) == Answer(False)
    assert F.any_([], {"b": "x"}, {}, "a,b") == Answer(True)
    assert F.same(["light.a"], {"light": "light.a"}, {}, "light") == Answer(True)
    assert F.same([], {"light": None}, {}, "light") == Answer(True)
    assert F.same([], {"light": ""}, {}, "light") == Answer(False)
    assert F.same("x", {"y": "z"}, {}, "y") == Answer(False)
    assert TEST_FILTERS == frozenset({"is", "not", "same", "any"})


def test_general_filters_are_the_decided_set():
    assert GENERAL_FILTERS == frozenset(
        "names lower slug count minutes seconds text hide say ph or either chip chips num plural duration plus "
        "or_name name_or_count who lights_of how periods level items where pluck map join and cap area_names each "
        "is not same any".split())
    assert GENERAL_FILTERS <= set(FILTERS)


def test_kind_words():
    assert kind_words("action", {"kind": "addon_restart", "params": {"addon": "abcd1234_zigbee2mqtt"}}, {}) == "restart abcd1234_zigbee2mqtt"
    assert kind_words("switches", [{"topic": "zigbee2mqtt/Hall switch/action"}], {}) == "Hall switch"


def test_kind_words_each_kind():
    assert kind_words("action", {"kind": "turn_on", "targets": ["light.porch"]}, NAMES) == "turn on Porch"
    assert kind_words("action", None, NAMES) is None
    assert kind_words("switches", [{"device_id": "dev1"}], NAMES) == "Hall switch"
    assert kind_words("switches", [], NAMES) is None
    assert [(p.text, p.cls) for p in kind_words("covers", [{"entity": "cover.a"}, "cover.b"], {"cover.a": "Left"})] == [
        ("Left", "chip lt"), ("cover.b", "chip lt")]
    assert kind_words("covers", [], {}) is None
    assert kind_words("trigger", {"kind": "state", "entity": "light.porch", "to": "off"}, NAMES) == "Porch goes off"
    assert kind_words("trigger", {"kind": "state", "to": "on"}, NAMES) == "it comes on"
    assert kind_words("trigger", {"kind": "state", "entity": "sensor.x", "to": "wet"}, NAMES) == "sensor.x changes"
    assert kind_words("trigger", None, NAMES) is None
    assert kind_words("curve", "slow_start", {}) == "slow start"
    assert kind_words("curve", [[0, 0], [1, 100]], {}) == "own curve"
    assert kind_words("curve", "", {}) == ""
    assert kind_words("percent", 5, {}) is None


def test_kind_items():
    assert kind_items("buttons", TOGGLES_TWICE) == [
        {"label": "Top", "click": "single", "do": "toggle", "targets": ["light.hall_led", "light.porch"], "light": None},
        {"label": "Top", "click": "double", "do": "step", "targets": [], "light": "light.hall_led"},
        {"label": "Bottom", "click": "single", "do": "toggle", "targets": ["light.porch"], "light": None}]
    assert kind_items("covers", [{"entity": "cover.a", "variant": "gentle"}, "cover.b"]) == [
        {"entity": "cover.a", "variant": "gentle"}, {"entity": "cover.b", "variant": None}]
    assert kind_items("trigger", {"kind": "state", "entity": "light.a", "to": "off"}) == [{"entity": "light.a", "to": "off"}]
    assert kind_items("trigger", None) == []
    lights = {"day": {"regular": ["light.a"], "dimmable": []},
              "night": {"regular": [], "dimmable": ["light.porch", "light.hall_led"], "levels": {"light.porch": 5}}}
    assert kind_items("lights by time of day", lights) == [
        {"period": "day", "light": "light.a", "level": None, "dimmable": False},
        {"period": "night", "light": "light.porch", "level": 5, "dimmable": True},
        {"period": "night", "light": "light.hall_led", "level": None, "dimmable": True}]
    assert kind_items("lights", ["light.a"]) == ["light.a"]
    assert kind_items("lights", None) == []


MINI_KINDS = recipe("""\
recipe: mini_kinds
name: Mini kinds
inputs:
  devices: {type: switches, default: []}
  action:  {type: action}
  covers:  {type: covers, default: []}
  curve:   {type: curve, default: slow_start}
words:
  does: "{devices} → {action} · {covers} {curve}"
  line: "{devices}: [{action}|nothing yet] · {covers} · {curve}"
""", "mini_kinds")


def test_kind_words_in_sentences():
    form = {"devices": [{"device_id": "dev1"}], "action": {"kind": "turn_on", "targets": ["light.porch"]},
            "covers": [{"entity": "cover.a"}, {"entity": "cover.b"}], "curve": "hold_then_open"}
    assert [(p.text, p.cls) for p in does(MINI_KINDS, form, NAMES)] == [
        ("Hall switch", "chip sn"), ("→", "w"), ("turn on Porch", "chip lt"), ("·", "w"),
        ("cover.a", "chip lt"), ("cover.b", "chip lt"), ("hold then open", "w")]
    assert line(MINI_KINDS, form, NAMES) == "Hall switch: turn on Porch · cover.a, cover.b · hold then open"
    assert [(p.text, p.cls) for p in does(MINI_KINDS, {}, NAMES)][:3] == [
        ("Pick a switch", "chip ph"), ("→", "w"), ("Pick one", "chip ph")]
    assert line(MINI_KINDS, {}, NAMES) == "Pick a switch: nothing yet · Pick curtains · slow start"


MINI_TABLE = recipe("""\
recipe: mini_table
name: Mini table
inputs:
  bottom: {type: motion sensor}
  top:    {type: motion sensor}
  lights: {type: lights by time of day, default: {}, per_light: true}
steps:
  - {id: t.when, when: [{sensor: $bottom}, {sensor: $top}]}
  - id: t.direction
    block: direction
    with: {a: $bottom, b: $top, window_s: 30}
    words_for: [evening, night]
words:
  outcomes:
    up: {did: "Stairs {lights|level:@period} %"}
""", "mini_table")
FORM = {"bottom": "binary_sensor.b", "top": "binary_sensor.t",
        "lights": {"evening": {"regular": [], "dimmable": ["light.porch"], "levels": {"light.porch": 30}},
                   "night": {"regular": [], "dimmable": ["light.porch"], "levels": {"light.porch": 5}}}}
STEP = next(s for s in MINI_TABLE.steps if s.get("block") == "direction")


def test_period_in_filter_arg():
    assert outcome_words(MINI_TABLE, FORM, HouseSettings(), STEP)["up"]["night"]["did"] == "Stairs 5 %"


def _problems(words: str) -> list[str]:
    r, probs = parse(f"""\
recipe: bad_words
name: Bad words
inputs:
  buttons: {{type: buttons, default: {{}}}}
steps:
  - {{id: m.when, when: [{{ha_start: true}}]}}
words:
{words}""", "bad_words")
    return [p.text for p in probs]


@pytest.mark.parametrize(("words", "problem"), [
    ('  line: "{buttons|items|each:onof}"\n  parts:\n    onoff: "{.do}"\n',
     "There’s no part “onof” under parts:. Did you mean onoff?"),
    ('  line: "{.do}"\n', "“{.do}” is a field of each:’s records: it can only be in a part (under parts:)."),
    ('  line: "{buttons|wher:do=on}"\n', "There’s no word filter “wher”. Did you mean where?"),
    ('  parts: "{.do}"\n', "parts: is a name for each part and its words: {name: \"…\"}."),
])
def test_words_checks(words, problem):
    assert any(p.startswith(problem) for p in _problems(words)), _problems(words)


def test_parts_may_use_fields_and_inputs():
    assert _problems('  parts:\n    p: "{.label|lower} of {buttons|count}"\n  line: "{buttons|items|each:p}"\n') == []


# --- Task 7: the Library says its words with general filters only ----------------------------

def filter_names(words) -> set[str]:
    """Every filter a recipe's words use."""
    import re

    out: set[str] = set()

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str):
            for m in re.finditer(r"\{([^{}]*)\}", v):
                out.update(f.partition(":")[0].strip() for f in m.group(1).split("|")[1:])

    walk(dict(words or {}))
    return out


def test_only_general_filters():
    from custom_components.roomwise.recipes import kinds_buttons

    assert set(FILTERS) == GENERAL_FILTERS
    assert not {"line", "does", "named", "switch_name"} & set(dir(kinds_buttons))


def test_every_library_file_uses_general_filters_only():
    from custom_components.roomwise.recipes import LIBRARY, ensure_library

    ensure_library()
    assert LIBRARY
    for rid, r in LIBRARY.items():
        assert filter_names(r.words) <= GENERAL_FILTERS, rid
