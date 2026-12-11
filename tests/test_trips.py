"""Trips: the staircase's calibration view (summary, what-if, dots, table)."""

from custom_components.roomwise.trips import calibration_line, dots, rows, summary, what_if

from .blocktest import T0, TZ, m, s

NOW = T0 + m(30)  # 01:30


def _trip(at, dir_, s_=None, m_=None, ignored=False, did=""):
    return {"at": at, "dir": dir_, "s": s_, "m": m_, "ignored": ignored, "did": did}


_UPS = [(2.5, 2.3), (3.1, 2.1), (3.4, 1.9), (4.0, 2.4), (4.2, 2.2), (4.8, 2.3), (5.0, 2.5),
        (5.5, 1.8), (6.0, 2.0), (6.3, 2.4), (7.1, 2.2), (7.5, 2.6), (8.0, 2.3), (4.4, None)]
_DOWNS = [(4.0, 2.4), (4.5, 2.2), (5.0, 2.3), (5.2, None), (5.5, 2.4), (6.0, 2.1), (6.5, 2.5),
          (7.0, 2.2), (7.5, 2.4), (8.0, 2.0), (9.0, 2.3), (10.0, 2.4), (11.0, 2.2), (12.0, 2.5),
          (6.2, 2.3), (18.0, 2.4), (22.0, 2.1)]
_NEAR = [(2.2, False), (2.5, False), *((None, False),) * 7, (2.9, True), (3.1, True), (3.4, True),
         (3.9, True), (4.2, True)]

# The evening drawn on the Trips tab: 14 up, 17 down, 9 at one end only (2 at the bottom,
# 7 at the top), 5 walk-pasts ignored; two slow trips down (18 s, 22 s); two older trips.
DRAWN_TRIPS = (
    [_trip(NOW - m(20 * i + 3), "up", gap, d) for i, (gap, d) in enumerate(_UPS)]
    + [_trip(NOW - m(20 * i + 11), "down", gap, d) for i, (gap, d) in enumerate(_DOWNS)]
    + [_trip(NOW - m(25 * i + 7), "near", None, d, ign) for i, (d, ign) in enumerate(_NEAR)]
    + [_trip(NOW - m(60 * 25), "up", 3.0, 2.0), _trip(NOW - m(60 * 30), "down", 5.0, 2.3)]
)


def test_calibration_line():
    assert calibration_line(DRAWN_TRIPS, 30, 2.6) == "With 2.6 m at the bottom: no trip missed, 5 of 7 walk-pasts ignored. At a 15 s window, 2 trips would be missed."
    assert summary(DRAWN_TRIPS, NOW) == "14 up, 17 down, 9 at one end only"


def test_what_if():
    assert what_if(DRAWN_TRIPS, 30, 2.6) == {"missed": 0, "walk_pasts": 7, "ignored": 5}
    assert what_if(DRAWN_TRIPS, 15, 2.6) == {"missed": 2, "walk_pasts": 7, "ignored": 5}
    # a tighter limit misses the trips up that came in farther than it (down trips are never filtered)
    assert what_if(DRAWN_TRIPS, 30, 2.3) == {"missed": 4, "walk_pasts": 7, "ignored": 6}
    assert what_if(DRAWN_TRIPS, 30, None) == {"missed": 0, "walk_pasts": 7, "ignored": 0}
    assert what_if(DRAWN_TRIPS, 30, 0) == {"missed": 0, "walk_pasts": 7, "ignored": 0}


def test_calibration_line_variants():
    assert calibration_line(DRAWN_TRIPS, 40, 2.6) == "With 2.6 m at the bottom: no trip missed, 5 of 7 walk-pasts ignored. At a 20 s window, 1 trip would be missed."
    assert calibration_line(DRAWN_TRIPS, 20, 2.6) == "With 2.6 m at the bottom: 1 trip missed, 5 of 7 walk-pasts ignored. At a 10 s window, 4 trips would be missed."
    assert calibration_line(DRAWN_TRIPS, 60, None) == "With no limit at the bottom: no trip missed, 0 of 7 walk-pasts ignored."
    assert calibration_line(DRAWN_TRIPS, 30, 2.3) == "With 2.3 m at the bottom: 4 trips missed, 6 of 7 walk-pasts ignored. At a 15 s window, 6 trips would be missed."
    assert calibration_line([], 30, 2.6) == "With 2.6 m at the bottom: no trip missed, no walk-pasts."


def test_summary_counts_the_last_hours_only():
    assert summary(DRAWN_TRIPS, NOW, hours=1) == "3 up, 3 down, 3 at one end only"
    assert summary(DRAWN_TRIPS, NOW + m(60 * 48)) == "No trips in 24 h"
    assert summary([_trip(NOW, "up", 3.0, 2.0)], NOW) == "1 up, 0 down, 0 at one end only"


def test_dots_place_each_passage_against_the_window():
    d = dots([_trip(NOW, "up", 2.5, 2.3), _trip(NOW, "down", 12.0, 2.4), _trip(NOW, "near", None, 2.2),
              _trip(NOW, "down", 45.0, 2.4)], 30)
    assert d == [{"cls": "cd-dot up", "style": "left:8.3%"}, {"cls": "cd-dot down", "style": "left:40.0%"},
                 {"cls": "cd-dot down", "style": "left:100.0%"}]


def test_rows_as_drawn_newest_first():
    r = rows([_trip(T0, "up", 4.8, 2.3, did="Going up"),
              _trip(T0 + s(90), "down", 5.5, None, did="Going down"),
              _trip(T0 + s(200), "near", None, 3.9, True, "Ignored: farther than 2.6 m")], TZ)
    assert r == [
        {"t": "01:03:20", "dir": "One end", "dirCls": "near ign", "s": "—", "m": "3.9 m",
         "did": "Ignored: farther than 2.6 m"},
        {"t": "01:01:30", "dir": "↓ Down", "dirCls": "down", "s": "5.5 s", "m": "—", "did": "Going down"},
        {"t": "01:00:00", "dir": "↑ Up", "dirCls": "up", "s": "4.8 s", "m": "2.3 m", "did": "Going up"},
    ]
