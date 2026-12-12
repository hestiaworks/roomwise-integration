"""Who is holding each light on: it goes off only when the last holder lets go. Pure module.

`apply` is the rule every command goes through before it is sent (the coordinator's and the
random-sequence tests' alike), one target at a time:

- an on that holds takes a hold;
- an off that holds lets go, and is skipped while someone else still holds the light;
- an off that doesn't hold (a wall switch, a toggle to off) or one by hand drops every hold;
- a toggle of a light that is on drops every hold (it is an off);
- anything else is sent as it is.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Literal

ON = ("light_on", "turn_on")
OFF = ("light_off", "turn_off")


class HoldBook:
    def __init__(self) -> None:
        self._holds: dict[str, dict[str, datetime]] = {}

    def hold(self, light: str, owner: str, at: datetime) -> None:
        self._holds.setdefault(light, {}).setdefault(owner, at)

    def release(self, light: str, owner: str) -> None:
        owners = self._holds.get(light)
        if owners is None:
            return
        owners.pop(owner, None)
        if not owners:
            del self._holds[light]

    def holders(self, light: str) -> tuple[str, ...]:
        return tuple(self._holds.get(light, ()))

    def drop_all(self, light: str) -> tuple[str, ...]:
        return tuple(self._holds.pop(light, {}))

    def to_dict(self) -> dict[str, dict[str, str]]:
        return {
            light: {o: at.isoformat() for o, at in owners.items()}
            for light, owners in self._holds.items()
        }

    @classmethod
    def from_dict(cls, d: dict[str, dict[str, str]]) -> HoldBook:
        book = cls()
        for light, owners in d.items():
            for owner, at in owners.items():
                book.hold(light, owner, datetime.fromisoformat(at))
        return book


def apply(book: HoldBook, automation_id: str, command, by_hand: bool, *, now: datetime,
          is_on: Callable[[str], bool] = lambda _t: False) -> Literal["run", "skip"]:
    """The holds rule for one command on one target (`command.action.targets` has one entry):
    "skip" when the light stays on for someone else's hold."""
    act = command.action
    target = act.targets[0] if act.targets else None
    if target is None:
        return "run"
    if act.kind in OFF:
        if command.holds and not by_hand:
            book.release(target, automation_id)
            return "skip" if book.holders(target) else "run"
        book.drop_all(target)
        return "run"
    if act.kind == "toggle":
        if is_on(target):
            book.drop_all(target)  # a toggle to off, like any switch off
        return "run"
    if act.kind in ON and command.holds:
        book.hold(target, automation_id, now)
    return "run"
