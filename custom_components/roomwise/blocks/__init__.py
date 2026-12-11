"""Blocks: the registry the engine looks block rows up in."""

from __future__ import annotations

from .base import Block

REGISTRY: dict[str, Block] = {}


def register(block: Block) -> Block:
    """Add a block under its kind (a later one of the same kind replaces it)."""
    REGISTRY[block.kind] = block
    return block
