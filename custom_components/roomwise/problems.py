"""Problems: the warnings at the top of the Now page. Pure module.

`evaluate` looks at the automations that are switched on and says in plain words what is wrong:
a presence sensor stuck on, a humidity sensor gone silent, a target that is missing or
unavailable, a step that can't work, wall switches that can't be heard. Switched-off
automations raise nothing — except the four things they can leave behind: an old automation
turned on again (the replacement is paused), a power-cycle plug left off, a failed cover
entity-id give-back, and (any automation's) failed calls still remembered.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from . import blocks
from .activity import old_back_on
from .blocks.base import Reading
from .blocks.gates import NEVER_DISTANCE, limited_distances, never_distance, stuck_at
from .blocks.presence import _all_lights
from .blocks.watchdog import duration
from .engine import RunState
from .house import HouseSettings, resolve
from .model import Automation, Known, Row, RowProblem, _gone, lanes, validate_rows

MQTT_TITLE = "Wall switches can’t be heard: MQTT is not connected"  # a title, as the canvas’s, has no full stop
_SEVERITY = ("critical", "warning", "info")
_SWITCHING = ("light_on", "light_off", "toggle", "turn_on", "turn_off", "select", "step")
PRESENCE = "presence_light"
_HUMIDITY_BLOCKS = ("fan_rule", "humidity")


@dataclass(frozen=True)
class Problem:
    key: str
    severity: Literal["critical", "warning", "info"]
    title: str
    detail: str
    automation_id: str | None
    since: datetime | None


def _walk(rows):
    for r in rows:
        yield r
        for sub in r.branches.values():
            yield from _walk(sub)


def _blocks_of(rows):
    for r in _walk(rows):
        block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
        if block is not None:
            yield r, block


def _targets(rows) -> list[str]:
    out: list[str] = []
    for r in _walk(rows):
        if r.action is not None and r.action.kind in _SWITCHING:
            out += [t for t in r.action.targets if t not in out]
        elif r.block == PRESENCE:
            out += [t for t in _all_lights(r.settings) if t not in out]
    return out


def _owns(rows, entity: str) -> bool:
    for r in _walk(rows):
        if entity in (t.entity for t in r.triggers) or (r.action is not None and entity in r.action.targets):
            return True
    return any(entity in block.watches(r.settings) for r, block in _blocks_of(rows))


def _name(names: Mapping[str, str], entity: str) -> str:
    return names.get(entity) or entity


def _minutes(d: timedelta) -> str:
    return f"{d.total_seconds() / 60:g}"


def _stuck(a: Automation, rows, states, now, names, house) -> list[Problem]:
    out = []
    for r, block in _blocks_of(rows):
        if r.block != PRESENCE:
            continue
        for sensor in r.settings.get("sensors") or ():
            reading = states.get(sensor)
            at = stuck_at(reading, house)
            if at is None or at > now:
                continue
            out.append(Problem(
                f"stuck:{a.id}:{sensor}", "warning",
                f"{_name(names, sensor)} stuck for {duration(now - reading.reported)}",
                f"Treated as nobody there, so {a.name} turned its lights off.", a.id, reading.reported))
    return out


def _silent(a: Automation, rows, states, now, names, house: HouseSettings) -> list[Problem]:
    """A humidity sensor with no report for the house's `silent_min` (2 h)."""
    out, seen = [], set()
    after = timedelta(minutes=house.silent_min)
    for r, _ in _blocks_of(rows):
        sensor = r.settings.get("humidity") if r.block in _HUMIDITY_BLOCKS else None
        reading = states.get(sensor) if sensor else None
        if reading is None or reading.reported is None or sensor in seen or now - reading.reported < after:
            continue
        seen.add(sensor)
        limit = timedelta(seconds=float(r.settings.get("max_s") or 3600))
        out.append(Problem(
            f"silent:{a.id}:{sensor}", "warning",
            f"{_name(names, sensor)} silent for {duration(now - reading.reported)}",
            f"Until it reports again, {a.name} stops only at its {_minutes(limit)} min limit. "
            "Press the sensor’s button if it stays silent.", a.id, reading.reported))
    return out


def _distance(a: Automation, rows, names, seen: Mapping[str, Mapping]) -> list[Problem]:
    """A distance sensor used with a limit that has never read a distance while its presence sensor was on."""
    return [Problem(f"distance:{a.id}:{d}", "warning", f"{_name(names, d)} has never reported a distance",
                    f"{NEVER_DISTANCE} {a.name} counts someone only within its limit.", a.id, None)
            for d in limited_distances(rows) if never_distance(seen, d)]


def _unavailable(a: Automation, rows, states, names) -> list[Problem]:
    out = []
    for target in _targets(rows):
        reading = states.get(target)
        if reading is not None and reading.state == "unavailable":
            out.append(Problem(f"unavailable:{a.id}:{target}", "warning", f"{_name(names, target)} is unavailable",
                               f"{a.name} can’t switch it until it is back.", a.id, reading.changed))
    return out


def _step_problems(a: Automation, rows, known: Known) -> list[Problem]:
    found = list(validate_rows(rows, known))
    for r, block in _blocks_of(rows):  # entities named inside a block's settings
        found += [RowProblem(r.id, _gone(entity)) for entity in sorted(block.watches(r.settings))
                  if entity not in known.entities and _gone(entity) not in (p.text for p in found)]
    return [Problem(f"row:{a.id}:{p.row_id}:{p.text}", "warning", f"{a.name} can’t run as set up", p.text, a.id, None)
            for p in found]


def _step_problems_off(a: Automation, rows, known: Known) -> list[Problem]:
    """What a switched-off automation's steps say wrong about themselves (a distance limit with no sensor):
    listed as information, so the row is found before the automation is switched on. Whether what it names
    exists is left to when it is on."""
    return [Problem(f"row:{a.id}:{p.row_id}:{p.text}", "info", f"{a.name} (switched off) can’t run as set up", p.text, a.id, None)
            for p in validate_rows(rows, known) if p.local]


def _has_buttons(rows) -> bool:
    return any(t.kind == "button" for when, _ in lanes(rows) for t in when.triggers)


def _old_on(a: Automation, states) -> Problem:
    on = [r for r in a.replaces if (s := states.get(r.id)) is not None and s.state == "on"]
    old = (on or list(a.replaces) or [None])[0]
    what, _, sentence = old_back_on(old.name if old is not None else "The old automation", a.name)
    return Problem(f"old_on:{a.id}", "warning", what, sentence, a.id, None)


def _plug_left_off(a: Automation, rows, runs, states) -> list[Problem]:
    run = runs.get(a.id)
    out = []
    for r, block in _blocks_of(rows):
        watch = getattr(block, "plug_watch", None)
        spec = watch(r.settings, run.memory.get(r.id, {}) if run is not None else {}) if watch else None
        plug = states.get(spec.plug) if spec is not None else None
        if spec is not None and (plug is None or plug.state != "on"):
            out.append(Problem(
                f"plug_off:{a.id}:{spec.plug}", "critical", f"{spec.name} plug is off",
                f"{a.name} was switched off in the middle of a power-cycle and the plug did not come back on. "
                "Check it now.", a.id, None))
    return out


def evaluate(automations: list[Automation] | tuple[Automation, ...],
             rows_of: Callable[[Automation], tuple[Row, ...]],
             runs: Mapping[str, RunState], states: Mapping[str, Reading], now: datetime,
             names: Mapping[str, str], mqtt_ok: bool, known: Known, *,
             house: HouseSettings | None = None,
             failed: Mapping[str, tuple[datetime, str]] | None = None,
             cover_ids: Mapping[str, Mapping[str, str]] | None = None,
             broken: Mapping[str, str] | None = None,
             recipe_files: Mapping[str, tuple[str, list]] | None = None,
             extra: list[Problem] | tuple[Problem, ...] = (), paused: bool = False,
             runaways: Mapping[str, tuple[datetime, str]] | None = None,
             block_files: Mapping[str, tuple[str, list]] | None = None,
             distance_seen: Mapping[str, Mapping] | None = None) -> list[Problem]:
    """What is wrong now, critical first. `rows_of` gives an automation's rows as it runs them;
    `mqtt_ok` is `coordinator.buttons_heard is not False`; `failed` is `coordinator.failed`;
    `cover_ids` is the gentle covers' records in `ConfigStore.taken_ids` (automation id → `{own, old}`; a
    record is rightly there only while its automation is on);
    `broken` is `coordinator.broken` (automations skipped because they can't run as set up);
    `recipe_files` is {recipe id: (its name, the file's errors)} for My recipes files that can't be
    used now (`RecipeBook.broken`); `extra` are the house settings' own (`tariff_problems`); `paused`:
    Settings › Roomwise "Pause all" is on (an info line); `runaways`: `coordinator.runaway`
    (automation id → (when, words): a state machine that stopped a loop); `block_files`: as
    `recipe_files`, for My blocks (`BlockBook.broken`); `distance_seen`: `RuntimeStore.distance_seen`."""
    house = house or HouseSettings()
    out: list[Problem] = []
    owned: list[tuple[Automation, tuple[Row, ...]]] = []
    buttons = False
    broken = dict(broken or {})
    for a in automations:
        if a.id in broken:
            out.append(_cant_run(a, broken[a.id]))
            continue
        try:
            found, rows = _of(a, rows_of(a), runs, states, now, names, known, house, cover_ids, distance_seen or {})
        except Exception as err:  # noqa: BLE001 - one automation must never hide the others' problems
            out.append(_cant_run(a, f"{type(err).__name__}: {err}"))
            continue
        out += found
        if a.enabled and a.id in (runaways or {}):
            out.append(runaway(a, runaways[a.id][1], runaways[a.id][0]))
        owned.append((a, rows))
        buttons = buttons or (a.enabled and _has_buttons(rows))
    for bid, (name, found, *keeps) in (block_files or {}).items():
        out.append(block_file_problem(bid, name, found, *keeps))
    for rid, (name, found, *keeps) in (recipe_files or {}).items():
        out.append(recipe_file_problem(rid, name, found, *keeps))
    out += list(extra)
    if paused:
        out.append(PAUSED_PROBLEM)
    if buttons and not mqtt_ok:
        out.append(Problem("mqtt", "warning", MQTT_TITLE,
                           "Presses on the wall switches are not seen until MQTT is connected.", None, None))
    for entity, (at, what) in (failed or {}).items():
        owners = [a for a, rows in owned if _owns(rows, entity)]
        if owners and not any(a.enabled for a in owners):
            continue
        out.append(Problem(f"failed:{entity}", "warning", what,
                           "Home Assistant did not do it. This stays here until a later call to "
                           f"{_name(names, entity)} works.", next((a.id for a in owners if a.enabled), None), at))
    return sorted(out, key=lambda p: _SEVERITY.index(p.severity))


PAUSED_PROBLEM = Problem(
    "paused", "info", "Roomwise is paused",
    "Only Wall switch automations act; nothing else is turned on or off. Resume in Settings › Roomwise.",
    None, None)

TARIFF = "Electricity tariff"


def tariff_problems(zones, meters: Mapping[str, tuple[str, tuple[str, ...]]], *, paused_by: str | None = None,
                    needs_removal: tuple[str, ...] = (), own_ids: Mapping[str, str] | None = None) -> list[Problem]:
    """The Electricity tariff's problems: a utility meter whose tariff select has no option for a
    zone (`meters`: select → (its name, its options)), the setting paused because the old one it
    replaces was turned on again, an old entity Roomwise can't take the id of (a YAML one)."""
    out: list[Problem] = []
    if paused_by is not None:
        what, _, sentence = old_back_on(paused_by, TARIFF)
        out.append(Problem("old_on:tariff", "warning", what, sentence, None, None))
    for meter, (name, options) in meters.items():
        have = {str(o).casefold() for o in options}
        for z in zones:
            if z.name.casefold() not in have:
                listed = ", ".join(str(o) for o in options) or "none"
                out.append(Problem(
                    f"tariff_meter:{meter}:{z.name}", "warning", f"{name} has no “{z.name}” tariff",
                    f"Its tariffs are {listed}, so it can’t follow the {z.name} zone. Give the zone one of "
                    f"those names, or add “{z.name}” to the meter’s tariffs.", None, None))
    for eid in needs_removal:
        own = (own_ids or {}).get(eid)
        out.append(Problem(
            f"tariff_yaml:{eid}", "warning", f"Remove ‘{eid}’ from your YAML, then take it over",
            f"It is written in YAML, so Roomwise can’t give it another id. Roomwise’s own is "
            f"{own or 'waiting'} until then; switch the tariff off and on again once it is gone.", None, None))
    return out


def recipe_file_problem(recipe_id: str, name: str, found: list, keeps: bool = True) -> Problem:
    """A My recipes file that can't be used: which file, which line, and that nothing stopped
    (`keeps`: a last good version runs for automations made from it)."""
    if not recipe_id:  # the folder itself
        return Problem("recipe_folder", "warning", "My recipes can’t be read",
                       f"/config/roomwise/recipes/: {found[0].text} Roomwise keeps running the recipes as they last were.",
                       None, None)
    if recipe_id.startswith("file:"):  # a file whose name isn't a recipe id
        name = recipe_id.removeprefix("file:")
        return Problem(f"recipe_name:{name}", "warning", "A file in My recipes has a name Roomwise can’t use",
                       f"{name}: a recipe file is named after its recipe: small letters, digits and _ only, "
                       "like staircase_copy.yaml. Roomwise passes it over until it is renamed or moved out "
                       "of /config/roomwise/recipes/.", None, None)
    first = found[0]
    gone = first.text.startswith("The file is gone")
    detail = f"{recipe_id}.yaml: {first.text}" if gone else f"{recipe_id}.yaml, line {first.line}: {first.text}"
    if not gone and keeps and "last good" not in first.text and not getattr(first, "words_only", False):
        detail += " Its automations keep running the last good version until the file is fixed."
    if len(found) > 1:
        detail += f" ({len(found) - 1} more on the recipe’s File tab.)"
    return Problem(f"recipe_file:{recipe_id}", "warning", f"The {name} recipe file has a problem", detail, None, None)


def block_file_problem(block_id: str, name: str, found: list, keeps: bool = True) -> Problem:
    """A My blocks file that can't be used: which file, which line, and that nothing stopped
    (`keeps`: a last good version runs for the recipes that use it)."""
    if not block_id:  # the folder itself
        return Problem("block_folder", "warning", "My blocks can’t be read",
                       f"/config/roomwise/blocks/: {found[0].text} Roomwise keeps running the blocks as they last were.",
                       None, None)
    if block_id.startswith("file:"):  # a file whose name isn't a block id
        name = block_id.removeprefix("file:")
        return Problem(f"block_name:{name}", "warning", "A file in My blocks has a name Roomwise can’t use",
                       f"{name}: a block file is named after its block: small letters, digits and _ only, "
                       "starting with a letter, like my_block.yaml. Roomwise passes it over until it is renamed "
                       "or moved out of /config/roomwise/blocks/.", None, None)
    first = found[0]
    gone = first.text.startswith("The file is gone")
    detail = f"{block_id}.yaml: {first.text}" if gone else f"{block_id}.yaml, line {first.line}: {first.text}"
    if not gone and keeps and "last good" not in first.text and not getattr(first, "words_only", False):
        detail += " The recipes that use it keep running the last good version until the file is fixed."
    if len(found) > 1:
        detail += f" ({len(found) - 1} more on the block’s File tab.)"
    return Problem(f"block_file:{block_id}", "warning", f"The {name} block file has a problem", detail, None, None)


def runaway(a: Automation, words: str, since: datetime | None) -> Problem:
    """A state machine of the automation stopped a loop (`Effects.runaway`); it keeps running."""
    return Problem(f"runaway:{a.id}", "warning", f"{a.name} stopped a loop",
                   f"{words} {a.name} keeps running; look at that state’s ways out in the block’s file.", a.id, since)


def _cant_run(a: Automation, what: str) -> Problem:
    return Problem(f"cant_run:{a.id}", "warning", f"{a.name} can’t run as set up — open its Settings",
                   f"Roomwise skips it so the others keep running ({what}).", a.id, None)


def _of(a: Automation, rows, runs, states, now, names, known, house, cover_ids,
        distance_seen: Mapping[str, Mapping] | None = None) -> tuple[list[Problem], tuple]:
    """One automation's problems."""
    out: list[Problem] = []
    if not a.enabled:
        if a.paused_reason == "old_on":
            out.append(_old_on(a, states))
        out += _plug_left_off(a, rows, runs, states)
        out += _step_problems_off(a, rows, known)
        if a.id in (cover_ids or {}):
            ids = cover_ids[a.id]
            out.append(Problem(
                f"cover_ids:{a.id}", "warning", f"{a.name}: curtain entity ids not given back",
                f"{_name(names, ids.get('old', ''))} should be the old curtain again, but the swap failed and "
                "nothing retries it. Switch this automation on again, or switch the room back on in the Gentle Cover module.",
                a.id, None))
        return out, rows
    h = resolve(house, a.overrides)
    out += _step_problems(a, rows, known)
    out += _stuck(a, rows, states, now, names, h)
    out += _silent(a, rows, states, now, names, h)
    out += _unavailable(a, rows, states, names)
    out += _distance(a, rows, names, distance_seen or {})
    return out, rows
