"""The Staircase recipe end to end: real states, the coordinator's timers, holds shared with a motion light.

Made-up entity ids; the sensors are the bottom (with its distance) and the top of the stairs.
"""

from dataclasses import replace
from datetime import datetime

import pytest
import yaml
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise.model import Replaced
from custom_components.roomwise.recipes import new_from_recipe

from .blocktest import T0, TZ, local
from .stairs import v3
from .conftest import DAY, calls, config_storage, fire_time, set_state, start

BOTTOM = "binary_sensor.fixture_stairs_low_presence"
BOTTOM_M = "sensor.fixture_stairs_low_distance"
TOP_M = "sensor.fixture_hall_presence_distance"
TOP = "binary_sensor.fixture_hall_presence"
ENTRYWAY = "binary_sensor.entryway_motion_sensor_presence"
KITCHEN_MOTION = "binary_sensor.kitchen_motion"
STAIRS = ["light.staircase_led", "light.fixture_rail_led"]
KITCHEN = "light.kitchen_led"
LIGHT_NAMES = {"light.staircase_led": "Staircase LED", "light.fixture_rail_led": "Handrail LED",
               KITCHEN: "Kitchen LED", "light.hallway_led": "Hallway LED"}
FORM = {"bottom": BOTTOM, "top": TOP, "bottom_distance": BOTTOM_M, "lights": STAIRS, "down_lights": [KITCHEN]}


def staircase(**form):
    """`form` in 0.2's keys, read as version 3 reads them (`stairs.v3`)."""
    a = new_from_recipe("staircase", "staircase", v3({**FORM, **form}), "Staircase lights")
    return replace(a, enabled=True)


def kitchen_motion():
    lights = {p: {"regular": [], "dimmable": [KITCHEN]} for p in ("day", "evening", "night")}
    a = new_from_recipe("motion_light", "kitchen", {"sensors": [KITCHEN_MOTION], "lights": lights}, "Kitchen motion")
    return replace(a, enabled=True)


async def _start(hass, hass_storage, freezer, *automations):
    config_storage(hass_storage, *automations)
    freezer.move_to(T0)
    for eid, name in LIGHT_NAMES.items():
        hass.states.async_set(eid, "off", {"friendly_name": name})
    for eid in (BOTTOM, TOP, ENTRYWAY, KITCHEN_MOTION):
        hass.states.async_set(eid, "off")
    hass.states.async_set(BOTTOM_M, "3.5", {"unit_of_measurement": "m"})
    return await start(hass)


@pytest.fixture
async def stairs(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, staircase())


@pytest.fixture
async def stairs_keep(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, staircase(keep_on_while=ENTRYWAY))


@pytest.fixture
async def stairs_no_down(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, staircase(down_lights=[]))


@pytest.fixture
async def stairs_and_kitchen_motion(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, staircase(), kitchen_motion())


# --- driving ------------------------------------------------------------------------------

def at(freezer, hhmmss: str) -> None:
    h, mi, sec = (int(x) for x in hhmmss.split(":"))
    freezer.move_to(datetime(2026, 12, 11, h, mi, sec, tzinfo=TZ))


def at_evening(freezer):
    freezer.move_to(local(2026, 12, 11, 20, 0))


def at_night(freezer):
    freezer.move_to(local(2026, 12, 11, 2, 0))


def at_day(freezer):
    freezer.move_to(local(2026, 12, 11, 12, 0))


async def bottom(hass, metres: float) -> None:
    """Someone at the bottom, `metres` away."""
    await set_state(hass, BOTTOM_M, str(metres), {"unit_of_measurement": "m"})
    await set_state(hass, BOTTOM, "off")
    await set_state(hass, BOTTOM, "on")


async def top(hass, metres: float | None = None) -> None:
    """Someone at the top (`metres` away, as its distance sensor reads, when given)."""
    if metres is not None:
        await set_state(hass, TOP_M, str(metres), {"unit_of_measurement": "m"})
    await set_state(hass, TOP, "off")
    await set_state(hass, TOP, "on")


async def down_trip(hass, freezer) -> None:
    await top(hass); freezer.tick(5.5); await bottom(hass, 2.4)


def lit(hass) -> dict[str, int | None]:
    """Each light that is on, with the brightness it was last turned on at."""
    out: dict[str, int | None] = {}
    for call in calls(hass, "light", "turn_on"):
        for eid in call["entity_id"]:
            out[eid] = call.get("brightness_pct")
    return {eid: pct for eid, pct in out.items() if hass.states.get(eid).state == "on"}


def off(hass, *entity_ids) -> bool:
    return all(hass.states.get(e).state == "off" for e in entity_ids)


def touched(hass) -> set[str]:
    return {e for service in ("turn_on", "turn_off") for c in calls(hass, "light", service) for e in c["entity_id"]}


# --- the owner's rules ----------------------------------------------------------------------

async def test_evening_up(hass, stairs, freezer):
    at_evening(freezer); await bottom(hass, 2.3); freezer.tick(3); await top(hass)
    assert lit(hass) == {"light.staircase_led": 30, "light.fixture_rail_led": 30}
    freezer.tick(10); await fire_time(hass)
    assert off(hass, "light.staircase_led", "light.fixture_rail_led")


async def test_night_down_lights_kitchen_for_3_min(hass, stairs, freezer):
    at_night(freezer); await top(hass); freezer.tick(5.5); await bottom(hass, 2.4)
    assert lit(hass)["light.kitchen_led"] == 40 and lit(hass)["light.staircase_led"] == 10
    freezer.tick(180); await fire_time(hass)
    assert off(hass, "light.kitchen_led")


async def test_keep_on_while_entryway_sees_someone(hass, stairs_keep, freezer):
    at_night(freezer); await down_trip(hass, freezer); await set_state(hass, ENTRYWAY, "on")
    freezer.tick(240); await fire_time(hass)
    assert lit(hass)["light.kitchen_led"] == 40
    await set_state(hass, ENTRYWAY, "off")
    assert off(hass, "light.kitchen_led")


async def test_one_end_off_20_s_after_the_window(hass, stairs, freezer):
    at_night(freezer); await bottom(hass, 2.2)
    freezer.tick(49); await fire_time(hass)
    assert lit(hass)["light.staircase_led"] == 10
    freezer.tick(1); await fire_time(hass)                            # 30 s window + 20 s
    assert off(hass, "light.staircase_led", "light.fixture_rail_led")


async def test_day_does_nothing(hass, stairs, freezer):
    at_day(freezer); await top(hass); freezer.tick(4); await bottom(hass, 2.3)
    assert calls(hass, "light", "turn_on") == []


async def test_no_down_light_picked_still_lights_stairs(hass, stairs_no_down, freezer):
    at_night(freezer); await down_trip(hass, freezer)
    assert set(lit(hass)) == {"light.staircase_led", "light.fixture_rail_led"}


async def test_period_read_at_first_sensor(hass, stairs, freezer):   # evening → night between the two sensors
    at(freezer, "22:59:58"); await top(hass); freezer.tick(5); await bottom(hass, 2.4)
    assert lit(hass)["light.kitchen_led"] == 60


async def test_hallway_light_not_touched(hass, stairs, freezer):
    at_night(freezer); await top(hass)
    assert "light.hallway_led" not in touched(hass)


async def test_kitchen_led_held_by_stairs_and_motion(hass, stairs_and_kitchen_motion, freezer):
    at_night(freezer); await set_state(hass, KITCHEN_MOTION, "on"); freezer.tick(1); await fire_time(hass)
    await down_trip(hass, freezer)
    await set_state(hass, KITCHEN_MOTION, "off"); freezer.tick(61); await fire_time(hass)
    assert lit(hass)["light.kitchen_led"] == 40                         # the staircase still holds it
    freezer.tick(180); await fire_time(hass)
    assert off(hass, "light.kitchen_led")


# --- beyond the brief's list ---------------------------------------------------------------

async def test_a_far_walk_past_at_the_bottom_neither_lights_nor_counts(hass, stairs, freezer):
    at_night(freezer); await bottom(hass, 3.9)
    assert calls(hass, "light", "turn_on") == []
    rw = stairs
    (a,) = rw.config.automations.values()
    assert rw.runtime.runs[a.id].memory["stairs.direction"].get("first") is None


async def test_the_key_activity_line(hass, stairs, freezer):
    at_night(freezer); await down_trip(hass, freezer)
    aid = next(iter(stairs.config.automations))
    key = [e for e in stairs.history.entries(T0, T0 + DAY, aid) if e.key]
    assert [(e.what, e.why) for e in key] == [
        ("Going down (5.5 s, 2.4 m)", "Stairs 10 %, Kitchen LED 40 % for 3 min · night")]
    (trip,) = stairs.history.trips(aid, T0, T0 + DAY)
    assert trip["did"] == "Stairs 10 %, Kitchen LED 40 % for 3 min"


# --- moving over ------------------------------------------------------------------------------

MOTION = "someone/motion_time_based_lights.yaml"
OLD = {"id": "1000000000301", "alias": "Staircase Down Light", "mode": "single",
       "use_blueprint": {"path": MOTION, "input": {
           "motion_entities": [BOTTOM, TOP], "distance_sensors": [BOTTOM_M], "occupancy_max_distance": 260,
           "distance_ranges": [{"name": "Stairs Step", "from": 100, "to": 200,
                                "evening_dimmable": STAIRS, "night_dimmable": STAIRS}],
       }}}


@pytest.fixture
async def rw_with_old(hass, hass_storage, freezer, tmp_path):
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([OLD], sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", OLD["id"],
                                           suggested_object_id="staircase_down_light")
    hass.states.async_set("automation.staircase_down_light", "off")
    hass.states.async_set(TOP, "off")
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_old_not_copied(hass, hass_storage, freezer, tmp_path):
    """The same old automation, Roomwise added with "copy my existing automations" left off."""
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text(yaml.safe_dump([OLD], sort_keys=False))
    er.async_get(hass).async_get_or_create("automation", "automation", OLD["id"],
                                           suggested_object_id="staircase_down_light")
    hass.states.async_set("automation.staircase_down_light", "on")
    freezer.move_to(T0)
    return await start(hass, import_old=False)


async def test_the_page_offers_import_again_only_when_copies_were_chosen(hass, rw_with_old, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "roomwise/automation/get", "automation_id": stair_automation(rw_with_old).id})
    assert (await ws.receive_json(timeout=5))["result"]["can_import"] is True


async def test_nothing_is_copied_when_the_owner_said_no(hass, rw_old_not_copied):
    """Owner's decision: no copies unless asked, at that start or any later one."""
    rt = rw_old_not_copied
    assert rt.config.automations == {} and rt.config.imported == {}
    assert await rt.coordinator.async_import_old() == []
    assert hass.states.get("automation.staircase_down_light").state == "on"   # left as it is
    assert await rt.coordinator.async_import_again(
        new_from_recipe("staircase", None, {}, "x")) == [] and rt.config.automations == {}


def stair_automation(rw):
    return next(a for a in rw.config.automations.values() if a.recipe and a.recipe.id == "staircase")


async def test_replaces_staircase_down_light(hass, rw_with_old):
    assert stair_automation(rw_with_old).replaces == (Replaced("automation", "automation.staircase_down_light", "Staircase Down Light"),)


async def test_imported_staircase_has_the_top_sensor_and_its_lights(hass, rw_with_old):
    form = stair_automation(rw_with_old).recipe.form
    # 0.3: lights by time of day, the stairs in the evening and at night
    assert (form["bottom"], form["top"], form["lights"], form["down_lights"]) == (BOTTOM, TOP, v3({"lights": STAIRS})["lights"], {})


async def test_the_key_activity_sentence_as_drawn(hass, stairs, freezer):
    at_night(freezer); await down_trip(hass, freezer)
    aid = next(iter(stairs.config.automations))
    (e,) = [e for e in stairs.history.entries(T0, T0 + DAY, aid) if e.key]
    assert e.sentence == ("Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later "
                          "and 2.4 m away. It’s night, so the stairs and handrail went to 10 % and the Kitchen LED "
                          "to 40 % for 3 min.")


async def test_deleted_and_imported_again(hass, rw_with_old, hass_ws_client):
    """Final review I8: an imported automation deleted can be imported again from its old one."""
    a = stair_automation(rw_with_old)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "roomwise/automation/delete", "automation_id": a.id})
    r = await ws.receive_json(timeout=5)
    assert r["result"] == {"ok": True, "ids": []} and a.id not in rw_with_old.config.automations
    assert await rw_with_old.coordinator.async_import_old() == []   # not again by itself
    await ws.send_json_auto_id({"type": "roomwise/automation/delete", "automation_id": "nope", "import_again": True})
    assert (await ws.receive_json(timeout=5))["success"] is False
    # deleting with import_again: it comes back, switched off, replacing the old one
    await rw_with_old.coordinator.async_import_again(a)
    again = stair_automation(rw_with_old)
    assert again.replaces == a.replaces and not again.enabled


# --- the top sensor's limit (0.2) ---------------------------------------------------------------

@pytest.fixture
async def stairs_top_limit(hass, hass_storage, freezer):
    hass.states.async_set(TOP_M, "1.0", {"unit_of_measurement": "m"})
    return await _start(hass, hass_storage, freezer, staircase(top_distance=TOP_M))


async def test_walk_past_upstairs_does_not_light_stairs(hass, stairs_top_limit, freezer):
    at_night(freezer); await top(hass, 3.4)
    assert calls(hass, "light", "turn_on") == []
    trip = stairs_top_limit.history.trips(next(iter(stairs_top_limit.config.automations)),
                                          datetime(2026, 1, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ))[-1]
    assert trip["ignored"] is True and trip["did"] == "Ignored: farther than 1.5 m"


async def test_top_within_the_limit_lights_stairs(hass, stairs_top_limit, freezer):
    at_night(freezer); await top(hass, 1.2)
    assert lit(hass) == {"light.staircase_led": 10, "light.fixture_rail_led": 10}


async def test_going_up_a_far_top_does_not_end_the_trip(hass, stairs_top_limit, freezer):
    at_night(freezer); await bottom(hass, 2.0); freezer.tick(4); await top(hass, 3.4)
    rt = stairs_top_limit
    assert rt.runtime.runs[next(iter(rt.config.automations))].memory["stairs.direction"]["first"] == "a"


async def test_a_top_reading_coming_within_the_limit_while_presence_stays_on_counts(hass, stairs_top_limit, freezer):
    """An mmWave top sensor stays on while someone upstairs walks to the stairs: the reading that
    comes within the limit is their arrival at the top (review I3)."""
    at_night(freezer); await top(hass, 3.4)                 # someone upstairs, far: ignored
    assert calls(hass, "light", "turn_on") == []
    freezer.tick(20)
    await set_state(hass, TOP_M, "0.8", {"unit_of_measurement": "m"})   # walks to the stairs; presence stays on
    assert lit(hass) == {"light.staircase_led": 10, "light.fixture_rail_led": 10}
    rt = stairs_top_limit
    assert rt.runtime.runs[next(iter(rt.config.automations))].memory["stairs.direction"]["first"] == "b"
    hass.data["roomwise_test_calls"].clear()
    freezer.tick(1)
    await set_state(hass, TOP_M, "0.6", {"unit_of_measurement": "m"})   # nearer still: not a second arrival
    assert calls(hass, "light", "turn_on") == []


async def test_a_reading_coming_near_while_the_top_is_off_lights_nothing(hass, stairs_top_limit, freezer):
    at_night(freezer)
    await set_state(hass, TOP, "off")
    await set_state(hass, TOP_M, "3.4", {"unit_of_measurement": "m"})
    await set_state(hass, TOP_M, "0.8", {"unit_of_measurement": "m"})
    assert calls(hass, "light", "turn_on") == []
