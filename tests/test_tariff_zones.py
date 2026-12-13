"""Electricity tariff rules (`tariff_zones.py`): zones, their edges, the DST day, the words."""

from datetime import UTC, date, datetime

import pytest

from custom_components.roomwise.model import Replaced
from custom_components.roomwise.tariff_zones import (
    Tariff,
    Zone,
    bars,
    check,
    next_change,
    night_zone,
    price_of,
    zone_at,
    zone_words,
)

from .blocktest import TZ, local, num_r, unavailable

HOUSE = (Zone("Night", 4.32, every_day=(("23:00", "07:00"),)), Zone("Day", 7.20, rest=True))


def test_the_house_two_zones():
    assert [zone_at(local(2026, 12, 12, h, 0), HOUSE, TZ).name for h in (1, 7, 22, 23)] == ["Night", "Day", "Day", "Night"]
    assert next_change(local(2026, 12, 12, 1, 0), HOUSE, TZ) == local(2026, 12, 12, 7, 0)
    assert next_change(local(2026, 12, 12, 7, 0), HOUSE, TZ) == local(2026, 12, 12, 23, 0)
    assert night_zone(HOUSE).name == "Night"


def test_across_midnight_and_weekend_switch():   # rule: a span belongs to the day type of the day it starts on
    z = (Zone("Cheap", 3, weekdays=(("23:00", "07:00"),), weekends=(("22:00", "09:00"),)), Zone("Normal", 6, rest=True))
    assert zone_at(local(2026, 12, 12, 8, 0), z, TZ).name == "Normal"     # Saturday 08:00: Friday's span ended at 07:00
    assert zone_at(local(2026, 12, 14, 8, 0), z, TZ).name == "Cheap"      # Monday 08:00: Sunday's weekend span runs to 09:00
    assert zone_at(local(2026, 12, 12, 22, 30), z, TZ).name == "Cheap"    # Saturday 22:30: the weekend span
    assert zone_at(local(2026, 12, 11, 22, 30), z, TZ).name == "Normal"   # Friday 22:30: the weekday span starts at 23:00
    assert next_change(local(2026, 12, 14, 8, 0), z, TZ) == local(2026, 12, 14, 9, 0)
    assert check(z) == []


def test_overlap_and_gap_words():
    assert check((Zone("Night", 4, every_day=(("23:00", "07:00"),)), Zone("Peak", 9, every_day=(("22:30", "23:30"),)), Zone("Day", 7, rest=True))) == [
        "Night and Peak both cover 23:00–23:30 on every day. Every minute belongs to one zone."]
    assert check((Zone("Night", 4, every_day=(("23:00", "07:00"),)),)) == [
        "Nothing covers 07:00–23:00 on every day. Every minute belongs to one zone; “the rest of the time” fills gaps."]


def test_overlap_and_gap_on_one_day_type():
    z = (Zone("Night", 4, weekdays=(("23:00", "07:00"),), weekends=(("23:00", "07:00"),)),
         Zone("Peak", 9, weekdays=(("22:30", "23:30"),), weekends=(("09:00", "12:00"),)),
         Zone("Day", 7, weekdays=(("07:00", "22:30"),), weekends=(("12:00", "23:00"),)))
    assert check(z) == ["Night and Peak both cover 23:00–23:30 on weekdays. Every minute belongs to one zone.",
                        "Nothing covers 07:00–09:00 on weekends. Every minute belongs to one zone; "
                        "“the rest of the time” fills gaps."]


def test_names_and_the_rest_of_the_time():
    assert check((Zone("Night", 4, every_day=(("23:00", "07:00"),)), Zone("night", 5, rest=True))) == [
        "Each zone needs its own name."]
    assert check((Zone(" ", 4, rest=True),)) == ["Each zone needs its own name."]
    assert check((Zone("A", 1, rest=True), Zone("B", 2, rest=True))) == ["Only one zone can be “the rest of the time”."]
    assert check((Zone("Night", 4, every_day=(("23:00", "7"),)), Zone("Day", 7, rest=True))) == [
        "Night: a time is written as 23:00."]


def test_three_zones_any_region():
    z = (Zone("Night", 2, every_day=(("23:00", "07:00"),)), Zone("Peak", 9, every_day=(("08:00", "11:00"), ("20:00", "22:00"))), Zone("Day", 5, rest=True))
    assert check(z) == [] and night_zone(z) is None
    assert [zone_at(local(2026, 12, 12, h, 0), z, TZ).name for h in (6, 7, 8, 12, 21, 23)] == [
        "Night", "Day", "Peak", "Day", "Peak", "Night"]


def test_two_zones_without_a_night_the_cheaper():
    assert night_zone((Zone("Low", 2, every_day=(("00:00", "06:00"),)), Zone("High", 5, rest=True))).name == "Low"
    assert night_zone((Zone("Low", "sensor.low", every_day=(("00:00", "06:00"),)), Zone("High", 5, rest=True))) is None


def test_dst_day_has_25_hours():
    day = bars(date(2026, 10, 25), HOUSE, TZ)
    assert sum(b["width"] for b in day) == pytest.approx(100)
    assert [b["zone"] for b in day] == ["Night", "Day", "Night"]
    assert day[0]["width"] == pytest.approx(8 / 25 * 100) and day[2]["left"] == pytest.approx(24 / 25 * 100)
    assert zone_at(datetime(2026, 10, 25, 3, 30, tzinfo=UTC), HOUSE, TZ).name == "Night"


def test_bars_on_an_ordinary_day():
    assert bars(date(2026, 12, 12), HOUSE, TZ) == [
        {"zone": "Night", "left": 0.0, "width": pytest.approx(7 / 24 * 100)},
        {"zone": "Day", "left": pytest.approx(7 / 24 * 100), "width": pytest.approx(16 / 24 * 100)},
        {"zone": "Night", "left": pytest.approx(23 / 24 * 100), "width": pytest.approx(1 / 24 * 100)}]


def test_price_from_sensor_or_number():
    assert price_of(Zone("Day", "sensor.price_day", rest=True), {"sensor.price_day": num_r(7.5, "UAH/kWh")}) == 7.5
    assert price_of(Zone("Day", "sensor.price_day", rest=True), {"sensor.price_day": unavailable()}) is None
    assert price_of(Zone("Day", "sensor.price_day", rest=True), {}) is None
    assert price_of(Zone("Night", 4.32), {}) == 4.32 and price_of(Zone("Night"), {}) is None


def test_zone_words():
    assert zone_words(HOUSE[0]) == "every day 23:00–07:00"
    assert zone_words(HOUSE[1]) == "every day, the rest of the time"
    assert zone_words(Zone("Peak", 9, weekdays=(("08:00", "11:00"), ("20:00", "22:00")), weekends=(("09:00", "12:00"),))) == \
        "weekdays 08:00–11:00, 20:00–22:00 · weekends 09:00–12:00"


def test_no_zones_no_zone():
    assert zone_at(local(2026, 12, 12, 1, 0), (), TZ) is None and next_change(local(2026, 12, 12, 1, 0), (), TZ) is None


def test_tariff_round_trip():
    t = Tariff(True, HOUSE, ("select.washer_monthly",), "UAH",
               (Replaced("automation", "automation.electricity_tariff_switch", "Electricity Tariff Switch"),))
    assert Tariff.from_dict(t.to_dict()) == t
    assert Tariff.from_dict({}) == Tariff()
    assert t.to_dict()["zones"][0] == {"name": "Night", "price": 4.32, "every_day": [["23:00", "07:00"]],
                                       "weekdays": [], "weekends": [], "rest": False}


# --- Engine M2: edges inside the hour a DST change skips or repeats ---------------------------------

BERLIN = __import__("zoneinfo").ZoneInfo("Europe/Berlin")
HALF_PAST_TWO = (Zone("Night", 4.0, every_day=(("02:30", "07:00"),)), Zone("Day", 7.0, rest=True))


def _utc(*a) -> datetime:
    return datetime(*a, tzinfo=UTC)


def test_an_edge_in_the_skipped_hour_changes_when_the_clock_jumps_past_it():
    # 2027-03-28: 02:00 CET jumps to 03:00 CEST; 02:30 never happens, so the night starts at 03:00
    assert next_change(_utc(2027, 3, 28, 0, 0), HALF_PAST_TWO, BERLIN) == _utc(2027, 3, 28, 1, 0)


def test_an_edge_in_the_repeated_hour_flips_each_time_the_clock_reads_it():
    # 2027-10-31: 03:00 CEST goes back to 02:00 CET; 02:30 comes twice
    chain, at = [], _utc(2027, 10, 31, 0, 0)
    for _ in range(4):
        at = next_change(at, HALF_PAST_TWO, BERLIN)
        chain.append((at, zone_at(at, HALF_PAST_TWO, BERLIN).name))
    assert chain == [(_utc(2027, 10, 31, 0, 30), "Night"), (_utc(2027, 10, 31, 1, 0), "Day"),
                     (_utc(2027, 10, 31, 1, 30), "Night"), (_utc(2027, 10, 31, 6, 0), "Day")]


# --- 0.3: a zone keeps an id, so a rename is a rename whatever its place ----------------------------

def test_a_zone_id_goes_through_the_store_and_is_left_out_when_empty():
    z = Zone("Night", 4.0, every_day=(("23:00", "07:00"),), id="z2")
    assert Zone.from_dict(z.to_dict()) == z and z.to_dict()["id"] == "z2"
    assert "id" not in Zone("Day", 7.0, rest=True).to_dict()


def test_zones_without_ids_are_given_the_next_ones():
    from custom_components.roomwise.tariff_zones import with_ids
    zones = (Zone("A", 1.0, id="z3"), Zone("B", 2.0), Zone("C", 3.0, rest=True))
    assert [z.id for z in with_ids(zones)] == ["z3", "z4", "z5"]
    assert [z.id for z in with_ids(zones[1:], taken=("z1", "z7"))] == ["z8", "z9"]


def test_overlaps_are_the_check_words_for_two_zones_covering_one_minute():
    from custom_components.roomwise.tariff_zones import Zone, overlaps

    night = Zone("Night", 1, every_day=(("23:00", "07:00"),))
    peak = Zone("Peak", 2, every_day=(("06:00", "08:00"),))
    assert overlaps((night, peak)) == ["Night and Peak both cover 06:00–07:00 on every day. Every minute belongs to one zone."]
    # a gap is not an overlap; the page says it when it is saved
    assert overlaps((night, Zone("Day", 2, every_day=(("08:00", "20:00"),)))) == []
