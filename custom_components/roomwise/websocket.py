"""The websocket API the sidebar page calls. Every command is admin-only, typed `roomwise/…`.

- `subscribe`: the page's data (`view.build_data`, plus the house settings) now and after every
  change; when Roomwise unloads, a last event `{closed: true}`, then the error `closed`.
- One automation: `automation/get`, `save` (form or rows, name, overrides: `{ok}` or
  `{errors: {field | row id: words}}`), `quick` (one stepper of the expanded row, saved at once),
  `create` (from a recipe, or your own steps: `rows`), `enable` (error `old_on` with the old ones'
  `names`), `disable`, `edit_steps`, `delete` (one that makes helpers asks first: `{confirm, used}`);
  `steps/view` words rows being edited; `automation/dump` and `automation/load` (the YAML tab: its text,
  and the text checked and saved, or its problems with their lines); `automation/follow` (an automation with
  its own steps follows the recipe it was made from again).
- Helpers: `helper/rename` (a helper's entity id; asked first), `made` (every helper Roomwise makes).
- The electricity tariff: `tariff/get`, `tariff/save` (`{errors: {zones}}` or `{ok}`), `tariff/enable`
  (error `old_on` with the old ones' `names`, as an automation's), `tariff/disable`.
- Settings: `house/get`, `house/save`, `lights/save` (a dimmable light's own steps and start-low);
  `engine/get`, `engine/save` (Settings › Roomwise: pause all, catch up, gone after, keep, notify targets).
- Import from Home Assistant: `import/list {show: new|all}` (`{line, rows}`), `import/run {ids}`
  (`{created}`: each switched off, its old one left running).
- `recipes` (My recipes, the Library, and the New automation tiles with each recipe's fields for a
  draft), `activity`, `trips`.
- One recipe: `recipe/get`, `check` (the editor's problems), `complete` (what fits at the cursor),
  `add` (a Library recipe to My recipes), `new` (from scratch or an automation's steps), `save`
  (its automations follow; asked first), `update` (take the Library's version, or keep mine);
  `automation/make_setting` ("Make it a setting": this one only, or in the recipe).
- Pickers: `candidates {role}` (entities for a field, the areas, Zigbee2MQTT switches),
  `switch/buttons`, `switch/listen` (each press on a switch, as it happens).

An automation is named by `automation_id`, a recipe by `recipe_id` (a message's own `id` is the
websocket's). A command
sent while Roomwise is not loaded gets the error `not_loaded`.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import asdict, replace
from datetime import date, datetime, time, timedelta
from functools import wraps
from pathlib import Path
from typing import Any

import voluptuous as vol
import yaml
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import messages
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import activity, automation_yaml, electricity, importing, moving, recipes, trips, unused, usage, view, zigbee
from .const import DOMAIN, PRESENCE_CLASSES
from .coordinator import RecipeBusy
from .house import EngineSettings, HouseSettings, resolve, validate_engine, validate_house
from .model import Automation, Replaced, row_from_dict, row_to_dict, validate_rows
from .helper_specs import unique_id
from .block_book import FOLDER as BLOCK_FOLDER
from .block_book import BlockInUse
from .recipe_book import FOLDER, RecipeInUse
from .recipes import kinds_buttons, words
from .recipes.compile import build_rows, template_rows
from .recipes import apply, edit
from .recipes.blockfile import BlockFile, complete_block, parse_block
from .recipes.expand import _given
from .recipes.fileformat import Input, RecipeFile, complete, dump, form_sections, keep_comments, parse
from .recipes.kinds import KINDS, filled
from .tariff_zones import Tariff, Zone, overlaps, with_ids
from .tariff_zones import check as check_zones

ERR_NOT_LOADED = "not_loaded"
ERR_CLOSED = "closed"
ERR_BUSY = "busy"
ERR_IN_USE = "in_use"
NO_NAME = "Give it a name."
ACTIVITY_DAYS = 14
_RECIPE_ID = vol.Match(r"^[a-z0-9_]+$")  # a file name under /config/roomwise/recipes/, never a path
_BLOCK_ID = vol.Match(r"^[a-z][a-z0-9_]*$")  # a file name under /config/roomwise/blocks/, never a path

# A form's own checks, by recipe (the others take what their pickers allow).
_FORM_CHECKS: dict[str, Callable[[Mapping], dict[str, str]]] = {"wall_switch": kinds_buttons.validate}

# Picker role → (domains, device classes or None for any); "switch" lists Zigbee2MQTT switches.
ROLES: dict[str, tuple[tuple[str, ...], tuple[str, ...] | None]] = {
    "light": (("light",), None),
    "presence": (("binary_sensor",), PRESENCE_CLASSES),
    "distance": (("sensor",), ("distance",)),
    "humidity": (("sensor",), ("humidity",)),
    "power": (("sensor",), ("power",)),
    "voltage": (("sensor",), ("voltage",)),
    "fan": (("fan", "switch"), None),
    "plug": (("switch",), None),
    "cover": (("cover",), None),
    "select": (("select",), None),
    "notify": (("notify",), None),
    "sensor": (("sensor", "binary_sensor"), None),
    "switch": ((), None),
}
LENGTH_UNITS = ("m", "cm", "mm", "km", "in", "ft", "yd", "mi")
PERSISTENT = {"entity_id": "persistent", "name": "Home Assistant notifications", "area": None}


# --- plumbing ----------------------------------------------------------------------------

def _command(schema: dict, *, is_async: bool = True):
    """A Roomwise command: admin-only; the handler gets the coordinator (`not_loaded` without one)."""
    def wrap(func):
        @wraps(func)
        async def run_async(hass, connection, msg):
            if (co := _coordinator(hass, connection, msg)) is not None:
                await func(hass, connection, msg, co)

        @wraps(func)
        def run(hass, connection, msg):
            if (co := _coordinator(hass, connection, msg)) is not None:
                func(hass, connection, msg, co)

        handler = websocket_api.async_response(run_async) if is_async else callback(run)
        return websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/{schema.pop('type')}", **schema})(
            websocket_api.require_admin(handler))
    return wrap


def _coordinator(hass: HomeAssistant, connection, msg):
    from . import runtime_of

    rt = runtime_of(hass)
    if rt is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Roomwise is not loaded")
        return None
    return rt.coordinator


def _automation(connection, msg, co) -> Automation | None:
    a = co.config.automations.get(msg["automation_id"])
    if a is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no automation {msg['automation_id']}")
    return a


def _page(co) -> dict:
    return {**co.data, "house": co.config.house.to_dict()}


def _form_errors(recipe_id: str, form: Mapping) -> dict[str, str]:
    check = _FORM_CHECKS.get(recipe_id)
    return check(form) if check is not None else {}


def _overrides(values: Mapping) -> dict[str, Any]:
    """An automation's own settings as stored: `None` ("same as Settings") left out, also inside maps."""
    out: dict[str, Any] = {}
    for k, v in values.items():
        if isinstance(v, Mapping):
            v = {sk: sv for sk, sv in v.items() if sv is not None} or None
        if v is not None:
            out[k] = v
    return out


def _rows(connection, msg) -> tuple | None:
    """The message's rows, or None after an `invalid_format` error."""
    try:
        return tuple(row_from_dict(r) for r in msg["rows"])
    except (KeyError, TypeError, ValueError) as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"A step can't be read: {err}")
        return None


def _row_errors(rows, co, stored=()) -> dict[str, str]:
    """{row id: what is wrong}. `stored`: the rows the automation has now. A step left exactly as it is
    keeps what it already says about itself (`RowProblem.local`: a limit stored with no sensor): it is
    shown and listed, never a reason to refuse a change somewhere else."""
    kept = {r.id: row_to_dict(r) for r in _walk_rows(stored)}
    mine = {r.id: row_to_dict(r) for r in _walk_rows(rows)}
    errors: dict[str, str] = {}
    for problem in validate_rows(rows, replace(co.known(), needs_sensor=True)):
        if problem.local and problem.row_id in kept and kept[problem.row_id] == mine.get(problem.row_id):
            continue
        errors[problem.row_id] = f"{errors[problem.row_id]} {problem.text}" if problem.row_id in errors else problem.text
    return errors


def _walk_rows(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk_rows(sub)


def _house_values_stay_put(a: Automation, form: dict, overrides: Mapping) -> tuple[dict, dict]:
    """A house-linked field the automation sets through its overrides (night brightness, say) is
    shown in its form; what comes back for it is kept in the overrides, never in the form too."""
    own = {k: dict(v) if isinstance(v, Mapping) else v for k, v in overrides.items()}
    for f in recipes.RECIPES[a.recipe.id].fields if a.recipe.id in recipes.RECIPES else ():
        if f.house_key is None or a.recipe.form.get(f.key) is not None or form.get(f.key) is None:
            continue
        key, _, sub = f.house_key.partition(".")
        held = own.get(key)
        if sub and isinstance(held, Mapping) and held.get(sub) is not None:
            own[key] = {**held, sub: form[f.key]}
        elif not sub and held is not None:
            own[key] = form[f.key]
        else:
            continue
        form[f.key] = None
    return form, own


def _and(names: list[str]) -> str:
    quoted = [f"‘{n}’" for n in names]
    return quoted[0] if len(quoted) == 1 else ", ".join(quoted[:-1]) + " and " + quoted[-1]


# --- the page's data -----------------------------------------------------------------------

@_command({"type": "subscribe"}, is_async=False)
def ws_subscribe(hass, connection, msg, co) -> None:
    msg_id = msg["id"]
    last: list[dict] = []

    @callback
    def push() -> None:
        page = _page(co)
        if last and last[0] == page:
            return  # nothing the page shows has changed
        last[:] = [page]
        connection.send_event(msg_id, page)

    @callback
    def closed() -> None:
        if connection.subscriptions.pop(msg_id, None) is not None:
            remove_listener()
            # an event first: a client whose subscription had already started only hears events
            connection.send_event(msg_id, {"closed": True})
            connection.send_error(msg_id, ERR_CLOSED, "Roomwise was unloaded")

    remove_listener = co.async_add_listener(push, page=True)
    remove_stop = co.async_on_stop(closed)

    @callback
    def unsubscribe() -> None:
        remove_listener()
        remove_stop()

    connection.subscriptions[msg_id] = unsubscribe
    connection.send_result(msg_id)
    push()


# --- one automation --------------------------------------------------------------------------

@_command({"type": "automation/get", vol.Required("automation_id"): str}, is_async=False)
def ws_get(hass, connection, msg, co) -> None:
    if (a := _automation(connection, msg, co)) is not None:
        # can_import: whether "Delete, import the old one again" can bring a copy back
        connection.send_result(msg["id"], {**view.automation_detail(co, a.id, dt_util.utcnow()),
                                           "can_import": co.imports_on})


def _area_error(hass: HomeAssistant, area_id: str | None) -> dict[str, str]:
    if area_id is None or ar.async_get(hass).async_get_area(area_id) is not None:
        return {}
    return {"area_id": "There is no such room in Home Assistant."}


def _replaces(hass: HomeAssistant, a: Automation, entity_ids: list[str]) -> tuple[tuple[Replaced, ...], dict[str, str]]:
    """The old HA automations this one replaces, as picked (what else it replaces — a gentle_cover
    room — is kept). An old one still on can't be added while this one is on: both would act."""
    kept = tuple(r for r in a.replaces if r.kind != "automation")
    had = {r.id: r for r in a.replaces if r.kind == "automation"}
    out: list[Replaced] = []
    for eid in dict.fromkeys(entity_ids):
        state = hass.states.get(eid)
        if not eid.startswith("automation.") or (state is None and er.async_get(hass).async_get(eid) is None):
            return (), {"replaces": f"{eid} is not an automation in Home Assistant."}
        if eid not in had and a.enabled and state is not None and state.state == "on":
            return (), {"replaces": f"‘{state.name}’ is still on: switch this automation off first, then on with "
                                    "“turn the old one off”."}
        out.append(had.get(eid) or Replaced("automation", eid, state.name if state is not None else eid))
    return (*kept, *out), {}


def _gone_words(gone: list[dict]) -> str:
    """"Its sensor Hall count (sensor.hall_count) is removed from Home Assistant." """
    kinds = {h["sub"] for h in gone}
    kind = kinds.pop() if len(kinds) == 1 else "helper"
    items = [f"{h['name']} ({h['id']})" for h in gone]
    listed = items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
    if len(gone) == 1:
        return f"Its {kind} {listed} is removed from Home Assistant."
    return f"Its {kind}s {listed} are removed from Home Assistant."


async def _ask_removal(hass, connection, msg, co, gone: list[dict], question: str, extra: Mapping | None = None) -> bool:
    """Helpers a save would take away, asked first with where each is used: `{confirm, used}`
    (True: asked, nothing saved). With `confirm: true` the caller saves, then removes them."""
    if not gone or msg.get("confirm"):
        return False
    used: list[str] = []
    for h in gone:
        used += await usage.async_where_used(hass, co, h["id"])
    connection.send_result(msg["id"], {"confirm": f"{question} {_gone_words(gone)}", "used": list(dict.fromkeys(used)),
                                       **(extra or {})})
    return True


async def _store(connection, msg, co, new: Automation, errors: dict[str, str]) -> bool:
    """A page save: refused with `{errors}` (nothing stored) if anything about it can't run — the
    dry run builds, watches and steps it first. One that would take helpers out of Home Assistant
    (an optional helper switched off, an appliance's plug cleared) asks first: `{confirm, used}`;
    sent again with `confirm: true`, it is saved and they are removed. Stored under the automation's
    lock, its on/off and pause as they are then (a switch-on in flight is never undone)."""
    if not errors:
        errors = co.check(new)
    if errors:
        connection.send_result(msg["id"], {"errors": errors})
        return False
    old = co.config.automations.get(new.id)
    gone = co.helpers.removed_by(co.helpers.specs_of(old), co.helpers.specs_of(new)) if old is not None else []
    if await _ask_removal(co.hass, connection, msg, co, gone, f"Save {new.name}?"):
        return False
    try:
        await co.async_put_automation(new, keep_switch=True)
    except HomeAssistantError as err:  # a power-cycle mid-way can't lose its row
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return False
    if gone:
        await co.helpers.async_remove_entities(gone)
    return True


@_command({"type": "automation/save", vol.Required("automation_id"): str, vol.Exclusive("form", "what"): dict,
           vol.Exclusive("rows", "what"): [dict], vol.Optional("name"): str, vol.Optional("overrides"): dict,
           vol.Optional("area_id"): vol.Any(str, None), vol.Optional("replaces"): [str],
           vol.Optional("confirm", default=False): bool})
async def ws_save(hass, connection, msg, co) -> None:
    if (a := _automation(connection, msg, co)) is None:
        return
    errors: dict[str, str] = {}
    new = a
    if "name" in msg:
        name = msg["name"].strip()
        if name:
            new = replace(new, name=name)
        else:
            errors["name"] = NO_NAME
    if "area_id" in msg:
        errors.update(_area_error(hass, msg["area_id"]))
        new = replace(new, area_id=msg["area_id"])
    if "replaces" in msg:
        replaces, err = _replaces(hass, a, msg["replaces"])
        errors.update(err)
        new = replace(new, replaces=replaces) if not err else new
    if "overrides" in msg:
        own = _overrides(msg["overrides"])
        errors.update(validate_house(own))
        new = replace(new, overrides=own)
    if "form" in msg:
        if a.recipe is None:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"{a.name} has its own steps, not a form")
            return
        given = recipes.known_fields(a.recipe.id, msg["form"])
        errors.update(recipes.form_errors(a.recipe.id, given))
        form, own = _house_values_stay_put(a, {**a.recipe.form, **given}, new.overrides)
        errors.update(_form_errors(a.recipe.id, form))
        new = replace(new, recipe=replace(a.recipe, form=form), overrides=own)
    if "rows" in msg:
        if (rows := _rows(connection, msg)) is None:
            return
        errors.update(_row_errors(rows, co, co.rows_of(a)))
        # changing a step makes them the automation's own; the recipe, and the others made from it, stay as they are
        new = recipes.made_own(new, rows, co.config.house)
    if await _store(connection, msg, co, new, errors):
        connection.send_result(msg["id"], {"ok": True})


def _shown_level(q: Mapping) -> float | None:
    try:
        return float(q["val"]) * float(q.get("scale") or 1)
    except (KeyError, TypeError, ValueError):
        return None


def _quick_value(a: Automation, q: Mapping, field: str, value: float) -> tuple[Automation | None, str | None]:
    """The automation with one stepper's value set. A house-linked value it follows the house for
    (or already sets in its overrides) goes into its overrides, one period at a time; else the form."""
    key, _, sub = field.partition(".")
    f = next(x for x in recipes.RECIPES[a.recipe.id].fields if x.key == key)
    if q["unit"] == "%" and not 1 <= value <= 100:
        return None, "From 1 to 100 %."
    if not sub and (err := recipes.form_errors(a.recipe.id, {key: value}).get(key)):
        return None, err
    form = dict(a.recipe.form)
    own = {k: dict(v) if isinstance(v, Mapping) else v for k, v in a.overrides.items()}
    if f.kind == "period_lights":  # lights by time of day: the dimmable lights of the period at the level shown
        lights = copy.deepcopy(dict(form.get(key) or {}))
        p = dict(lights.get(sub) or {})
        have, shown = p.get("levels") or {}, _shown_level(q)
        # a light with a level of its own that is not the one shown keeps it: the stepper moves the lights that share it
        p["levels"] = {**have, **{e: value for e in p.get("dimmable") or () if shown is None or have.get(e, shown) == shown}}
        form[key] = {**lights, sub: p}
    elif f.house_key is not None and form.get(key) is None:
        hkey, _, hsub = f.house_key.partition(".")
        hsub = hsub or sub
        if hsub:
            own[hkey] = {**(own.get(hkey) or {}), hsub: value}
        else:
            own[hkey] = value
    elif sub:
        form[key] = {**(form.get(key) or {}), sub: value}
    else:
        form[key] = value
    return replace(a, recipe=replace(a.recipe, form=form), overrides=own), None


@_command({"type": "automation/quick", vol.Required("automation_id"): str, vol.Required("field"): str,
           vol.Required("value"): vol.Any(int, float), vol.Optional("confirm", default=False): bool})
async def ws_quick(hass, connection, msg, co) -> None:
    """One stepper of the expanded row: `value` in the unit it shows (minutes for a field kept in seconds)."""
    if (a := _automation(connection, msg, co)) is None:
        return
    field = msg["field"]
    steppers: dict[str, dict] = {}
    if a.recipe is not None:
        form = recipes.effective_form(a, co.config.house)
        names = view.names_for(co, co.ctx(dt_util.utcnow(), a), co.rows_of(a))
        steppers = {q["field"]: q for q in view.quick(a, form, names, resolve(co.config.house, a.overrides))}
    if field not in steppers or isinstance(msg["value"], bool):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"{a.name} has no stepper {field}")
        return
    q = steppers[field]
    value = msg["value"] * q["scale"]
    value = int(value) if float(value).is_integer() else value
    new, err = _quick_value(a, q, field, value)
    if new is None:
        connection.send_result(msg["id"], {"errors": {field: err}})
        return
    if await _store(connection, msg, co, new, validate_house(new.overrides)):
        connection.send_result(msg["id"], {"ok": True})


@_command({"type": "automation/create", vol.Exclusive("recipe", "what"): str, vol.Exclusive("rows", "what"): [dict],
           vol.Optional("area_id"): vol.Any(str, None), vol.Optional("form", default=dict): dict,
           vol.Required("name"): str, vol.Optional("replaces"): [str]})
async def ws_create(hass, connection, msg, co) -> None:
    """A new automation, switched off: from a recipe (its form), or your own steps (`rows`)."""
    if "rows" not in msg and "recipe" not in msg:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "A recipe or the steps")
        return
    if "recipe" in msg and msg["recipe"] not in recipes.RECIPES:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no recipe {msg['recipe']}")
        return
    rows = _rows(connection, msg) if "rows" in msg else ()
    if rows is None:
        return
    name = msg["name"].strip()
    errors = {} if name else {"name": NO_NAME}
    errors.update(_area_error(hass, msg.get("area_id")))
    form: dict = {}
    if "rows" in msg:
        errors.update(_row_errors(rows, co))
    else:
        form = recipes.known_fields(msg["recipe"], msg["form"])
        errors.update(recipes.form_errors(msg["recipe"], form))
        errors.update(_form_errors(msg["recipe"], form))
    a = (recipes.new_from_recipe(msg["recipe"], msg.get("area_id"), form, name or "automation") if "recipe" in msg
         else recipes.new_own(msg.get("area_id"), rows, name or "automation"))
    if "replaces" in msg:
        replaces, err = _replaces(hass, a, msg["replaces"])
        errors.update(err)
        a = replace(a, replaces=replaces)
    if not errors:
        errors = co.check(a)
    if errors:
        connection.send_result(msg["id"], {"errors": errors})
        return
    aid, n = a.id, 2
    while aid in co.config.automations:
        aid, n = f"{a.id}_{n}", n + 1
    await co.async_put_automation(replace(a, id=aid))
    connection.send_result(msg["id"], {"id": aid})


@_command({"type": "automation/enable", vol.Required("automation_id"): str, vol.Optional("turn_old_off", default=False): bool})
async def ws_enable(hass, connection, msg, co) -> None:
    if _automation(connection, msg, co) is None:
        return
    try:
        await moving.async_enable(hass, co, msg["automation_id"], msg["turn_old_off"])
    except moving.OldStillOn as err:
        out = messages.error_message(msg["id"], moving.OLD_ON,
                                     f"{_and(err.names)} {'is' if len(err.names) == 1 else 'are'} still on")
        out["error"]["names"] = err.names
        a = co.config.automations[msg["automation_id"]]
        if (words := moving.switch_on_words(a, moving.cycle_id(hass, co, a))) is not None:
            out["error"].update(words)  # replacing an Appliance Cycle entry: the canvas's question and foot line
        connection.send_message(messages.message_to_json_bytes(out))
        return
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "automation/disable", vol.Required("automation_id"): str, vol.Optional("turn_old_on", default=False): bool})
async def ws_disable(hass, connection, msg, co) -> None:
    if _automation(connection, msg, co) is None:
        return
    try:
        await moving.async_disable(hass, co, msg["automation_id"], msg["turn_old_on"])
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "steps/view", vol.Required("rows"): [dict], vol.Optional("automation_id"): str}, is_async=False)
def ws_steps_view(hass, connection, msg, co) -> None:
    """The Steps screen's words for rows being edited (not saved): as `automation/get`'s `steps`."""
    if (rows := _rows(connection, msg)) is None:
        return
    a = co.config.automations.get(msg.get("automation_id") or "")
    names = view.names_for(co, co.ctx(dt_util.utcnow(), a), rows)
    connection.send_result(msg["id"], {"steps": view.steps_view(rows, names, co.config.house)})


@_command({"type": "automation/edit_steps", vol.Required("automation_id"): str})
async def ws_edit_steps(hass, connection, msg, co) -> None:
    """The recipe's rows become the automation's own; the form goes (others made from it keep theirs)."""
    if (a := _automation(connection, msg, co)) is None:
        return
    await co.async_put_automation(recipes.edit_steps(a, co.config.house), keep_switch=True)
    connection.send_result(msg["id"], {"ok": True})


# --- one automation as YAML, and following its recipe again ------------------------------------

def _yaml_problem(p: automation_yaml.Problem) -> dict:
    return {"line": p.line, "text": p.text, "suggestion": None, "severity": "error"}


def _yaml_header(a: Automation, steps: bool) -> str:
    if a.recipe is not None:
        name = recipes.RECIPES[a.recipe.id].name if a.recipe.id in recipes.RECIPES else a.recipe.id
        text = f"# Follows the {name} recipe: these are its settings, as on the Settings tab."
        if a.overrides:  # a `null` below is "Same as Settings": this automation's own values for it are kept as they are
            own = json.dumps(automation_yaml._plain(dict(a.overrides)), ensure_ascii=False)
            text += f"\n# Its own values for what follows Settings (change them on its Settings tab): {own}"
        return text + ("\n# Saving steps makes them this automation’s own; the recipe stays as it is." if steps else "")
    made = f" Made from {recipes.RECIPES[a.made_from].name}." if a.made_from in recipes.RECIPES else ""
    return f"# This automation’s own steps.{made}"


@_command({"type": "automation/dump", vol.Required("automation_id"): str, vol.Optional("steps", default=False): bool},
          is_async=False)
def ws_automation_dump(hass, connection, msg, co) -> None:
    """The automation as YAML: `{text, follows}`. A recipe automation: its recipe and form values (with
    `steps: true`, also the rows the recipe builds, to be changed and so made its own); its own steps: the rows."""
    if (a := _automation(connection, msg, co)) is None:
        return
    if a.recipe is not None:
        steps = msg["steps"]
        text = automation_yaml.dump(a.recipe.id, a.recipe.form, co.rows_of(a) if steps else None, header=_yaml_header(a, steps))
    else:
        text = automation_yaml.dump(None, None, a.rows, header=_yaml_header(a, True))
    connection.send_result(msg["id"], {"text": text, "follows": a.recipe.id if a.recipe is not None else None, "rev": _rev(co, a)})


def _rev(co, a: Automation) -> str:
    """What the YAML tab was written from, in a short string: the settings, the overrides and the steps as
    they run now. A save sent with it is refused when the automation has changed since (`load`)."""
    state = {"recipe": [a.recipe.id, a.recipe.version, a.recipe.form] if a.recipe is not None else None, "overrides": dict(a.overrides),
             "rows": [row_to_dict(r) for r in co.rows_of(a)], "made_from": a.made_from}
    return hashlib.sha1(json.dumps(state, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _read_yaml(hass, co, a: Automation, text: str) -> tuple[Automation | None, list[automation_yaml.Problem]]:
    """The automation the text says, or the problems (with their lines) that stop it."""
    parsed = automation_yaml.parse(text, follows=a.recipe.id if a.recipe is not None else None)
    problems = list(parsed.problems)
    if problems:
        return None, problems
    new, house = a, co.config.house
    if parsed.form is not None:
        rid = a.recipe.id
        keys = {f.key for f in recipes.RECIPES[rid].fields}
        problems += [automation_yaml.Problem(parsed.form_lines.get(k, parsed.form_line), f"The recipe has no setting “{k}”.")
                     for k in parsed.form if k not in keys]
        given = recipes.known_fields(rid, parsed.form)
        found = {**recipes.form_errors(rid, given)}
        # as Settings does: a setting left out of the text keeps the value it has
        form, own = _house_values_stay_put(a, {**copy.deepcopy(dict(a.recipe.form)), **given}, a.overrides)
        found.update(_form_errors(rid, form))
        problems += [automation_yaml.Problem(parsed.form_lines.get(k, parsed.form_line), f"{k}: {v}") for k, v in found.items()]
        new = replace(a, recipe=replace(a.recipe, form=form), overrides=own)
    if parsed.rows is not None:
        old = co.rows_of(a)
        problems += automation_yaml.protected(old, parsed.rows, parsed)
        unchanged = a.recipe is not None and [row_to_dict(r) for r in parsed.rows] == [row_to_dict(r) for r in old]
        if not unchanged and parsed.form is not None and (automation_yaml._plain(dict(new.recipe.form)) != automation_yaml._plain(dict(a.recipe.form))
                                                          or new.overrides != a.overrides):
            problems.append(automation_yaml.Problem(parsed.form_line, "Change the settings and the steps one after the other: "
                                                    "save the settings first. The steps shown here were built from the settings as they are saved."))
        if not unchanged:
            problems += [automation_yaml.Problem(automation_yaml.row_line(parsed, k), v)
                         for k, v in _row_errors(parsed.rows, co, old).items()]
            if not problems:
                new = recipes.made_own(new, parsed.rows, house)
    if problems:
        return None, problems
    errors = co.check(new)
    problems = [automation_yaml.Problem(parsed.form_line if k == "form" else automation_yaml.row_line(parsed, k), v)
                for k, v in errors.items()]
    return (None, problems) if problems else (new, [])


@_command({"type": "automation/load", vol.Required("automation_id"): str, vol.Required("text"): str,
           vol.Optional("dry", default=False): bool, vol.Optional("confirm", default=False): bool, vol.Optional("rev"): str})
async def ws_automation_load(hass, connection, msg, co) -> None:
    """The YAML tab's text read, checked and saved: `{ok}`; `{problems: [{line, text}]}` and nothing saved when
    anything is wrong (`dry: true` only checks); `{confirm, used}` first when a helper would go (as `save` asks).
    `rev` (what `dump` gave): a save is refused, with a problem on line 1, when the automation has changed since."""
    if (a := _automation(connection, msg, co)) is None:
        return
    if "rev" in msg and not msg["dry"] and msg["rev"] != _rev(co, a):
        connection.send_result(msg["id"], {"problems": [_yaml_problem(automation_yaml.Problem(
            1, f"{a.name} has changed since you opened this tab (Steps or Settings was saved, or its recipe changed). "
               "Revert to read it again, then make your change again."))]})
        return
    new, problems = _read_yaml(hass, co, a, msg["text"])
    if new is None:
        connection.send_result(msg["id"], {"problems": [_yaml_problem(p) for p in problems]})
        return
    if msg["dry"]:
        connection.send_result(msg["id"], {"problems": []})
        return
    if await _store(connection, msg, co, new, {}):
        connection.send_result(msg["id"], {"ok": True})


@_command({"type": "automation/follow", vol.Required("automation_id"): str, vol.Optional("form"): dict,
           vol.Optional("confirm", default=False): bool})
async def ws_follow(hass, connection, msg, co) -> None:
    """An automation with its own steps follows the recipe it was made from again: its own steps are dropped
    and the recipe's form values it had (kept when it took its own steps) come back. One made own before
    0.3.3 has none kept: without `form` the answer is `{form, stored: false}` (the recipe's defaults with what
    its steps still say, nothing saved) for the page to show; sent again with `form` it follows."""
    if (a := _automation(connection, msg, co)) is None:
        return
    rid = a.made_from
    if a.recipe is not None or rid is None or rid not in recipes.RECIPES:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"{a.name} has no recipe to follow")
        return
    recipe = recipes.RECIPES[rid]
    if "form" not in msg and a.made_from_form is None:
        form, missing = apply.read_back(recipe, co.rows_of(a), resolve(co.config.house, a.overrides))
        connection.send_result(msg["id"], {"stored": False, "recipe_id": rid, "form": form, "missing": missing})
        return
    stored = "form" not in msg
    version = recipe.version
    if stored and (file := co.book.mine.get(rid)) is not None and a.made_from_version is not None and a.made_from_version < file.version:
        # the recipe moved on since it was copied: its `upgrade:` reads the form as it was (what a restart would do)
        given = recipes.known_fields(rid, apply.upgrade_form(None, file, a.made_from_form, a.made_from_version))
    else:
        given = recipes.known_fields(rid, a.made_from_form if stored else msg["form"])
        version = a.made_from_version if stored and a.made_from_version is not None else recipe.version
    errors = {**recipes.form_errors(rid, given), **_form_errors(rid, given)}
    if not stored and a.made_from_form is None:  # read back from the steps: what couldn't be is filled in, not left empty
        errors.update({i.key: "Pick a light." for i in recipe.file.inputs
                       if i.kind == "lights by time of day" and not i.optional and not filled(given.get(i.key))} if recipe.file else {})
    full = {f.key: copy.deepcopy(f.default) for f in recipe.fields}
    new = replace(a, recipe=recipes.RecipeLink(rid, version, {**full, **given}), rows=(), made_from=None,
                  made_from_form=None, made_from_version=None)
    if not errors:
        errors = co.check(new)
    if errors:
        connection.send_result(msg["id"], {"errors": errors})
        return
    if await _store(connection, msg, co, new, {}):
        connection.send_result(msg["id"], {"ok": True})


@_command({"type": "automation/delete", vol.Required("automation_id"): str,
           vol.Optional("import_again", default=False): bool, vol.Optional("confirm", default=False): bool})
async def ws_delete(hass, connection, msg, co) -> None:
    """Turns nothing off; the old automations it replaces are left as they are. One that makes
    helpers asks first: `{confirm, used}` (the words, and where its helpers are used); `confirm:
    true` deletes, its helpers removed from Home Assistant. With `import_again`, the old ones it
    was imported from are imported again at once (switched off): `{ok, ids}`, the new automations' ids."""
    if (a := _automation(connection, msg, co)) is None:
        return
    made = [h for h in co.helpers.made(a.id) if er.async_get(hass).async_get(h["id"]) is not None]
    if made and not msg["confirm"]:
        used: list[str] = []
        for h in made:
            used += await usage.async_where_used(hass, co, h["id"])
        connection.send_result(msg["id"], {"confirm": _delete_words(a, made), "used": list(dict.fromkeys(used))})
        return
    try:
        await moving.async_delete(hass, co, msg["automation_id"])
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    ids: list[str] = []
    if msg["import_again"]:
        ids = await co.async_import_again(a)
    connection.send_result(msg["id"], {"ok": True, "ids": ids})


def _delete_words(a: Automation, made: list[dict]) -> str:
    kinds = {h["sub"] for h in made}
    kind = kinds.pop() if len(kinds) == 1 else "helper"
    items = [f"{h['name']} ({h['id']})" for h in made]
    listed = items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
    if len(made) == 1:
        return f"Delete {a.name}? Its {kind} {listed} is removed from Home Assistant."
    return f"Delete {a.name}? Its {kind}s {listed} are removed from Home Assistant."


# --- The electricity tariff ------------------------------------------------------------------

@_command({"type": "tariff/get"}, is_async=False)
def ws_tariff_get(hass, connection, msg, co) -> None:
    """`{tariff, now: {zone, price, until, next}, bars, problems, entities}`."""
    connection.send_result(msg["id"], co.electricity.view())


def _renamed_zones(before, after) -> dict[str, str]:
    """Zones the save renames, old name → new. A zone with an id is the zone of that id after the
    save, wherever it stands (a rename and a reorder in one save are still renames); a zone given an
    id no zone had is a new zone. Zones sent without an id (a page before 0.3) follow 0.2's rule
    against the zones no id matched: a zone whose name is gone where a zone with a new name stands
    in its place (the same position in a list of the same length), or has its hours."""
    out: dict[str, str] = {}
    by_id = {z.id: z for z in after if z.id}
    for z in before:
        if z.id and (n := by_id.get(z.id)) is not None and n.name != z.name:
            out[z.name] = n.name
    old = [z for z in before if not z.id or z.id not in by_id]
    fresh = [z for z in after if not z.id]
    names_before, names_after = {z.name for z in before}, {z.name for z in after}
    gone = [(i, z) for i, z in enumerate(old) if z.name not in names_after]
    new = [(i, z) for i, z in enumerate(fresh) if z.name not in names_before]

    def hours(z):
        return (z.every_day, z.weekdays, z.weekends, z.rest)

    for i, z in gone:
        same_place = next((n for j, n in new if j == i), None) if len(old) == len(fresh) else None
        match = same_place or next((n for _j, n in new if hours(n) == hours(z)), None)
        if match is not None and match.name not in out.values():
            out[z.name] = match.name
    return out


def _zone_ids(before, after, renamed: Mapping[str, str]) -> tuple:
    """The saved zones, each with an id: its own; else the id of the zone it renames or of the zone
    of its name no id matched (a page before 0.3 sends none); else the next one free (`with_ids`)."""
    sent = {z.id for z in after if z.id}
    free = {z.name: z.id for z in before if z.id and z.id not in sent}
    by_new = {b: free.get(a) for a, b in renamed.items()}
    out = []
    for z in after:
        if not z.id and (i := by_new.get(z.name) or free.get(z.name)) and i not in sent:
            sent.add(i)
            z = replace(z, id=i)
        out.append(z)
    return with_ids(out, taken=[z.id for z in before])


@_command({"type": "tariff/save", vol.Required("tariff"): dict, vol.Optional("confirm", default=False): bool})
async def ws_tariff_save(hass, connection, msg, co) -> None:
    """Zones, meters and currency: `{errors: {zones: [words]}}` while the zones don't cover every
    minute once; `{confirm, used}` first when a zone removed or renamed takes helpers out of Home
    Assistant; else `{ok}` (switched on or off as it was)."""
    try:
        t = Tariff.from_dict(msg["tariff"])
    except (KeyError, TypeError, ValueError, IndexError) as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Not a tariff: {err}")
        return
    if errors := check_zones(t.zones):
        connection.send_result(msg["id"], {"errors": {"zones": errors}})
        return
    before = co.helpers.specs()
    held, co.config.tariff = co.config.tariff, replace(t, enabled=co.config.tariff.enabled,
                                                        replaces=co.config.tariff.replaces)
    try:
        after = co.helpers.specs()
    finally:
        co.config.tariff = held
    gone = co.helpers.removed_by(before, after)
    renamed = _renamed_zones(co.config.tariff.zones, t.zones)
    t = replace(t, zones=_zone_ids(co.config.tariff.zones, t.zones, renamed))
    kept = {z.id for z in t.zones if z.id}
    dropped = [z.name for z in co.config.tariff.zones
               if not (z.id and z.id in kept) and z.name not in {n.name for n in t.zones} and z.name not in renamed]
    plain = dropped[0] if len(dropped) == 1 else ", ".join(dropped[:-1]) + " and " + dropped[-1] if dropped else ""
    question = (f"Delete the {plain} zone{'s' if len(dropped) > 1 else ''}?" if dropped
                else " ".join(f"Rename the {a} zone to {b}?" for a, b in renamed.items()) if renamed
                else "Save the tariff?")
    if dropped and not gone and not msg.get("confirm"):
        connection.send_result(msg["id"], {"confirm": f"{question} Its price and hours go with it.", "used": []})
        return
    if await _ask_removal(hass, connection, msg, co, gone, question):
        return
    if errors := await co.electricity.async_save(t):
        connection.send_result(msg["id"], {"errors": {"zones": errors}})
        return
    if gone := [h for h in gone if er.async_get(hass).async_get(h["id"]) is not None]:
        await co.helpers.async_remove_entities(gone)
    connection.send_result(msg["id"], {"ok": True})


MOST_ZONES = MOST_SPANS = 20  # what `tariff/check` reads: more is not a tariff


@_command({"type": "tariff/check", vol.Required("zones"): [dict]}, is_async=False)
def ws_tariff_check(hass, connection, msg, co) -> None:
    """Which zones cover one minute, said as the page says it on save (`{overlaps: [words]}`); saves nothing."""
    try:
        if len(msg["zones"]) > MOST_ZONES:
            raise ValueError(f"more than {MOST_ZONES} zones")
        zones = tuple(Zone.from_dict(z) for z in msg["zones"])
        if any(len(s) > MOST_SPANS for z in zones for s in (z.every_day, z.weekdays, z.weekends)):
            raise ValueError(f"more than {MOST_SPANS} time ranges")
    except (KeyError, TypeError, ValueError, IndexError) as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Not zones: {err}")
        return
    connection.send_result(msg["id"], {"overlaps": overlaps(zones)})


@_command({"type": "tariff/enable", vol.Optional("turn_old_off", default=False): bool})
async def ws_tariff_enable(hass, connection, msg, co) -> None:
    try:
        await electricity.async_enable_tariff(hass, co, msg["turn_old_off"])
    except moving.OldStillOn as err:
        out = messages.error_message(msg["id"], moving.OLD_ON,
                                     f"{_and(err.names)} {'is' if len(err.names) == 1 else 'are'} still on")
        out["error"]["names"] = err.names
        connection.send_message(messages.message_to_json_bytes(out))
        return
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "tariff/disable", vol.Optional("turn_old_on", default=False): bool})
async def ws_tariff_disable(hass, connection, msg, co) -> None:
    try:
        await electricity.async_disable_tariff(hass, co, msg["turn_old_on"])
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    connection.send_result(msg["id"], {"ok": True})


# --- Helpers -------------------------------------------------------------------------------

_OBJECT_ID = re.compile(r"[a-z0-9_]+")


@_command({"type": "helper/rename", vol.Required("automation_id"): str, vol.Required("key"): str,
           vol.Required("object_id"): str, vol.Optional("confirm", default=False): bool})
async def ws_helper_rename(hass, connection, msg, co) -> None:
    """A helper's entity id changed (its history is kept): `{errors: {object_id}}`, `{confirm,
    used}` first, then with `confirm: true` `{ok}`."""
    aid, key = msg["automation_id"], msg["key"]
    eid = co.helpers.entity_id(aid, key)
    if eid is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no helper {key} of {aid}")
        return
    object_id = msg["object_id"].strip()
    new = f"{eid.split('.')[0]}.{object_id}"
    reg = er.async_get(hass)
    error = None
    if not _OBJECT_ID.fullmatch(object_id):
        error = "An entity id is small letters, digits and _ only."
    elif new != eid and (hass.states.get(new) is not None or reg.async_get(new) is not None):
        error = f"{new} is already in Home Assistant."
    elif key in co.config.taken_ids.get(aid, {}):
        error = f"{eid} is the old one’s id, kept for its history: it can’t change while it is taken over."
    if error:
        connection.send_result(msg["id"], {"errors": {"object_id": error}})
        return
    if new == eid:
        connection.send_result(msg["id"], {"ok": True})
        return
    if not msg["confirm"]:
        connection.send_result(msg["id"], {"confirm": f"Rename {eid} to {new}? Its history is kept.",
                                           "used": await usage.async_where_used(hass, co, eid)})
        return
    reg.async_update_entity(eid, new_entity_id=new)
    co._notify()
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "made"}, is_async=False)
def ws_made(hass, connection, msg, co) -> None:
    """Settings' "Made by Roomwise": every helper, `[{name, by, id, state, sub, automation_id}]`."""
    connection.send_result(msg["id"], co.helpers.made())


@_command({"type": "unused"})
async def ws_unused(hass, connection, msg, co) -> None:
    """Settings' "No longer used": `[{id, name, why, deletable, how, target_id}]`. Roomwise deletes
    nothing: the page asks (one confirm each) and sends Home Assistant's own delete (`how`)."""
    connection.send_result(msg["id"], await unused.async_unused(hass, co))


@_command({"type": "helper/remove", vol.Required("roomwise_id"): str})
async def ws_helper_remove(hass, connection, msg, co) -> None:
    """One of Roomwise's own helpers no automation makes any more ("No longer used" lists it, the
    page asked): out of Home Assistant. `roomwise_id` is its entity id (the page's delete sends
    `<domain>_id`)."""
    eid = msg["roomwise_id"]
    entry = next((e for e in co.helpers.orphans() if e.entity_id == eid), None)
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"{eid} is not a helper Roomwise no longer makes")
        return
    # one that took an old entity's id gives it back first, as a confirmed removal on save does
    key = next(([aid, k] for aid, keys in co.config.taken_ids.items() for k, rec in keys.items()
                if entry.unique_id == unique_id(aid, k) or rec.get("old") == eid), [None, None])
    await co.helpers.async_remove_entities([{"key": key, "domain": entry.domain, "unique_id": entry.unique_id}])
    connection.send_result(msg["id"], {"ok": True})


# --- Import from Home Assistant -------------------------------------------------------------

def _import_line(found: list) -> str:
    """"34 automations in Home Assistant · 29 Roomwise can read · 3 already in Roomwise" (the
    automations only: Appliance Cycle entries are listed under them)."""
    autos = [c for c in found if not importing.is_entry(c)]
    n = len(autos)
    read = sum(1 for c in autos if c.becomes in ("recipe", "own"))
    already = sum(1 for c in autos if c.becomes == "already")
    return (f"{n} automation{'s' if n != 1 else ''} in Home Assistant · {read} Roomwise can read · "
            f"{already} already in Roomwise")


@_command({"type": "import/list", vol.Optional("show", default="new"): vol.In(["new", "all"])})
async def ws_import_list(hass, connection, msg, co) -> None:
    """Automations › Import from Home Assistant: `{line, rows: [Candidate + preview]}` — "new" leaves
    out those already in Roomwise. `preview`: what each would do (the card's line); none when unreadable."""
    found = await co.async_survey()
    names = {s.entity_id: s.name for s in hass.states.async_all()}
    rows = []
    previews = await _previews(co, [c for c in found if c.becomes in ("recipe", "own")], names)
    for c in found:
        if msg["show"] == "new" and c.becomes == "already":
            continue
        rows.append({**c.to_dict(), "preview": previews.get(c.ha_id, [])})
    connection.send_result(msg["id"], {"line": _import_line(found), "rows": rows})


async def _previews(co, found: list, names: Mapping[str, str]) -> dict[str, list[dict]]:
    """Each one as it would be imported (nothing is kept): its line."""
    made = await importing.async_preview(co, [c.ha_id for c in found])
    out: dict[str, list[dict]] = {}
    for ha_id, a in made.items():
        try:
            out[ha_id] = view.preview(a, names, co.config.house)
        except Exception:  # noqa: BLE001 - a line that can't be drawn leaves the row without one
            out[ha_id] = []
    return out


@_command({"type": "import/run", vol.Required("ids"): [str]})
async def ws_import_run(hass, connection, msg, co) -> None:
    """The ticked ones brought in, each switched off and replacing its old one (which keeps
    running): `{created: [automation ids]}`; one already in Roomwise is not brought in twice."""
    connection.send_result(msg["id"], {"created": await co.async_import(msg["ids"])})


# --- Settings ------------------------------------------------------------------------------

@_command({"type": "house/get"}, is_async=False)
def ws_house_get(hass, connection, msg, co) -> None:
    connection.send_result(msg["id"], {"house": co.config.house.to_dict(), "lights": dict(co.config.lights)})


@_command({"type": "house/save", vol.Required("house"): dict})
async def ws_house_save(hass, connection, msg, co) -> None:
    """The settings given change; the others stay as they are."""
    if errors := validate_house(msg["house"]):
        connection.send_result(msg["id"], {"errors": errors})
        return
    await co.async_set_house(HouseSettings.from_dict({**co.config.house.to_dict(), **msg["house"]}))
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "engine/get"}, is_async=False)
def ws_engine_get(hass, connection, msg, co) -> None:
    """Settings › Roomwise: `{engine: {paused, catch_up_min, gone_after_min, keep_days, notify_targets}}`."""
    connection.send_result(msg["id"], {"engine": co.config.engine.to_dict()})


@_command({"type": "engine/save", vol.Required("engine"): dict})
async def ws_engine_save(hass, connection, msg, co) -> None:
    """The settings given change (`{errors: {field: words}}` or `{ok}`); Pause all ending catches up."""
    if errors := validate_engine(msg["engine"]):
        connection.send_result(msg["id"], {"errors": errors})
        return
    await co.async_set_engine(EngineSettings.from_dict({**co.config.engine.to_dict(), **msg["engine"]}))
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "lights/save", vol.Required("entity"): str, vol.Optional("steps"): vol.Any([int], None),
           vol.Optional("start_low"): vol.Any(dict, None)})
async def ws_light_save(hass, connection, msg, co) -> None:
    """A dimmable light's own brightness steps and start-low; `None` (or empty) for the switch's,
    else the house's, again."""
    entity = msg["entity"]
    if not entity.startswith("light.") or (hass.states.get(entity) is None and er.async_get(hass).async_get(entity) is None):
        connection.send_result(msg["id"], {"errors": {"entity": f"{entity} is not a light in Home Assistant."}})
        return
    own = dict(co.config.lights.get(entity) or {})
    errors: dict[str, str] = {}
    for key in ("steps", "start_low"):
        if key not in msg:
            continue
        if not msg[key]:
            own.pop(key, None)
        elif err := validate_house({key: msg[key]}).get(key):
            errors[key] = err
        else:
            own[key] = list(msg[key]) if key == "steps" else dict(msg[key])
    if errors:
        connection.send_result(msg["id"], {"errors": errors})
        return
    await co.async_set_light(msg["entity"], own)
    connection.send_result(msg["id"], {"ok": True})


# --- recipes, activity, trips ---------------------------------------------------------------

def _tile(r) -> dict:
    """A New automation tile (0.1's shape), with the recipe's fields for a draft."""
    return {"id": r.id, "name": r.name, "tile": [{"text": p.text, "cls": p.cls} for p in r.tile()],
            "fields": [{"key": f.key, "kind": f.kind, "default": f.default, "house_key": f.house_key}
                       for f in r.fields]}


def _used_by(co, recipe_id: str) -> list[str]:
    return [a.name for a in co.config.automations.values() if a.recipe is not None and a.recipe.id == recipe_id]


def _own_steps(co, recipe_id: str) -> list[str]:
    """The automations made from the recipe that have their own steps now: they don't follow it."""
    return sorted(a.name for a in co.config.automations.values() if a.recipe is None and a.made_from == recipe_id)


def _used_words(n: int) -> str:
    return "not used yet" if not n else f"used by {n} automation{'s' if n != 1 else ''}"


def _problem(p) -> dict:
    return {"line": p.line, "text": p.text, "suggestion": p.suggestion, "severity": p.severity}


@_command({"type": "recipes"}, is_async=False)
def ws_recipes(hass, connection, msg, co) -> None:
    """My recipes, the Library (`added`: a My copy of it exists; `copy`: the newest My copy of it that
    no automation links to yet, which the row offers to make an automation from), and the New
    automation tiles: My recipes, then the Library's not added yet (choosing one copies it to My
    recipes)."""
    book = co.book
    aside = view.tariff_steps_aside(co)  # Tariff sync is not offered while the Electricity tariff is on
    updates = book.updates()
    mine = [{"id": rid, "name": r.name, "sub": _used_words(len(_used_by(co, rid))), "update": rid in updates,
             "used_by": _used_by(co, rid), "own_steps": _own_steps(co, rid)}
            for rid, r in sorted(book.mine.items(), key=lambda x: x[1].name.lower())]
    added = {r.from_[0] for r in book.mine.values() if r.from_ is not None} | set(book.mine)
    used = {a.recipe.id for a in co.config.automations.values() if a.recipe is not None}
    copies: dict[str, list[str]] = {}
    for mid, m in book.mine.items():
        if m.from_ is not None and mid not in used:
            copies.setdefault(m.from_[0], []).append(mid)

    def newest(ids: list[str]) -> str | None:  # watchdog, watchdog_2, watchdog_10: the last added
        return max(ids, key=lambda i: (int(i.rsplit("_", 1)[1]) if i.rsplit("_", 1)[-1].isdigit() else 1, i), default=None)
    library = [{"id": rid, "name": r.name, "sub": " ".join(p.text for p in words.tile(r)), "added": rid in added,
                "copy": newest(copies.get(rid, []))}
               for rid, r in sorted(recipes.LIBRARY.items(), key=lambda x: x[1].name.lower())
               if not (aside and view.is_tariff_sync(rid))]
    connection.send_result(msg["id"], {"mine": mine, "library": library,
                                       "tiles": [_tile(r) for r in recipes.RECIPES.values()
                                                 if not (aside and view.is_tariff_sync(r.id))]})


def _tabs(hass, co, rid: str, r) -> dict:
    """What the recipe's Settings, Steps and Words tabs draw for a file that reads: the form's
    sections and inputs, the model they edit, the steps in words with blanks, each input's chip
    name, the words, and `does` as the first automation made from it would say it (`preview_of`).
    A part that can't be built is left empty (the File tab says why), never an error."""
    a = next((x for x in co.config.automations.values() if x.recipe is not None and x.recipe.id == rid), None)
    preview: list[dict] = []
    if a is not None:
        names = {s.entity_id: s.name for s in hass.states.async_all()}
        try:
            preview = [{"text": p.text, "cls": p.cls} for p in words.does(r, recipes.effective_form(a, co.config.house), names)]
        except Exception:  # noqa: BLE001 - words that can't be said yet leave the preview empty
            preview = []

    def safe(fn, empty):
        try:
            return fn()
        except Exception:  # noqa: BLE001 - a file that reads but can't be built still opens
            return empty
    return {
        "sections": safe(lambda: [{"key": sec.key, "title": sec.title, "sub": sec.sub, "inputs": [i.key for i in inputs]}
                                  for sec, inputs in form_sections(r)], []),
        "inputs": [{**asdict(i), "options": list(i.options)} for i in r.inputs],
        "template_steps": safe(lambda: [row_to_dict(x) for x in template_rows(r)], []),
        "steps": safe(lambda: edit.worded_steps(r), []),
        "labels": safe(lambda: edit.labels(r), {}),
        "model": safe(lambda: edit.model_of(r), None),
        "words": dict(r.words),
        "preview": preview,
        "preview_of": a.name if a is not None else None,
    }


@_command({"type": "recipe/get", vol.Required("recipe_id"): _RECIPE_ID}, is_async=False)
def ws_recipe_get(hass, connection, msg, co) -> None:
    """One of My recipes: its file and text (as it is on disk, a broken one too), its problems,
    who uses it, its update; and, when the file reads, what its tabs draw (`_tabs`)."""
    book, rid = co.book, msg["recipe_id"]
    if rid not in book.mine and rid not in book.texts:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no recipe {rid}")
        return
    r = book.mine.get(rid)
    update = book.updates().get(rid)
    connection.send_result(msg["id"], {
        "file": str(Path(*FOLDER) / f"{rid}.yaml"),
        "text": book.texts.get(rid) or (r.text if r else ""),
        "problems": [_problem(p) for p in book.problems.get(rid, ())],
        "sections": [], "inputs": [], "template_steps": [], "words": {},
        **(_tabs(hass, co, rid, r) if r else {}),
        "used_by": _used_by(co, rid), "own_steps": _own_steps(co, rid),
        "update": {**asdict(update), "changes": list(update.changes), "lost": list(update.lost)} if update else None,
    })


def _words_in(text: str) -> dict:
    """The `words:` block of a recipe's text as written, whatever it says ({} when there is none)."""
    try:
        found = yaml.safe_load(text)
    except yaml.YAMLError:
        return {}
    words = found.get("words") if isinstance(found, Mapping) else None
    return dict(words) if isinstance(words, Mapping) else {}


@_command({"type": "recipe/dump", vol.Required("recipe_id"): _RECIPE_ID, vol.Required("model"): dict,
           vol.Optional("op"): dict, vol.Optional("text"): str}, is_async=False)
def ws_recipe_dump(hass, connection, msg, co) -> None:
    """The Settings, Steps and Words tabs' model (after `op`, a Steps-tab edit) written as the file:
    `{text, model, problems}`, and what the tabs draw (`_tabs`) when the text reads. Nothing is
    saved; Save sends `text` to `recipe/save`. With the file's current `text` its comments are kept."""
    rid, m = msg["recipe_id"], msg["model"]
    if "op" in msg:
        try:
            m = edit.apply_op(m, msg["op"])
        except (KeyError, IndexError, ValueError, TypeError):
            connection.send_result(msg["id"], {"errors": {"op": "That step isn’t in the recipe any more."}})
            return
    try:
        if msg.get("text") and not m.get("words"):
            m = {**m, "words": _words_in(msg["text"])}   # the tabs show a file with broken words without them
        text = dump(edit.file_of(m, rid))
        if msg.get("text"):
            text = keep_comments(msg["text"], text)
    except (KeyError, IndexError, ValueError, TypeError) as err:
        connection.send_result(msg["id"], {"errors": {"model": f"The recipe can’t be written: {err}"}})
        return
    r, problems = parse(text, rid)
    out = {"text": text, "model": m, "problems": [_problem(p) for p in problems]}
    if r is not None:
        out.update(_tabs(hass, co, rid, r))
        out["model"] = m
    connection.send_result(msg["id"], out)


@_command({"type": "recipe/check", vol.Required("recipe_id"): _RECIPE_ID, vol.Required("text"): str}, is_async=False)
def ws_recipe_check(hass, connection, msg, co) -> None:
    """The text's problems as the editor shows them (nothing is saved); when the text reads, what the
    other tabs draw from it (`_tabs`), so an edit on the File tab shows on Settings, Steps and Words."""
    r, problems = parse(msg["text"], msg["recipe_id"])
    out = {"problems": [_problem(p) for p in problems]}
    if r is not None:
        out.update(_tabs(hass, co, msg["recipe_id"], r))
        if (built := co.book.check(msg["text"], msg["recipe_id"]))[0] is None:
            out["problems"] = [_problem(p) for p in built[1]]
    connection.send_result(msg["id"], out)


@_command({"type": "recipe/complete", vol.Required("text"): str, vol.Required("line"): int,
           vol.Required("col"): int}, is_async=False)
def ws_recipe_complete(hass, connection, msg, co) -> None:
    """What fits at the cursor (`line` from 1, `col` the characters before the cursor)."""
    found = complete(msg["text"], msg["line"], msg["col"])
    connection.send_result(msg["id"], {"suggestions": [{"text": x.text, "detail": x.detail} for x in found]})


@_command({"type": "recipe/add", vol.Required("recipe_id"): _RECIPE_ID})
async def ws_recipe_add(hass, connection, msg, co) -> None:
    """A Library recipe copied to My recipes: `{id}` of the copy."""
    if msg["recipe_id"] not in recipes.LIBRARY:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"The Library has no recipe {msg['recipe_id']}")
        return
    rid = await co.book.async_add(msg["recipe_id"])
    co.recipes_changed()
    connection.send_result(msg["id"], {"id": rid})


@_command({"type": "recipe/new", vol.Required("name"): str, vol.Optional("from_automation"): str})
async def ws_recipe_new(hass, connection, msg, co) -> None:
    """A new recipe, from scratch or from an automation's own steps (every value written in)."""
    rows: tuple = ()
    if "from_automation" in msg:
        a = co.config.automations.get(msg["from_automation"])
        if a is None:
            connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no automation {msg['from_automation']}")
            return
        rows = co.rows_of(a)
    if not msg["name"].strip():
        connection.send_result(msg["id"], {"errors": {"name": NO_NAME}})
        return
    rid = await co.book.async_new(msg["name"], rows)
    co.recipes_changed()
    connection.send_result(msg["id"], {"id": rid})


@_command({"type": "recipe/remove", vol.Required("recipe_id"): _RECIPE_ID,
           vol.Optional("confirm", default=False): bool})
async def ws_recipe_remove(hass, connection, msg, co) -> None:
    """One of My recipes removed: `{confirm, used}` first (`used`: the automations that link to it —
    then it can't be removed); with `confirm: true` its file is deleted and it is forgotten,
    `{ok}`, or the error `in_use` while any automation links to it."""
    book, rid = co.book, msg["recipe_id"]
    if not book.has(rid):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no recipe {rid} in My recipes")
        return
    if not msg["confirm"]:
        r = book.mine.get(rid)
        library = rid in recipes.LIBRARY or (r is not None and r.from_ is not None)
        question = f"Remove ‘{r.name if r is not None else rid}’ from My recipes? Its file is deleted."
        connection.send_result(msg["id"], {"confirm": question + (" A Library recipe can be added again." if library else ""),
                                           "used": book.users(rid)})
        return
    try:
        await co.async_remove_recipe(rid)
    except RecipeInUse as err:
        connection.send_error(msg["id"], ERR_IN_USE, str(err))
        return
    except OSError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, f"The file can’t be deleted: {err}")
        return
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "recipe/save", vol.Required("recipe_id"): _RECIPE_ID, vol.Required("text"): str,
           vol.Optional("confirm", default=False): bool})
async def ws_recipe_save(hass, connection, msg, co) -> None:
    """The recipe's text saved, and every automation made from it updated. `{problems}` when the
    text has an error (nothing written); `{confirm, count, button}` first when automations would
    change and `confirm` is false; the error `busy` while a power-cycle it drops is mid-way;
    else `{ok, changed, problems}` (`problems`: warnings)."""
    await _save_recipe(connection, msg, co, msg["recipe_id"], msg["text"], msg["confirm"])


def _recipe_gone(co, old, new) -> list[dict]:
    """The helpers a new version of the recipe takes out of Home Assistant, over its automations."""
    before: dict = {}
    after: dict = {}
    h = co.config.house
    for a in co.config.automations.values():
        if a.recipe is None or a.recipe.id != new.id:
            continue
        a2 = apply.apply_change(old, new, a)
        hh = resolve(h, a.overrides)
        try:
            before.update(co.helpers.specs_of(a, build_rows(old, a.recipe.form, hh, a.name, co.config.engine)))
            after.update(co.helpers.specs_of(a2, build_rows(new, a2.recipe.form, hh, a.name, co.config.engine)))
        except Exception:  # noqa: BLE001 - one that can't be built has nothing to say
            continue
    return co.helpers.removed_by(before, after)


async def _save_recipe(connection, msg, co, rid: str, text: str, confirm: bool,
                       forms: Mapping[str, Mapping] | None = None, ask: set[str] | None = None) -> bool:
    """`ask`: only these automations' changes need the confirm, and only a change of their rows
    (Make it a setting: the others get the value they had as the new setting's default). Helpers
    the new version takes out of Home Assistant always need it, and the question names them and
    says where they're used."""
    new, problems = co.book.check(text, rid)
    if new is None:
        connection.send_result(msg["id"], {"problems": [_problem(p) for p in problems]})
        return False
    old = co.book.mine.get(rid)
    gone: list[dict] = []
    if old is not None:
        names = {aid: a.name for aid, a in co.config.automations.items()}
        change = apply.plan_change(old, new, co.config.automations, co.config.house)
        moved = [aid for aid in co.recipe_changes(old, new, forms, rows_only=ask is not None)
                 if ask is None or aid in ask]
        gone = _recipe_gone(co, old, new)
        if (moved or gone) and not confirm:
            words = apply.confirm_text(new.name, change, new, names)
            used: list[str] = []
            for h in gone:
                used += await usage.async_where_used(co.hass, co, h["id"])
            connection.send_result(msg["id"], {"confirm": f"{words} {_gone_words(gone)}" if gone else words,
                                               "used": list(dict.fromkeys(used)),
                                               "count": len(change.automations),
                                               "button": apply.confirm_button(change)})
            return False
        if why := apply.blocked(change, co.runtime.runs, names):
            connection.send_error(msg["id"], ERR_BUSY, why)
            return False
    try:
        problems, changed = await co.async_save_recipe(rid, text, forms)
    except RecipeBusy as err:
        connection.send_error(msg["id"], ERR_BUSY, str(err))
        return False
    except OSError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, f"The file can’t be written: {err}")
        return False
    if gone:
        await co.helpers.async_remove_entities(gone)
    connection.send_result(msg["id"], {"ok": True, "changed": changed, "problems": [_problem(p) for p in problems]})
    return True


@_command({"type": "recipe/update", vol.Required("recipe_id"): _RECIPE_ID, vol.Required("take"): bool,
           vol.Optional("confirm", default=False): bool})
async def ws_recipe_update(hass, connection, msg, co) -> None:
    """"Take it" (the Library's version written, its automations updated; the page has shown what
    changes and what would be lost) or "Keep mine" (this Library version passed over). Taking one
    that removes helpers asks first, as a save does (`{confirm, used}`)."""
    rid = msg["recipe_id"]
    if rid not in co.book.updates():
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"{rid} has no update")
        return
    if not msg["take"]:
        await co.book.async_keep_mine(rid)
        co.recipes_changed()
        connection.send_result(msg["id"], {"ok": True})
        return
    text = co.book.update_text(rid)
    new, _p = co.book.check(text, rid)
    if new is not None and not msg["confirm"] and _recipe_gone(co, co.book.mine[rid], new):
        await _save_recipe(connection, msg, co, rid, text, False)
        return
    if await _save_recipe(connection, msg, co, rid, text, True):
        await co.book.async_take_update_done(rid)


# --- My blocks ------------------------------------------------------------------------------------

def _block_used_by(co, bid: str) -> dict[str, list[str]]:
    """Who uses the block: the recipes (through other blocks too), the blocks, the automations."""
    book = co.block_book
    files = book.files()
    return {"recipes": [recipes.RECIPES[rid].name for rid in book.recipes_using(bid)],
            "blocks": [files[b].name for b in book.blocks_using(bid)],
            "automations": [co.config.automations[aid].name for aid in book.automations_using(bid)],
            "own": book.own_steps_using(bid)}


def _block_used_words(used: Mapping[str, list[str]]) -> str:
    n = len(used["recipes"]) + len(used["blocks"])
    if not n and used.get("own"):  # only automations' own steps run it: say who (Remove is off for them)
        own = used["own"]
        return "used by " + (own[0] if len(own) == 1 else ", ".join(own[:-1]) + " and " + own[-1])
    return "not used yet" if not n else f"used by {n} recipe{'s' if n != 1 else ''}"


def _block_does_words(b: BlockFile) -> str:
    """What the block does, as its own `words: does:` says it ("" when it has none or it can't be said)."""
    if not (b.words or {}).get("does"):
        return ""
    try:
        as_recipe = RecipeFile(b.id, b.name, b.version, b.inputs, b.sections, (), words=b.words)
        return words._Render(as_recipe, {}, {}, "text", tile=True).text(words._parse(b.words["does"].replace("*", ""))).strip()
    except Exception:  # noqa: BLE001 - words that can't be said never stop the list
        return ""


def _block_kind_words(b: BlockFile) -> str:
    """"Built from steps · gives done" / "States idle, running and finished · gives started and finished"."""
    def listed(items) -> str:
        items = list(items)
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
    head = "Built from steps" if b.kind == "steps" else f"States {listed(b.states)}" if b.states else "States"
    return f"{head} · gives {listed(b.outputs)}" if b.outputs else head


def _state_lines(text: str) -> dict[str, int]:
    """Each state's line in the file (`states:` then its name at the next indent)."""
    out: dict[str, int] = {}
    inside, indent = False, None
    for n, ln in enumerate(text.splitlines(), 1):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        lead = len(ln) - len(ln.lstrip())
        if lead == 0:
            inside = ln.startswith("states:")
            indent = None
            continue
        if inside:
            indent = lead if indent is None else indent
            if lead == indent and ln.strip().endswith(":"):
                out.setdefault(ln.strip()[:-1].strip().strip("\"'"), n)
    return out


def _way(t) -> dict:
    return {"line": t.line, "when": t.when, "for": t.for_, "if": t.if_, "go": t.go, "give": t.give,
            "set": dict(t.set), "do": [dict(d) for d in t.do], "say": t.say}


def _block_steps(b: BlockFile, as_recipe) -> list[dict]:
    """The steps of a block built from steps as the Steps tab words them, each `give:` as a row of its own
    ("gives" and the outcome) at the place the file has it."""
    worded = edit.worded_steps(as_recipe)
    placed: set[int] = set()
    out: list[dict] = []
    for row in b.steps:
        if "give" in row:
            out.append({"kw": "gives", "kw_cls": "kw br", "parts": [{"text": str(row["give"]), "cls": "chip"}], "note": "",
                        "ind": False, "ids": [str(row.get("id") or row["give"])], "at": ""})
            continue
        for n, st in enumerate(worded):
            if n not in placed and str(row.get("id")) in st["ids"]:
                placed.add(n)
                out.append(st)
    return out + [st for n, st in enumerate(worded) if n not in placed]


def _block_tabs(b: BlockFile) -> dict:
    """What the block's Settings and Steps (or States) tabs draw for a file that reads. A part that
    can't be built is left empty (the File tab says why), never an error."""
    lines = _state_lines(b.text)
    template: list = []
    sections: list = []
    # its steps as a recipe's: a `give:` is where the recipe's branch goes (none here)
    as_recipe = RecipeFile(b.id, b.name, b.version, b.inputs, b.sections, tuple(_given(list(b.steps), {})),
                           words=b.words)
    try:
        sections = [{"key": sec.key, "title": sec.title, "sub": sec.sub, "inputs": [i.key for i in inputs]}
                    for sec, inputs in form_sections(as_recipe)]
    except Exception:  # noqa: BLE001 - a file that reads but can't be drawn still opens
        sections = []
    if b.kind == "steps":
        try:
            template = [row_to_dict(x) for x in template_rows(as_recipe)]
        except Exception:  # noqa: BLE001
            template = []
    steps: list = []
    labels: dict = {}
    if b.kind == "steps":
        try:
            steps = _block_steps(b, as_recipe)
            labels = edit.labels(as_recipe)
        except Exception:  # noqa: BLE001
            steps, labels = [], {}
    return {
        "name": b.name,
        "kind": b.kind,
        "steps": steps,
        "labels": labels,
        "sections": sections,
        "inputs": [{**asdict(i), "options": list(i.options)} for i in b.inputs],
        "outputs": list(b.outputs),
        "remember": dict(b.remember),
        "start": b.start,
        "states": [{"name": name, "line": lines.get(name, 1), "start": name == b.start,
                    "ways": [_way(t) for t in st.on], "after": _way(st.after) if st.after is not None else None}
                   for name, st in b.states.items()],
        "template_steps": template,
        "words": dict(b.words),
    }


@_command({"type": "blocks"}, is_async=False)
def ws_blocks(hass, connection, msg, co) -> None:
    """My blocks and the Library's (`added`: a My copy of it exists; `copy`: the newest My copy of it
    no recipe uses yet)."""
    book = co.block_book
    updates = book.updates()
    used = {bid: _block_used_by(co, bid) for bid in book.mine}
    mine = [{"id": bid, "name": b.name, "kind": b.kind,
             "sub": " · ".join(x for x in (_block_does_words(b), _block_used_words(used[bid])) if x),
             "used_by": used[bid],
             "update": bid in updates}
            for bid, b in sorted(book.mine.items(), key=lambda x: x[1].name.lower())]
    added = {b.from_[0] for b in book.mine.values() if b.from_ is not None} | set(book.mine)
    copies: dict[str, list[str]] = {}
    for bid, b in book.mine.items():
        if b.from_ is not None and not used[bid]["recipes"] and not used[bid]["blocks"]:
            copies.setdefault(b.from_[0], []).append(bid)

    def newest(ids: list[str]) -> str | None:
        return max(ids, key=lambda i: (int(i.rsplit("_", 1)[1]) if i.rsplit("_", 1)[-1].isdigit() else 1, i), default=None)
    library = [{"id": bid, "name": b.name, "kind": b.kind, "sub": _block_does_words(b) or _block_kind_words(b),
                "added": bid in added,
                "copy": newest(copies.get(bid, []))}
               for bid, b in sorted(recipes.BLOCK_LIBRARY.items(), key=lambda x: x[1].name.lower())]
    connection.send_result(msg["id"], {"mine": mine, "library": library})


@_command({"type": "block/get", vol.Required("block_id"): _BLOCK_ID}, is_async=False)
def ws_block_get(hass, connection, msg, co) -> None:
    """One of My blocks: its file and text (as it is on disk, a broken one too), its problems, who
    uses it, its update; and, when the file reads, what its tabs draw (`_block_tabs`)."""
    book, bid = co.block_book, msg["block_id"]
    if bid not in book.mine and bid not in book.texts:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no block {bid}")
        return
    b = book.mine.get(bid)
    update = book.updates().get(bid)
    connection.send_result(msg["id"], {
        "file": str(Path(*BLOCK_FOLDER) / f"{bid}.yaml"),
        "text": book.texts.get(bid) or (b.text if b else ""),
        "problems": [_problem(p) for p in book.problems.get(bid, ())],
        "name": bid, "kind": None, "sections": [], "inputs": [], "outputs": [], "remember": {}, "start": None,
        "states": [], "template_steps": [], "words": {},
        **(_block_tabs(b) if b else {}),
        "used_by": _block_used_by(co, bid),
        "update": {**asdict(update), "changes": list(update.changes), "lost": list(update.lost)} if update else None,
    })


@_command({"type": "block/check", vol.Required("block_id"): _BLOCK_ID, vol.Required("text"): str}, is_async=False)
def ws_block_check(hass, connection, msg, co) -> None:
    """The text's problems as the editor shows them (nothing is saved); when it reads, what the
    other tabs draw from it, and whether the recipes that use the block still build with it."""
    bid = msg["block_id"]
    b, problems = parse_block(msg["text"], bid, co.block_book._known(bid))
    out = {"problems": [_problem(p) for p in problems]}
    if b is not None:
        out.update(_block_tabs(b))
        if (built := co.block_book.check(msg["text"], bid))[0] is None:
            out["problems"] = [_problem(p) for p in built[1]]
    connection.send_result(msg["id"], out)


@_command({"type": "block/complete", vol.Required("text"): str, vol.Required("line"): int,
           vol.Required("col"): int}, is_async=False)
def ws_block_complete(hass, connection, msg, co) -> None:
    """What fits at the cursor in a block file (`line` from 1, `col` the characters before it)."""
    found = complete_block(msg["text"], msg["line"], msg["col"])
    connection.send_result(msg["id"], {"suggestions": [{"text": x.text, "detail": x.detail} for x in found]})


@_command({"type": "block/add", vol.Required("block_id"): _BLOCK_ID})
async def ws_block_add(hass, connection, msg, co) -> None:
    """A Library block copied to My blocks: `{id}` of the copy."""
    if msg["block_id"] not in recipes.BLOCK_LIBRARY:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"The Library has no block {msg['block_id']}")
        return
    bid = await co.block_book.async_add(msg["block_id"])
    await co.async_blocks_changed()
    connection.send_result(msg["id"], {"id": bid})


@_command({"type": "block/new", vol.Required("name"): str, vol.Required("kind"): vol.In(["steps", "states"])})
async def ws_block_new(hass, connection, msg, co) -> None:
    """A new block to start from, built from steps or a state machine: `{id}`."""
    if not msg["name"].strip():
        connection.send_result(msg["id"], {"errors": {"name": NO_NAME}})
        return
    bid = await co.block_book.async_new(msg["name"], msg["kind"])
    await co.async_blocks_changed()
    connection.send_result(msg["id"], {"id": bid})


def _block_gone(co, old, new, change) -> list[dict]:
    """The helpers a new version of the block takes out of Home Assistant, over the automations it
    changes."""
    before: dict = {}
    after: dict = {}
    for aid in change.automations:
        a = co.config.automations.get(aid)
        if a is None:
            continue
        try:
            before.update(co.helpers.specs_of(a, co.rows_with_block(a, old)))
            after.update(co.helpers.specs_of(a, co.rows_with_block(a, new)))
        except Exception:  # noqa: BLE001 - one that can't be built has nothing to say
            continue
    return co.helpers.removed_by(before, after)


def _block_names(co) -> dict[str, str]:
    """Automation id → name, and "recipe:<id>" → the recipe's name (`apply.block_confirm_text`)."""
    return {**{aid: a.name for aid, a in co.config.automations.items()},
            **{f"recipe:{rid}": rd.name for rid, rd in recipes.RECIPES.items()}}


async def _save_block(connection, msg, co, bid: str, text: str, confirm: bool) -> bool:
    """The block's text saved and every recipe and automation using it updated (see `ws_block_save`)."""
    new, problems = co.block_book.check(text, bid)
    if new is None:
        connection.send_result(msg["id"], {"problems": [_problem(p) for p in problems]})
        return False
    old = recipes.FILE_BLOCKS.get(bid)
    gone: list[dict] = []
    if old is not None:
        names = {aid: a.name for aid, a in co.config.automations.items()}
        change = co.block_change(old, new)
        gone = _block_gone(co, old, new, change)
        if (change.automations or gone) and not confirm:
            words = apply.block_confirm_text(new.name, change, _block_names(co)) if change.automations else ""
            used: list[str] = []
            for h in gone:
                used += await usage.async_where_used(co.hass, co, h["id"])
            question = " ".join(w for w in (words, _gone_words(gone) if gone else "") if w)
            if not change.automations:
                question = f"Save {new.name}? {question}"
            connection.send_result(msg["id"], {"confirm": question, "used": list(dict.fromkeys(used)),
                                               "count": len(change.automations),
                                               "button": apply.block_confirm_button(change)})
            return False
        if why := apply.blocked(change, co.runtime.runs, names):
            connection.send_error(msg["id"], ERR_BUSY, why)
            return False
    try:
        problems, changed = await co.async_save_block(bid, text)
    except RecipeBusy as err:
        connection.send_error(msg["id"], ERR_BUSY, str(err))
        return False
    except OSError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, f"The file can’t be written: {err}")
        return False
    if gone:
        await co.helpers.async_remove_entities(gone)
    connection.send_result(msg["id"], {"ok": True, "changed": changed, "problems": [_problem(p) for p in problems]})
    return True


@_command({"type": "block/save", vol.Required("block_id"): _BLOCK_ID, vol.Required("text"): str,
           vol.Optional("confirm", default=False): bool})
async def ws_block_save(hass, connection, msg, co) -> None:
    """The block's text saved, and every recipe and automation that uses it updated. `{problems}`
    when the text has an error or a recipe using it can't take it (nothing written); `{confirm,
    used, count, button}` first when automations would change or helpers go and `confirm` is false
    (a block nothing uses saves without asking); the error `busy` while a power-cycle a dropped row
    holds is mid-way; else `{ok, changed, problems}` (`problems`: warnings)."""
    await _save_block(connection, msg, co, msg["block_id"], msg["text"], msg["confirm"])


@_command({"type": "block/remove", vol.Required("block_id"): _BLOCK_ID,
           vol.Optional("confirm", default=False): bool})
async def ws_block_remove(hass, connection, msg, co) -> None:
    """One of My blocks removed: `{confirm, used, refusal}` first (`refusal`: "Used by Hall light —
    change those first." while a recipe or block uses it, when the button is off); with `confirm:
    true` its file is deleted and it is forgotten, `{ok}`, or the error `in_use` with the refusal."""
    book, bid = co.block_book, msg["block_id"]
    if not book.has(bid):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"There is no block {bid} in My blocks")
        return
    b = book.mine.get(bid)
    name = b.name if b is not None else bid
    users = book.users(bid)
    if not msg["confirm"]:
        library = bid in recipes.BLOCK_LIBRARY or (b is not None and b.from_ is not None)
        question = f"Remove ‘{name}’ from My blocks? Its file is deleted."
        connection.send_result(msg["id"], {"confirm": question + (" A Library block can be added again." if library else ""),
                                           "used": users, "refusal": apply.block_remove_refusal(name, users)})
        return
    try:
        await co.async_remove_block(bid)
    except BlockInUse as err:
        connection.send_error(msg["id"], ERR_IN_USE, apply.block_remove_refusal(name, err.names) or str(err))
        return
    except OSError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, f"The file can’t be deleted: {err}")
        return
    connection.send_result(msg["id"], {"ok": True})


@_command({"type": "block/update", vol.Required("block_id"): _BLOCK_ID, vol.Required("take"): bool,
           vol.Optional("confirm", default=False): bool})
async def ws_block_update(hass, connection, msg, co) -> None:
    """"Take it" (the Library's version written, the recipes and automations using it updated, with
    `block/save`'s confirm) or "Keep mine" (this Library version passed over)."""
    bid = msg["block_id"]
    if bid not in co.block_book.updates():
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, f"{bid} has no update")
        return
    if not msg["take"]:
        await co.block_book.async_keep_mine(bid)
        connection.send_result(msg["id"], {"ok": True})
        return
    if await _save_block(connection, msg, co, bid, co.block_book.update_text(bid), msg["confirm"]):
        await co.block_book.async_take_update_done(bid)


_KEY = vol.Match(r"^[a-z][a-z0-9_]*$")


@_command({"type": "automation/make_setting", vol.Required("automation_id"): str, vol.Required("row_id"): str,
           vol.Required("path"): str, vol.Required("value"): object,
           vol.Required("input"): {vol.Required("key"): _KEY, vol.Required("kind"): vol.In(list(KINDS)),
                                   vol.Optional("label", default=""): str, vol.Optional("section"): vol.Any(str, None),
                                   vol.Optional("help", default=""): str},
           vol.Required("to"): vol.In(["recipe", "own"]), vol.Optional("confirm", default=False): bool})
async def ws_make_setting(hass, connection, msg, co) -> None:
    """"Make it a setting" on a Steps chip. `own`: this automation becomes its own copy with the new
    value (the recipe and the others don't change). `recipe`: the recipe gets the value as a new
    setting (saved as `recipe/save` does: `confirm` when other automations change); this automation
    keeps its link and gets `value` in its form, the others the default."""
    if (a := _automation(connection, msg, co)) is None:
        return
    if msg["to"] == "own":
        own = recipes.edit_steps(a, co.config.house) if a.recipe is not None else a
        try:
            rows = apply.set_row_value(own.rows, msg["row_id"], msg["path"], msg["value"])
        except (KeyError, IndexError, ValueError, TypeError) as err:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Nothing to change there: {err}")
            return
        if await _store(connection, msg, co, replace(own, rows=rows), _row_errors(rows, co, co.rows_of(a))):
            connection.send_result(msg["id"], {"ok": True})
        return
    if a.recipe is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"{a.name} has its own steps, not a recipe")
        return
    if a.recipe.id not in co.book.mine:
        await co.book.async_ensure([a.recipe.id])
    i = msg["input"]
    new_input = Input(i["key"], i["kind"], None, i["label"], i["help"], i.get("section"))
    try:
        # a hand edit waiting to be taken (`incoming`) is the file as it is: built on, never dropped
        base = co.book.incoming.get(a.recipe.id) or co.book.mine[a.recipe.id]
        r = apply.make_setting(base, msg["row_id"], msg["path"], msg["value"], new_input)
    except ValueError as err:
        connection.send_result(msg["id"], {"errors": {"input": str(err)}})
        return
    except (KeyError, IndexError, TypeError) as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Nothing to make a setting of there: {err}")
        return
    others = {aid for aid, x in co.config.automations.items() if aid != a.id}
    await _save_recipe(connection, msg, co, a.recipe.id, r.text, msg["confirm"],
                       forms={a.id: {i["key"]: msg["value"]}}, ask=others)


@_command({"type": "activity", vol.Optional("day"): str, vol.Optional("everything", default=False): bool},
          is_async=False)
def ws_activity(hass, connection, msg, co) -> None:
    """The last 14 days, or one day (`day`: its local date, for older days loaded on scroll)."""
    now, tz = dt_util.utcnow(), dt_util.get_default_time_zone()
    if "day" in msg:
        try:
            day = date.fromisoformat(msg["day"])
        except ValueError:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Not a day: {msg['day']}")
            return
        start = datetime.combine(day, time.min, tz)
        entries = co.history.entries(start, datetime.combine(day + timedelta(days=1), time.min, tz))
    else:
        entries = co.history.entries(now - timedelta(days=ACTIVITY_DAYS), now + timedelta(days=1))
    every = msg["everything"]
    connection.send_result(msg["id"], {"days": activity.days(entries, now, tz, every),
                                       "foot": activity.foot(entries, every)})


@_command({"type": "trips", vol.Required("automation_id"): str,
           vol.Optional("hours", default=24): vol.All(vol.Coerce(float), vol.Range(min=1, max=720))},
          is_async=False)
def ws_trips(hass, connection, msg, co) -> None:
    if (a := _automation(connection, msg, co)) is None:
        return
    form = view.stair_form(co.rows_of(a), recipes.effective_form(a, co.config.house))
    if form is None:  # trips are a Direction block's, an own copy's too
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"{a.name} is not a staircase")
        return
    now, tz = dt_util.utcnow(), dt_util.get_default_time_zone()
    found = co.history.trips(a.id, now - timedelta(hours=msg["hours"]), now + timedelta(days=1))
    window = form["window_s"]
    connection.send_result(msg["id"], {
        "summary": trips.summary(found, now, msg["hours"]), "dots": trips.dots(found, window),
        "rows": trips.rows(found, tz), "calibration": trips.calibration_line(found, window, form.get("max_m")),
    })


# --- pickers and switches ----------------------------------------------------------------------

def _area_id(hass: HomeAssistant, entity_id: str) -> str | None:
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        return None
    if entry.area_id is None and entry.device_id and (device := dr.async_get(hass).async_get(entry.device_id)):
        return device.area_id
    return entry.area_id


def _entities(hass: HomeAssistant, role: str) -> list[dict]:
    domains, classes = ROLES[role]
    reg = er.async_get(hass)
    out: list[dict] = []
    for state in hass.states.async_all(domains):
        entry = reg.async_get(state.entity_id)
        if entry is not None and entry.platform == DOMAIN:
            continue  # Roomwise's own gentle covers
        cls = state.attributes.get("device_class")
        if classes is not None and cls is not None and cls not in classes:
            continue  # one with no class (a template, many mmWave sensors) can still be picked
        if role == "distance" and cls is None and state.attributes.get("unit_of_measurement") not in LENGTH_UNITS:
            continue  # …but a distance sensor is a distance class or reads in a length unit
        out.append({"entity_id": state.entity_id, "name": state.name, "area": _area_id(hass, state.entity_id)})
    if role == "notify":
        out += [{"entity_id": f"notify.{s}", "name": s.replace("_", " "), "area": None}
                for s in sorted(hass.services.async_services_for_domain("notify"))
                if s != "send_message" and hass.states.get(f"notify.{s}") is None]
        out.append(dict(PERSISTENT))
    return sorted(out, key=lambda e: e["entity_id"])


@_command({"type": "candidates", vol.Required("role"): str}, is_async=False)
def ws_candidates(hass, connection, msg, co) -> None:
    """What a field can pick: entities by role, the areas, and (role `switch`) Zigbee2MQTT switches."""
    role = msg["role"]
    if role not in ROLES:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"No such role: {role}")
        return
    areas = sorted(({"area_id": x.id, "name": x.name} for x in ar.async_get(hass).async_list_areas()),
                   key=lambda x: x["name"].lower())
    connection.send_result(msg["id"], {
        "entities": [] if role == "switch" else _entities(hass, role),
        "areas": areas,
        "devices": zigbee.switch_devices(hass) if role == "switch" else [],
    })


@_command({"type": "switch/buttons", vol.Required("device_id"): str})
async def ws_buttons(hass, connection, msg, co) -> None:
    topic, clicks = await zigbee.async_buttons(hass, msg["device_id"])
    connection.send_result(msg["id"], {"topic": topic, "buttons": [asdict(c) for c in clicks]})


@_command({"type": "switch/listen", vol.Required("device_id"): str}, is_async=False)
def ws_listen(hass, connection, msg, co) -> None:
    """Each press on the switch, as `{button, click, at}` ("press one on the wall to find it here")."""
    msg_id = msg["id"]

    @callback
    def pressed(click: zigbee.Click) -> None:
        connection.send_event(msg_id, {"button": click.button, "click": click.click,
                                       "at": dt_util.utcnow().isoformat()})

    @callback
    def closed() -> None:
        if connection.subscriptions.pop(msg_id, None) is not None:
            remove_listen()
            connection.send_event(msg_id, {"closed": True})
            connection.send_error(msg_id, ERR_CLOSED, "Roomwise was unloaded")

    remove_listen = co.intake.listen(msg["device_id"], pressed)
    remove_stop = co.async_on_stop(closed)

    @callback
    def unsubscribe() -> None:
        remove_listen()
        remove_stop()

    connection.subscriptions[msg_id] = unsubscribe
    connection.send_result(msg_id)


COMMANDS = (ws_subscribe, ws_get, ws_save, ws_quick, ws_create, ws_enable, ws_disable, ws_steps_view, ws_edit_steps,
            ws_delete, ws_house_get, ws_house_save, ws_light_save, ws_recipes, ws_activity, ws_trips, ws_candidates,
            ws_buttons, ws_listen, ws_recipe_get, ws_recipe_dump, ws_recipe_check, ws_recipe_complete, ws_recipe_add, ws_recipe_new, ws_recipe_remove,
            ws_recipe_save, ws_recipe_update, ws_make_setting, ws_helper_rename, ws_helper_remove, ws_made, ws_unused,
            ws_tariff_get, ws_tariff_save, ws_tariff_check, ws_tariff_enable, ws_tariff_disable, ws_engine_get, ws_engine_save,
            ws_import_list, ws_import_run, ws_blocks, ws_block_get, ws_block_check, ws_block_complete, ws_block_add,
            ws_block_new, ws_block_save, ws_block_remove, ws_block_update, ws_automation_dump, ws_automation_load, ws_follow)


@callback
def async_register(hass: HomeAssistant) -> None:
    for command in COMMANDS:
        websocket_api.async_register_command(hass, command)
