"""Helpers: what an automation's MAKES rows ask Home Assistant to show. Pure module.

A recipe's `makes:` becomes one MAKES row per helper (`recipes.compile.makes_rows`); each is a
`HelperSpec` here: the entity's unique id is `roomwise_<automation id>_<key>` (never renamed once
released), its entity id comes from the row's `id:` the first time it is made, and its value is
the named key of what its block publishes (`Block.helpers`, read by `engine.helper_values`).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from .model import Automation, Row

DOMAINS = ("sensor", "binary_sensor")
HOUSE_DEVICE = "_house"  # the device "Roomwise" (house-level helpers); never an automation id
_OBJECT_ID = re.compile(r"(?!.*__)[a-z0-9][a-z0-9_]*(?<!_)")
_ZONE = re.compile(r"\{zone((?:\|[a-z_]+)*)\}")


@dataclass(frozen=True)
class HelperSpec:
    automation_id: str
    key: str
    domain: Literal["sensor", "binary_sensor"]
    name: str
    object_id: str
    block_row: str
    value: str
    optional: bool
    enabled: bool
    device_class: str | None
    unit: str | None
    state_class: str | None
    options: tuple[str, ...]
    uid: str | None = None  # a house-level helper's own unique id (else `roomwise_<automation>_<key>`)

    @property
    def unique_id(self) -> str:
        return self.uid or unique_id(self.automation_id, self.key)

    @property
    def entity_id(self) -> str:
        """The entity id it asks for when it is first made."""
        return f"{self.domain}.{self.object_id}"


def unique_id(automation_id: str, key: str) -> str:
    return f"roomwise_{automation_id}_{key}"


def _walk(rows: Iterable[Row]):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def _zone(text: str, zone: str) -> str:
    """`{zone}`, `{zone|slug}`, `{zone|lower}` with one zone's name."""
    def one(m: re.Match) -> str:
        out = zone
        for f in (f for f in m.group(1).split("|") if f):
            out = slug(out) if f == "slug" else out.lower() if f == "lower" else out
        return out
    return _ZONE.sub(one, text)


def specs_of(a: Automation, rows, zones: Iterable[str] = ()) -> list[HelperSpec]:
    """The helpers an automation makes, in row order (a MAKES row whose domain or id is not one
    Roomwise can make is left out). A row with `each: zone` is one helper per electricity tariff
    zone (`zones`, by name): key and value `<key>_<zone slug>`, `{zone}` filled in its name and id."""
    out: list[HelperSpec] = []
    zones = tuple(zones)
    for r in _walk(rows):
        if r.kind != "makes":
            continue
        s = r.settings
        domain = s.get("domain", "sensor")
        key = str(s.get("key") or r.id.removeprefix("makes."))
        value = str(s.get("value") or key)
        name, eid = str(s.get("name") or key), s.get("id")
        if not isinstance(eid, str):
            continue
        each = [(key, value, name, eid)] if s.get("each") != "zone" else [
            (f"{key}_{slug(z)}", f"{value}_{slug(z)}", _zone(name, z), _zone(eid, z)) for z in zones if slug(z)]
        for k, v, n, e in each:
            if domain not in DOMAINS or not e.startswith(f"{domain}.") or not _OBJECT_ID.fullmatch(e.split(".", 1)[1]):
                continue
            out.append(HelperSpec(
                automation_id=a.id, key=k, domain=domain, name=n, object_id=e.split(".", 1)[1], block_row=str(s.get("block") or ""),
                value=v, optional=bool(s.get("optional", False)), enabled=bool(s.get("enabled", True)),
                device_class=s.get("device_class"), unit=s.get("unit"), state_class=s.get("state_class"),
                options=tuple(str(o) for o in s.get("options") or ()),
            ))
    return out
