"""Where an entity is used, in plain words — asked before a helper is deleted or renamed.

Looked for in Home Assistant's automations and scripts (by their own reference lookups), in
Roomwise's other automations (their rows and forms), in every dashboard (each config loaded
read-only and searched as text), and in every `*.yaml` under the config folder (read as text in the
executor; `automations.yaml` and `scripts.yaml` are left to the lookups above, Roomwise's own
recipe files and hidden or generated folders are skipped).
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .helper_specs import specs_of
from .model import row_to_dict

_LOGGER = logging.getLogger(__name__)

_SKIP_DIRS = {"custom_components", "deps", "www", "media", "backups", "tts", "roomwise", "blueprints"}
_SKIP_FILES = {"automations.yaml", "scripts.yaml", "secrets.yaml"}


def name_of(hass: HomeAssistant, entity_id: str) -> str:
    """Its friendly name, as the words say it."""
    state = hass.states.get(entity_id)
    return state.attributes.get("friendly_name", entity_id) if state is not None else entity_id


_name = name_of


def _ha_lookups(hass: HomeAssistant, entity_id: str) -> list[str]:
    out: list[str] = []
    try:
        from homeassistant.components.automation import automations_with_entity

        out += [f"Home Assistant automation “{_name(hass, a)}”" for a in automations_with_entity(hass, entity_id)]
    except Exception:  # noqa: BLE001 - not loaded: nothing to say
        _LOGGER.debug("Roomwise: automations could not be asked", exc_info=True)
    try:
        from homeassistant.components.script import scripts_with_entity

        out += [f"Home Assistant script “{_name(hass, s)}”" for s in scripts_with_entity(hass, entity_id)]
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Roomwise: scripts could not be asked", exc_info=True)
    return out


# Values Roomwise only remembers an old helper by (it keeps that memory itself now): Recovery's
# "power-cycle in progress" helper. A replacer naming a helper only there doesn't use it.
REMEMBER_ONLY = ("in_progress_entity",)


def _without(value: Any, keys: tuple[str, ...]) -> Any:
    if isinstance(value, Mapping):
        return {k: _without(v, keys) for k, v in value.items() if k not in keys}
    if isinstance(value, (list, tuple)):
        return [_without(v, keys) for v in value]
    return value


def uses(co, a, entity_id: str, skip: tuple[str, ...] = ()) -> bool:
    """Whether the automation's rows or form name it (`skip`: keys left out). The automation that
    makes it doesn't count."""
    rows = co.rows_of(a)
    own = {f"{s.domain}.{s.object_id}" for s in specs_of(a, rows, [z.name for z in co.config.tariff.zones])}
    if entity_id in own or any(t == entity_id for t in _helper_ids(co, a)):
        return False
    text = json.dumps(_without([row_to_dict(r) for r in rows if r.kind != "makes"], skip), default=str)
    if a.recipe is not None:
        text += json.dumps(_without(dict(a.recipe.form), skip), default=str)
    return entity_id in text


def _roomwise(co, entity_id: str) -> list[str]:
    return [f"Roomwise automation “{a.name}”" for a in co.config.automations.values() if uses(co, a, entity_id)]


def _helper_ids(co, a) -> list[str]:
    hub = getattr(co, "helpers", None)
    if hub is None:
        return []
    return [h["id"] for h in hub.made(a.id)]


async def _dashboards(hass: HomeAssistant, entity_id: str) -> list[str]:
    try:
        from homeassistant.components.lovelace.const import LOVELACE_DATA
    except ImportError:
        return []
    data = hass.data.get(LOVELACE_DATA)
    if data is None:
        return []
    out: list[str] = []
    for url_path, dash in list(data.dashboards.items()):
        try:
            config = await dash.async_load(False)
        except Exception:  # noqa: BLE001 - empty or broken: nothing to find
            continue
        if entity_id not in json.dumps(config, default=str):
            continue
        meta = dash.config or {}
        title = meta.get("title") or (config or {}).get("title") or (url_path or "Overview")
        out.append(f"dashboard “{title}”")
    return out


def _yaml_files(config_dir: str, entity_id: str) -> list[str]:
    """Every `*.yaml` under the config folder that names it (run in the executor)."""
    root = Path(config_dir)
    out: list[str] = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in _SKIP_DIRS)
        for f in sorted(files):
            if not f.endswith(".yaml") or (f in _SKIP_FILES and Path(folder) == root):
                continue
            path = Path(folder) / f
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if entity_id in text:
                out.append(f"used in {path.relative_to(root).as_posix()}")
    return out


async def async_where_used(hass: HomeAssistant, co, entity_id: str) -> list[str]:
    """Plain words, one per place that uses it; [] when nothing does."""
    out = _ha_lookups(hass, entity_id) + _roomwise(co, entity_id) + await _dashboards(hass, entity_id)
    out += await hass.async_add_executor_job(_yaml_files, hass.config.config_dir, entity_id)
    return list(dict.fromkeys(out))
