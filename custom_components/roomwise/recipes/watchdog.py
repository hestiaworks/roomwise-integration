"""The Sensor watchdog recipe: a sensor unavailable (or silent) for a while → tell someone. Pure module.

Form: `entities`; `when` — "unavailable" or "silent"; `for_min`; `title`, `message` (with
`{name}` and `{since}`), `phone_message`; `notify_targets` — "persistent" (a Home Assistant
notification) and `notify.*` entities. The defaults are the old automation's words.

Rows: `watchdog.when` (each sensor becomes unavailable; in "silent" mode, changes at all) and
`watchdog.block` (the Watchdog block, which sends the notices itself).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta

from ..blocks.watchdog import DEFAULTS, PERSISTENT, UNAVAILABLE, duration
from ..house import HouseSettings
from ..model import Row, Trigger
from ..sentence import C, P, Part, W, placeholder
from . import Field, RecipeDef, register

ID = "watchdog"
WHEN, BLOCK = "watchdog.when", "watchdog.block"

FIELDS = (
    Field("entities", "entities", []),
    Field("when", "choice", DEFAULTS["when"]),
    Field("for_min", "number", DEFAULTS["for_min"], least=1),
    Field("title", "text", DEFAULTS["title"]),
    Field("message", "text", DEFAULTS["message"]),
    Field("phone_message", "text", DEFAULTS["phone_message"]),
    Field("notify_targets", "entities", list(DEFAULTS["notify_targets"])),
)


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    entities = list(form.get("entities") or ())
    settings = {f.key: _v(form, f.key) for f in FIELDS}
    settings["entities"] = entities
    settings["notify_targets"] = list(settings["notify_targets"])
    to = UNAVAILABLE if settings["when"] != "silent" else None
    return (
        Row(WHEN, "when", triggers=tuple(Trigger("state", entity=e, to=to) for e in entities)),
        Row(BLOCK, "block", block="watchdog", settings=settings),
    )


# --- Words ---------------------------------------------------------------------

def _sensors(form: Mapping, names: Mapping[str, str]) -> str:
    entities = list(form.get("entities") or ())
    if len(entities) == 1:
        return names.get(entities[0]) or entities[0]
    return f"{len(entities)} sensors"


def _state(form: Mapping) -> str:
    return "silent" if _v(form, "when") == "silent" else "unavailable"


def _who(form: Mapping, names: Mapping[str, str]) -> str:
    targets = ["Home Assistant" if t == PERSISTENT else names.get(t) or t for t in _v(form, "notify_targets")]
    return ", ".join(targets) or "no one"


def _for(form: Mapping) -> str:
    return duration(timedelta(minutes=float(_v(form, "for_min"))))


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"2 sensors unavailable for *2 h* → tell Home Assistant, Phone"."""
    return f"{_sensors(form, names)} {_state(form)} for *{_for(form)}* → tell {_who(form, names)}"


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    sensors = C(_sensors(form, names), "sn") if form.get("entities") else placeholder("sensor")
    return [sensors, W(f"{_state(form)} for"), C(_for(form), "num"), W("→ tell"),
            C(_who(form, names), "lt")]


def tile() -> list[Part]:
    return [P("A sensor"), W("unavailable for"), C(_for({}), "num"), W("→ tell"), P("someone")]


RECIPE = register(RecipeDef(ID, "Sensor watchdog", 1, FIELDS, build, describe, line, tile))
