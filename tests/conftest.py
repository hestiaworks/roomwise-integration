"""Shared Home Assistant fixtures and helpers.

pytest-homeassistant-custom-component needs custom integrations enabled. The helpers
below start Roomwise against plain light states whose `light.*` services are recorded
(and set the light's state under the call's context, as a real light would), with the
Echo block from the engine tests registered for the test's length.
"""

from datetime import timedelta

import pytest
from homeassistant.const import EVENT_HOMEASSISTANT_START, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import Context, CoreState, HomeAssistant, ServiceCall
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.roomwise import blocks, runtime_of
from custom_components.roomwise.blocks.base import Command, Result
from custom_components.roomwise.const import DOMAIN
from custom_components.roomwise.engine import EngineInput
from custom_components.roomwise.model import Action, Automation, Row, Trigger, automation_to_dict
from custom_components.roomwise.recipes import (
    FILE_BLOCKS, RECIPES, ensure_block_library, ensure_library, new_from_recipe, use_blocks)

from .blocktest import T0
from .test_engine import Echo

ensure_library()  # the Library's files read once, before any test module is collected
ensure_block_library()

TZ_NAME = "Europe/Kyiv"
DAY = timedelta(days=1)
LIGHTS = {"light.a": "Light A", "light.b": "Light B"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(request, tmp_path):
    """Custom integrations on; the recorder first, for tests marked `recorder`. Home Assistant's
    config folder is the test's own (My recipes are written there), and the recipes in use are
    the Library's again afterwards (a started Roomwise swaps in its My recipes)."""
    if request.node.get_closest_marker("recorder"):
        request.getfixturevalue("recorder_mock")
    request.getfixturevalue("enable_custom_integrations")
    request.getfixturevalue("hass").config.config_dir = str(tmp_path)
    saved, saved_blocks = dict(RECIPES), dict(FILE_BLOCKS)
    yield
    RECIPES.clear()
    RECIPES.update(saved)
    use_blocks(saved_blocks)


@pytest.fixture(autouse=True, scope="session")
def _start_the_dns_resolvers_thread():
    """Let pycares start its thread before any test counts the threads."""
    try:
        import pycares
    except ImportError:
        yield
        return
    channel = pycares.Channel()
    try:
        yield
    finally:
        channel.cancel()


# --- The Echo block, holding its light -----------------------------------------------

class LightEcho(Echo):
    """Task 4's Echo turning `light.a` on (holding it) on trigger and off (letting go) on `late`."""

    def __init__(self):
        super().__init__(light="light.a")

    def step(self, settings, memory, inp, ctx):
        res = super().step(settings, memory, inp, ctx)
        if inp.kind == "timer" and inp.timer == "late":
            off = Command(Action("light_off", ("light.a",)), "Echo", holds=True)
            return Result(res.memory, outcomes=res.outcomes, commands=(off,))
        return res


@pytest.fixture
def echo_block():
    """Registers `LightEcho` as "echo" for one test (the engine tests keep their own Echo)."""
    saved = blocks.REGISTRY.get("echo")
    blocks.register(LightEcho())
    yield
    if saved is not None:
        blocks.register(saved)


def echo_automation(id_="echo_auto", name="Echo", sensor="binary_sensor.a", **settings) -> Automation:
    return Automation(
        id=id_, name=name, enabled=True,
        rows=(
            Row("when", "when", triggers=(Trigger("state", entity=sensor, to="on"),)),
            Row("echo", "block", block="echo", settings=settings),
        ),
    )


# --- Storage ---------------------------------------------------------------------------

def _stored(key: str, data: dict) -> dict:
    return {"version": 1, "minor_version": 1, "key": key, "data": data}


def config_storage(hass_storage, *automations: Automation) -> None:
    hass_storage["roomwise"] = _stored("roomwise", {
        "automations": {a.id: automation_to_dict(a) for a in automations},
    })


def runtime_storage(hass_storage, timers=None, holds=None, automations=None) -> None:
    """Runtime as Roomwise saved it; the config store gets `automations` (default: the Echo)."""
    if "roomwise" not in hass_storage or automations is not None:
        config_storage(hass_storage, *(automations or (echo_automation(),)))
    runs = {aid: {"memory": {}, "timers": {k: t.isoformat() for k, t in ts.items()}, "pending": {}}
            for aid, ts in (timers or {}).items()}
    book = {light: {o: (T0 - timedelta(minutes=5)).isoformat() for o in owners}
            for light, owners in (holds or {}).items()}
    hass_storage["roomwise.runtime"] = _stored("roomwise.runtime", {
        "runs": runs, "holds": book, "lights": {}, "last_seen": None, "clean_stop": True,
    })


# --- Services --------------------------------------------------------------------------

_CALLS = "roomwise_test_calls"


def _record(hass: HomeAssistant, call: ServiceCall) -> None:
    hass.data[_CALLS].append(call)


def mock_services(hass: HomeAssistant) -> None:
    """Record light, fan, automation, notify, persistent-notification, add-on restart and select
    calls; lights, fans and automations follow their calls."""
    if _CALLS in hass.data:
        return
    hass.data[_CALLS] = []

    async def light(call: ServiceCall) -> None:
        _record(hass, call)
        ids = call.data["entity_id"]
        for eid in [ids] if isinstance(ids, str) else ids:
            old = hass.states.get(eid)
            attrs = dict(old.attributes) if old else {}
            hass.states.async_set(eid, "on" if call.service == "turn_on" else "off", attrs, context=call.context)

    async def other(call: ServiceCall) -> None:
        _record(hass, call)

    for service in ("turn_on", "turn_off"):
        hass.services.async_register("light", service, light)
        hass.services.async_register("fan", service, light)  # fans follow their calls as lights do
        hass.services.async_register("automation", service, light)  # old automations follow their calls too
    for domain, service in (("notify", "send_message"), ("notify", "mobile_app_phone"),
                            ("persistent_notification", "create"), ("hassio", "addon_restart"),
                            ("select", "select_option")):
        hass.services.async_register(domain, service, other)


def calls(hass: HomeAssistant, domain: str, service: str) -> list[dict]:
    return [dict(c.data) for c in hass.data.get(_CALLS, ()) if (c.domain, c.service) == (domain, service)]


def last_call_context(hass: HomeAssistant):
    return hass.data[_CALLS][-1].context


# --- Starting and driving --------------------------------------------------------------

async def start(hass: HomeAssistant, *, import_old: bool = True):
    """Roomwise set up against `light.a`/`light.b` (off) in the Europe/Kyiv time zone; returns its
    `Runtime`. `import_old`: the "copy my existing automations" answer (on in most tests)."""
    await hass.config.async_set_time_zone(TZ_NAME)
    hass.config.latitude, hass.config.longitude = 50.00, 31.00  # open country, Europe/Kyiv: sunrise ~07:45, sunset ~15:55 in December
    mock_services(hass)
    for eid, name in LIGHTS.items():
        if hass.states.get(eid) is None:
            hass.states.async_set(eid, "off", {"friendly_name": name})
    entry = MockConfigEntry(domain=DOMAIN, data={"import_old": import_old}, title="Roomwise")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return runtime_of(hass)


async def set_state(hass: HomeAssistant, entity_id: str, state: str, attrs=None, context=None) -> None:
    hass.states.async_set(entity_id, state, attrs, context=context)
    await hass.async_block_till_done()


async def fire_time(hass: HomeAssistant) -> None:
    """Time listeners due by the (frozen) clock run."""
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def turn_off_by_hand(hass: HomeAssistant, entity_id: str) -> None:
    """Someone turns the light off in Home Assistant (a user's context)."""
    old = hass.states.get(entity_id)
    await set_state(hass, entity_id, "off", dict(old.attributes) if old else None, context=Context(user_id="someone"))


async def turn_on_by_hand(hass: HomeAssistant, entity_id: str) -> None:
    """Someone turns it on in Home Assistant (a user's context)."""
    old = hass.states.get(entity_id)
    await set_state(hass, entity_id, "on", dict(old.attributes) if old else None, context=Context(user_id="someone"))


async def reload(hass: HomeAssistant):
    """Roomwise's entry reloaded; returns the new `Runtime`."""
    rt = runtime_of(hass)
    assert await hass.config_entries.async_reload(rt.entry.entry_id)
    await hass.async_block_till_done()
    return runtime_of(hass)


async def ha_starts(hass: HomeAssistant) -> None:
    """Home Assistant finishes starting, as it does after a boot: `starting`, the start event, `running`."""
    hass.set_state(CoreState.starting)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_START)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()


async def restart_integration(hass: HomeAssistant):
    """Roomwise stopped and started again (its stores as it left them); returns the new `Runtime`."""
    return await reload(hass)


async def fire_echo_off(hass: HomeAssistant, automation_id: str) -> None:
    """The automation's Echo `late` timer comes due."""
    await runtime_of(hass).coordinator.async_run(automation_id, EngineInput("timer", key="echo:late"))
    await hass.async_block_till_done()


@pytest.fixture
async def rw(hass, hass_storage, freezer):
    config_storage(hass_storage, echo_automation())
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_two_echoes(hass, hass_storage, freezer):
    config_storage(hass_storage, echo_automation("echo_a", "Echo A", "binary_sensor.a"),
                   echo_automation("echo_b", "Echo B", "binary_sensor.b"))
    freezer.move_to(T0)
    return await start(hass)


@pytest.fixture
async def rw_late_1800(hass, hass_storage, freezer):
    config_storage(hass_storage, echo_automation(late_s=1800))
    freezer.move_to(T0)
    return await start(hass)


ADDON = "abcd1234_zigbee2mqtt"


def ha_start_automation() -> Automation:
    """After Home Assistant starts: wait 5 min, restart the (made-up) Zigbee2MQTT add-on; switched on."""
    a = new_from_recipe("ha_start", None, {"wait_min": 5, "action": {"kind": "addon_restart", "params": {"addon": ADDON}}},
                        "Restart Zigbee2MQTT after power loss")
    return Automation(a.id, a.name, enabled=True, recipe=a.recipe)


@pytest.fixture
async def rw_ha_start(hass, hass_storage, freezer):
    """After Home Assistant starts, set up while Home Assistant boots; its first restart is done
    (5 min after the start) and the calls are forgotten."""
    config_storage(hass_storage, ha_start_automation())
    freezer.move_to(T0)
    hass.set_state(CoreState.not_running)
    rt = await start(hass)
    await ha_starts(hass)
    freezer.tick(301)
    await fire_time(hass)
    assert calls(hass, "hassio", "addon_restart") == [{"addon": ADDON}]
    hass.data[_CALLS].clear()
    return rt
