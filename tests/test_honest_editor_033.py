"""0.3.3: an honest step editor. A distance limit needs a distance sensor; a trigger that "sees someone"
is on a sensor that can; the server refuses both on save and load, and a row stored before still loads,
with a problem line. Made-up ids throughout."""

from dataclasses import replace

import pytest
import yaml

from custom_components.roomwise.model import Action, Automation, Known, Row, Trigger, validate_rows

from .conftest import config_storage, start
from .test_websocket import ask

PRESENCE, ENERGY, DIST, LIGHT = "binary_sensor.hall_presence", "sensor.dryer_energy", "sensor.hall_distance", "light.a"


def known(blind=()):
    return Known(entities=frozenset({PRESENCE, ENERGY, DIST, LIGHT}), can_see=lambda e: e not in blind)


def rows(**trigger):
    return (Row("w", "when", triggers=(Trigger("state", **{"entity": PRESENCE, "to": "on", **trigger}),)),
            Row("t", "then", action=Action("light_on", (LIGHT,))))


def texts(rs, k=None):
    return [p.text for p in validate_rows(rs, k or known())]


def test_a_distance_limit_needs_a_distance_sensor():
    (one,) = texts(rows(within_m=1.5))
    assert "needs a distance sensor" in one and "1.5" in one
    assert texts(rows(within_m=1.5, distance=DIST)) == []
    assert texts(rows(within_m=0)) == [] and texts(rows()) == []     # no limit, nothing to say


def test_sees_someone_needs_a_sensor_that_can():
    bad = texts(rows(entity=ENERGY, within_m=1.5, distance=DIST), known({ENERGY}))
    assert len(bad) == 1 and "can’t see someone" in bad[0] and ENERGY in bad[0]
    assert texts(rows(entity=PRESENCE, within_m=1.5, distance=DIST), known({ENERGY})) == []
    assert texts(rows(entity=ENERGY, to="on"), known({ENERGY})) == []       # no limit: any entity can turn on


def test_the_owners_stored_row_says_both_things():
    got = texts(rows(entity=ENERGY, for_s=5, within_m=1.5), known({ENERGY}))
    assert len(got) == 2 and "needs a distance sensor" in got[0] and "can’t see someone" in got[1]


def stored():
    return Automation("odd", "Odd", enabled=True, rows=rows(entity=ENERGY, for_s=5, within_m=1.5))


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, stored(), replace(stored(), id="fine", name="Fine", rows=rows()))
    hass.states.async_set(PRESENCE, "off", {"device_class": "motion"})
    hass.states.async_set(ENERGY, "0", {"device_class": "energy", "unit_of_measurement": "kWh"})
    hass.states.async_set(DIST, "1.0", {"device_class": "distance", "unit_of_measurement": "m"})
    hass.states.async_set("sensor.hall_raw", "3")
    hass.states.async_set("sensor.hall_level", "3", {"unit_of_measurement": "cm"})
    hass.states.async_set("sensor.hall_power", "3", {"device_class": "power", "unit_of_measurement": "W"})
    return await start(hass)


async def test_a_stored_bad_row_loads_and_says_what_is_wrong(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    d = (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "odd"}))["result"]
    assert d["rows"][0]["triggers"][0]["within_m"] == 1.5 and "distance" not in d["rows"][0]["triggers"][0]  # not repaired
    assert set(d["row_problems"]) == {"w"} and "needs a distance sensor" in d["row_problems"]["w"]
    assert (await ask(ws, {"type": "roomwise/automation/get", "automation_id": "fine"}))["result"]["row_problems"] == {}
    problems = rw.coordinator.data["problems"]
    assert any(p["automation"] == "odd" and "distance sensor" in p["sentence"] for p in problems) or any(
        "distance sensor" in str(p) for p in problems)


async def test_save_and_load_refuse_both(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    bad = [{"id": "w", "kind": "when", "triggers": [{"kind": "state", "entity": ENERGY, "to": "on", "within_m": 1.5}]},
           {"id": "t", "kind": "then", "action": {"kind": "light_on", "targets": [LIGHT]}}]
    r = await ask(ws, {"type": "roomwise/automation/save", "automation_id": "fine", "rows": bad})
    assert list(r["result"]["errors"]) == ["w"]
    assert "distance sensor" in r["result"]["errors"]["w"] and "can’t see someone" in r["result"]["errors"]["w"]
    assert rw.config.automations["fine"].rows[0].triggers[0].entity == PRESENCE
    text = (await ask(ws, {"type": "roomwise/automation/dump", "automation_id": "fine"}))["result"]["text"]
    doc = yaml.safe_load(text)
    doc["steps"][0]["triggers"][0].update(entity=ENERGY, within_m=1.5)
    new = yaml.safe_dump(doc, sort_keys=False)
    r = (await ask(ws, {"type": "roomwise/automation/load", "automation_id": "fine", "text": new}))["result"]
    (p,) = r["problems"]                                       # at the WHEN's own line, both things said
    assert p["line"] == 2 and "distance sensor" in p["text"] and "can’t see someone" in p["text"], r
    assert rw.config.automations["fine"].rows[0].triggers[0].entity == PRESENCE
    doc["steps"][0]["triggers"][0].update(entity=PRESENCE, distance=DIST)
    fixed = yaml.safe_dump(doc, sort_keys=False)
    assert (await ask(ws, {"type": "roomwise/automation/load", "automation_id": "fine", "text": fixed}))["result"] == {"ok": True}


async def test_the_distance_picker_offers_distance_sensors(hass, rw, hass_ws_client, hass_admin_user):
    ws = await hass_ws_client(hass)
    got = {e["entity_id"] for e in (await ask(ws, {"type": "roomwise/candidates", "role": "distance"}))["result"]["entities"]}
    assert DIST in got and "sensor.hall_level" in got          # a distance class, or a length unit
    assert ENERGY not in got and "sensor.hall_power" not in got and "sensor.hall_raw" not in got
