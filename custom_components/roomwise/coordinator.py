"""Ties the pure engine to Home Assistant.

Inputs: state changes of every entity an enabled automation watches (and of every
held light), the earliest due timer (one point-in-time listener, re-armed after
each run), and Roomwise's own start. Each goes to `engine.handle` through
`async_run`, one at a time per automation (an `asyncio.Lock` is first come, first
served), and the commands it gives are carried out in order:

- holds: a holding on takes a hold; a holding off lets go and is skipped for any
  light someone else still holds ("Light A stays on: Echo B still holds it"); a
  non-holding off (a wall switch, a toggle to off) drops every hold on the light;
- every service call runs under a fresh `Context` remembered in `own`, so the
  change it makes is never taken for one made by hand;
- a failed call logs a key line and is remembered in `failed` until a later call
  to the same entity works.

A held light turned off by hand drops all its holds, and each automation that
held it is told (`by_hand=True`). Log lines become Activity entries; a run that
acted without a line of its own gets one per command. At start, timers and timed
actions that came due while Home Assistant was down fire first, in due order and
marked late, then every automation gets `start`. Before that (every setup),
`async_import_old` reads `automations.yaml` and adds what it can read, switched off, and
`async_import_gentle` does the same for the rooms of the `gentle_cover` module — both only when
the owner ticked "copy my existing automations" on adding Roomwise (entry data `import_old`);
Import from Home Assistant does it for the ones picked, at any time (`importing.py`).
While running, `moving.watch_old` pauses an automation whose old one is turned on again.

Gentle moves: a `set_cover_position` step goes out as one call for the curtains sharing it, and
one that fails ends the move. Every cover command not sent by the moving automation itself
(`mover.watch_commands`) is told to it, and a curtain's new position is passed on even when its
state stays the same (attribute-only changes reach only automations moving that curtain). A
`gentle` action in any automation is an ask to the switched-on Gentle move that drives those
curtains; the gentle cover entity asks through `async_ask`. A newer move of a curtain stops an
older one elsewhere (`RoomMoves`).

Wall-switch presses (`press`, from `zigbee.ButtonIntake`) skip the lock and the queue of
`async_run`: the engine runs inside the MQTT callback and the first command's service call
is started there and then. Later commands of the same automation wait in its FIFO for the
light to answer the one before, and each reads the light (on or off, brightness, its step
and direction) when its turn comes — so a burst of presses acts in order on what the light
really is. A press counts as by hand. A press reaches the automations whose button lanes name
its switch's device or its action topic (an imported switch Zigbee2MQTT hasn't announced since
the start is heard on its topic). Steps and start-low come per light: the light's own
(`ConfigStore.lights`), else the switch's (carried on the action), else the house's.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections import deque
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_START, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Context, CoreState, Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_call_later,
    async_track_point_in_utc_time,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids
from homeassistant.util import dt as dt_util

from . import blocks, catch_up, engine, holds, importer, importing, moving, periods, recipes, view, zigbee
from .recipes import apply
from .recipes.fileformat import FileProblem
from .recipes.compile import build_rows as compile_rows
from .activity import Entry, entry_of
from .blocks import steps
from .blocks.gates import DISTANCE_EPISODES, limited_distances
from .blocks.recovery import TRIES as PLUG_TRIES
from .blocks.recovery import TRY_EVERY as PLUG_EVERY
from .blocks.base import Command, Ctx, Link, LogLine, Reading
from .const import IMPORT_OLD, PRESENCE_CLASSES
from .engine import EngineInput, RunState
from .gentle import block as gentle
from .gentle import mover
from .gentle.room_moves import RoomMoves
from .gone import DOMAINS as GONE_DOMAINS
from .electricity import Electricity
from .health import Health
from .helpers import HelperHub
from .holds import HoldBook
from .importer import Imported
from .house import EngineSettings, HouseSettings, resolve
from .model import Action, Automation, Known, Row
from .origin import OwnContexts, by_hand, classify
from .periods import Start, Sun
from .block_book import BlockBook, blocks_in
from .recipe_book import RecipeBook
from .store import ConfigStore, HistoryStore, RuntimeStore

_LOGGER = logging.getLogger(__name__)

LONG_TIMER = timedelta(seconds=60)  # a timer further off than this is saved at once
LATE = "while Home Assistant was off"
HOUSE_AREA = "House"
PLUG_LATER = timedelta(minutes=10)  # a watched plug still off after the notice: turned on this often
_GONE = ("unavailable", "unknown")
_ON = ("light_on", "turn_on")
_OFF = ("light_off", "turn_off")
MQTT_WAIT_S = 60   # no MQTT by then: "Wall switches can't be heard" until it comes
PAGE_DELAY = 0.5   # s: runs coming faster than this reach the page together
ANSWER_WAIT = timedelta(minutes=5)  # an overdue off waits this long for a light that reads unavailable or unknown
ANSWER_S = 10      # a light that hasn't answered by then no longer holds up the presses after it
RECIPES_CHECK = timedelta(seconds=30)  # My recipes files are looked at this often (mtime)
STAIRCASE = "staircase"  # the recipe whose top sensor got a distance limit in 0.2


# --- Readings from Home Assistant ----------------------------------------------------

def _reading(state: State | None) -> Reading | None:
    if state is None:
        return None
    return Reading(state.state, dict(state.attributes), state.last_changed, state.last_reported)


class _States(Mapping[str, Reading]):
    """Home Assistant's states as Readings, read when asked; a sensor gone for less than Settings'
    "counts as gone after" shows its last good reading (`held`)."""

    def __init__(self, hass: HomeAssistant, held: Callable[[str], Reading | None] = lambda _e: None) -> None:
        self._hass = hass
        self._held = held

    def __getitem__(self, entity_id: str) -> Reading:
        if (kept := self._held(entity_id)) is not None:
            return kept
        reading = _reading(self._hass.states.get(entity_id))
        if reading is None:
            raise KeyError(entity_id)
        return reading

    def __iter__(self) -> Iterator[str]:
        return iter(self._hass.states.async_entity_ids())

    def __len__(self) -> int:
        return self._hass.states.async_entity_ids_count()


class _Names(Mapping[str, str]):
    """Entity id → its friendly name."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    def __getitem__(self, entity_id: str) -> str:
        state = self._hass.states.get(entity_id)
        if state is None:
            raise KeyError(entity_id)
        return state.name

    def __iter__(self) -> Iterator[str]:
        return iter(self._hass.states.async_entity_ids())

    def __len__(self) -> int:
        return self._hass.states.async_entity_ids_count()


# --- Words -------------------------------------------------------------------------------

def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _late(why: str, late: str = LATE) -> str:
    if why.endswith(late):
        return why
    return f"{why} · due {late}" if why else f"Due {late}"


def _start_words(start: Start) -> str:
    if start.kind == "fixed":
        return start.time
    base = "Sunrise" if start.kind == "sunrise" else "Sunset"
    if not start.offset_min:
        return base
    sign = "+" if start.offset_min > 0 else "−"
    return f"{base} {sign} {abs(start.offset_min)} min"


_DID = {"light_on": "turned on", "turn_on": "turned on", "light_off": "turned off",
        "turn_off": "turned off", "toggle": "toggled", "select": "set", "notify": "notified",
        "addon_restart": "restarted", "service": "called", "gentle": "moved",
        gentle.SET_POSITION: "moved"}
_VERB = {"light_on": ("turn", "on"), "turn_on": ("turn", "on"), "light_off": ("turn", "off"),
         "turn_off": ("turn", "off"), "toggle": ("toggle", ""), "select": ("set", ""),
         "addon_restart": ("restart", ""), "service": ("call", ""), "gentle": ("move", ""),
         gentle.SET_POSITION: ("move", "")}


class RoomwiseCoordinator:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, config: ConfigStore,
                 runtime: RuntimeStore, history: HistoryStore) -> None:
        self.hass = hass
        self.entry = entry
        self.config = config
        self.runtime = runtime
        self.history = history
        self.own = OwnContexts()
        self._data: dict[str, Any] = {}  # view.build_data, rebuilt when read after a change
        self._data_stale = True
        self._data_failed: str | None = None
        self.broken: dict[str, str] = {}  # automation id → what can't run (it is skipped, a Problem says so)
        # automation id → (when, words): a state machine of it stopped a loop (a Problem until it is saved)
        self.runaway: dict[str, tuple[datetime, str]] = {}
        self._rows: dict[str, tuple[Automation, HouseSettings, EngineSettings, tuple[Row, ...]]] = {}
        self._page_listeners: list[Callable[[], None]] = []
        self._page_unsub: Callable[[], None] | None = None
        self.failed: dict[str, tuple[datetime, str]] = {}  # entity id → (when, what failed)
        self._states = _States(hass, self._held_reading)
        self._names = _Names(hass)
        self._locks: dict[str, asyncio.Lock] = {}
        self._moving_locks: dict[str, asyncio.Lock] = {}
        self._listeners: list[Callable[[], None]] = []
        self._on_stop: list[Callable[[], None]] = []
        self._tasks: set[asyncio.Task] = set()
        self._plug_watches: dict[str, Callable[[], None]] = {}  # automation id → its next plug check
        self._plug_listens: dict[str, Callable[[], None]] = {}  # … → the watched plug's state listener
        self._watched_by: dict[str, frozenset[str]] = {}
        self._watching: frozenset[str] = frozenset()
        self._watch_unsub: Callable[[], None] | None = None
        self._timer_at: datetime | None = None
        self._timer_unsub: Callable[[], None] | None = None
        self._period_unsub: Callable[[], None] | None = None
        self._stop_unsub: Callable[[], None] | None = None
        self._ha_start_unsub: Callable[[], None] | None = None
        self._time_unsub: Callable[[], None] | None = None
        self._time_at: datetime | None = None
        self._gone_unsub: Callable[[], None] | None = None
        self._gone_at: datetime | None = None
        self._old_unsub: Callable[[], None] | None = None
        self._sun: dict[date, Sun] = {}
        self._stopped = False
        self._catching_up = False  # restart catch-up running: no timer is armed
        self._distance_pairs: dict[str, frozenset[str]] = {}  # distance sensor with a limit → its presence sensors
        # overdue offs waiting for a light that hasn't reported yet: (automation id, key) → (due, late, targets, give up at)
        self._awaiting: dict[tuple[str, str], tuple[datetime, str, frozenset[str], datetime]] = {}
        self._await_watch: Callable[[], None] | None = None
        self._await_unsub: Callable[[], None] | None = None
        self.intake = zigbee.ButtonIntake(hass, self.press)
        self.buttons_heard: bool | None = None  # None: waiting for MQTT; False: none in time
        self._pressed_by: dict[str, frozenset[str]] = {}  # device id → automations with a button lane on it
        self._pressed_on: dict[str, frozenset[str]] = {}  # action topic → the same, for switches by topic
        self._fifo: dict[str, deque[_Job]] = {}
        self._busy: set[str] = set()  # automations whose FIFO has a command out
        self.room_moves = RoomMoves()  # the gentle moves in flight, by (automation id, row id)
        self._gentle_watch: dict[str, frozenset[tuple[str, str]]] = {}  # curtain → (automation, row) moving it
        self._cover_unsub: Callable[[], None] | None = None
        self.book = RecipeBook(hass, config)  # My recipes (loaded by the entry's setup, before any import)
        self.block_book = BlockBook(hass, config)  # My blocks (loaded before My recipes, which use them)
        self.block_book.on_change = self._blocks_changed
        self.helpers = HelperHub(hass, self)  # the entities automations make (sensor/binary_sensor platforms)
        self.electricity = Electricity(hass, self)  # the electricity tariff (a house setting)
        self.health = Health(self)  # binary_sensor.roomwise_problems
        self._recipes_unsub: Callable[[], None] | None = None
        self._deferred: dict[str, str] = {}  # recipe id → the text waiting for a power-cycle to end (logged once)

    @property
    def holds(self) -> HoldBook:
        return self.runtime.holds

    @property
    def engine_settings(self) -> EngineSettings:
        """Settings › Roomwise: pause all, catch up, gone after, keep Activity, notify targets."""
        return self.config.engine

    def _held_reading(self, entity_id: str) -> Reading | None:
        gone = self.runtime.gone
        return gone.reading(entity_id) if gone.held(entity_id) else None

    def hears(self, automation_id: str) -> bool:
        """Whether inputs reach it now: always, unless Pause all is on — then only a Wall switch
        automation (rows listening to a wall switch), one mid power-cycle (its plug is off: its
        timers bring it back on) and one with a gentle move in flight (a curtain never stops part
        way; asks reach it anyway, `async_ask`) still act."""
        if not self.config.engine.paused:
            return True
        a = self.config.automations.get(automation_id)
        if a is None:
            return False
        if _button_switches(self.rows_of(a)):
            return True
        run = self.runtime.runs.get(automation_id)
        if run is None:
            return False
        if any(_cycling(mem) for mem in run.memory.values()):
            return True
        return any(gentle.moving_covers(run.memory.get(row.id) or {}) for row in _gentle_rows(self.rows_of(a)))

    def rows_of(self, a: Automation) -> tuple[Row, ...]:
        """The rows an automation runs (recipe-linked ones are built from their form), built once
        per change of it or of the house. A form that can't be built gives no rows: the automation
        is skipped and shown as a Problem, never stopping the others."""
        house, eng = self.config.house, self.config.engine
        cached = self._rows.get(a.id)
        if cached is not None and cached[0] is a and cached[1] is house and cached[2] is eng:
            return cached[3]
        try:
            rows = recipes.rows_of(a, house, eng)
        except Exception as err:  # noqa: BLE001 - one automation must never stop the others
            self._broke(a, err)
            rows = ()
        self._rows[a.id] = (a, house, eng, rows)
        return rows

    def _ran_away(self, aid: str, eff, now: datetime) -> None:
        """A state machine stopped a loop on this input: a Problem (the automation keeps running)."""
        if eff.runaway:
            self.runaway[aid] = (now, eff.runaway[-1])

    def _broke(self, a: Automation, err: Exception) -> None:
        """An automation that can't be built or stepped: logged once (then at debug level), skipped,
        and a Problem until it is saved again."""
        what = f"{type(err).__name__}: {err}"
        if a.id not in self.broken:
            _LOGGER.error("Roomwise: %s can't run as set up and is skipped: %s", a.name, what, exc_info=err)
        else:
            _LOGGER.debug("Roomwise: %s still can't run: %s", a.name, what)
        self.broken[a.id] = what

    def check(self, a: Automation) -> dict[str, str]:
        """A dry run of an automation about to be saved: its rows built, watched, timed and stepped
        as a new one switched on would be (nothing is sent). {row id, or "form": words} for what
        would fail."""
        try:
            rows = recipes.rows_of(a, self.config.house, self.config.engine)
        except Exception as err:  # noqa: BLE001 - any failure is the answer
            return {"form": f"These settings can't run ({err})."}
        now = dt_util.utcnow()
        on = replace(a, enabled=True)
        ctx = self._ctx(now, resolve(self.config.house, a.overrides), self.area_name(a))
        errors: dict[str, str] = {}

        def trial(row_id: str, fn: Callable[[], Any]) -> None:
            if row_id in errors:
                return
            try:
                fn()
            except Exception as err:  # noqa: BLE001 - any failure is the answer
                errors[row_id] = f"This step can't run as set ({err})."

        for r in _walk(rows):
            block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
            if block is None:
                continue
            trial(r.id, lambda r=r, b=block: b.watches(r.settings))
            trial(r.id, lambda r=r, b=block: b.live(r.settings, {}, ctx))
            for hook in ("stop", "switched_on"):
                if (fn := getattr(block, hook, None)) is not None:
                    trial(r.id, lambda r=r, fn=fn: fn(r.settings, {}, ctx))
        if errors:
            return errors
        first = rows[0].id if rows else "form"
        trial(first, lambda: engine.watched(on, rows))
        trial(first, lambda: engine.next_time(rows, now, ctx.tz))
        trial(first, lambda: engine.handle(on, rows, RunState.empty(), EngineInput("start"), ctx))
        if errors:
            return errors
        for entity in sorted(e for e in engine.watched(on, rows) if isinstance(e, str)):
            for old, new in (("off", "on"), ("on", "off")):
                trial(first, lambda e=entity, o=old, n=new: engine.handle(
                    on, rows, RunState.empty(), EngineInput("state", entity=e, old=Reading(o), new=Reading(n)), ctx))
        return errors

    # ---- life cycle -------------------------------------------------------------------

    async def async_start(self) -> None:
        # no timer is armed until catch-up is done, not even by a block taken from an edit made
        # while Home Assistant was down (`_apply_block` arms): set before anything can await
        self._catching_up = True
        # the recipes the automations use are in My recipes (all of them at the first start of 0.2)
        await self.book.async_first_start()
        await self._ensure_blocks()
        # an edit made while Home Assistant was down is taken as a live edit is (or waits): blocks
        # first, then the recipes that use them
        await self._take_incoming_blocks()
        await self._take_incoming()
        await self._async_fill_top_distance()
        await self._async_upgrade_links()
        self._rows.clear()
        self._recipes_unsub = async_track_time_interval(self.hass, self._recipes_due, RECIPES_CHECK)
        self.runtime.clean_stop = False
        self._rewatch()
        self._stop_unsub = self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._on_ha_stop)
        self._arm_period()
        self._old_unsub = moving.watch_old(self.hass, self)
        await self.electricity.async_start()
        self.health.start()
        self._cover_unsub = mover.watch_commands(self.hass, self._cover_command)
        # Everything that came due while Home Assistant was down fires first, late, in one
        # due order across automations; no timer is armed until it is done, or an overdue
        # timer could fire on its own mid catch-up, not marked late. Before that, an automation
        # whose old one was turned on meanwhile is paused, so it never acts alongside it.
        self._catching_up = True
        self._engine_applied()
        self._gone_back()
        try:
            await moving.async_check_old(self.hass, self)
            # older than Settings' "catch up after a restart" (30 min): a turn-off still runs (if
            # Settings says so), the rest is left as it was
            left = await self._catch_up(LATE)
            for aid in list(self.config.automations):
                await self.async_run(aid, EngineInput("start"))
            await self._left_again(left, LATE)
            # Home Assistant's own start (never a reload of Roomwise): now, when Roomwise's setup ran
            # late in it, else at its start event
            if self.hass.state is CoreState.starting:
                await self._ha_started()
            elif self.hass.state is CoreState.not_running:
                self._ha_start_unsub = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_START, self._on_ha_start)
        finally:
            self._catching_up = False
        # a switched-off automation gets no `start`: a plug a stop left in progress (the watch
        # ended with the last run) is watched again, its first check turning it on
        for a in list(self.config.automations.values()):
            if not a.enabled:
                self._watch_plugs(a, tries=0)
        self._arm_timer()
        self._arm_gone()
        self.runtime.last_seen = dt_util.utcnow()
        await self.runtime.async_save_now()
        self._notify()  # the page's first data

    def _unsubscribe(self) -> None:
        for name in ("_watch_unsub", "_timer_unsub", "_period_unsub", "_stop_unsub", "_old_unsub",
                     "_ha_start_unsub", "_time_unsub", "_cover_unsub", "_page_unsub", "_recipes_unsub", "_gone_unsub", "_await_watch", "_await_unsub"):
            unsub = getattr(self, name)
            if unsub is not None:
                unsub()
                setattr(self, name, None)
        self._watching, self._timer_at, self._time_at, self._gone_at = frozenset(), None, None, None
        self.electricity.stop()
        self.health.stop()

    async def _on_ha_start(self, _event: Event) -> None:
        self._ha_start_unsub = None  # a once-listener is gone once it has run
        await self._ha_started()

    async def _ha_started(self) -> None:
        """Home Assistant itself has started: `ha_start` triggers fire (or start their wait)."""
        for aid in list(self.config.automations):
            await self.async_run(aid, EngineInput("ha_start"))

    async def async_stop(self) -> None:
        await self._halt()
        self._listeners.clear()
        self._page_listeners.clear()
        for closer in list(self._on_stop):
            closer()
        self._on_stop.clear()

    async def _on_ha_stop(self, _event: Event) -> None:
        self._stop_unsub = None  # the bus forgets its listeners as it stops
        self.runtime.clean_stop = True
        await self._halt()

    async def _halt(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        self._unsubscribe()
        self.intake.stop()
        self._fifo.clear()
        for task in list(self._tasks):
            task.cancel()
        for aid in {*self._plug_watches, *self._plug_listens}:
            self._end_plug_watch(aid)
        self.runtime.last_seen = dt_util.utcnow()
        await self.runtime.async_save_now()
        await self.history.async_flush()

    @callback
    def async_add_listener(self, update: Callable[[], None], *, page: bool = False) -> Callable[[], None]:
        """Told after every change. A `page` listener (the sidebar page's subscription) is told at
        once after a change from the page, and at most once in `PAGE_DELAY` after runs."""
        book = self._page_listeners if page else self._listeners
        book.append(update)

        def remove() -> None:
            if update in book:
                book.remove(update)

        return remove

    @callback
    def async_on_stop(self, closer: Callable[[], None]) -> Callable[[], None]:
        """Called when the coordinator stops (the entry unloads): lets the page's subscriptions end."""
        self._on_stop.append(closer)

        def remove() -> None:
            if closer in self._on_stop:
                self._on_stop.remove(closer)

        return remove

    @property
    def data(self) -> dict[str, Any]:
        """The page's data (`view.build_data`), rebuilt when it is read after a change (problems are
        read from the state a change left, never mid-way). Nothing is built while no page reads it."""
        if self._data_stale:
            self._data_stale = False
            try:
                self._data = view.build_data(self, dt_util.utcnow())
                self._data_failed = None
            except Exception as err:  # noqa: BLE001 - a page that can't be drawn must never stop the engine
                what = f"{type(err).__name__}: {err}"
                if what != self._data_failed:
                    _LOGGER.exception("Roomwise: building the page's data failed")
                else:
                    _LOGGER.debug("Roomwise: building the page's data failed again: %s", what)
                self._data_failed = what
        return self._data

    @property
    def states_view(self) -> Mapping[str, Reading]:
        """Home Assistant's states as readings (what blocks read)."""
        return self._states

    def notify(self) -> None:
        """A change from outside the coordinator (a house setting): listeners and the page told."""
        self._notify()

    def _notify(self, soon: bool = False) -> None:
        """After a change: listeners told now; the page now, or after a run (several can come in a
        second: a distance sensor, a press) once within `PAGE_DELAY`."""
        self._data_stale = True
        for update in list(self._listeners):
            update()
        if not self._page_listeners:
            return
        if not soon:
            self._tell_page()
        elif self._page_unsub is None and not self._stopped:
            self._page_unsub = async_call_later(self.hass, PAGE_DELAY, self._page_due)

    @callback
    def _page_due(self, _now: datetime) -> None:
        self._page_unsub = None
        self._tell_page()

    def _tell_page(self) -> None:
        if self._page_unsub is not None:
            self._page_unsub()
            self._page_unsub = None
        for update in list(self._page_listeners):
            update()

    def _spawn(self, coro) -> None:
        task = self.hass.async_create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    # ---- the old automations (`importing.py`) ----------------------------------------------

    @property
    def imports_on(self) -> bool:
        """Whether the owner asked, when adding Roomwise, for the old automations to be copied."""
        return bool(self.entry.data.get(IMPORT_OLD))

    async def async_import_old(self) -> list[Imported]:
        """At every setup, with `imports_on`: every old automation Roomwise can read, switched off."""
        return await importing.async_import_old(self)

    async def async_import_gentle(self) -> list[Imported]:
        return await importing.async_import_gentle(self)

    async def async_import_appliance_cycles(self) -> tuple[list[Imported], dict[str, dict]]:
        return await importing.async_import_appliance_cycles(self)

    async def async_import_again(self, a: Automation) -> list[str]:
        return await importing.async_import_again(self, a)

    async def async_survey(self) -> list[importer.Candidate]:
        """Import from Home Assistant: every automation there (and Appliance Cycle entry) with what it becomes."""
        return await importing.async_survey(self)

    async def async_import(self, ha_ids) -> list[str]:
        """The picked ones, switched off, each replacing its old one (which keeps running)."""
        return await importing.async_import(self, ha_ids)

    def _expand(self, target: dict) -> list[str]:
        """A target (entities, devices, areas, floors, labels) as entity ids: those named first."""
        selected = async_extract_referenced_entity_ids(self.hass, TargetSelection(target), expand_group=False)
        named = target.get("entity_id") or []
        named = [named] if isinstance(named, str) else [str(x) for x in named]
        return [*named, *sorted((selected.referenced | selected.indirectly_referenced) - set(named))]

    def _area_of(self, entity_ids: list[str]) -> str | None:
        """The area most of these lights are in (their own area, else their device's)."""
        ents, devs = er.async_get(self.hass), dr.async_get(self.hass)
        found: list[str] = []
        for eid in entity_ids:
            entry = ents.async_get(eid)
            if entry is None:
                continue
            area = entry.area_id
            if area is None and entry.device_id and (device := devs.async_get(entry.device_id)) is not None:
                area = device.area_id
            if area is not None:
                found.append(area)
        return max(found, key=found.count) if found else None

    # ---- My recipes ---------------------------------------------------------------------

    async def _recipes_due(self, _now: datetime) -> None:
        await self.async_check_recipes()

    async def async_check_recipes(self) -> bool:
        """My blocks and then My recipes files read again where they changed; the automations made
        from a changed one follow it from now on (`_take_incoming_blocks`, `_take_incoming`). True
        when anything changed."""
        if self._stopped:
            return False
        changed = await self.block_book.async_check()  # a change is taken in `_blocks_changed`
        changed |= await self.book.async_check()
        changed |= await self._take_incoming()
        if self.block_book.incoming:  # an edit that waited (a power-cycle was running) is tried again
            changed |= bool(await self._take_incoming_blocks())
        if changed:
            await self._ensure_blocks()
            self.recipes_changed()
        return changed

    async def async_blocks_changed(self) -> None:
        """My blocks changed from the page (a block added or made): as a check that found it."""
        await self._blocks_changed()

    async def _blocks_changed(self) -> None:
        """My blocks changed (`BlockBook.on_change`): a new version of a block taken, the recipes
        that waited for a block read again, and every automation's rows built again."""
        if self._stopped:
            return
        try:
            await self._take_incoming_blocks()
            await self.book.recheck_waiting()
        except Exception:  # noqa: BLE001 - a block never stops the check: the last good versions run
            _LOGGER.exception("Roomwise: a change in My blocks can't be taken")
        self.recipes_changed()

    async def _ensure_blocks(self) -> None:
        """The Library blocks the recipes in use name, copied to My blocks (`BlockBook.async_ensure`)."""
        try:
            used = {bid for rd in recipes.RECIPES.values() if rd.file is not None
                    for bid in blocks_in(rd.file.steps, self.block_book.files())}
            if added := await self.block_book.async_ensure(used):
                _LOGGER.info("Roomwise: added to My blocks: %s", ", ".join(added))
        except Exception:  # noqa: BLE001 - a copy that can't be made never stops anything: the Library's runs
            _LOGGER.exception("Roomwise: the Library blocks in use can't be copied to My blocks")

    async def _take_incoming_blocks(self) -> bool:
        """Each new version of a block that reads (`block_book.incoming`) taken, if every recipe that
        uses it still builds with it; else it is the file's problem and the last good one runs."""
        changed = False
        for bid, new in list(self.block_book.incoming.items()):
            try:
                if (p := self.block_book.trial(new)) is not None:
                    self.block_book.incoming.pop(bid, None)
                    self.block_book.problems[bid] = [p]
                else:
                    changed |= await self._take_one_incoming_block(bid, new)
                    continue  # waiting is no change: nothing to clear or re-watch
                changed = True
            except Exception as err:  # noqa: BLE001 - one file never stops the timer, the start or the others
                _LOGGER.exception("Roomwise: %s.yaml (a block) can't be taken; the last good version keeps running", bid)
                if self.block_book.incoming.get(bid) is new:
                    self.block_book.incoming.pop(bid, None)
                self.block_book.problems[bid] = [FileProblem(
                    1, f"Roomwise can’t take this version ({type(err).__name__}: {err}). "
                       "The last good version keeps running until the file is saved again.")]
                changed = True
        return changed

    async def _take_one_incoming_block(self, bid: str, new) -> bool:
        """True when the version was taken; False when it waits (or was saved from the page meanwhile)."""
        old = self.block_book.mine.get(bid)
        if old is None:
            self.block_book.adopt(bid)
            await self.config.async_save()
            return True
        async with self._block_locks(bid):
            if self.block_book.incoming.get(bid) is not new:
                return False  # saved from the page meanwhile
            change = self.block_change(old, new)
            if why := apply.blocked(change, self.runtime.runs, {aid: a.name for aid, a in self.config.automations.items()}):
                key = f"block:{bid}"
                if self._deferred.get(key) != new.text:
                    _LOGGER.info("Roomwise: %s.yaml (a block) changed; taken once this is over: %s", bid, why)
                    self._deferred[key] = new.text
                return False
            self._deferred.pop(f"block:{bid}", None)
            self.block_book.adopt(bid)
            await self.config.async_save()
            await self._apply_block(old, new, change)
            return True

    # ---- My blocks: an edit reaching its users ------------------------------------------------

    def block_change(self, old, new) -> apply.BlockChange:
        """What a new version of the block changes (`apply.plan_block_change`) over the recipes in use."""
        files = {rid: rd.file for rid, rd in recipes.RECIPES.items() if rd.file is not None}
        return apply.plan_block_change(old, new, files, self.config.automations, self.runtime.runs, self.config.house)

    def rows_with_block(self, a: Automation, b) -> tuple[Row, ...]:
        """The rows the automation would run with this version of the block."""
        rd = recipes.RECIPES.get(a.recipe.id) if a.recipe is not None else None
        return apply.rows_with_block(b, rd.file if rd is not None else None, a, self.config.house, self.config.engine)

    @contextlib.asynccontextmanager
    async def _block_locks(self, block_id: str):
        """Every lock of the automations that run the block, taken in one order (as `_recipe_locks`)."""
        aids = sorted(set(self.block_book.automations_using(block_id)))
        async with contextlib.AsyncExitStack() as stack:
            for aid in aids:
                await stack.enter_async_context(self._lock(aid))
            yield

    async def async_save_block(self, block_id: str, text: str) -> tuple[list, list[str]]:
        """A block's text written (only if it reads and every recipe using it still builds; a failed
        write raises and changes nothing) and its users moved to it: (the text's problems, the
        automations changed). Raises `RecipeBusy` when a power-cycle a dropped row holds is mid-way —
        checked under the automations' locks."""
        changed: list[str] = []
        async with self._block_locks(block_id):
            old = recipes.FILE_BLOCKS.get(block_id)  # My copy, else the Library's in use
            new, _p = self.block_book.check(text, block_id)
            change = None
            if old is not None and new is not None:
                change = self.block_change(old, new)
                if why := apply.blocked(change, self.runtime.runs, {aid: a.name for aid, a in self.config.automations.items()}):
                    raise RecipeBusy(why)
            problems = await self.block_book.async_save(block_id, text)
            got = self.block_book.mine.get(block_id)
            if change is not None and got is not None and got.text == text:
                self._deferred.pop(f"block:{block_id}", None)
                changed = list(change.automations)
                await self._apply_block(old, got, change)
        await self._blocks_changed()
        return problems, changed

    async def async_remove_block(self, block_id: str) -> None:
        """One of My blocks removed (`block_book.async_remove`: raises `BlockInUse` while a recipe or
        block uses it); the Library's of the same id, if any, is in use again."""
        await self.block_book.async_remove(block_id)
        self._deferred.pop(f"block:{block_id}", None)
        await self._blocks_changed()

    async def _apply_block(self, old, new, change: apply.BlockChange) -> None:
        """Every automation the new version of the block changes follows it (the caller holds their
        locks). A row it drops goes as a recipe's does (`_drop_rows`: nothing is turned off). A state
        machine's memory is moved to the new version (`machine.migrate`: a state that is gone starts
        again at `start`, said in Activity); its timers are cancelled and armed again from that
        memory, as at a start — nothing fires from a way that is no longer there."""
        from .blocks.machine import migrate

        now = dt_util.utcnow()
        for aid in change.automations:
            a = self.config.automations.get(aid)
            if a is None:
                continue
            try:
                with recipes.blocks_as({**recipes.FILE_BLOCKS, old.id: old}):
                    before = self.rows_with_block(a, old)
            except Exception:  # noqa: BLE001 - it couldn't be built before: nothing of it to move
                before = ()
            after = self.rows_with_block(a, new)
            gone = {r.id for r in _walk(before)} - {r.id for r in _walk(after)}
            if before != after:
                self._drop_rows(aid, before, after, gone)
            self._rows.pop(aid, None)
            if new.kind != "states":
                continue
            run = self.runtime.runs.get(aid, RunState.empty())
            memory, timers, lines = dict(run.memory), dict(run.timers), []
            block = blocks.REGISTRY.get(new.id)
            for row in _walk(after):
                if row.kind != "block" or row.block != new.id or row.id not in memory:
                    continue
                mem, line = migrate(memory[row.id], old if old.kind == "states" else None, new, now)
                timers = {k: t for k, t in timers.items() if not k.startswith(f"{row.id}:")}
                if a.enabled and not self._stopped and block is not None:
                    res = block.switched_on(row.settings, mem, self.ctx(now, a))
                    mem = dict(res.memory)
                    timers.update({f"{row.id}:{t.name}": t.at for t in res.timers})
                    lines += list(res.log)
                memory[row.id] = mem
                if line:
                    lines.append(LogLine(now, f"{new.name}: starts again", "its block changed", line,
                                         (Link("blk", new.name, str(new.start)),), key=True))
            self.runtime.runs[aid] = replace(run, memory=memory, timers=timers)
            self._say_lines(a, lines)
        await self.config.async_save()
        await self.runtime.async_save_now()
        self._arm_timer()

    async def _take_incoming(self) -> bool:
        """Each new version of a recipe that reads and builds (`book.incoming`) taken, and its
        automations moved to it — at start (an edit made while Home Assistant was down) as for a
        live edit. One that would drop a power-cycle with its plug off waits: the old version runs
        until a later check finds the cycle done (said once in the log, kept across restarts: the
        file on disk is the new one, the store's cache the old)."""
        changed = False
        for rid, new in list(self.book.incoming.items()):
            try:
                changed |= await self._take_one_incoming(rid, new)
            except Exception as err:  # noqa: BLE001 - one file never stops the timer, the start or the others
                # said once: the file is read again only when it changes, and the Problem names it
                _LOGGER.exception("Roomwise: %s.yaml can't be taken; the last good version keeps running", rid)
                if self.book.incoming.get(rid) is new:
                    self.book.incoming.pop(rid, None)
                self._deferred.pop(rid, None)
                self.book.problems[rid] = [FileProblem(1, f"Roomwise can’t take this version ({type(err).__name__}: {err}). "
                                                          "The last good version keeps running until the file is saved again.")]
                changed = True
        return changed

    async def _take_one_incoming(self, rid: str, new) -> bool:
        old = self.book.mine.get(rid)
        if old is None:
            self.book.adopt(rid)
            await self.config.async_save()
            return True
        async with self._recipe_locks(rid):
            if self.book.incoming.get(rid) is not new:
                return False  # saved from the page meanwhile
            if why := self.recipe_blocked(old, new):
                if self._deferred.get(rid) != new.text:
                    _LOGGER.info("Roomwise: %s.yaml changed; taken once this is over: %s", rid, why)
                    self._deferred[rid] = new.text
                return False
            self._deferred.pop(rid, None)
            self.book.adopt(rid)
            await self._apply_recipe(old, new)
        return True

    @contextlib.asynccontextmanager
    async def _recipe_locks(self, recipe_id: str):
        """Every lock of the automations made from the recipe, taken in one order: nothing they run
        can start a power-cycle between the check that none is mid-way and the edit taking effect."""
        aids = sorted(aid for aid, a in self.config.automations.items() if a.recipe is not None and a.recipe.id == recipe_id)
        async with contextlib.AsyncExitStack() as stack:
            for aid in aids:
                await stack.enter_async_context(self._lock(aid))
            yield

    async def _async_fill_top_distance(self) -> None:
        """Once, for each staircase made before its top sensor had a limit (linked to version 1):
        the distance sensor on the top sensor's device becomes its `top_distance` when the device
        has exactly one; either way the link moves to version 2, so it is never tried again (a later
        version's `upgrade:` then takes it on: `_async_upgrade_links`)."""
        file = self.book.mine.get(STAIRCASE)
        if file is None or file.version < 2:
            return
        changed = False
        for aid, a in list(self.config.automations.items()):
            if a.recipe is None or a.recipe.id != STAIRCASE or a.recipe.version >= 2:
                continue
            form = dict(a.recipe.form)
            if not form.get("top_distance") and form.get("top") and (found := self._distance_beside(form["top"])):
                form["top_distance"] = found
                _LOGGER.info("%s: the top sensor's distance is %s (the one on its device)", a.name, found)
            self.config.automations[aid] = replace(a, recipe=replace(a.recipe, form=form, version=2))
            changed = True
        if changed:
            await self.config.async_save()

    async def _async_upgrade_links(self) -> None:
        """Each automation linked to an older version of its recipe than the file it runs on, where
        the file says how to `upgrade:` that version (a 0.1 staircase meeting version 3 at the first
        start of 0.3): its form converted, read against the form it has (the old file isn't kept),
        and its link moved to the file's version."""
        changed = False
        for aid, a in list(self.config.automations.items()):
            file = self.book.mine.get(a.recipe.id) if a.recipe is not None else None
            if file is None or a.recipe.version >= file.version or not any(v >= a.recipe.version for v in file.upgrade):
                continue
            form = apply.upgrade_form(None, file, a.recipe.form, a.recipe.version)
            self.config.automations[aid] = replace(a, recipe=replace(a.recipe, form=form, version=file.version))
            _LOGGER.info("%s: its settings moved to %s version %s", a.name, file.name, file.version)
            changed = True
        if changed:
            await self.config.async_save()

    def _distance_beside(self, entity_id: str) -> str | None:
        """The one distance sensor on the same device as this entity (None: no device, none or several)."""
        reg = er.async_get(self.hass)
        entry = reg.async_get(entity_id)
        if entry is None or entry.device_id is None:
            return None
        found = [e.entity_id for e in er.async_entries_for_device(reg, entry.device_id)
                 if e.domain == "sensor" and e.disabled_by is None and _is_distance(self.hass, e)]
        return found[0] if len(found) == 1 else None

    def recipe_blocked(self, old, new) -> str | None:
        """Why a new version of a recipe can't be taken now (a power-cycle it drops is mid-way)."""
        change = apply.plan_change(old, new, self.config.automations, self.config.house)
        return apply.blocked(change, self.runtime.runs, {aid: a.name for aid, a in self.config.automations.items()})

    def recipe_changes(self, old, new, forms: Mapping[str, Mapping] | None = None, *,
                       rows_only: bool = False) -> list[str]:
        """The automations a new version of the recipe would change (their form or their rows;
        `rows_only`: their rows)."""
        out = []
        for aid, a in self.config.automations.items():
            if a.recipe is None or a.recipe.id != new.id:
                continue
            a2 = self._relinked(old, new, a, (forms or {}).get(aid))
            h = resolve(self.config.house, a.overrides)
            if (a2 != a and not rows_only) or compile_rows(old, a.recipe.form, h, a.name) != compile_rows(new, a2.recipe.form, h, a.name):
                out.append(aid)
        return out

    @staticmethod
    def _relinked(old, new, a: Automation, values: Mapping | None) -> Automation:
        a2 = apply.apply_change(old, new, a)
        if values:
            a2 = replace(a2, recipe=replace(a2.recipe, form={**a2.recipe.form, **values}))
        return a2

    async def async_save_recipe(self, recipe_id: str, text: str,
                                forms: Mapping[str, Mapping] | None = None) -> tuple[list, list[str]]:
        """A recipe's text written (only if it reads and builds; a failed write raises and changes
        nothing) and its automations moved to it: (the text's problems, the automations changed).
        `forms`: values some automations get on top (Make it a setting: the one it was made from
        keeps its value). Raises `RecipeBusy` when a power-cycle it drops is mid-way — checked under
        the automations' locks, so none can start between the check and the write."""
        changed: list[str] = []
        async with self._recipe_locks(recipe_id):
            old = self.book.mine.get(recipe_id)
            if old is not None:
                new, _p = self.book.check(text, recipe_id)
                if new is not None and (why := self.recipe_blocked(old, new)):
                    raise RecipeBusy(why)
            problems = await self.book.async_save(recipe_id, text)
            new = self.book.mine.get(recipe_id)
            if old is not None and new is not None and new.text == text:
                self._deferred.pop(recipe_id, None)
                changed = self.recipe_changes(old, new, forms)
                await self._apply_recipe(old, new, forms)
        self.recipes_changed()
        return problems, changed

    async def async_remove_recipe(self, recipe_id: str) -> None:
        """One of My recipes removed (`book.async_remove`: raises `RecipeInUse` while an automation
        links to it); the page's lists and New automation's tiles follow."""
        await self.book.async_remove(recipe_id)
        self._deferred.pop(recipe_id, None)
        self.recipes_changed()

    async def async_apply_recipe(self, old, new, forms: Mapping[str, Mapping] | None = None) -> None:
        """`_apply_recipe` under the automations' locks."""
        async with self._recipe_locks(new.id):
            await self._apply_recipe(old, new, forms)

    async def _apply_recipe(self, old, new, forms: Mapping[str, Mapping] | None = None) -> None:
        """Every automation made from the recipe follows its new version (the caller holds their
        locks): its form keeps what still fits (`apply.apply_change`). A row the new version drops
        has its timers and timed actions cancelled and its holds let go — nothing is turned off. One
        that is on with a gentle move in flight whose rows change is switched off and on around it,
        as a save of its form would (`async_put_automation`)."""
        for aid in [aid for aid, a in self.config.automations.items() if a.recipe is not None and a.recipe.id == new.id]:
            a = self.config.automations.get(aid)
            if a is None or a.recipe is None or a.recipe.id != new.id:
                continue
            a2 = self._relinked(old, new, a, (forms or {}).get(aid))
            had = {i.key for i in old.inputs}
            given = set((forms or {}).get(aid) or {})
            fresh = [i.key for i in new.inputs if i.key not in had and i.key not in given]
            keep = [k for k in self.config.new_inputs.get(aid, []) if any(i.key == k for i in new.inputs)]
            if keep or fresh:
                self.config.new_inputs[aid] = keep + [k for k in fresh if k not in keep]
            else:
                self.config.new_inputs.pop(aid, None)
            h = resolve(self.config.house, a.overrides)
            before = compile_rows(old, a.recipe.form, h, a.name, self.config.engine)
            after = compile_rows(new, a2.recipe.form, h, a.name, self.config.engine)
            gone = {r.id for r in _walk(before)} - {r.id for r in _walk(after)}
            restart = (a.enabled and not self._stopped and before != after
                       and self._mid_move(a, before) and not gone)
            if restart:
                await self._restart_rows(a, set(), rows=before)
            elif before != after:
                self._drop_rows(aid, before, after, gone)
            self.config.automations[aid] = a2
            self._rows.pop(aid, None)
            if restart and a2.enabled:
                self._rewatch()
                await self._run_hook(a2, engine.switched_on)
        await self.config.async_save()
        await self.runtime.async_save_now()

    def _drop_rows(self, aid: str, before, after, gone: set[str]) -> None:
        """Rows that went: their memory, timers and timed actions forgotten; and every hold this
        automation has on a light no row of the new rows names any more let go, with its timed
        actions — a block's lights (its settings) as much as a THEN row's targets (nothing is sent)."""
        named = _named(after)
        run = self.runtime.runs.get(aid)
        if run is not None:
            self.runtime.runs[aid] = replace(
                run, memory={k: v for k, v in run.memory.items() if k not in gone},
                timers={k: t for k, t in run.timers.items() if k.split(":", 1)[0] not in gone},
                pending={k: p for k, p in run.pending.items()
                         if not k.startswith("act:") or k.removeprefix("act:") in named})
        for light, owners in self.holds.to_dict().items():
            if aid in owners and light not in named:
                self.holds.release(light, aid)

    def recipes_changed(self) -> None:
        """The recipes in use changed: every automation's rows are built again."""
        self._rows.clear()
        self.broken.clear()
        self.runaway.clear()
        self._rewatch()
        self._arm_timer()
        self._notify()

    # ---- changes from the page --------------------------------------------------------

    async def async_put_automation(self, a: Automation, *, keep_switch: bool = False) -> None:
        """Saved, and run as saved from now on. With `keep_switch` (a save from the page) it keeps
        the on/off and pause the stored one has when the lock is taken: a switch-on, switch-off or
        pause that finished meanwhile is never written over.

        A switched-on one whose rows change while a block is mid-move (a gentle move in flight, a
        power-cycle in progress), or that loses rows, is switched off and on around the save, as
        the owner would: the old rows' `stop` hooks, their holds let go, their timers and timed
        actions dropped (a plug left off is watched), then `switched_on` on the new rows.

        One linked to a Library recipe with no My copy gets the copy first."""
        if a.recipe is not None and a.recipe.id not in self.book.mine:
            await self.book.async_ensure([a.recipe.id])
        async with self._lock(a.id):
            old = self.config.automations.get(a.id)
            if keep_switch and old is not None:
                a = replace(a, enabled=old.enabled, paused_reason=old.paused_reason)
                self.config.new_inputs.pop(a.id, None)  # saved from the page: its form has seen every input
            if old is not None and (run := self.runtime.runs.get(a.id)) is not None:
                # a power-cycle whose plug is off can't lose its row: only its memory brings the
                # plug back on (and tries again), so the save waits until the plug is on again
                kept = {r.id for r in _walk(recipes.rows_of(a, self.config.house, self.config.engine))}
                if any(_cycling(m) and rid not in kept for rid, m in run.memory.items()):
                    raise HomeAssistantError(moving.MID_CYCLE)
            restart = False
            if old is not None and old.enabled and not self._stopped:
                old_rows, new_rows = self.rows_of(old), recipes.rows_of(a, self.config.house, self.config.engine)
                gone = {r.id for r in _walk(old_rows)} - {r.id for r in _walk(new_rows)}
                restart = old_rows != new_rows and (bool(gone) or self._mid_move(old))
            if restart:
                await self._restart_rows(old, gone)
            self.config.automations[a.id] = a
            self.broken.pop(a.id, None)
            self.runaway.pop(a.id, None)
            await self.config.async_save()
            if restart:
                await self.runtime.async_save_now()
                if a.enabled:
                    self._rewatch()
                    await self._run_hook(a, engine.switched_on)
        self._rewatch()
        self._arm_timer()
        self._notify()

    async def _restart_rows(self, old: Automation, gone: set[str], rows: tuple[Row, ...] | None = None) -> None:
        """The first half of a switch-off for rows about to change (under the automation's lock);
        `rows`: the rows it runs now, when its recipe has already moved on."""
        run = self.runtime.runs.get(old.id, RunState.empty())
        now = dt_util.utcnow()
        rows = rows if rows is not None else self.rows_of(old)
        moving_rows = [r for r in rows if r.kind == "block" and gentle.moving(run.memory.get(r.id) or {})]
        await self._run_hook(old, engine.stop, rows=rows)
        if moving_rows:
            self._say_lines(old, [LogLine(now, "Gentle move stopped", "its settings changed",
                                          "Gentle move stopped: its settings changed.",
                                          (Link("blk", old.name, "changed"),), key=True)])
        for light, owners in self.holds.to_dict().items():
            if old.id in owners:
                self.holds.release(light, old.id)
        if (run := self.runtime.runs.get(old.id)) is not None:
            memory = {k: v for k, v in run.memory.items() if k not in gone}
            self.runtime.runs[old.id] = replace(run, memory=memory, timers={}, pending={})
        self._watch_plugs(old)

    def _mid_move(self, a: Automation, rows: tuple[Row, ...] | None = None) -> bool:
        """A block of this automation is in the middle of something: a gentle move in flight, or a
        power-cycle with its plug off."""
        run = self.runtime.runs.get(a.id)
        if run is None:
            return False
        for row in rows if rows is not None else self.rows_of(a):
            mem = run.memory.get(row.id) or {}
            if row.kind == "block" and (gentle.moving(mem) or mem.get("in_progress")):
                return True
        return False

    async def async_remove_automation(self, automation_id: str) -> None:
        """Forgotten, with its memory, timers and timed actions. One that is on is switched off
        first (its holds let go, its `stop` hook run): nothing is turned off but what a stop asks
        for. `moving.async_delete` gives a gentle cover's entity ids back."""
        a = self.config.automations.get(automation_id)
        if a is None:
            return
        if a.enabled:
            await self.async_switch_off(automation_id)
        async with self._lock(automation_id):
            self.config.automations.pop(automation_id, None)
            self.runtime.runs.pop(automation_id, None)
            self.broken.pop(automation_id, None)
            self.runaway.pop(automation_id, None)
            self._rows.pop(automation_id, None)
            self.history.forget(automation_id)  # one made later with the same name starts afresh
            await self.config.async_save()
            await self.runtime.async_save_now()
        self._end_plug_watch(automation_id)
        self._fifo.pop(automation_id, None)
        self._rewatch()
        self._arm_timer()
        self._notify()

    async def async_seed_memory(self, automation_id: str, row_id: str, values: Mapping[str, Any]) -> None:
        """Set some of a block's memory (saved at once)."""
        async with self._lock(automation_id):
            run = self.runtime.runs.get(automation_id, RunState.empty())
            mem = {**(run.memory.get(row_id) or {}), **values}
            self.runtime.runs[automation_id] = replace(run, memory={**run.memory, row_id: mem})
            await self.runtime.async_save_now()

    async def async_switch_on(self, automation_id: str) -> None:
        """On, and any pause cleared. `moving.async_enable` calls this once the old ones are off.

        No `start` is sent (blocks' memory may be stale from before the switch-off); only blocks
        with a `switched_on` hook act — an in-progress power-cycle turns its plug back on."""
        self._end_plug_watch(automation_id)
        async with self._lock(automation_id):
            # read under the lock: a page save that finished meanwhile is kept
            a = self.config.automations.get(automation_id)
            if a is None:
                return
            a = replace(a, enabled=True, paused_reason=None)
            self.config.automations[automation_id] = a
            await self.config.async_save()
            self._rewatch()  # what the hook changes (a plug turned back on) is heard
            if not self._stopped:
                await self._run_hook(a, engine.switched_on)
        self._rewatch()
        self._arm_timer()
        self._notify()

    async def async_switch_off(self, automation_id: str, paused_reason: str | None = None) -> None:
        """Off: its holds let go, its timers and timed actions dropped; nothing is turned off —
        except what a block's `stop` hook asks for first (a power-cycle's plug back on). A plug
        left in progress is then watched until it reads on (`_watch_plug`).

        Taken under the automation's lock, so a run already waiting finds it off."""
        async with self._lock(automation_id):
            a = self.config.automations[automation_id]
            if a.enabled:
                await self._run_hook(a, engine.stop)
            self.config.automations[automation_id] = replace(a, enabled=False, paused_reason=paused_reason)
            for light, owners in self.holds.to_dict().items():
                if automation_id in owners:
                    self.holds.release(light, automation_id)
            if (run := self.runtime.runs.get(automation_id)) is not None:
                self.runtime.runs[automation_id] = replace(run, timers={}, pending={})
            await self.config.async_save()
            await self.runtime.async_save_now()
            if a.enabled:
                self._watch_plugs(a)
        self._rewatch()
        self._arm_timer()
        self._notify()

    async def _run_hook(self, a: Automation, hook: Callable[..., engine.Effects],
                        rows: tuple[Row, ...] | None = None) -> None:
        """A block hook (`engine.stop` / `engine.switched_on`): its commands carried out at once."""
        now = dt_util.utcnow()
        before = self.runtime.runs.get(a.id, RunState.empty())
        try:
            eff = hook(a, rows if rows is not None else self.rows_of(a), before, self._ctx(now, resolve(self.config.house, a.overrides),
                                                              self.area_name(a)))
        except Exception as err:  # noqa: BLE001 - one automation must never stop the others
            self._broke(a, err)
            return
        self.runtime.runs[a.id] = eff.run
        self._follow_moves(a, before, eff.run)
        if _cycle_changed(before, eff.run):
            await self.runtime.async_save_now()
        lines, did = list(eff.log), []
        for cmd in eff.commands:
            lines += await self._execute(a, cmd, now, False, did)
        if not eff.log:
            lines += did
        self._say_lines(a, lines)

    def _say_lines(self, a: Automation, lines: list[LogLine]) -> None:
        area = self.area_name(a)
        for line in lines:
            self.history.add(entry_of(line, a, area))

    # ---- a plug left off by a switch-off ---------------------------------------------------

    def _watch_plugs(self, a: Automation, tries: int = 1) -> None:
        """After a stop (`tries` = 1: the stop hook sent the first turn-on) or at start-up (0):
        each block still `in_progress` has its plug watched, whatever `enabled` says."""
        self._end_plug_watch(a.id)
        run = self.runtime.runs.get(a.id, RunState.empty())
        for row in self.rows_of(a):
            block = blocks.REGISTRY.get(row.block or "") if row.kind == "block" else None
            watch = getattr(block, "plug_watch", None)
            try:
                spec = watch(row.settings, run.memory.get(row.id, {})) if watch is not None else None
            except Exception as err:  # noqa: BLE001 - one automation must never stop the others
                self._broke(a, err)
                continue
            if spec is not None:
                self._plug_watch_next(a.id, row.id, spec, tries)

    def _plug_watch_next(self, aid: str, row_id: str, spec, tries: int, last_on: datetime | None = None) -> None:
        """The next check in 30 s; while the watch runs, the plug's own changes are heard too."""
        async def check(_now: datetime) -> None:
            self._plug_watches.pop(aid, None)
            await self._plug_check(aid, row_id, spec, tries, last_on)

        if (unsub := self._plug_watches.pop(aid, None)) is not None:
            unsub()
        self._plug_watches[aid] = async_call_later(self.hass, PLUG_EVERY, check)
        if aid not in self._plug_listens:
            @callback
            def changed(event: Event) -> None:
                old, new = event.data.get("old_state"), event.data.get("new_state")
                if old is not None and new is not None and old.state in _GONE and new.state == "off":
                    self._spawn(self._plug_back(aid, spec))

            self._plug_listens[aid] = async_track_state_change_event(self.hass, [spec.plug], changed)

    def _end_plug_watch(self, aid: str) -> None:
        for book in (self._plug_watches, self._plug_listens):
            if (unsub := book.pop(aid, None)) is not None:
                unsub()

    def _old_cycling_now(self, a: Automation, now: datetime) -> bool:
        """A replaced old automation is on and its in-progress helper went on no longer ago than
        one of its runs can last: it is mid-cycle and the plug is its own. A helper on for
        longer was left on by its failure path, and does not hold the watch back."""
        if not any((k := moving.KINDS.get(r.kind)) is not None and k.is_on(self.hass, r) for r in a.replaces):
            return False
        helper = blocks.recovery.old_helper(a)
        st = self.hass.states.get(helper) if helper is not None else None
        return (st is not None and st.state == "on"
                and now - st.last_changed <= blocks.recovery.old_cycle_longest(a))

    async def _plug_on(self, a: Automation, spec, now: datetime) -> None:
        did: list[LogLine] = []
        lines = await self._execute(a, Command(Action("turn_on", (spec.plug,)), f"{spec.name}: plug back on"),
                                    now, False, did)
        self._say_lines(a, lines or did)

    async def _plug_back(self, aid: str, spec) -> None:
        """A watched plug back from unavailable/unknown still off: turned on at once (not a try)."""
        a = self.config.automations.get(aid)
        if self._stopped or a is None or a.enabled or aid not in self._plug_listens:
            return
        now = dt_util.utcnow()
        if not self._old_cycling_now(a, now):
            await self._plug_on(a, spec, now)

    async def _plug_check(self, aid: str, row_id: str, spec, tries: int, last_on: datetime | None) -> None:
        """One check of a plug a stop left in progress. The watch only ends when the plug reads
        on (or the automation is switched on, removed, or Roomwise unloads): until then it is
        rescheduled every 30 s — turning the plug on up to 5 times, then the ⚠️ notice once,
        then a turn-on every 10 min. While a replaced old automation is on and mid-cycle
        (`_old_cycling_now`), the plug is its own: the watch waits without acting."""
        a = self.config.automations.get(aid)
        if self._stopped or a is None or a.enabled:
            self._end_plug_watch(aid)
            return  # unloaded, removed, or switched on again (its own hook took over)
        state = self.hass.states.get(spec.plug)
        if state is not None and state.state == "on":
            self._end_plug_watch(aid)
            async with self._lock(aid):
                current = self.config.automations.get(aid)
                if current is None or current.enabled:
                    return  # switched on meanwhile: its own hook has the memory now
                run = self.runtime.runs.get(aid, RunState.empty())
                mem = dict(run.memory.get(row_id) or {})
                mem["in_progress"] = False
                self.runtime.runs[aid] = replace(run, memory={**run.memory, row_id: mem})
                await self.runtime.async_save_now()
            self._notify()
            return
        now = dt_util.utcnow()
        if self._old_cycling_now(a, now):
            self._plug_watch_next(aid, row_id, spec, tries, last_on)  # the old one's off window: wait
            return
        if tries < PLUG_TRIES:
            await self._plug_on(a, spec, now)
            self._plug_watch_next(aid, row_id, spec, tries + 1)
            return
        if tries > PLUG_TRIES:  # already told: a turn-on every 10 min until it reads on
            if last_on is None or now - last_on >= PLUG_LATER:
                await self._plug_on(a, spec, now)
                last_on = now
            self._plug_watch_next(aid, row_id, spec, tries, last_on)
            return
        self._plug_watch_next(aid, row_id, spec, PLUG_TRIES + 1, now)
        why = f"Tried {PLUG_TRIES} times, 30 s apart"
        self._say_lines(a, [LogLine(now, spec.line, why, f"{spec.line}: {why[:1].lower()}{why[1:]}.",
                                    (Link("blk", a.name, "stopped"), Link("light no", spec.plug, "off")), key=True)])
        if spec.targets:
            try:
                await self.async_notify(spec.targets, spec.name, spec.notice)
            except Exception as err:  # noqa: BLE001 - the key line is already there
                _LOGGER.warning("%s: the plug-off notice failed: %s", a.name, err)
        self._notify()

    async def async_set_light(self, entity_id: str, own: Mapping[str, Any]) -> None:
        """A light's own `steps` / `start_low` (`ConfigStore.lights`); empty: the switch's, else
        the house's, again."""
        if own:
            self.config.lights[entity_id] = dict(own)
        else:
            self.config.lights.pop(entity_id, None)
        await self.config.async_save()
        self._notify()

    async def async_set_house(self, h: HouseSettings) -> None:
        self.config.house = h
        await self.config.async_save()
        self._arm_period()
        self._notify()

    # ---- Settings › Roomwise (the engine settings) -----------------------------------------

    def _engine_applied(self) -> None:
        self.runtime.gone.after = timedelta(minutes=self.config.engine.gone_after_min)
        self.history.set_keep(self.config.engine.keep_days)

    async def async_set_engine(self, e: EngineSettings) -> None:
        """Saved and used from now on. Pause all ending: what came due while paused is caught up
        (as after a restart, by Settings' limit and its overdue turn-offs), then each paused
        automation gets `start`. No timer is armed until that is done (as at start): an overdue one
        would fire on its own, not late, before catch-up got to it."""
        before = self.config.engine
        paused = {aid for aid in self.config.automations if not self.hears(aid)}
        self.config.engine = e
        await self.config.async_save()
        self._engine_applied()
        if e.notify_targets != before.notify_targets:
            self._rows.clear()
            self._rewatch()
        if before.paused and not e.paused and not self._stopped:
            self._catching_up = True
            try:
                left = await self._catch_up(catch_up.PAUSED, only=paused)
                for aid in sorted(paused):
                    await self.async_run(aid, EngineInput("start"))
                await self._left_again(left, catch_up.PAUSED, paused)
            finally:
                self._catching_up = False
        self.runtime.save_soon()
        self._arm_gone()
        self._arm_timer()
        self._notify()

    async def _catch_up(self, late: str, only: set[str] | None = None) -> set[tuple[str, str]]:
        """Timers and timed actions that came due meanwhile (`late`: "while Home Assistant was off",
        or "while Roomwise was paused"): those due less than Settings' "catch up after a restart"
        ago fire, late, in one due order across automations. Older ones: a turn-off still runs when
        Settings says so (`_overdue_off`); the rest is left as it was. Returns what was left."""
        now = dt_util.utcnow()
        runs = {aid: self.runtime.runs.get(aid, RunState.empty()) for aid in self.config.automations
                if (only is None or aid in only) and self.hears(aid)}
        runs = {aid: self._not_awaiting(aid, run) for aid, run in runs.items()}
        fire, drop = catch_up.split(catch_up.overdue(runs, now),  now,
                                    timedelta(minutes=self.config.engine.catch_up_min))
        for _due, aid, key in fire:
            await self.async_run(aid, EngineInput("timer", key=key, late=True, data={"late": late}))
        left: set[tuple[str, str]] = set()
        for due, aid, key in drop:
            if self.config.engine.overdue_off and await self._overdue_off(aid, key, due, now, late):
                continue
            await self._leave(aid, key, due, now)
            left.add((aid, key))
        return left

    async def _overdue_off(self, aid: str, key: str, due: datetime, now: datetime, late: str) -> bool:
        """An overdue timer or timed action run now if all it does is turn things off: a thing
        already off gets nothing sent ("Already off"), one that is on is turned off ("Turned off
        late after a restart"). False: it does more than that, and is left as it was."""
        async with self._lock(aid):
            a = self.config.automations.get(aid)
            run = self.runtime.runs.get(aid)
            if a is None or run is None or (key not in run.timers and key not in run.pending):
                self._awaiting.pop((aid, key), None)
                return True  # gone meanwhile: nothing to leave
            waiting = self._awaiting.get((aid, key))
            cur = run.timers.get(key) or (run.pending[key].due if key in run.pending else None)
            if waiting is not None and cur != waiting[0]:
                self._awaiting.pop((aid, key), None)  # replaced meanwhile by a newer one: that one is its own
                return True
            area = self.area_name(a)
            try:
                eff = engine.handle(a, self.rows_of(a), run, EngineInput("timer", key=key, late=True, data={"late": late}),
                                    self._ctx(now, resolve(self.config.house, a.overrides), area))
            except Exception as err:  # noqa: BLE001 - one automation must never stop the others
                self._broke(a, err)
                return False
            if not catch_up.only_turns_off(run, eff.commands, eff.run,
                                           empty=catch_up.empty_counts(self.rows_of(a), key)):
                return False
            silent = frozenset(t for cmd in eff.commands for t in cmd.action.targets if self._undecided(t))
            if silent:  # a light that hasn't reported is not off: wait for it, hold and off both kept
                self._await(aid, key, due, late, silent, now)
                return True
            self._awaiting.pop((aid, key), None)
            self._ran_away(aid, eff, now)
            self.runtime.runs[aid] = eff.run
            self._follow_moves(a, run, eff.run)
            lines = [replace(line, why=_late(line.why, late), key=True) for line in eff.log]
            tz = dt_util.get_default_time_zone()
            for cmd in eff.commands:
                off = [t for t in cmd.action.targets if not self._is_on(t)]
                on = [t for t in cmd.action.targets if self._is_on(t)]
                for t in off:  # nothing to send; its hold goes as the off would take it
                    if aid in self.holds.holders(t):
                        self.holds.release(t, aid)
                if off:
                    lines.append(catch_up.late_off_line(_and([self._name(t) for t in off]), True, due, now, tz,
                                                        a.name, late))
                if on:
                    did: list[LogLine] = []
                    lines += await self._execute(a, replace(cmd, action=replace(cmd.action, targets=tuple(on))),
                                                 now, False, did)
                    done = [t for t in on if not self._is_on(t)] or (on if did else [])
                    if done:
                        lines.append(catch_up.late_off_line(_and([self._name(t) for t in done]), False, due, now,
                                                            tz, a.name, late))
            for line in lines:
                self.history.add(entry_of(line, a, area))
            for trip in eff.trips:
                self.history.add_trip(aid, trip)
            self.runtime.save_soon()
        return True

    def _undecided(self, entity_id: str) -> bool:
        """A target that doesn't say whether it is on: unavailable, unknown, or not there yet."""
        s = self.hass.states.get(entity_id)
        return s is None or s.state in ("unavailable", "unknown")

    def _not_awaiting(self, aid: str, run: RunState) -> RunState:
        """The run without the overdue offs that wait for a light: they are not due for anything else."""
        keys = {k for (a, k) in self._awaiting if a == aid}
        if not keys:
            return run
        waits = {k: v[0] for (a, k), v in self._awaiting.items() if a == aid}
        # only the very off that waits: a newer one under the same key (a fresh trigger) is its own
        return RunState(run.memory, {k: v for k, v in run.timers.items() if waits.get(k) != v},
                        {k: v for k, v in run.pending.items() if waits.get(k) != v.due})

    def _await(self, aid: str, key: str, due: datetime, late: str, targets: frozenset[str], now: datetime) -> None:
        """An overdue off that waits until `targets` report (at most `ANSWER_WAIT`); its timer, hold and
        memory stay as they were."""
        first = self._awaiting.get((aid, key))
        until = first[3] if first is not None else now + ANSWER_WAIT
        self._awaiting[(aid, key)] = (due, late, targets, until)
        self._await_rearm()

    def _await_rearm(self) -> None:
        """Listen to the waited-for lights, and for the end of the longest wait."""
        for name in ("_await_watch", "_await_unsub"):
            unsub = getattr(self, name)
            if unsub is not None:
                unsub()
                setattr(self, name, None)
        if not self._awaiting or self._stopped:
            return
        targets = sorted(frozenset().union(*(v[2] for v in self._awaiting.values())))
        self._await_watch = async_track_state_change_event(self.hass, targets, self._awaited)
        until = min(v[3] for v in self._awaiting.values())
        self._await_unsub = async_track_point_in_utc_time(self.hass, self._await_over, until)

    @callback
    def _awaited(self, event: Event) -> None:
        new = event.data.get("new_state")
        if new is None or new.state in ("unavailable", "unknown"):
            return
        eid = event.data["entity_id"]
        self._spawn(self._await_retry({k for k, v in self._awaiting.items() if eid in v[2]}))

    async def _await_retry(self, keys: set[tuple[str, str]]) -> None:
        """A waited-for light reported: the off is judged again (it stays waiting if another target is silent)."""
        for aid, key in sorted(keys):
            entry = self._awaiting.get((aid, key))
            if entry is None:
                continue
            if not await self._overdue_off(aid, key, entry[0], dt_util.utcnow(), entry[1]):
                self._awaiting.pop((aid, key), None)
                await self._leave(aid, key, entry[0], dt_util.utcnow())
        self._await_rearm()

    @callback
    def _await_over(self, _now: datetime) -> None:
        self._await_unsub = None
        self._spawn(self._await_end())

    async def _await_end(self) -> None:
        """The waiting is over for those whose time is up: a light that never reported. Dropped, its hold
        let go, and a key line says so."""
        now = dt_util.utcnow()
        for (aid, key), (due, _late, targets, until) in sorted(self._awaiting.items()):
            if until > now:
                continue
            self._awaiting.pop((aid, key))
            async with self._lock(aid):
                a = self.config.automations.get(aid)
                run = self.runtime.runs.get(aid)
                if a is None or run is None:
                    continue
                what = catch_up.thing(a.name, run, key, self._name)
                self._let_go(aid, run, key)
                self._block_left(a, aid, key)
                self._say_lines(a, [catch_up.silent_line(what, _and([self._name(t) for t in sorted(targets)]), due, now,
                                                        dt_util.get_default_time_zone(), a.name)])
                self.runtime.save_soon()
        self._await_rearm()

    async def _leave(self, aid: str, key: str, due: datetime, now: datetime) -> None:
        """A timer or timed action too old to catch up on: dropped, its holds let go without an
        off, and a key line says so — but for a block's timer that only re-reads what it watches
        (an appliance's `check`: `start` looks again at once), which is dropped without a word."""
        async with self._lock(aid):
            a = self.config.automations.get(aid)
            run = self.runtime.runs.get(aid)
            if a is None or run is None:
                return
            what = catch_up.thing(a.name, run, key, self._name)
            self._let_go(aid, run, key)
            self._block_left(a, aid, key)
            if not self._quiet_timer(a, key):
                self._say_lines(a, [catch_up.left_line(what, due, now, dt_util.get_default_time_zone(), a.name)])
            self.runtime.save_soon()

    def _block_left(self, a: Automation, aid: str, key: str) -> None:
        """A block's timer left as it was: its block is told, so the next start (or the end of a
        pause) doesn't arm it again from its memory and fire it late after all."""
        row_id, _, name = key.partition(":")
        if row_id == "act":
            return
        row = next((r for r in _walk(self.rows_of(a)) if r.id == row_id), None)
        block = blocks.REGISTRY.get(row.block or "") if row is not None and row.kind == "block" else None
        run = self.runtime.runs.get(aid)
        if block is None or run is None or not hasattr(block, "left") or row_id not in run.memory:
            return
        run.memory[row_id] = block.left(run.memory[row_id], name)

    def _quiet_timer(self, a: Automation, key: str) -> bool:
        row_id, _, name = key.partition(":")
        if row_id == "act":
            return False
        row = next((r for r in _walk(self.rows_of(a)) if r.id == row_id), None)
        block = blocks.REGISTRY.get(row.block or "") if row is not None and row.kind == "block" else None
        return block is not None and name in getattr(block, "quiet_timers", ())

    def _let_go(self, aid: str, run: RunState, key: str) -> None:
        """A timer or timed action dropped, and the holds it kept let go (without an off)."""
        self.runtime.runs[aid], lights = catch_up.drop(run, key)
        for light, owners in self.holds.to_dict().items():
            if aid in owners and (lights is None or light in lights):
                self.holds.release(light, aid)

    async def _left_again(self, left: set[tuple[str, str]], late: str, only: set[str] | None = None) -> None:
        """After `start` (`catch_up.after_start`): a timer its block re-armed from memory (Direction,
        Countdown, Humidity…) that catch-up had left as it was is left again, silently — armed, it
        would fire at once, not late, and the passage it ends would be acted on after all. A timer a
        block armed in the past for the first time (the Watchdog's, for a sensor that went out while
        nothing heard it) fires now, late: dropping it would lose it for good."""
        now = dt_util.utcnow()
        runs = {aid: self._not_awaiting(aid, run) for aid, run in self.runtime.runs.items()
                if aid in self.config.automations and (only is None or aid in only) and self.hears(aid)}
        again, fresh = catch_up.after_start(runs, now, timedelta(minutes=self.config.engine.catch_up_min), left)
        for _due, aid, key in again:
            self._let_go(aid, self.runtime.runs[aid], key)
        for _due, aid, key in fresh:
            await self.async_run(aid, EngineInput("timer", key=key, late=True, data={"late": late}))
        if again:
            self.runtime.save_soon()

    # ---- the time of day --------------------------------------------------------------

    def _sun_for(self, day: date) -> Sun:
        sun = self._sun.get(day)
        if sun is None:
            rise = get_astral_event_date(self.hass, "sunrise", day)
            down = get_astral_event_date(self.hass, "sunset", day)
            tz = dt_util.get_default_time_zone()
            midnight = datetime.combine(day, datetime.min.time(), tz)
            # No sunrise or sunset that day (far north or south): 06:00 and 18:00 stand in.
            sun = Sun(rise or midnight + timedelta(hours=6), down or midnight + timedelta(hours=18))
            if len(self._sun) > 16:
                self._sun.clear()
            self._sun[day] = sun
        return sun

    @staticmethod
    def _starts(h: HouseSettings) -> dict[str, Start]:
        return {"day": h.day, "evening": h.evening, "night": h.night}

    def _ctx(self, now: datetime, h: HouseSettings, area: str = "") -> Ctx:
        tz = dt_util.get_default_time_zone()
        period = periods.period_at(now, self._starts(h), self._sun_for, tz)
        return Ctx(now=now, period=period, states=self._states, house=h, names=self._names,
                   area=area, tz=tz, tariff=self.electricity.now(now))

    def ctx(self, now: datetime, a: Automation | None = None) -> Ctx:
        """The context blocks read; with an automation, its own house settings and its room."""
        if a is None:
            return self._ctx(now, self.config.house)
        return self._ctx(now, resolve(self.config.house, a.overrides), self.area_name(a))

    def sun_for(self, day: date) -> Sun:
        return self._sun_for(day)

    def known(self) -> Known:
        """What exists in Home Assistant and which blocks there are, for `problems.evaluate`."""
        entities = frozenset(self.hass.states.async_entity_ids()) | frozenset(er.async_get(self.hass).entities)
        return Known(entities=entities, blocks={k: b.outcomes for k, b in blocks.REGISTRY.items()},
                     can_see=self._can_see)

    def _can_see(self, entity_id: str) -> bool:
        """Whether an entity can "see someone": a binary sensor that is a motion, occupancy or presence
        sensor, or says no class (a template, many mmWave sensors: the pickers offer those too). One
        that isn't in Home Assistant is the "not there" problem's to report."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return True
        return entity_id.startswith("binary_sensor.") and state.attributes.get("device_class") in (None, *PRESENCE_CLASSES)

    def entity_area(self, entity_id: str) -> str | None:
        """The name of the area an entity is in (its own, else its device's)."""
        entry = er.async_get(self.hass).async_get(entity_id)
        area_id = entry.area_id if entry is not None else None
        if area_id is None and entry is not None and entry.device_id:
            device = dr.async_get(self.hass).async_get(entry.device_id)
            area_id = device.area_id if device is not None else None
        area = ar.async_get(self.hass).async_get_area(area_id) if area_id else None
        return area.name if area is not None else None

    def _arm_period(self) -> None:
        if self._period_unsub is not None:
            self._period_unsub()
            self._period_unsub = None
        if self._stopped:
            return
        tz = dt_util.get_default_time_zone()
        at = periods.next_change(dt_util.utcnow(), self._starts(self.config.house), self._sun_for, tz)
        self._period_unsub = async_track_point_in_utc_time(self.hass, self._period_changed, at)

    @callback
    def _period_changed(self, now: datetime) -> None:
        self._period_unsub = None
        h = self.config.house
        name = periods.period_at(now, self._starts(h), self._sun_for, dt_util.get_default_time_zone())
        what = f"{name.capitalize()} starts"
        words = _start_words(getattr(h, name))
        # as the canvas: "Night starts" · "Settings · 23:00"
        sentence = (f"{what} at {words if words[:1].isdigit() else words[:1].lower() + words[1:]}, as set in Settings. "
                    f"Lights that come on from now use their {name} brightness.")
        self.history.add(Entry(now, None, HOUSE_AREA, what, f"Settings · {words}", sentence,
                               (Link("cond", what, words),), key=False))
        self._arm_period()
        self._notify()

    # ---- listening ----------------------------------------------------------------------

    def _rewatch(self) -> None:
        watched_by: dict[str, frozenset[str]] = {}
        pressed_by: dict[str, set[str]] = {}
        pressed_on: dict[str, set[str]] = {}
        gentle_watch: dict[str, set[tuple[str, str]]] = {}
        for aid, a in self.config.automations.items():
            if not a.enabled:
                continue
            try:  # each on its own: one that can't be read is skipped, the others are heard
                rows = self.rows_of(a)
                watched = engine.watched(a, rows)
                switches = _button_switches(rows)
                moves = [(cover, row.id) for row in _gentle_rows(rows) for cover in gentle.covers_of(row.settings)]
            except Exception as err:  # noqa: BLE001
                self._broke(a, err)
                continue
            watched_by[aid] = watched
            for device, topic in switches:
                if device:
                    pressed_by.setdefault(device, set()).add(aid)
                if topic:
                    pressed_on.setdefault(topic, set()).add(aid)
            for cover, row_id in moves:
                gentle_watch.setdefault(cover, set()).add((aid, row_id))
        self._watched_by = watched_by
        self._distance_pairs = self._distances_of()
        for gone in [k for k in self.runtime.distance_seen if k not in self._distance_pairs]:
            del self.runtime.distance_seen[gone]   # no automation uses it (or its limit) any more
        self._pressed_by = {d: frozenset(ids) for d, ids in pressed_by.items()}
        self._pressed_on = {t: frozenset(ids) for t, ids in pressed_on.items()}
        self._hear_topics()
        self._arm_times()
        self._gentle_watch = {c: frozenset(owners) for c, owners in gentle_watch.items()}
        wanted = frozenset().union(*self._watched_by.values(), self.holds.to_dict())
        if wanted == self._watching or self._stopped:
            return
        if self._watch_unsub is not None:
            self._watch_unsub()
            self._watch_unsub = None
        self._watching = wanted
        if wanted:
            self._watch_unsub = async_track_state_change_event(self.hass, sorted(wanted), self._changed)

    def _distances_of(self) -> dict[str, frozenset[str]]:
        """Every distance sensor an enabled automation uses with a limit, and the presence sensors it goes with."""
        pairs: dict[str, set[str]] = {}
        for a in self.config.automations.values():
            if not a.enabled:
                continue
            try:
                for distance, sensors in limited_distances(self.rows_of(a)).items():
                    pairs.setdefault(distance, set()).update(sensors)
            except Exception as err:  # noqa: BLE001 - one automation must never stop the others
                self._broke(a, err)
        return {d: frozenset(s) for d, s in pairs.items()}

    def _note_distance(self, eid: str, old, new) -> None:
        """Remembers, per distance sensor with a limit, how many times its presence sensor turned on and
        whether it ever read a real (non-zero) distance while that sensor was on: a sensor that never
        does can't let anyone through its limit (`gates.never_distance`)."""
        seen = self.runtime.distance_seen
        if eid in self._distance_pairs and (value := _reading(new).number()) is not None and value != 0:
            mine = seen.setdefault(eid, {"episodes": 0, "read": None})
            if mine["read"] is None and any((s := self.hass.states.get(p)) is not None and s.state == "on"
                                            for p in self._distance_pairs[eid]):
                mine["read"] = dt_util.utcnow().isoformat()
                self.runtime.save_soon()
                self._notify()
        if new.state == "on" and (old is None or old.state != "on"):
            for distance, sensors in self._distance_pairs.items():
                d = self.hass.states.get(distance)
                if eid in sensors and d is not None and d.state not in ("unavailable", "unknown"):  # a dead one says nothing
                    mine = seen.setdefault(distance, {"episodes": 0, "read": None})
                    if mine["read"] is None:
                        mine["episodes"] += 1
                        self.runtime.save_soon()
                        if mine["episodes"] == DISTANCE_EPISODES:
                            self._notify()

    @callback
    def _changed(self, event: Event) -> None:
        eid = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if new is None:
            return  # removed
        if self._distance_pairs:
            self._note_distance(eid, old, new)
        if old is not None and old.state == new.state:
            # only its attributes changed: a curtain's new position, for the moves driving it
            if old.attributes.get("current_position") != new.attributes.get("current_position"):
                for aid in sorted(self._moving(eid)):
                    self._spawn(self.async_run(aid, EngineInput("state", entity=eid, old=_reading(old),
                                                                new=_reading(new))))
            return
        c = new.context
        hand = by_hand(classify(c.id, c.parent_id, c.user_id, self.own))
        r_old, r_new = _reading(old), _reading(new)
        # gone (unavailable / unknown): held at its last good reading for Settings' "gone after"
        if eid.split(".", 1)[0] in GONE_DOMAINS:
            deliver, _ = self.runtime.gone.seen(eid, r_new, dt_util.utcnow(), old=r_old)
            self._arm_gone()
            if not deliver:
                self.runtime.save_soon()
                return
            r_old = self.runtime.gone.old(eid) or r_old
        self._deliver(eid, r_old, r_new, hand)

    def _deliver(self, eid: str, r_old: Reading | None, r_new: Reading, hand: bool) -> None:
        """A change of a watched entity, to every automation listening to it (a held light turned
        off by hand first lets go of its holders, each told it was by hand)."""
        owners: tuple[str, ...] = ()
        if hand and r_new.state == "off":
            owners = self.holds.drop_all(eid)
            if owners:
                self.runtime.save_soon()
        for aid in owners:
            if aid in self.config.automations:
                self._spawn(self.async_run(aid, EngineInput("state", entity=eid, old=r_old, new=r_new, by_hand=True)))
        for aid, ids in self._watched_by.items():
            if aid not in owners and eid in ids:
                self._spawn(self.async_run(aid, EngineInput("state", entity=eid, old=r_old, new=r_new, by_hand=hand)))

    def _arm_gone(self) -> None:
        """One listener for the earliest end of a gone sensor's hold."""
        at = None if self._stopped else self.runtime.gone.next_due()
        if at == self._gone_at:
            return
        if self._gone_unsub is not None:
            self._gone_unsub()
            self._gone_unsub = None
        self._gone_at = at
        if at is not None:
            self._gone_unsub = async_track_point_in_utc_time(self.hass, self._gone_fired, at)

    @callback
    def _gone_fired(self, _now: datetime) -> None:
        self._gone_unsub, self._gone_at = None, None
        gone = self.runtime.gone
        for eid in gone.due(dt_util.utcnow()):
            if (new := gone.reading(eid)) is not None:
                self._deliver(eid, gone.old(eid), new, False)
        self.runtime.save_soon()
        self._arm_gone()

    def _gone_back(self) -> None:
        """At start: a sensor held when Roomwise stopped that is back is no longer held (the start
        every automation gets reads it as it is)."""
        gone, now = self.runtime.gone, dt_util.utcnow()
        for eid in list(gone.overlay()):
            reading = _reading(self.hass.states.get(eid))
            if reading is not None and reading.state not in _GONE:
                gone.seen(eid, reading, now)

    def _arm_timer(self) -> None:
        if self._stopped or self._catching_up:
            return
        dues = [engine.next_due(self._not_awaiting(aid, run)) for aid, run in self.runtime.runs.items()
                if (a := self.config.automations.get(aid)) is not None and a.enabled and self.hears(aid)]
        at = min((d for d in dues if d is not None), default=None)
        if at == self._timer_at:
            return
        if self._timer_unsub is not None:
            self._timer_unsub()
            self._timer_unsub = None
        self._timer_at = at
        if at is not None:
            self._timer_unsub = async_track_point_in_utc_time(self.hass, self._timer_fired, at)

    def _arm_times(self, after: datetime | None = None) -> None:
        """One listener for the next time-of-day trigger of every switched-on automation. A time
        that passed while Home Assistant was off is not caught up (as Home Assistant's own)."""
        if self._stopped:
            return
        after = after or dt_util.utcnow()
        tz = dt_util.get_default_time_zone()
        at = min((t for a in self.config.automations.values() if a.enabled
                  if (t := self._next_time(a, after, tz)) is not None), default=None)
        if at == self._time_at:
            return
        if self._time_unsub is not None:
            self._time_unsub()
            self._time_unsub = None
        self._time_at = at
        if at is not None:
            self._time_unsub = async_track_point_in_utc_time(self.hass, self._time_fired, at)

    def _next_time(self, a: Automation, after: datetime, tz) -> datetime | None:
        try:
            return engine.next_time(self.rows_of(a), after, tz)
        except Exception as err:  # noqa: BLE001 - one automation must never stop the others
            self._broke(a, err)
            return None

    @callback
    def _time_fired(self, _now: datetime) -> None:
        at, self._time_unsub, self._time_at = self._time_at, None, None
        if at is None:
            return
        self._arm_times(at)
        for aid, a in self.config.automations.items():
            if a.enabled and self._next_time(a, at - timedelta(seconds=1), dt_util.get_default_time_zone()) == at:
                self._spawn(self.async_run(aid, EngineInput("time", data={"at": at})))

    @callback
    def _timer_fired(self, _now: datetime) -> None:
        self._timer_unsub, self._timer_at = None, None
        self._spawn(self._fire_due())

    async def _fire_due(self) -> None:
        now = dt_util.utcnow()
        for aid in list(self.runtime.runs):
            if not self.hears(aid):
                continue  # paused: due when Pause all ends (`async_set_engine`)
            for key in _due_keys(self._not_awaiting(aid, self.runtime.runs.get(aid, RunState.empty())), now):
                await self.async_run(aid, EngineInput("timer", key=key))
        self._arm_timer()

    # ---- running --------------------------------------------------------------------------

    def _lock(self, aid: str) -> asyncio.Lock:
        return self._locks.setdefault(aid, asyncio.Lock())

    def moving_lock(self, aid: str) -> asyncio.Lock:
        """Held by a switch-on, switch-off or delete from start to end (`moving`): one at a time."""
        return self._moving_locks.setdefault(aid, asyncio.Lock())

    async def async_run(self, automation_id: str, inp: EngineInput, asked: bool = False) -> None:
        """`asked`: a gentle curtain asked to move (its cover, a wall switch's gentle action) — heard
        under Pause all too, as a person's own action is."""
        if automation_id not in self.config.automations:
            return
        async with self._lock(automation_id):
            # read under the lock: switched off (or changed) while this run waited, it sees so
            a = self.config.automations.get(automation_id)
            if self._stopped or a is None or not (asked or self.hears(automation_id)):
                return  # gone, or Pause all: nothing reaches it
            now = dt_util.utcnow()
            before = self.runtime.runs.get(automation_id, RunState.empty())
            try:
                eff = engine.handle(a, self.rows_of(a), before, inp,
                                    self._ctx(now, resolve(self.config.house, a.overrides), self.area_name(a)))
            except Exception as err:  # noqa: BLE001 - one automation must never stop the others
                self._broke(a, err)
                return
            self.runtime.runs[automation_id] = eff.run
            self._ran_away(automation_id, eff, now)
            self._follow_moves(a, before, eff.run)
            if _cycle_changed(before, eff.run):
                # a power-cycle starts or ends: on disk before the plug is switched, so a restart
                # in between always knows to turn it back on
                await self.runtime.async_save_now()
            lines = list(eff.log)
            did: list[LogLine] = []
            pressed = inp.kind == "button"  # a wall-switch run counts as by hand
            for cmd in eff.commands:
                lines += await self._execute(a, cmd, now, pressed, did)
            if not eff.log:
                lines += did
            area = self.area_name(a)
            for line in lines:
                if inp.late:
                    line = replace(line, why=_late(line.why, inp.data.get("late") or LATE), key=True)
                self.history.add(entry_of(line, a, area))
            for trip in eff.trips:
                self.history.add_trip(automation_id, trip)
            self.runtime.last_seen = now
            if _long_timer_set(before, eff.run, now):
                await self.runtime.async_save_now()
            else:
                self.runtime.save_soon()
        self._rewatch()
        self._arm_timer()
        self._notify(soon=True)

    async def _execute(self, a: Automation, cmd: Command, now: datetime, pressed: bool,
                       did: list[LogLine]) -> list[LogLine]:
        """One command through the holds, then to Home Assistant. Returns the lines it says."""
        act = cmd.action
        if act.kind == "gentle":
            lines, said = self._ask_gentle(a, cmd, now)
            did += said
            return lines
        lines: list[LogLine] = []
        targets: list[str] = []
        for t in act.targets:  # the holds rule (`holds.apply`), one light at a time
            one = replace(cmd, action=replace(act, targets=(t,)))
            if holds.apply(self.holds, a.id, one, pressed, now=now, is_on=self._is_on) == "run":
                targets.append(t)
            else:
                lines.append(self._stays_on(a, t, self.holds.holders(t), cmd.why, now))
        if not targets:
            return lines
        act = replace(act, targets=tuple(targets))
        try:
            await self._call(a, act, pressed)
        except Exception as err:  # noqa: BLE001 - any failure is reported, never raised into the run
            lines.append(self._failure(a, act.kind, targets, err, now))
            if act.kind == gentle.SET_POSITION:
                # as gentle_cover did: a step that didn't go out ends the move there
                self._spawn(self.async_run(a.id, mover.stopped(targets[0], "A step failed")))
            return lines
        for t in targets:
            self.failed.pop(t, None)
        names = _and([self._name(t) for t in targets])
        what = f"{names} {_DID.get(act.kind, 'done')}"
        did.append(LogLine(now, what, cmd.why, f"{what}.", (Link("light", names, _DID.get(act.kind, "")),), key=False))
        return lines

    # ---- gentle moves ------------------------------------------------------------------

    async def async_ask(self, automation_id: str, data: Mapping[str, Any], entity: str | None = None) -> None:
        """Ask an automation's Gentle move (through its `cover_asked` trigger): `{to, tilt?}` or
        `{stop: why}`. `entity`: the gentle cover asked, if any."""
        await self.async_run(automation_id, EngineInput("state", entity=entity, data=dict(data)), asked=True)

    def _ask_gentle(self, a: Automation, cmd: Command, now: datetime) -> tuple[list[LogLine], list[LogLine]]:
        """A `gentle` action: each of its curtains is asked of the switched-on Gentle move that
        drives it (in its own run, never this one's: it may be this automation). Curtains no such
        move drives are a failure. Returns (lines said, what was done)."""
        act = cmd.action
        movers: dict[str, list[str]] = {}
        taken: set[str] = set()
        for aid, b in sorted(self.config.automations.items()):
            if not b.enabled:
                continue
            for row in _gentle_rows(self.rows_of(b)):
                for cover in gentle.covers_of(row.settings):
                    if cover in act.targets and cover not in taken:
                        taken.add(cover)
                        movers.setdefault(aid, []).append(cover)
        for aid, covers in movers.items():
            ask = gentle.asked(replace(act, targets=tuple(c for c in act.targets if c in covers)))
            self._spawn(self.async_run(aid, EngineInput("state", data=dict(ask.data)), asked=True))
        lines: list[LogLine] = []
        left = [t for t in act.targets if t not in taken]
        if left:
            lines.append(self._failure(a, act.kind, left, HomeAssistantError(
                "no Gentle curtains automation that is on moves it"), now))
        said: list[LogLine] = []
        if moved := [t for t in act.targets if t in taken]:
            names = _and([self._name(t) for t in moved])
            what = f"{names} asked to move gently"
            said.append(LogLine(now, what, cmd.why, f"{what}.", (Link("light", names, "gentle"),), key=False))
        return lines, said

    def _moving(self, cover: str) -> set[str]:
        """The automations whose gentle move in flight drives this curtain."""
        out: set[str] = set()
        for aid, row_id in self._gentle_watch.get(cover, ()):
            mem = self.runtime.runs.get(aid, RunState.empty()).memory.get(row_id) or {}
            if cover in gentle.moving_covers(mem):
                out.add(aid)
        return out

    @callback
    def _cover_command(self, targets: set[str] | None, service: str, context: Context) -> None:
        """A cover service call: each move it reaches that didn't send it is told (it steps aside)."""
        if self._stopped:
            return
        sender = self.own.owner(context.id)
        for cover in sorted(self._gentle_watch):
            if targets is not None and cover not in targets:
                continue
            for aid in sorted(self._moving(cover)):
                if aid != sender:
                    self._spawn(self.async_run(aid, mover.commanded(cover, service)))

    def _follow_moves(self, a: Automation, before: RunState, after: RunState) -> None:
        """`RoomMoves` kept in step with this run's gentle moves: one that began stops any older
        move of its curtains elsewhere."""
        for row in _gentle_rows(self.rows_of(a)):
            mem = after.memory.get(row.id) or {}
            gentle.follow(self.room_moves, (a.id, row.id), before.memory.get(row.id) or {}, mem,
                          self._canceller(a.id, sorted(gentle.moving_covers(mem))))

    def _canceller(self, aid: str, covers: list[str]) -> Callable[[], None]:
        def cancel() -> None:
            if covers and not self._stopped:
                self._spawn(self.async_run(aid, mover.stopped(covers[0], "A newer gentle move took the curtains")))
        return cancel

    def _failure(self, a: Automation, kind: str, targets: list[str], err: Exception, now: datetime) -> LogLine:
        """A call that failed: logged, remembered in `failed`, and the key line Activity shows."""
        _LOGGER.warning("%s: %s %s failed: %s", a.name, kind, ", ".join(targets), err)
        verb, sub = _VERB.get(kind, (kind.replace("_", " "), ""))
        names = _and([self._name(t) for t in targets]) if targets else a.name
        what = f"Couldn't {verb} {names}" + (f" {sub}" if sub else "")
        for t in targets:
            self.failed[t] = (now, what)
        return LogLine(now, what, str(err) or type(err).__name__, f"{what}: {err}.",
                       (Link("blk", a.name, "asked"), Link("light no", names, "failed")), key=True)

    def _is_on(self, entity_id: str) -> bool:
        return (s := self.hass.states.get(entity_id)) is not None and s.state == "on"

    def _stays_on(self, a: Automation, light: str, left: tuple[str, ...], why: str, now: datetime) -> LogLine:
        names = _and([self.config.automations[o].name if o in self.config.automations else o for o in left])
        verb = "holds" if len(left) == 1 else "hold"
        light_name = self._name(light)
        return LogLine(
            now, f"{light_name} stays on: {names} still {verb} it", why,
            f"{light_name} stayed on: {names} still {verb} it.",
            (Link("blk", a.name, "let go"), Link("light", light_name, "stays on")), key=True,
        )

    async def _call(self, a: Automation, act: Action, pressed: bool) -> None:
        if act.kind == "notify":
            await self.async_notify(act.targets, str(act.params.get("title", "")), str(act.params.get("message", "")))
            return
        for domain, service, data in _services(act):
            context = Context()
            self.own.add(context.id, a.id, by_hand=pressed)
            await self.hass.services.async_call(domain, service, data, blocking=True, context=context)

    # ---- wall switches -------------------------------------------------------------------

    async def async_hear_buttons(self) -> None:
        """In the background (setup never waits for it): MQTT, then every action topic.

        Home Assistant may still be starting; a press is heard from the moment this subscribes."""
        from homeassistant.components import mqtt

        while not self._stopped:
            timed_out = False
            try:
                async with asyncio.timeout(MQTT_WAIT_S):
                    ready = await mqtt.async_wait_for_mqtt_client(self.hass)
            except TimeoutError:
                ready, timed_out = False, True
            if ready:
                break
            if self.buttons_heard is not False:
                _LOGGER.warning("Roomwise: MQTT is not there, wall switches can't be heard until it is")
                self.buttons_heard = False
                self._notify()
            if not timed_out:
                await asyncio.sleep(MQTT_WAIT_S)  # no MQTT set up at all: look again in a minute
        if self._stopped:
            return
        await self.intake.async_start()
        self.buttons_heard = True
        self._hear_topics()
        self._notify()

    def _hear_topics(self) -> None:
        """Listen to every action topic a switched-on automation names (a switch Zigbee2MQTT hasn't
        announced since Home Assistant started is still heard)."""
        if self.buttons_heard and not self._stopped:
            for topic in self._pressed_on:
                if topic not in self.intake.topics:
                    self.intake.watch_soon(topic)

    @callback
    def press(self, topic: str, payload: str, at: datetime) -> None:
        """A wall-switch press, inside the MQTT callback: each automation with a lane on the
        button runs at once, and its first command goes out before this returns."""
        if self._stopped:
            return
        device = self.intake.device_of(topic)
        aids = self._pressed_by.get(device or "", frozenset()) | self._pressed_on.get(topic, frozenset())
        if not aids:
            return
        button, click = zigbee.label_of(payload)
        inp = EngineInput("button", data={"device_id": device, "topic": topic, "button": button, "click": click,
                                          "payload": payload})
        for aid in sorted(aids):
            try:
                self._press_run(aid, inp, at)
            except Exception:  # noqa: BLE001 - one automation failing never costs another its press
                _LOGGER.exception("Roomwise: the press on %s failed in %s", topic, aid)

    def _press_run(self, aid: str, inp: EngineInput, at: datetime) -> None:
        a = self.config.automations.get(aid)
        if a is None or not a.enabled:
            return
        area = self.area_name(a)
        before = self.runtime.runs.get(aid, RunState.empty())
        try:
            eff = engine.handle(a, self.rows_of(a), before, inp,
                                self._ctx(at, resolve(self.config.house, a.overrides), area))
        except Exception as err:  # noqa: BLE001 - one automation must never stop the others
            self._broke(a, err)
            return
        self.runtime.runs[aid] = eff.run
        self._ran_away(aid, eff, at)
        for line in eff.log:
            self.history.add(entry_of(line, a, area))
        for trip in eff.trips:
            self.history.add_trip(aid, trip)
        if eff.commands:
            self._fifo.setdefault(aid, deque()).extend(_Job(cmd, quiet=bool(eff.log)) for cmd in eff.commands)
            if aid not in self._busy:
                self._dispatch(aid)
        self.runtime.last_seen = at
        self.runtime.save_soon()
        self._arm_timer()
        self._notify(soon=True)  # the page is rebuilt later, never inside the press

    @callback
    def _dispatch(self, aid: str) -> None:
        """The automation's next command: read the lights now, send it, and come back here once
        the light has answered. Commands that need nothing sent are passed over at once."""
        queue = self._fifo.get(aid)
        while queue and not self._stopped:
            job = queue.popleft()
            a = self.config.automations.get(aid)
            if a is None or not a.enabled:
                queue.clear()
                return
            now = dt_util.utcnow()
            try:
                sends, lines = self._resolve(a, job.cmd, now)
            except Exception:  # noqa: BLE001 - a bad command is skipped, the queue goes on
                _LOGGER.exception("Roomwise: %s could not carry out %s", a.name, job.cmd.action.kind)
                continue
            self._say(a, lines)
            if not sends:
                continue
            self._busy.add(aid)
            task = self.hass.async_create_task(self._send(a, job, sends, now))  # starts here and now
            if not task.done():
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)
            return

    def _resolve(self, a: Automation, cmd: Command, now: datetime) -> tuple[list[_Send], list[LogLine]]:
        """A wall-switch command as service calls, from the lights as they are now. Never holds;
        an off (or a toggle to off) drops every hold on the light."""
        act = cmd.action
        h = resolve(self.config.house, a.overrides)
        sends: list[_Send] = []
        lines: list[LogLine] = []
        if act.kind == "step":
            for t in act.targets:
                state = self.hass.states.get(t)
                name = self._name(t)
                if state is None or state.state != "on":
                    what = f"{name} is off — a double click needs it on"
                    lines.append(LogLine(now, what, cmd.why, f"{what}.",
                                         (Link("blk", a.name, "asked"), Link("light no", name, "off")), key=False))
                    continue
                steps_, _ = steps.settings_for(t, self.config.lights, act.params, h)
                step, up = steps.LightMemory.get(self.runtime.lights, t)
                pct, up = steps.next_step(_pct(state, step), up, steps_)
                steps.LightMemory.put(self.runtime.lights, t, pct, up)
                sends.append(_Send("light", "turn_on", {"entity_id": [t], "brightness_pct": pct}, f"{name} set to {pct} %"))
            return sends, lines
        if act.kind == "toggle":
            period = periods.period_at(now, self._starts(h), self._sun_for, dt_util.get_default_time_zone())
            flip: list[str] = []
            for t in act.targets:
                state = self.hass.states.get(t)
                if state is not None and state.state == "on":
                    self._drop(t)  # a toggle to off, like any switch off
                    flip.append(t)
                    continue
                if _dimmable(t, state):
                    steps_, start_low = steps.settings_for(t, self.config.lights, act.params, h)
                    pct = steps.turn_on_pct(period, start_low, steps_)
                    if pct is not None:
                        steps.LightMemory.put(self.runtime.lights, t, pct, True)
                        sends.append(_Send("light", "turn_on", {"entity_id": [t], "brightness_pct": pct},
                                           f"{self._name(t)} turned on at {pct} %"))
                        continue
                flip.append(t)
            if flip:
                sends.insert(0, _Send("homeassistant", "toggle", {"entity_id": flip},
                                      f"{_and([self._name(t) for t in flip])} toggled"))
            return sends, lines
        if act.kind in _OFF:
            for t in act.targets:
                self._drop(t)
        if act.kind == "gentle":
            asked, said = self._ask_gentle(a, cmd, now)
            return [], lines + asked + said
        if act.kind == "notify":
            return [_Send("notify", "", {}, "", act)], lines
        what = f"{_and([self._name(t) for t in act.targets])} {_DID.get(act.kind, 'done')}" if act.targets else ""
        sends = [_Send(d, sv, data, what) for d, sv, data in _services(act)]
        return sends, lines

    def _drop(self, light: str) -> None:
        if self.holds.drop_all(light):
            self.runtime.save_soon()
            self._rewatch()

    async def _send(self, a: Automation, job: _Job, sends: list[_Send], now: datetime) -> None:
        """Out to Home Assistant, each call under a fresh by-hand context; the FIFO moves on once
        the light answered (or after `ANSWER_S`, so one stuck light never holds up the rest)."""
        did: list[LogLine] = []
        try:
            for send in sends:
                if send.notify is not None:
                    act = send.notify
                    coro = self.async_notify(act.targets, str(act.params.get("title", "")),
                                             str(act.params.get("message", "")))
                    await _answered(self.hass.async_create_task(coro), a.name, "notify")
                    continue
                context = Context()
                self.own.add(context.id, a.id, by_hand=True)
                call = self.hass.async_create_task(self.hass.services.async_call(
                    send.domain, send.service, send.data, blocking=True, context=context))
                if not await _answered(call, a.name, f"{send.domain}.{send.service}"):
                    continue
                for t in _ids(send.data):
                    self.failed.pop(t, None)
                if send.what:
                    did.append(LogLine(now, send.what, job.cmd.why, f"{send.what}.",
                                       (Link("light", send.what, ""),), key=False))
        except Exception as err:  # noqa: BLE001 - any failure is reported, never raised
            did.append(self._failure(a, job.cmd.action.kind, list(job.cmd.action.targets), err, now))
        finally:
            self._busy.discard(a.id)
            self._say(a, [line for line in did if line.key or not job.quiet])  # failures always
            self._dispatch(a.id)

    def _say(self, a: Automation, lines: list[LogLine]) -> None:
        if not lines:
            return
        area = self.area_name(a)
        for line in lines:
            self.history.add(entry_of(line, a, area))
        self._notify(soon=True)

    # ---- notify --------------------------------------------------------------------------

    async def async_notify(self, targets: tuple[str, ...], title: str, message: str) -> None:
        """`notify.*` entities → `notify.send_message`; `notify.<service>` names → that legacy
        service; `"persistent"` → a persistent notification. An empty title is left out."""
        for target in targets:
            words = {"title": title, "message": message} if title else {"message": message}
            if target == "persistent":
                call = ("persistent_notification", "create", words)
            else:
                name = target.removeprefix("notify.")
                legacy = self.hass.states.get(f"notify.{name}") is None and self.hass.services.has_service("notify", name)
                call = (("notify", name, words) if legacy else
                        ("notify", "send_message", {"entity_id": [f"notify.{name}"], **words}))
            try:
                await self.hass.services.async_call(*call, blocking=True)
            except Exception as err:  # noqa: BLE001 - one target failing must not stop the rest
                _LOGGER.warning("Notify %s failed: %s", target, err)

    # ---- names ---------------------------------------------------------------------------

    def _name(self, entity_id: str) -> str:
        return self._names.get(entity_id, entity_id)

    def area_name(self, a: Automation) -> str:
        if a.area_id is None:
            return HOUSE_AREA
        area = ar.async_get(self.hass).async_get_area(a.area_id)
        return area.name if area is not None else a.area_id


class RecipeBusy(HomeAssistantError):
    """A recipe edit that would drop a power-cycle mid-way: save again when it has finished."""


@dataclass(frozen=True)
class _Job:
    """A wall-switch command waiting its turn; `quiet`: the run said what happened itself."""

    cmd: Command
    quiet: bool = False


@dataclass(frozen=True)
class _Send:
    """One service call a wall-switch command became, and what the log says when it worked."""

    domain: str
    service: str
    data: dict
    what: str
    notify: Action | None = None


async def _answered(call: asyncio.Task, who: str, what: str) -> bool:
    """Wait for a wall-switch call at most `ANSWER_S`; True when it answered (its failure raises).
    One that hasn't answered keeps running, and the presses after it go ahead."""
    done, _ = await asyncio.wait({call}, timeout=ANSWER_S)
    if not done:
        call.add_done_callback(_retrieve)
        _LOGGER.warning("%s: %s has not answered in %s s; the next press goes ahead", who, what, ANSWER_S)
        return False
    call.result()
    return True


def _retrieve(task: asyncio.Task) -> None:
    """A call that answered after the FIFO moved on: its failure is only logged."""
    if not task.cancelled() and (err := task.exception()) is not None:
        _LOGGER.warning("A late wall-switch call failed: %s", err)


def _ids(data: Mapping) -> list[str]:
    ids = data.get("entity_id") or []
    return [ids] if isinstance(ids, str) else list(ids)


def _pct(state: State, step: int | None) -> int:
    """The light's brightness in %, else its remembered step, else full."""
    b = state.attributes.get("brightness")
    if isinstance(b, (int, float)):
        return round(b * 100 / 255)
    return step if step is not None else 100


def _dimmable(entity_id: str, state: State | None) -> bool:
    if not entity_id.startswith("light.") or state is None:
        return False
    modes = state.attributes.get("supported_color_modes") or ()
    return any(m != "onoff" for m in modes)


def _cycling(memory) -> bool:
    """A block's memory saying its plug is off mid power-cycle."""
    return isinstance(memory, Mapping) and bool(memory.get("in_progress"))


def _is_distance(hass: HomeAssistant, e: er.RegistryEntry) -> bool:
    if (e.device_class or e.original_device_class) == "distance":
        return True
    state = hass.states.get(e.entity_id)
    return state is not None and state.attributes.get("device_class") == "distance"


def _walk(rows) -> Iterator[Row]:
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def _named(rows) -> set[str]:
    """Every entity id the rows name anywhere: triggers, conditions, actions, block settings."""
    out: set[str] = set()

    def walk(v: Any) -> None:
        if isinstance(v, str):
            out.add(v)
        elif isinstance(v, Mapping):
            for x in v.values():
                walk(x)
        elif isinstance(v, (list, tuple, set, frozenset)):
            for x in v:
                walk(x)
        elif hasattr(v, "__dataclass_fields__"):
            for f in v.__dataclass_fields__:
                walk(getattr(v, f))
    for r in _walk(rows):
        walk(r.triggers)
        walk(r.condition)
        walk(r.action)
        walk(r.settings)
    return out


def _gentle_rows(rows) -> list[Row]:
    return [r for r in rows if r.kind == "block" and r.block == gentle.GENTLE_MOVE.kind]


def _button_switches(rows) -> set[tuple[str | None, str | None]]:
    """(device id, action topic) of each switch a `button` trigger in the rows listens to. A press is
    routed by either: the topic still works before Zigbee2MQTT has announced the device."""
    return {(t.device_id, t.topic) for r in rows if r.kind == "when"
            for t in r.triggers if t.kind == "button" and (t.device_id or t.topic)}


def _due(run: RunState, now: datetime) -> list[tuple[str, datetime]]:
    """(key, due) of the timers and (not kept) timed actions due by `now`."""
    out = [(k, t) for k, t in run.timers.items() if t <= now]
    return out + [(k, p.due) for k, p in run.pending.items() if not p.kept and p.due <= now]


def _due_keys(run: RunState, now: datetime) -> list[str]:
    """Keys due by `now`, earliest first."""
    return [k for k, _ in sorted(_due(run, now), key=lambda kt: (kt[1], kt[0]))]


def _long_timer_set(before: RunState, after: RunState, now: datetime) -> bool:
    new = {k: t for k, t in after.timers.items() if before.timers.get(k) != t}
    new |= {k: p.due for k, p in after.pending.items() if before.pending.get(k) != p and not p.kept}
    return any(t - now > LONG_TIMER for t in new.values())


def _cycle_changed(before: RunState, after: RunState) -> bool:
    """A block's `in_progress` (a power-cycle with its plug off) turned on or off."""
    return any(bool((before.memory.get(row) or {}).get("in_progress")) != bool(mem.get("in_progress"))
               for row, mem in after.memory.items() if isinstance(mem, Mapping))


def _by_domain(ids) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for eid in ids:
        out.setdefault(eid.split(".", 1)[0], []).append(eid)
    return out


def _services(act: Action) -> list[tuple[str, str, dict]]:
    ids = list(act.targets)
    if act.kind == "light_on":
        data: dict[str, Any] = {"entity_id": ids}
        if isinstance(act.brightness, int):
            data["brightness_pct"] = act.brightness
        return [("light", "turn_on", data)]
    if act.kind == "light_off":
        return [("light", "turn_off", {"entity_id": ids})]
    if act.kind in ("turn_on", "turn_off", "toggle"):
        return [(d, act.kind, {"entity_id": e}) for d, e in _by_domain(ids).items()]
    if act.kind == "select":
        return [("select", "select_option", {"entity_id": ids, "option": act.params.get("option")})]
    if act.kind == "addon_restart":
        return [("hassio", "addon_restart", {"addon": slug}) for slug in ids]
    if act.kind == "service":
        domain, _, service = str(act.params.get("service", "")).partition(".")
        data = dict(act.params.get("data") or {})
        if ids:
            data["entity_id"] = ids
        return [(domain, service, data)]
    if act.kind == gentle.SET_POSITION:
        return mover.services(act)
    _LOGGER.debug("No service for a %s action", act.kind)
    return []
