"""Import from Home Assistant at any time: every automation with what it becomes; the ones picked
arrive switched off, their old ones keep running."""

from __future__ import annotations

import pytest
import yaml
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roomwise.importer import Candidate, own_steps, survey
from custom_components.roomwise.store import migrate_1_1

from .blocktest import T0
from .conftest import fire_time, start
from .test_appliance_cycle_import import WASHER_ENTRY, appliance_cycle, washer_entry  # noqa: F401 - fixtures

MOTION = "someone/motion_time_based_lights.yaml"
IDS = {"hallway": "1000000000301", "blinds": "1000000000302", "stairs": "1000000000007",
       "template": "1000000000303", "delay": "1000000000304", "choose": "1000000000305", "noid": None}
HALLWAY_ID, BLINDS_ID = IDS["hallway"], IDS["blinds"]

MORNING_BLINDS = {"id": BLINDS_ID, "alias": "Morning blinds",
                  "triggers": [{"trigger": "time", "at": "07:30:00"}],
                  "actions": [{"action": "cover.open_cover", "target": {"entity_id": "cover.bedroom_blinds"}}]}

CONFIGS = [
    {"id": HALLWAY_ID, "alias": "Hallway motion light",
     "use_blueprint": {"path": MOTION, "input": {"motion_entities": ["binary_sensor.fixture_hall_presence"],
                                                 "night_dimmable_target": {"entity_id": ["light.hallway_led"]}}}},
    MORNING_BLINDS,
    {"id": IDS["stairs"], "alias": "Staircase Down Light",
     "use_blueprint": {"path": MOTION, "input": {"motion_entities": ["binary_sensor.stairs"]}}},
    {"id": IDS["template"], "alias": "Template thing",
     "triggers": [{"trigger": "state", "entity_id": "binary_sensor.door", "to": "on"}],
     "conditions": [{"condition": "template", "value_template": "{{ true }}"}],
     "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.hallway_led"}}]},
    {"id": IDS["delay"], "alias": "With a delay",
     "triggers": [{"trigger": "state", "entity_id": "binary_sensor.door", "to": "on"}],
     "actions": [{"delay": "00:00:05"}, {"action": "light.turn_off", "target": {"entity_id": "light.hallway_led"}}]},
    {"id": IDS["choose"], "alias": "Choosy",
     "triggers": [{"trigger": "state", "entity_id": "binary_sensor.door", "to": "on"}],
     "actions": [{"choose": []}]},
    {"alias": "No id",
     "triggers": [{"trigger": "state", "entity_id": "binary_sensor.door", "to": "on"}],
     "actions": [{"action": "light.turn_off", "target": {"entity_id": "light.hallway_led"}}]},
]
ENTITY_OF = {HALLWAY_ID: "automation.hallway_motion_light", BLINDS_ID: "automation.morning_blinds",
             IDS["stairs"]: "automation.staircase_down_light", IDS["template"]: "automation.template_thing",
             IDS["delay"]: "automation.with_a_delay", IDS["choose"]: "automation.choosy"}
AREAS = {"cover.bedroom_blinds": "bedroom", "light.hallway_led": "hallway"}
AREA_NAMES = {"bedroom": "Bedroom", "hallway": "Hallway"}


def AREA_OF(ids):  # noqa: N802 - a constant-like stand-in
    found = [AREAS[i] for i in ids if i in AREAS]
    return found[0] if found else None


def EXPAND(target):  # noqa: N802
    ids = target.get("entity_id") or []
    return [ids] if isinstance(ids, str) else list(ids)


def _survey(imported=None):
    from zoneinfo import ZoneInfo

    return {x.alias: x for x in survey(CONFIGS, ENTITY_OF, AREA_OF, EXPAND, imported or {},
                                       area_name=AREA_NAMES.get, tz=ZoneInfo("Europe/Kyiv"))}


# --- pure -----------------------------------------------------------------------------------------

def test_survey_kinds_as_drawn():
    c = _survey({"1000000000007": ("Staircase", T0)})
    assert (c["Hallway motion light"].becomes, c["Hallway motion light"].recipe) == ("recipe", "motion_light")
    assert c["Hallway motion light"].note == "blueprint: motion light · Hallway"
    assert c["Morning blinds"].becomes == "own" and c["Morning blinds"].note == "time 07:30 → cover open · Bedroom"
    assert c["Staircase Down Light"].becomes == "already" and c["Staircase Down Light"].note == "imported on 11 Dec as “Staircase”"
    assert (c["Template thing"].becomes, c["Template thing"].why) == ("unreadable", "a template condition Roomwise can’t read")
    assert c["With a delay"].why == "a delay between steps" and c["Choosy"].why == "a choose block"
    assert c["No id"].becomes == "unreadable"
    assert isinstance(c["Morning blinds"], Candidate) and c["Morning blinds"].area_id == "bedroom"


def test_own_steps_rows():
    rows = own_steps(MORNING_BLINDS, EXPAND)
    assert [r.kind for r in rows] == ["when", "then"] and rows[0].triggers[0].at == "07:30"
    assert rows[1].action.kind == "service" and rows[1].action.params == {"service": "cover.open_cover"}
    assert rows[1].action.targets == ("cover.bedroom_blinds",)


def test_own_steps_understands_what_0_1_rows_hold():
    config = {"triggers": [{"trigger": "state", "entity_id": ["binary_sensor.a", "binary_sensor.b"], "to": "on",
                            "for": {"minutes": 2}},
                           {"trigger": "homeassistant", "event": "start"}],
              "conditions": [{"condition": "state", "entity_id": "input_boolean.guest", "state": "off"},
                             {"condition": "and", "conditions": [
                                 {"condition": "numeric_state", "entity_id": "sensor.lux", "below": 20}]}],
              "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.a"}, "data": {"brightness_pct": 40}},
                          {"action": "homeassistant.toggle", "target": {"entity_id": "switch.fan"}},
                          {"action": "notify.mobile_app_phone", "data": {"message": "Hi"}},
                          {"action": "select.select_option", "target": {"entity_id": "select.meter"},
                           "data": {"option": "Peak"}}]}
    rows = own_steps(config, EXPAND)
    assert [r.kind for r in rows] == ["when", "if", "if", "then", "then", "then", "then"]
    t = rows[0].triggers
    assert [(x.kind, x.entity, x.for_s) for x in t] == [("state", "binary_sensor.a", 120), ("state", "binary_sensor.b", 120),
                                                        ("ha_start", None, None)]
    assert (rows[1].condition.kind, rows[1].condition.is_) == ("state", "off")
    assert (rows[2].condition.kind, rows[2].condition.below) == ("numeric", 20)
    assert [(r.action.kind, r.action.targets) for r in rows[3:]] == [
        ("light_on", ("light.a",)), ("toggle", ("switch.fan",)), ("notify", ("notify.mobile_app_phone",)),
        ("select", ("select.meter",))]
    assert rows[3].action.brightness == 40 and rows[6].action.params == {"option": "Peak"}


@pytest.mark.parametrize(("config", "why"), [
    ({"triggers": [{"trigger": "sun", "event": "sunset"}], "actions": []}, "a sun trigger Roomwise can’t read"),
    ({"triggers": [{"trigger": "time", "at": "07:00"}], "conditions": [{"condition": "time", "after": "07:00"}],
      "actions": [{"action": "light.turn_off", "target": {"entity_id": "light.a"}}]}, "a time condition Roomwise can’t read"),
    ({"triggers": [{"trigger": "time", "at": "07:00"}], "conditions": [{"condition": "or", "conditions": []}],
      "actions": [{"action": "light.turn_off", "target": {"entity_id": "light.a"}}]}, "an “or” condition Roomwise can’t read"),
    ({"triggers": [{"trigger": "time", "at": "07:00"}],
      "actions": [{"action": "script.morning"}]}, "the action script.morning Roomwise can’t run"),
    ({"triggers": [{"trigger": "time", "at": "07:00"}],
      "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.a"},
                   "data": {"brightness_pct": "{{ 5 }}"}}]}, "a template Roomwise can’t read"),
    ({"triggers": [], "actions": []}, "no trigger"),
])
def test_own_steps_says_the_first_thing_it_cant_read(config, why):
    assert own_steps(config, EXPAND) == why


def test_imported_of_0_1_becomes_a_map():
    out = migrate_1_1({"imported": ["1000000000001"]})
    assert out["imported"] == {"1000000000001": {"as": None, "at": None}}


# --- in Home Assistant ------------------------------------------------------------------------------

async def _setup_old(hass, tmp_path, configs=CONFIGS) -> None:
    hass.config.config_dir = str(tmp_path)
    areas = ar.async_get(hass)
    for name in ("Bedroom", "Hallway"):
        areas.async_get_or_create(name)
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    ents = er.async_get(hass)
    for eid, area in AREAS.items():
        domain, object_id = eid.split(".", 1)
        ents.async_get_or_create(domain, "test", object_id, suggested_object_id=object_id, config_entry=other)
        ents.async_update_entity(eid, area_id=area)
        hass.states.async_set(eid, "off", {"friendly_name": object_id.replace("_", " ").title()})
    for ha_id, eid in ENTITY_OF.items():
        ents.async_get_or_create("automation", "automation", ha_id, suggested_object_id=eid.split(".", 1)[1])
        hass.states.async_set(eid, "on", {"friendly_name": eid.split(".", 1)[1].replace("_", " ").capitalize()})
    for eid in ("binary_sensor.fixture_hall_presence", "binary_sensor.door", "binary_sensor.stairs"):
        hass.states.async_set(eid, "off")
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump(configs, sort_keys=False, allow_unicode=True))


@pytest.fixture
async def rw_with_old(hass, hass_storage, freezer, tmp_path):
    """Roomwise added without "copy my existing automations": nothing came in by itself."""
    freezer.move_to(T0)
    await _setup_old(hass, tmp_path)
    rt = await start(hass, import_old=False)
    assert rt.config.automations == {}
    return rt


async def ws_call(hass, hass_ws_client, msg):
    from pytest_homeassistant_custom_component.common import CLIENT_ID

    user = await hass.auth.async_create_user("Admin", group_ids=["system-admin"])
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    client = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    await client.send_json({"id": 1, **msg})
    r = await client.receive_json()
    assert r["success"], r
    return r["result"]


async def test_import_list_says_what_each_becomes(hass, hass_ws_client, rw_with_old):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/list", "show": "all"})
    assert r["line"] == "7 automations in Home Assistant · 3 Roomwise can read · 0 already in Roomwise"
    rows = {x["alias"]: x for x in r["rows"]}
    assert rows["Morning blinds"]["becomes"] == "own" and rows["Morning blinds"]["note"] == "time 07:30 → cover open · Bedroom"
    assert rows["Hallway motion light"]["preview"] and rows["Template thing"]["preview"] == []
    assert rows["Morning blinds"]["preview"]


async def test_import_picked_arrive_switched_off(hass, hass_ws_client, rw_with_old):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [HALLWAY_ID, BLINDS_ID]})
    assert len(r["created"]) == 2
    assert all(not rw_with_old.config.automations[i].enabled for i in r["created"])
    assert hass.states.get("automation.hallway_motion_light").state == "on"          # old ones keep running
    blinds = next(a for a in rw_with_old.config.automations.values() if a.name == "Morning blinds")
    assert blinds.recipe is None and blinds.area_id == "bedroom"
    assert [x.id for x in blinds.replaces] == ["automation.morning_blinds"]
    assert rw_with_old.config.imported[BLINDS_ID] == {"as": blinds.id, "at": T0.isoformat()}


async def test_import_twice_does_not_duplicate(hass, hass_ws_client, rw_with_old):
    await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [HALLWAY_ID]})
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [HALLWAY_ID]})
    assert r["created"] == []
    listed = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/list"})
    assert HALLWAY_ID not in [x["ha_id"] for x in listed["rows"]]                    # "new": not listed again
    listed = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/list", "show": "all"})
    (row,) = [x for x in listed["rows"] if x["ha_id"] == HALLWAY_ID]
    assert row["becomes"] == "already" and row["note"] == "imported on 11 Dec as “Hallway motion light”"


async def test_an_unreadable_one_is_not_brought_in(hass, hass_ws_client, rw_with_old):
    r = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [IDS["template"]]})
    assert r["created"] == []


async def test_imported_own_steps_run_once_switched_on(hass, hass_ws_client, rw_with_old, freezer):
    from dataclasses import replace

    from .blocktest import local

    (aid,) = (await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [BLINDS_ID]}))["created"]
    hass.services.async_register("cover", "open_cover", lambda call: hass.data.setdefault("opened", []).append(call.data))
    await rw_with_old.coordinator.async_put_automation(replace(rw_with_old.config.automations[aid], enabled=True))
    freezer.move_to(local(2026, 12, 11, 7, 30)); await fire_time(hass)
    assert hass.data.get("opened") == [{"entity_id": ["cover.bedroom_blinds"]}]


async def test_the_setup_checkbox_brings_in_everything_readable(hass, hass_storage, freezer, tmp_path):
    freezer.move_to(T0)
    await _setup_old(hass, tmp_path)
    rt = await start(hass)
    assert sorted(a.name for a in rt.config.automations.values()) == [
        "Hallway motion light", "Morning blinds", "Staircase down light"]
    assert not any(a.enabled for a in rt.config.automations.values())


async def test_appliance_cycle_entries_are_listed_and_imported(hass, hass_ws_client, hass_storage, freezer, tmp_path,
                                                               washer_entry):
    freezer.move_to(T0)
    hass.config.config_dir = str(tmp_path)
    rt = await start(hass, import_old=False)
    listed = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/list"})
    (row,) = [x for x in listed["rows"] if x["ha_id"] == WASHER_ENTRY]
    assert (row["becomes"], row["recipe"], row["note"]) == ("recipe", "appliance", "Appliance Cycle")
    assert listed["line"] == "0 automations in Home Assistant · 0 Roomwise can read · 0 already in Roomwise"
    (aid,) = (await ws_call(hass, hass_ws_client, {"type": "roomwise/import/run", "ids": [WASHER_ENTRY]}))["created"]
    assert not rt.config.automations[aid].enabled and rt.config.appliance_entries == {WASHER_ENTRY: aid}
    assert hass.config_entries.async_get_entry(WASHER_ENTRY).disabled_by is None       # the old one keeps running
    listed = await ws_call(hass, hass_ws_client, {"type": "roomwise/import/list", "show": "all"})
    assert [x["becomes"] for x in listed["rows"] if x["ha_id"] == WASHER_ENTRY] == ["already"]
