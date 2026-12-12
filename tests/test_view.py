"""Page data, in the drawn situation: 01:10, night; the staircase just went down; the bath fan on 18 min;
the toilet fan clearing the air; the wardrobe light left off by hand; the pantry light off.
Made-up ids; a stand-in coordinator with the surface `view` uses."""

from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.roomwise import blocks, periods
from custom_components.roomwise.activity import Entry
from custom_components.roomwise.blocks.base import Ctx, Pending, Reading
from custom_components.roomwise.engine import RunState
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Action, Known, Replaced
from custom_components.roomwise.periods import Sun
from custom_components.roomwise.recipes import new_from_recipe
from custom_components.roomwise.view import automation_detail, build_data, day_line_view

from .blocktest import TZ, UTC, at, local
from .stairs import v3

NOW = at("01:10")
HOUSE = HouseSettings()
NAMES = {
    "binary_sensor.stairs_bottom": "Staircase Down Motion Sensor", "binary_sensor.stairs_top": "Hallway Motion Sensor",
    "sensor.stairs_bottom_distance": "Staircase Down Distance", "binary_sensor.entryway": "Entryway Motion Sensor",
    "light.staircase_led": "Staircase LED", "light.fixture_rail_led": "Handrail LED", "light.kitchen_led": "Kitchen LED",
    "sensor.bath_humidity": "Bathroom Temp Sensor", "switch.bath_fan": "Bathroom fan", "light.bath_led": "Bathroom LED",
    "switch.toilet_fan": "Toilet fan", "light.toilet_led": "Toilet LED",
    "binary_sensor.wardrobe": "Wardrobe Sensor", "light.wardrobe_led": "Wardrobe LED",
    "binary_sensor.hallway": "Hallway Motion Sensor 2", "light.hallway_led": "Hallway LED",
    "binary_sensor.pantry": "Pantry Motion Sensor", "light.pantry": "Pantry Light",
    "automation.pantry_light": "Pantry Light",
}
STATES = {e: Reading("off") for e in NAMES}
STATES["sensor.bath_humidity"] = Reading("66")
STATES["sensor.stairs_bottom_distance"] = Reading("2.4")


def sun_for(day):
    def local_(h, m):
        return datetime(day.year, day.month, day.day, h, m, tzinfo=TZ).astimezone(UTC)
    return Sun(local_(7, 58), local_(16, 2))


def made(recipe, name, form, area, **kw):
    return replace(new_from_recipe(recipe, area, form, name), enabled=True, **kw)


def automations():
    stairs = made("staircase", "Staircase lights", v3({
        "bottom": "binary_sensor.stairs_bottom", "top": "binary_sensor.stairs_top",
        "bottom_distance": "sensor.stairs_bottom_distance", "lights": ["light.staircase_led", "light.fixture_rail_led"],
        "down_lights": ["light.kitchen_led"], "keep_on_while": "binary_sensor.entryway"}), "staircase")
    switch = made("wall_switch", "Staircase Down Switch", {
        "devices": [{"device_id": "dev1", "topic": "zigbee2mqtt/Staircase Down Switch/action"}],
        "buttons": {"dev1|Bottom right": {"single": {"do": "toggle", "targets": ["light.staircase_led"]}}}},
        "staircase")
    bath = made("fan", "Bath fan", {"fan": "switch.bath_fan", "humidity": "sensor.bath_humidity",
                                    "light": "light.bath_led"}, "bathroom")
    toilet = made("fan", "Toilet fan", {"fan": "switch.toilet_fan", "light": "light.toilet_led",
                                        "auto_rise_by": 0, "auto_level": 0}, "toilet")
    wardrobe = made("motion_light", "Wardrobe light", {
        "sensors": ["binary_sensor.wardrobe"],
        "lights": {p: {"regular": [], "dimmable": ["light.wardrobe_led"]} for p in periods.PERIODS}}, "wardrobe")
    hallway = made("motion_light", "Hallway light", {
        "sensors": ["binary_sensor.hallway"],
        "lights": {p: {"regular": [], "dimmable": ["light.hallway_led"]} for p in periods.PERIODS}}, "hallway")
    pantry = replace(made("motion_light", "Pantry light", {
        "sensors": ["binary_sensor.pantry"],
        "lights": {p: {"regular": ["light.pantry"], "dimmable": []} for p in periods.PERIODS},
        "off_after_s": 20}, "pantry"), enabled=False,
        replaces=(Replaced("automation", "automation.pantry_light", "Pantry Light"),))
    return [stairs, switch, bath, toilet, wardrobe, hallway, pantry]


def runs():
    iso = lambda t: t.isoformat()  # noqa: E731
    samples = [(at("00:30"), 51), (at("00:46"), 52), (at("00:50"), 55), (at("00:53"), 63), (at("00:58"), 79),
               (at("01:04"), 72), (at("01:09"), 66)]
    return {
        "staircase_lights": RunState(
            {"stairs.direction": {"last": {"at": iso(at("01:09") + timedelta(seconds=12)), "dir": "down", "s": 5.5,
                                           "m": 2.4, "ignored": False, "did": "x"}}}, {},
            {"act:light.kitchen_led": Pending("act:light.kitchen_led", Action("light_off", ("light.kitchen_led",)),
                                              at("01:12"), None, "x")}),
        "bath_fan": RunState({"fan.rule": {
            "rule": "humidity", "baseline": 51.0, "started": iso(at("00:52")), "why": "humidity rose 51 → 63 % in 6 min",
            "samples": [{"at": iso(t), "value": v} for t, v in samples]}}, {}, {}),
        "toilet_fan": RunState({"fan.rule": {
            "rule": "clear_air", "clear": {"fan_on": iso(at("00:55")), "light_seen": True, "ends": iso(at("01:19")),
                                           "from": "event", "by_hand": True}}}, {}, {}),
        "wardrobe_light": RunState({"motion.presence": {"paused": {
            "since": iso(at("00:58")), "until_clear_s": 60, "light": "light.wardrobe_led"}}}, {}, {}),
        "hallway_light": RunState({"motion.presence": {"lit": True, "pct": 10}}, {}, {}),
    }


class FakeHistory:
    def __init__(self, entries, trips):
        self._entries, self._trips = entries, trips

    def entries(self, start, end, automation_id=None):
        return [e for e in self._entries if start <= e.at < end and automation_id in (None, e.automation_id)]

    def trips(self, automation_id, start, end):
        return [t for t in self._trips.get(automation_id, ()) if start <= t["at"] < end]


def trip(t, d, s=None, m=None, ignored=False):
    return {"at": t if isinstance(t, datetime) else at(t), "dir": d, "s": s, "m": m, "ignored": ignored, "did": ""}


def make(autos, run_map, entries=(), trips_=None, house=HOUSE, failed=None):
    config = SimpleNamespace(house=house, automations={a.id: a for a in autos}, taken_ids={})
    rooms = {a.id: (a.area_id or "house").replace("_", " ").title() if a.area_id else "House" for a in autos}

    def ctx(now, a=None):
        h = house
        return Ctx(now=now, period=periods.period_at(now, {"day": h.day, "evening": h.evening, "night": h.night},
                                                    sun_for, TZ),
                   states=STATES, house=h, names=NAMES, area=rooms[a.id] if a else "", tz=TZ)

    from custom_components.roomwise.recipes import rows_of
    return SimpleNamespace(
        config=config, runtime=SimpleNamespace(runs=run_map), failed=failed or {}, buttons_heard=True,
        history=FakeHistory(list(entries), trips_ or {}), rows_of=lambda a: rows_of(a, house), ctx=ctx,
        area_name=lambda a: rooms[a.id], entity_area=lambda e: None, sun_for=sun_for,
        known=lambda: Known(entities=frozenset(NAMES), blocks={k: b.outcomes for k, b in blocks.REGISTRY.items()}))


def drawn():
    # the wall switch was pressed at 00:31
    run_map = runs()
    from custom_components.roomwise.recipes import rows_of
    autos = automations()
    switch_rows = rows_of(autos[1], HOUSE)
    button = next(r for r in switch_rows if r.block == "button")
    run_map["staircase_down_switch"] = RunState({button.id: {"at": at("00:31").isoformat(), "button": "Bottom right",
                                                             "click": "single"}}, {}, {})
    trips_ = {"staircase_lights": [trip("01:09", "down", 5.5, 2.4), trip("00:47", "up", 2.5, 2.3),
                                   trip("00:14", "near", None, 3.9, ignored=True), trip(local(2026, 12, 10, 22, 46), "down", 8.8, 2.4)]}
    entries = [
        Entry(at("01:09"), "staircase_lights", "Staircase", "Going down (5.5 s, 2.4 m)", "Stairs 10 %", ""),
        Entry(at("01:04"), "toilet_fan", "Toilet", "Toilet LED turned off by hand", "clears the air", ""),
        Entry(at("00:52"), "bath_fan", "Bathroom", "Bath fan on", "51 % remembered", ""),
        Entry(at("00:47"), "staircase_lights", "Staircase", "Going up (2.5 s, 2.3 m)", "Stairs 10 %", ""),
        Entry(at("00:41"), "wardrobe_light", "Wardrobe", "Wardrobe on", "x", ""),
    ]
    return make(autos, run_map, entries, trips_)


@pytest.fixture
def data():
    return build_data(drawn(), NOW)


def card(d, name):
    return next(c for g in d["areas"] for c in g["cards"] if c["name"] == name)


def area(d, room):
    return next(g for g in d["areas"] if g["room"] == room)


def quiet_coordinator():
    autos = [made("motion_light", f"Light {i}", {"sensors": ["binary_sensor.hallway"],
                                                 "lights": {p: {"regular": ["light.hallway_led"], "dimmable": []}
                                                            for p in periods.PERIODS}}, None) for i in range(34)]
    return make(autos, {})


def test_now_rows_as_drawn(data):
    assert [(r["name"], r["state"]) for r in data["now_rows"]] == [
        ("Staircase lights", "Going down · Kitchen LED 40 % until 01:12"),
        ("Bath fan", "On 18 min · 66 %, started at 51 % · off at ≤ 56 % or 01:52"),
        ("Toilet fan", "Clearing the air · light off 01:04 · 9 min left"),
        ("Wardrobe light", "Left off by hand · back once empty for 60 s")]
    assert [r["dot"] for r in data["now_rows"]] == ["down", "on", "on", "warn"]


def test_off_card_foot_and_area_state(data):
    pantry = card(data, "Pantry light")
    assert pantry["foot"] == "Off · the old automation “Pantry Light” still runs until this is switched on" and pantry["on"] is False
    assert pantry["short"] == "Off" and pantry["line"][-1]["text"] == " · replaces the old ‘Pantry Light’"
    assert area(data, "Staircase")["state"] == "going down · 01:09 · night"


def test_running_filter_count(data):
    assert data["running_count"] == 5 and sum(c["running"] for g in data["areas"] for c in g["cards"]) == 5


def test_relations_lane_for_staircase(data):
    lane = next(l for l in data["relations"] if l["room"] == "Staircase · Staircase lights")
    assert lane["block"] == "Direction" and lane["sub"] == "evening and night · 30 s"
    assert [o["name"] for o in lane["outs"]] == ["Staircase LED", "Handrail LED", "Kitchen LED · going down"]
    assert [(s["name"], s["sub"]) for s in lane["srcs"]] == [("Staircase Down Motion Sensor", "within 2.6 m"),
                                                            ("Hallway Motion Sensor", "presence")]
    assert lane["open"] == "staircase_lights"


def test_nothing_running():
    d = build_data(quiet_coordinator(), NOW)
    assert d["nothing_line"] == "Nothing running. 34 automations are waiting · night until 07:58."
    assert d["now_rows"] == [] and d["running_count"] == 0 and d["period_word"] == "Night · until 07:58"


def test_period_word_and_today(data):
    assert data["period_word"] == "Night · until 07:58" and data["nothing_line"] == ""
    assert data["today_line"] == "4 of 5 today" and data["today"][0]["t"] == "01:09"


def test_cards_live_and_foot(data):
    stairs = card(data, "Staircase lights")
    assert stairs["running"] and stairs["short"] == "↓ Going down · until 01:12" and stairs["recipe"] == "Staircase"
    assert stairs["live"] == "↓ Going down · 5.5 s · 2.4 m"
    assert stairs["live_sub"] == "Stairs 10 % · Kitchen LED 40 % until 01:12 · today 1 up, 1 down"
    assert stairs["foot"] == "Last ran 01:09 · 2 times today"
    assert [q["label"] for q in stairs["quick"]] == ["Stairs evening", "night", "Kitchen LED night", "Other sensor within"]
    bath = card(data, "Bath fan")
    assert bath["live"] == "66 % → off at ≤ 56 % or 01:52" and bath["foot"] == "Last ran 00:52"
    assert bath["spark"].startswith("0,80 ") and bath["spark"].endswith(" 100,%s" % bath["spark"].split(",")[-1])
    assert [q["label"] for q in bath["quick"]] == ["Margin", "After the light goes off", "At most"]
    assert [q["val"] for q in bath["quick"]] == ["5", "15", "60"]
    hall = card(data, "Hallway light")
    assert hall["short"] == "On · 10 %" and [q["val"] for q in hall["quick"]] == ["70", "30", "10"]
    sw = card(data, "Staircase Down Switch")
    assert sw["short"] == "Last press 00:31" and sw["map"] == [{"pos": "Bottom right", "act": "Staircase LED"}]
    assert "1 button" in [p["text"] for p in sw["line"]]


def test_area_states(data):
    assert area(data, "Bathroom")["state"] == "fan on · humidity 66 %"
    assert area(data, "Toilet")["state"] == "clearing the air · fan off at 01:19"
    assert area(data, "Wardrobe")["state"] == "someone there · light left off by hand"
    assert area(data, "Hallway")["state"] == "lit 10 %"
    # by name, the House last (final review M9)
    assert [g["room"] for g in data["areas"]] == ["Bathroom", "Hallway", "Pantry", "Staircase", "Toilet", "Wardrobe"]


def test_problems_empty_when_healthy(data):
    assert data["problems"] == []


def test_problems_listed_with_the_automation_name():
    co = drawn()
    co.failed = {"light.kitchen_led": (NOW, "Kitchen LED did not turn on")}
    p = build_data(co, NOW)["problems"]
    assert [x["title"] for x in p] == ["Kitchen LED did not turn on"] and p[0]["automation"] == "Staircase lights"


def test_day_line_view():
    v = day_line_view(HOUSE, sun_for, NOW, TZ)
    assert v["sun"] == "sunrise 07:58 · sunset 16:02"
    assert [(s["period"], s["left"], s["width"]) for s in v["spans"]] == [
        ("night", 0.0, 33.2), ("day", 33.2, 33.6), ("evening", 66.8, 29.0), ("night", 95.8, 4.2)]
    assert v["now_pct"] == 4.9
    assert v["text"] == "Night until 07:58 · Day 07:58–16:02 · Evening 16:02–23:00 · Night from 23:00"
    assert v["aria"] == "Night until 07:58, day 07:58 to 16:02, evening 16:02 to 23:00, night from 23:00"


def test_detail_staircase():
    d = automation_detail(drawn(), "staircase_lights", NOW)
    assert d["hero"] == "↓ Going down" and d["hero_sub"] == "Kitchen LED 40 % until 01:12"
    assert d["facts"][0] == {"k": "Time of day", "v": "Night · until 07:58"}
    assert {"k": "Staircase LED · Handrail LED", "v": "10 %"} in d["facts"]
    assert {"k": "Kitchen LED", "v": "40 %"} in d["facts"]
    assert {"k": "Entryway Motion Sensor", "v": "nobody · not keeping it on"} in d["facts"]
    assert d["trip"]["last"]["first"] == {"end": "top", "name": "Hallway Motion Sensor", "at": "01:09:12"}
    assert d["trip"]["last"]["second"]["at"] == "01:09:17" and d["trip"]["window_s"] == 30
    assert [r["dir"] for r in d["trip"]["rows"]] == ["Down", "Up", "One end", "Down"]
    assert d["recipe_note"].startswith("Made from the Staircase recipe")
    assert [s["kw"] for s in d["steps"]] == ["WHEN", "IF", "THEN", "BLOCK", "up", "down", "one end"]
    then = [(p["text"], p["cls"]) for p in d["steps"][2]["parts"]]
    assert then[-5:] == [("on at", "w"), ("30 %", "chip num"), ("evening,", "w"), ("10 %", "chip num"), ("night", "w")]
    down = " ".join(p["text"] for p in d["steps"][5]["parts"])
    assert down == "then Kitchen LED on at 60 % 40 % for 3 min · longer while Entryway Motion Sensor sees someone · stairs off after 10 s"
    assert d["steps"][3]["note"].startswith("Remembers which end saw someone first")
    # 0.3: no setting of the staircase follows the house (a light's level without its own does, inside `lights`)
    assert d["house_from"] == []


def test_staircase_detail_has_house_brightness():
    d = automation_detail(drawn(), "staircase_lights", NOW)
    assert d["house_brightness"] == {"day": 70, "evening": 30, "night": 10}


def test_detail_fans():
    co = drawn()
    bath = automation_detail(co, "bath_fan", NOW)
    assert bath["hero"] == "On 18 min" and bath["hero_sub"] == "Humidity 66 %, started at 51 % · off at ≤ 56 % or 01:52"
    assert bath["chart"]["off_at"] == 56 and bath["chart"]["x"][1]["text"] == "fan on 00:52"
    assert bath["chart"]["x"][0]["text"] == "00:35" and bath["chart"]["x"][-1]["text"] == "now 01:10"
    assert bath["facts"][0] == {"k": "Why it’s on", "v": "humidity rose 51 → 63 % in 6 min"}
    assert [r["t"] for r in bath["log"]] == ["00:52"] and bath["cdown"] is None
    toilet = automation_detail(co, "toilet_fan", NOW)
    assert toilet["hero"] == "Clearing the air" and toilet["chart"] is None
    assert toilet["cdown"] == {"total_min": 15.0, "left_min": 9, "gone_min": 6.0, "pct": 40.0, "aria": "6 of 15 minutes gone"}


def test_detail_off_custom_and_ha_start():
    from custom_components.roomwise.model import Automation, Row, Trigger
    custom = Automation("mine", "Mine", rows=(Row("w", "when", triggers=(Trigger("ha_start", wait_min=5),)),))
    co = make([*automations(), custom], {})
    pantry = automation_detail(co, "pantry_light", NOW)
    assert pantry["on"] is False and pantry["hero"] == "Off" and pantry["trip"] is None
    d = automation_detail(co, "mine", NOW)
    assert d["recipe_note"] == "" and d["fields"] == [] and d["house_from"] == []
    assert [(p["text"]) for p in d["steps"][0]["parts"]] == ["Home Assistant starts", "· wait", "5 min"]


# --- Task 33: what the Automations list needs beyond Task 29 ------------------------------------

def test_card_says_its_recipe_its_colour_and_a_hold(data):
    stairs, ward, hall = card(data, "Staircase lights"), card(data, "Wardrobe light"), card(data, "Hallway light")
    assert (stairs["recipe_id"], stairs["live_cls"], stairs["held"]) == ("staircase", "down", False)
    assert ward["held"] is True and ward["running"] is True       # held counts as running, drawn without the green bar
    assert hall["held"] is False and hall["live_cls"] == ""
    assert card(data, "Pantry light")["held"] is False


def test_one_press_today():
    co = drawn()
    co.history._entries.append(Entry(at("00:31"), "staircase_down_switch", "Staircase", "Bottom right · single", "x", ""))
    assert card(build_data(co, NOW), "Staircase Down Switch")["foot"] == "Last ran 00:31 · 1 press today"


def _pantry_on(monkeypatch, **readings):
    for e, r in readings.items():
        monkeypatch.setitem(STATES, e, r)
    co = drawn()
    co.config.automations["pantry_light"] = replace(co.config.automations["pantry_light"], enabled=True)
    return build_data(co, NOW)


def test_area_words_of_an_idle_motion_light(monkeypatch):
    assert area(_pantry_on(monkeypatch), "Pantry")["state"] == "dark · nobody"
    d = _pantry_on(monkeypatch, **{"binary_sensor.pantry": Reading("on")})
    assert area(d, "Pantry")["state"] == "dark · someone there"
    d = _pantry_on(monkeypatch, **{"binary_sensor.pantry": Reading("off"), "light.pantry": Reading("on")})
    assert area(d, "Pantry")["state"] == "lit · nobody"


def test_area_words_of_a_lit_motion_light(monkeypatch):
    monkeypatch.setitem(STATES, "binary_sensor.hallway", Reading("off", changed=at("01:08")))
    assert area(build_data(drawn(), NOW), "Hallway")["state"] == "lit 10 % · someone seen 2 min ago"
    monkeypatch.setitem(STATES, "binary_sensor.hallway", Reading("on", changed=at("01:08")))
    assert area(build_data(drawn(), NOW), "Hallway")["state"] == "lit 10 % · someone there"


def test_area_words_of_gentle_curtains_at_rest(monkeypatch):
    monkeypatch.setitem(STATES, "cover.left", Reading("closed"))
    monkeypatch.setitem(STATES, "cover.right", Reading("closed"))
    gc = made("gentle_curtains", "Gentle curtains", {"covers": [{"entity": "cover.left", "variant": "gentle"},
                                                                 {"entity": "cover.right", "variant": "gentle"}]},
              "living_room")
    d = build_data(make([gc], {}), NOW)
    assert area(d, "Living Room")["state"] == "curtains closed"
    monkeypatch.setitem(STATES, "cover.right", Reading("open"))
    assert area(build_data(make([gc], {}), NOW), "Living Room")["state"] == "curtains partly open"


def test_relations_lane_for_own_steps():
    from custom_components.roomwise.model import Automation, Row, Trigger
    mine = Automation("mine", "Pantry at night", area_id="pantry", enabled=True, rows=(
        Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.pantry", to="on"),)),
        Row("t", "then", action=Action("light_on", ("light.pantry",))),
        Row("n", "then", action=Action("notify", ("notify.phone",))),
    ))
    lane = next(l for l in build_data(make([mine], {}), NOW)["relations"] if l["open"] == "mine")
    assert lane["room"] == "Pantry · Pantry at night" and lane["block"] == "Your own steps"
    assert [(s["cls"], s["name"], s["sub"]) for s in lane["srcs"]] == [("node sensor", "Pantry Motion Sensor", "turns on")]
    assert [o["name"] for o in lane["outs"]] == ["Pantry Light"]
    quiet = Automation("q", "Tell me", enabled=True, rows=(
        Row("w", "when", triggers=(Trigger("state", entity="binary_sensor.pantry", to="on"),)),
        Row("n", "then", action=Action("notify", ("notify.phone",)))))
    assert not [l for l in build_data(make([quiet], {}), NOW)["relations"] if l["open"] == "q"]  # no light, no fan


def test_a_wall_switch_lane_draws_a_fan_as_a_fan():
    sw = made("wall_switch", "Bath switch", {
        "devices": [{"device_id": "dev2", "topic": "zigbee2mqtt/Bath/action"}],
        "buttons": {"dev2|Right": {"single": {"do": "toggle", "targets": ["switch.bath_fan", "light.bath_led"]}}}}, "bathroom")
    lane = next(l for l in build_data(make([sw], {}), NOW)["relations"] if l["open"] == sw.id)
    assert [(o["name"], o["cls"]) for o in lane["outs"]] == [("Bathroom fan", "chip fn"), ("Bathroom LED", "chip lt")]


def test_a_room_at_rest_is_said_only_when_nothing_happens_there():
    light = made("motion_light", "Toilet light", {"sensors": ["binary_sensor.pantry"],
                                                 "lights": {p: {"regular": ["light.toilet_led"], "dimmable": []} for p in periods.PERIODS}},
                 "toilet")
    co = make([*automations(), light], runs())
    assert area(build_data(co, NOW), "Toilet")["state"] == "clearing the air · fan off at 01:19"


# --- Task 36: what an automation's Settings form needs ---------------------------------------------

def test_detail_carries_what_settings_edits():
    from dataclasses import replace as _replace
    co = drawn()
    a = co.config.automations["staircase_lights"]
    co.config.automations["staircase_lights"] = _replace(a, overrides={"night": {"kind": "fixed", "time": "22:30", "offset_min": 0}})
    d = automation_detail(co, "staircase_lights", NOW)
    assert d["recipe_id"] == "staircase" and d["area_id"] == a.area_id
    assert d["overrides"] == {"night": {"kind": "fixed", "time": "22:30", "offset_min": 0}}
    # every entity in the form has its name, for the pickers' rows and chips
    assert d["names"]["binary_sensor.stairs_top"] == "Hallway Motion Sensor"
    from custom_components.roomwise.recipes.filters import lights_of  # 0.3: lights by time of day
    assert set(d["names"]) >= {a.recipe.form["bottom"], *lights_of(a.recipe.form["lights"], {}, {})}
    assert d["old"] == ""


# --- Task 37: the Steps screen, in the canvas's words, from the rows ------------------------------

def _said(step):
    return " ".join(p["text"] for p in step["parts"])


def test_steps_bath_fan_as_drawn():
    d = automation_detail(drawn(), "bath_fan", NOW)
    assert [s["kw"] for s in d["steps"]] == ["WHEN", "THEN", "BLOCK", "rise", "by hand", "at most"]
    assert _said(d["steps"][0]) == "Bathroom fan is turned on by hand · or Bathroom Temp Sensor rises 8 % within 10 min · or Bathroom Temp Sensor reaches 75 %"
    assert d["steps"][0]["parts"][0]["cls"] == "chip fn"
    assert _said(d["steps"][1]) == "Bathroom fan on" and d["steps"][1]["ids"] == ["fan.if_rose", "fan.then"]
    assert _said(d["steps"][2]) == "Fan off rule — which way did it come on?"
    assert d["steps"][2]["note"] == "Remembers the humidity from before a rise, and when the light went off, through a restart."
    assert _said(d["steps"][3]) == "then off at the humidity before +5 %"
    assert _said(d["steps"][4]) == "then off 15 min after Bathroom LED goes off · light never on: after the fan started"
    assert _said(d["steps"][5]) == "then off after 60 min whatever the rule"
    assert [(s["at"], s["ind"]) for s in d["steps"][3:]] == [("fan.rule/rise", True), ("fan.rule/by_hand", True),
                                                             ("fan.rule/at_most", True)]


def test_steps_toilet_fan_as_drawn():
    d = automation_detail(drawn(), "toilet_fan", NOW)
    assert [s["kw"] for s in d["steps"]] == ["WHEN", "BLOCK", "at most", "done"]
    assert _said(d["steps"][0]) == "Toilet fan is turned on by hand"
    assert _said(d["steps"][1]) == "Clear the air — off 15 min after Toilet LED goes off"
    assert d["steps"][1]["note"] == "Light never on: counted from when the fan started. Remembers when it ends, through a restart."
    assert _said(d["steps"][2]) == "then off after 60 min"
    assert _said(d["steps"][3]) == "then Toilet fan off"


def test_steps_wall_switch_as_drawn():
    d = automation_detail(drawn(), "staircase_down_switch", NOW)
    assert [s["kw"] for s in d["steps"]] == ["WHEN", "BLOCK", "single"]
    assert _said(d["steps"][0]) == "Staircase Down Switch · bottom right is pressed"
    assert _said(d["steps"][1]) == "Button — single click"
    assert d["steps"][1]["note"] == "Reads the click types from the device; reacts at once."
    assert _said(d["steps"][2]) == "then toggle Staircase LED"


def test_steps_double_click_and_gentle_curtains_as_drawn():
    from custom_components.roomwise.sentence import steps
    from custom_components.roomwise.recipes import rows_of
    sw = made("wall_switch", "S", {"devices": [{"device_id": "dev1", "topic": "zigbee2mqtt/Staircase Down Switch/action"}],
                                   "buttons": {"dev1|Bottom right": {"double": {"do": "step", "light": "light.staircase_led"}}},
                                   "steps": [5, 50, 100]}, "staircase")
    st = steps(rows_of(sw, HOUSE), NAMES)
    assert " ".join(p.text for p in st[-1]["parts"]) == "then Staircase LED next of 5 % 50 % 100 % and back down"
    gc = made("gentle_curtains", "Gentle curtains", {"covers": [{"entity": "cover.living_room", "variant": "gentle"}]},
              "living_room")
    st = steps(rows_of(gc, HOUSE), {"cover.living_room": "Living Room Curtains"})
    said = [" ".join(p.text for p in s["parts"]) for s in st]
    assert [s["kw"] for s in st] == ["WHEN", "BLOCK", "open", "close"]
    assert said == ["Living Room Curtains · gentle is asked to open or close",
                    "Gentle move — a move every 150 s · smallest 5 %",
                    "then Living Room Curtains open gently over 20 min · slow start",
                    "then Living Room Curtains close gently over 10 min · even"]
    assert st[1]["note"] == "Plans the moves along the curve and remembers where it is, through a restart."


def test_steps_say_what_each_chip_changes():
    d = automation_detail(drawn(), "staircase_lights", NOW)
    edits = {p["text"]: p["edit"] for s in d["steps"] for p in s["parts"] if "edit" in p}
    assert edits["30 s"] == {"id": "stairs.direction", "path": "settings/window_s", "kind": "number", "unit": "s", "scale": 1}
    assert edits["3 min"] == {"id": "stairs.down", "path": "action/for_s", "kind": "number", "unit": "min", "scale": 60}
    assert edits["evening"] == {"id": "stairs.if", "path": "condition/periods", "kind": "periods"}
    assert edits["Kitchen LED"] == {"id": "stairs.down", "path": "action/targets", "kind": "entities", "role": "light"}
    assert edits["2.6 m"]["path"] == "triggers/0/within_m" and edits["2.6 m"]["int"] is False  # 0.2: per trigger
    down = d["steps"][5]
    assert down["ids"] == ["stairs.down", "stairs.down_stairs"] and down["at"] == "stairs.direction/down"
    assert [r["id"] for r in d["rows"]] == ["stairs.when", "stairs.if", "stairs.then", "stairs.direction"]


def test_an_own_copy_keeps_the_recipe_words():
    from custom_components.roomwise.recipes import edit_steps
    co = drawn()
    co.config.automations["bath_fan"] = edit_steps(co.config.automations["bath_fan"], HOUSE)
    d = automation_detail(co, "bath_fan", NOW)
    assert d["recipe_note"] == ""
    assert _said(d["steps"][4]) == "then off 15 min after Bathroom LED goes off · light never on: after the fan started"


def test_recipe_note_in_the_canvas_words():
    d = automation_detail(drawn(), "staircase_lights", NOW)
    assert d["recipe_note"] == ("Made from the Staircase recipe. Change a step and this becomes your own copy; "
                                "the recipe and other automations made from it don’t change.")


def test_one_walk_past_is_singular():
    d = automation_detail(drawn(), "staircase_lights", NOW)
    assert {"k": "Today", "v": "1 up · 1 down · 1 walk-past ignored"} in d["facts"]


def _own_copies():
    """The drawn situation, with the staircase, the fans and a gentle curtain as own copies (Edit steps)."""
    from custom_components.roomwise.recipes import edit_steps
    autos = [edit_steps(a, HOUSE) if a.id in ("staircase_lights", "toilet_fan") else a for a in automations()]
    co = drawn()
    co.config.automations = {a.id: a for a in autos}
    return co


def test_an_own_copy_keeps_its_live_screens():
    """Final review I6: the views read the block rows, not the (gone) recipe form."""
    co = _own_copies()
    d = build_data(co, NOW)
    stairs = card(d, "Staircase lights")
    assert stairs["running"] and stairs["short"] == "↓ Going down · until 01:12"
    assert stairs["live_sub"] == "Stairs 10 % · Kitchen LED 40 % until 01:12 · today 1 up, 1 down"
    detail = automation_detail(co, "staircase_lights", NOW)
    assert detail["trip"]["window_s"] == 30 and detail["trip"]["last"]["first"]["name"] == "Hallway Motion Sensor"
    assert {"k": "Staircase LED · Handrail LED", "v": "10 %"} in detail["facts"]
    toilet = automation_detail(co, "toilet_fan", NOW)
    assert toilet["cdown"]["total_min"] == 15.0


def test_a_fan_that_is_a_switch_is_a_fan_chip_and_a_set_zero_shows():
    """Final review M8 (page M1) and M7."""
    d = automation_detail(drawn(), "bath_fan", NOW)
    then = next(s for s in d["steps"] if s["kw"] == "THEN")
    assert ("Bathroom fan", "chip fn") in [(p["text"], p["cls"]) for p in then["parts"]]
    from custom_components.roomwise.model import Row
    from custom_components.roomwise.sentence import steps
    (st,) = steps((Row("g", "block", block="gentle_move", settings={"every_s": 150, "min_step": 0}),), {})
    assert "0 %" in [p.text for p in st["parts"]]


def test_the_history_is_read_once_for_every_card():
    """Final review I1: 34 automations, one read of the 14 days (and one of today)."""
    co = quiet_coordinator()
    reads = []
    entries = co.history.entries
    co.history.entries = lambda *args: (reads.append(args), entries(*args))[1]
    build_data(co, NOW)
    assert len(reads) <= 2


# --- 0.2 Task 23: Settings from the recipe, Washing machine ------------------------------------

@pytest.fixture
def data_stairs_v2():
    """The drawn house after the Staircase recipe gained the top sensor's limit (Recipe · Settings → Save)."""
    co = drawn()
    co.config.new_inputs = {"staircase_lights": ["top_max_m", "gone_key"]}
    return co


def test_settings_follow_the_recipe_sections(data_stairs_v2):
    d = automation_detail(data_stairs_v2, "staircase_lights", NOW)
    assert [s["title"] for s in d["sections"]] == ["Sensors", "The stairs", "Going down"]
    assert "top_max_m" in [i["key"] for i in d["sections"][0]["inputs"]] and d["new_inputs"] == ["top_max_m"]
    assert d["inputs"][0]["key"] == "bottom" and d["recipe_from"] == {"id": "staircase", "name": "Staircase", "library": True}
    assert d["chip_inputs"]["stairs.when/triggers/1/entity"] == "top"


def test_a_sensor_another_automation_also_uses_says_what_it_does():
    autos = [a for a in automations() if a.name != "Hallway light"] + [made("motion_light", "Hallway light", {
        "sensors": ["binary_sensor.stairs_top"],
        "lights": {p: {"regular": [], "dimmable": ["light.hallway_led"]} for p in periods.PERIODS}}, "hallway")]
    d = automation_detail(make(autos, runs()), "staircase_lights", NOW)
    assert d["also"] == {"binary_sensor.stairs_top": "it also lights the hallway, in its own automation"}


def test_washing_machine_now_has_its_cycle_and_chart():
    washer = made("appliance", "Washing machine", {"power": "sensor.washer_plug_power", "own_cycle": True,
                                                   "appliance_name": "Washing machine"}, None)
    row = "appliance.cycle"
    t = lambda hm: at(hm).isoformat()  # noqa: E731
    mem = {"cycle": {"state": "running", "started_at": t("00:32"), "finished_at": None, "energy_kwh": 0.42,
                     "cost": 1.81, "busy_since": t("00:30"), "quiet_since": None, "last_energy": None},
           "power": [[t("00:30"), 1900], [t("00:50"), 200], [t("01:09"), 1840]]}
    co = make([washer], {washer.id: RunState({row: mem}, {}, {})})
    STATES["sensor.washer_plug_power"] = Reading("1840")
    try:
        d = automation_detail(co, washer.id, NOW)
    finally:
        del STATES["sensor.washer_plug_power"]
    c = d["cycle"]
    assert c["state"] == "running" and c["idle_y"] < 100 and len(c["points"].split()) == 3
    assert (c["start"], c["now"], c["idle"]) == ("00:30 start", "now 01:10", "dashed: 5 W idle line")
    assert c["aria"] == "Power over the cycle so far: between 200 and 1,900 W, now 1,840 W"
    assert d["pw"] == [{"k": "Energy so far", "v": "0.42 kWh"}, {"k": "Cost so far", "v": "1.81 UAH"},
                       {"k": "Last cycle", "v": "—"}]
