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
_FILES: set[str] = set()  # the kinds `use_files` registered


def use_files(files) -> None:
    """A state machine (`blocks.machine.MachineBlock`) registered per `kind: states` file given,
    under the file's id; one registered before and no longer given goes. A built-in kind is never
    replaced, and blocks built from steps are never registered (they are expanded)."""
    from .machine import MachineBlock

    for kind in list(_FILES):
        if kind not in files or getattr(files[kind], "kind", None) != "states":
            if isinstance(REGISTRY.get(kind), MachineBlock):
                REGISTRY.pop(kind)
            _FILES.discard(kind)
    for kind, f in files.items():
        if getattr(f, "kind", None) == "states" and kind not in BUILTIN:
            REGISTRY[kind] = MachineBlock(f)
            _FILES.add(kind)
