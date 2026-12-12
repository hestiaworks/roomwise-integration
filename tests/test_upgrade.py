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

from custom_components.roomwise.store import CONFIG_KEY, HISTORY_KEY, RUNTIME_KEY

from .conftest import start

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_RELEASES = ("0_1",)
FIXTURE_AUTOMATION_IDS = {
    "0_1": {"fixture_stairs", "fixture_kitchen_motion", "fixture_bath_fan", "fixture_hall_switch",
            "fixture_curtains", "fixture_washer", "fixture_boiler_recovery", "fixture_watchdog",
            "fixture_ha_start", "fixture_tariff", "fixture_landing_copy"},
}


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
    assert rw.runtime.holds.holders("light.fixture_kitchen_led") == ("fixture_stairs", "fixture_kitchen_motion")


async def test_0_1_fixture_keeps_what_the_upgrade_must_carry(hass, hass_storage, freezer):
    """The 0.1 fixture has the mid-run things later tasks rely on (and loads them)."""
    load_fixture(hass_storage, "0_1")
    freezer.move_to(saved_at("0_1") + timedelta(minutes=1))
    rw = await start(hass)
    landing = rw.config.automations["fixture_landing_copy"]
    assert landing.recipe is None and landing.made_from == "staircase"
    assert landing.rows[0].settings == {"within_m": 2.2}
    assert rw.config.cover_ids == {"fixture_curtains": {"own": "cover.bedroom_curtains_gentle",
                                                        "old": "cover.bedroom_sunrise"}}
    assert "act:light.fixture_kitchen_led" in rw.runtime.runs["fixture_stairs"].pending
    assert rw.runtime.lights["light.fixture_hall_led"] == {"step": 40, "up": True}
    history = _read("0_1", HISTORY_KEY)["data"]
    assert len(history["activity"]) >= 20 and len(history["trips"]["fixture_stairs"]) == 5
