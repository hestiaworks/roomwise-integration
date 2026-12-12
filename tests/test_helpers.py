"""Helpers: automations make entities for Home Assistant (a recipe's `makes:`).

A test block `counter` counts the triggers it gets and publishes `{"count": HelperValue(n)}`; a test
block `mirror` watches one entity and publishes its state (an automation with only a helper).
Made-up ids throughout.
"""

from dataclasses import replace
from pathlib import Path

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.roomwise import blocks, engine
from custom_components.roomwise.blocks.base import HelperValue, Result
from custom_components.roomwise.helper_specs import specs_of
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation, Known, RecipeLink, Row, validate_rows
from custom_components.roomwise.moving import async_disable
from custom_components.roomwise.recipes.compile import build_rows, makes_of, template_rows
from custom_components.roomwise.recipes.fileformat import parse

from .blocktest import T0
from .conftest import config_storage, set_state, start
from .test_websocket import ask, ws_now

COUNT = "sensor.hall_counter_count"
HALL = "binary_sensor.hall_motion"

COUNTER_YAML = """recipe: counter
name: Counter
inputs:
  sensor: {type: motion sensor, label: Sensor}
steps:
  - id: c.when
    when:
      - {sensor: $sensor, to: "on"}
  - id: c.block
    block: counter
makes:
  count: {block: c.block, value: count, domain: sensor, name: "{name} count", id: "sensor.{name|slug}_count",
          state_class: measurement}
words:
  does: "Counts {sensor}"
"""

ONLY_HELPER_YAML = """recipe: only_helper
name: Only a helper
inputs:
  watched: {type: sensor, label: Watched}
steps:
  - id: m.block
    block: mirror
    with: {entity: $watched}
makes:
  value: {block: m.block, value: value, domain: sensor, name: "{name} value", id: "sensor.{name|slug}_value"}
"""


class Counter:
    kind = "counter"
    outcomes = ()

    def watches(self, settings):
        return frozenset()

    def step(self, settings, memory, inp, ctx):
        if inp.kind == "trigger":
            return Result({**memory, "n": memory.get("n", 0) + 1})
        return Result(memory)

    def live(self, settings, memory, ctx):
        return {"live": "", "live_sub": ""}

    def helpers(self, settings, memory, ctx):
        return {"count": HelperValue(memory.get("n", 0), {"counted": "triggers"})}


class Mirror:
    kind = "mirror"
    outcomes = ()

    def watches(self, settings):
        return frozenset({settings["entity"]}) if settings.get("entity") else frozenset()

    def step(self, settings, memory, inp, ctx):
        if inp.kind == "state" and inp.new is not None:
            return Result({**memory, "value": inp.new.state})
        return Result(memory)

    def live(self, settings, memory, ctx):
        return {"live": "", "live_sub": ""}

    def helpers(self, settings, memory, ctx):
        return {"value": HelperValue(memory.get("value"), available="value" in memory)}


@pytest.fixture(autouse=True)
def test_blocks():
    saved = {k: blocks.REGISTRY.get(k) for k in ("counter", "mirror")}
    blocks.register(Counter())
    blocks.register(Mirror())
    yield
    for k, b in saved.items():
        if b is None:
            blocks.REGISTRY.pop(k, None)
        else:
            blocks.register(b)


def write_recipe(hass, rid: str, text: str) -> None:
    folder = Path(hass.config.path("roomwise", "recipes"))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{rid}.yaml").write_text(text, encoding="utf-8")


def counter_automation(aid="hall_counter", name="Hall counter", enabled=True) -> Automation:
    return Automation(aid, name, area_id="hall", enabled=enabled,
                      recipe=RecipeLink("counter", 1, {"sensor": HALL}))


@pytest.fixture
async def rw_counter(hass, hass_storage, freezer):
    ar.async_get(hass).async_create("Hall")
    write_recipe(hass, "counter", COUNTER_YAML)
    hass.states.async_set(HALL, "off", {"friendly_name": "Hall motion"})
    config_storage(hass_storage, counter_automation())
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_helper_only(hass, hass_storage, freezer):
    write_recipe(hass, "only_helper", ONLY_HELPER_YAML)
    hass.states.async_set("sensor.watched", "1")
    config_storage(hass_storage, Automation("only_helper", "Only helper", enabled=True,
                                            recipe=RecipeLink("only_helper", 1, {"watched": "sensor.watched"})))
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def ha_automation_using_count(hass, rw_counter):
    assert await async_setup_component(hass, "automation", {"automation": [{
        "id": "1000000000001", "alias": "Count alert",
        "triggers": [{"trigger": "state", "entity_id": COUNT}], "actions": []}]})
    await hass.async_block_till_done()


async def rename(hass, rt, aid, name):
    a = rt.config.automations[aid]
    await rt.coordinator.async_put_automation(replace(a, name=name))
    await hass.async_block_till_done()


async def helper_rename(hass, ws, aid, key, object_id, confirm):
    r = await ask(ws, {"type": "roomwise/helper/rename", "automation_id": aid, "key": key,
                       "object_id": object_id, "confirm": confirm})
    await hass.async_block_till_done()
    return r["result"]


# --- the recipe and its rows -------------------------------------------------------------------

def test_makes_becomes_a_row_under_its_block():
    r, problems = parse(COUNTER_YAML, "counter")
    assert problems == []
    rows = build_rows(r, {"sensor": HALL}, HouseSettings(), name="Hall counter")
    assert [x.id for x in rows] == ["c.when", "c.block", "makes.count"]
    made = rows[2]
    assert made.kind == "makes" and made.settings["name"] == "Hall counter count"
    assert made.settings["id"] == COUNT and made.settings["block"] == "c.block"
    (spec,) = specs_of(counter_automation(), rows)
    assert (spec.domain, spec.object_id, spec.unique_id, spec.state_class) == (
        "sensor", "hall_counter_count", "roomwise_hall_counter_count", "measurement")
    assert template_rows(r)[2].settings["id"] == "sensor.{name|slug}_count"
    assert makes_of(rows)["count"]["id"] == COUNT


def test_a_helper_names_a_block_step_of_its_file():
    text = COUNTER_YAML.replace("block: c.block, value", "block: c.blok, value")
    r, problems = parse(text, "counter")
    assert r is None and problems[0].text.startswith("block: names the block step that fills it.")


def test_engine_reads_the_block_value_and_never_walks_makes():
    r, _ = parse(COUNTER_YAML, "counter")
    a = counter_automation()
    rows = build_rows(r, {"sensor": HALL}, HouseSettings(), name=a.name)
    from .blocktest import _ctx, on
    from custom_components.roomwise.engine import EngineInput, RunState
    ctx = _ctx(T0, "night", {}, HouseSettings(), "Hall")
    eff = engine.handle(a, rows, RunState.empty(), EngineInput("state", entity=HALL, new=on()), ctx)
    assert "makes.count" not in eff.run.memory
    assert engine.helper_values(a, rows, eff.run, ctx) == {"count": HelperValue(1, {"counted": "triggers"})}


def rows_of_helper_only():
    r, _ = parse(ONLY_HELPER_YAML, "only_helper")
    return build_rows(r, {"watched": "sensor.watched"}, HouseSettings(), name="Only helper")


KNOWN = Known(entities=frozenset({"sensor.watched"}), blocks={"mirror": (), "counter": ()})


# --- in Home Assistant ---------------------------------------------------------------------------

async def test_helper_entity_under_automation_device(hass, rw_counter):
    st = hass.states.get(COUNT)
    dev = dr.async_get(hass).async_get_device({("roomwise", "hall_counter")})
    assert st.state == "0" and dev.name == "Hall counter" and dev.area_id == "hall"
    assert st.attributes["friendly_name"] == "Hall counter count" and st.attributes["counted"] == "triggers"
    entry = er.async_get(hass).async_get(COUNT)
    assert entry.unique_id == "roomwise_hall_counter_count" and entry.device_id == dev.id


async def test_helper_follows_its_block(hass, rw_counter):
    await set_state(hass, HALL, "on")
    assert hass.states.get(COUNT).state == "1"


async def test_rename_automation_keeps_entity_id(hass, rw_counter):
    await rename(hass, rw_counter, "hall_counter", "Landing counter")
    assert hass.states.get(COUNT) is not None
    assert dr.async_get(hass).async_get_device({("roomwise", "hall_counter")}).name == "Landing counter"


async def test_switched_off_helper_unavailable_and_delete_removes_it(hass, rw_counter, hass_ws_client, hass_admin_user):
    await async_disable(hass, rw_counter.coordinator, "hall_counter", turn_old_on=False)
    await hass.async_block_till_done()
    assert hass.states.get(COUNT).state == "unavailable"
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/automation/delete", "automation_id": "hall_counter", "confirm": True})
    await hass.async_block_till_done()
    assert r["result"]["ok"] is True
    assert er.async_get(hass).async_get(COUNT) is None and hass.states.get(COUNT) is None
    assert dr.async_get(hass).async_get_device({("roomwise", "hall_counter")}) is None


async def test_delete_asks_and_says_where_used(hass, hass_ws_client, hass_admin_user, rw_counter, ha_automation_using_count):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/automation/delete", "automation_id": "hall_counter"})
    assert r["result"]["used"] == ["Home Assistant automation “Count alert”"]
    assert r["result"]["confirm"] == ("Delete Hall counter? Its sensor Hall counter count (sensor.hall_counter_count) "
                                      "is removed from Home Assistant.")
    assert "hall_counter" in rw_counter.config.automations


async def test_id_change_renames_after_confirm(hass, hass_ws_client, hass_admin_user, rw_counter):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    asked = await helper_rename(hass, ws, "hall_counter", "count", "landing_count", confirm=False)
    assert asked["confirm"] == "Rename sensor.hall_counter_count to sensor.landing_count? Its history is kept."
    assert asked["used"] == [] and hass.states.get(COUNT) is not None
    await helper_rename(hass, ws, "hall_counter", "count", "landing_count", confirm=True)
    assert hass.states.get("sensor.landing_count") is not None and hass.states.get(COUNT) is None
    await set_state(hass, HALL, "on")
    assert hass.states.get("sensor.landing_count").state == "1"


async def test_id_change_refused_when_taken(hass, hass_ws_client, hass_admin_user, rw_counter):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    hass.states.async_set("sensor.taken", "1")
    r = await helper_rename(hass, ws, "hall_counter", "count", "taken", confirm=True)
    assert r == {"errors": {"object_id": "sensor.taken is already in Home Assistant."}}


async def test_made_lists_every_helper(hass, hass_ws_client, hass_admin_user, rw_counter):
    ws = await ws_now(hass, hass_ws_client, hass_admin_user)
    r = await ask(ws, {"type": "roomwise/made"})
    assert r["result"] == [{"name": "Hall counter count", "by": "Hall counter", "id": COUNT, "state": "0",
                            "sub": "sensor · Hall", "automation_id": "hall_counter"},
                           {"name": "Roomwise problems", "by": "Roomwise", "id": "binary_sensor.roomwise_problems",
                            "state": "off", "sub": "binary sensor · House", "automation_id": None}]  # 0.2: the health sensor
    detail = await ask(ws, {"type": "roomwise/automation/get", "automation_id": "hall_counter"})
    assert detail["result"]["made_for_ha"] == [{"key": "count", "name": "Hall counter count", "id": COUNT,
                                                "state": "0", "sub": "sensor", "optional": False, "enabled": True,
                                                "kinds": "sensor, with counted", "unit": None}]  # 0.2 Task 23: Now's words


async def test_automation_with_only_a_helper(hass, rw_helper_only):     # a block row first, no WHEN
    assert validate_rows(rows_of_helper_only(), KNOWN) == []
    await set_state(hass, "sensor.watched", "5")
    assert hass.states.get("sensor.only_helper_value").state == "5"


def test_a_block_first_that_watches_nothing_still_needs_a_when():
    rows = (Row("c.block", "block", block="counter"),)
    assert validate_rows(rows, KNOWN)[0].text == "Start with WHEN: something has to happen first."
