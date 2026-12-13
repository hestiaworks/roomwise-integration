"""Helpers in Home Assistant: the entities automations make (`makes:`), and the house's own.

`HelperHub` keeps one entity per `HelperSpec` (`helper_specs.specs_of` over every automation's
rows), each under one device per automation (identifiers `(roomwise, <automation id>)`, named after
the automation, in its area). Renaming an automation renames its device, never an entity id: the id
is asked for once, when the entity is first made, and changes only through `async_rename` (asked
first on the page). An automation switched off leaves its helpers unavailable.

Nothing leaves Home Assistant without the owner's confirm: syncing never removes a registry entry.
A helper an edit would drop (the automation deleted, a MAKES row gone from its recipe, an optional
helper switched off, a tariff zone removed) is listed first (`removed_by`, the page asks and says
where it's used), and only then removed (`async_remove_entities`, an id it took over given back
first). One dropped where nobody could be asked (a recipe file edited by hand) stays, unavailable,
and is listed under "No longer used" (`orphans`).

House-level helpers (the electricity tariff's, the health sensor) are given by providers (`add_provider`): each says
which specs it has now and what they show; they sit under the device "Roomwise".

The sensor and binary_sensor platforms hand the hub their `async_add_entities` (`attach`); the hub
syncs after every change of the coordinator (it is one of its listeners) and each entity writes its
state then.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import engine, recipes
from .blocks.base import HelperValue
from .const import DOMAIN
from .engine import RunState
from .helper_specs import HOUSE_DEVICE, HelperSpec, specs_of

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_LOGGER = logging.getLogger(__name__)

HOUSE_NAME = "Roomwise"  # the house-level helpers' device
_DOMAIN_WORDS = {"sensor": "sensor", "binary_sensor": "binary sensor"}
_ATTR_WORDS = {"started_at": "started", "finished_at": "finished", "energy_kwh": "energy", "cost": "cost"}


@dataclass
class Provider:
    """House-level helpers: the specs it has now, and what one shows."""

    specs: Callable[[], list[HelperSpec]]
    value: Callable[[str], HelperValue | None]
    available: Callable[[], bool] = lambda: True


class HelperHub:
    def __init__(self, hass: HomeAssistant, coordinator: RoomwiseCoordinator) -> None:
        self.hass = hass
        self.co = coordinator
        self._adders: dict[str, AddEntitiesCallback] = {}
        self._entities: dict[tuple[str, str], HelperEntity] = {}
        self._unwritable: set[tuple[str, str]] = set()
        self._providers: dict[str, list[Provider]] = {}  # several may share the house device
        self._unsub: Callable[[], None] | None = None
        self._unsure: set[str] = set()  # automations whose rows couldn't be built at the last look
        self._sig: tuple | None = None  # what `sync` last made the registries match

    # ---- what there should be -----------------------------------------------------------

    def add_provider(self, automation_id: str, provider: Provider) -> None:
        self._providers.setdefault(automation_id, []).append(provider)

    def _provider(self, automation_id: str, key: str | None) -> Provider | None:
        """The provider (of the house device's, say) that has this helper."""
        for p in self._providers.get(automation_id, ()):
            if key is None or any(spec.key == key for spec in p.specs()):
                return p
        return None

    def zones(self) -> list[str]:
        """The electricity tariff's zones by name (helpers made per zone: `each: zone`)."""
        return [z.name for z in self.co.config.tariff.zones]

    def specs(self) -> dict[tuple[str, str], HelperSpec]:
        """Every helper there should be now, switched-off optional ones included."""
        out: dict[tuple[str, str], HelperSpec] = {}
        self._unsure: set[str] = set()
        for a in self.co.config.automations.values():
            try:
                rows = self.co.rows_of(a)
            except Exception:  # noqa: BLE001 - one that can't be built keeps what it had
                self._unsure.add(a.id)
                continue
            for spec in specs_of(a, rows, self.zones()):
                out[(a.id, spec.key)] = spec
        for aid, providers in self._providers.items():
            for provider in providers:
                for spec in provider.specs():
                    out[(aid, spec.key)] = spec
        return out

    def _settled(self, automation_id: str) -> bool:
        """Whether the automation's rows say what it makes (a broken one keeps what it had)."""
        if automation_id in self._providers:
            return True
        a = self.co.config.automations.get(automation_id)
        if a is None:
            return True
        if automation_id in self.co.broken or automation_id in self._unsure:
            return False
        return a.recipe is None or a.recipe.id in recipes.RECIPES

    def value(self, automation_id: str, key: str) -> HelperValue | None:
        """What a helper shows now; None: nothing (the entity is unavailable)."""
        if automation_id in self._providers:
            provider = self._provider(automation_id, key)
            return provider.value(key) if provider is not None else None
        a = self.co.config.automations.get(automation_id)
        if a is None:
            return None
        now = dt_util.utcnow()
        run = self.co.runtime.runs.get(a.id, RunState.empty())
        try:
            return engine.helper_values(a, self.co.rows_of(a), run, self.co.ctx(now, a)).get(key)
        except Exception:  # noqa: BLE001 - a block that can't say leaves its helper unavailable
            _LOGGER.debug("Roomwise: %s can't say what its helper %s shows", a.name, key, exc_info=True)
            return None

    def available(self, automation_id: str, key: str | None = None) -> bool:
        if automation_id in self._providers:
            provider = self._provider(automation_id, key)
            return provider is not None and provider.available()
        a = self.co.config.automations.get(automation_id)
        return a is not None and a.enabled

    def entity_id(self, automation_id: str, key: str) -> str | None:
        spec = self.specs().get((automation_id, key))
        if spec is None:
            return None
        return er.async_get(self.hass).async_get_entity_id(spec.domain, DOMAIN, spec.unique_id)

    # ---- keeping Home Assistant in step -----------------------------------------------------

    @callback
    def attach(self, domain: str, add: AddEntitiesCallback) -> Callable[[], None]:
        """A platform is ready: its entities are made now and whenever a spec appears."""
        self._adders[domain] = add
        if self._unsub is None:
            self._unsub = self.co.async_add_listener(self.sync)
        self.sync()

        def detach() -> None:
            self._sig = None
            self._adders.pop(domain, None)
            for k in [k for k, e in self._entities.items() if e.spec.domain == domain]:
                self._entities.pop(k, None)
            if not self._adders and self._unsub is not None:
                self._unsub()
                self._unsub = None
        return detach

    async def async_sync(self) -> None:
        self.sync()

    @callback
    def sync(self) -> None:
        """Entities and devices made, renamed or removed to match the specs; then each entity
        writes its state."""
        specs = self.specs()
        autos = self.co.config.automations
        sig = (tuple(specs.items()), tuple((a.id, a.name, a.area_id) for a in autos.values()),
               frozenset(self._adders), frozenset(self._unsure | set(self.co.broken)))
        if sig != self._sig:  # only a change of what there should be touches the registries
            self._sig = sig
            self._reconcile(specs)
        self._write_states()

    def _write_states(self) -> None:
        """Each entity writes its state; one that can't (a machine state its helper's options: leave
        out) is logged once and the rest go on."""
        for key, entity in self._entities.items():
            if entity.hass is not None and entity.entity_id is not None and entity.platform is not None:
                try:
                    entity.async_write_ha_state()
                except Exception as err:  # noqa: BLE001 - one helper never stops the others
                    if key not in self._unwritable:
                        self._unwritable.add(key)
                        _LOGGER.warning("Roomwise: %s can't show its state: %s", entity.entity_id, err)
                else:
                    self._unwritable.discard(key)

    def _reconcile(self, specs: dict[tuple[str, str], HelperSpec]) -> None:
        """Entities made for new specs and told of changed ones. A spec switched off or gone leaves
        its entity unavailable — never removed here (only on the owner's confirm)."""
        new: dict[str, list[HelperEntity]] = {}
        for k, spec in specs.items():
            entity = self._entities.get(k)
            if entity is not None:
                entity.spec = spec
                continue
            if spec.enabled and spec.domain in self._adders:
                entity = make_entity(self, spec)
                self._entities[k] = entity
                new.setdefault(spec.domain, []).append(entity)
        self._devices({k[0] for k, s in specs.items() if s.enabled})
        for domain, entities in new.items():
            self._adders[domain](entities)

    def _devices(self, wanted: set[str]) -> None:
        """One device per automation that makes something (named after it, in its area); the
        house's "Roomwise" while a provider has helpers. Others of this entry are removed."""
        devices = dr.async_get(self.hass)
        areas = ar.async_get(self.hass)
        entry_id = self.co.entry.entry_id
        for aid in wanted:
            a = self.co.config.automations.get(aid)
            name = a.name if a is not None else HOUSE_NAME
            area = a.area_id if a is not None and a.area_id and areas.async_get_area(a.area_id) else None
            dev = devices.async_get_or_create(config_entry_id=entry_id, identifiers={(DOMAIN, aid)}, name=name,
                                              manufacturer="Roomwise", entry_type=dr.DeviceEntryType.SERVICE)
            if dev.name != name or (a is not None and dev.area_id != area):
                devices.async_update_device(dev.id, name=name, area_id=area)
        reg = er.async_get(self.hass)
        for dev in dr.async_entries_for_config_entry(devices, entry_id):
            ids = {i for d, i in dev.identifiers if d == DOMAIN}
            # a device still holding an entity stays: removing it would remove the entity unasked
            if ids and not ids & wanted and all(self._settled(i) for i in ids) \
                    and not er.async_entries_for_device(reg, dev.id, include_disabled_entities=True):
                devices.async_remove_device(dev.id)

    # ---- asked from the page ---------------------------------------------------------------

    @callback
    def async_remove(self, automation_id: str) -> None:
        """A deleted automation's helpers (the page asked first), out of the entity registry with its
        device: exactly its own — the entities on its device and its specs' unique ids, never ids
        that only start the same (`hall` and `hall_2`)."""
        self._sig = None
        reg = er.async_get(self.hass)
        devices = dr.async_get(self.hass)
        dev = devices.async_get_device({(DOMAIN, automation_id)})
        uids = {spec.unique_id for (aid, _k), spec in self.specs().items() if aid == automation_id}
        doomed = {e.entity_id for e in er.async_entries_for_config_entry(reg, self.co.entry.entry_id)
                  if e.domain in _DOMAIN_WORDS and (e.unique_id in uids or (dev is not None and e.device_id == dev.id))}
        for k in [k for k in self._entities if k[0] == automation_id]:
            self._entities.pop(k, None)
        for eid in doomed:
            reg.async_remove(eid)
        if dev is not None:
            devices.async_remove_device(dev.id)

    def specs_of(self, a, rows=None) -> dict[tuple[str, str], HelperSpec]:
        """One automation's helpers as it would make them (`rows`: as it would run; default its
        rows now). Empty when its rows can't be built."""
        if rows is None:
            try:
                rows = recipes.rows_of(a, self.co.config.house, self.co.config.engine)
            except Exception:  # noqa: BLE001 - nothing to say about one that can't be built
                return {}
        return {(a.id, spec.key): spec for spec in specs_of(a, rows, self.zones())}

    def removed_by(self, before: Mapping[tuple[str, str], HelperSpec],
                   after: Mapping[tuple[str, str], HelperSpec]) -> list[dict[str, Any]]:
        """The helpers in Home Assistant a change would take away: on before, and after gone, switched
        off, or under another unique id. `[{key, id, name, sub}]`."""
        reg = er.async_get(self.hass)
        out: list[dict[str, Any]] = []
        for k, spec in before.items():
            if not spec.enabled:
                continue
            new = after.get(k)
            if new is not None and new.enabled and new.unique_id == spec.unique_id:
                continue
            if (eid := reg.async_get_entity_id(spec.domain, DOMAIN, spec.unique_id)) is None:
                continue
            out.append({"key": list(k), "id": eid, "name": spec.name, "sub": _DOMAIN_WORDS[spec.domain],
                        "domain": spec.domain, "unique_id": spec.unique_id})
        return out

    async def async_remove_entities(self, items: list[dict[str, Any]]) -> None:
        """Helpers the owner confirmed removing: an entity id one took over is given back first
        (the old entity gets its id again), then it leaves the entity registry."""
        from . import moving, takeover

        reg = er.async_get(self.hass)
        for item in items:
            aid, key = item["key"]
            if key in self.co.config.taken_ids.get(aid, {}):
                a = self.co.config.automations.get(aid)
                if a is not None and key == moving.CYCLE:
                    await moving.async_give_back_cycle(self.hass, self.co, a)
                else:
                    await takeover.async_give_back(self.hass, self.co, aid, key)
            self._entities.pop((aid, key), None)
            if (eid := reg.async_get_entity_id(item["domain"], DOMAIN, item["unique_id"])) is not None:
                reg.async_remove(eid)
        self._sig = None
        self.co.notify()

    def orphans(self) -> list[Any]:
        """Registry entries of Roomwise's helpers that no automation (nor the house) makes any more —
        a recipe edited by hand dropped them; none while any automation's rows can't be read."""
        specs = self.specs()
        if self._unsure or self.co.broken or not all(self._settled(aid) for aid in self.co.config.automations):
            return []
        made = {s.unique_id for s in specs.values() if s.enabled}
        reg = er.async_get(self.hass)
        return [e for e in er.async_entries_for_config_entry(reg, self.co.entry.entry_id)
                if e.domain in _DOMAIN_WORDS and e.platform == DOMAIN and e.unique_id not in made]

    def _kinds(self, aid: str, key: str, spec: HelperSpec) -> str:
        """Its states and attributes in words, as Washing machine · Now says them: "idle · running ·
        finished, with started, finished, energy and cost"."""
        words = " · ".join(spec.options) if spec.options else _DOMAIN_WORDS[spec.domain]
        try:
            v = self.value(aid, key) if spec.enabled else None
        except Exception:  # noqa: BLE001 - only words
            v = None
        attrs = [_ATTR_WORDS.get(k, k.replace("_", " ")) for k in (v.attrs if v is not None else {}) if k != "last_reset"]
        if attrs:
            words += ", with " + (attrs[0] if len(attrs) == 1 else ", ".join(attrs[:-1]) + " and " + attrs[-1])
        return words

    def made(self, automation_id: str | None = None) -> list[dict[str, Any]]:
        """The helpers as the page lists them: all ("Made by Roomwise"), or one automation's."""
        out: list[dict[str, Any]] = []
        for (aid, key), spec in self.specs().items():
            if automation_id is not None and aid != automation_id:
                continue
            eid = self.entity_id(aid, key)
            state = self.hass.states.get(eid) if eid else None
            shown = state.state if state is not None else ""
            a = self.co.config.automations.get(aid)
            if automation_id is not None:
                out.append({"key": key, "name": spec.name, "id": eid or spec.entity_id, "state": shown,
                            "sub": _DOMAIN_WORDS[spec.domain], "optional": spec.optional, "enabled": spec.enabled,
                            "kinds": self._kinds(aid, key, spec), "unit": spec.unit})
                continue
            if not spec.enabled:
                continue
            by = a.name if a is not None else HOUSE_NAME
            room = self.co.area_name(a) if a is not None else "House"
            out.append({"name": spec.name, "by": by, "id": eid or spec.entity_id, "state": shown,
                        "sub": f"{_DOMAIN_WORDS[spec.domain]} · {room}", "automation_id": aid if a is not None else None})
        return out


def make_entity(hub: HelperHub, spec: HelperSpec) -> HelperEntity:
    if spec.domain == "binary_sensor":
        from .binary_sensor import RoomwiseHelperBinarySensor
        return RoomwiseHelperBinarySensor(hub, spec)
    from .sensor import RoomwiseHelperSensor
    return RoomwiseHelperSensor(hub, spec)


class HelperEntity(Entity):
    """Shows what its block (or the house setting) works out; it does nothing itself."""

    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, hub: HelperHub, spec: HelperSpec) -> None:
        self._hub = hub
        self.spec = spec
        self._attr_unique_id = spec.unique_id
        self.entity_id = spec.entity_id  # asked for when it is first made; the registry keeps it after
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, spec.automation_id or HOUSE_DEVICE)})

    @property
    def name(self) -> str:
        return self.spec.name

    def _value(self) -> HelperValue | None:
        return self._hub.value(self.spec.automation_id, self.spec.key)

    @property
    def available(self) -> bool:
        if not self.spec.enabled or not self._hub.available(self.spec.automation_id, self.spec.key):
            return False
        v = self._value()
        return v is not None and v.available

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        v = self._value()
        return dict(v.attrs) if v is not None and v.attrs else None
