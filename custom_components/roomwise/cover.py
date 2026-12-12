"""The gentle cover: one per Gentle curtains automation, so panels, HomeKit and scenes can still
ask a room's curtains to move gently.

Its open / close / position / stop are asks to the automation's Gentle move (through the
coordinator, `async_ask`); with the automation's `tilt_gentle` on, a tilt is "go there gently"
(HomeKit shows it as a tilt angle). Its position is the real curtains' average; it shows opening
or closing while a move is in flight. Unavailable while the automation is off (paused, or not
moved over yet), so the two never both answer.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    ATTR_TILT_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import DOMAIN
from .coordinator import RoomwiseCoordinator
from .engine import RunState
from .gentle import block as gentle
from .gentle.curve import OPEN
from .gentle.mover import cover_unique_id, member_position
from .model import Automation, Row

BASE_FEATURES = (CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
                 | CoverEntityFeature.SET_POSITION)
TILT_FEATURES = (CoverEntityFeature.OPEN_TILT | CoverEntityFeature.CLOSE_TILT | CoverEntityFeature.STOP_TILT
                 | CoverEntityFeature.SET_TILT_POSITION)
ASKED_TO_STOP = "Asked to stop"
GENTLE_CURTAINS = "gentle_curtains"  # the recipe whose automations each have one gentle cover


def _is_gentle(a: Automation) -> bool:
    return a.recipe is not None and a.recipe.id == GENTLE_CURTAINS


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: RoomwiseCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    added: set[str] = set()

    @callback
    def add_new() -> None:
        """Every Gentle curtains automation has its cover (one made later gets it then; one deleted
        and made again, a new one)."""
        added.intersection_update(coordinator.config.automations)
        new = [RoomwiseGentleCover(coordinator, aid) for aid, a in coordinator.config.automations.items()
               if _is_gentle(a) and aid not in added]
        if new:
            added.update(c.automation_id for c in new)
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class RoomwiseGentleCover(CoverEntity):
    _attr_should_poll = False
    _attr_device_class = CoverDeviceClass.CURTAIN
    # the settings and the move are not worth a copy with every position change
    _unrecorded_attributes = frozenset({"automation_id", "covers", "target_position", "move_direction"})

    def __init__(self, coordinator: RoomwiseCoordinator, automation_id: str) -> None:
        self._coordinator = coordinator
        self.automation_id = automation_id
        a = coordinator.config.automations[automation_id]
        self._attr_unique_id = cover_unique_id(automation_id)
        self._attr_name = f"{coordinator.area_name(a)} Curtains · gentle"
        self._members: tuple[str, ...] = ()
        self._members_unsub: CALLBACK_TYPE | None = None

    # ---- what it reads ---------------------------------------------------------------

    def _automation(self) -> Automation | None:
        return self._coordinator.config.automations.get(self.automation_id)

    def _row(self) -> Row | None:
        a = self._automation()
        if a is None:
            return None
        return next((r for r in self._coordinator.rows_of(a)
                     if r.kind == "block" and r.block == gentle.GENTLE_MOVE.kind), None)

    def _covers(self) -> tuple[str, ...]:
        row = self._row()
        return tuple(gentle.covers_of(row.settings)) if row is not None else ()

    def _memory(self) -> dict:
        row = self._row()
        if row is None:
            return {}
        return self._coordinator.runtime.runs.get(self.automation_id, RunState.empty()).memory.get(row.id) or {}

    def _tilt_allowed(self) -> bool:
        row = self._row()
        if row is None:
            return False
        allowed = row.settings.get("tilt_gentle")
        return bool(gentle.DEFAULTS["tilt_gentle"] if allowed is None else allowed)

    @property
    def available(self) -> bool:
        a = self._automation()
        return a is not None and a.enabled

    @property
    def supported_features(self) -> CoverEntityFeature:
        return BASE_FEATURES | TILT_FEATURES if self._tilt_allowed() else BASE_FEATURES

    @property
    def current_cover_position(self) -> int | None:
        known = [p for e in self._covers() if (p := member_position(self.hass.states.get(e))) is not None]
        return round(sum(known) / len(known)) if known else None

    @property
    def current_cover_tilt_position(self) -> int | None:
        return self.current_cover_position if self._tilt_allowed() else None

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        return None if position is None else position == 0

    @property
    def is_opening(self) -> bool:
        mem = self._memory()
        return gentle.moving(mem) and mem.get("direction") == OPEN

    @property
    def is_closing(self) -> bool:
        mem = self._memory()
        return gentle.moving(mem) and mem.get("direction") != OPEN

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        out: dict[str, Any] = {"automation_id": self.automation_id, "covers": list(self._covers())}
        mem = self._memory()
        if gentle.moving(mem):
            out["target_position"] = mem.get("target")
            out["move_direction"] = mem.get("direction")
        return out

    # ---- following the curtains and the automation -----------------------------------

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coordinator.async_add_listener(self._updated))
        self.async_on_remove(self._stop_following)
        self._follow_members()

    @callback
    def _updated(self) -> None:
        self._follow_members()
        self.async_write_ha_state()

    @callback
    def _follow_members(self) -> None:
        """Its position is the real curtains': follow them (again, when the form changed them)."""
        members = self._covers()
        if members == self._members and self._members_unsub is not None:
            return
        self._stop_following()
        self._members = members
        if members:
            self._members_unsub = async_track_state_change_event(self.hass, list(members), self._member_changed)

    @callback
    def _stop_following(self) -> None:
        if self._members_unsub is not None:
            self._members_unsub()
            self._members_unsub = None

    @callback
    def _member_changed(self, _event: Event) -> None:
        self.async_write_ha_state()

    # ---- what it is asked ----------------------------------------------------------------

    async def _ask(self, **data: Any) -> None:
        await self._coordinator.async_ask(self.automation_id, data, self.entity_id)

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self._ask(to="open")

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self._ask(to="close")

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        await self._ask(to=int(kwargs[ATTR_POSITION]))

    async def async_stop_cover(self, **kwargs: Any) -> None:
        # the curtains finish their current short run; nothing more is sent
        await self._ask(stop=ASKED_TO_STOP)

    async def async_open_cover_tilt(self, **kwargs: Any) -> None:
        await self._ask(to="open", tilt=True)

    async def async_close_cover_tilt(self, **kwargs: Any) -> None:
        await self._ask(to="close", tilt=True)

    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        await self._ask(to=int(kwargs[ATTR_TILT_POSITION]), tilt=True)

    async def async_stop_cover_tilt(self, **kwargs: Any) -> None:
        await self._ask(stop=ASKED_TO_STOP)
