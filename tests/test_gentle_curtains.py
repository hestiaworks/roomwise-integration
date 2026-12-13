"""Gentle curtains: the recipe, the gentle cover entity per room, the "gentle" action in any
automation, and moving over from `gentle_cover` (its entry for the room is disabled in the same
step; enabled again, it pauses Roomwise). Made-up ids and entry ids throughout.

The real curtains are test cover entities; every cover service call is recorded as it was sent
(`calls(hass, "cover", ...)`), so a step to both curtains reads as one call.
"""

from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.components.cover import CoverEntity, CoverEntityFeature
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState, ConfigFlow
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import Context
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    mock_config_flow,
    mock_integration,
    mock_platform,
    setup_test_component_platform,
)

from custom_components.roomwise.blocks.base import Input
from custom_components.roomwise.gentle.block import GENTLE_MOVE, STOP
from custom_components.roomwise.gentle.curve import CLOSE, OPEN, PRESETS
from custom_components.roomwise.importer import gentle_cover_imports
from custom_components.roomwise.model import Action, Automation, Replaced, Row, Trigger
from custom_components.roomwise.moving import async_disable, async_enable
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of
from custom_components.roomwise.house import HouseSettings

from .blocktest import T0, Feed, cmds, local, log, outcomes, run
from .conftest import _CALLS, calls, config_storage, fire_time, reload, start

LEFT = "cover.living_room_curtains_left"
RIGHT = "cover.living_room_curtains_right"
GENTLE = "cover.living_room_curtains_gentle"
GC = "gentle_curtains_living_room"
ENTRY_ID = "01JGENTLE00000000000000001"
WAKE = "wake_up"
OLD = "cover.living_room_sunrise"   # the old module's gentle cover ("<room> <gentle name>")
PARKED = f"{OLD}_gentle_cover"


# --- The house: two curtains in the living room --------------------------------------------

class Curtain(CoverEntity):
    """A real curtain: goes where it is sent at once (or fails when told to)."""

    _attr_should_poll = False
    _attr_supported_features = (CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
                                | CoverEntityFeature.STOP | CoverEntityFeature.SET_POSITION)

    def __init__(self, entity_id: str, name: str, position: int) -> None:
        self.entity_id = entity_id
        self._attr_name = name
        self._attr_unique_id = entity_id
        self._attr_current_cover_position = position
        self.fail = False

    @property
    def is_closed(self) -> bool:
        return self._attr_current_cover_position == 0

    async def async_set_cover_position(self, **kwargs) -> None:
        if self.fail:
            raise HomeAssistantError("the curtain did not answer")
        self._attr_current_cover_position = int(kwargs["position"])
        self.async_write_ha_state()

    async def async_open_cover(self, **kwargs) -> None:
        await self.async_set_cover_position(position=100)

    async def async_close_cover(self, **kwargs) -> None:
        await self.async_set_cover_position(position=0)

    async def async_stop_cover(self, **kwargs) -> None:
        pass


async def _house(hass, position: int = 0) -> dict[str, Curtain]:
    ar.async_get(hass).async_create("Living Room")
    curtains = {LEFT: Curtain(LEFT, "Living Room Curtains Left", position),
                RIGHT: Curtain(RIGHT, "Living Room Curtains Right", position)}
    setup_test_component_platform(hass, "cover", list(curtains.values()))
    assert await async_setup_component(hass, "cover", {"cover": [{"platform": "test"}]})
    await hass.async_block_till_done()
    hass.data.setdefault(_CALLS, [])

    def heard(event) -> None:
        if event.data.get("domain") == "cover":
            hass.data[_CALLS].append(SimpleNamespace(domain="cover", service=event.data["service"],
                                                     data=dict(event.data.get("service_data") or {}),
                                                     context=event.context))

    hass.bus.async_listen(EVENT_CALL_SERVICE, heard)
    return curtains


def gentle_auto(enabled: bool = True, **form) -> Automation:
    a = new_from_recipe("gentle_curtains", "living_room", {
        "covers": [{"entity": LEFT, "variant": "gentle"}, {"entity": RIGHT, "variant": "gentle"}], **form,
    }, "Gentle curtains")
    return replace(a, id=GC, enabled=enabled)


def wake_up() -> Automation:
    """Custom rows: at 07:30 the living room curtains open gently."""
    return Automation(WAKE, "Wake up", area_id="living_room", enabled=True, rows=(
        Row("wake.when", "when", triggers=(Trigger("time", at="07:30"),)),
        Row("wake.open", "then", action=Action("gentle", (LEFT, RIGHT), params={"to": "open"})),
    ))


async def _start(hass, hass_storage, freezer, *automations, at=T0, position=0, import_old=True):
    if automations:
        config_storage(hass_storage, *automations)
    freezer.move_to(at)
    curtains = await _house(hass, position)
    rt = await start(hass, import_old=import_old)
    rt.curtains = curtains
    return rt


def positions(hass) -> list[int]:
    return [c["position"] for c in calls(hass, "cover", "set_cover_position")]


def entries(rt, aid=GC):
    return rt.history.entries(T0 - timedelta(days=1), T0 + timedelta(days=1), aid)


@pytest.fixture
async def rw_gentle(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, gentle_auto())


@pytest.fixture
async def rw_gentle_off(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, gentle_auto(enabled=False))


@pytest.fixture
async def rw_wakeup(hass, hass_storage, freezer):
    return await _start(hass, hass_storage, freezer, gentle_auto(), wake_up(), at=local(2026, 12, 11, 7, 0))


GENTLE_OPTIONS = {
    "open_duration": 25, "close_duration": 10,
    "open_curve": [[0, 0], [0.5, 20], [1, 100]], "close_curve": [[0, 100], [1, 0]],
    "step_interval": 120, "min_step": 4, "normal_enabled": True, "normal_name": "",
    "gentle_enabled": True, "gentle_name": "Sunrise", "scale": "open_is_100",
    "normal_covers": [LEFT, RIGHT], "gentle_covers": [LEFT, RIGHT], "individual": {}, "tilt_gentle": False,
}


class _OldModuleFlow(ConfigFlow):
    VERSION = 1
    MINOR_VERSION = 5


@pytest.fixture
async def gentle_cover_entry(hass):
    """The old module's room, set up and running (a stand-in for gentle_cover itself)."""
    with mock_config_flow("gentle_cover", _OldModuleFlow):
        yield await _old_module_room(hass)


async def _old_module_room(hass):
    async def setup_entry(hass, entry):
        return True

    async def unload_entry(hass, entry):
        return True

    mock_integration(hass, MockModule("gentle_cover", async_setup_entry=setup_entry,
                                      async_unload_entry=unload_entry))
    mock_platform(hass, "gentle_cover.config_flow")
    entry = MockConfigEntry(domain="gentle_cover", entry_id=ENTRY_ID, title="Living Room", version=1,
                            minor_version=5, data={"name": "Living Room", "covers": [LEFT, RIGHT]},
                            options=GENTLE_OPTIONS)
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("cover", "gentle_cover", ENTRY_ID, suggested_object_id="living_room_sunrise",
                                           config_entry=entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def rw_gentle_import(hass, hass_storage, freezer, gentle_cover_entry):
    return await _start(hass, hass_storage, freezer)


def gentle_automation(rt, area_id: str) -> Automation:
    [a] = [a for a in rt.config.automations.values()
           if a.recipe is not None and a.recipe.id == "gentle_curtains" and a.area_id == area_id]
    return a


# --- The brief's tests ------------------------------------------------------------------------

async def test_cover_entity_moves_gently(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": "cover.living_room_curtains_gentle"}, blocking=True)
    await hass.async_block_till_done()   # the first step is sent from a task
    assert calls(hass, "cover", "set_cover_position")[0]["position"] == 6


async def test_cover_unavailable_while_off(hass, rw_gentle_off):
    assert hass.states.get("cover.living_room_curtains_gentle").state == "unavailable"


async def test_import_from_gentle_cover_entry(hass, gentle_cover_entry, rw_gentle_import):
    a = gentle_automation(rw_gentle_import, "living_room")
    assert a.enabled is False and a.replaces == (Replaced("gentle_cover", gentle_cover_entry.entry_id, "Gentle Cover · Living Room"),)
    assert rw_gentle_import.config.gentle_rooms == {"living_room": gentle_cover_entry.entry_id}


async def test_enable_disables_gentle_cover_entry_for_that_room(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    assert hass.config_entries.async_get_entry(gentle_cover_entry.entry_id).disabled_by is ConfigEntryDisabler.USER


async def test_reenabled_gentle_cover_entry_pauses_roomwise(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.config_entries.async_set_disabled_by(gentle_cover_entry.entry_id, None); await hass.async_block_till_done()
    a = rw_gentle_import.config.automations[GC]
    assert not a.enabled and a.paused_reason == "old_on"


async def test_gentle_action_in_any_automation(hass, rw_wakeup, freezer):   # custom rows: time 07:30 → open gently
    freezer.move_to(local(2026, 12, 11, 7, 30)); await fire_time(hass)
    assert calls(hass, "cover", "set_cover_position")[0] == {"entity_id": ["cover.living_room_curtains_left", "cover.living_room_curtains_right"], "position": 6}


# --- The recipe -------------------------------------------------------------------------------

def test_recipe_rows_and_line_as_drawn():
    a = gentle_auto()
    when, move = rows_of(a, HouseSettings())
    assert (when.id, when.kind, [t.kind for t in when.triggers]) == ("gentle.when", "when", ["cover_asked"])
    assert (move.id, move.kind, move.block) == ("gentle.move", "block", "gentle_move")
    assert move.settings["covers"] == [{"entity": LEFT, "variant": "gentle"}, {"entity": RIGHT, "variant": "gentle"}]
    assert (move.settings["open_min"], move.settings["open_curve"], move.settings["close_min"],
            move.settings["close_curve"], move.settings["every_s"], move.settings["min_step"]) == (20, "slow_start", 10, "even", 150, 5)
    assert RECIPES["gentle_curtains"].line(a.recipe.form, {}) == "Opens over *20 min*, slow start · closes over *10 min*"


def test_line_names_a_close_curve_that_is_not_even_and_an_own_curve():
    form = {**gentle_auto().recipe.form, "open_curve": [[0, 0], [1, 100]], "close_curve": "slow_start", "close_min": 8}
    assert RECIPES["gentle_curtains"].line(form, {}) == "Opens over *20 min*, own curve · closes over *8 min*, slow start"


def test_tile_and_describe_as_drawn():
    r = RECIPES["gentle_curtains"]
    assert [(p.text, p.cls) for p in r.tile()] == [
        ("curtains", "chip ph"), ("open over", "w"), ("20 min", "chip num"),
        ("in short moves, slow at first · close over", "w"), ("10 min", "chip num")]
    form = {**gentle_auto().recipe.form, "covers": [{"entity": LEFT, "variant": "gentle"}]}
    assert [p.text for p in r.describe(form, {LEFT: "Living Room Curtains"})] == [
        "Living Room Curtains", "open over", "20 min", "in short moves, slow at first · close over", "10 min", "evenly"]
    form = {**form, "open_min": 30, "open_curve": "even", "close_curve": "slow_start"}
    assert [p.text for p in r.describe(form, {})][2:] == [
        "30 min", "in short moves, evenly · close over", "10 min", "slow at first"]


def test_open_and_close_branches_as_drawn():
    from custom_components.roomwise import blocks as registry
    from custom_components.roomwise.model import Known, validate_rows
    rows = rows_of(gentle_auto(), HouseSettings())
    move = rows[1]
    assert {k: [(x.id, x.kind, x.action) for x in v] for k, v in move.branches.items()} == {
        "open": [("gentle.open", "then", None)], "close": [("gentle.close", "then", None)]}
    known = Known(frozenset({LEFT, RIGHT}), {k: b.outcomes for k, b in registry.REGISTRY.items()})
    assert validate_rows(rows, known) == []


def test_a_move_runs_its_direction_branch():
    from .test_gentle_block import gentle_asked
    a = gentle_auto()
    a = replace(a, recipe=None, rows=rows_of(a, HouseSettings()))
    r = run(a, [gentle_asked("close", T0, from_pos=100)])
    assert outcomes(r) == ["close"]


# --- The block's new asks: through the cover_asked lane, and stopping ----------------------

def _asked(data, t=T0, states=None):
    return Feed(t, Input("trigger", data=data), states or {})


def test_block_matches_cover_asked_only_for_an_ask():
    t = Trigger("cover_asked")
    assert GENTLE_MOVE.matches({}, {}, t, Input("state", data={"to": "open"}), None)
    assert GENTLE_MOVE.matches({}, {}, t, Input("state", data={STOP: "Asked to stop"}), None)
    assert not GENTLE_MOVE.matches({}, {}, t, Input("state", data={"commanded": "stop_cover"}), None)
    assert not GENTLE_MOVE.matches({}, {}, Trigger("state", entity=LEFT), Input("state", data={"to": "open"}), None)


def test_asked_to_stop_ends_the_move_and_sends_nothing():
    from .test_gentle_block import GM, gentle_asked
    r = run(GM, [gentle_asked("open", T0, from_pos=0), _asked({STOP: "Asked to stop"}, T0 + timedelta(minutes=3))])
    assert outcomes(r) == ["open", "stepped_aside"]
    assert [c[2]["position"] for c in cmds(r)] == [6]                                   # only the first step went out
    assert log(r)[-1].sentence == "Gentle move stopped: asked to stop."


def test_asked_to_stop_while_still_does_nothing():
    from .test_gentle_block import GM
    r = run(GM, [_asked({STOP: "Asked to stop"})])
    assert outcomes(r) == [] and cmds(r) == [] and log(r) == []


def test_a_stop_for_one_of_its_curtains_ends_the_move():
    from .test_gentle_block import GM, gentle_asked
    r = run(GM, [gentle_asked("open", T0, from_pos=0),
                 Feed(T0 + timedelta(minutes=1), Input("state", entity=LEFT, data={STOP: "A step failed"}))])
    assert outcomes(r) == ["open", "stepped_aside"]
    assert log(r)[-1].sentence == "Gentle move stopped: a step failed."


# --- The cover entity ---------------------------------------------------------------------------

async def test_cover_entity_named_by_room_with_its_unique_id(hass, rw_gentle):
    state = hass.states.get(GENTLE)
    assert state.name == "Living Room Curtains · gentle"
    assert er.async_get(hass).async_get(GENTLE).unique_id == f"roomwise_gentle_{GC}"
    assert state.state == "closed" and state.attributes["current_position"] == 0


async def test_cover_entity_shows_opening_while_moving_and_goes_on_by_the_curve(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    state = hass.states.get(GENTLE)
    assert state.state == "opening" and state.attributes["current_position"] == 6
    freezer.tick(timedelta(seconds=450))
    await fire_time(hass)
    assert positions(hass) == [6, 14]
    assert calls(hass, "cover", "set_cover_position")[1]["entity_id"] == [LEFT, RIGHT]


async def test_cover_entity_close_and_set_position(hass, hass_storage, freezer):
    await _start(hass, hass_storage, freezer, gentle_auto(), position=100)
    await hass.services.async_call("cover", "close_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()   # the first step is sent from a task; CI can be slower than the call
    assert positions(hass)[0] < 100 and hass.states.get(GENTLE).state == "closing"
    await hass.services.async_call("cover", "set_cover_position", {"entity_id": GENTLE, "position": 100}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE).state == "opening"   # a new ask replaces the move: back up to 100


async def test_cover_entity_stop_ends_the_move(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.services.async_call("cover", "stop_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE).state == "open"
    freezer.tick(timedelta(minutes=30))
    await fire_time(hass)
    assert positions(hass) == [6]                                    # nothing after the stop
    assert calls(hass, "cover", "stop_cover") == [{"entity_id": GENTLE}]   # the real curtains get no stop


async def test_tilt_is_go_there_gently_only_when_allowed(hass, hass_storage, freezer):
    rt = await _start(hass, hass_storage, freezer, gentle_auto(tilt_gentle=True))
    features = hass.states.get(GENTLE).attributes["supported_features"]
    assert features & CoverEntityFeature.SET_TILT_POSITION
    await hass.services.async_call("cover", "set_cover_tilt_position", {"entity_id": GENTLE, "tilt_position": 100},
                                   blocking=True)
    await hass.async_block_till_done()   # the first step is sent from a task
    assert positions(hass) == [6]
    a = replace(rt.config.automations[GC], recipe=replace(rt.config.automations[GC].recipe,
                                                          form={**rt.config.automations[GC].recipe.form, "tilt_gentle": False}))
    await rt.coordinator.async_put_automation(a)
    await hass.async_block_till_done()
    assert not hass.states.get(GENTLE).attributes["supported_features"] & CoverEntityFeature.SET_TILT_POSITION


async def test_cover_entity_unavailable_once_switched_off_and_back(hass, rw_gentle):
    await async_disable(hass, rw_gentle.coordinator, GC, turn_old_on=False)
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE).state == "unavailable"
    await async_enable(hass, rw_gentle.coordinator, GC, turn_old_off=False)
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE).state == "closed"


async def test_a_new_gentle_curtains_automation_gets_its_cover(hass, rw_gentle):
    b = replace(gentle_auto(), id="gentle_curtains_bedroom", area_id="bedroom")
    ar.async_get(hass).async_create("Bedroom")
    await rw_gentle.coordinator.async_put_automation(b)
    await hass.async_block_till_done()
    assert hass.states.get("cover.bedroom_curtains_gentle") is not None


async def test_cover_survives_a_reload(hass, rw_gentle):
    await reload(hass)
    assert hass.states.get(GENTLE).state == "closed"


# --- Someone else, the curtains' own reports, a failed step ------------------------------------

async def test_someone_elses_command_stops_the_move(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.services.async_call("cover", "stop_cover", {"entity_id": LEFT}, blocking=True,
                                   context=Context())
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE).state != "opening"
    freezer.tick(timedelta(minutes=30))
    await fire_time(hass)
    assert positions(hass) == [6]
    assert any(e.what == "Gentle move stopped" for e in entries(rw_gentle))


async def test_its_own_steps_do_not_stop_it(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    for _ in range(8):
        freezer.tick(timedelta(seconds=150))
        await fire_time(hass)
    assert positions(hass) == [6, 14, 25, 39, 56, 77, 100]


async def test_a_curtain_settling_off_its_path_stops_the_move(hass, rw_gentle, freezer):
    """A report of a new position only (the state stays "open") still reaches the move."""
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    freezer.tick(timedelta(seconds=60))
    curtain = rw_gentle.curtains[LEFT]
    curtain._attr_current_cover_position = 40   # pushed by hand; it reports late, still "open"
    curtain.async_write_ha_state()
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=390))
    await fire_time(hass)
    assert positions(hass) == [6]
    assert any("settled at 40 %" in e.why for e in entries(rw_gentle))


async def test_a_failed_step_stops_the_move(hass, rw_gentle, freezer):
    rw_gentle.curtains[LEFT].fail = True
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    whats = [e.what for e in entries(rw_gentle)]
    assert any(w.startswith("Couldn't move") for w in whats) and "Gentle move stopped" in whats
    freezer.tick(timedelta(minutes=30))
    await fire_time(hass)
    assert positions(hass) == [6]
    assert hass.states.get(GENTLE).state != "opening"


async def test_gentle_action_with_no_gentle_curtains_on_is_a_failure(hass, hass_storage, freezer):
    rt = await _start(hass, hass_storage, freezer, gentle_auto(enabled=False), wake_up(),
                      at=local(2026, 12, 11, 7, 0))
    freezer.move_to(local(2026, 12, 11, 7, 30))
    await fire_time(hass)
    assert positions(hass) == []
    lines = rt.history.entries(T0 - timedelta(days=1), T0 + timedelta(days=1), WAKE)
    assert any(e.what.startswith("Couldn't move") and e.key for e in lines)


async def test_a_newer_move_elsewhere_stops_the_older(hass, rw_wakeup, freezer):
    """A second Gentle curtains automation on the same curtains takes over (RoomMoves)."""
    other = replace(gentle_auto(), id="gentle_curtains_2")
    await rw_wakeup.coordinator.async_put_automation(other)
    await rw_wakeup.coordinator.async_ask(GC, {"to": "open"})
    await hass.async_block_till_done()
    await rw_wakeup.coordinator.async_ask("gentle_curtains_2", {"to": 50})
    await hass.async_block_till_done()
    assert rw_wakeup.runtime.runs[GC].memory["gentle.move"] == {}
    assert rw_wakeup.runtime.runs["gentle_curtains_2"].memory["gentle.move"]["target"] == 50


# --- Importing from gentle_cover -----------------------------------------------------------------

async def test_import_carries_curves_durations_and_curtains(hass, rw_gentle_import):
    form = gentle_automation(rw_gentle_import, "living_room").recipe.form
    assert form["covers"] == [{"entity": LEFT, "variant": "gentle"}, {"entity": RIGHT, "variant": "gentle"}]
    assert (form["open_min"], form["open_curve"], form["close_min"], form["close_curve"]) == (
        25, [[0, 0], [0.5, 20], [1, 100]], 10, "even")
    assert (form["every_s"], form["min_step"], form["tilt_gentle"], form["scale"]) == (120, 4, False, "open_is_100")


async def test_rooms_are_read_but_not_copied_when_the_owner_said_no(hass, hass_storage, freezer, gentle_cover_entry):
    """Owner's decision: without "copy my existing automations" no Gentle curtains automation is
    made, but the room list (which the page needs) is read all the same."""
    rt = await _start(hass, hass_storage, freezer, import_old=False)
    assert rt.config.automations == {} and rt.config.gentle_rooms == {"living_room": ENTRY_ID}
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None


async def test_import_once_but_rooms_reread_at_every_start(hass, rw_gentle_import, gentle_cover_entry):
    rt = await reload(hass)
    assert [a.id for a in rt.config.automations.values()] == [GC]
    assert rt.config.gentle_rooms == {"living_room": ENTRY_ID}


async def test_import_leaves_the_old_entry_as_it_is(hass, rw_gentle_import, gentle_cover_entry):
    entry = hass.config_entries.async_get_entry(ENTRY_ID)
    assert entry.disabled_by is None and entry.state is ConfigEntryState.LOADED
    assert dict(entry.options) == GENTLE_OPTIONS


def test_import_parity_with_gentle_cover_defaults():
    base = {"entry_id": "e1", "title": "Den", "data": {"covers": ["cover.a", "cover.b"]}}
    [imp] = gentle_cover_imports([{**base, "options": {}}], lambda title, covers: None)
    form = imp.automation.recipe.form
    assert form["tilt_gentle"] is False                                   # gentle_cover's default
    assert [c["entity"] for c in form["covers"]] == ["cover.a", "cover.b"]   # no choice: all of them
    [imp] = gentle_cover_imports([{**base, "options": {"gentle_covers": []}}], lambda title, covers: None)
    assert imp.automation.recipe.form["covers"] == []                        # an explicit none is kept
    assert gentle_cover_imports([{**base, "options": {"gentle_enabled": False}}], lambda t, c: None) == []


def test_import_pure_presets_by_name_and_room_from_covers():
    entries = [{"entry_id": "e1", "title": "Den", "data": {"covers": ["cover.a"]},
                "options": {"open_curve": PRESETS[OPEN]["hold_then_open"], "close_curve": PRESETS[CLOSE]["slow_start"],
                            "gentle_covers": ["cover.a"]}}]
    [imp] = gentle_cover_imports(entries, lambda title, covers: "den_area")
    a = imp.automation
    assert (a.area_id, a.enabled, a.name, imp.ha_id) == ("den_area", False, "Gentle curtains", "e1")
    assert a.recipe.form["open_curve"] == "hold_then_open" and a.recipe.form["close_curve"] == "slow_start"
    assert a.replaces == (Replaced("gentle_cover", "e1", "Gentle Cover · Den"),)


# --- Moving over ------------------------------------------------------------------------------------

async def test_enable_unloads_the_old_module_room(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    assert hass.config_entries.async_get_entry(ENTRY_ID).state is ConfigEntryState.NOT_LOADED
    assert rw_gentle_import.config.automations[GC].enabled


async def test_enable_refused_while_entry_on_unless_turned_off(hass, rw_gentle_import, gentle_cover_entry):
    from custom_components.roomwise.moving import OldStillOn
    with pytest.raises(OldStillOn):
        await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=False)
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None


async def test_disable_can_enable_the_entry_again_without_a_pause(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await async_disable(hass, rw_gentle_import.coordinator, GC, turn_old_on=True)
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None
    a = rw_gentle_import.config.automations[GC]
    assert not a.enabled and a.paused_reason is None


async def test_entry_enabled_while_roomwise_off_changes_nothing(hass, rw_gentle_import, gentle_cover_entry):
    await hass.config_entries.async_set_disabled_by(ENTRY_ID, ConfigEntryDisabler.USER)
    await hass.config_entries.async_set_disabled_by(ENTRY_ID, None)
    await hass.async_block_till_done()
    assert rw_gentle_import.config.automations[GC].paused_reason is None


async def test_entry_found_enabled_at_start_pauses(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await rw_gentle_import.coordinator.async_stop()
    hass.config_entries.async_get_entry(ENTRY_ID).disabled_by = None   # turned on while Roomwise was away
    rt = await reload(hass)
    assert rt.config.automations[GC].paused_reason == "old_on"


async def test_reenabled_entry_stops_a_move_in_flight(hass, rw_gentle_import, gentle_cover_entry, freezer):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    await hass.services.async_call("cover", "open_cover", {"entity_id": OLD}, blocking=True)   # it has the old id now
    await hass.config_entries.async_set_disabled_by(ENTRY_ID, None)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=30))
    await fire_time(hass)
    assert len(positions(hass)) == 1                                 # the first step only


async def test_several_replaced_a_failure_turns_the_first_back_on(hass, rw_gentle_import, gentle_cover_entry):
    """An old automation that won't go off: the entry already disabled is enabled again."""
    rt = rw_gentle_import
    hass.states.async_set("automation.old_curtains", "on", {"friendly_name": "Old curtains"})

    async def ignore(call):
        pass                                                         # says yes, stays on

    hass.services.async_register("automation", "turn_off", ignore)
    a = rt.config.automations[GC]
    await rt.coordinator.async_put_automation(
        replace(a, replaces=(*a.replaces, Replaced("automation", "automation.old_curtains", "Old curtains"))))
    with pytest.raises(HomeAssistantError, match="Old curtains"):
        await async_enable(hass, rt.coordinator, GC, turn_old_off=True)
    assert not rt.config.automations[GC].enabled
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None


async def test_an_old_one_on_again_right_before_the_switch_on_refuses(hass, rw_gentle_import, gentle_cover_entry):
    rt = rw_gentle_import
    hass.states.async_set("automation.old_curtains", "on", {"friendly_name": "Old curtains"})

    async def off_then_on_again(call):
        hass.states.async_set("automation.old_curtains", "off")
        await hass.config_entries.async_set_disabled_by(ENTRY_ID, None)   # someone turns the room back on

    hass.services.async_register("automation", "turn_off", off_then_on_again)
    a = rt.config.automations[GC]
    await rt.coordinator.async_put_automation(
        replace(a, replaces=(*a.replaces, Replaced("automation", "automation.old_curtains", "Old curtains"))))
    with pytest.raises(HomeAssistantError):
        await async_enable(hass, rt.coordinator, GC, turn_old_off=True)
    assert not rt.config.automations[GC].enabled


async def test_disable_with_an_unknown_kind_is_refused_before_switching_off(hass, rw_gentle):
    a = rw_gentle.config.automations[GC]
    await rw_gentle.coordinator.async_put_automation(replace(a, replaces=(Replaced("something_else", "x", "X"),)))
    with pytest.raises(HomeAssistantError):
        await async_disable(hass, rw_gentle.coordinator, GC, turn_old_on=True)
    assert rw_gentle.config.automations[GC].enabled


async def test_disable_tries_every_old_one_before_raising(hass, rw_gentle_import, gentle_cover_entry):
    rt = rw_gentle_import
    hass.states.async_set("automation.old_curtains", "off", {"friendly_name": "Old curtains"})

    async def fail(call):
        raise HomeAssistantError("automation service failed")

    hass.services.async_register("automation", "turn_on", fail)
    a = rt.config.automations[GC]
    await rt.coordinator.async_put_automation(
        replace(a, replaces=(Replaced("automation", "automation.old_curtains", "Old curtains"), *a.replaces)))
    await async_enable(hass, rt.coordinator, GC, turn_old_off=True)
    with pytest.raises(HomeAssistantError):
        await async_disable(hass, rt.coordinator, GC, turn_old_on=True)
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None   # tried after the failure
    assert not rt.config.automations[GC].enabled


# --- The gentle cover keeps the old module's entity id ------------------------------------------

def _ids(hass):
    reg = er.async_get(hass)
    return (reg.async_get_entity_id("cover", "roomwise", f"roomwise_gentle_{GC}"),
            reg.async_get_entity_id("cover", "gentle_cover", ENTRY_ID))


async def test_switch_over_takes_the_old_entity_id(hass, rw_gentle_import, gentle_cover_entry):
    assert _ids(hass) == (GENTLE, OLD)
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (OLD, PARKED)
    assert hass.states.get(OLD).attributes["automation_id"] == GC
    assert rw_gentle_import.config.taken_ids == {GC: {"cover": {"own": GENTLE, "old": OLD}}}
    await hass.services.async_call("cover", "open_cover", {"entity_id": OLD}, blocking=True)
    await hass.async_block_till_done()   # the first step is sent from a task
    assert len(positions(hass)) == 1                                  # the old id moves gently, via Roomwise


async def test_takeover_survives_a_reload(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    rt = await reload(hass)
    assert _ids(hass) == (OLD, PARKED) and rt.config.taken_ids == {GC: {"cover": {"own": GENTLE, "old": OLD}}}
    assert hass.states.get(OLD).state == "closed"


async def test_switch_off_turning_the_room_on_gives_the_ids_back(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await async_disable(hass, rw_gentle_import.coordinator, GC, turn_old_on=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (GENTLE, OLD) and rw_gentle_import.config.taken_ids == {}


async def test_switch_off_leaving_the_room_off_keeps_the_ids(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await async_disable(hass, rw_gentle_import.coordinator, GC, turn_old_on=False)
    await hass.async_block_till_done()
    assert _ids(hass) == (OLD, PARKED)
    await hass.config_entries.async_set_disabled_by(ENTRY_ID, None)   # then the room is turned on by hand
    await hass.async_block_till_done()
    assert _ids(hass) == (GENTLE, OLD)


async def test_pause_gives_the_ids_back(hass, rw_gentle_import, gentle_cover_entry):
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.config_entries.async_set_disabled_by(ENTRY_ID, None)
    await hass.async_block_till_done()
    assert rw_gentle_import.config.automations[GC].paused_reason == "old_on"
    assert _ids(hass) == (GENTLE, OLD) and rw_gentle_import.config.taken_ids == {}


async def test_rollback_gives_the_ids_back(hass, rw_gentle_import, gentle_cover_entry):
    rt = rw_gentle_import
    hass.states.async_set("automation.old_curtains", "on", {"friendly_name": "Old curtains"})

    async def ignore(call):
        pass

    hass.services.async_register("automation", "turn_off", ignore)
    a = rt.config.automations[GC]
    await rt.coordinator.async_put_automation(
        replace(a, replaces=(*a.replaces, Replaced("automation", "automation.old_curtains", "Old curtains"))))
    with pytest.raises(HomeAssistantError):
        await async_enable(hass, rt.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (GENTLE, OLD) and rt.config.taken_ids == {}
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None


async def test_a_new_automation_keeps_its_own_id(hass, rw_gentle):
    await async_disable(hass, rw_gentle.coordinator, GC, turn_old_on=True)
    await async_enable(hass, rw_gentle.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert hass.states.get(GENTLE) is not None and rw_gentle.config.taken_ids == {}


def _failing_rename(monkeypatch, when):
    """The entity registry refuses the renames `when(current, new)` picks."""
    real = er.EntityRegistry.async_update_entity

    def update(self, entity_id, **kwargs):
        if "new_entity_id" in kwargs and when(entity_id, kwargs["new_entity_id"]):
            raise ValueError("refused")
        return real(self, entity_id, **kwargs)

    monkeypatch.setattr(er.EntityRegistry, "async_update_entity", update)


async def test_takeover_failing_at_the_first_rename_leaves_the_room_on(hass, rw_gentle_import, gentle_cover_entry):
    er.async_get(hass).async_get_or_create("cover", "other", "x", suggested_object_id="living_room_sunrise_gentle_cover")
    with pytest.raises(ValueError):
        await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None
    assert not rw_gentle_import.config.automations[GC].enabled
    assert _ids(hass) == (GENTLE, OLD) and rw_gentle_import.config.taken_ids == {}


async def test_takeover_failing_at_the_second_rename_leaves_the_room_on(hass, rw_gentle_import, gentle_cover_entry,
                                                                       monkeypatch):
    _failing_rename(monkeypatch, lambda current, new: current == GENTLE and new == OLD)
    with pytest.raises(ValueError):
        await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(ENTRY_ID).disabled_by is None
    assert not rw_gentle_import.config.automations[GC].enabled
    assert _ids(hass) == (GENTLE, OLD) and rw_gentle_import.config.taken_ids == {}   # not left parked


async def test_a_stale_record_does_not_block_the_takeover(hass, rw_gentle_import, gentle_cover_entry):
    """Saved before a restart that lost the registry's renames: the takeover finishes them."""
    rw_gentle_import.config.taken_ids[GC] = {"cover": {"own": GENTLE, "old": OLD}}
    await async_enable(hass, rw_gentle_import.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (OLD, PARKED)
    assert rw_gentle_import.config.taken_ids == {GC: {"cover": {"own": GENTLE, "old": OLD}}}


async def test_a_failed_give_back_keeps_the_record_to_try_again(hass, rw_gentle_import, gentle_cover_entry,
                                                               monkeypatch):
    from custom_components.roomwise.moving import _give_back_ids
    rt = rw_gentle_import
    await async_enable(hass, rt.coordinator, GC, turn_old_off=True)
    await hass.async_block_till_done()
    _failing_rename(monkeypatch, lambda current, new: current == PARKED)
    await async_disable(hass, rt.coordinator, GC, turn_old_on=True)
    await hass.async_block_till_done()
    assert _ids(hass) == (GENTLE, PARKED)
    # kept, marked as giving back (a restart finishes it): nothing is lost
    assert rt.config.taken_ids == {GC: {"cover": {"own": GENTLE, "old": OLD, "back": True}}}
    monkeypatch.undo()
    a = rt.config.automations[GC]
    await _give_back_ids(hass, rt.coordinator, a, a.replaces[0])
    assert _ids(hass) == (GENTLE, OLD) and rt.config.taken_ids == {}


# --- Pause all (engine I3, owner's ruling: gentle covers keep obeying requests) -----------------

async def _pause(hass, on: bool = True) -> None:
    from .test_engine_settings import set_engine
    await set_engine(hass, paused=on)


async def test_paused_the_gentle_cover_still_moves_when_asked(hass, rw_gentle, freezer):
    await _pause(hass)
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    assert positions(hass) == [6]
    freezer.tick(timedelta(seconds=450))
    await fire_time(hass)
    assert positions(hass) == [6, 14]                                # its own steps go on while paused


async def test_a_move_in_flight_when_the_pause_begins_finishes_and_stop_works(hass, rw_gentle, freezer):
    await hass.services.async_call("cover", "open_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    await _pause(hass)
    freezer.tick(timedelta(seconds=450))
    await fire_time(hass)
    assert positions(hass) == [6, 14]
    await hass.services.async_call("cover", "stop_cover", {"entity_id": GENTLE}, blocking=True)
    await hass.async_block_till_done()
    for _ in range(4):
        freezer.tick(timedelta(seconds=150))
        await fire_time(hass)
    assert positions(hass) == [6, 14]
