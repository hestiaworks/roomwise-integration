"""The Button block: a press of its button becomes the click's outcome."""

from custom_components.roomwise.blocks.button import Button
from custom_components.roomwise.engine import EngineInput, RunState, handle
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Automation, Row, Trigger

from .blocktest import T0, _ctx, at, cmds, configured, live, memory, outcomes, press_in, run, s

BUTTON = configured(Button, {"device_id": "dev1", "button": "Bottom right"})


def test_contract():
    assert Button.kind == "button" and Button.outcomes == ("single", "double", "long")
    assert Button.watches({"device_id": "dev1", "button": "Top left"}) == frozenset()


def test_click_is_the_outcome():
    r = run(BUTTON, [press_in("Bottom right", "single", T0), press_in("Bottom right", "double", T0 + s(1)),
                     press_in("Bottom right", "long", T0 + s(2))])
    assert outcomes(r) == ["single", "double", "long"]
    assert memory(r) == {"at": (T0 + s(2)).isoformat(), "button": "Bottom right", "click": "long"}


def test_another_button_or_device_is_not_this_one():
    r = run(BUTTON, [press_in("Top left", "single", T0), press_in("Bottom right", "single", T0, device_id="dev2")])
    assert outcomes(r) == [] and memory(r) == {}


def test_a_click_it_has_no_outcome_for_is_ignored():
    assert outcomes(run(BUTTON, [press_in("Bottom right", "triple", T0)])) == []


def test_button_live():
    assert live(run(BUTTON, [press_in("Bottom right", "single", T0)]))["live"] == "Last press 01:00"
    assert live(run(BUTTON, [press_in("Bottom right", "single", at("00:31"))])) == {
        "live": "Last press 00:31", "live_sub": "Bottom right, single"}


def test_live_before_any_press():
    assert live(run(BUTTON, [], now=T0)) == {"live": "No press yet", "live_sub": "Bottom right"}


def test_matches_only_its_device_button_and_click():
    ctx = _ctx(T0, "night", {}, HouseSettings())
    inp = press_in("Top left", "double", T0).inp
    assert Button.matches({}, {}, Trigger("button", device_id="dev1", button="Top left"), inp, ctx)
    assert Button.matches({}, {}, Trigger("button", device_id="dev1", button="Top left", click="double"), inp, ctx)
    assert not Button.matches({}, {}, Trigger("button", device_id="dev1", button="Top left", click="single"), inp, ctx)
    assert not Button.matches({}, {}, Trigger("button", device_id="dev2", button="Top left"), inp, ctx)
    assert not Button.matches({}, {}, Trigger("state", entity="light.a"), inp, ctx)


SWITCH = Automation(
    id="sw", name="Office switch", enabled=True,
    rows=(
        Row("sw.when", "when", triggers=(Trigger("button", device_id="dev1", button="Top left"),)),
        Row("sw.button", "block", block="button", settings={"device_id": "dev1", "button": "Top left"},
            branches={"single": (Row("sw.single", "then", action=Action("toggle", ("light.office",))),),
                      "double": (Row("sw.double", "then", action=Action("step", ("light.office",))),)}),
        Row("sw2.when", "when", triggers=(Trigger("button", device_id="dev1", button="Top right"),)),
        Row("sw2.button", "block", block="button", settings={"device_id": "dev1", "button": "Top right"},
            branches={"single": (Row("sw2.single", "then", action=Action("light_off", ("light.hall",))),)}),
    ),
)


def test_press_runs_the_branch_of_its_lane_only():
    r = run(SWITCH, [press_in("Top left", "single", T0), press_in("Top left", "double", T0 + s(1)),
                     press_in("Top right", "single", T0 + s(2)), press_in("Top right", "double", T0 + s(3))])
    assert cmds(r) == [("toggle", ("light.office",), None), ("step", ("light.office",), None),
                       ("light_off", ("light.hall",), None)]
    assert all(not c.holds for c in r.commands)  # wall-switch commands never hold


def test_engine_button_input_without_a_lane_does_nothing():
    eff = handle(SWITCH, SWITCH.rows, RunState.empty(),
                 EngineInput("button", data={"device_id": "dev9", "button": "Top left", "click": "single"}),
                 _ctx(T0, "night", {}, HouseSettings()))
    assert eff.commands == () and eff.log == ()
