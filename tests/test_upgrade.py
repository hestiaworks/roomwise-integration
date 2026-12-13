"""A house saved by an earlier release loads, with nothing lost.

`tests/fixtures/store_<release>/` holds Roomwise's three stores exactly as that release wrote them
(`tools/make_store_fixture.py`, run at the release): a made-up house mid-evening, every recipe
used once, timers, a timed off pending, a light held by two automations, a power cycle in
progress. Each later release adds its own fixture to `FIXTURE_RELEASES`.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from custom_components.roomwise.model import automation_from_dict, row_to_dict
from custom_components.roomwise.recipes import rows_of
from custom_components.roomwise.store import CONFIG_KEY, HISTORY_KEY, RUNTIME_KEY, migrate_1_1

from custom_components.roomwise.house import HouseSettings

from .conftest import start

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_RELEASES = ("0_1", "0_2", "0_3")
_IDS_0_1 = {"fixture_stairs", "fixture_kitchen_motion", "fixture_bath_fan", "fixture_hall_switch", "fixture_curtains",
            "fixture_washer", "fixture_boiler_recovery", "fixture_watchdog", "fixture_ha_start", "fixture_tariff",
            "fixture_landing_copy"}
FIXTURE_AUTOMATION_IDS = {
    "0_1": _IDS_0_1,
    "0_2": _IDS_0_1 | {"fixture_dryer"},   # Appliance Cycle's dryer, imported and switched on
    # 0.3: a Hall lamp that uses the Library's `light_for_a_while`, and two automations that use `cycle_states`
    "0_3": _IDS_0_1 | {"fixture_dryer", "fixture_hall_lamp", "fixture_cycle_running", "fixture_cycle_finished"},
}
# the recipes the 0.1 fixture's automations link to: copied to My recipes at the first start of 0.2
USED_IN_FIXTURE = ("staircase", "motion_light", "fan", "wall_switch", "gentle_curtains", "appliance", "recovery",
                   "watchdog", "ha_start", "tariff")


def _read(release: str, key: str) -> dict:
    return json.loads((FIXTURES / f"store_{release}" / f"{key}.json").read_text(encoding="utf-8"))


def load_fixture(hass_storage, release: str) -> None:
    """The release's three stores, as Home Assistant keeps them, in place of whatever was there."""
    for key in (CONFIG_KEY, RUNTIME_KEY, HISTORY_KEY):
        hass_storage[key] = _read(release, key)


def saved_at(release: str) -> datetime:
    """When the release's Roomwise stopped (its runtime's `last_seen`)."""
    return datetime.fromisoformat(_read(release, RUNTIME_KEY)["data"]["last_seen"])


@pytest.mark.parametrize("release", FIXTURE_RELEASES)
async def test_store_of_every_release_loads(hass, hass_storage, freezer, release):
    load_fixture(hass_storage, release)
    freezer.move_to(saved_at(release) + timedelta(minutes=1))   # Home Assistant back a minute later
    rw = await start(hass)
    assert set(rw.config.automations) == FIXTURE_AUTOMATION_IDS[release]
    # 0.3's fixture took the staircase's update: its rows were rebuilt, and it let go of the kitchen light
    holders = ("fixture_kitchen_motion",) if release == "0_3" else ("fixture_stairs", "fixture_kitchen_motion")
    assert rw.runtime.holds.holders("light.fixture_kitchen_led") == holders
    assert hass_storage["roomwise"]["minor_version"] == 3
    assert rw.config.recipes_added is True
    # the 0.3 fixture was made a minute into 0.3: the boiler's power cycle had gone on to its settling
    assert rw.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"]["in_progress"] is (release != "0_3")
    if release in ("0_2", "0_3"):
        _carries_0_2(rw)


def _carries_0_2(rw) -> None:
    """What 0.2 added to the house is all there after a restart of 0.2."""
    c = rw.config
    # a My recipe with a setting added in an editor; the kitchen left it empty and its rows are as before
    assert "only_when" in {i.key for i in rw.coordinator.book.mine["motion_light"].inputs}
    assert c.automations["fixture_kitchen_motion"].recipe.form["only_when"] is None
    # the electricity tariff (two zones), on, and the 0.1 Tariff automation it replaced still off
    assert [z.name for z in c.tariff.zones] == ["Night", "Day"] and c.tariff.enabled
    assert [z.id for z in c.tariff.zones] == ["z1", "z2"]  # 0.3 gives 0.2's zones ids by their place
    assert c.tariff.meters == ("select.fixture_washer_tariff",) and not c.automations["fixture_tariff"].enabled
    # Settings › Roomwise
    e = rw.coordinator.engine_settings
    assert (e.catch_up_min, e.gone_after_min, e.keep_days, e.notify_targets) == (
        45, 5, 21, ("persistent", "notify.fixture_phone"))
    # the dryer: Appliance Cycle's sensor id taken over, its own cycle mid-run
    dryer = c.automations["fixture_dryer"]
    assert dryer.enabled and dryer.recipe.form["own_cycle"] is True
    assert c.taken_ids["fixture_dryer"]["cycle"] == {"own": "sensor.fixture_dryer_cycle_2", "old": "sensor.fixture_dryer_cycle"}
    assert rw.runtime.runs["fixture_dryer"].memory["appliance.cycle"]["cycle"]["state"] == "running"


async def test_0_1_fixture_keeps_what_the_upgrade_must_carry(hass, hass_storage, freezer):
    """The 0.1 fixture has the mid-run things later tasks rely on (and loads them)."""
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    landing = rw.config.automations["fixture_landing_copy"]
    assert landing.recipe is None and landing.made_from == "staircase"
    # 0.2 keeps the distance limit on the first trigger (it was the WHEN row's in 0.1)
    assert landing.rows[0].settings == {} and landing.rows[0].triggers[0].within_m == 2.2
    assert rw.config.taken_ids == {"fixture_curtains": {"cover": {"own": "cover.bedroom_curtains_gentle",
                                                                  "old": "cover.bedroom_sunrise"}}}
    assert "act:light.fixture_kitchen_led" in rw.runtime.runs["fixture_stairs"].pending
    assert rw.runtime.lights["light.fixture_hall_led"] == {"step": 40, "up": True}
    history = _read("0_1", HISTORY_KEY)["data"]
    assert len(history["activity"]) >= 20 and len(history["trips"]["fixture_stairs"]) == 5


# --- 0.1 → 0.2 --------------------------------------------------------------------------------

def _rows_dicts(rows) -> list[dict]:
    return [row_to_dict(r) for r in rows]


def rows_by_automation_0_1() -> dict[str, list[dict]]:
    """Every fixture automation's rows, built with 0.2's Library recipes. This shows that copying
    the recipes to My recipes changes no row; parity with 0.1's own builders is the golden file's
    job (`tests/golden/recipes_0_1.json`, `tools/golden_recipes.py`), not this one's."""
    data = migrate_1_1(_read("0_1", CONFIG_KEY)["data"])
    house = HouseSettings.from_dict(data["house"])
    return {aid: _rows_dicts(rows_of(_upgraded(automation_from_dict(a)), house)) for aid, a in data["automations"].items()}


def _upgraded(a):
    """0.3: a link older than its Library file's `upgrade:` read as the first start reads it."""
    from dataclasses import replace

    from custom_components.roomwise.recipes import LIBRARY
    from custom_components.roomwise.recipes.apply import upgrade_form

    file = LIBRARY.get(a.recipe.id) if a.recipe is not None else None
    if file is None or not any(v >= a.recipe.version for v in file.upgrade):
        return a
    return replace(a, recipe=replace(a.recipe, form=upgrade_form(None, file, a.recipe.form, a.recipe.version)))


def _walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


async def test_0_1_store_loads(hass, hass_storage, freezer):
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    assert hass_storage["roomwise"]["minor_version"] == 3
    assert hass_storage["roomwise.runtime"]["minor_version"] == 1
    assert rw.runtime.runs["fixture_boiler_recovery"].memory["recovery.block"]["in_progress"] is True


async def test_rows_identical_after_recipes_added(hass, hass_storage, freezer):
    before = rows_by_automation_0_1()
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    assert {aid: _rows_dicts(rows_of(a, rw.config.house)) for aid, a in rw.config.automations.items()} == before
    for aid, run in rw.runtime.runs.items():
        ids = {r.id for r in _walk(rows_of(rw.config.automations[aid], rw.config.house))}
        assert set(run.memory) <= ids and {k.split(":")[0] for k in run.timers} <= ids


def test_cover_ids_become_taken_ids():
    d = migrate_1_1({"cover_ids": {"curtains": {"own": "cover.a_gentle", "old": "cover.a"}}})
    assert d["taken_ids"] == {"curtains": {"cover": {"own": "cover.a_gentle", "old": "cover.a"}}} and "cover_ids" not in d


CUSTOM_STAIRS_0_1 = {
    "id": "own", "name": "Own stairs", "recipe": None, "made_from": "staircase",
    "rows": [{"id": "stairs.when", "kind": "when", "settings": {"within_m": 2.6},
              "triggers": [{"kind": "state", "entity": "binary_sensor.a", "to": "on"},
                           {"kind": "state", "entity": "binary_sensor.b", "to": "on"}]},
             {"id": "stairs.then", "kind": "then", "action": {"kind": "light_on", "targets": ["light.a"]}}],
}


def test_within_m_moves_to_first_trigger():
    d = migrate_1_1({"automations": {"own": CUSTOM_STAIRS_0_1}})
    when = d["automations"]["own"]["rows"][0]
    assert "within_m" not in when.get("settings", {}) and when["triggers"][0]["within_m"] == 2.6
    assert "within_m" not in when["triggers"][1]
    assert CUSTOM_STAIRS_0_1["rows"][0]["settings"] == {"within_m": 2.6}  # the input is left as it was


def test_new_keys_start_at_their_defaults():
    d = migrate_1_1({"house": {}})
    assert (d["engine"], d["tariff"], d["recipes_cache"], d["recipes_added"], d["dismissed_updates"],
            d["helpers_seen"], d["appliance_entries"], d["taken_ids"]) == ({}, {}, {}, False, {}, {}, {}, {})


# --- the staircase's top limit (0.2) ----------------------------------------------------------

@pytest.fixture
def top_sensor_device_with_distance(hass):
    """The fixture staircase's top sensor on a device with one distance sensor (and a humidity one)."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("test", "hallway")})
    reg = er.async_get(hass)
    for domain, uid, object_id, cls in (("binary_sensor", "top", "fixture_stairs_top", "occupancy"),
                                        ("sensor", "dist", "fixture_hallway_distance", "distance"),
                                        ("sensor", "hum", "fixture_hallway_humidity", "humidity")):
        reg.async_get_or_create(domain, "test", uid, suggested_object_id=object_id, device_id=device.id,
                                config_entry=entry, original_device_class=cls)


async def test_upgrade_fills_top_distance_from_its_device(hass, hass_storage, freezer, top_sensor_device_with_distance):
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    stairs = rw.config.automations["fixture_stairs"]
    # 0.3: then moved on to version 3 by its `upgrade:` (`_async_upgrade_links`)
    assert stairs.recipe.form["top_distance"] == "sensor.fixture_hallway_distance" and stairs.recipe.version == 3
    assert hass_storage["roomwise"]["data"]["automations"]["fixture_stairs"]["recipe"]["form"]["top_distance"] == (
        "sensor.fixture_hallway_distance")


async def test_upgrade_tries_the_top_distance_once(hass, hass_storage, freezer):
    from .conftest import reload

    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    stairs = rw.config.automations["fixture_stairs"]
    # no device: left empty (0.3: and moved on to version 3 by its `upgrade:`)
    assert stairs.recipe.form.get("top_distance") is None and stairs.recipe.version == 3
    rw = await reload(hass)
    assert rw.config.automations["fixture_stairs"].recipe.version == 3


# --- 0.3: `roomwise` 1.2 → 1.3 ------------------------------------------------------------------

DAY_0_2 = {"name": "Day", "price": 7.2, "every_day": [], "weekdays": [], "weekends": [], "rest": True}
NIGHT_0_2 = {"name": "Night", "price": 4.32, "every_day": [["23:00", "07:00"]], "weekdays": [], "weekends": [], "rest": False}


def test_zone_ids_given_to_0_2_zones():
    from custom_components.roomwise.store import migrate_1_2
    assert [z["id"] for z in migrate_1_2({"tariff": {"zones": [DAY_0_2, NIGHT_0_2]}})["tariff"]["zones"]] == ["z1", "z2"]


def test_migrate_1_2_adds_the_block_keys_and_loses_nothing():
    from custom_components.roomwise.store import migrate_1_2
    data = {"tariff": {"zones": [{**NIGHT_0_2, "id": "z4"}, DAY_0_2]}, "recipes_cache": {"x": "text"}}
    out = migrate_1_2(data)
    assert out["blocks_cache"] == {} and out["dismissed_block_updates"] == {} and out["recipes_cache"] == {"x": "text"}
    assert [z["id"] for z in out["tariff"]["zones"]] == ["z4", "z5"] and "id" not in data["tariff"]["zones"][1]
    assert migrate_1_2({})["blocks_cache"] == {}


# --- 0.2 → 0.3: the 0.2 store loads, and every automation's rows are as they were ------------------

WORDS_0_2_COPIES = ("fan", "wall_switch", "gentle_curtains", "appliance", "ha_start")


def rows_by_automation_0_2() -> dict[str, list[dict]]:
    """Every 0.2 fixture automation's rows, built from the files 0.2 itself left in its store
    (`recipes_cache`: the last good text of each My recipe), not from 0.3's Library. The words of five
    of them name 0.2's own filters, which 0.3 doesn't have, so they are read without their words: their
    rows don't carry any."""
    from custom_components.roomwise.recipes.compile import build_rows
    from custom_components.roomwise.recipes.fileformat import parse

    data = _read("0_2", CONFIG_KEY)["data"]
    house = HouseSettings.from_dict(data["house"])
    engine = _engine_of(data)
    files = {rid: parse(text, rid)[0] or parse(text, rid, words=False)[0] for rid, text in data["recipes_cache"].items()}
    out: dict[str, list[dict]] = {}
    for aid, raw in data["automations"].items():
        a = automation_from_dict(raw)
        if a.recipe is None:
            out[aid] = _rows_dicts(rows_of(a, house))
            continue
        out[aid] = _rows_dicts(build_rows(files[a.recipe.id], a.recipe.form, house, a.name, engine))
    return out


def _engine_of(data):
    from custom_components.roomwise.house import EngineSettings
    return EngineSettings.from_dict(data.get("engine") or {})


async def test_0_2_store_loads_into_0_3(hass, hass_storage, freezer):
    load_fixture(hass_storage, "0_2")
    freezer.move_to(saved_at("0_2") + timedelta(minutes=1))
    rw = await start(hass)
    assert hass_storage["roomwise"]["minor_version"] == 3 and rw.config.blocks_cache == {}
    assert [z.id for z in rw.config.tariff.zones] == ["z1", "z2"]
    # every automation's rows are the ones 0.2 built: the staircase stays on its 0.2 copy (version 2)
    # until the update is taken, so no row of the house moves because 0.3 started
    assert {aid: _rows_dicts(rows_of(a, rw.config.house)) for aid, a in rw.config.automations.items()} == rows_by_automation_0_2()
    assert rw.config.automations["fixture_stairs"].recipe.version == 2
    update = rw.coordinator.book.updates()["staircase"]
    assert update.library == 3 and update.mine == 2   # offered, not taken
    assert rw.config.dismissed_block_updates == {} and rw.coordinator.block_book.mine == {}


async def test_0_2_copies_get_the_librarys_words_and_no_update_for_it(hass, hass_storage, freezer):
    """The five copies whose words were recipe-only filters in 0.2 read in 0.3, with the Library's words."""
    from custom_components.roomwise.recipes import LIBRARY

    load_fixture(hass_storage, "0_2")
    freezer.move_to(saved_at("0_2") + timedelta(minutes=1))
    rw = await start(hass)
    mine = rw.coordinator.book.mine
    for rid in WORDS_0_2_COPIES:
        assert dict(mine[rid].words) == dict(LIBRARY[rid].words), rid
    assert set(rw.coordinator.book.updates()) == {"staircase"}
    # (the files aren't on this test's disk, so each runs from the store's last good text: nothing else is wrong)
    assert {p.text.split(".")[0] for ps in rw.coordinator.book.problems.values() for p in ps} <= {"The file is gone"}


def machine_state(rw, aid: str) -> str:
    return rw.runtime.runs[aid].memory["cycle.states"]["state"]


async def test_0_3_fixture_keeps_machines_mid_state(hass, hass_storage, freezer):
    load_fixture(hass_storage, "0_3")
    freezer.move_to(saved_at("0_3") + timedelta(minutes=1))
    rw = await start(hass)
    runs = rw.runtime.runs
    assert machine_state(rw, "fixture_cycle_running") == "running"
    assert any(k.endswith(":for.running.0") for k in runs["fixture_cycle_running"].timers)
    assert runs["fixture_cycle_running"].memory["cycle.states"]["held"]
    assert machine_state(rw, "fixture_cycle_finished") == "finished"
    assert any(k.endswith(":after") for k in runs["fixture_cycle_finished"].timers)


async def test_0_3_fixture_blocks_and_staircase(hass, hass_storage, freezer):
    load_fixture(hass_storage, "0_3")
    freezer.move_to(saved_at("0_3") + timedelta(minutes=1))
    rw = await start(hass)
    assert sorted(rw.config.blocks_cache) == ["cycle_states", "light_for_a_while"]
    assert sorted(rw.coordinator.block_book.mine) == ["cycle_states", "light_for_a_while"]
    stairs = rw.config.automations["fixture_stairs"]
    assert stairs.recipe.version == 3
    lights = stairs.recipe.form["lights"]
    assert lights["day"]["dimmable"] and lights["evening"]["levels"] == {"light.fixture_handrail_led": 15}
    assert "evening_pct" not in stairs.recipe.form
    assert [z.id for z in rw.config.tariff.zones] == ["z1", "z2"]
