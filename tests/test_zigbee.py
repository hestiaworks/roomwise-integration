"""Wall-switch presses from Zigbee2MQTT: heard at once, acted on at once, never lost, in order."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from homeassistant.core import CoreState, ServiceCall, ServiceRegistry
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import (
    MockMqttReasonCode,
    async_fire_mqtt_message,
    async_fire_time_changed,
)

from custom_components.roomwise.model import Action, Automation, Row, Trigger
from custom_components.roomwise.zigbee import Click, async_buttons, async_topic_to_device, label_of

from .blocktest import T0, at
from .conftest import _record, calls, config_storage, start

COMPONENT = Path(__file__).parent.parent / "custom_components" / "roomwise"
TOPIC = "zigbee2mqtt/Office Switch/action"
IEEE = "0x00158d0000000001"
OFFICE = "light.office_ceiling_led"
NOON = at("12:00")  # by day: a switch turns a light on as it was


# --- A Zigbee2MQTT switch, as Home Assistant discovers it -----------------------------------

def discover(hass, payload: str, name: str = "Office Switch", ieee: str = IEEE) -> None:
    async_fire_mqtt_message(hass, f"homeassistant/device_automation/{ieee}/action_{payload}/config", json.dumps({
        "automation_type": "trigger", "type": "action", "subtype": payload, "payload": payload,
        "topic": f"zigbee2mqtt/{name}/action",
        "device": {"identifiers": [f"zigbee2mqtt_{ieee}"], "name": name},
    }), retain=True)


def office_device(hass):
    return dr.async_get(hass).async_get_device(identifiers={("mqtt", f"zigbee2mqtt_{IEEE}")})


@pytest.fixture
async def z2m_switch(hass, mqtt_mock):
    for payload in ("single_left", "double_left", "single_right_down"):
        discover(hass, payload)
    await hass.async_block_till_done()
    return office_device(hass)


def switch_automation(device_id: str) -> Automation:
    """Top left: single toggles the office light, double steps it (Task 22 builds these rows from its form)."""
    return Automation(
        id="office_switch", name="Office switch", enabled=True,
        rows=(
            Row("sw.when", "when", triggers=(Trigger("button", device_id=device_id, button="Top left"),)),
            Row("sw.button", "block", block="button", settings={"device_id": device_id, "button": "Top left"},
                branches={"single": (Row("sw.single", "then", action=Action("toggle", (OFFICE,))),),
                          "double": (Row("sw.double", "then", action=Action("step", (OFFICE,))),)}),
        ),
    )


class FakeLights:
    """light.turn_on/turn_off and homeassistant.toggle that answer after `slow` turns of the loop and
    set the light as a real one would (brightness kept from when it was last on)."""

    def __init__(self, hass, slow: int = 0) -> None:
        self.hass, self.slow, self.calls = hass, slow, []
        self.last_pct: dict[str, int] = {OFFICE: 5}
        for domain, service in (("light", "turn_on"), ("light", "turn_off"), ("homeassistant", "toggle")):
            hass.services.async_register(domain, service, self.handle)

    async def handle(self, call: ServiceCall) -> None:
        self.calls.append(call)
        _record(self.hass, call)
        for _ in range(self.slow):
            await asyncio.sleep(0)
        ids = call.data["entity_id"]
        for eid in [ids] if isinstance(ids, str) else ids:
            old = self.hass.states.get(eid)
            attrs = dict(old.attributes) if old else {}
            on = call.service == "turn_on" or (call.service == "toggle" and (old is None or old.state != "on"))
            if on:
                pct = call.data.get("brightness_pct", self.last_pct.get(eid, 100))
                self.last_pct[eid] = pct
                attrs["brightness"] = round(pct * 255 / 100)
            else:
                attrs.pop("brightness", None)
            self.hass.states.async_set(eid, "on" if on else "off", attrs, context=call.context)


async def _start_switch(hass, hass_storage, freezer, device, when=NOON):
    freezer.move_to(when)
    hass.states.async_set(OFFICE, "off", {"friendly_name": "Office Ceiling LED", "supported_color_modes": ["brightness"]})
    config_storage(hass_storage, switch_automation(device.id))
    rw = await start(hass)
    await heard(hass, rw)
    return rw


async def heard(hass, rw) -> None:
    """Until the background MQTT task has subscribed (it never blocks setup)."""
    for _ in range(50):
        if rw.coordinator.buttons_heard:
            return
        await asyncio.sleep(0)
    raise AssertionError("never subscribed")


@pytest.fixture
async def rw_switch(hass, hass_storage, freezer, z2m_switch):
    rw = await _start_switch(hass, hass_storage, freezer, z2m_switch)
    FakeLights(hass)
    return rw


@pytest.fixture
async def rw_switch_not_started(hass, hass_storage, freezer, z2m_switch):
    hass.set_state(CoreState.starting)
    rw = await _start_switch(hass, hass_storage, freezer, z2m_switch)
    FakeLights(hass)
    return rw


@pytest.fixture
async def slow_light_service(hass, rw_switch):
    return FakeLights(hass, slow=20)


class Spy:
    def __init__(self) -> None:
        self.scheduled: list[tuple] = []


@pytest.fixture
def spy_async_call():
    spy = Spy()
    real = ServiceRegistry.async_call

    def call(self, domain, service, service_data=None, *args, **kwargs):
        spy.scheduled.append((domain, service, dict(service_data or {})))
        return real(self, domain, service, service_data, *args, **kwargs)

    with patch.object(ServiceRegistry, "async_call", call):
        yield spy


@pytest.fixture
def no_mqtt():
    """MQTT never becomes available."""
    async def never(_hass):
        await asyncio.Event().wait()

    with patch("homeassistant.components.mqtt.async_wait_for_mqtt_client", never):
        yield


async def await_task_pending(hass, name: str) -> bool:
    await asyncio.sleep(0)
    return any(t.get_name() == name and not t.done() for t in asyncio.all_tasks())


async def broker_subscriptions(hass, client, freezer) -> set[str]:
    """Topics Home Assistant's MQTT client sent the broker, once its subscribe queue has run."""
    for _ in range(400):
        freezer.tick(timedelta(seconds=1)); async_fire_time_changed(hass); await hass.async_block_till_done()
    return {topic for c in client.subscribe.call_args_list for topic, _qos in c.args[0]}


async def press(hass, payload: str, topic: str = TOPIC) -> None:
    async_fire_mqtt_message(hass, topic, payload)
    await hass.async_block_till_done()


# --- Labels and buttons -------------------------------------------------------------------------

def test_labels():
    assert [label_of(p) for p in ("single_left", "double_right", "single_left_down", "hold_right_down", "single")] == [
        ("Top left", "single"), ("Top right", "double"), ("Bottom left", "single"), ("Bottom right", "long"), ("Button", "single")]


def test_more_labels():
    assert label_of("long_left") == ("Top left", "long")
    assert label_of("double") == ("Button", "double")
    assert label_of("single_both") == ("Top both", "single")
    assert label_of("double_right_up") == ("Top right", "double")


async def test_buttons_read_from_device(hass, z2m_switch):
    topic, clicks = await async_buttons(hass, z2m_switch.id)
    assert topic == "zigbee2mqtt/Office Switch/action"
    assert {(c.button, c.click) for c in clicks} == {("Top left", "single"), ("Top left", "double"), ("Bottom right", "single")}
    assert Click("Top left", "single", "single_left", "Top left, single") in clicks


async def test_buttons_of_an_unknown_device(hass, mqtt_mock):
    assert await async_buttons(hass, "nope") == (None, [])


async def test_topic_to_device(hass, z2m_switch):
    assert await async_topic_to_device(hass) == {TOPIC: z2m_switch.id}


async def test_topic_to_device_without_mqtt(hass):
    assert await async_topic_to_device(hass) == {}


# --- Pressing --------------------------------------------------------------------------------------

async def test_press_dispatched_before_callback_returns(hass, mqtt_mock, rw_switch, spy_async_call):
    rw_switch.coordinator.press("zigbee2mqtt/Office Switch/action", "single_left", T0)   # direct, no await
    assert spy_async_call.scheduled == [("homeassistant", "toggle", {"entity_id": ["light.office_ceiling_led"]})]
    await hass.async_block_till_done()
    assert hass.states.get(OFFICE).state == "on"


async def test_mqtt_message_dispatched_before_it_returns(hass, mqtt_mock, rw_switch, spy_async_call):
    async_fire_mqtt_message(hass, TOPIC, "single_left")                           # no await in between
    assert spy_async_call.scheduled == [("homeassistant", "toggle", {"entity_id": [OFFICE]})]


async def test_press_counts_by_hand(hass, mqtt_mock, rw_switch):
    await press(hass, "single_left")
    ctx = hass.states.get(OFFICE).context
    assert rw_switch.coordinator.own.owner(ctx.id) == "office_switch"
    assert rw_switch.coordinator.own.is_by_hand(ctx.id)


async def test_press_before_started(hass, mqtt_mock, rw_switch_not_started):
    assert hass.state is CoreState.starting
    async_fire_mqtt_message(hass, "zigbee2mqtt/Office Switch/action", "single_left"); await hass.async_block_till_done()
    assert len(calls(hass, "homeassistant", "toggle")) == 1


async def test_burst_in_order(hass, mqtt_mock, rw_switch, slow_light_service):
    for p in ("single_left", "double_left", "double_left"):          # light starts off; the toggle turns it on
        async_fire_mqtt_message(hass, "zigbee2mqtt/Office Switch/action", p)
    await hass.async_block_till_done()
    assert [c.service for c in slow_light_service.calls] == ["toggle", "turn_on", "turn_on"]
    assert [c.data.get("brightness_pct") for c in slow_light_service.calls[1:]] == [25, 50]
    assert rw_switch.runtime.lights[OFFICE] == {"step": 50, "up": True}


async def test_burst_waits_for_the_light_not_the_press(hass, mqtt_mock, rw_switch, slow_light_service, spy_async_call):
    """The first press goes out at once; the next waits only for the light to answer the first."""
    async_fire_mqtt_message(hass, TOPIC, "single_left")
    async_fire_mqtt_message(hass, TOPIC, "double_left")
    assert [s[1] for s in spy_async_call.scheduled] == ["toggle"]                 # the double is queued
    await hass.async_block_till_done()
    assert [s[1] for s in spy_async_call.scheduled] == ["toggle", "turn_on"]


async def test_double_click_on_a_light_that_is_off(hass, mqtt_mock, rw_switch):
    await press(hass, "double_left")
    assert calls(hass, "light", "turn_on") == []
    lines = rw_switch.history.entries(NOON - timedelta(days=1), NOON + timedelta(days=1))
    assert lines[-1].what == "Office Ceiling LED is off — a double click needs it on"


async def test_toggle_at_night_starts_low(hass, hass_storage, freezer, mqtt_mock, z2m_switch):
    rw = await _start_switch(hass, hass_storage, freezer, z2m_switch, when=T0)   # 01:00: start low by night
    FakeLights(hass)
    await press(hass, "single_left")
    assert calls(hass, "light", "turn_on") == [{"entity_id": [OFFICE], "brightness_pct": 5}]
    assert rw.runtime.lights[OFFICE] == {"step": 5, "up": True}


async def test_toggle_to_off_drops_every_hold(hass, mqtt_mock, rw_switch):
    hass.states.async_set(OFFICE, "on", {"friendly_name": "Office Ceiling LED", "brightness": 128})
    rw_switch.coordinator.holds.hold(OFFICE, "someone_else", NOON)
    await press(hass, "single_left")
    assert hass.states.get(OFFICE).state == "off"
    assert rw_switch.coordinator.holds.holders(OFFICE) == ()


async def test_other_buttons_and_retained_messages_do_nothing(hass, mqtt_mock, rw_switch):
    await press(hass, "single_right_down")                     # no lane for Bottom right
    async_fire_mqtt_message(hass, TOPIC, "single_left", retain=True)   # an old message the broker kept
    await hass.async_block_till_done()
    await press(hass, "")
    assert calls(hass, "homeassistant", "toggle") == []


async def test_switched_off_automation_ignores_presses(hass, mqtt_mock, rw_switch):
    await rw_switch.coordinator.async_switch_off("office_switch")
    await press(hass, "single_left")
    assert calls(hass, "homeassistant", "toggle") == []


# --- Hearing -------------------------------------------------------------------------------------

async def test_reconnect_still_heard(hass, mqtt_mock, mqtt_client_mock, rw_switch, freezer):
    assert TOPIC in await broker_subscriptions(hass, mqtt_client_mock, freezer)   # subscribed at the broker
    mqtt_client_mock.subscribe.reset_mock()
    mqtt_client_mock.on_disconnect(Mock(), None, None, MockMqttReasonCode())
    mqtt_client_mock.on_connect(Mock(), None, None, MockMqttReasonCode())
    await hass.async_block_till_done()
    assert TOPIC in await broker_subscriptions(hass, mqtt_client_mock, freezer)   # asked the broker again
    async_fire_mqtt_message(hass, "zigbee2mqtt/Office Switch/action", "single_left"); await hass.async_block_till_done()
    assert len(calls(hass, "homeassistant", "toggle")) == 1


async def test_switch_discovered_after_roomwise_started_is_heard(hass, hass_storage, freezer, mqtt_mock):
    """At a real start Home Assistant knows the device (its registry) before MQTT discovery
    re-announces its triggers; Roomwise is up by then and must still hear it."""
    mqtt_entry = hass.config_entries.async_entries("mqtt")[0]
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=mqtt_entry.entry_id, identifiers={("mqtt", f"zigbee2mqtt_{IEEE}")}, name="Office Switch")
    rw = await _start_switch(hass, hass_storage, freezer, device)
    FakeLights(hass)
    for payload in ("single_left", "double_left"):
        discover(hass, payload)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=2)); async_fire_time_changed(hass); await hass.async_block_till_done()
    await press(hass, "single_left")
    assert calls(hass, "homeassistant", "toggle") == [{"entity_id": [OFFICE]}]
    assert office_device(hass).id == device.id and rw.coordinator.buttons_heard


async def test_setup_does_not_wait_for_mqtt(hass, no_mqtt, freezer):
    freezer.move_to(T0)
    rw = await start(hass)                        # returns although MQTT never connects
    assert rw.coordinator is not None and await await_task_pending(hass, "roomwise mqtt")
    assert rw.coordinator.buttons_heard is None                   # still waiting
    freezer.tick(timedelta(seconds=61)); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert rw.coordinator.buttons_heard is False                  # "Wall switches can't be heard" (Task 28)
    assert await await_task_pending(hass, "roomwise mqtt")         # and it keeps trying


async def test_listen_finds_the_pressed_button(hass, mqtt_mock, rw_switch):
    heard_clicks = []
    stop = rw_switch.coordinator.intake.listen(rw_switch.coordinator.intake.device_of(TOPIC), heard_clicks.append)
    await press(hass, "single_right_down")
    stop()
    await press(hass, "single_left")
    assert heard_clicks == [Click("Bottom right", "single", "single_right_down", "Bottom right, single")]


async def test_unload_unsubscribes(hass, mqtt_mock, rw_switch):
    assert await hass.config_entries.async_unload(rw_switch.entry.entry_id)
    await hass.async_block_till_done()
    await press(hass, "single_left")
    assert calls(hass, "homeassistant", "toggle") == []


def test_no_sleep_or_debounce_on_the_press_path():
    src = (COMPONENT / "zigbee.py").read_text() + (COMPONENT / "blocks/button.py").read_text()
    assert "sleep(" not in src and "debounce" not in src.lower()


# --- One automation's trouble never costs another its press ----------------------------------------

def _two_on_one_button(device_id: str) -> tuple[Automation, Automation]:
    desk = Automation(
        id="a_desk", name="Desk switch", enabled=True,
        rows=(
            Row("d.when", "when", triggers=(Trigger("button", device_id=device_id, button="Top left"),)),
            Row("d.button", "block", block="button", settings={"device_id": device_id, "button": "Top left"},
                branches={"single": (Row("d.single", "then", action=Action("toggle", ("light.desk",))),)}),
        ),
    )
    return desk, switch_automation(device_id)


async def test_one_automation_failing_never_costs_another_its_press(hass, hass_storage, freezer, z2m_switch):
    freezer.move_to(NOON)
    hass.states.async_set(OFFICE, "off", {"friendly_name": "Office Ceiling LED", "supported_color_modes": ["brightness"]})
    hass.states.async_set("light.desk", "off", {"friendly_name": "Desk", "supported_color_modes": ["onoff"]})
    config_storage(hass_storage, *_two_on_one_button(z2m_switch.id))
    rw = await start(hass)
    await heard(hass, rw)
    FakeLights(hass)
    c = rw.coordinator
    rows_of, broken = c.rows_of, {"engine": True}

    def failing_rows_of(a):
        if a.id == "a_desk" and broken["engine"]:
            raise RuntimeError("boom")
        return rows_of(a)

    c.rows_of = failing_rows_of
    await press(hass, "single_left")                       # the desk automation (first in order) raises
    assert calls(hass, "homeassistant", "toggle") == [{"entity_id": [OFFICE]}]
    broken["engine"] = False
    await press(hass, "single_left")                       # and its next press works
    assert {"entity_id": ["light.desk"]} in calls(hass, "homeassistant", "toggle")


async def test_a_command_that_fails_to_resolve_does_not_stall_the_queue(hass, mqtt_mock, rw_switch):
    c = rw_switch.coordinator
    resolve_, failed = c._resolve, []

    def failing_once(a, cmd, now):
        if not failed:
            failed.append(cmd)
            raise RuntimeError("boom")
        return resolve_(a, cmd, now)

    c._resolve = failing_once
    await press(hass, "single_left")
    assert failed and calls(hass, "homeassistant", "toggle") == []
    await press(hass, "single_left")
    assert calls(hass, "homeassistant", "toggle") == [{"entity_id": [OFFICE]}]


async def test_a_hung_notify_holds_later_presses_at_most_answer_s(hass, hass_storage, freezer, z2m_switch):
    a = switch_automation(z2m_switch.id)
    note = Row("sw.note", "then", action=Action("notify", ("notify.mobile_app_phone",), params={"title": "T", "message": "M"}))
    rows = (a.rows[0], replace(a.rows[1], branches={**a.rows[1].branches, "long": (note,)}))
    freezer.move_to(NOON)
    hass.states.async_set(OFFICE, "off", {"friendly_name": "Office Ceiling LED", "supported_color_modes": ["brightness"]})
    config_storage(hass_storage, replace(a, rows=rows))
    rw = await start(hass)
    await heard(hass, rw)
    FakeLights(hass)

    release = asyncio.Event()

    async def hang(_call):
        await release.wait()

    async def turns(n=50):
        for _ in range(n):
            await asyncio.sleep(0)

    hass.services.async_register("notify", "mobile_app_phone", hang)
    async_fire_mqtt_message(hass, TOPIC, "hold_left")      # notify, which doesn't answer
    async_fire_mqtt_message(hass, TOPIC, "single_left")    # waits behind it…
    await turns()
    assert calls(hass, "homeassistant", "toggle") == []
    freezer.tick(timedelta(seconds=11)); async_fire_time_changed(hass); await turns()
    assert calls(hass, "homeassistant", "toggle") == [{"entity_id": [OFFICE]}]   # …at most ANSWER_S
    release.set()
    await hass.async_block_till_done()
