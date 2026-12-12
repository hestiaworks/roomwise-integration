"""Blocks: the registry the engine looks block rows up in."""

from __future__ import annotations

from .base import Block

REGISTRY: dict[str, Block] = {}


def register(block: Block) -> Block:
    """Add a block under its kind (a later one of the same kind replaces it)."""
    REGISTRY[block.kind] = block
    return block


# The blocks register themselves on import (after REGISTRY and register exist).
from . import appliance, button, countdown, direction, fan, humidity, presence, recovery, watchdog  # noqa: E402,F401
from ..gentle import block as _gentle_block  # noqa: E402,F401 - a block that lives with the gentle logic

# The built-in blocks' kinds, as registered at import: a block file may not take one of them as
# its id (file blocks come and go in REGISTRY; these never change).
BUILTIN: frozenset[str] = frozenset(REGISTRY)
