from datetime import datetime, timezone

from custom_components.roomwise.holds import HoldBook

T0 = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def test_two_holders_light_stays_until_last_lets_go():
    b = HoldBook()
    b.hold("light.kitchen_led", "stairs", T0)
    b.hold("light.kitchen_led", "kitchen_motion", T0)
    b.release("light.kitchen_led", "stairs")
    assert b.holders("light.kitchen_led") == ("kitchen_motion",)
    b.release("light.kitchen_led", "kitchen_motion")
    assert b.holders("light.kitchen_led") == ()


def test_release_of_a_light_not_held_leaves_nobody():
    b = HoldBook()
    b.release("light.x", "a")
    assert b.holders("light.x") == ()


def test_by_hand_off_drops_every_hold():
    b = HoldBook()
    b.hold("light.x", "a", T0)
    b.hold("light.x", "b", T0)
    assert set(b.drop_all("light.x")) == {"a", "b"} and b.holders("light.x") == ()


def test_round_trip():
    b = HoldBook()
    b.hold("light.x", "a", T0)
    assert HoldBook.from_dict(b.to_dict()).holders("light.x") == ("a",)


def test_hold_twice_keeps_one_entry_and_first_time():
    b = HoldBook()
    b.hold("light.x", "a", T0)
    b.hold("light.x", "a", T0.replace(hour=13))
    assert b.holders("light.x") == ("a",)
    assert HoldBook.from_dict(b.to_dict()).to_dict() == b.to_dict()
