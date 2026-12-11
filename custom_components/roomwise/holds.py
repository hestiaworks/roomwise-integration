"""Who is holding each light on: it goes off only when the last holder lets go."""
from __future__ import annotations

from datetime import datetime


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
