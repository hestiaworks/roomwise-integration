"""The electricity tariff in Home Assistant: a house setting, not an automation.

While it is switched on, Roomwise makes `sensor.electricity_tariff` (the zone's name),
`sensor.electricity_price` (its price, `<currency>/kWh`) and, while `tariff_zones.night_zone` names
one, `binary_sensor.night_tariff` — under the device "Roomwise" (`HelperHub` provider). At each zone
change (armed at `next_change`) and at start, every utility meter listed sets its tariff select to
the option that equals the zone's name (any case); a meter with no such option is a Problem. A price
sensor's changes reach the price entity at once.

Switching it on follows the moving rules: the old ones it replaces (the Home Assistant tariff
automation, a switched-on Roomwise Tariff sync automation driving the same selects) are turned off in
the same step (`OldStillOn` unless asked), anything failing turns back on what was turned off, and
the existing `sensor.electricity_price` / `binary_sensor.night_tariff` ids are taken over
(`takeover.py`) so their history carries on. An old Home Assistant automation turned on again pauses
the setting (and gives the ids back). Switching it off, asked to, gives the ids back and turns the old
Home Assistant automations on again (a Roomwise Tariff sync stays off: the owner switches it on).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, time, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import problems, takeover
from .activity import Entry, old_back_on
from .blocks.base import HelperValue, Link, TariffNow
from .const import DOMAIN
from .helper_specs import HOUSE_DEVICE, HelperSpec
from .helpers import Provider
from .model import Replaced
from .moving import OLD_ON, OldStillOn
from .recipes import is_tariff_sync
from .tariff_zones import Tariff, Zone, bars, check, next_change, night_zone, price_of, zone_at, zone_words

if TYPE_CHECKING:
    from .coordinator import RoomwiseCoordinator

_LOGGER = logging.getLogger(__name__)

TARIFF_RECIPE = "tariff"  # 0.1's Tariff sync recipe: its automations drive the same selects
ROOMWISE = "roomwise"     # a Replaced kind here only: a switched-on Roomwise automation
# key → (domain, object id, unique id, name)
ENTITIES = {
    "zone": ("sensor", "electricity_tariff", "roomwise_tariff_zone", "Electricity tariff"),
    "price": ("sensor", "electricity_price", "roomwise_tariff_price", "Electricity price"),
    "night": ("binary_sensor", "night_tariff", "roomwise_tariff_night", "Night tariff"),
}
TAKEN = ("price", "night")  # the ids taken over from what the old setup made


class Electricity:
    def __init__(self, hass: HomeAssistant, co: RoomwiseCoordinator) -> None:
        self.hass = hass
        self.co = co
        self.lock = asyncio.Lock()
        self.needs_removal: set[str] = set()  # old YAML entities holding an id Roomwise would take
        self._timer: Callable[[], None] | None = None
        self._prices: Callable[[], None] | None = None
        self._old: Callable[[], None] | None = None
        co.helpers.add_provider(HOUSE_DEVICE, Provider(self.specs, self.value, self.available))

    @property
    def tariff(self) -> Tariff:
        return self.co.config.tariff

    # ---- what it shows ------------------------------------------------------------------

    def specs(self) -> list[HelperSpec]:
        """Its entities: made once it is first switched on, kept (unavailable) while it is off."""
        t = self.tariff
        reg = er.async_get(self.hass)
        if not t.zones or not (t.enabled or any(
                reg.async_get_entity_id(d, DOMAIN, uid) for d, _, uid, _ in ENTITIES.values())):
            return []
        keys = ["zone", "price"] + (["night"] if night_zone(t.zones) is not None else [])
        out = []
        for key in keys:
            domain, object_id, uid, name = ENTITIES[key]
            out.append(HelperSpec(
                HOUSE_DEVICE, key, domain, name, object_id, "", key, False, True,
                device_class="enum" if key == "zone" else None,
                unit=f"{t.currency}/kWh" if key == "price" else None,
                state_class="measurement" if key == "price" else None,
                options=tuple(z.name for z in t.zones) if key == "zone" else (), uid=uid))
        return out

    def available(self) -> bool:
        return self.tariff.enabled

    def zone_now(self, now: datetime | None = None) -> Zone | None:
        if not self.tariff.enabled:
            return None
        return zone_at(now or dt_util.utcnow(), self.tariff.zones, dt_util.get_default_time_zone())

    def now(self, now: datetime | None = None) -> TariffNow | None:
        """What blocks read (`Ctx.tariff`)."""
        zone = self.zone_now(now)
        if zone is None:
            return None
        return TariffNow(zone.name, price_of(zone, self.co.states_view), self.tariff.currency,
                         tuple(z.name for z in self.tariff.zones))

    def value(self, key: str) -> HelperValue | None:
        zone = self.zone_now()
        if zone is None:
            return None
        if key == "zone":
            return HelperValue(zone.name)
        if key == "price":
            price = price_of(zone, self.co.states_view)
            return HelperValue(price, available=price is not None)
        if key == "night":
            return HelperValue(zone == night_zone(self.tariff.zones))
        return None

    # ---- running ------------------------------------------------------------------------

    async def async_start(self) -> None:
        self._watch()
        if self.tariff.enabled:
            await self._check_old()
        if self.tariff.enabled:
            await self._retry_takes()
            await self.async_set_meters()
        self._arm()

    def stop(self) -> None:
        for name in ("_timer", "_prices", "_old"):
            if (unsub := getattr(self, name)) is not None:
                unsub()
                setattr(self, name, None)

    def _arm(self) -> None:
        if self._timer is not None:
            self._timer()
            self._timer = None
        if not self.tariff.enabled:
            return
        at = next_change(dt_util.utcnow(), self.tariff.zones, dt_util.get_default_time_zone())
        if at is not None:
            self._timer = async_track_point_in_utc_time(self.hass, self._changed, at)

    async def _changed(self, _now: datetime) -> None:
        self._timer = None
        self.co.helpers.sync()
        await self.async_set_meters()
        self._arm()

    def _watch(self) -> None:
        """Price sensors (their changes reach the price entity) and the old HA automations (one
        turned on again pauses the setting)."""
        for name in ("_prices", "_old"):
            if (unsub := getattr(self, name)) is not None:
                unsub()
                setattr(self, name, None)
        sensors = sorted({z.price for z in self.tariff.zones if isinstance(z.price, str)})
        if sensors:
            self._prices = async_track_state_change_event(self.hass, sensors, self._price_changed)
        olds = [r.id for r in self.tariff.replaces if r.kind == "automation"]
        if olds:
            self._old = async_track_state_change_event(self.hass, olds, self._old_changed)

    @callback
    def _price_changed(self, _event: Event) -> None:
        self.co.helpers.sync()

    @callback
    def _old_changed(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or new.state != "on" or (old is not None and old.state == "on") or not self.tariff.enabled:
            return
        r = next((r for r in self.tariff.replaces if r.id == event.data["entity_id"]), None)
        if r is not None:
            self.hass.async_create_task(self._pause(r))

    async def _check_old(self) -> None:
        """At start: an old one turned on while Roomwise was not running pauses the setting."""
        for r in self.tariff.replaces:
            if r.kind == "automation" and self._is_on(r):
                await self._pause(r)
                return

    async def _pause(self, r: Replaced) -> None:
        async with self.lock:
            if not self.tariff.enabled:
                return
            await self._set(replace(self.tariff, enabled=False, paused_reason=OLD_ON))
            await self._give_back()
            what, why, sentence = old_back_on(r.name, problems.TARIFF)
            _LOGGER.warning("%s", sentence)
            self.co.history.add(Entry(dt_util.utcnow(), None, "House", what, why, sentence,
                                      (Link("blk", r.name, "on again"), Link("blk", problems.TARIFF, "paused")),
                                      key=True))
            self._arm()

    async def async_set_meters(self) -> None:
        """Every meter's tariff select to the zone now (only those not already there)."""
        zone = self.zone_now()
        if zone is None:
            return
        for meter in self.tariff.meters:
            state = self.hass.states.get(meter)
            if state is None:
                continue
            option = next((o for o in state.attributes.get("options") or () if str(o).casefold() == zone.name.casefold()),
                          None)
            if option is None or state.state == option:
                continue  # no option for it: a Problem says so
            context = Context()
            self.co.own.add(context.id, HOUSE_DEVICE)
            try:
                await self.hass.services.async_call("select", "select_option", {"entity_id": [meter], "option": option},
                                                    blocking=True, context=context)
            except Exception:  # noqa: BLE001 - one meter must never stop the others
                _LOGGER.exception("Roomwise: could not set %s to %s", meter, option)

    # ---- the page's problems -------------------------------------------------------------

    def problems(self) -> list[problems.Problem]:
        t = self.tariff
        meters: dict[str, tuple[str, tuple[str, ...]]] = {}
        for meter in t.meters:
            state = self.hass.states.get(meter)
            if state is not None:
                meters[meter] = (state.attributes.get("friendly_name", meter), tuple(state.attributes.get("options") or ()))
        paused_by = None
        if not t.enabled and t.paused_reason == OLD_ON:
            on = [r for r in t.replaces if r.kind == "automation" and self._is_on(r)]
            paused_by = (on or list(t.replaces) or [Replaced("automation", "", "The old automation")])[0].name
        own = {_entity_id(k): self._own_id(k) for k in TAKEN}
        return problems.tariff_problems(t.zones if t.enabled else (), meters, paused_by=paused_by,
                                        needs_removal=tuple(sorted(self.needs_removal)), own_ids=own)

    # ---- switching on and off ------------------------------------------------------------------

    def olds(self) -> list[Replaced]:
        """What it replaces: the stored old ones, and every switched-on Roomwise Tariff sync that
        drives one of its meters."""
        out = list(self.tariff.replaces)
        meters = set(self.tariff.meters)
        for a in self.co.config.automations.values():
            if a.enabled and a.recipe is not None and is_tariff_sync(a.recipe.id) \
                    and meters & set(a.recipe.form.get("selects") or ()):
                out.append(Replaced(ROOMWISE, a.id, a.name))
        return out

    def _is_on(self, r: Replaced) -> bool:
        if r.kind == ROOMWISE:
            a = self.co.config.automations.get(r.id)
            return a is not None and a.enabled
        state = self.hass.states.get(r.id)
        return state is not None and state.state == "on"

    async def _turn(self, r: Replaced, on: bool) -> None:
        if r.kind == ROOMWISE:
            if on:
                await self.co.async_switch_on(r.id)
            else:
                await self.co.async_switch_off(r.id)
            return
        if r.kind != "automation":
            raise HomeAssistantError(f"Roomwise can't turn ‘{r.name}’ off yet")
        context = Context()
        self.co.own.add(context.id, HOUSE_DEVICE)
        await self.hass.services.async_call("automation", "turn_on" if on else "turn_off", {"entity_id": [r.id]},
                                            blocking=True, context=context)

    async def _set(self, t: Tariff) -> None:
        self.co.config.tariff = t
        await self.co.config.async_save()
        self._watch()
        self.co.notify()

    def _own_id(self, key: str) -> str | None:
        domain, _, uid, _ = ENTITIES[key]
        return er.async_get(self.hass).async_get_entity_id(domain, DOMAIN, uid)

    async def _take(self, key: str) -> None:
        """Roomwise's entity takes the old one's id (its registry entry made first, so the id it
        has meanwhile is known); a YAML one is left to the owner (a Problem says so)."""
        domain, object_id, uid, _ = ENTITIES[key]
        eid = f"{domain}.{object_id}"
        reg = er.async_get(self.hass)
        old = reg.async_get(eid)
        if (old is None and self.hass.states.get(eid) is None) or (old is not None and old.platform == DOMAIN):
            self.needs_removal.discard(eid)
            return  # free (Roomwise's entity gets it when made), or already Roomwise's
        reg.async_get_or_create(domain, DOMAIN, uid, suggested_object_id=object_id,
                                config_entry=self.co.entry, original_name=ENTITIES[key][3])
        try:
            done = await takeover.async_take(self.hass, self.co, HOUSE_DEVICE, key, domain, uid, eid)
        except Exception:  # noqa: BLE001 - the tariff runs anyway, under its own id
            _LOGGER.exception("Roomwise: could not take over %s", eid)
            return
        if done == "needs_removal":
            self.needs_removal.add(eid)
        else:
            self.needs_removal.discard(eid)

    async def _retry_takes(self) -> None:
        for key in TAKEN:
            if key == "night" and night_zone(self.tariff.zones) is None:
                continue
            await self._take(key)

    async def _give_back(self, keys=TAKEN) -> None:
        for key in keys:
            await takeover.async_give_back(self.hass, self.co, HOUSE_DEVICE, key)

    async def async_enable(self, turn_old_off: bool) -> None:
        async with self.lock:
            t = self.tariff
            if not t.zones or check(t.zones):
                raise HomeAssistantError("Set the zones first: every minute belongs to one zone.")
            olds = self.olds()
            on = [r for r in olds if self._is_on(r)]
            if on and not turn_old_off:
                raise OldStillOn([r.name for r in on])
            turned: list[Replaced] = []
            try:
                for r in on:
                    await self._turn(r, False)
                    if self._is_on(r):
                        raise HomeAssistantError(f"‘{r.name}’ is still on, so the Electricity tariff stays off")
                    turned.append(r)
                if again := [r for r in olds if self._is_on(r)]:
                    raise HomeAssistantError(f"‘{again[0].name}’ is on again, so the Electricity tariff stays off")
            except Exception:
                for r in reversed(turned):
                    try:
                        await self._turn(r, True)
                    except Exception:  # noqa: BLE001 - the first failure is the one raised
                        _LOGGER.exception("Roomwise: could not turn the old ‘%s’ back on", r.name)
                raise
            await self._set(replace(t, enabled=True, paused_reason=None))
            await self._retry_takes()
            self.co.notify()
            await self.async_set_meters()
            self._arm()

    async def async_disable(self, turn_old_on: bool) -> None:
        async with self.lock:
            await self._set(replace(self.tariff, enabled=False, paused_reason=None))
            self._arm()
            if not turn_old_on:
                return
            await self._give_back()
            failed: list[Exception] = []
            for r in self.tariff.replaces:
                if r.kind != "automation":
                    continue
                try:
                    await self._turn(r, True)
                except Exception as err:  # noqa: BLE001 - every old one is tried; the first failure is raised
                    failed.append(err)
            if failed:
                raise failed[0]

    async def async_save(self, t: Tariff) -> list[str]:
        """The page's zones, meters and currency (on/off and what it replaces stay as they are);
        the `check` words when the zones don't cover every minute once."""
        if errors := check(t.zones):
            return errors
        async with self.lock:
            old = self.tariff
            new = replace(t, enabled=old.enabled, paused_reason=old.paused_reason, replaces=old.replaces)
            if night_zone(new.zones) is None and night_zone(old.zones) is not None:
                await self._give_back(("night",))  # its binary sensor goes: the old one gets its id back
            await self._set(new)
            if new.enabled:
                await self._retry_takes()
                await self.async_set_meters()
            self._arm()
        return []

    def offer_import(self, automation_ids: list[str]) -> bool:
        """Imported Tariff sync automations: the HA automation each copies is offered as one the
        setting replaces, and its selects fill the meters (only while the setting is off)."""
        t = self.tariff
        if t.enabled:
            return False
        replaces, meters = list(t.replaces), list(t.meters)
        for aid in automation_ids:
            a = self.co.config.automations.get(aid)
            if a is None or a.recipe is None or a.recipe.id != TARIFF_RECIPE:
                continue
            replaces += [r for r in a.replaces if r.kind == "automation" and r.id not in {x.id for x in replaces}]
            meters += [m for m in a.recipe.form.get("selects") or () if m not in meters]
        new = replace(t, replaces=tuple(replaces), meters=tuple(meters))
        if new == t:
            return False
        self.co.config.tariff = new
        return True

    # ---- the page ----------------------------------------------------------------------

    def view(self) -> dict[str, Any]:
        t = self.tariff
        tz = dt_util.get_default_time_zone()
        now = dt_util.utcnow()
        zone = zone_at(now, t.zones, tz) if t.zones else None
        current = None
        if zone is not None:
            nxt = next_change(now, t.zones, tz)
            after = zone_at(nxt, t.zones, tz) if nxt is not None else None
            current = {"zone": zone.name, "price": price_of(zone, self.co.states_view),
                       "until": nxt.astimezone(tz).strftime("%H:%M") if nxt is not None else None,
                       "next": after.name if after is not None else None,
                       "next_price": price_of(after, self.co.states_view) if after is not None else None}
        found = self.problems()
        local = now.astimezone(tz)
        begin = datetime.combine(local.date(), time(0), tz)
        end = datetime.combine(local.date() + timedelta(days=1), time(0), tz)
        night = night_zone(t.zones)

        def named(eid: str) -> str:
            s = self.hass.states.get(eid)
            return s.attributes.get("friendly_name", eid) if s is not None else eid
        return {
            "tariff": t.to_dict(), "now": current,
            # the page's words: each zone's times, what's wrong, where now is on today's bar
            "zone_words": [zone_words(z) for z in t.zones], "check": check(t.zones) if t.zones else [],
            "now_pct": (now - begin).total_seconds() / (end - begin).total_seconds() * 100,
            "night": night.name if night is not None else None,
            "meter_names": {m: named(m) for m in t.meters},
            "bars": bars(local.date(), t.zones, tz) if t.zones else [],
            "problems": [{"key": p.key, "severity": p.severity, "title": p.title, "detail": p.detail} for p in found],
            "entities": [m for m in self.co.helpers.made(HOUSE_DEVICE) if m["key"] in {s.key for s in self.specs()}],
        }


def _entity_id(key: str) -> str:
    domain, object_id, _, _ = ENTITIES[key]
    return f"{domain}.{object_id}"


async def async_enable_tariff(hass: HomeAssistant, co, turn_old_off: bool) -> None:
    await co.electricity.async_enable(turn_old_off)


async def async_disable_tariff(hass: HomeAssistant, co, turn_old_on: bool) -> None:
    await co.electricity.async_disable(turn_old_on)
