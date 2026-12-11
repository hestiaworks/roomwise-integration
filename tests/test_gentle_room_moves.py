"""Which gentle moves run, so a newer one stops the older (ported from gentle_cover 0.5.2)."""

import pytest

from custom_components.roomwise.gentle.room_moves import RoomMoves


@pytest.fixture
def moves():
    rm, cancelled = RoomMoves(), []

    def claim(owner, covers):
        rm.claim(owner, covers, lambda: cancelled.append(owner))

    return rm, claim, cancelled


def test_newer_move_stops_older():   # the plan's own example
    rm = RoomMoves(); stopped = []
    rm.claim("a", ["cover.left"], lambda: stopped.append("a")); rm.claim("b", ["cover.left"], lambda: stopped.append("b"))
    assert stopped == ["a"]


def test_a_new_move_stops_older_ones_on_the_same_curtains(moves):
    _, claim, cancelled = moves
    claim("room", ["left", "right"])
    claim("left", ["left"])
    assert cancelled == ["room"]


def test_moves_on_other_curtains_are_left_alone(moves):
    _, claim, cancelled = moves
    claim("left", ["left"])
    claim("right", ["right"])
    assert cancelled == []


def test_a_released_move_is_not_stopped_later(moves):
    rm, claim, cancelled = moves
    claim("room", ["left", "right"])
    rm.release("room")
    claim("left", ["left"])
    assert cancelled == []


def test_the_same_owner_claiming_again_does_not_stop_itself(moves):
    _, claim, cancelled = moves
    claim("room", ["left"])
    claim("room", ["left", "right"])
    assert cancelled == []


def test_a_stopped_move_is_forgotten(moves):
    _, claim, cancelled = moves
    claim("room", ["left", "right"])
    claim("left", ["left"])
    claim("right", ["right"])
    assert cancelled == ["room"]
