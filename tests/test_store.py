"""The three stores: defaults on first load, round trips, what history keeps."""

from datetime import timedelta

from custom_components.roomwise.activity import Entry
from custom_components.roomwise.engine import RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.store import ConfigStore, HistoryStore, RuntimeStore

from .blocktest import T0, m, s
from .conftest import echo_automation


async def test_first_load_writes_defaults_at_once(hass, hass_storage):
    config, runtime, history = ConfigStore(hass), RuntimeStore(hass), HistoryStore(hass)
    for store in (config, runtime, history):
        await store.async_load()
    assert hass_storage["roomwise"]["data"]["house"] == HouseSettings().to_dict()
    assert hass_storage["roomwise.runtime"]["data"]["runs"] == {}
    assert hass_storage["roomwise.history"]["data"] == {"activity": [], "trips": {}}
    assert (hass_storage["roomwise"]["version"], hass_storage["roomwise"]["minor_version"]) == (1, 2)  # 0.2
    assert hass_storage["roomwise.runtime"]["minor_version"] == hass_storage["roomwise.history"]["minor_version"] == 1


async def test_config_round_trip(hass, hass_storage):
    config = ConfigStore(hass)
    await config.async_load()
    config.house = HouseSettings(off_after_s=90)
    config.automations["echo_auto"] = echo_automation()
    config.imported["1000000000001"] = {"as": None, "at": None}
    config.lights["light.a"] = {"steps": [10, 50, 100]}
    config.gentle_rooms["bedroom"] = "abcd1234"
    await config.async_save()
    again = ConfigStore(hass)
    await again.async_load()
    assert again.house.off_after_s == 90 and again.automations["echo_auto"] == echo_automation()
    assert again.imported == {"1000000000001": {"as": None, "at": None}} and again.lights == {"light.a": {"steps": [10, 50, 100]}}
    assert again.gentle_rooms == {"bedroom": "abcd1234"}


async def test_runtime_round_trip(hass, hass_storage):
    runtime = RuntimeStore(hass)
    await runtime.async_load()
    runtime.runs["echo_auto"] = RunState(memory={"echo": {"seen": ["trigger"]}}, timers={"echo:late": T0}, pending={})
    runtime.holds.hold("light.a", "echo_auto", T0)
    runtime.lights["light.a"] = {"step": 2, "up": True}
    runtime.last_seen, runtime.clean_stop = T0, True
    await runtime.async_save_now()
    again = RuntimeStore(hass)
    await again.async_load()
    assert again.runs == runtime.runs and again.holds.holders("light.a") == ("echo_auto",)
    assert again.lights == {"light.a": {"step": 2, "up": True}}
    assert again.last_seen == T0 and again.clean_stop is True


def entry(at, automation_id="echo_auto", what="Light A on"):
    return Entry(at, automation_id, "House", what, "Echo", "Light A went on.")


async def test_history_keeps_14_days_and_filters(hass, hass_storage):
    history = HistoryStore(hass)
    await history.async_load()
    history.add(entry(T0 - timedelta(days=15), what="old"))
    history.add(entry(T0 - m(1), what="other", automation_id="other"))
    history.add(entry(T0))
    assert [e.what for e in history.entries(T0 - timedelta(days=30), T0 + s(1))] == ["other", "Light A on"]
    assert [e.what for e in history.entries(T0 - m(5), T0 + s(1), "echo_auto")] == ["Light A on"]
    await history.async_flush()
    again = HistoryStore(hass)
    await again.async_load()
    assert again.entries(T0 - m(5), T0 + s(1)) == history.entries(T0 - m(5), T0 + s(1))


async def test_trips_keep_30_days(hass, hass_storage):
    history = HistoryStore(hass)
    await history.async_load()
    history.add_trip("stairs", {"at": T0 - timedelta(days=31), "dir": "up"})
    history.add_trip("stairs", {"at": T0, "dir": "down", "s": 4.2})
    assert history.trips("stairs", T0 - timedelta(days=40), T0 + s(1)) == [{"at": T0, "dir": "down", "s": 4.2}]
    await history.async_flush()
    again = HistoryStore(hass)
    await again.async_load()
    assert again.trips("stairs", T0 - m(1), T0 + s(1)) == [{"at": T0, "dir": "down", "s": 4.2}]
