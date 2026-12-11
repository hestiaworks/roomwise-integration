from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from custom_components.roomwise.activity import Entry, days, entry_of, foot, today_key
from custom_components.roomwise.blocks.base import Link, LogLine
from custom_components.roomwise.model import Automation

TZ = ZoneInfo("Europe/Kyiv")
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
CHAIN = (
    Link("sensor", "Hallway Motion Sensor", "detected"),
    Link("sensor", "Staircase Down Motion Sensor", "detected"),
    Link("blk", "Direction: down", "down"),
    Link("cond", "Night", "yes"),
    Link("light", "Kitchen LED 40 %", "on"),
)


def e(at, what, key=True, chain=()):
    return Entry(at, "1000000000001", "Hallway", what, "why", "sentence", chain, key)


STAIRS_DOWN = e(NOW - timedelta(minutes=5), "Staircase · going down (5.5 s, 2.4 m)", chain=CHAIN)
HALLWAY_ROUTINE = e(NOW - timedelta(minutes=9), "Hallway light turned off", key=False)
NIGHT_STARTS = e(NOW - timedelta(minutes=20), "Night starts", key=False)
YESTERDAY_FAN = e(NOW - timedelta(days=1), "Fan on")


def test_what_mattered_hides_routine():
    d = days([STAIRS_DOWN, HALLWAY_ROUTINE, NIGHT_STARTS], NOW, TZ, everything=False)
    assert [r["what"] for r in d[0]["rows"]] == ["Staircase · going down (5.5 s, 2.4 m)"]
    assert foot([STAIRS_DOWN, HALLWAY_ROUTINE, NIGHT_STARTS], everything=False) == "2 routine entries left out · Everything shows them."
    assert foot([], everything=True) == "Everything, including time-of-day changes and ignored readings."


def test_days_grouping():
    assert [g["day"] for g in days([STAIRS_DOWN, YESTERDAY_FAN], NOW, TZ, everything=True)] == ["Today", "Yesterday"]


def test_older_day_label_and_local_time():
    old = e(datetime(2026, 12, 7, 8, 5, tzinfo=timezone.utc), "x")
    g = days([old], NOW, TZ, True)[0]
    assert g["day"] == "Mon 7 Dec" and g["rows"][0]["t"] == "10:05"


def test_chain_kept_in_order():
    row = days([STAIRS_DOWN], NOW, TZ, True)[0]["rows"][0]
    assert [c["name"] for c in row["chain"]] == ["Hallway Motion Sensor", "Staircase Down Motion Sensor", "Direction: down", "Night", "Kitchen LED 40 %"]


def test_today_key():
    rows, line = today_key([STAIRS_DOWN] * 9, NOW, TZ)
    assert len(rows) == 4 and line == "4 of 9 today"


def test_entry_round_trip():
    assert Entry.from_dict(STAIRS_DOWN.to_dict()) == STAIRS_DOWN


def test_entry_of_line():
    line = LogLine(NOW, "w", "y", "s", CHAIN, False)
    got = entry_of(line, Automation(id="1000000000001", name="A"), "Hallway")
    assert (got.automation_id, got.area, got.key, got.chain) == ("1000000000001", "Hallway", False, CHAIN)
