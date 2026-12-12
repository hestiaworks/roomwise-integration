"""A sensor that drops out keeps its last good reading for a while (`gone.GoneHold`)."""

from datetime import timedelta

from custom_components.roomwise.blocks.base import Reading
from custom_components.roomwise.gone import GoneHold

from .blocktest import T0, m, off, on, unavailable


def last_old(g: GoneHold, entity: str) -> Reading:
    return g.old(entity)


def test_gone_hold_keeps_last_reading_for_10_min():
    g = GoneHold(timedelta(minutes=10))
    assert g.seen("binary_sensor.a", on(), T0) == (True, on())
    assert g.seen("binary_sensor.a", unavailable(), T0 + m(1)) == (False, on())
    assert g.due(T0 + m(10)) == []
    assert g.due(T0 + m(11)) == ["binary_sensor.a"]
    assert last_old(g, "binary_sensor.a") == on() and g.reading("binary_sensor.a") == unavailable()


def test_return_after_hold_is_not_an_arrival():
    g = GoneHold(timedelta(minutes=10)); g.seen("b", off(), T0); g.seen("b", unavailable(), T0 + m(1)); g.due(T0 + m(11))
    deliver, _ = g.seen("b", on(), T0 + m(12))
    assert deliver is True and last_old(g, "b").state == "unavailable"


def test_return_within_the_hold_is_no_change():
    g = GoneHold(timedelta(minutes=10)); g.seen("b", on(), T0); g.seen("b", unavailable(), T0 + m(1))
    assert g.seen("b", on(), T0 + m(3)) == (False, on())
    assert g.due(T0 + m(30)) == [] and g.next_due() is None


def test_a_different_return_within_the_hold_is_a_change_from_the_last_good_reading():
    g = GoneHold(timedelta(minutes=10)); g.seen("b", on(), T0); g.seen("b", unavailable(), T0 + m(1))
    assert g.seen("b", off(), T0 + m(3)) == (True, off())
    assert last_old(g, "b") == on()


def test_unknown_counts_as_gone_too_and_next_due_is_the_hold_end():
    g = GoneHold(timedelta(minutes=10)); g.seen("b", on(), T0)
    assert g.seen("b", Reading("unknown"), T0 + m(2)) == (False, on())
    assert g.next_due() == T0 + m(12)


def test_zero_minutes_is_0_1s_behaviour():
    g = GoneHold(timedelta(0)); g.seen("b", on(), T0)
    assert g.seen("b", unavailable(), T0 + m(1)) == (True, unavailable())
    assert last_old(g, "b") == on() and g.next_due() is None


def test_an_entity_first_seen_gone_has_nothing_to_hold():
    g = GoneHold(timedelta(minutes=10))
    assert g.seen("b", unavailable(), T0) == (True, unavailable())


def test_the_reading_before_a_first_change_can_be_given():
    g = GoneHold(timedelta(minutes=10))
    assert g.seen("b", unavailable(), T0, old=on()) == (False, on())
    assert g.held("b")


def test_reads_back_as_saved():
    g = GoneHold(timedelta(minutes=10)); g.seen("b", on(T0), T0); g.seen("b", unavailable(T0 + m(1)), T0 + m(1))
    g2 = GoneHold.from_dict(g.to_dict(), timedelta(minutes=10))
    assert g2.to_dict() == g.to_dict() and g2.next_due() == T0 + m(11) and g2.reading("b") == on(T0)
