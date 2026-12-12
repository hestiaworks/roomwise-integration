"""My blocks as Roomwise runs them: the fixtures the block book, websocket and apply tests share.

`rw_books`: Roomwise started with nothing; `.recipes` My recipes, `.blocks` My blocks.
`rw_books_running_washer`: My blocks has `cycle_states` (the Library's, copied: `GOOD_TEXT`), My
recipes a Washer recipe that uses it, and the automation Washer (on) is made from it.
`rw_hall_using_lfaw`: My blocks has `light_for_a_while`, the recipe Hall light uses it, and the
automation Hall is made from that.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.roomwise import runtime_of
from custom_components.roomwise.block_book import copy_text
from custom_components.roomwise.model import Automation, RecipeLink
from custom_components.roomwise.recipes import BLOCK_LIBRARY

from .blocktest import T0
from .conftest import config_storage, start

POWER = "sensor.washer_power"
GOOD_TEXT = copy_text(BLOCK_LIBRARY["cycle_states"])
LFAW_V1_TEXT = copy_text(BLOCK_LIBRARY["light_for_a_while"])

WASHER_RECIPE = """\
recipe: washer
name: Washer cycle
version: 1
inputs:
  power: {type: sensor, label: Power}
steps:
  - {id: washer.cycle, block: cycle_states, with: {power: $power}}
"""

HALL_RECIPE = """\
recipe: hall_light
name: Hall light
version: 1
inputs:
  sensor: {type: sensor, label: Sensor}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: hall.lit, block: light_for_a_while, with: {lights: $lights, for_s: 90}}
"""

WASHER = Automation(id="washer", name="Washer", enabled=True,
                    recipe=RecipeLink("washer", 1, {"power": POWER}))
HALL = Automation(id="hall", name="Hall", enabled=True,
                  recipe=RecipeLink("hall_light", 1, {"sensor": "binary_sensor.hall", "lights": ["light.a"]}))
PORCH = Automation(id="porch", name="Porch", enabled=True,
                   recipe=RecipeLink("hall_light", 1, {"sensor": "binary_sensor.porch", "lights": ["light.b"]}))


def folder(hass, what: str) -> Path:
    p = Path(hass.config.path("roomwise", what))
    p.mkdir(parents=True, exist_ok=True)
    return p


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    t = p.stat().st_mtime + 5  # a changed mtime, whatever the file system's resolution
    os.utime(p, (t, t))


def put(hass, what: str, fid: str, text: str) -> None:
    (folder(hass, what) / f"{fid}.yaml").write_text(text, encoding="utf-8")


def books(rt) -> SimpleNamespace:
    co = rt.coordinator
    return SimpleNamespace(recipes=co.book, blocks=co.block_book, co=co, rt=rt, runtime=rt.runtime,
                           recipes_using=lambda bid: [co.book.mine[r] for r in co.block_book.recipes_using(bid)])


@pytest.fixture
async def rw_books(hass, hass_storage, freezer):
    config_storage(hass_storage)
    freezer.move_to(T0)
    return books(await start(hass))


@pytest.fixture
async def rw_books_running_washer(hass, hass_storage, freezer):
    put(hass, "blocks", "cycle_states", GOOD_TEXT)
    put(hass, "recipes", "washer", WASHER_RECIPE)
    config_storage(hass_storage, WASHER)
    hass.states.async_set(POWER, "0", {"friendly_name": "Washer power"})
    freezer.move_to(T0)
    return books(await start(hass))


@pytest.fixture
async def rw_hall_using_lfaw(hass, hass_storage, freezer):
    put(hass, "blocks", "light_for_a_while", LFAW_V1_TEXT)
    put(hass, "recipes", "hall_light", HALL_RECIPE)
    config_storage(hass_storage, HALL)
    freezer.move_to(T0)
    return books(await start(hass))


@pytest.fixture
async def rw_hall_and_porch(hass, hass_storage, freezer):
    put(hass, "blocks", "light_for_a_while", LFAW_V1_TEXT)
    put(hass, "recipes", "hall_light", HALL_RECIPE)
    config_storage(hass_storage, HALL, PORCH)
    freezer.move_to(T0)
    return books(await start(hass))


async def ws_client(hass, hass_ws_client):
    from pytest_homeassistant_custom_component.common import CLIENT_ID

    user = await hass.auth.async_create_user("Admin", group_ids=["system-admin"])
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


_ids = iter(range(1, 10**6))


async def ws_send(hass, hass_ws_client, msg) -> dict:
    client = await ws_client(hass, hass_ws_client)
    await client.send_json({"id": next(_ids), **msg})
    return await client.receive_json()


async def ws_call(hass, hass_ws_client, msg) -> dict:
    r = await ws_send(hass, hass_ws_client, msg)
    assert r["success"], r
    return r["result"]


async def ws_error(hass, hass_ws_client, msg) -> dict:
    r = await ws_send(hass, hass_ws_client, msg)
    assert not r["success"], r
    return r["error"]


def problems_now(hass) -> list:
    co = runtime_of(hass).coordinator
    return [SimpleNamespace(**p) for p in co.data["problems"]]


def replace_line(text: str, old: str, new: str) -> str:
    assert old in text, old
    return text.replace(old, new, 1)

