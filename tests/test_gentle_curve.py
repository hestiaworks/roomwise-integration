"""Curves for a gentle move, ported from gentle_cover 0.5.2 with the same expected values."""

import pytest

from custom_components.roomwise.gentle import curve
from custom_components.roomwise.gentle.curve import CLOSE, OPEN, PRESETS, Curve


def test_passes_through_points():
    c = Curve(PRESETS[OPEN]["slow_start"], OPEN)
    for t, y in PRESETS[OPEN]["slow_start"]:
        assert c.at(t) == pytest.approx(y, abs=1e-6)


def test_slow_start_values():
    c = Curve(PRESETS[OPEN]["slow_start"], OPEN)
    assert [round(c.at(t / 10), 2) for t in range(11)] == \
        [0.0, 1.78, 3.97, 8.78, 15.91, 25.0, 35.91, 48.78, 63.97, 81.78, 100.0]


def test_monotone_and_hold_never_dips():
    c = Curve(PRESETS[OPEN]["hold_then_open"], OPEN)
    values = [c.at(i / 1000) for i in range(1001)]
    assert all(b >= a - 1e-9 for a, b in zip(values, values[1:]))
    assert all(abs(c.at(t / 100) - 10) < 1e-9 for t in range(10, 41))


def test_closing_curve_goes_down():
    c = Curve(PRESETS[CLOSE]["slow_start"], CLOSE)
    values = [c.at(i / 100) for i in range(101)]
    assert all(b <= a + 1e-9 for a, b in zip(values, values[1:]))


def test_last_time_at_skips_a_hold():
    c = Curve(PRESETS[OPEN]["hold_then_open"], OPEN)
    assert c.last_time_at(10) == pytest.approx(0.4, abs=1e-4)
    assert c.first_time_reaching(10) == pytest.approx(0.1, abs=1e-4)


def test_lookup_at_ends():
    c = Curve(PRESETS[CLOSE]["even"], CLOSE)
    assert c.last_time_at(100) == pytest.approx(0.0, abs=1e-6)
    assert c.first_time_reaching(0) == pytest.approx(1.0, abs=1e-6)
    assert c.first_time_reaching(50) == pytest.approx(0.5, abs=1e-6)


@pytest.mark.parametrize("points", [
    [[0, 0]],                                  # too few points
    [[0, 5], [1, 100]],                        # start not 0
    [[0, 0], [0.5, 60], [0.5, 70], [1, 100]],  # time not increasing
    [[0, 0], [0.5, 60], [0.7, 40], [1, 100]],  # backwards
    [[0, 0], [0.5, 120], [1, 100]],            # out of range
    [[0, 0], [None, 50], [1, 100]],            # not a number
    [[0, 0], ["x", 50], [1, 100]],             # not a number
])
def test_validate_rejects(points):
    with pytest.raises(ValueError):
        curve.validate_curve(points, OPEN)


def test_validate_rejects_the_wrong_direction():
    with pytest.raises(ValueError):
        curve.validate_curve(PRESETS[OPEN]["even"], CLOSE)
