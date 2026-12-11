"""The Home Assistant half of a gentle move: its service calls, and hearing cover commands
(ported from gentle_cover 0.5.2's mover tests: an area, "all" and comma-separated targets reach
a curtain; a command to another curtain does not). Made-up ids."""

from homeassistant.core import Context
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er

from custom_components.roomwise.gentle.block import COMMANDED
from custom_components.roomwise.gentle.mover import commanded, member_position, services, watch_commands
from custom_components.roomwise.model import Action

LEFT = "cover.bedroom_curtains_left"
RIGHT = "cover.bedroom_curtains_right"


def test_a_step_is_one_call_for_the_curtains_that_share_it():
    act = Action("set_cover_position", (LEFT, RIGHT), params={"position": 6})
    assert services(act) == [("cover", "set_cover_position", {"entity_id": [LEFT, RIGHT], "position": 6})]
    assert services(Action("light_on", ("light.a",))) == []


async def test_member_position(hass):
    hass.states.async_set(LEFT, "open", {"current_position": 40})
    hass.states.async_set(RIGHT, "open", {})
    assert member_position(hass.states.get(LEFT)) == 40.0
    assert member_position(hass.states.get(RIGHT)) is None
    assert member_position(None) is None


async def _heard(hass, service_data, service="close_cover", domain="cover"):
    got = []
    unsub = watch_commands(hass, lambda targets, svc, ctx: got.append((targets, svc)))
    hass.bus.async_fire("call_service", {"domain": domain, "service": service, "service_data": service_data},
                        context=Context())
    await hass.async_block_till_done()
    unsub()
    return got


async def test_commands_to_the_curtains_are_heard(hass):
    assert await _heard(hass, {"entity_id": LEFT}) == [({LEFT}, "close_cover")]
    assert await _heard(hass, {"entity_id": f"cover.other, {LEFT}"}, "stop_cover") == [({"cover.other", LEFT}, "stop_cover")]
    assert await _heard(hass, {"entity_id": "all"}) == [(None, "close_cover")]
    assert await _heard(hass, {"entity_id": LEFT}, "turn_on", domain="light") == []


async def test_an_area_command_reaches_its_curtains(hass):
    area = ar.async_get(hass).async_create("Bedroom")
    reg = er.async_get(hass)
    for uid, eid in (("l", LEFT), ("r", RIGHT)):
        entry = reg.async_get_or_create("cover", "demo", uid, suggested_object_id=eid.split(".")[1])
        reg.async_update_entity(entry.entity_id, area_id=area.id)
    [(targets, _)] = await _heard(hass, {"area_id": area.id})
    assert {LEFT, RIGHT} <= targets


def test_what_the_block_is_told():
    inp = commanded(LEFT, "stop_cover")
    assert (inp.kind, inp.entity, inp.by_hand, dict(inp.data)) == ("state", LEFT, True, {COMMANDED: "stop_cover"})
