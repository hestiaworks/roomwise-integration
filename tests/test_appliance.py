"""Appliance finished: the notices' words, real transitions only, the recipe and the import."""

from datetime import datetime

from custom_components.roomwise.blocks.appliance import Appliance, message
from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.importer import appliance_form, import_all
from custom_components.roomwise.model import Automation, Replaced
from custom_components.roomwise.recipes import RECIPES, new_from_recipe, rows_of

from .blocktest import T0, TZ, at, cmds, configured, live, outcomes, run, state

SENSOR = "sensor.washer_cycle"
NAMES = {"notify.phone": "Phone", SENSOR: "Washer cycle"}
SETTINGS = {"sensor": SENSOR, "name": "Washing machine", "emoji": "🧺", "currency": "UAH",
            "targets": ["notify.phone"], "notify_start": True, "notify_finish": True}
APP = configured(Appliance(), SETTINGS)


def iso(hhmm: str) -> str:
    return at(hhmm).astimezone(TZ).isoformat()


WASH_ATTRS = {"started_at": iso("17:38"), "finished_at": iso("19:20"), "energy_kwh": 0.9, "cost": 4.32}
WASH_FORM = {"cycle_sensor": SENSOR, "appliance_name": "Washing machine", "emoji": "🧺", "currency": "UAH",
             "notify_targets": ["notify.phone"], "notify_start": False, "notify_finish": True}


def cycle(old: str, new: str, t: datetime = T0, attrs: dict | None = None):
    return state(SENSOR, Reading(new, attrs or {}, changed=t), t, old=Reading(old))


def test_messages_match_the_blueprint():
    assert message("started", "Washing machine", "🧺", "UAH", {}, at("19:20"), TZ) == "🧺 Washing machine started · 19:20"
    assert message("finished", "Washing machine", "🧺", "UAH", WASH_ATTRS, at("19:20"), TZ) == \
        "🧺 Washing machine finished · 1 h 42 min · 0.90 kWh · 4.32 UAH"
    assert message("finished", "Dryer", "🧺", "UAH", {"started_at": iso("19:00")}, at("19:35"), TZ) == "🧺 Dryer finished · 35 min"


def test_message_without_a_start_has_no_duration_and_no_stray_dot():
    assert message("finished", "Dryer", "🧺", "UAH", {"energy_kwh": "n/a", "cost": True}, at("19:35"), TZ) == "🧺 Dryer finished"


def test_only_real_transitions():
    assert outcomes(run(APP, [cycle("unavailable", "running")])) == []
    assert outcomes(run(APP, [cycle("running", "unavailable")])) == []
    assert outcomes(run(APP, [cycle("idle", "running"), cycle("running", "finished")])) == ["started", "finished"]
    assert outcomes(run(APP, [cycle("finished", "running")])) == ["started"]


def test_notify_command():
    assert cmds(run(APP, [cycle("running", "finished", at("19:20"), WASH_ATTRS)]))[-1] == (
        "notify", ("notify.phone",),
        {"title": "Washing machine", "message": "🧺 Washing machine finished · 1 h 42 min · 0.90 kWh · 4.32 UAH"})


def test_a_switched_off_notice_still_gives_its_outcome_but_sends_nothing():
    r = run(APP, [cycle("idle", "running")], settings={"notify_start": False})
    assert outcomes(r) == ["started"] and cmds(r) == []


def test_import_ignores_unknown_input():
    form, ignored = appliance_form({"cycle_sensor": "sensor.dryer_cycle", "appliance_name": "Dryer",
                                    "notify_targets": ["notify.phone"], "grid_sensor": "sensor.grid"})
    assert ignored == ("grid_sensor",) and form["notify_start"] is True and form["currency"] == "UAH"
    assert form["notify_targets"] == ["notify.phone"] and form["cycle_sensor"] == "sensor.dryer_cycle"


def test_import_all_makes_a_switched_off_house_automation():
    config = {"id": "1000000000301", "alias": "Dryer finished", "use_blueprint": {
        "path": "someone/appliance_notify.yaml", "input": {"cycle_sensor": "sensor.dryer_cycle", "appliance_name": "Dryer",
                                                           "notify_targets": ["notify.phone"], "grid_sensor": "x"}}}
    (imp,) = import_all([config], {"1000000000301": "automation.dryer_finished"}, lambda _: "utility",
                        lambda t: [], HouseSettings(), {}, {})
    a = imp.automation
    assert (a.name, a.area_id, a.enabled, a.recipe.id) == ("Dryer", None, False, "appliance")
    assert a.replaces == (Replaced("automation", "automation.dryer_finished", "Dryer finished"),)
    assert imp.ignored_inputs == ("grid_sensor",)


def test_line_and_live():
    assert RECIPES["appliance"].line(WASH_FORM, NAMES) == "Washing machine finishes → tell Phone time, energy and cost"
    assert RECIPES["appliance"].line({**WASH_FORM, "notify_start": True}, NAMES).startswith("Washing machine starts and finishes")
    assert live(run(APP, [cycle("idle", "running")]))["live"] == "Running since 01:00"
    assert live(run(APP, [cycle("idle", "running"), cycle("running", "finished", at("02:00"))]))["live"] == "Not running"


def test_the_recipe_runs_as_an_automation():
    a = new_from_recipe("appliance", None, WASH_FORM, "Washing machine")
    a = Automation(a.id, a.name, enabled=True, rows=rows_of(a, HouseSettings()))
    r = run(a, [cycle("idle", "running"), cycle("running", "finished", at("19:20"), WASH_ATTRS)])
    assert cmds(r) == [("notify", ("notify.phone",), {
        "title": "Washing machine", "message": "🧺 Washing machine finished · 1 h 42 min · 0.90 kWh · 4.32 UAH"})]


def test_the_running_hint_fits_any_plug():
    """Decided in the final review: the Library's hint named one plug's standby."""
    help_ = next(i.help for i in RECIPES["appliance"].file.inputs if i.key == "start_w")
    assert help_ == "Standby on most plugs is a few watts."
