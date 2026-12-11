from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from custom_components.roomwise.periods import (
    PERIODS,
    Start,
    Sun,
    day_line,
    next_change,
    period_at,
    period_starts,
)

TZ = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc


def _local(day, hhmm):
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=TZ).astimezone(UTC)


def at(hhmm):
    return _local(date(2026, 3, 10), hhmm)


def june(hhmm):
    return _local(date(2026, 6, 15), hhmm)


def hm(dt):
    loc = dt.astimezone(TZ)
    text = loc.strftime("%H:%M")
    return "24:00" if text == "00:00" and loc.day != 10 and loc.month == 3 else text


def _sun(day, rise, sset):
    return Sun(_local(day, rise), _local(day, sset))


def SUN_FOR(day):
    return _sun(day, "07:58", "16:02")


SUN = SUN_FOR(date(2026, 3, 10))
JUNE_SUN = _sun(date(2026, 6, 15), "05:00", "21:30")
DRAWN = {"day": Start("sunrise"), "evening": Start("sunset"), "night": Start("fixed", "23:00")}


def sun_for(sun):
    """A sun_for callable returning the same clock times on every date."""

    def f(day):
        shift = day - sun.sunrise.astimezone(TZ).date()
        return Sun(sun.sunrise + shift, sun.sunset + shift)

    return f


def pa(now, starts, sun, tz):
    return period_at(now, starts, sun_for(sun), tz)


def test_periods_constant():
    assert PERIODS == ("day", "evening", "night")


def test_drawn_day():
    s = DRAWN
    assert [pa(at("01:10"), s, SUN, TZ), pa(at("12:00"), s, SUN, TZ),
            pa(at("17:00"), s, SUN, TZ), pa(at("23:30"), s, SUN, TZ)] == ["night", "day", "evening", "night"]
    assert [(x.period, hm(x.start), hm(x.end)) for x in day_line(at("01:10"), s, sun_for(SUN), TZ)] == [
        ("night", "00:00", "07:58"), ("day", "07:58", "16:02"), ("evening", "16:02", "23:00"), ("night", "23:00", "24:00")]


def test_evening_offset_past_night_start_night_wins():
    s = {"day": Start("fixed", "07:00"), "evening": Start("sunset", offset_min=130), "night": Start("fixed", "23:00")}
    assert pa(june("22:50"), s, JUNE_SUN, TZ) == "day"
    assert pa(june("23:20"), s, JUNE_SUN, TZ) == "night"
    assert pa(june("23:50"), s, JUNE_SUN, TZ) == "night"


def test_night_after_midnight():
    s = {"day": Start("fixed", "07:00"), "evening": Start("fixed", "18:00"), "night": Start("fixed", "00:30")}
    assert [pa(at(t), s, SUN, TZ) for t in ("23:50", "00:10", "00:40", "07:00")] == ["evening", "evening", "night", "day"]


def test_dst_repeated_hour():
    s = {"day": Start("fixed", "03:30"), "evening": Start("fixed", "18:00"), "night": Start("fixed", "23:00")}
    first_0330 = datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    second_0330 = datetime(2026, 10, 25, 1, 30, tzinfo=UTC)
    f = sun_for(SUN)
    assert period_at(first_0330 - timedelta(minutes=1), s, f, TZ) == "night"
    assert period_at(first_0330, s, f, TZ) == "day" and period_at(second_0330, s, f, TZ) == "day"
    assert next_change(datetime(2026, 10, 24, 23, 0, tzinfo=UTC), s, f, TZ) == first_0330
    line = day_line(first_0330, s, f, TZ)
    assert sum(((x.end - x.start) for x in line), timedelta()) == timedelta(hours=25)


def test_dst_forward_missing_time_is_first_valid_instant():
    # 2026-03-29: 03:00 -> 04:00 in Kyiv; 03:30 does not exist
    s = {"day": Start("fixed", "03:30"), "evening": Start("fixed", "18:00"), "night": Start("fixed", "23:00")}
    got = period_starts(date(2026, 3, 29), s, SUN_FOR(date(2026, 3, 29)), TZ)
    assert got["day"] == datetime(2026, 3, 29, 1, 0, tzinfo=UTC)  # 04:00 EEST


def test_round_trip_and_from_blueprint():
    assert Start.from_dict(Start("sunset", offset_min=130).to_dict()) == Start("sunset", offset_min=130)
    assert Start.from_blueprint({"active_choice": "Sunset", "Fixed time": "18:00:00", "Sunrise": 0, "Sunset": -90}) == Start("sunset", offset_min=-90)
    assert Start.from_blueprint({"active_choice": "Fixed time", "Fixed time": "18:00:00"}) == Start("fixed", "18:00")


def test_next_change():
    assert hm(next_change(at("17:00"), DRAWN, sun_for(SUN), TZ)) == "23:00"
