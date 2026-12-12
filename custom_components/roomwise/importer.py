"""Moving over: old Home Assistant automations become Roomwise automations. Pure module.

Each recognised automation (the `motion_time_based_lights`, `mqtt_multi_button_switch`,
`appliance_notify` and `power_cycle_recovery` blueprints, and three plain automations told by
their shape: tariff sync, sensor watchdog, a restart after Home Assistant starts) becomes
a recipe-linked automation, switched off, that replaces its old one. Values equal to
the house settings are not stored as the automation's own. Unrecognised automations
are left alone.

The owner's old attempt at the stairs, the motion light "Staircase Down Light" (with
distance ranges), becomes a Staircase: its first sensor the bottom, its second (if any) the top.
Every other motion light, with ranges or not, stays a Motion light.

Each room of the `gentle_cover` module (a config entry: title = the room, options = its curtains
and curves) becomes a Gentle curtains automation, switched off, that replaces that entry.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, tzinfo
from typing import Any, Literal

from .blocks.button import CLICKS, label_of
from .blocks.watchdog import DEFAULTS as WATCHDOG_DEFAULTS
from .blocks.watchdog import PERSISTENT
from .gentle.curve import CLOSE, OPEN, PRESETS
from .house import HouseSettings, diff
from .model import Action, Automation, Condition, Replaced, Row, Trigger
from .periods import PERIODS, Start
from .recipes import new_from_recipe

MOTION_BLUEPRINT = "motion_time_based_lights"
SWITCH_BLUEPRINT = "mqtt_multi_button_switch"
APPLIANCE_BLUEPRINT = "appliance_notify"
RECOVERY_BLUEPRINT = "power_cycle_recovery"
RECOVERY_ROW = "recovery.block"  # the recipe's block row: its memory is seeded from the old helpers
STAIRCASE_ALIAS = "staircase down light"  # the old automation's name, compared ignoring case
STAIRCASE_NAME = "Staircase lights"
GENTLE_NAME = "Gentle curtains"  # an imported Gentle Cover room's automation
_STAIRCASE_INPUTS = frozenset({"motion_entities", "distance_sensors", "occupancy_max_distance", "distance_ranges"})

_MOTION_INPUTS = frozenset({
    "motion_entities", "distance_sensors", "occupancy_max_distance", "occupied_delay", "clear_delay",
    "manual_off_entities", "manual_off_enabled", "manual_off_reset_delay", "distance_ranges",
    *(f"{p}_{x}" for p in PERIODS for x in ("schedule", "regular_target", "dimmable_target", "brightness_pct")),
})


# What Home Assistant runs when the blueprint input is left out (the blueprint's own defaults).
_MOTION_DEFAULTS: Mapping[str, Any] = {
    "occupancy_max_distance": 0,
    "occupied_delay": 1,
    "clear_delay": 60,
    "manual_off_enabled": False,
    "manual_off_reset_delay": 300,
    "day_schedule": {"active_choice": "Fixed time", "Fixed time": "07:00:00", "Sunrise": 0, "Sunset": 0},
    "evening_schedule": {"active_choice": "Fixed time", "Fixed time": "18:00:00", "Sunrise": 0, "Sunset": 0},
    "night_schedule": {"active_choice": "Fixed time", "Fixed time": "23:00:00", "Sunrise": 0, "Sunset": 0},
    "day_brightness_pct": 100,
    "evening_brightness_pct": 30,
    "night_brightness_pct": 5,
}


@dataclass(frozen=True)
class Imported:
    ha_id: str
    entity_id: str
    alias: str
    automation: Automation
    ignored_inputs: tuple[str, ...] = ()
    seed: Mapping[str, Any] = field(default_factory=dict)  # {"lights": {entity: {...}}, "memory": {row_id: {...}}}


# --- Motion light ----------------------------------------------------------------

def _entities(v: Any) -> list[str]:
    """Entity ids from an entity list, a single id, or a target already expanded to `entity_id`."""
    if v is None:
        return []
    if isinstance(v, Mapping):
        v = v.get("entity_id")
        if v is None:
            return []
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v]


def _number(v: Any) -> int | float:
    n = float(v or 0)
    return int(n) if n.is_integer() else n


def _period_lights(source: Mapping, regular: str, dimmable: str, p: str) -> dict:
    return {"regular": _entities(source.get(regular.format(p))),
            "dimmable": _entities(source.get(dimmable.format(p)))}


def _range(r: Mapping) -> dict:
    lights = {p: _period_lights(r, "{}_regular", "{}_dimmable", p)
              for p in PERIODS if f"{p}_regular" in r or f"{p}_dimmable" in r}
    return {"name": str(r.get("name", "")), "from_m": _number(r.get("from")) / 100,
            "to_m": _number(r.get("to")) / 100, "lights": lights}


def motion_light_form(inputs: Mapping, house: HouseSettings) -> tuple[dict, dict]:
    """The Motion light form and the automation's own settings (only those not equal to the house).
    An input left out means the blueprint's default, as Home Assistant runs it."""
    inputs = {**_MOTION_DEFAULTS, **{k: v for k, v in inputs.items() if v is not None}}
    lights = {p: _period_lights(inputs, "{}_regular_target", "{}_dimmable_target", p) for p in PERIODS}
    ranges = [_range(r) for r in inputs.get("distance_ranges") or ()]
    max_cm = _number(inputs.get("occupancy_max_distance"))
    own = [e for p in lights.values() for e in (*p["regular"], *p["dimmable"])]
    pause_lights = _entities(inputs.get("manual_off_entities"))
    form = {
        "sensors": _entities(inputs.get("motion_entities")),
        "lights": lights,
        "distance_sensors": _entities(inputs.get("distance_sensors")),
        "max_distance_m": max_cm / 100 if max_cm else None,
        "ranges": ranges,
        "pause_lights": pause_lights if pause_lights and set(pause_lights) != set(own) else None,
    }
    values: dict[str, Any] = {
        "on_after_s": int(_number(inputs["occupied_delay"])),
        "off_after_s": int(_number(inputs["clear_delay"])),
        "pause_s": int(_number(inputs["manual_off_reset_delay"])),
        "pause": bool(inputs["manual_off_enabled"]),
        **{p: Start.from_blueprint(inputs[f"{p}_schedule"]) for p in PERIODS},
    }
    # Brightness only matters in a period with a dimmable light.
    dimmed = {p for p in PERIODS if lights[p]["dimmable"]
              or any((r["lights"].get(p) or {}).get("dimmable") for r in ranges)}
    brightness = {p: int(_number(inputs[f"{p}_brightness_pct"])) for p in sorted(dimmed)}
    if brightness:
        values["brightness"] = brightness
    return form, diff(house, values)


# --- Staircase ----------------------------------------------------------------------

def staircase_form(inputs: Mapping) -> dict:
    """The Staircase form from the old ranged motion light: its first sensor is the bottom, its
    second (if it has one) the top, its first distance sensor the bottom's distance, its range
    lights the stairs, in the evening and at night. The rest takes the recipe's defaults (with one sensor the top is left
    empty, and no 1st-floor light: the owner picks them)."""
    sensors, distances = _entities(inputs.get("motion_entities")), _entities(inputs.get("distance_sensors"))
    lights: list[str] = []
    for r in inputs.get("distance_ranges") or ():
        for p in _range(r)["lights"].values():
            lights += [e for e in (*p["regular"], *p["dimmable"]) if e not in lights]
    max_cm = _number(inputs.get("occupancy_max_distance"))
    form = {
        "bottom": sensors[0] if sensors else None,
        "top": sensors[1] if len(sensors) > 1 else None,
        "bottom_distance": distances[0] if distances else None,
        # the stairs dimmable in the evening and at night at the house's levels, as before 0.3
        "lights": {"day": {"regular": [], "dimmable": []}, "evening": {"regular": [], "dimmable": list(lights)},
                   "night": {"regular": [], "dimmable": list(lights)}} if lights else {},
        "down_lights": {},
    }
    if max_cm:
        form["max_m"] = max_cm / 100
    return form


def _is_staircase(alias: str, inputs: Mapping) -> bool:
    return alias.strip().casefold() == STAIRCASE_ALIAS and bool(inputs.get("distance_ranges"))


# --- Wall switch ---------------------------------------------------------------------

# The blueprint's own defaults: four buttons, each with its single and double payloads.
_SWITCH_LEVELS = {"low_brightness_pct": 5, "medium_brightness_pct": 50, "full_brightness_pct": 100}
_SWITCH_PAYLOADS = {1: ("single_left", "double_left"), 2: ("single_right", "double_right"),
                    3: ("single_left_down", "double_left_down"), 4: ("single_right_down", "double_right_down")}
_SWITCH_KEYS = ("single_payload", "toggle_target", "on_payload", "on_target", "off_payload", "off_target",
                "double_payload", "cycle_light", "cycle_direction")
_SWITCH_INPUTS = frozenset({"action_topic", *_SWITCH_LEVELS,
                            *(f"button_{n}_{k}" for n in _SWITCH_PAYLOADS for k in _SWITCH_KEYS)})


def _text(v: Any) -> str:
    return "" if v is None else str(v).strip()


@dataclass(frozen=True)
class _Slot:
    """One of the blueprint's four buttons, with its defaults filled in."""

    single: str
    double: str
    on: str
    off: str
    toggle_targets: list[str]
    on_targets: list[str]
    off_targets: list[str]
    light: str
    helper: str
    used: bool  # set up in the old automation: a payload given, or something to act on


def _slot(inputs: Mapping, n: int) -> _Slot:
    def get(key: str, default: Any = None) -> Any:
        v = inputs.get(f"button_{n}_{key}")
        return default if v is None else v

    single, double = _SWITCH_PAYLOADS[n]
    slot = _Slot(
        single=_text(get("single_payload", single)), double=_text(get("double_payload", double)),
        on=_text(get("on_payload")), off=_text(get("off_payload")),
        toggle_targets=_entities(get("toggle_target")), on_targets=_entities(get("on_target")),
        off_targets=_entities(get("off_target")),
        light=_text(get("cycle_light")), helper=_text(get("cycle_direction")), used=False)
    payload_given = any(inputs.get(f"button_{n}_{k}") is not None
                        for k in ("single_payload", "double_payload", "on_payload", "off_payload"))
    acts = bool(slot.toggle_targets or slot.on_targets or slot.off_targets or slot.light)
    return replace(slot, used=payload_given or acts)


def _clicks_of(slot: _Slot):
    """(payload, click) in the blueprint's order: toggle, on, off, then the brightness cycle."""
    if slot.single and slot.toggle_targets:
        yield slot.single, {"do": "toggle", "targets": list(slot.toggle_targets)}
    if slot.on and slot.on_targets:
        yield slot.on, {"do": "on", "targets": list(slot.on_targets)}
    if slot.off and slot.off_targets:
        yield slot.off, {"do": "off", "targets": list(slot.off_targets)}
    if slot.double and slot.light:
        yield slot.double, {"do": "step", "light": slot.light}


def _sided(label: str) -> bool:
    return label.endswith((" left", " right"))


def wall_switch_form(inputs: Mapping, topic_to_device: Mapping[str, str], helper_states: Mapping[str, str],
                     house: HouseSettings) -> tuple[dict, dict, dict]:
    """The Wall switch form, the automation's own settings (its low / medium / full as steps,
    when it has a brightness cycle and they differ from the house), and the lights' seed
    (each cycle light's direction from its old helper: on = going up).

    The switch is the device Zigbee2MQTT announced on the action topic, else the topic itself.
    Buttons: the ones the old automation set up; on a four-button switch (left / right) all
    four, as the blueprint has them. A payload the blueprint matches twice does what it did:
    the first match, in the blueprint's order."""
    topic = _text(inputs.get("action_topic"))
    device = topic_to_device.get(topic) or None
    ref = device or topic
    slots = [_slot(inputs, n) for n in _SWITCH_PAYLOADS]
    used = [s for s in slots if s.used]
    if not used or all(_sided(label_of(s.single)[0]) for s in used):
        used = slots

    buttons: dict[str, dict] = {}

    def button(label: str) -> dict:
        return buttons.setdefault(f"{ref}|{label}", {"single": {"do": None, "targets": []},
                                                     "double": {"do": None, "targets": []}})

    for s in used:
        button(label_of(s.single)[0])
    stepped: list[str] = []
    seed: dict[str, dict] = {}
    for s in slots:
        for payload, click in _clicks_of(s):
            label, kind = label_of(payload)
            if kind not in CLICKS:
                continue
            entry = button(label)
            if entry.get(kind, {}).get("do"):
                continue  # the blueprint's first match wins
            entry[kind] = click
            if click["do"] == "step":
                stepped.append(click["light"])
                state = helper_states.get(s.helper) if s.helper else None
                if state in ("on", "off") and click["light"] not in seed:
                    seed[click["light"]] = {"step": None, "up": state == "on"}

    form = {"devices": [{"device_id": device, "topic": topic}], "buttons": buttons,
            "steps": None, "start_low": None, "lights": {}}
    levels = {k: int(_number(inputs.get(k) if inputs.get(k) is not None else d)) for k, d in _SWITCH_LEVELS.items()}
    overrides = diff(house, {"steps": list(levels.values())}) if stepped else {}
    return form, overrides, seed


def _switch_lights(form: Mapping) -> list[str]:
    out: list[str] = []
    for clicks in form["buttons"].values():
        for click in clicks.values():
            for e in [*(click.get("targets") or ()), *([click["light"]] if click.get("light") else [])]:
                if e not in out:
                    out.append(e)
    return out


# --- Appliance finished --------------------------------------------------------------

_APPLIANCE_INPUTS = frozenset({"cycle_sensor", "appliance_name", "emoji", "currency",
                               "notify_targets", "notify_start", "notify_finish"})


def appliance_form(inputs: Mapping) -> tuple[dict, tuple[str, ...]]:
    """The Appliance finished form from the old `appliance_notify` inputs (the blueprint's
    defaults where left out), and the inputs Roomwise doesn't use (an extra `grid_sensor`)."""
    def pick(key: str, default: Any) -> Any:
        v = inputs.get(key)
        return default if v is None else v

    form = {
        "cycle_sensor": (_entities(inputs.get("cycle_sensor")) or [None])[0],
        "appliance_name": _text(inputs.get("appliance_name")),
        "emoji": _text(pick("emoji", "🧺")),
        "currency": _text(pick("currency", "UAH")),
        "notify_targets": _entities(inputs.get("notify_targets")),
        "notify_start": bool(pick("notify_start", True)),
        "notify_finish": bool(pick("notify_finish", True)),
    }
    return form, tuple(sorted(k for k in inputs if k not in _APPLIANCE_INPUTS))


# --- Power-cycle recovery ---------------------------------------------------------------

# The blueprint's own defaults (its `max_attempts` is 2; the recipe's is 3: an imported
# automation keeps what it really ran).
_RECOVERY_DEFAULTS: Mapping[str, Any] = {
    "protection_power": 0, "confirm_delay": 5, "min_voltage": 207, "max_voltage": 253,
    "auto_recovery": False, "off_time": 15, "settle_time": 3, "max_attempts": 2, "reset_after": 24,
    "notify_recovered": False,
}
_RECOVERY_KEYS = {"confirm_delay": "confirm_min", "off_time": "off_s", "settle_time": "settle_min",
                  "reset_after": "reset_after_h"}
_RECOVERY_INPUTS = frozenset({"device_name", "plug_switch", "power_sensor", "voltage_sensor", "notify_targets",
                              "attempts_counter", "in_progress_entity", *_RECOVERY_DEFAULTS})


def recovery_form(inputs: Mapping, helper_states: Mapping[str, str]) -> tuple[dict, dict]:
    """The Power-cycle recovery form from the old `power_cycle_recovery` inputs (the blueprint's
    defaults where left out), and the block's memory seeded from the old helpers' states: the
    attempts counter → `attempts`, the in-progress boolean → `in_progress` (each only when its
    state reads as one)."""
    form: dict[str, Any] = {
        "device_name": _text(inputs.get("device_name")),
        "plug_switch": (_entities(inputs.get("plug_switch")) or [None])[0],
        "power_sensor": (_entities(inputs.get("power_sensor")) or [None])[0],
        "voltage_sensor": (_entities(inputs.get("voltage_sensor") or None) or [None])[0],
        "notify_targets": _entities(inputs.get("notify_targets")),
        "in_progress_entity": _text(inputs.get("in_progress_entity")) or None,
    }
    for key, default in _RECOVERY_DEFAULTS.items():
        v = inputs.get(key)
        v = default if v is None else v
        form[_RECOVERY_KEYS.get(key, key)] = bool(v) if isinstance(default, bool) else _number(v)
    seed: dict[str, Any] = {}
    count = helper_states.get(_text(inputs.get("attempts_counter")))
    try:
        seed["attempts"] = int(float(count))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        pass
    busy = helper_states.get(_text(inputs.get("in_progress_entity")))
    if busy in ("on", "off"):
        seed["in_progress"] = busy == "on"
    return form, seed


# --- Plain automations: Tariff sync, Sensor watchdog, After Home Assistant starts ----------

# Recognised by shape, never by name. Each is read strictly: anything Roomwise would not carry
# over (another action, a condition it wouldn't keep) leaves the automation alone.
_TARIFF_OPTION = re.compile(
    r"^\{\{\s*['\"](?P<a>[^'\"]+)['\"]\s+if\s+is_state\(\s*['\"](?P<src>[\w.]+)['\"]\s*,\s*"
    r"['\"](?P<v>on|off)['\"]\s*\)\s+else\s+['\"](?P<b>[^'\"]+)['\"]\s*\}\}$")
_HAS_VALUE = re.compile(r"^\{\{\s*has_value\(\s*['\"](?P<src>[\w.]+)['\"]\s*\)\s*\}\}$")
_TEMPLATE = re.compile(r"\{\{.*?\}\}", re.S)


def _list(v: Any) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple)) else [v]


def _kind_of(trigger: Mapping) -> str:
    return str(trigger.get("trigger") or trigger.get("platform") or "")


# The trigger platform Home Assistant's own start comes from.
_HA_PLATFORM = "homeassistant"


def _is_ha_start(trigger: Mapping) -> bool:
    return _kind_of(trigger) == _HA_PLATFORM and trigger.get("event") == "start"


def _service_of(action: Mapping) -> str:
    return str(action.get("action") or action.get("service") or "")


def _minutes(v: Any) -> float | None:
    """A Home Assistant duration (`{hours, minutes, seconds}`, "HH:MM[:SS]", or seconds) in minutes."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v / 60
    if isinstance(v, Mapping):
        units = {"days": 1440, "hours": 60, "minutes": 1, "seconds": 1 / 60, "milliseconds": 1 / 60000}
        if not v or any(k not in units for k in v):
            return None
        try:
            return sum(float(n) * units[k] for k, n in v.items())
        except (TypeError, ValueError):
            return None
    parts = str(v).split(":")
    try:
        nums = [float(x) for x in parts]
    except ValueError:
        return None
    if len(nums) == 1:
        return nums[0] / 60
    if len(nums) in (2, 3):
        return nums[0] * 60 + nums[1] + (nums[2] / 60 if len(nums) == 3 else 0)
    return None


def _whole(n: float) -> int | float:
    return int(n) if float(n).is_integer() else round(n, 3)


def _target_ids(action: Mapping, expand: Callable[[dict], list[str]] | None) -> list[str]:
    """The entities an action targets (in `target` or `data`); devices and areas through `expand`."""
    target = dict(action.get("target") or {})
    data = action.get("data") or {}
    if "entity_id" in data and "entity_id" not in target:
        target["entity_id"] = data["entity_id"]
    named = _entities(target.get("entity_id"))
    others = {k: v for k, v in target.items() if k != "entity_id" and v}
    if not others:
        return named
    if expand is None:
        return named
    return [*named, *(e for e in expand(dict(target)) if e not in named)]


def _tariff(triggers: list, conditions: list, actions: list,
            expand: Callable[[dict], list[str]] | None) -> dict | None:
    states = [t for t in triggers if _kind_of(t) == "state"]
    starts = [t for t in triggers if _is_ha_start(t)]
    if len(states) != 1 or len(states) + len(starts) != len(triggers) or len(actions) != 1:
        return None
    t, act = states[0], actions[0]
    source = _entities(t.get("entity_id"))
    if len(source) != 1 or not source[0].startswith("binary_sensor.") or any(
            t.get(k) is not None for k in ("to", "from", "for", "attribute")):
        return None
    if _service_of(act) != "select.select_option":
        return None
    m = _TARIFF_OPTION.match(str((act.get("data") or {}).get("option") or "").strip())
    if m is None or m["src"] != source[0]:
        return None
    for c in conditions:
        h = _HAS_VALUE.match(str(c.get("value_template") or "").strip()) if c.get("condition") == "template" else None
        if h is None or h["src"] != source[0]:
            return None
    on, off = (m["a"], m["b"]) if m["v"] == "on" else (m["b"], m["a"])
    selects = _target_ids(act, expand)
    if not selects:
        return None
    return {"source": source[0], "selects": selects, "on_option": on, "off_option": off, "at_start": bool(starts)}


def _watchdog_message(template: str) -> str | None:
    """The old message with its two templates as `{name}` and `{since}`; None for any other template."""
    def word(m: re.Match) -> str:
        inside = m.group(0)
        if "to_state.name" in inside:
            return "{name}"
        if "last_changed" in inside or "last_updated" in inside or "last_reported" in inside:
            return "{since}"
        raise ValueError(inside)

    try:
        return _TEMPLATE.sub(word, template)
    except ValueError:
        return None


def _watchdog(triggers: list, conditions: list, actions: list,
              expand: Callable[[dict], list[str]] | None) -> dict | None:
    if not triggers or conditions or not actions:
        return None
    entities: list[str] = []
    minutes: set[float] = set()
    for t in triggers:
        if _kind_of(t) != "state" or t.get("to") != "unavailable" or t.get("from") is not None:
            return None
        n = _minutes(t.get("for"))
        if not n:
            return None
        minutes.add(n)
        entities += [e for e in _entities(t.get("entity_id")) if e not in entities]
    if len(minutes) != 1 or not entities:
        return None
    form: dict[str, Any] = {"entities": entities, "when": "unavailable", "for_min": _whole(minutes.pop()),
                            "title": WATCHDOG_DEFAULTS["title"], "message": WATCHDOG_DEFAULTS["message"],
                            "phone_message": WATCHDOG_DEFAULTS["phone_message"], "notify_targets": []}
    for act in actions:
        service, data = _service_of(act), act.get("data") or {}
        if service == "persistent_notification.create":
            message = _watchdog_message(str(data.get("message") or ""))
            if message is None or _TEMPLATE.search(str(data.get("title") or "")):
                return None
            form["title"] = str(data.get("title") or "")
            form["message"] = message
            if PERSISTENT not in form["notify_targets"]:
                form["notify_targets"].append(PERSISTENT)
        elif service.startswith("notify."):
            text = str(data.get("message") or "")
            if _TEMPLATE.search(text):
                return None
            form["phone_message"] = text
            phones = ([e for e in _target_ids(act, expand) if e.startswith("notify.")]
                      if service == "notify.send_message" else [service])
            form["notify_targets"] += [p for p in phones if p not in form["notify_targets"]]
        else:
            return None
    return form


def _restart(triggers: list, conditions: list, actions: list) -> dict | None:
    if conditions or len(triggers) != 1 or not _is_ha_start(triggers[0]):
        return None
    wait: float = 0
    if len(actions) == 2 and "delay" in actions[0]:
        n = _minutes(actions[0]["delay"])
        if n is None:
            return None
        wait, actions = n, actions[1:]
    if len(actions) != 1 or _service_of(actions[0]) != "hassio.addon_restart":
        return None
    addon = (actions[0].get("data") or {}).get("addon")
    if not addon or _TEMPLATE.search(str(addon)):
        return None
    return {"wait_min": _whole(wait), "action": {"kind": "addon_restart", "params": {"addon": str(addon)}}}


def raw_form(config: Mapping, expand: Callable[[dict], list[str]] | None = None) -> tuple[str, dict] | None:
    """A plain (non-blueprint) automation Roomwise recognises, as `(recipe id, form)`: Tariff sync
    (a binary sensor's changes set selects through an on/off template), Sensor watchdog (sensors
    `unavailable` `for` a while → notifications) or After Home Assistant starts (start, a delay,
    an add-on restart). `expand` turns a device or area target into entity ids (the phone's notify
    entity); without it only entities named outright are kept. Anything else: None."""
    if config.get("use_blueprint"):
        return None
    triggers = [t for t in _list(config.get("triggers", config.get("trigger"))) if isinstance(t, Mapping)]
    conditions = [c for c in _list(config.get("conditions", config.get("condition"))) if isinstance(c, Mapping)]
    actions = [a for a in _list(config.get("actions", config.get("action"))) if isinstance(a, Mapping)]
    if (form := _tariff(triggers, conditions, actions, expand)) is not None:
        return "tariff", form
    if (form := _watchdog(triggers, conditions, actions, expand)) is not None:
        return "watchdog", form
    if (form := _restart(triggers, conditions, actions)) is not None:
        return "ha_start", form
    return None


# --- All of them -------------------------------------------------------------------

_TARGETS = ("_target",)  # motion lights' period targets, the switch's toggle / on / off targets


def _expanded(inputs: Mapping, expand: Callable[[dict], list[str]]) -> dict:
    """The inputs with every target (and range light target) turned into `{"entity_id": [...]}`."""
    def one(v: Any) -> Any:
        return {"entity_id": list(expand(dict(v)))} if isinstance(v, Mapping) else v

    out = {k: one(v) if k.endswith(_TARGETS) else v for k, v in inputs.items()}
    if inputs.get("distance_ranges"):
        out["distance_ranges"] = [
            {k: one(v) if k.endswith(("_regular", "_dimmable")) else v for k, v in r.items()}
            for r in inputs["distance_ranges"]]
    return out


def _sentence_case(alias: str) -> str:
    """"Toilet Light" -> "Toilet light"; words in capitals ("LED") stay."""
    words = alias.split(" ")
    rest = [w.lower() if w[:1].isupper() and w[1:].islower() else w for w in words[1:]]
    return " ".join([words[0], *rest])


def _blueprint(config: Mapping) -> str | None:
    path = ((config.get("use_blueprint") or {}).get("path")) or ""
    return path.rsplit("/", 1)[-1].removesuffix(".yaml") or None


def _all_lights(form: Mapping) -> list[str]:
    out: list[str] = []
    groups = [form["lights"], *(r["lights"] for r in form["ranges"])]
    for lights in groups:
        for p in lights.values():
            out += [e for e in (*p["regular"], *p["dimmable"]) if e not in out]
    return out


def _unique(a: Automation, taken: set[str]) -> Automation:
    aid, n = a.id, 2
    while aid in taken:
        aid, n = f"{a.id}_{n}", n + 1
    taken.add(aid)
    return replace(a, id=aid)


def import_all(configs: list[dict], entity_of: Mapping[str, str], area_of: Callable[[list[str]], str | None],
               expand: Callable[[dict], list[str]], house: HouseSettings,
               topic_to_device: Mapping[str, str], helper_states: Mapping[str, str]) -> list[Imported]:
    """Every recognised automation as a Roomwise automation, switched off, replacing its old one.
    (`topic_to_device` and `helper_states` are for the wall-switch and recovery imports.)"""
    out: list[Imported] = []
    taken: set[str] = set()
    for config in configs:
        ha_id = str(config.get("id", ""))
        entity_id = entity_of.get(ha_id)
        blueprint = _blueprint(config)
        if entity_id is not None and blueprint is None:
            if (raw := raw_form(config, expand)) is not None:
                alias = str(config.get("alias") or ha_id)
                a = new_from_recipe(raw[0], None, raw[1], _sentence_case(alias))
                a = replace(_unique(a, taken), enabled=False, replaces=(Replaced("automation", entity_id, alias),))
                out.append(Imported(ha_id, entity_id, alias, a))
            continue
        if entity_id is None or blueprint not in (MOTION_BLUEPRINT, SWITCH_BLUEPRINT, APPLIANCE_BLUEPRINT,
                                                  RECOVERY_BLUEPRINT):
            continue
        alias = str(config.get("alias") or ha_id)
        inputs = dict((config.get("use_blueprint") or {}).get("input") or {})
        seed: dict[str, Any] = {}
        if blueprint == APPLIANCE_BLUEPRINT:
            form, ignored = appliance_form(inputs)
            a = new_from_recipe("appliance", None, form, form["appliance_name"] or _sentence_case(alias))
            overrides = {}
            a = replace(_unique(a, taken), enabled=False, overrides=overrides,
                        replaces=(Replaced("automation", entity_id, alias),))
            out.append(Imported(ha_id, entity_id, alias, a, ignored, {}))
            continue
        if blueprint == RECOVERY_BLUEPRINT:
            form, memory = recovery_form(inputs, helper_states)
            a = new_from_recipe("recovery", None, form, _sentence_case(alias))
            a = replace(_unique(a, taken), enabled=False, replaces=(Replaced("automation", entity_id, alias),))
            ignored = tuple(sorted(k for k in inputs if k not in _RECOVERY_INPUTS))
            out.append(Imported(ha_id, entity_id, alias, a, ignored,
                                {"memory": {RECOVERY_ROW: memory}} if memory else {}))
            continue
        if blueprint == SWITCH_BLUEPRINT:
            form, overrides, lights = wall_switch_form(_expanded(inputs, expand), topic_to_device, helper_states, house)
            a = new_from_recipe("wall_switch", area_of(_switch_lights(form)), form, _sentence_case(alias))
            known = _SWITCH_INPUTS
            seed = {"lights": lights} if lights else {}
        elif _is_staircase(alias, inputs):
            form = staircase_form(_expanded(inputs, expand))
            a = new_from_recipe("staircase", area_of(form["lights"]), form, STAIRCASE_NAME)
            overrides, known = {}, _STAIRCASE_INPUTS
        else:
            form, overrides = motion_light_form(_expanded(inputs, expand), house)
            a = new_from_recipe("motion_light", area_of(_all_lights(form)), form, _sentence_case(alias))
            known = _MOTION_INPUTS
        a = replace(_unique(a, taken), enabled=False, overrides=overrides,
                    replaces=(Replaced("automation", entity_id, alias),))
        ignored = tuple(sorted(k for k in inputs if k not in known))
        out.append(Imported(ha_id, entity_id, alias, a, ignored, seed))
    return out



# --- Gentle curtains, from the gentle_cover module's rooms -----------------------------

GENTLE_COVER = "gentle_cover"
_GENTLE_KEYS = {"open_duration": "open_min", "close_duration": "close_min", "step_interval": "every_s",
                "min_step": "min_step", "tilt_gentle": "tilt_gentle", "scale": "scale"}


def _points(curve: Any) -> list[tuple[float, float]] | None:
    try:
        return [(float(t), float(p)) for t, p in curve]
    except (TypeError, ValueError):
        return None


def _curve_of(curve: Any, direction: str) -> Any:
    """A preset's points by its name (as the recipe's form says it); any other curve as its points."""
    if isinstance(curve, str):
        return curve if curve in PRESETS[direction] else None
    points = _points(curve)
    if points is None:
        return None
    for name, preset in PRESETS[direction].items():
        if _points(preset) == points:
            return name
    return [list(p) for p in curve]


def gentle_curtains_form(data: Mapping, options: Mapping) -> dict:
    """A gentle_cover room's settings as the Gentle curtains form. Its gentle curtain's own curtains
    move gently; the room's normal curtain (full speed) has no counterpart here. A setting the room
    leaves out is gentle_cover's default (tilt: off)."""
    covers = _gentle_covers({"data": data, "options": options})
    form: dict[str, Any] = {"covers": [{"entity": e, "variant": "gentle"} for e in covers]}
    for old, new in _GENTLE_KEYS.items():
        if options.get(old) is not None:
            form[new] = options[old]
    form["tilt_gentle"] = bool(options.get("tilt_gentle", False))
    for direction in (OPEN, CLOSE):
        curve = _curve_of(options.get(f"{direction}_curve"), direction)
        if curve is not None:
            form[f"{direction}_curve"] = curve
    return form


def gentle_rooms(entries: list[Mapping], area_of: Callable[[str, list[str]], str | None]) -> dict[str, str]:
    """Room (its area id, else the room's name as a slug) → the gentle_cover entry id. A room whose
    gentle curtain is switched off is left out: it has nothing gentle to move over."""
    return {_room_key(e, area_of): str(e["entry_id"]) for e in entries if _has_gentle(e)}


def _room_key(entry: Mapping, area_of: Callable[[str, list[str]], str | None]) -> str:
    title = str(entry.get("title") or "")
    return area_of(title, _gentle_covers(entry)) or _slug(title)


def _gentle_covers(entry: Mapping) -> list[str]:
    """The curtains the room's gentle curtain moves (its own choice, even none; else all of them)."""
    options, data = entry.get("options") or {}, entry.get("data") or {}
    covers = options.get("gentle_covers", data.get("covers"))
    return [str(e) for e in covers or ()]


def _has_gentle(entry: Mapping) -> bool:
    """The room has a gentle curtain (gentle_cover lets a room switch it off)."""
    return (entry.get("options") or {}).get("gentle_enabled", True) is not False


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "room"


def gentle_cover_imports(entries: list[Mapping], area_of: Callable[[str, list[str]], str | None]) -> list[Imported]:
    """Each gentle_cover room (`{entry_id, title, data, options}`) as a Gentle curtains automation in
    its area (`area_of(title, curtains)`), switched off, replacing that entry. A room whose gentle
    curtain is switched off has nothing gentle to move over: it is left to gentle_cover."""
    out: list[Imported] = []
    taken: set[str] = set()
    for entry in entries:
        if not _has_gentle(entry):
            continue
        entry_id, title = str(entry["entry_id"]), str(entry.get("title") or "")
        area = area_of(title, _gentle_covers(entry))
        form = gentle_curtains_form(entry.get("data") or {}, entry.get("options") or {})
        alias = f"Gentle Cover · {title}"
        a = new_from_recipe("gentle_curtains", area, form, GENTLE_NAME)
        a = replace(a, id=f"gentle_curtains_{area or _slug(title)}")
        a = replace(_unique(a, taken), enabled=False, replaces=(Replaced(GENTLE_COVER, entry_id, alias),))
        out.append(Imported(entry_id, "", alias, a))
    return out


# --- Appliance, from the Appliance Cycle module's entries ------------------------------------

APPLIANCE_CYCLE = "appliance_cycle"
_APPLIANCE_CYCLE_KEYS = {"power_sensor": "power", "energy_sensor": "energy", "price_sensor": "price",
                         "start_power": "start_w", "start_duration": "start_min", "idle_power": "idle_w",
                         "finish_duration": "finish_min", "finished_timeout": "finished_min",
                         "rearm_lockout": "lockout_min"}


def appliance_cycle_form(title: str, options: Mapping) -> dict:
    """An Appliance Cycle entry's options as the Appliance form: its plug and its cycle's settings,
    named after the entry. `own_cycle` off: it reads the entry's sensor until switching on takes it over."""
    form: dict[str, Any] = {new: options[old] for old, new in _APPLIANCE_CYCLE_KEYS.items() if options.get(old) is not None}
    form["appliance_name"] = str(title)
    form["own_cycle"] = False
    return form


def appliance_cycle_replaced(entry_id: str, title: str) -> Replaced:
    return Replaced(APPLIANCE_CYCLE, entry_id, f"Appliance Cycle · {title}")


def appliance_cycle_imports(entries: list[Mapping], automations: Mapping[str, Automation],
                            sensor_of: Mapping[str, str],
                            area_of: Callable[[list[str]], str | None]) -> tuple[list[Imported], dict[str, dict]]:
    """Each Appliance Cycle entry (`{entry_id, title, options}`; `sensor_of`: its cycle sensor's entity
    id). An Appliance automation already reading that sensor gets the entry's form values (its own
    name, notices and targets kept) and the entry added to what it replaces: returned as updates,
    `{automation_id: {"form", "replaces"}}`. Any other entry becomes a new Appliance automation,
    switched off, reading the entry's sensor and replacing the entry."""
    out: list[Imported] = []
    updates: dict[str, dict] = {}
    taken: set[str] = set(automations)
    for entry in entries:
        entry_id, title = str(entry["entry_id"]), str(entry.get("title") or "")
        form = appliance_cycle_form(title, entry.get("options") or {})
        sensor = sensor_of.get(entry_id)
        replaced = appliance_cycle_replaced(entry_id, title)
        reader = next((a for a in automations.values() if sensor and a.recipe is not None
                       and a.recipe.id == "appliance" and a.recipe.form.get("cycle_sensor") == sensor), None)
        if reader is not None:
            merged = {**dict(reader.recipe.form), **form}
            # its own name kept, an empty one too: the notices' words don't change at the upgrade
            merged["appliance_name"] = reader.recipe.form.get("appliance_name") or ""
            replaces = reader.replaces if replaced in reader.replaces else (*reader.replaces, replaced)
            updates[reader.id] = {"form": merged, "replaces": replaces}
            continue
        form["cycle_sensor"] = sensor
        a = new_from_recipe("appliance", area_of([form["power"]] if form.get("power") else []), form, title or "Appliance")
        a = replace(_unique(a, taken), enabled=False, replaces=(replaced,))
        out.append(Imported(entry_id, "", replaced.name, a))
    return out, updates


# --- Hand-made helpers an imported automation named (for "No longer used") -------------------

HELPER_DOMAINS = ("input_boolean", "counter", "input_number", "input_datetime", "timer")
_HELPER_ID = re.compile(r"\b(?:" + "|".join(HELPER_DOMAINS) + r")\.[a-z0-9_]+\b")
_MOTION_RECIPES = ("motion_light", "staircase", "wall_switch")


def _texts(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for k, v in value.items():
            yield from _texts(k)
            yield from _texts(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _texts(v)


def helpers_named(config: Mapping, recipe_id: str | None, alias: str = "") -> dict[str, str]:
    """Every `input_boolean.*`, `counter.*`, `input_number.*`, `input_datetime.*` and `timer.*` an
    old automation's config names (templates included) → the words why it was there, now that the
    automation it became does that itself."""
    out: dict[str, str] = {}
    for text in _texts(config):
        for eid in _HELPER_ID.findall(text):
            out.setdefault(eid, _why(eid, recipe_id, alias))
    return out


def _why(eid: str, recipe_id: str | None, alias: str) -> str:
    domain = eid.split(".", 1)[0]
    if recipe_id == "recovery":
        return "the old power-cycle automation’s counter" if domain == "counter" else "the old power-cycle automation’s memory"
    if recipe_id == "tariff":
        return "now a zone price in Settings › Electricity tariff"
    if recipe_id in _MOTION_RECIPES and domain == "input_boolean":
        return "the old motion light’s “turned off by hand” memory · Roomwise remembers it now"
    return f"named by the old automation “{alias}”" if alias else "named by an old automation"


# --- Import at any time: what each automation in Home Assistant becomes ----------------------

@dataclass(frozen=True)
class Candidate:
    """One automation in Home Assistant (or an Appliance Cycle entry) on the Import list.

    `becomes`: a recipe, your own steps, already in Roomwise, or unreadable (`why` says what Roomwise
    can't read). `note`: the small line under its name ("blueprint: motion light · Hallway",
    "3 buttons · Kitchen", "time 07:30 → cover open · Bedroom", "imported on 12 Dec as “Staircase”")."""

    ha_id: str
    entity_id: str
    alias: str
    area_id: str | None
    becomes: Literal["recipe", "own", "already", "unreadable"]
    recipe: str | None
    note: str
    why: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"ha_id": self.ha_id, "entity_id": self.entity_id, "alias": self.alias, "area_id": self.area_id,
                "becomes": self.becomes, "recipe": self.recipe, "note": self.note, "why": self.why}


_TEMPLATE_CONDITION = "a template condition Roomwise can’t read"
_HAS_TEMPLATE = "a template Roomwise can’t read"
_UNREADABLE_STEP = {"delay": "a delay between steps", "choose": "a choose block", "if": "an if-then block",
                    "repeat": "a repeat block", "wait_template": "a wait for a template",
                    "wait_for_trigger": "a wait for a trigger", "parallel": "steps run side by side",
                    "sequence": "a sequence block", "variables": "variables", "stop": "a stop step",
                    "event": "an event it fires", "scene": "a scene it turns on", "condition": "a condition between steps"}


class _Unreadable(Exception):
    pass


def _no_template(v: Any) -> None:
    if any(_TEMPLATE.search(t) for t in _texts(v)):
        raise _Unreadable(_HAS_TEMPLATE)


def _seconds(v: Any) -> float | None:
    n = _minutes(v)
    if n is None:
        raise _Unreadable("a duration Roomwise can’t read")
    return _whole(n * 60)


def _clock(v: Any) -> str:
    text = str(v or "")
    parts = text.split(":")
    if len(parts) not in (2, 3) or not all(p.isdigit() and len(p) == 2 for p in parts):
        raise _Unreadable("a time trigger at a helper’s time" if "." in text else "a time Roomwise can’t read")
    if len(parts) == 3 and parts[2] == "00":
        parts = parts[:2]
    return ":".join(parts)


def _own_triggers(triggers: list) -> list[Trigger]:
    out: list[Trigger] = []
    for t in triggers:
        kind = _kind_of(t)
        _no_template(t)
        if kind == "state":
            if t.get("attribute") is not None:
                raise _Unreadable("a trigger on an attribute")
            if t.get("not_to") is not None or t.get("not_from") is not None:
                raise _Unreadable("a trigger on what a state is not")
            entities = _entities(t.get("entity_id"))
            if not entities:
                raise _Unreadable("a state trigger with no entity")
            for_s = _seconds(t["for"]) if t.get("for") is not None else None
            out += [Trigger("state", entity=e, to=t.get("to"), from_=t.get("from"), for_s=for_s or None)
                    for e in entities]
        elif kind == "time":
            out += [Trigger("time", at=_clock(at)) for at in _list(t.get("at"))]
        elif _is_ha_start(t):
            out.append(Trigger("ha_start"))
        else:
            raise _Unreadable(f"a {kind or 'kind of'} trigger Roomwise can’t read")
    if not out:
        raise _Unreadable("no trigger")
    return out


def _own_conditions(conditions: list) -> list[Condition]:
    out: list[Condition] = []
    for c in conditions:
        kind = str(c.get("condition") or "")
        if kind == "template":
            raise _Unreadable(_TEMPLATE_CONDITION)
        _no_template(c)
        if kind == "and":
            out += _own_conditions([x for x in _list(c.get("conditions")) if isinstance(x, Mapping)])
        elif kind == "state":
            if c.get("attribute") is not None:
                raise _Unreadable("a condition on an attribute")
            entities = _entities(c.get("entity_id"))
            if not entities or c.get("for") is not None or c.get("match") == "any":
                raise _Unreadable("a state condition Roomwise can’t read")
            state = c.get("state")
            is_ = list(state) if isinstance(state, (list, tuple)) else state
            out += [Condition("state", entity=e, is_=is_) for e in entities]
        elif kind == "numeric_state":
            entities = _entities(c.get("entity_id"))
            above, below = c.get("above"), c.get("below")
            if (not entities or c.get("attribute") is not None or c.get("value_template") is not None
                    or not all(v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)) for v in (above, below))
                    or (above is None and below is None)):
                raise _Unreadable("a number condition Roomwise can’t read")
            out += [Condition("numeric", entity=e, above=above, below=below) for e in entities]
        elif kind == "time":
            raise _Unreadable("a time condition Roomwise can’t read")
        else:
            raise _Unreadable(f"an “{kind}” condition Roomwise can’t read" if kind else "a condition Roomwise can’t read")
    return out


_ON_OFF = {"turn_on": "turn_on", "turn_off": "turn_off", "toggle": "toggle"}


def _own_action(act: Mapping, expand: Callable[[dict], list[str]] | None) -> Action:
    for key, words in _UNREADABLE_STEP.items():
        if key in act and not _service_of(act):
            raise _Unreadable(words)
    service = _service_of(act)
    if not service:
        raise _Unreadable("a step Roomwise can’t read")
    _no_template(act)
    domain, _, verb = service.partition(".")
    data = {k: v for k, v in dict(act.get("data") or {}).items() if k != "entity_id"}
    targets = tuple(_target_ids(act, expand))
    if domain == "light" and verb in ("turn_on", "turn_off"):
        if verb == "turn_off" and not data:
            return Action("light_off", targets)
        if verb == "turn_on" and set(data) <= {"brightness_pct"}:
            pct = data.get("brightness_pct")
            if pct is not None and not (isinstance(pct, (int, float)) and not isinstance(pct, bool)):
                raise _Unreadable(_HAS_TEMPLATE)
            return Action("light_on", targets, brightness=int(pct) if pct is not None else None)
        raise _Unreadable(f"light settings Roomwise can’t carry ({', '.join(sorted(data))})")
    if domain in ("homeassistant", "switch", "fan") and verb in _ON_OFF and not data:
        return Action(_ON_OFF[verb], targets)
    if domain in ("switch", "fan", "cover"):
        return Action("service", targets, params={"service": service, "data": data} if data else {"service": service})
    if domain == "select" and verb == "select_option" and set(data) == {"option"}:
        return Action("select", targets, params={"option": data["option"]})
    if domain == "notify":
        words = {k: str(v) for k, v in data.items() if k in ("title", "message")}
        if set(data) - {"title", "message"}:
            raise _Unreadable("notification data Roomwise can’t carry")
        to = tuple(t for t in targets if t.startswith("notify.")) if verb == "send_message" else (service,)
        if not to:
            raise _Unreadable("a notification with no one to tell")
        return Action("notify", to, params=words)
    if service == "persistent_notification.create" and set(data) <= {"title", "message", "notification_id"}:
        return Action("notify", (PERSISTENT,), params={k: str(v) for k, v in data.items() if k in ("title", "message")})
    raise _Unreadable(f"the action {service} Roomwise can’t run")


def own_steps(config: Mapping, expand: Callable[[dict], list[str]] | None = None) -> tuple[Row, ...] | str:
    """A plain automation as your own steps (a WHEN row, its IF rows, its THEN rows), or the first
    thing Roomwise can't read, in plain words ("a template condition Roomwise can’t read", "a delay
    between steps", "a choose block")."""
    triggers = [t for t in _list(config.get("triggers", config.get("trigger"))) if isinstance(t, Mapping)]
    conditions = [c for c in _list(config.get("conditions", config.get("condition"))) if isinstance(c, Mapping)]
    actions = [a for a in _list(config.get("actions", config.get("action"))) if isinstance(a, Mapping)]
    if config.get("use_blueprint"):
        return "a blueprint Roomwise has no recipe for"
    try:
        when = _own_triggers(triggers)
        ifs = _own_conditions(conditions)
        thens = [_own_action(a, expand) for a in actions]
    except _Unreadable as err:
        return str(err)
    if not thens:
        return "nothing it does"
    rows = [Row("when", "when", triggers=tuple(when))]
    rows += [Row(f"if.{i}", "if", condition=c) for i, c in enumerate(ifs, 1)]
    rows += [Row(f"then.{i}", "then", action=a) for i, a in enumerate(thens, 1)]
    return tuple(rows)


# --- the small line under each ---

_RECIPE_NOTE = {"motion_light": "blueprint: motion light", "staircase": "blueprint: motion light",
                "appliance": "blueprint: appliance notify", "recovery": "blueprint: power-cycle recovery",
                "tariff": "tariff sync", "watchdog": "sensor watchdog", "ha_start": "after Home Assistant starts"}


def _with_area(text: str, area: str | None) -> str:
    return f"{text} · {area}" if area else text


def _trigger_words(t: Trigger, names: Mapping[str, str]) -> str:
    if t.kind == "time":
        return f"time {t.at}"
    if t.kind == "ha_start":
        return "Home Assistant starts"
    name = names.get(t.entity or "") or t.entity or ""
    return f"{name} {t.to}" if t.to is not None else f"{name} changes"


def _action_words(a: Action) -> str:
    if a.kind in ("light_on", "light_off"):
        return f"light {a.kind.removeprefix('light_')}"
    if a.kind in ("turn_on", "turn_off"):
        return a.kind.replace("_", " ")
    if a.kind == "service":
        domain, _, verb = str(a.params.get("service", "")).partition(".")
        verb = verb.replace(f"_{domain}", "").replace("_", " ")
        return f"{domain} {verb}"
    return {"select": "select option", "notify": "notify"}.get(a.kind, a.kind)


def own_note(rows: tuple[Row, ...], names: Mapping[str, str], area: str | None) -> str:
    """"time 07:30 → cover open · Bedroom"."""
    when = next(r for r in rows if r.kind == "when")
    does = [_action_words(r.action) for r in rows if r.kind == "then" and r.action is not None]
    first = _trigger_words(when.triggers[0], names) + (" …" if len(when.triggers) > 1 else "")
    return _with_area(f"{first} → {', '.join(dict.fromkeys(does))}", area)


def _recipe_note(a: Automation, area: str | None) -> str:
    if a.recipe is not None and a.recipe.id == "wall_switch":
        n = len(a.recipe.form.get("buttons") or {})
        return _with_area(f"{n} button{'s' if n != 1 else ''}", area)
    return _with_area(_RECIPE_NOTE.get(a.recipe.id if a.recipe else "", "a recipe"), area)


def already_note(name: str | None, at: datetime | None, tz: tzinfo | None) -> str:
    """"imported on 12 Dec as “Staircase”"."""
    when = f" on {at.astimezone(tz).day} {at.astimezone(tz).strftime('%b')}" if at is not None else ""
    return f"imported{when} as “{name}”" if name else f"imported{when}"


def survey(configs: list[dict], entity_of: Mapping[str, str], area_of: Callable[[list[str]], str | None],
           expand: Callable[[dict], list[str]], imported: Mapping[str, tuple[str | None, datetime | None]], *,
           house: HouseSettings | None = None, topics: Mapping[str, str] | None = None,
           helper_states: Mapping[str, str] | None = None, area_name: Callable[[str | None], str | None] | None = None,
           names: Mapping[str, str] | None = None, tz: tzinfo | None = None) -> list[Candidate]:
    """Every automation in `automations.yaml` with what it becomes: a recipe (`import_all` knows
    it), your own steps (`own_steps` reads it), already in Roomwise (`imported`: HA id → the name of
    the Roomwise automation it became and when), or unreadable and why. In the file's order."""
    house = house or HouseSettings()
    names = names or {}
    area_name = area_name or (lambda a: a)
    out: list[Candidate] = []
    for config in configs:
        ha_id = str(config.get("id", ""))
        alias = str(config.get("alias") or ha_id or "An automation without a name")
        entity_id = entity_of.get(ha_id, "")
        if ha_id in imported:
            name, at = imported[ha_id]
            out.append(Candidate(ha_id, entity_id, alias, None, "already", None, already_note(name, at, tz)))
            continue
        if not entity_id:
            out.append(Candidate(ha_id, "", alias, None, "unreadable", None, "",
                                 "no id in automations.yaml, so Roomwise can’t switch it off"))
            continue
        try:
            found = import_all([config], entity_of, area_of, expand, house, topics or {}, helper_states or {})
        except Exception:  # noqa: BLE001 - a shape Roomwise doesn't expect: read as plain steps instead
            found = []
        if found:
            a = found[0].automation
            out.append(Candidate(ha_id, entity_id, alias, a.area_id, "recipe", a.recipe.id if a.recipe else None,
                                 _recipe_note(a, area_name(a.area_id))))
            continue
        rows = own_steps(config, expand)
        if isinstance(rows, str):
            out.append(Candidate(ha_id, entity_id, alias, None, "unreadable", None, "", rows))
            continue
        area = area_of(own_targets(rows))
        out.append(Candidate(ha_id, entity_id, alias, area, "own", None, own_note(rows, names, area_name(area))))
    return out


def own_targets(rows) -> list[str]:
    """What own steps switch (for the area they are in)."""
    return [t for r in rows if r.kind == "then" and r.action is not None and r.action.kind != "notify"
            for t in r.action.targets]


def switch_on_words(a: Automation, cycle_id: str | None) -> dict[str, str] | None:
    """The switch-on question and foot line of an automation replacing an Appliance Cycle entry (the
    canvas's words); None for any other."""
    entries = [r for r in a.replaces if r.kind == APPLIANCE_CYCLE]
    if not entries:
        return None
    titles = [r.name.removeprefix("Appliance Cycle · ") for r in entries]
    named = " and ".join(f"“{t}”" for t in titles)
    takes = f" and Roomwise takes over {cycle_id}" if cycle_id else ""
    question = (f"Switch on {a.name}? This turns off the Appliance Cycle entr{'y' if len(entries) == 1 else 'ies'} "
                f"{named}{takes}. Same entity id, so its history, dashboards and other automations carry on. "
                "The cycle running now is picked up where it is.")
    parts = [f"the Appliance Cycle entr{'y' if len(entries) == 1 else 'ies'} {named}"]
    olds = [r.name for r in a.replaces if r.kind == "automation"]
    if olds:
        parts.append(f"the old automation{'s' if len(olds) > 1 else ''} " + " and ".join(f"“{n}”" for n in olds))
    return {"question": question, "foot": "Replaces " + " and ".join(parts)}
