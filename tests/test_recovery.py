"""Power-cycle recovery: a device stuck after a power glitch is power-cycled through its plug.

Parity with the old `power_cycle_recovery` blueprint: stuck = plug on, power at or below the
protection power, voltage normal, for the confirm delay; off for `off_s`, on again (5 tries,
30 s apart), re-checked after `settle_min`; at most `max_attempts` until power has been normal
for `reset_after_h`. The plug is never left off by a restart. Made-up ids throughout.
"""

from datetime import datetime

import pytest

from homeassistant.exceptions import HomeAssistantError

from custom_components.roomwise.blocks.base import HelperValue, Reading
from custom_components.roomwise.blocks.recovery import Recovery
from custom_components.roomwise.engine import EngineInput
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import import_all, recovery_form
from custom_components.roomwise.model import Automation, Replaced
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

from .blocktest import Feed, T0, configured, cmds, helper, live, log, m, memory, run, s, start, state, timer, timers

PLUG = "switch.boiler_stabilizer_plug"
POWER = "sensor.boiler_stabilizer_power"
VOLTAGE = "sensor.boiler_stabilizer_voltage"
SETTINGS = {
    "device_name": "Boiler", "plug_switch": PLUG, "power_sensor": POWER, "voltage_sensor": VOLTAGE,
    "protection_power": 5, "confirm_min": 5, "min_voltage": 207, "max_voltage": 253,
    "auto_recovery": True, "off_s": 15, "settle_min": 3, "max_attempts": 3, "reset_after_h": 24,
    "notify_targets": ["notify.phone"], "notify_recovered": False,
}
REC = configured(Recovery(), SETTINGS)

NOTIFY_LIMIT_TEXT = ("🛠️ Boiler looks stuck again, but the automatic recovery limit (3) is used up. "
                     "Manual inspection required.")
NOTIFY_STOPPED_TEXT = ("🛠️ Boiler: still stuck after 3 power-cycles. Manual inspection required. "
                       "Automatic recovery is paused until power is normal for the reset period.")
NOTIFY_PLUG_OFF_TEXT = "⚠️ Boiler plug is OFF and could not be turned back on. Check it now."
INTERRUPTED = "Boiler power-cycle interrupted by Home Assistant restart, turning plug back on"

# The house's automation, scrubbed: no `max_attempts` (the blueprint's default, 2, is what runs).
BOILER_INPUTS = {
    "device_name": "Boiler", "plug_switch": "switch.boiler_plug", "power_sensor": "sensor.boiler_plug_power",
    "voltage_sensor": "sensor.boiler_plug_voltage", "protection_power": 1.5, "auto_recovery": True,
    "attempts_counter": "counter.boiler_attempts", "in_progress_entity": "input_boolean.boiler_in_progress",
    "notify_targets": ["notify.phone"], "notify_recovered": False, "confirm_delay": 10, "reset_after": 12,
}


def with_settings(block, **changes):
    return configured(Recovery(), {**block._settings, **changes})


def power(t: datetime, w: float, plug: str | None = "on") -> Feed:
    """The power sensor reads `w` W; the plug reads `plug` from then on (None: leave it)."""
    states = {PLUG: Reading(plug, changed=t)} if plug is not None else {}
    return Feed(t, state(POWER, Reading(str(w), {"unit_of_measurement": "W"}, changed=t), t).inp, states)


def voltage(t: datetime, v: float) -> Feed:
    return state(VOLTAGE, Reading(str(v), {"unit_of_measurement": "V"}, changed=t), t)


def plug(t: datetime, to: str) -> Feed:
    return state(PLUG, Reading(to, changed=t), t)


STUCK = [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5))]


def notices(r) -> list[str]:
    return [c[2]["message"] for c in cmds(r) if c[0] == "notify"]


# --- From the brief -------------------------------------------------------------------

def test_stuck_needs_plug_on_low_power_normal_voltage_for_confirm():
    r = run(REC, [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5))])
    assert cmds(r)[0] == ("turn_off", ("switch.boiler_stabilizer_plug",), None) and memory(r)["attempts"] == 1
    assert cmds(run(REC, [power(T0, 2), voltage(T0, 190), timer("confirm", T0 + m(5))])) == []


def test_detection_only_when_auto_off():
    r = run(with_settings(REC, auto_recovery=False), [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5))])
    assert cmds(r) == [] and log(r)[-1].what == "Boiler looks stuck (2 W, 230 V), auto-recovery is off"


def test_limit_reached_notifies_once():
    stuck_again = [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5)), power(T0 + m(6), 80), power(T0 + m(7), 2), timer("confirm", T0 + m(12))]
    r = run(REC, stuck_again, memory={"attempts": 3, "in_progress": False, "reported": False})
    assert [c for c in cmds(r) if c[0] == "notify"] == [("notify", ("notify.phone",), {"title": "Boiler", "message": NOTIFY_LIMIT_TEXT})]


def test_restart_mid_cycle_turns_plug_back_on():
    r = run(REC, [start(T0)], memory={"attempts": 1, "in_progress": True})
    assert cmds(r)[0] == ("turn_on", ("switch.boiler_stabilizer_plug",), None)


def test_attempts_reset_after_healthy_24_h():
    r = run(REC, [power(T0, 80), timer("healthy", T0 + m(24 * 60))], memory={"attempts": 2})
    assert memory(r)["attempts"] == 0


def test_live():
    assert live(run(REC, [power(T0, 80)], memory={"attempts": 1}))["live"] == "Normal · 1 attempt in the last 24 h"


def test_import_seeds_from_helpers():
    form, seed = recovery_form(BOILER_INPUTS, {"counter.boiler_attempts": "1", "input_boolean.boiler_in_progress": "off"})
    assert seed == {"attempts": 1, "in_progress": False} and form["confirm_min"] == BOILER_INPUTS["confirm_delay"]


# --- Detection ------------------------------------------------------------------------

def test_not_stuck_while_the_plug_is_off_or_power_is_above_protection():
    assert timers(run(REC, [power(T0, 2, plug="off"), voltage(T0, 230)])) == {}
    assert timers(run(REC, [power(T0, 5), voltage(T0, 230)])) == {"confirm": T0 + m(5)}  # at the limit counts
    assert timers(run(REC, [power(T0, 5.5), voltage(T0, 230)])) == {"healthy": T0 + m(24 * 60)}


def test_an_unknown_voltage_is_not_normal_and_no_voltage_sensor_needs_none():
    assert timers(run(REC, [power(T0, 2)])) == {}
    assert timers(run(REC, [power(T0, 2), state(VOLTAGE, Reading("unavailable"), T0)])) == {}
    assert timers(run(REC, [power(T0, 2)], settings={"voltage_sensor": None})) == {"confirm": T0 + m(5)}


def test_protection_power_zero_turns_detection_off():
    assert timers(run(REC, [power(T0, 0), voltage(T0, 230)], settings={"protection_power": 0})) == {}


def test_power_back_before_the_confirm_cancels_it():
    r = run(REC, [power(T0, 2), voltage(T0, 230), power(T0 + m(2), 80), timer("confirm", T0 + m(5))])
    assert cmds(r) == [] and "confirm" not in timers(r) and memory(r)["stuck_since"] is None


def test_more_low_readings_do_not_restart_the_confirm():
    r = run(REC, [power(T0, 2), voltage(T0, 230), power(T0 + m(2), 1)])
    assert timers(r)["confirm"] == T0 + m(5)


# --- The cycle ------------------------------------------------------------------------

def test_a_full_cycle_that_recovers():
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15)), plug(T0 + m(5) + s(16), "on"),
                  power(T0 + m(6), 80)])
    assert [c[0] for c in cmds(r)] == ["turn_off", "turn_on"]
    assert memory(r)["in_progress"] is False and memory(r)["attempts"] == 1
    assert "settle" not in timers(r) and "healthy" in timers(r)
    assert log(r)[0].what == "Boiler stuck (2 W, 230 V); power-cycling, attempt 1 of 3"
    assert log(r)[-1].what == "Boiler recovered after attempt 1 (80 W, 230 V)"
    assert notices(r) == []


def test_in_progress_while_the_plug_is_off_and_until_it_is_on_again():
    r = run(REC, STUCK)
    assert memory(r)["in_progress"] is True and timers(r) == {"off": T0 + m(5) + s(15)}
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15))])
    assert memory(r)["in_progress"] is True and timers(r) == {"retry": T0 + m(5) + s(45)}
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15)), plug(T0 + m(5) + s(16), "on")])
    assert memory(r)["in_progress"] is False and timers(r) == {"settle": T0 + m(8) + s(16)}


def test_recovered_notice_when_asked():
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15)), plug(T0 + m(5) + s(16), "on"), power(T0 + m(6), 80)],
            settings={"notify_recovered": True})
    assert notices(r) == ["✅ Boiler recovered after power-cycle (attempt 1)"]


def test_still_stuck_after_settle_tries_again_at_once():
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15)), plug(T0 + m(5) + s(16), "on"),
                  timer("settle", T0 + m(8) + s(16))])
    assert [c[0] for c in cmds(r)] == ["turn_off", "turn_on", "turn_off"] and memory(r)["attempts"] == 2


def test_the_plug_reported_on_by_the_retry_check_counts_too():
    r = run(REC, [*STUCK, timer("off", T0 + m(5) + s(15)), timer("retry", T0 + m(5) + s(45))])
    assert [c[0] for c in cmds(r)] == ["turn_off", "turn_on"]  # the plug already reads on: no second try
    assert memory(r)["in_progress"] is False and "settle" in timers(r)


def test_the_plug_not_coming_on_is_tried_5_times_then_notified():
    feeds = [*STUCK, plug(T0 + m(5) + s(1), "off"), timer("off", T0 + m(5) + s(15))]
    feeds += [timer("retry", T0 + m(5) + s(15 + 30 * n)) for n in range(1, 6)]
    r = run(REC, feeds)
    assert [c[0] for c in cmds(r)] == ["turn_off"] + ["turn_on"] * 5 + ["notify"]
    assert notices(r) == [NOTIFY_PLUG_OFF_TEXT] and memory(r)["in_progress"] is True
    assert timers(r) == {}


def test_last_attempt_still_stuck_stops_and_says_so_once():
    feeds = [*STUCK, timer("off", T0 + m(5) + s(15)), plug(T0 + m(5) + s(16), "on"),
             timer("settle", T0 + m(8) + s(16))]
    r = run(REC, feeds, memory={"attempts": 2})
    assert memory(r)["attempts"] == 3 and memory(r)["reported"] is True
    assert notices(r) == [NOTIFY_STOPPED_TEXT]
    assert log(r)[-2].what == "Boiler still stuck after 3 attempts (2 W, 230 V), automatic recovery stopped"
    later = run(REC, [power(T0 + m(20), 80), power(T0 + m(21), 2), timer("confirm", T0 + m(26))], memory=memory(r))
    assert notices(later) == [] and cmds(later) == []


def test_healthy_reset_lets_the_limit_be_reported_again():
    r = run(REC, [power(T0, 80), timer("healthy", T0 + m(24 * 60))], memory={"attempts": 3, "reported": True})
    assert memory(r)["reported"] is False
    assert log(r)[-1].what == "Boiler power normal for a full reset period, attempts counter reset"


def test_a_low_reading_restarts_the_healthy_wait():
    r = run(REC, [power(T0, 80), power(T0 + m(60), 1), power(T0 + m(61), 80)], memory={"attempts": 2})
    assert timers(r)["healthy"] == T0 + m(61) + m(24 * 60)


# --- Restarts -------------------------------------------------------------------------

def test_restart_mid_cycle_logs_why_and_retries_until_on():
    r = run(REC, [start(T0)], memory={"attempts": 1, "in_progress": True, "phase": "off"})
    assert log(r)[0].what == INTERRUPTED and timers(r) == {"retry": T0 + s(30)}
    assert memory(r)["attempts"] == 1


def test_off_timer_overdue_at_start_and_then_start_both_turn_on():
    r = run(REC, [timer("off", T0, late=True), start(T0)], memory={"attempts": 1, "in_progress": True, "phase": "off"})
    assert [c[0] for c in cmds(r)] == ["turn_on", "turn_on"] and memory(r)["in_progress"] is True


def test_a_late_confirm_does_not_act_the_start_waits_the_confirm_again():
    feeds = [Feed(T0, timer("confirm", T0, late=True).inp, {PLUG: Reading("on"), POWER: Reading("2"), VOLTAGE: Reading("230")}),
             start(T0)]
    r = run(REC, feeds, memory={"stuck_since": (T0 - m(10)).isoformat()})
    assert cmds(r) == [] and timers(r) == {"confirm": T0 + m(5)}


def test_a_settle_interrupted_by_a_restart_is_not_judged_on_start_readings():
    r = run(REC, [timer("settle", T0, late=True), start(T0)], memory={"attempts": 1, "phase": "settle"})
    assert cmds(r) == [] and memory(r)["phase"] == "watching"


# --- Recipe and import ----------------------------------------------------------------

FORM = {"device_name": "Boiler", "plug_switch": PLUG, "power_sensor": POWER, "voltage_sensor": VOLTAGE,
        "protection_power": 5, "auto_recovery": True, "notify_targets": ["notify.phone"]}


def test_recipe_defaults_and_rows():
    defaults = {f.key: f.default for f in RECIPES["recovery"].fields}
    assert (defaults["max_attempts"], defaults["reset_after_h"]) == (3, 24)
    a = new_from_recipe("recovery", None, FORM, "Boiler recovery")
    when, block = [r for r in rows_of(a, HouseSettings()) if r.kind != "makes"]  # 0.2: and its MAKES row
    assert (when.id, block.id, block.block) == ("recovery.when", "recovery.block", "power_cycle")
    assert block.settings["max_attempts"] == 3 and block.settings["plug_switch"] == PLUG


def test_the_recipe_runs_as_an_automation():
    a = new_from_recipe("recovery", None, {**FORM, "confirm_min": 5}, "Boiler recovery")
    a = Automation(a.id, a.name, enabled=True, rows=rows_of(a, HouseSettings()))
    r = run(a, [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5))])
    assert cmds(r) == [("turn_off", (PLUG,), None)] and memory(r)["recovery.block"]["in_progress"] is True


def test_line_and_tile():
    names = {PLUG: "Boiler plug"}
    assert RECIPES["recovery"].line({**FORM, "max_attempts": 3}, names) == \
        "Boiler looks stuck → power-cycle Boiler plug, at most 3 attempts"
    assert [p.text for p in RECIPES["recovery"].tile()] == ["A device", "looks stuck → power-cycle", "its plug",
                                                            "at most", "3 attempts"]


def test_import_keeps_the_automations_own_values():
    form, _ = recovery_form(BOILER_INPUTS, {})
    assert form["max_attempts"] == 2 and form["reset_after_h"] == 12 and form["off_s"] == 15
    assert form["auto_recovery"] is True and form["protection_power"] == 1.5
    assert form["plug_switch"] == "switch.boiler_plug" and form["notify_targets"] == ["notify.phone"]


def test_import_seeds_only_readable_helper_states():
    _, seed = recovery_form(BOILER_INPUTS, {"counter.boiler_attempts": "unavailable", "input_boolean.boiler_in_progress": "on"})
    assert seed == {"in_progress": True}


def test_import_all_makes_a_switched_off_house_automation_with_its_memory():
    config = {"id": "1000000000401", "alias": "Boiler Recovery", "use_blueprint": {
        "path": "someone/power_cycle_recovery.yaml", "input": BOILER_INPUTS}}
    (imp,) = import_all([config], {"1000000000401": "automation.boiler_recovery"}, lambda _: "utility",
                        lambda t: [], HouseSettings(), {}, {"counter.boiler_attempts": "2"})
    a = imp.automation
    assert (a.name, a.area_id, a.enabled, a.recipe.id) == ("Boiler recovery", None, False, "recovery")
    assert a.replaces == (Replaced("automation", "automation.boiler_recovery", "Boiler Recovery"),)
    assert imp.seed == {"memory": {"recovery.block": {"attempts": 2}}} and imp.ignored_inputs == ()


# --- Switched off mid-cycle -------------------------------------------------------------

def test_stop_mid_cycle_turns_the_plug_back_on():
    res = Recovery().stop(SETTINGS, {"attempts": 1, "in_progress": True, "phase": "off"}, run(REC, [start(T0)]).ctx)
    assert [(c.action.kind, c.action.targets) for c in res.commands] == [("turn_on", (PLUG,))]
    # in progress until the plug is seen on: a failed turn-on is tried again at the next start
    assert res.memory["in_progress"] is True and res.memory["phase"] == "watching" and res.memory["attempts"] == 1
    assert res.log[0].what == "Boiler power-cycle stopped by switching off, turning plug back on" and res.log[0].key


def test_a_start_after_a_stop_finding_the_plug_on_only_clears_in_progress():
    r = run(REC, [plug(T0, "on"), start(T0)], memory={"attempts": 1, "in_progress": True, "phase": "watching"})
    assert cmds(r) == [] and memory(r)["in_progress"] is False


def test_a_start_after_a_stop_finding_the_plug_off_turns_it_on():
    r = run(REC, [plug(T0, "off"), start(T0)], memory={"attempts": 1, "in_progress": True, "phase": "watching"})
    assert cmds(r) == [("turn_on", (PLUG,), None)] and memory(r)["in_progress"] is True


def test_stop_when_not_cycling_does_nothing():
    res = Recovery().stop(SETTINGS, {"attempts": 1, "phase": "settle"}, run(REC, [start(T0)]).ctx)
    assert res.commands == () and res.log == () and res.memory["phase"] == "watching"


# --- In Home Assistant: a power-cycle is saved before the plug is switched --------------

OLD = "automation.old_boiler_recovery"
FAIL_NEXT_TURN_ON = "test_recovery_fail_next_turn_on"
IGNORE_TURN_ONS = "test_recovery_ignore_turn_ons"  # how many turn-ons the plug answers without switching
HELPER = "input_boolean.old_boiler_in_progress"


async def _boiler(hass, hass_storage, freezer, enabled=True, memory=None, old="off", helper="off", plug_state="on"):
    from .conftest import config_storage, mock_services, start as start_roomwise

    a = new_from_recipe("recovery", None, {**FORM, "confirm_min": 5, "in_progress_entity": HELPER}, "Boiler recovery")
    config_storage(hass_storage, Automation(a.id, a.name, enabled=enabled, recipe=a.recipe,
                                            replaces=(Replaced("automation", OLD, "Old Boiler Recovery"),)))
    if memory is not None:
        hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
            "runs": {a.id: {"memory": {"recovery.block": memory}, "timers": {}, "pending": {}}},
            "holds": {}, "lights": {}, "last_seen": None, "clean_stop": True}}
    freezer.move_to(T0)
    mock_services(hass)
    seen: list[tuple[str, bool | None]] = []

    async def switch(call):
        run_ = hass_storage["roomwise.runtime"]["data"]["runs"].get(a.id, {})
        seen.append((call.service, run_.get("memory", {}).get("recovery.block", {}).get("in_progress")))
        if call.service == "turn_on" and FAIL_NEXT_TURN_ON in hass.data:
            del hass.data[FAIL_NEXT_TURN_ON]
            raise HomeAssistantError("plug did not answer")
        if call.service == "turn_on" and hass.data.get(IGNORE_TURN_ONS, 0) > 0:
            hass.data[IGNORE_TURN_ONS] -= 1
            return  # says yes, stays off
        hass.states.async_set(PLUG, "on" if call.service == "turn_on" else "off", context=call.context)

    for service in ("turn_on", "turn_off"):
        hass.services.async_register("switch", service, switch)
    for eid, st in ((PLUG, plug_state), (POWER, "80"), (VOLTAGE, "230"), (OLD, old), (HELPER, helper)):
        hass.states.async_set(eid, st)
    rt = await start_roomwise(hass)
    return rt, seen, a.id


@pytest.fixture
async def boiler(hass, hass_storage, freezer):
    return await _boiler(hass, hass_storage, freezer)


async def _stuck_and_off(hass, freezer):
    """Power low until the confirm: the plug goes off and the `off` window starts."""
    from .conftest import fire_time, set_state

    await set_state(hass, POWER, "1")
    freezer.move_to(T0 + m(5))
    await fire_time(hass)


async def test_power_cycle_start_is_saved_before_the_plug_goes_off(hass, freezer, boiler):
    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    assert seen == [("turn_off", True)]
    await rt.coordinator.async_run(aid, EngineInput("timer", key="recovery.block:off"))
    await hass.async_block_till_done()
    assert seen[-1][0] == "turn_on"
    run_ = rt.coordinator.runtime.runs[aid]
    assert run_.memory["recovery.block"]["in_progress"] is False


async def test_switched_off_in_the_off_window_turns_the_plug_on_and_leaves_nothing_armed(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    await hass.async_block_till_done()
    assert [c for c, _ in seen] == ["turn_off", "turn_on"] and hass.states.get(PLUG).state == "on"
    run_ = rt.coordinator.runtime.runs[aid]
    assert run_.timers == {} and run_.pending == {}
    assert any(e.what == "Boiler power-cycle stopped by switching off, turning plug back on"
               for e in rt.history.entries(T0 - m(60), T0 + m(60), aid))


async def test_a_failed_turn_on_at_switch_off_keeps_in_progress_and_the_next_start_turns_it_on(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable, async_enable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[FAIL_NEXT_TURN_ON] = True
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    await hass.async_block_till_done()
    assert hass.states.get(PLUG).state == "off"
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is True
    failed = [e for e in rt.history.entries(T0 - m(60), T0 + m(60), aid) if e.what.startswith("Couldn't")]
    assert failed and failed[-1].key
    await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    await hass.async_block_till_done()
    assert [c for c, _ in seen] == ["turn_off", "turn_on", "turn_on"] and hass.states.get(PLUG).state == "on"
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False


async def test_switched_on_again_after_a_stop_that_worked_only_clears_in_progress(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable, async_enable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    await hass.async_block_till_done()
    assert [c for c, _ in seen] == ["turn_off", "turn_on"]
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False


async def test_paused_by_the_old_automation_mid_cycle_turns_the_plug_on(hass, freezer, boiler):
    from .conftest import set_state

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    await set_state(hass, OLD, "on")
    await hass.async_block_till_done()
    assert rt.coordinator.config.automations[aid].enabled is False
    assert [c for c, _ in seen] == ["turn_off", "turn_on"] and rt.coordinator.runtime.runs[aid].timers == {}


async def test_enabling_an_imported_automation_mid_cycle_turns_the_plug_on_at_once(hass, hass_storage, freezer):
    from custom_components.roomwise.moving import async_enable

    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False,
                                  memory={"attempts": 1, "in_progress": True})
    hass.states.async_set(PLUG, "off")
    assert seen == []
    await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    await hass.async_block_till_done()
    assert seen[0][0] == "turn_on" and hass.states.get(PLUG).state == "on"
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False


# --- Review fixes: the plug watch, switching on, the old one mid-cycle -------------------

async def _tick(hass, freezer, at):
    from .conftest import fire_time

    freezer.move_to(at)
    await fire_time(hass)


async def test_a_plug_that_never_switches_is_tried_5_times_then_notified(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    for k in range(1, 7):
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 5
    assert calls(hass, "notify", "send_message") == [
        {"entity_id": ["notify.phone"], "title": "Boiler", "message": NOTIFY_PLUG_OFF_TEXT}]
    entries = rt.history.entries(T0 - m(60), T0 + m(60), aid)
    assert any(e.what == "Boiler failed to turn the plug back on" and e.key for e in entries)
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is True
    await _tick(hass, freezer, T0 + m(10))
    assert len(seen) == 6  # no more turn-ons: it only checks now
    assert aid in rt.coordinator._plug_watches


async def test_a_plug_that_switches_on_the_2nd_try_clears_in_progress(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 1
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    await _tick(hass, freezer, T0 + m(5) + s(30))
    assert hass.states.get(PLUG).state == "on"
    await _tick(hass, freezer, T0 + m(5) + s(60))
    assert [c for c, _ in seen] == ["turn_off", "turn_on", "turn_on"] and calls(hass, "notify", "send_message") == []
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False
    await _tick(hass, freezer, T0 + m(10))
    assert len(seen) == 3


async def test_the_plug_watch_ends_when_roomwise_is_unloaded(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    assert await hass.config_entries.async_unload(rt.entry.entry_id)
    await _tick(hass, freezer, T0 + m(8))
    assert [c for c, _ in seen] == ["turn_off", "turn_on"]


async def test_switching_on_does_not_start_other_blocks_from_stale_memory(hass, hass_storage, freezer):
    """A fan's countdown switched off mid-count and on hours later: nothing is turned off."""
    from custom_components.roomwise.model import Action, Row, Trigger

    from .conftest import calls, config_storage, start as start_roomwise

    fan = Automation("fan_after", "Fan after", enabled=False, rows=(
        Row("when", "when", triggers=(Trigger("state", entity="binary_sensor.door", to="on"),)),
        Row("count", "block", block="countdown", settings={"after_s": 600},
            branches={"done": (Row("off", "then", action=Action("turn_off", ("fan.bath",))),)}),
    ))
    config_storage(hass_storage, fan)
    hass_storage["roomwise.runtime"] = {"version": 1, "minor_version": 1, "key": "roomwise.runtime", "data": {
        "runs": {"fan_after": {"memory": {"count": {"ends": (T0 - m(120)).isoformat()}}, "timers": {}, "pending": {}}},
        "holds": {}, "lights": {}, "last_seen": None, "clean_stop": True}}
    freezer.move_to(T0)
    rt = await start_roomwise(hass)
    await rt.coordinator.async_switch_on("fan_after")
    await _tick(hass, freezer, T0 + s(5))
    assert calls(hass, "fan", "turn_off") == [] and rt.coordinator.runtime.runs["fan_after"].timers == {}


async def test_enable_refused_while_the_old_one_is_power_cycling(hass, hass_storage, freezer):
    from homeassistant.exceptions import HomeAssistantError as Refused

    from custom_components.roomwise.moving import OLD_CYCLING, async_enable

    from .conftest import calls

    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False, old="on", helper="on")
    with pytest.raises(Refused, match="The old automation is power-cycling the plug — try again in a minute"):
        await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    assert OLD_CYCLING.startswith("The old automation")
    assert calls(hass, "automation", "turn_off") == [] and rt.coordinator.config.automations[aid].enabled is False
    assert seen == []


async def test_enable_after_the_old_one_stopped_mid_cycle_turns_the_plug_on(hass, hass_storage, freezer):
    from custom_components.roomwise.moving import async_enable

    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False, old="off", helper="on")
    hass.states.async_set(PLUG, "off")
    await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    await hass.async_block_till_done()
    assert seen[0][0] == "turn_on" and hass.states.get(PLUG).state == "on"


def test_plug_back_from_unavailable_still_off_gets_one_more_turn_on():
    mem = {"attempts": 1, "in_progress": True, "phase": "on", "tries": 2}
    r = run(REC, [state(PLUG, Reading("off", changed=T0), T0, old=Reading("unavailable"))], memory=mem)
    assert cmds(r) == [("turn_on", (PLUG,), None)] and memory(r)["tries"] == 2
    off_window = {**mem, "phase": "off"}
    assert cmds(run(REC, [state(PLUG, Reading("off", changed=T0), T0, old=Reading("unknown"))], memory=off_window)) == []
    assert cmds(run(REC, [state(PLUG, Reading("off", changed=T0), T0, old=Reading("on"))], memory=mem)) == []


# --- Re-review fixes: the watch across a restart, the old one mid-cycle ------------------

async def test_a_switched_off_automation_in_progress_at_load_turns_the_plug_on(hass, hass_storage, freezer):
    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False, plug_state="off",
                                  memory={"attempts": 1, "in_progress": True})
    await _tick(hass, freezer, T0 + s(30))
    assert [c for c, _ in seen] == ["turn_on"] and hass.states.get(PLUG).state == "on"
    await _tick(hass, freezer, T0 + s(60))
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False


async def test_at_load_a_plug_that_never_switches_is_notified_after_5(hass, hass_storage, freezer):
    from .conftest import calls

    hass.data[IGNORE_TURN_ONS] = 99
    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False, plug_state="off",
                                  memory={"attempts": 1, "in_progress": True})
    for k in range(1, 8):
        await _tick(hass, freezer, T0 + s(30 * k))
    assert [c for c, _ in seen] == ["turn_on"] * 5
    assert calls(hass, "notify", "send_message") == [
        {"entity_id": ["notify.phone"], "title": "Boiler", "message": NOTIFY_PLUG_OFF_TEXT}]


async def test_the_watch_carries_on_after_a_reload(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls, reload

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    await reload(hass)
    for k in range(1, 8):
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    # the stop's turn-on, then 5 fresh tries from the reload, then the notice
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 6 and len(calls(hass, "notify", "send_message")) == 1


async def test_rolled_back_to_the_old_one_the_watch_still_turns_the_plug_on(hass, freezer, boiler):
    """The old automation on again but not cycling (its helper off) does not know the plug is off."""
    from custom_components.roomwise.moving import async_disable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 1
    await async_disable(hass, rt.coordinator, aid, turn_old_on=True)
    assert hass.states.get(OLD).state == "on"
    await _tick(hass, freezer, T0 + m(5) + s(30))
    assert [c for c, _ in seen] == ["turn_off", "turn_on", "turn_on"] and hass.states.get(PLUG).state == "on"
    await _tick(hass, freezer, T0 + m(5) + s(60))
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False
    assert aid not in rt.coordinator._plug_watches


async def test_rolled_back_with_a_plug_ignoring_turn_ons_notifies_and_keeps_watching(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=True)
    for k in range(1, 41):  # 20 min
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    # 5 turn-ons, the notice at 7.5 min, then one more at 17.5 min
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 6
    assert len(calls(hass, "notify", "send_message")) == 1 and aid in rt.coordinator._plug_watches
    hass.states.async_set(PLUG, "on")  # someone switches it on at the plug
    await _tick(hass, freezer, T0 + m(25) + s(30))
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False
    assert aid not in rt.coordinator._plug_watches


async def test_the_watch_waits_while_the_old_one_is_cycling_then_resumes(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 1
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    hass.states.async_set(OLD, "on")
    hass.states.async_set(HELPER, "on")  # the old one is in its own off window
    for k in range(1, 4):
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen] == ["turn_off", "turn_on"] and aid in rt.coordinator._plug_watches
    hass.states.async_set(HELPER, "off")  # its run ended, the plug still off
    await _tick(hass, freezer, T0 + m(5) + s(120))
    assert [c for c, _ in seen] == ["turn_off", "turn_on", "turn_on"] and hass.states.get(PLUG).state == "on"


async def test_a_cycle_the_old_one_starts_while_being_turned_off_is_taken_over(hass, hass_storage, freezer):
    from custom_components.roomwise.moving import async_enable

    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=False, old="on", helper="off")

    async def old_off_mid_cycle(call):
        # the old one had just switched the plug off when it was turned off
        hass.states.async_set(HELPER, "on")
        hass.states.async_set(PLUG, "off")
        hass.states.async_set(OLD, "off", context=call.context)

    hass.services.async_register("automation", "turn_off", old_off_mid_cycle)
    await async_enable(hass, rt.coordinator, aid, turn_old_off=True)
    await hass.async_block_till_done()
    assert seen and seen[0][0] == "turn_on" and hass.states.get(PLUG).state == "on"


# --- Re-review fixes: a stale old helper, a plug that drops out after the notice ---------

async def test_a_stale_old_helper_does_not_hold_the_watch_back(hass, hass_storage, freezer):
    """The old one failed once and left its helper on for good: once that is older than its
    longest run (here 10 min), the watch turns the plug on and then sends the notice."""
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls

    rt, seen, aid = await _boiler(hass, hass_storage, freezer, enabled=True, old="off", helper="on")
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=True)
    assert hass.states.get(OLD).state == "on"
    for k in range(1, 11):  # to T0 + 10 min: the helper may still be the old one's run
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen] == ["turn_off", "turn_on"] and calls(hass, "notify", "send_message") == []
    for k in range(11, 41):  # to T0 + 25 min
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen][:6] == ["turn_off"] + ["turn_on"] * 5
    assert calls(hass, "notify", "send_message") == [
        {"entity_id": ["notify.phone"], "title": "Boiler", "message": NOTIFY_PLUG_OFF_TEXT}]
    assert aid in rt.coordinator._plug_watches


def test_the_old_cycles_longest_run():
    from custom_components.roomwise.blocks.recovery import old_cycle_longest

    def rec(off_s):
        a = new_from_recipe("recovery", None, {**FORM, "off_s": off_s, "in_progress_entity": HELPER}, "B")
        return Automation(a.id, a.name, recipe=a.recipe)

    assert old_cycle_longest(rec(15)) == m(10)  # 15 + 150 + 120 s is under the 10 min floor
    assert old_cycle_longest(rec(600)) == s(600 + 5 * 30 + 120)


async def test_after_the_notice_a_turn_on_every_10_min_until_it_reads_on(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    from .conftest import calls

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    for k in range(1, 6):  # the notice at T0 + 7.5 min
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert len(seen) == 6 and len(calls(hass, "notify", "send_message")) == 1
    for k in range(6, 46):  # to T0 + 27.5 min
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 7  # at 17.5 and 27.5 min
    assert len(calls(hass, "notify", "send_message")) == 1
    hass.data[IGNORE_TURN_ONS] = 0
    for k in range(46, 67):  # to T0 + 38 min: the 37.5 min one works
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 8 and hass.states.get(PLUG).state == "on"
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False
    assert aid not in rt.coordinator._plug_watches and len(calls(hass, "notify", "send_message")) == 1


async def test_a_watched_plug_back_from_unavailable_still_off_is_turned_on_at_once(hass, freezer, boiler):
    from custom_components.roomwise.moving import async_disable

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    hass.data[IGNORE_TURN_ONS] = 99
    await async_disable(hass, rt.coordinator, aid, turn_old_on=False)
    for k in range(1, 7):  # past the notice
        await _tick(hass, freezer, T0 + m(5) + s(30 * k))
    assert len(seen) == 6
    hass.data[IGNORE_TURN_ONS] = 0
    hass.states.async_set(PLUG, "unavailable")
    await hass.async_block_till_done()
    assert len(seen) == 6
    hass.states.async_set(PLUG, "off")  # back after ~3 min, still off
    await hass.async_block_till_done()
    assert [c for c, _ in seen] == ["turn_off"] + ["turn_on"] * 6 and hass.states.get(PLUG).state == "on"
    await _tick(hass, freezer, T0 + m(9))
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"] is False
    assert aid not in rt.coordinator._plug_watches
    hass.states.async_set(PLUG, "unavailable")
    hass.states.async_set(PLUG, "off")  # the watch is over: nothing listens any more
    await hass.async_block_till_done()
    assert len(seen) == 7


async def test_delete_is_refused_while_the_plug_is_mid_power_cycle(hass, freezer, boiler):
    """Final review I4: deleting it then would end the watch that turns the plug back on."""
    import pytest as _pytest
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.roomwise.moving import MID_CYCLE, async_delete

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    with _pytest.raises(HomeAssistantError, match=MID_CYCLE):
        await async_delete(hass, rt.coordinator, aid)
    assert aid in rt.coordinator.config.automations and rt.coordinator.config.automations[aid].enabled
    assert seen == [("turn_off", True)]   # nothing done to the plug


async def test_a_save_that_drops_the_cycling_row_is_refused_mid_cycle(hass, freezer, boiler):
    """Final re-review N1: the row's memory is what turns the plug back on (and tries again), so
    a save that drops it mid-cycle is refused, as a delete is; the cycle then finishes."""
    from dataclasses import replace as _replace

    import pytest as _pytest
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.roomwise.model import Row as _Row, Trigger as _Trigger, Action as _Action
    from custom_components.roomwise.moving import MID_CYCLE

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    a = rt.coordinator.config.automations[aid]
    rows = (_Row("w", "when", triggers=(_Trigger("state", entity=POWER, to="0"),)),
            _Row("t", "then", action=_Action("turn_on", (PLUG,))))
    with _pytest.raises(HomeAssistantError, match=MID_CYCLE):
        await rt.coordinator.async_put_automation(_replace(a, recipe=None, rows=rows), keep_switch=True)
    assert rt.coordinator.config.automations[aid] == a          # nothing stored
    assert rt.coordinator.runtime.runs[aid].memory["recovery.block"]["in_progress"]
    assert seen == [("turn_off", True)]


async def test_delete_is_refused_mid_cycle_for_a_broken_automation_too(hass, freezer, boiler):
    """Final re-review N5: a broken automation has no rows, but its memory still holds the plug off."""
    import pytest as _pytest
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.roomwise.moving import MID_CYCLE, async_delete

    rt, seen, aid = boiler
    await _stuck_and_off(hass, freezer)
    rt.coordinator.rows_of = lambda a: ()   # as for one that can't be built
    with _pytest.raises(HomeAssistantError, match=MID_CYCLE):
        await async_delete(hass, rt.coordinator, aid)
    assert aid in rt.coordinator.config.automations


# --- 0.2: the recovery sensor (instead of the old in-progress boolean and attempts counter) ----------

LIMIT_REACHED = STUCK  # stuck again with every attempt used: reported, nothing switched


def test_recovery_sensor_states():
    assert helper(run(REC, [power(T0, 80)], memory={"attempts": 0}), "status") == HelperValue("watching", {"attempts": "0 of 3"})
    assert helper(run(REC, [power(T0, 2), voltage(T0, 230), timer("confirm", T0 + m(5))]), "status").state == "cycling"
    assert helper(run(REC, LIMIT_REACHED, memory={"attempts": 3}), "status").state == "gave up"


def test_recovery_sensor_is_made_by_the_recipe():
    a = new_from_recipe("recovery", None, {"device_name": "Boiler", "plug_switch": PLUG, "power_sensor": POWER}, "Boiler")
    made = [r for r in rows_of(a, HouseSettings()) if r.kind == "makes"]
    assert [(r.settings["id"], r.settings["name"], r.settings["options"]) for r in made] == [
        ("sensor.boiler_recovery", "Boiler recovery", ["watching", "cycling", "gave up"])]
