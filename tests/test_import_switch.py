"""Importing the old `mqtt_multi_button_switch` blueprint automations as Wall switches.

Shapes as the house's real configs have them (scrubbed): a leading space in one action topic,
payloads left at the blueprint's defaults, an off click on a payload whose button has no
toggle target, a 2-button switch (`single_up` / `single_down`) and custom brightness levels.
"""

from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import import_all, wall_switch_form
from custom_components.roomwise.model import Replaced

SWITCH = "someone/mqtt_multi_button_switch.yaml"
STAIRCASE_TOPIC = "zigbee2mqtt/Staircase Down Switch/action"
KITCHEN = ["light.kitchen_led", "light.fixture_counter_led", "light.table_light", "light.ceiling_light"]

STAIRCASE_DOWN_SWITCH_INPUTS = {
    "action_topic": " " + STAIRCASE_TOPIC,               # as one real config has it
    "button_3_toggle_target": {"entity_id": ["light.kitchen_led"]},
    "button_3_cycle_light": "light.kitchen_led",
    "button_3_cycle_direction": "input_boolean.kitchen_led_helper",
    "button_1_off_target": {"entity_id": KITCHEN},
    "button_1_off_payload": "single_left",
    "button_4_toggle_target": {"entity_id": ["light.staircase_led"]},
    "button_4_cycle_light": "light.staircase_led",
    "button_4_cycle_direction": "input_boolean.staircase_led_helper",
}
UTILITY_LOW, UTILITY_MEDIUM, UTILITY_FULL = 10, 40, 90
UTILITY_SWITCH_INPUTS = {
    "action_topic": "zigbee2mqtt/Utility Room Switch/action",
    "low_brightness_pct": UTILITY_LOW, "medium_brightness_pct": UTILITY_MEDIUM, "full_brightness_pct": UTILITY_FULL,
    "button_4_toggle_target": {"entity_id": ["light.utility_led"]},
    "button_4_cycle_light": "light.utility_led",
    "button_4_cycle_direction": "input_boolean.utility_room_led_helper",
}
WARDROBE_SWITCH_INPUTS = {                                # a 2-button switch
    "action_topic": "zigbee2mqtt/Wardrobe Switch/action",
    "button_1_single_payload": "single_up", "button_1_double_payload": "double_up",
    "button_2_single_payload": "single_down", "button_2_double_payload": "double_down",
    "button_2_toggle_target": {"entity_id": ["light.wardrobe_led"]},
    "button_2_cycle_light": "light.wardrobe_led",
    "button_2_cycle_direction": "input_boolean.wardrobe_led_helper",
}
TOPICS = {"zigbee2mqtt/Utility Room Switch/action": "dev2"}

STAIRCASE_DOWN_SWITCH_CONFIG = {"id": "1000000000201", "alias": "Staircase Down Switch", "mode": "queued",
                                "use_blueprint": {"path": SWITCH, "input": STAIRCASE_DOWN_SWITCH_INPUTS}}
ENTITY_OF = {"1000000000201": "automation.staircase_down_switch"}


def AREA_OF(entities):
    return "staircase" if "light.staircase_led" in entities else None


def EXPAND(target):
    ids = target.get("entity_id") or []
    return [ids] if isinstance(ids, str) else list(ids)


def test_import_staircase_down_switch_parity():
    form, over, seed = wall_switch_form(STAIRCASE_DOWN_SWITCH_INPUTS, {"zigbee2mqtt/Staircase Down Switch/action": "dev1"}, {"input_boolean.staircase_led_helper": "on"}, HouseSettings())
    b = form["buttons"]
    assert b["dev1|Top left"]["single"] == {"do": "off", "targets": ["light.kitchen_led", "light.fixture_counter_led", "light.table_light", "light.ceiling_light"]}
    assert b["dev1|Bottom right"]["single"] == {"do": "toggle", "targets": ["light.staircase_led"]}
    assert b["dev1|Bottom right"]["double"] == {"do": "step", "light": "light.staircase_led"}
    assert seed == {"light.staircase_led": {"step": None, "up": True}} and over == {"steps": [5, 50, 100]}


def test_import_custom_brightness_levels():
    _, over, _ = wall_switch_form(UTILITY_SWITCH_INPUTS, TOPICS, {}, HouseSettings())
    assert over == {"steps": [UTILITY_LOW, UTILITY_MEDIUM, UTILITY_FULL]}


def test_import_all_carries_the_seed():
    (imp,) = import_all([STAIRCASE_DOWN_SWITCH_CONFIG], ENTITY_OF, AREA_OF, EXPAND, HouseSettings(), {"zigbee2mqtt/Staircase Down Switch/action": "dev1"}, {"input_boolean.staircase_led_helper": "on"})
    assert imp.seed["lights"] == {"light.staircase_led": {"step": None, "up": True}}


def test_all_four_buttons_in_the_blueprints_order():
    form, _, _ = wall_switch_form(STAIRCASE_DOWN_SWITCH_INPUTS, {STAIRCASE_TOPIC: "dev1"}, {}, HouseSettings())
    assert list(form["buttons"]) == ["dev1|Top left", "dev1|Top right", "dev1|Bottom left", "dev1|Bottom right"]
    assert form["buttons"]["dev1|Top right"] == {"single": {"do": None, "targets": []}, "double": {"do": None, "targets": []}}
    assert form["buttons"]["dev1|Top left"]["double"] == {"do": None, "targets": []}   # double_left: no cycle light
    assert form["buttons"]["dev1|Bottom left"] == {"single": {"do": "toggle", "targets": ["light.kitchen_led"]},
                                                   "double": {"do": "step", "light": "light.kitchen_led"}}
    assert form["devices"] == [{"device_id": "dev1", "topic": STAIRCASE_TOPIC}]       # the space is gone
    assert (form["steps"], form["start_low"], form["lights"]) == (None, None, {})


def test_topic_kept_when_no_device_is_known():
    form, _, _ = wall_switch_form(STAIRCASE_DOWN_SWITCH_INPUTS, {}, {}, HouseSettings())
    assert form["devices"] == [{"device_id": None, "topic": STAIRCASE_TOPIC}]
    assert f"{STAIRCASE_TOPIC}|Bottom right" in form["buttons"]


def test_two_button_switch_has_two_buttons():
    form, _, seed = wall_switch_form(WARDROBE_SWITCH_INPUTS, {}, {"input_boolean.wardrobe_led_helper": "off"}, HouseSettings())
    t = "zigbee2mqtt/Wardrobe Switch/action"
    assert list(form["buttons"]) == [f"{t}|Top", f"{t}|Bottom"]
    assert form["buttons"][f"{t}|Bottom"]["double"] == {"do": "step", "light": "light.wardrobe_led"}
    assert seed == {"light.wardrobe_led": {"step": None, "up": False}}                 # helper off: going down


def test_a_helper_whose_state_is_unknown_seeds_nothing():
    _, _, seed = wall_switch_form(STAIRCASE_DOWN_SWITCH_INPUTS, {}, {"input_boolean.staircase_led_helper": "unavailable"},
                                  HouseSettings())
    assert seed == {}


def test_the_blueprints_first_match_wins():
    inputs = {"action_topic": "z/S/action",
              "button_1_toggle_target": {"entity_id": ["light.a"]},
              "button_2_on_payload": "single_left", "button_2_on_target": {"entity_id": ["light.b"]},
              "button_2_off_payload": "double_right", "button_2_off_target": {"entity_id": ["light.c"]}}
    form, over, _ = wall_switch_form(inputs, {"z/S/action": "d"}, {}, HouseSettings())
    assert form["buttons"]["d|Top left"]["single"] == {"do": "toggle", "targets": ["light.a"]}   # not light.b on
    assert form["buttons"]["d|Top right"]["double"] == {"do": "off", "targets": ["light.c"]}
    assert over == {}                                         # no brightness cycle: no steps of its own


def test_steps_equal_to_the_house_are_not_its_own():
    house = HouseSettings(steps=(5, 50, 100))
    _, over, _ = wall_switch_form(STAIRCASE_DOWN_SWITCH_INPUTS, {}, {}, house)
    assert over == {}


def test_import_all_makes_a_switched_off_wall_switch():
    (imp,) = import_all([STAIRCASE_DOWN_SWITCH_CONFIG], ENTITY_OF, AREA_OF, EXPAND, HouseSettings(), {}, {})
    a = imp.automation
    assert (a.name, a.area_id, a.enabled, a.recipe.id) == ("Staircase down switch", "staircase", False, "wall_switch")
    assert a.replaces == (Replaced("automation", "automation.staircase_down_switch", "Staircase Down Switch"),)
    assert a.overrides == {"steps": [5, 50, 100]} and imp.ignored_inputs == () and imp.seed == {}


def test_import_all_expands_targets():
    config = {**STAIRCASE_DOWN_SWITCH_CONFIG, "use_blueprint": {"path": SWITCH, "input": {
        **STAIRCASE_DOWN_SWITCH_INPUTS, "button_1_off_target": {"area_id": "kitchen"}}}}
    (imp,) = import_all([config], ENTITY_OF, AREA_OF, lambda t: KITCHEN if t.get("area_id") else EXPAND(t),
                        HouseSettings(), {STAIRCASE_TOPIC: "dev1"}, {})
    assert imp.automation.recipe.form["buttons"]["dev1|Top left"]["single"] == {"do": "off", "targets": KITCHEN}
