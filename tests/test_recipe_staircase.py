"""The Staircase recipe: its form, its rows as drawn, its words, and the old automation's import."""

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import import_all, staircase_form
from custom_components.roomwise.model import Action, Condition, Replaced, Trigger
from custom_components.roomwise.recipes import RECIPES, effective_form, new_from_recipe, rows_of
from custom_components.roomwise.sentence import row_parts
from custom_components.roomwise.view import quick

from .stairs import v3

BOTTOM = "binary_sensor.fixture_stairs_low_presence"
BOTTOM_M = "sensor.fixture_stairs_low_distance"
TOP = "binary_sensor.fixture_hall_presence"
STAIRS = ["light.staircase_led", "light.fixture_rail_led"]
KITCHEN = "light.kitchen_led"
ENTRYWAY = "binary_sensor.entryway_motion_sensor_presence"
NAMES = {BOTTOM: "Staircase Down Motion Sensor", TOP: "Hallway Motion Sensor", KITCHEN: "Kitchen LED",
         "light.staircase_led": "Staircase LED", "light.fixture_rail_led": "Handrail LED",
         ENTRYWAY: "Entryway Motion Sensor"}

# 0.2's form, read as version 3 reads it (`stairs.v3`: lights by time of day)
FORM_0_2 = {"bottom": BOTTOM, "top": TOP, "bottom_distance": BOTTOM_M, "lights": STAIRS, "down_lights": [KITCHEN]}
FORM = v3(FORM_0_2)
STAIRCASE = new_from_recipe("staircase", "staircase", FORM, "Staircase lights")
R = RECIPES["staircase"]


def _rows(form=None, house=HouseSettings()):
    return {r.id: r for r in R.build({**STAIRCASE.recipe.form, **v3({**FORM_0_2, **(form or {})})}, house)}


def _branch(rows, outcome):
    return {r.id: r for r in rows["stairs.direction"].branches[outcome]}


def test_form_defaults():
    # 0.3: lights by time of day with a level per light; the four levels went into them
    assert {f.key: f.default for f in R.fields} == {
        "bottom": None, "top": None, "bottom_distance": None, "max_m": 2.6,
        "top_distance": None, "top_max_m": 1.5,  # 0.2: the top sensor's limit (Task 9)
        "window_s": 30, "lights": {},
        "off_after_s": 10, "one_end_s": 20, "down_lights": {},
        "down_for_s": 180, "keep_on_while": None}


def test_template_row_ids_as_drawn():
    rows = rows_of(STAIRCASE, HouseSettings())
    assert [r.id for r in rows] == ["stairs.when", "stairs.if", "stairs.then", "stairs.direction"]
    assert {k: [r.id for r in v] for k, v in rows[3].branches.items()} == {
        "up": ["stairs.up"], "down": ["stairs.down", "stairs.down_stairs"], "one_end": ["stairs.one_end"]}


def test_when_is_either_sensor_turning_on_with_the_bottom_limit_for_the_words():
    # 0.2 (Task 9): the limit is the bottom trigger's own (0.1 kept it on the WHEN row)
    when = _rows()["stairs.when"]
    assert when.triggers == (Trigger("state", entity=BOTTOM, to="on", from_="off", within_m=2.6, distance=BOTTOM_M),
                             Trigger("state", entity=TOP, to="on", from_="off"))
    assert [p.text for p in row_parts(when, NAMES)] == [
        "Staircase Down Motion Sensor", "sees someone within", "2.6 m", "· or", "Hallway Motion Sensor", "does"]
    assert _rows({"max_m": 0})["stairs.when"].triggers[0].within_m is None          # 0 m: any distance


def test_if_evening_or_night():
    assert _rows()["stairs.if"].condition == Condition("period", periods=("evening", "night"))


def test_stairs_on_at_the_house_brightness_unless_set():
    rows = _rows()
    assert rows["stairs.then"].action == Action("light_on", tuple(STAIRS), {"evening": 30, "night": 10})
    house = HouseSettings(brightness={"day": 70, "evening": 25, "night": 5})
    assert _rows(house=house)["stairs.then"].action.brightness == {"evening": 25, "night": 5}
    assert _rows({"night_pct": 15})["stairs.then"].action.brightness == {"evening": 30, "night": 15}


def test_direction_settings():
    s = _rows()["stairs.direction"].settings
    assert (s["a"], s["b"], s["a_distance"], s["a_max_m"], s["window_s"]) == (BOTTOM, TOP, BOTTOM_M, 2.6, 30)


def test_branches():
    rows = _rows({"keep_on_while": ENTRYWAY})
    assert _branch(rows, "up")["stairs.up"].action == Action("light_off", tuple(STAIRS), after_s=10)
    down = _branch(rows, "down")
    assert down["stairs.down"].action == Action("light_on", (KITCHEN,), {"evening": 60, "night": 40},
                                                for_s=180, keep_on_while=ENTRYWAY)
    assert down["stairs.down_stairs"].action == Action("light_off", tuple(STAIRS), after_s=10)
    assert _branch(rows, "one_end")["stairs.one_end"].action == Action("light_off", tuple(STAIRS), after_s=20)


def test_every_command_holds():
    rows = _rows()
    acting = [rows["stairs.then"], *(r for v in rows["stairs.direction"].branches.values() for r in v)]
    assert all(r.settings.get("holds") is True for r in acting)


def test_no_down_light_still_lights_the_stairs():
    rows = _rows({"down_lights": []})
    assert [r.id for r in rows["stairs.direction"].branches["down"]] == ["stairs.down_stairs"]
    assert rows["stairs.then"].action.targets == tuple(STAIRS)


def test_trip_did_texts():
    did = _rows({"keep_on_while": ENTRYWAY})["stairs.direction"].settings["did"]
    assert did["up"] == {"evening": "Stairs 30 %", "night": "Stairs 10 %"}
    assert did["down"] == {"evening": "Stairs 30 %, {light.kitchen_led} 60 % for 3 min",
                           "night": "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"}
    assert did["one_end"] == "One end only · stairs lit 20 s"
    assert _rows({"down_lights": []})["stairs.direction"].settings["did"]["down"]["night"] == "Stairs 10 %"


def test_line_as_drawn():
    assert R.line(STAIRCASE.recipe.form, NAMES) == (
        "Evening and night: stairs + handrail on · going down also *Kitchen LED* for *3 min*")
    assert R.line({**STAIRCASE.recipe.form, "down_lights": []}, NAMES) == "Evening and night: stairs + handrail on"


def test_describe_as_drawn():
    parts = R.describe(STAIRCASE.recipe.form, NAMES)
    assert [(p.text, p.cls) for p in parts] == [
        ("Evening and night:", "w"), ("bottom", "chip sn"), ("or", "w"), ("top", "chip sn"),
        ("sensor sees someone →", "w"), ("Staircase LED", "chip lt"), ("Handrail LED", "chip lt"),
        ("on · going down also", "w"), ("Kitchen LED", "chip lt"), ("for", "w"), ("3 min", "chip num")]
    no_down = R.describe({**STAIRCASE.recipe.form, "down_lights": []}, NAMES)
    assert [p.text for p in no_down][-1] == "on"


def test_tile_as_drawn():
    assert [(p.text, p.cls) for p in R.tile()] == [
        ("Evening and night:", "w"), ("bottom sensor", "chip ph"), ("or", "w"), ("top sensor", "chip ph"),
        ("→", "w"), ("stair lights", "chip ph"), ("on · going down also", "w"), ("a light below", "chip ph"),
        ("for", "w"), ("3 min", "chip num")]


def test_effective_form_shows_the_house_brightness():
    # 0.3: a light with no level of its own keeps none in the form (the house's is read as it runs)
    form = effective_form(STAIRCASE, HouseSettings())
    assert "levels" not in form["lights"]["evening"] and "levels" not in form["lights"]["night"]
    assert [(q["field"], q["val"]) for q in quick(STAIRCASE, form, NAMES, HouseSettings())][:2] == [
        ("lights.evening", "30"), ("lights.night", "10")]


# --- importing the old "Staircase Down Light" ----------------------------------------------

STAIRCASE_DOWN_INPUTS = {
    "motion_entities": [BOTTOM],
    "distance_sensors": [BOTTOM_M],
    "occupancy_max_distance": 260,
    "distance_ranges": [{"name": "Stairs Step", "from": 100, "to": 200,
                         "evening_dimmable": ["light.staircase_led"], "night_dimmable": {"entity_id": STAIRS}}],
    "evening_dimmable_target": {"entity_id": ["light.staircase_led"]},
}


def test_staircase_form_from_the_old_automation():
    """The old automation's first sensor is the bottom, its second (if it has one) the top; with
    one sensor the top is left for the owner to pick. No entity id is built in."""
    form = staircase_form({**STAIRCASE_DOWN_INPUTS, "motion_entities": [BOTTOM, TOP]})
    assert {k: form[k] for k in ("bottom", "top", "bottom_distance", "max_m", "lights", "down_lights")} == {
        "bottom": BOTTOM, "top": TOP, "bottom_distance": BOTTOM_M, "max_m": 2.6, "down_lights": {},
        # 0.3: lights by time of day — the stairs in the evening and at night, at the house's levels
        "lights": {"day": {"regular": [], "dimmable": []}, "evening": {"regular": [], "dimmable": STAIRS},
                   "night": {"regular": [], "dimmable": STAIRS}}}
    assert staircase_form(STAIRCASE_DOWN_INPUTS)["top"] is None


def test_import_all_makes_the_ranged_motion_light_a_staircase():
    config = {"id": "1000000000301", "alias": "Staircase Down Light",
              "use_blueprint": {"path": "someone/motion_time_based_lights.yaml", "input": STAIRCASE_DOWN_INPUTS}}
    (imp,) = import_all([config], {"1000000000301": "automation.staircase_down_light"}, lambda _: "staircase",
                        lambda t: list(t.get("entity_id") or []), HouseSettings(), {}, {})
    a = imp.automation
    assert a.recipe.id == "staircase" and a.name == "Staircase lights" and not a.enabled
    assert a.recipe.form["top"] is None and a.area_id == "staircase"   # one sensor: the top is picked later
    assert a.replaces == (Replaced("automation", "automation.staircase_down_light", "Staircase Down Light"),)


def test_another_ranged_motion_light_stays_a_motion_light():
    config = {"id": "1000000000302", "alias": "Pantry Light",
              "use_blueprint": {"path": "someone/motion_time_based_lights.yaml", "input": STAIRCASE_DOWN_INPUTS}}
    (imp,) = import_all([config], {"1000000000302": "automation.pantry_light"}, lambda _: None,
                        lambda t: list(t.get("entity_id") or []), HouseSettings(), {}, {})
    assert imp.automation.recipe.id == "motion_light" and imp.automation.name == "Pantry light"
    assert imp.automation.recipe.form["ranges"][0]["name"] == "Stairs Step"


def test_staircase_alias_matches_ignoring_case_but_needs_its_ranges():
    def one(alias, inputs):
        config = {"id": "1000000000303", "alias": alias,
                  "use_blueprint": {"path": "someone/motion_time_based_lights.yaml", "input": inputs}}
        (imp,) = import_all([config], {"1000000000303": "automation.x"}, lambda _: None,
                            lambda t: list(t.get("entity_id") or []), HouseSettings(), {}, {})
        return imp.automation.recipe.id
    assert one("staircase down LIGHT", STAIRCASE_DOWN_INPUTS) == "staircase"
    no_ranges = {k: v for k, v in STAIRCASE_DOWN_INPUTS.items() if k != "distance_ranges"}
    assert one("Staircase Down Light", no_ranges) == "motion_light"


def test_activity_sentence_ends_as_drawn():
    say = _rows({"keep_on_while": ENTRYWAY})["stairs.direction"].settings["say"]
    assert say["down"]["night"]["so"] == ("It’s night, so the stairs and handrail went to 10 % and the "
                                          "{light.kitchen_led} to 40 % for 3 min, longer while "
                                          "{binary_sensor.entryway_motion_sensor_presence} sees someone.")
    assert say["up"]["night"]["so"] == "Night, so the stairs and handrail went to 10 % and off 10 s after."
    assert say["up"]["evening"]["so"] == "Evening, so the stairs and handrail went to 30 % and off 10 s after."
