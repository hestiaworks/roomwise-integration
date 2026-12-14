#!/usr/bin/env python3
"""Write tools/preview/fixture.js: the page's data for a made-up house, made by view.py.

preview.mjs runs this on every run; fixture.js is git-ignored. To run it by hand:

    .venv/bin/python tools/preview/make_fixture.py

The house is the canvas's situation at 01:10, at night: the staircase just went down, the bath fan
has been on 18 min, the toilet fan is clearing the air, the wardrobe light was left off by hand,
the pantry light is still on its old automation. Ids and names are made up. A stand-in coordinator
gives view.py what it reads, so the preview shows what the integration would send.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from custom_components.roomwise import blocks, periods  # noqa: E402
from custom_components.roomwise.activity import Entry, Link, days, foot  # noqa: E402
from custom_components.roomwise.blocks.base import Ctx, Pending, Reading  # noqa: E402
from custom_components.roomwise.engine import RunState  # noqa: E402
from custom_components.roomwise.house import HouseSettings  # noqa: E402
from custom_components.roomwise import automation_yaml  # noqa: E402
from custom_components.roomwise.model import Action, Known, Replaced, Row, Trigger  # noqa: E402
from custom_components.roomwise.periods import Sun  # noqa: E402
from custom_components.roomwise.recipes import LIBRARY, RECIPES, edit_steps, new_from_recipe, new_own, rows_of, words  # noqa: E402
from custom_components.roomwise.view import automation_detail, build_data  # noqa: E402
from custom_components.roomwise.recipes import ensure_library  # noqa: E402
from custom_components.roomwise.tariff_zones import (  # noqa: E402
    Tariff, Zone, bars, check, next_change, night_zone, zone_at, zone_words)

ensure_library()  # the Library's recipes, as Roomwise reads them at setup

TZ = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc
DAY = (2026, 12, 11)


def at(hm: str, day: tuple[int, int, int] = DAY) -> datetime:
    h, m = (int(x) for x in hm.split(":"))
    return datetime(*day, h, m, tzinfo=TZ).astimezone(UTC)


NOW = at("01:10")
YESTERDAY = (2026, 12, 10)
HOUSE = HouseSettings()
NAMES = {
    "binary_sensor.stairs_bottom": "Staircase Down Motion Sensor", "binary_sensor.stairs_top": "Hallway Motion Sensor",
    "sensor.stairs_bottom_distance": "Staircase Down Distance", "binary_sensor.entryway": "Датчик у коридорі",
    "light.staircase_led": "Staircase LED", "light.fixture_rail_led": "Handrail LED", "light.kitchen_led": "Kitchen LED",
    "light.fixture_counter_led": "Kitchen Sink LED",
    "sensor.dryer_plug_energy": "Dryer plug energy", "sensor.bath_humidity": "Bathroom Temp Sensor", "switch.bath_fan": "Bathroom fan", "light.bath_led": "Bathroom LED",
    "light.bath_ceiling": "Bathroom Ceiling Light", "light.mirror_led": "Mirror LED",
    "switch.toilet_fan": "Toilet fan", "light.toilet_led": "Toilet LED", "binary_sensor.toilet": "Toilet Presence Sensor",
    "binary_sensor.wardrobe": "Wardrobe Sensor", "light.wardrobe_led": "Wardrobe LED",
    "light.hallway_led": "Hallway LED",
    "binary_sensor.pantry": "Pantry Motion Sensor", "light.pantry": "Pantry Light",
    "automation.pantry_light": "Pantry Light",
    "cover.living_left": "Living Room Curtains Left", "cover.living_right": "Living Room Curtains Right",
    "sensor.washer_cycle": "Washing machine", "notify.phone": "Phone",
    "sensor.washer_plug_power": "Washing Machine Plug Power", "sensor.washer_plug_energy": "Washing Machine Plug Energy",
    **{f"sensor.room_{i}_temperature": f"Room {i} Temp Sensor" for i in range(1, 6)},
}
# the Staircase (0.3): its lights by time of day, evening and night, the stairs at the house's
# brightness, the kitchen light going down at 60 % and 40 %
_NONE = {"regular": [], "dimmable": []}
STAIR_LIGHTS = {"day": _NONE, **{p: {"regular": [], "dimmable": ["light.staircase_led", "light.fixture_rail_led"]}
                                for p in ("evening", "night")}}
DOWN_LIGHTS = {"day": _NONE, **{p: {"regular": [], "dimmable": ["light.kitchen_led"], "levels": {"light.kitchen_led": pct}}
                               for p, pct in (("evening", 60), ("night", 40))}}
AREAS = {"staircase": "Staircase", "bathroom": "Bathroom", "toilet": "Toilet", "hallway": "Hallway",
         "wardrobe": "Wardrobe", "living_room": "Living Room", "pantry": "Pantry"}


def states(problems: bool) -> dict[str, Reading]:
    out = {e: Reading("off", changed=at("00:30"), reported=at("00:30")) for e in NAMES}
    out["binary_sensor.wardrobe"] = Reading("on", changed=at("00:57"), reported=at("01:09"))
    out["binary_sensor.stairs_top"] = Reading("off", changed=at("01:08"), reported=at("01:08"))
    out["light.hallway_led"] = Reading("on", {"brightness": 26}, changed=at("01:08"))
    out["light.bath_led"] = Reading("on", {"brightness": 26}, changed=at("00:40"))
    out["switch.bath_fan"] = Reading("on", changed=at("00:52"))
    out["switch.toilet_fan"] = Reading("on", changed=at("00:55"))
    out["sensor.stairs_bottom_distance"] = Reading("2.4", changed=at("01:09"), reported=at("01:09"))
    out["cover.living_left"] = Reading("closed", {"current_position": 0})
    out["sensor.washer_plug_power"] = Reading("1840", {"unit_of_measurement": "W"}, changed=at("01:09"))
    out["cover.living_right"] = Reading("closed", {"current_position": 0})
    out["sensor.washer_cycle"] = Reading("idle")
    # the bathroom's sensor last spoke 3 h 10 min ago (it reports on change, so the chart still has
    # its readings; with problems off it is as fresh as the others)
    out["sensor.bath_humidity"] = Reading("66", changed=at("01:09"), reported=NOW - timedelta(hours=3, minutes=10)
                                          if problems else at("01:09"))
    return out


def sun_for(day):
    def local(h, m):
        return datetime(day.year, day.month, day.day, h, m, tzinfo=TZ).astimezone(UTC)
    return Sun(local(7, 58), local(16, 2))


def made(recipe, name, form, area, **kw):
    return replace(new_from_recipe(recipe, area, form, name), enabled=True, **kw)


def presence(name, sensor, light, area, dimmable=True, **form):
    lights = {"regular": [], "dimmable": [light]} if dimmable else {"regular": [light], "dimmable": []}
    return made("motion_light", name, {"sensors": [sensor], "lights": {p: lights for p in periods.PERIODS}, **form}, area)


def automations():
    stairs = made("staircase", "Staircase lights", {
        "bottom": "binary_sensor.stairs_bottom", "top": "binary_sensor.stairs_top",
        "bottom_distance": "sensor.stairs_bottom_distance", "lights": STAIR_LIGHTS,
        "down_lights": DOWN_LIGHTS, "keep_on_while": "binary_sensor.entryway"}, "staircase")
    switch = made("wall_switch", "Staircase Down Switch", {
        "devices": [{"device_id": "dev1", "topic": "zigbee2mqtt/Staircase Down Switch/action"}],
        "buttons": {
            "dev1|Top left": {"single": {"do": "off", "targets": ["light.kitchen_led", "light.fixture_counter_led"]}},
            "dev1|Bottom left": {"single": {"do": "toggle", "targets": ["light.kitchen_led"]},
                                 "double": {"do": "step", "light": "light.kitchen_led"}},
            "dev1|Bottom right": {"single": {"do": "toggle", "targets": ["light.staircase_led"]},
                                  "double": {"do": "step", "light": "light.staircase_led"}}}},
        "staircase")
    bath = made("fan", "Bath fan", {"fan": "switch.bath_fan", "humidity": "sensor.bath_humidity",
                                    "light": "light.bath_led"}, "bathroom")
    bath_sw = made("wall_switch", "Bathroom switches", {
        "devices": [{"device_id": "dev2", "topic": "zigbee2mqtt/Bathroom Inside Switch/action"}],
        "buttons": {
            "dev2|Top": {"single": {"do": "toggle", "targets": ["light.bath_ceiling"]}},
            "dev2|Bottom": {"single": {"do": "toggle", "targets": ["light.bath_led", "light.mirror_led"]},
                            "double": {"do": "step", "light": "light.bath_led"}},
            "dev2|Right": {"single": {"do": "toggle", "targets": ["switch.bath_fan"]}}}}, "bathroom")
    toilet = made("fan", "Toilet fan", {"fan": "switch.toilet_fan", "light": "light.toilet_led"}, "toilet")
    toilet_light = presence("Toilet light", "binary_sensor.toilet", "light.toilet_led", "toilet")
    hallway = presence("Hallway light", "binary_sensor.stairs_top", "light.hallway_led", "hallway")
    wardrobe = presence("Wardrobe light", "binary_sensor.wardrobe", "light.wardrobe_led", "wardrobe",
                        brightness={"day": 75, "evening": 25, "night": 5})
    curtains = made("gentle_curtains", "Gentle curtains", {
        "covers": [{"entity": "cover.living_left", "variant": "gentle"},
                   {"entity": "cover.living_right", "variant": "gentle"}]}, "living_room")
    pantry = replace(presence("Pantry light", "binary_sensor.pantry", "light.pantry", "pantry", dimmable=False,
                              off_after_s=20), enabled=False,
                     replaces=(Replaced("automation", "automation.pantry_light", "Pantry Light"),))
    watchdog = made("watchdog", "Silent battery sensors",
                    {"entities": [f"sensor.room_{i}_temperature" for i in range(1, 6)] + ["sensor.bath_humidity"],
                     "when": "silent", "for_min": 120, "notify_targets": ["notify.phone"]}, None)
    # its own cycle from the plug (switched on: it took the Appliance Cycle entry's sensor over)
    washer = made("appliance", "Washing machine", {
        "power": "sensor.washer_plug_power", "energy": "sensor.washer_plug_energy", "own_cycle": True,
        "appliance_name": "Washing machine", "notify_targets": ["notify.phone"], "notify_start": True,
        "notify_finish": True, "monthly": True}, None,
        replaces=(Replaced("appliance_cycle", "01JAPPLIANCE0000000000000", "Appliance Cycle · Washing machine"),
                  Replaced("automation", "automation.washing_machine_notify", "Washing machine notify")))
    # 0.3.1: the 0.1 Tariff sync, left over while the Electricity tariff is on ("Replaced by Electricity tariff")
    sync = replace(made("tariff", "Tariff sync", {"source": "binary_sensor.night_tariff",
                                                  "selects": ["select.washing_machine_monthly"]}, None), enabled=False)
    # 0.3.3: a second Staircase that took its own steps (it keeps which recipe, and the settings it had), and one
    # stored with a step that can't run as set (an energy sensor that "sees someone within" a distance, none picked)
    landing = edit_steps(made("staircase", "Landing stairs", {
        "bottom": "binary_sensor.stairs_bottom", "top": "binary_sensor.stairs_top", "lights": STAIR_LIGHTS}, "staircase"), HOUSE)
    odd = replace(new_own("hallway", [
        Row("dryer.when", "when", triggers=(Trigger("state", entity="sensor.dryer_plug_energy", to="on", for_s=5, within_m=1.5),)),
        Row("dryer.then", "then", action=Action("light_on", ("light.hallway_led",)))], "Dryer presence"), enabled=True)
    return [stairs, switch, bath, bath_sw, toilet, toilet_light, hallway, wardrobe, curtains, pantry, watchdog, washer, sync,
            landing, odd]


def runs(autos):
    iso = lambda t: t.isoformat()  # noqa: E731
    samples = [(at("00:30"), 51), (at("00:46"), 52), (at("00:50"), 55), (at("00:53"), 63), (at("00:58"), 79),
               (at("01:04"), 72), (at("01:09"), 66)]
    out = {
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
        # heating near 2,000 W, then washing between 150 and 400 W, now heating again at 1,840 W
        "washing_machine": RunState({"appliance.cycle": {
            "cycle": {"state": "running", "started_at": iso(at("00:32")), "finished_at": None, "energy_kwh": 0.42,
                      "cost": 1.81, "busy_since": iso(at("00:30")), "quiet_since": None, "last_energy": 101.2},
            "last": {"started": iso(at("17:38", YESTERDAY)), "finished": iso(at("19:20", YESTERDAY))},
            "power": [[iso(at("00:30") + timedelta(minutes=mm)), w] for mm, w in (
                (0, 4), (1.5, 1980), (8, 2010), (9, 320), (11, 180), (13, 390), (15, 160), (17, 350), (19, 210),
                (21, 380), (23, 170), (25, 400), (27, 230), (29, 360), (31, 190), (33, 310), (34, 1860), (38, 1840))]}}, {}, {}),
    }
    for a, (t, button, click) in ((autos[1], ("00:31", "Bottom right", "single")), (autos[3], ("00:50", "Bottom", "single"))):
        row = next(r for r in rows_of(a, HOUSE) if r.block == "button" and r.settings.get("button") == button)
        out[a.id] = RunState({row.id: {"at": iso(at(t)), "button": button, "click": click}}, {}, {})
    return out


def trip(t, d, s=None, m=None, ignored=False, did=""):
    return {"at": t if isinstance(t, datetime) else at(t), "dir": d, "s": s, "m": m, "ignored": ignored, "did": did}


def entries():
    E = lambda t, aid, area, what, why, s="", key=True, chain=(), day=DAY: Entry(  # noqa: E731
        at(t, day), aid, area, what, why, s, tuple(Link(*c) for c in chain), key)
    return [
        E("01:09", "staircase_lights", "Staircase", "Staircase · going down (5.5 s, 2.4 m)", "Stairs 10 %, Kitchen LED 40 % for 3 min",
          "Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later and 2.4 m away. It’s night, so the stairs and handrail went to 10 % and the Kitchen LED to 40 % for 3 min. Nobody is in the entryway, so it won’t stay on longer.",
          chain=(("sensor", "Hallway Motion Sensor", "01:09:12 · top"), ("sensor", "Staircase Down Motion Sensor", "01:09:18 · 2.4 m"),
                 ("blk", "Direction: down", "5.5 s, within 30 s"), ("cond", "Night", "from 23:00"), ("light", "Kitchen LED 40 %", "until 01:12"))),
        E("01:08", "hallway_light", "Hallway", "Hallway LED 10 %", "Someone seen · night", key=False),
        E("01:04", "toilet_fan", "Toilet", "Toilet LED turned off by hand", "Toilet fan clears the air · off at 01:19",
          "The fan was turned on by hand and the humidity didn’t rise, so it is clearing the air. The Toilet LED going off at 01:04 started its 15 min countdown; the light coming back on would make it wait.",
          chain=(("light", "Toilet LED", "off by hand 01:04"), ("cond", "Toilet fan", "on by hand · no rise"),
                 ("blk", "Clear the air", "15 min"), ("light", "Toilet fan off", "at 01:19"))),
        E("00:58", "wardrobe_light", "Wardrobe", "Wardrobe LED turned off by hand", "Left off until the wardrobe is empty for 60 s",
          "The Wardrobe LED was turned off by hand while someone was still seen there. A light turned off by hand stays off until the room has been empty for 60 s.",
          chain=(("light", "Wardrobe LED", "off by hand 00:58"), ("sensor", "Wardrobe Sensor", "someone there"),
                 ("blk", "Left off by hand", "until empty 60 s"))),
        E("00:55", "toilet_light", "Toilet", "Toilet LED 10 %", "Someone seen · night", key=False),
        E("00:52", "bath_fan", "Bathroom", "Bath fan on · humidity 51 → 63 % in 6 min", "51 % remembered · off at ≤ 56 % or 01:52",
          "Bathroom humidity rose from 51 % to 63 % in 6 min — more than 8 % within 10 min — so the fan came on. 51 % is remembered as “before”: the fan goes off at 56 % or at 01:52, whichever comes first.",
          chain=(("sensor", "Bathroom Temp Sensor", "51 → 63 % in 6 min"), ("blk", "Humidity baseline", "before = 51 %"),
                 ("light", "Bathroom fan on", "off ≤ 56 % or 01:52"))),
        E("00:50", "bathroom_switches", "Bathroom", "Inside bottom · single", "Bathroom LED 10 %", key=False),
        E("00:47", "staircase_lights", "Staircase", "Staircase · going up (2.5 s, 2.3 m)", "Stairs 10 %"),
        E("00:41", "wardrobe_light", "Wardrobe", "Wardrobe LED 5 %", "Someone seen · night", key=False),
        E("00:31", "staircase_down_switch", "Staircase", "Bottom right · single", "Staircase LED off"),
        E("00:00", "silent_battery_sensors", "House", "Bathroom Temp Sensor silent for 2 h", "Told Phone"),
        E("23:00", None, "House", "Night starts", "Settings · 23:00",
          "Night starts at 23:00, as set in Settings. Lights that come on from now use their night brightness.",
          key=False, chain=(("cond", "Night starts", "23:00"),), day=YESTERDAY),
        E("19:20", "washing_machine", "House", "Washing machine finished", "1 h 42 min · 0.9 kWh", day=YESTERDAY),
        E("07:30", "gentle_curtains", "Living Room", "Opened gently · 20 min", "8 moves, slow start", day=YESTERDAY),
    ]


class History:
    def __init__(self, items, trips_):
        self._items, self._trips = items, trips_

    def entries(self, start, end, automation_id=None):
        return [e for e in self._items if start <= e.at < end and automation_id in (None, e.automation_id)]

    def trips(self, automation_id, start, end):
        return [t for t in self._trips.get(automation_id, ()) if start <= t["at"] < end]


# What the helper hub would list: the washing machine's cycle and monthly energy, the tariff's,
# a power-cycle's status, a gentle cover, the health sensor (made-up ids).
MADE = [
    ("washing_machine", "cycle", "Washing machine cycle", "sensor.washing_machine_cycle", "running", None,
     "idle · running · finished, with started, finished, energy and cost", "Washing machine · Appliance cycle"),
    ("washing_machine", "monthly_day", "Washing machine monthly day", "sensor.washing_machine_monthly_day", "14.2", "kWh",
     "sensor", "Washing machine · by tariff zone"),
    ("washing_machine", "monthly_night", "Washing machine monthly night", "sensor.washing_machine_monthly_night", "6.8", "kWh",
     "sensor", "Washing machine · by tariff zone"),
    (None, "tariff", "Electricity tariff", "sensor.electricity_tariff", "night", None, "day · night", "Settings · Electricity tariff"),
    (None, "price", "Electricity price", "sensor.electricity_price", "4.32", "UAH/kWh", "sensor", "Settings · Electricity tariff"),
    (None, "problems", "Roomwise problems", "binary_sensor.roomwise_problems", "on", None, "binary sensor", "Roomwise"),
]


class Hub:
    """The helper hub's `made()`, as helpers.py answers it."""

    def made(self, automation_id=None):
        if automation_id is not None:
            return [{"key": k, "name": n, "id": i, "state": st, "sub": "sensor", "optional": True, "enabled": True,
                     "kinds": kinds, "unit": u} for a, k, n, i, st, u, kinds, _ in MADE if a == automation_id]
        return [{"name": n, "by": by, "id": i, "state": st, "sub": u or "", "automation_id": a}
                for a, k, n, i, st, u, kinds, by in MADE]


def coordinator(problems: bool):
    autos = automations()
    readings = states(problems)
    config = SimpleNamespace(house=HOUSE, automations={a.id: a for a in autos}, cover_ids={}, taken_ids={},
                             new_inputs={"staircase_lights": ["top_max_m"]}, tariff=TARIFF)  # the Staircase recipe gained it
    starts = {"day": HOUSE.day, "evening": HOUSE.evening, "night": HOUSE.night}
    room = lambda a: AREAS.get(a.area_id or "", "House")  # noqa: E731

    def ctx(now, a=None):
        return Ctx(now=now, period=periods.period_at(now, starts, sun_for, TZ), states=readings, house=HOUSE,
                   names=NAMES, area=room(a) if a else "", tz=TZ)

    trips_ = {"staircase_lights": [trip("01:09", "down", 5.5, 2.4, did="Stairs 10 %, Kitchen LED 40 % for 3 min"),
                                   trip("00:47", "up", 2.5, 2.3, did="Stairs 10 %"),
                                   trip("00:14", "near", None, 3.9, ignored=True, did="Ignored: farther than 2.6 m"),
                                   trip(at("22:46", YESTERDAY), "down", 8.8, 2.4, did="Stairs 30 %, Kitchen LED 60 %"),
                                   trip(at("22:41", YESTERDAY), "up", 2.7, 2.3, did="Stairs 30 %"),
                                   trip(at("22:39", YESTERDAY), "down", 24.5, 2.5, did="Stairs 30 %, Kitchen LED 60 % · a slow one"),
                                   trip(at("20:14", YESTERDAY), "near", None, 2.4, did="One end only · stairs lit 20 s")]}
    return SimpleNamespace(
        config=config, runtime=SimpleNamespace(runs=runs(autos)), failed={}, buttons_heard=True, helpers=Hub(),
        history=History(entries(), trips_), rows_of=lambda a: rows_of(a, HOUSE), ctx=ctx, area_name=room,
        entity_area=lambda e: "Kitchen" if e.startswith("light.kitchen") else None, sun_for=sun_for,
        known=lambda: Known(entities=frozenset(NAMES), blocks={k: b.outcomes for k, b in blocks.REGISTRY.items()},
                            can_see=lambda e: e.startswith("binary_sensor.")))


# What `roomwise/candidates` would list, by role: the made-up house's entities by domain.
ROLE_DOMAINS = {"light": ("light",), "presence": ("binary_sensor",), "distance": ("sensor",), "humidity": ("sensor",),
                "fan": ("switch", "fan"), "plug": ("switch",), "cover": ("cover",), "select": ("select",),
                "notify": ("notify",), "sensor": ("sensor", "binary_sensor"), "power": ("sensor",), "voltage": ("sensor",),
                "switch": ()}
ENTITY_AREA = {"stairs": "staircase", "bath": "bathroom", "mirror": "bathroom", "toilet": "toilet", "wardrobe": "wardrobe",
               "hallway": "hallway", "living": "living_room", "pantry": "pantry", "kitchen": "kitchen", "entryway": "entryway",
               "staircase": "staircase", "handrail": "staircase"}


def candidates() -> dict:
    def area(e):
        word = e.split(".", 1)[1].split("_")[0]
        return ENTITY_AREA.get(word)
    areas = sorted([{"area_id": k, "name": v} for k, v in {**AREAS, "kitchen": "Kitchen", "entryway": "Entryway"}.items()],
                   key=lambda a: a["name"])
    out = {}
    for role, domains in ROLE_DOMAINS.items():
        ents = [{"entity_id": e, "name": n, "area": area(e)} for e, n in NAMES.items() if e.split(".")[0] in domains
                and (role != "distance" or "Distance" in n)]
        devices = [{"device_id": "dev1", "name": "Staircase Down Switch", "topic": "zigbee2mqtt/Staircase Down Switch/action", "area": "staircase"},
                   {"device_id": "dev2", "name": "Bathroom Inside Switch", "topic": "zigbee2mqtt/Bathroom Inside Switch/action", "area": "bathroom"}] if role == "switch" else []
        out[role] = {"entities": sorted(ents, key=lambda x: x["entity_id"]), "areas": areas, "devices": devices}
    return out


def recipe_tiles(aside: bool = False) -> list:
    """`aside`: the Electricity tariff is on, so Tariff sync is not offered."""
    return [{"id": r.id, "name": r.name, "tile": [{"text": p.text, "cls": p.cls} for p in r.tile()],
             "fields": [{"key": f.key, "kind": f.kind, "default": f.default, "house_key": f.house_key} for f in r.fields]}
            for r in RECIPES.values() if not (aside and r.id == "tariff")]


def recipe_book(aside: bool = False) -> dict:
    """`roomwise/recipes`' My recipes and Library: every recipe the made-up house uses is in My
    recipes (as at the update to 0.2); the Staircase has a Library update waiting."""
    users: dict[str, list[str]] = {}
    for a in automations():
        if a.recipe is not None:
            users.setdefault(a.recipe.id, []).append(a.name)
    word = lambda n: f"used by {n} automation{'s' if n != 1 else ''}"  # noqa: E731
    own = sorted(a.name for a in automations() if a.recipe is None and a.made_from == "staircase")
    mine = [{"id": rid, "name": LIBRARY[rid].name, "sub": word(len(names)), "update": rid == "staircase", "used_by": names,
             "own_steps": own if rid == "staircase" else []}
            for rid, names in users.items()]
    # 0.2.1: one added from the Library and not used yet, so its row can be removed
    spare = next(rid for rid in sorted(LIBRARY) if rid not in users)
    mine.append({"id": spare, "name": LIBRARY[spare].name, "sub": "not used yet", "update": False, "used_by": []})
    # 0.3: `copy` is the My copy no automation uses yet (the spare): its row offers to make one
    library = [{"id": rid, "name": r.name, "sub": " ".join(p.text for p in words.tile(r)), "added": rid in users or rid == spare,
                "copy": spare if rid == spare else None}
               for rid, r in LIBRARY.items() if not (aside and rid == "tariff")]
    by_name = lambda x: x["name"].lower()  # noqa: E731
    return {"mine": sorted(mine, key=by_name), "library": sorted(library, key=by_name)}


# `recipe/get`'s update for the Staircase (made up: the Library's version 2 adds the top sensor's limit)
STAIRS_UPDATE = {
    "recipe_id": "staircase", "mine": 1, "library": 2,
    "changes": ["A new setting: Top sensor counts within, 1.5 m.", "The top sensor counts only within its distance."],
    "diff": ("--- staircase.yaml (yours)\n+++ staircase.yaml (Library)\n@@ -14,4 +14,7 @@\n"
             "   top_distance:     {type: sensor, label: Top sensor distance, optional: true, section: sensors}\n"
             "+  top_max_m:        {type: metres, default: 1.5, label: Top sensor counts within, section: sensors,\n"
             "+                     help: \"Farther is someone walking past upstairs, not going down.\"}\n"),
    "lost": [],
}

# `import/list`: a made-up Home Assistant's automations, as the canvas draws the list
IMPORT_ROWS = [
    {"ha_id": "1000000000001", "entity_id": "automation.hallway_motion_light", "alias": "Hallway motion light", "area_id": "hallway",
     "becomes": "recipe", "recipe": "motion_light", "note": "blueprint: motion light · Hallway", "why": "",
     "preview": [{"text": "Someone seen → ", "cls": ""}, {"text": "Hallway LED", "cls": "k"}, {"text": " by time of day · off after ", "cls": ""}, {"text": "60 s", "cls": "k"}, {"text": " empty", "cls": ""}]},
    {"ha_id": "1000000000002", "entity_id": "automation.kitchen_switch", "alias": "Kitchen switch", "area_id": "kitchen",
     "becomes": "recipe", "recipe": "wall_switch", "note": "3 buttons · Kitchen", "why": "",
     "preview": [{"text": "Top: toggle ", "cls": ""}, {"text": "Kitchen LED", "cls": "k"}]},
    {"ha_id": "1000000000003", "entity_id": "automation.dryer_notify", "alias": "Dryer notify", "area_id": None,
     "becomes": "recipe", "recipe": "appliance", "note": "blueprint: appliance notify · Utility Room", "why": "",
     "preview": [{"text": "Dryer", "cls": "k"}, {"text": " finishes → tell ", "cls": ""}, {"text": "Phone", "cls": "k"}]},
    {"ha_id": "1000000000004", "entity_id": "automation.morning_blinds", "alias": "Morning blinds", "area_id": "living_room",
     "becomes": "own", "recipe": None, "note": "time 07:30 → cover open · Bedroom", "why": "",
     "preview": [{"text": "When at ", "cls": ""}, {"text": "07:30", "cls": "k"}, {"text": " → ", "cls": ""}, {"text": "Bedroom Blinds", "cls": "k"}, {"text": " open", "cls": ""}]},
    {"ha_id": "1000000000005", "entity_id": "automation.staircase_down_light", "alias": "Staircase Down Light", "area_id": "staircase",
     "becomes": "already", "recipe": None, "note": "imported on 12 Dec as “Staircase”", "why": "", "preview": []},
    {"ha_id": "1000000000006", "entity_id": "automation.garage_fan", "alias": "Garage fan", "area_id": None,
     "becomes": "unreadable", "recipe": None, "note": "", "why": "a template condition Roomwise can’t read", "preview": []},
]
def recipe_get(rid: str = "staircase") -> dict:
    """`recipe/get` for one of My recipes, as websocket.py answers it (the Library's file as a My copy,
    its Settings, Steps and Words tabs, the preview with the made-up Staircase lights' settings)."""
    from dataclasses import asdict

    from custom_components.roomwise.model import row_to_dict
    from custom_components.roomwise.recipe_book import copy_text
    from custom_components.roomwise.recipes import edit, effective_form
    from custom_components.roomwise.recipes.compile import template_rows
    from custom_components.roomwise.recipes.fileformat import form_sections, parse

    text = copy_text(LIBRARY[rid])
    r = parse(text, rid)[0]
    users = [a for a in automations() if a.recipe is not None and a.recipe.id == rid]
    preview = [{"text": p.text, "cls": p.cls} for p in words.does(r, effective_form(users[0], HOUSE), NAMES)] if users else []
    return {
        "file": f"roomwise/recipes/{rid}.yaml", "text": text, "problems": [],
        "sections": [{"key": sec.key, "title": sec.title, "sub": sec.sub, "inputs": [i.key for i in inputs]}
                     for sec, inputs in form_sections(r)],
        "inputs": [{**asdict(i), "options": list(i.options)} for i in r.inputs],
        "template_steps": [row_to_dict(x) for x in template_rows(r)],
        "steps": edit.worded_steps(r), "labels": edit.labels(r), "model": edit.model_of(r), "words": dict(r.words),
        "preview": preview, "preview_of": users[0].name if users else None,
        "used_by": [a.name for a in users], "update": STAIRS_UPDATE if rid == "staircase" else None,
    }


# The File tab's editor as the canvas draws it ("Recipe · File · editing"): line 8 has the problem,
# the cursor is after `$to` on line 12.
EDITOR_TEXT = """\
recipe: staircase
name: Staircase
inputs:
  bottom:     { type: motion sensor, label: Bottom of the stairs }
  top:        { type: motion sensor, label: Top of the stairs }
  top_max:    { type: metres, default: 1.5 }
  lights:     { type: lights }
  down_for:   { type: minuets, default: 3 }

steps:
  - when:
      - { sensor: $top, within: $to }
  - if: { period: [evening, night] }
"""


def editor() -> dict:
    """recipe/check and recipe/complete for the drawn text, as websocket.py answers them."""
    from custom_components.roomwise.recipes.fileformat import complete, parse

    line = EDITOR_TEXT.split("\n")[11]
    col = line.rindex("$to") + 3
    return {"text": EDITOR_TEXT, "line": 12, "col": col,
            "problems": [{"line": x.line, "text": x.text, "suggestion": x.suggestion, "severity": x.severity}
                         for x in parse(EDITOR_TEXT, "staircase")[1]],
            "suggestions": [{"text": x.text, "detail": x.detail} for x in complete(EDITOR_TEXT, 12, col)]}


# ---- 0.3: Blocks ---------------------------------------------------------------------------------

BLOCK_UPDATE = {
    "block_id": "cycle_states", "mine": 1, "library": 2,
    "changes": ["A new setting: Ignore a restart within, 5 min.", "A way out of finished: a restart after the lockout."],
    "diff": ("--- cycle_states.yaml (yours)\n+++ cycle_states.yaml (Library)\n@@ -12,3 +12,5 @@\n"
             "   finished_min: {type: minutes, default: 60, label: Shows “finished” for}\n"
             "+  lockout_min:  {type: minutes, default: 5, label: Ignore a restart within}\n"),
    "lost": [],
}
# a block file with a problem, as the File tab's editor draws it ("Block · File · editing")
BLOCK_EDITOR_TEXT = """\
block: door_chime
name: Door chime
kind: states
inputs:
  door: {type: sensor, label: Door}
outputs: [rang]
remember: {}
start: idle
states:
  idle:
    on:
      - {when: {sensor: $door, to: "on"}, go: ringing, give: rang}
  ringing:
    on:
      - {when: {sensor: $door, to: "off"}, go: runing}
"""


def blocks_book() -> dict:
    """`roomwise/blocks`: My blocks (the Lights for a while block used by a recipe, the appliance cycle copy with a
    Library update waiting) and the Library, as websocket.py builds them."""
    from custom_components.roomwise import recipes as r
    from custom_components.roomwise.websocket import _block_kind_words
    r.ensure_block_library()
    lib = r.BLOCK_LIBRARY
    mine = [
        {"id": "cycle_states", "name": lib["cycle_states"].name, "kind": "states", "sub": "not used yet",
         "used_by": {"recipes": [], "blocks": [], "automations": []}, "update": True},
        {"id": "light_for_a_while", "name": lib["light_for_a_while"].name, "kind": "steps", "sub": "used by 1 recipe",
         "used_by": {"recipes": ["Stair lights"], "blocks": [], "automations": ["Hall light"]}, "update": False},
    ]
    library = [{"id": bid, "name": b.name, "kind": b.kind, "sub": _block_kind_words(b), "added": True, "copy": None}
               for bid, b in sorted(lib.items(), key=lambda x: x[1].name.lower())]
    library.append({"id": "door_chime", "name": "Door chime", "kind": "states", "sub": "States idle and ringing · gives rang",
                    "added": False, "copy": None})
    return {"mine": mine, "library": sorted(library, key=lambda x: x["name"].lower())}


def block_get(bid: str) -> dict:
    """`block/get` for one of My blocks, as websocket.py answers it."""
    from custom_components.roomwise import recipes as r
    from custom_components.roomwise.websocket import _block_tabs
    r.ensure_block_library()
    b = r.BLOCK_LIBRARY[bid]
    used = next(x["used_by"] for x in blocks_book()["mine"] if x["id"] == bid)
    return {"file": f"roomwise/blocks/{bid}.yaml", "text": b.text, "problems": [], **_block_tabs(b), "used_by": used,
            "update": BLOCK_UPDATE if bid == "cycle_states" else None}


def block_editor() -> dict:
    """block/check and block/complete for the drawn text, as websocket.py answers them."""
    from custom_components.roomwise.recipes.blockfile import complete_block, parse_block
    _, problems = parse_block(BLOCK_EDITOR_TEXT, "door_chime")
    line = BLOCK_EDITOR_TEXT.split("\n")[15]
    col = len(line.rstrip())
    return {"text": BLOCK_EDITOR_TEXT, "line": 16, "col": col,
            "problems": [{"line": x.line, "text": x.text, "suggestion": x.suggestion, "severity": x.severity} for x in problems],
            "suggestions": [{"text": x.text, "detail": x.detail} for x in complete_block(BLOCK_EDITOR_TEXT, 16, col)]}


IMPORT_LINE = "34 automations in Home Assistant · 29 Roomwise can read · 3 already in Roomwise"


# What `switch/buttons` would read from each made-up switch: four buttons, single and double.
BUTTONS = {dev: {"topic": f"zigbee2mqtt/{name}/action", "buttons": [
    {"button": b, "click": c, "payload": f"{b.lower().replace(' ', '_')}_{c}", "label": f"{b} · {c}"}
    for b in labels for c in ("single", "double")]}
    for dev, name, labels in (("dev1", "Staircase Down Switch", ("Top left", "Top right", "Bottom left", "Bottom right")),
                              ("dev2", "Bathroom Inside Switch", ("Top", "Bottom", "Right")))}


# Settings › Electricity tariff: two zones, two meters, replacing the old Tariff automation.
TARIFF = Tariff(True, (Zone("Night", 4.32, every_day=(("23:00", "07:00"),), id="z1"), Zone("Day", 7.20, rest=True, id="z2")),
                ("select.washing_machine_monthly", "select.drying_machine_monthly"), "UAH",
                (Replaced("automation", "automation.electricity_tariff", "Electricity Tariff"),))
METER_NAMES = {"select.washing_machine_monthly": "Washing Machine Monthly", "select.drying_machine_monthly": "Drying Machine Monthly"}


def tariff_view() -> dict:
    """tariff/get, as electricity.py answers it."""
    t, z = TARIFF, zone_at(NOW, TARIFF.zones, TZ)
    nxt = next_change(NOW, t.zones, TZ)
    after = zone_at(nxt, t.zones, TZ)
    begin = NOW.astimezone(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    return {"tariff": t.to_dict(),
            "now": {"zone": z.name, "price": z.price, "until": nxt.astimezone(TZ).strftime("%H:%M"), "next": after.name, "next_price": after.price},
            "zone_words": [zone_words(x) for x in t.zones], "check": check(t.zones),
            "now_pct": (NOW - begin).total_seconds() / 864, "night": night_zone(t.zones).name, "meter_names": METER_NAMES,
            "bars": bars(NOW.astimezone(TZ).date(), t.zones, TZ), "problems": [],
            "entities": [{"key": "zone", "name": "Electricity tariff", "id": "sensor.electricity_tariff", "state": "night"},
                         {"key": "price", "name": "Electricity price", "id": "sensor.electricity_price", "state": "4.32"},
                         {"key": "night", "name": "Night tariff", "id": "binary_sensor.night_tariff", "state": "on"}]}


# Settings › Made by Roomwise and No longer used, as the canvas lists them (made-up ids).
MADE_BY = [
    ("Washing machine cycle", "Washing machine", "sensor.washing_machine_cycle", "running", "sensor · House"),
    ("Washing machine monthly night", "Washing machine", "sensor.washing_machine_monthly_night", "6.8", "sensor · House"),
    ("Electricity tariff", "Roomwise", "sensor.electricity_tariff", "night", "sensor · House"),
    ("Electricity price", "Roomwise", "sensor.electricity_price", "4.32", "sensor · House"),
    ("Boiler plug recovery", "Boiler plug", "sensor.boiler_plug_recovery", "watching", "sensor · Utility"),
    ("Roomwise problems", "Roomwise", "binary_sensor.roomwise_problems", "off", "binary sensor · House"),
]
UNUSED = [
    ("input_boolean.kitchen_led_helper", "Kitchen LED helper", "the old motion light’s “turned off by hand” memory · Roomwise remembers it now", "input_boolean/delete"),
    ("input_boolean.boiler_recovery_in_progress", "Boiler recovery in progress", "the old power-cycle automation’s memory", "input_boolean/delete"),
    ("counter.boiler_recovery_attempts", "Boiler recovery attempts", "the old power-cycle automation’s counter", "counter/delete"),
    ("input_number.electricity_price_day", "Electricity price day", "now a zone price in Settings › Electricity tariff", "input_number/delete"),
]
ENGINE = {"paused": False, "catch_up_min": 30, "gone_after_min": 10, "keep_days": 14, "notify_targets": ["notify.phone", "persistent"]}


def main() -> None:
    co = coordinator(problems=True)
    data = {**build_data(co, NOW), "house": HOUSE.to_dict()}
    quiet = build_data(coordinator(problems=False), NOW)
    details = {aid: automation_detail(co, aid, NOW) for aid in co.config.automations}
    every = entries()
    yaml_text = {}
    for aid in ("staircase_lights", "landing_stairs", "dryer_presence"):
        a = co.config.automations[aid]
        rows = rows_of(a, HOUSE)
        yaml_text[aid] = {"text": automation_yaml.dump(a.recipe.id, a.recipe.form, None) if a.recipe else automation_yaml.dump(None, None, a.rows),
                          "steps": automation_yaml.dump(a.recipe.id, a.recipe.form, rows) if a.recipe else None}
    act = {k: {"days": days(every, NOW, TZ, k == "all"), "foot": foot(every, k == "all")} for k in ("key", "all")}
    blob = json.dumps({"activity": act, "data": data, "no_problems": quiet["problems"], "details": details, "recipes": recipe_tiles(True), "book": recipe_book(True),
                       "recipes_tariff_off": recipe_tiles(), "book_tariff_off": recipe_book(),
                       "stairs_update": STAIRS_UPDATE, "import_rows": IMPORT_ROWS, "import_line": IMPORT_LINE,
                       "recipe_get": {rid: recipe_get(rid) for rid in ("staircase", "fan")}, "editor": editor(),
                       "yaml": yaml_text, "blocks": blocks_book(), "block_get": {b: block_get(b) for b in ("light_for_a_while", "cycle_states")},
                       "block_editor": block_editor(),
                       "candidates": candidates(), "buttons": BUTTONS, "tariff": tariff_view(), "engine": ENGINE,
                       "made": [{"name": n, "by": b, "id": i, "state": st, "sub": sub, "automation_id": None} for n, b, i, st, sub in MADE_BY],
                       "unused": [{"id": i, "name": n, "why": w, "deletable": True, "how": h, "target_id": i.split(".")[1]} for i, n, w, h in UNUSED],
                       "house": {"house": HOUSE.to_dict(), "lights": {"light.kitchen_led": {"steps": [10, 50, 100]}}}},
                      ensure_ascii=False, indent=1, default=str)
    out = Path(__file__).with_name("fixture.js")
    out.write_text(
        "// A stand-in Home Assistant for tools/preview/preview.mjs. The data below is written by\n"
        "// tools/preview/make_fixture.py with view.py from a made-up house; do not edit it by hand.\n"
        "// window.PREVIEW_PROBLEMS = \"None\" leaves the problems out.\n"
        f"window.RW_FIXTURE = {blob};\n"
        + FIXTURE_HASS, encoding="utf-8")
    print(f"wrote {out}")


FIXTURE_HASS = """(() => {
  const F = window.RW_FIXTURE;
  const data = window.PREVIEW_PROBLEMS === "None" ? { ...F.data, problems: F.no_problems } : F.data;
  window.PREVIEW_CALLS = [];
  // the Electricity tariff off: Tariff sync is offered again and its automation says nothing
  const off = !!window.PREVIEW?.tariffOff;
  if (off) for (const g of data.areas) for (const c of g.cards) c.replaced = "";
  const answers = {
    "roomwise/automation/get": (m) => ({ ...F.details[m.automation_id], ...(off ? { replaced: "" } : {}), can_import: true }),
    "roomwise/automation/quick": () => ({ ok: true }),
    "roomwise/automation/enable": () => ({ ok: true }),
    "roomwise/automation/disable": () => ({ ok: true }),
    "roomwise/automation/save": () => ({ ok: true }),
    "roomwise/automation/dump": (m) => ({ text: m.steps ? F.yaml[m.automation_id].steps : F.yaml[m.automation_id].text, follows: F.details[m.automation_id].recipe_id }),
    "roomwise/automation/load": (m) => {
      const at = m.text.split("\\n").findIndex((l) => /colour:/.test(l));
      return at >= 0 ? { problems: [{ line: at + 1, text: "“colour” is not something a step has. It has: id, kind, triggers, condition, action, block, settings, branches.", suggestion: null, severity: "error" }] }
        : m.dry ? { problems: [] } : { ok: true };
    },
    // asked without its settings, an automation made own before 0.3.3 answers as the server does: the settings it could not read back
    "roomwise/automation/follow": (m) => (m.form || m.automation_id !== "landing_stairs" ? { ok: true }
      : { stored: false, recipe_id: "staircase", form: {}, missing: ["lights"] }),
    "roomwise/automation/delete": () => ({ ok: true, ids: [] }),
    "roomwise/automation/create": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/recipes": () => (off ? { tiles: F.recipes_tariff_off, ...F.book_tariff_off } : { tiles: F.recipes, ...F.book }),
    // overlaps: only a range starting at 06:00 meets the Night zone (23:00–07:00), as the server would say
    "roomwise/tariff/check": (m) => ({ overlaps: m.zones.some((z) => (z.every_day || []).some((r) => r[0] === "06:00"))
      ? ["Night and " + m.zones[m.zones.length - 1].name + " both cover 06:00–07:00 on every day. Every minute belongs to one zone."] : [] }),
    "roomwise/recipe/add": (m) => ({ id: m.recipe_id }),
    "roomwise/recipe/remove": (m) => {
      const r = F.book.mine.find((x) => x.id === m.recipe_id);
      return m.confirm ? { ok: true } : { confirm: `Remove ‘${r.name}’ from My recipes? Its file is deleted. A Library recipe can be added again.`, used: r.used_by };
    },
    "roomwise/recipe/get": (m) => F.recipe_get[m.recipe_id] || F.recipe_get.staircase,
    "roomwise/recipe/dump": (m) => { const r = F.recipe_get[m.recipe_id] || F.recipe_get.staircase; return { ...r, model: m.model }; },
    "roomwise/recipe/save": (m) => (m.confirm ? { ok: true } : { confirm: "Save Staircase? 1 automation uses it: Staircase lights. It gets the new setting at its default, 1.5 m, and keeps everything you set before.", count: 1, button: "Save and update 1 automation" }),
    "roomwise/recipe/check": (m) => (m.text === F.editor.text ? { problems: F.editor.problems } : { problems: [] }),
    "roomwise/recipe/complete": (m) => (/\\$\\w*$/.test(m.text.split("\\n")[m.line - 1].slice(0, m.col)) ? { suggestions: F.editor.suggestions } : { suggestions: [] }),
    "roomwise/blocks": () => F.blocks,
    "roomwise/block/get": (m) => F.block_get[m.block_id] || F.block_get.light_for_a_while,
    "roomwise/block/add": (m) => ({ id: m.block_id }),
    "roomwise/block/new": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/block/remove": (m) => {
      const r = F.blocks.mine.find((x) => x.id === m.block_id);
      return m.confirm ? { ok: true } : { confirm: `Remove ‘${r.name}’ from My blocks? Its file is deleted. A Library block can be added again.`, used: [], refusal: null };
    },
    "roomwise/block/update": () => ({ ok: true }),
    "roomwise/block/check": (m) => (m.text === F.block_editor.text ? { problems: F.block_editor.problems } : { ...(F.block_get[m.block_id] || {}), text: undefined, problems: [] }),
    "roomwise/block/complete": (m) => (/\\$\\w*$|go:\\s*\\w*$/.test(m.text.split("\\n")[m.line - 1].slice(0, m.col)) ? { suggestions: F.block_editor.suggestions } : { suggestions: [] }),
    "roomwise/block/save": (m) => (m.confirm ? { ok: true, changed: [], problems: [] } : { confirm: "Save Lights for a while? 1 automation uses it: Hall light. It changes 1 automation: Hall light, through the recipe Stair lights. It keeps its settings.", used: ["Hall light"], count: 1, button: "Save and update 1 automation" }),
    "roomwise/recipe/new": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/recipe/update": () => ({ ok: true }),
    "roomwise/import/list": (m) => ({ line: F.import_line, rows: m.show === "all" ? F.import_rows : F.import_rows.filter((r) => r.becomes !== "already") }),
    "roomwise/import/run": (m) => ({ created: m.ids.map((_, i) => "imported_" + i) }),
    "roomwise/candidates": (m) => F.candidates[m.role],
    "roomwise/house/get": () => F.house,
    "roomwise/house/save": () => ({ ok: true }),
    "roomwise/tariff/get": () => F.tariff,
    "roomwise/tariff/save": () => ({ ok: true }),
    "roomwise/tariff/enable": () => ({ ok: true }),
    "roomwise/tariff/disable": () => ({ ok: true }),
    "roomwise/made": () => F.made,
    "roomwise/unused": () => F.unused,
    "roomwise/engine/get": () => ({ engine: F.engine }),
    "roomwise/engine/save": () => ({ ok: true }),
    "roomwise/lights/save": () => ({ ok: true }),
    "roomwise/switch/buttons": (m) => F.buttons[m.device_id],
    "roomwise/activity": (m) => (m.everything ? F.activity.all : F.activity.key),
    // steps/view: the drawn automations' words for rows they have; a new row a dashed stand-in
    "roomwise/steps/view": (m) => {
      const known = Object.values(F.details).flatMap((d) => d.steps || []);
      const KW = { when: ["WHEN", "kw when"], if: ["IF", "kw if"], then: ["THEN", "kw then"], block: ["BLOCK", "kw blk"] };
      const out = [], used = new Set();
      const walk = (rows, at) => rows.forEach((r) => {
        if (used.has(r.id)) return;
        const st = known.find((x) => x.ids.includes(r.id) && x.at === at);
        if (st) { st.ids.forEach((i) => used.add(i)); out.push(st); } else {
          used.add(r.id);
          const [kw, cls] = at ? [at.split("/").pop().replace(/_/g, " "), "kw br"] : KW[r.kind] || [r.kind, "kw if"];
          out.push({ kw, kw_cls: cls, parts: [{ text: (r.block || r.kind).replace(/_/g, " "), cls: "" }, { text: "…", cls: "chip ph" }], note: "", ind: !!at, ids: [r.id], at });
        }
        for (const [o, sub] of Object.entries(r.branches || {})) walk(sub, `${r.id}/${o}`);
      });
      walk(m.rows, "");
      return { steps: out };
    },
  };
  window.PREVIEW_HASS = {
    language: "en", themes: { darkMode: true }, user: { is_admin: true },
    config: { time_zone: "Europe/Kyiv" },
    connection: { addEventListener: () => {}, removeEventListener: () => {}, subscribeMessage: async (cb, msg) => {
      // switch/listen: a press on the wall a moment after the screen opens
      if (msg.type === "roomwise/switch/listen") { window.PREVIEW_CALLS.push(msg); setTimeout(() => cb({ button: "Top right", click: "single", at: "2026-12-10T23:10:00+00:00" }), 300); return () => {}; }
      window.__push = (patch) => cb({ ...data, ...(patch || {}) }); setTimeout(() => cb(data), 0); return () => {}; } },
    states: { "binary_sensor.roomwise_problems": { entity_id: "binary_sensor.roomwise_problems", state: "off", attributes: { count: 0 } } },
    callApi: async (method, path) => { window.PREVIEW_CALLS.push({ method, path }); return {}; },
    callWS: async (msg) => { window.PREVIEW_CALLS.push(msg); const a = answers[msg.type]; return typeof a === "function" ? a(msg) : a ?? {}; },
  };
})();
"""


if __name__ == "__main__":
    main()
