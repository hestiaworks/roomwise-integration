"""0.2 staircase forms, as the tests wrote them, in version 3's keys.

`v3(form)` reads a (partial) 0.2 Staircase form through the Library file's own `upgrade:` from
version 2 — `lights` and `down_lights` become lights by time of day, dimmable in the evening and at
night at `evening_pct`/`night_pct` (`down_…`) — and keeps only the keys the form gave (with
`lights`/`down_lights` whenever it gave them or their levels).
"""

from __future__ import annotations

from collections.abc import Mapping

from custom_components.roomwise.recipes import LIBRARY
from custom_components.roomwise.recipes.apply import upgrade_form

from .test_recipe_golden_0_2 import STAIRS_V2_FILE

_LEVELS = {"lights": ("lights", "evening_pct", "night_pct"),
           "down_lights": ("down_lights", "down_evening_pct", "down_night_pct")}


def v3(form: Mapping) -> dict:
    full = upgrade_form(STAIRS_V2_FILE, LIBRARY["staircase"], form, 2)
    keep = {k for k in form if k in full} | {k for k, keys in _LEVELS.items() if set(keys) & set(form)}
    return {k: full[k] for k in full if k in keep}
