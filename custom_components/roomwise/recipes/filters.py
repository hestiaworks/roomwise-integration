"""Word filters: `{key|filter}` / `{key|filter:arg}` in a recipe's words. Pure module.

A filter is code, like a block: the phrases that need logic. Each takes the value (the input's,
or the previous filter's when chained: `{a|names|lower}`), the form and the names
(entity id → name), plus the `arg` after `:` when the words give one, and returns text (a word
in the sentence) or a list of `sentence.Part` (chips as they are).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from ..sentence import num


def _list(value: Any) -> list:
    if value is None or value == "":
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def names(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Entities by their names, "Hall LED, Porch Light"."""
    return ", ".join(names.get(e) or str(e) for e in _list(value))


def lower(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    return str(value if value is not None else "").lower()


def slug(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """"Washing machine" → "washing_machine" (for entity ids)."""
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").lower()).strip("_")


def count(value: Any, form: Mapping, names: Mapping[str, str], arg: str | None = None) -> str:
    """How many: "3", or with a word "3 lights" (`{x|count:light}`, "1 light")."""
    n = len(_list(value))
    if not arg:
        return str(n)
    return f"{n} {arg}" if n == 1 else f"{n} {arg}s"


def minutes(value: Any, form: Mapping, names: Mapping[str, str]) -> str:
    """Seconds as minutes whenever they are whole minutes ("1 min", "3 min"), else "45 s"."""
    v = value or 0
    return num(v, "s→min") if v and v % 60 == 0 else num(v, "s")


FILTERS: dict[str, Callable[..., Any]] = {
    "names": names,
    "lower": lower,
    "slug": slug,
    "count": count,
    "minutes": minutes,
}
