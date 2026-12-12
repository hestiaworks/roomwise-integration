"""Roomwise: room-by-room automations for Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from . import moving, takeover, websocket
from .const import DOMAIN
from .coordinator import RoomwiseCoordinator
from .page import async_register_page, async_setup_page_assets, async_unregister_page
from .store import ConfigStore, HistoryStore, RuntimeStore, async_remove_all

# the gentle cover of each Gentle curtains automation; the helpers automations make (and the house's)
PLATFORMS = [Platform.COVER, Platform.SENSOR, Platform.BINARY_SENSOR]


@dataclass
class Runtime:
    """What a loaded entry holds; later tasks add the fields."""

    entry: ConfigEntry
    config: ConfigStore
    runtime: RuntimeStore
    history: HistoryStore
    coordinator: RoomwiseCoordinator


def runtime_of(hass: HomeAssistant) -> Runtime | None:
    runtimes = hass.data.get(DOMAIN, {})
    return next(iter(runtimes.values()), None)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    config, runtime, history = ConfigStore(hass), RuntimeStore(hass), HistoryStore(hass)
    for store in (config, runtime, history):
        await store.async_load()
    coordinator = RoomwiseCoordinator(hass, entry, config, runtime, history)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = Runtime(entry, config, runtime, history, coordinator)
    websocket.async_register(hass)
    try:
        await coordinator.block_book.async_load()  # My blocks, read in the executor: recipes use them
        await coordinator.book.async_load()  # My recipes, read in the executor
        # at every start, if the owner asked for copies when adding Roomwise: new ones, switched off
        await coordinator.async_import_old()
        await coordinator.async_import_gentle()  # the gentle_cover rooms are read either way
        await coordinator.async_import_appliance_cycles()
        await coordinator.async_start()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        # an entity-id takeover (or give-back) a restart cut short is finished, its entities now made
        await takeover.async_finish_pending(hass, coordinator)
        # Wall switches: MQTT is waited for in the background, never holding up setup (or a motion light)
        entry.async_create_background_task(hass, coordinator.async_hear_buttons(), "roomwise mqtt")
        await async_setup_page_assets(hass)
        async_register_page(hass)
    except BaseException:
        # a failed setup is not unloaded: nothing of this entry may keep running
        hass.data[DOMAIN].pop(entry.entry_id, None)
        async_unregister_page(hass)
        await coordinator.async_stop()
        raise
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    async_unregister_page(hass)
    rt: Runtime | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if rt is not None:
        await rt.coordinator.async_stop()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Uninstalled: every entity id Roomwise took over is given back (the old room's gentle cover
    gets its own id again), then Roomwise's three stores are removed, so a later install
    starts afresh instead of acting at once on what was switched on. The old automations stay as
    they are (the README says to switch each automation off with "turn the old one on" first)."""
    config = ConfigStore(hass)
    await config.async_load()
    holder = SimpleNamespace(config=config)
    for aid, held in list(config.taken_ids.items()):
        if (a := config.automations.get(aid)) is not None:
            await moving.async_give_back(hass, holder, a)
        else:  # a house setting's (the electricity tariff's)
            for key in list(held):
                await takeover.async_give_back(hass, holder, aid, key)
    await async_remove_all(hass)
