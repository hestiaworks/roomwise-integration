"""Telling Roomwise's own changes from those made by hand."""
from __future__ import annotations

from collections import OrderedDict
from typing import Literal

Kind = Literal["roomwise", "app", "automation", "device"]


class OwnContexts:
    """Contexts Roomwise started, oldest forgotten first."""

    def __init__(self, keep: int = 500) -> None:
        self._keep = keep
        self._items: OrderedDict[str, tuple[str, bool]] = OrderedDict()

    def add(self, context_id: str, automation_id: str, by_hand: bool = False) -> None:
        self._items.pop(context_id, None)
        self._items[context_id] = (automation_id, by_hand)
        while len(self._items) > self._keep:
            self._items.popitem(last=False)

    def owner(self, context_id: str | None) -> str | None:
        item = self._items.get(context_id) if context_id else None
        return item[0] if item else None

    def is_by_hand(self, context_id: str | None) -> bool:
        item = self._items.get(context_id) if context_id else None
        return bool(item and item[1])


def classify(
    context_id: str | None, parent_id: str | None, user_id: str | None, own: OwnContexts
) -> Kind:
    if context_id and own.owner(context_id) is not None:
        return "device" if own.is_by_hand(context_id) else "roomwise"
    if user_id:
        return "app"
    if parent_id:
        return "automation"
    return "device"


def by_hand(kind: Kind) -> bool:
    return kind != "roomwise"
