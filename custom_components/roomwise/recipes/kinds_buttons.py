"""The `buttons` step kind: a wall switch's buttons expanded into rows, and their words. Pure module.

Code, not file: one lane per button, in form order — `switch.<n>.when` (the button is pressed)
and `switch.<n>.button` (the Button block) with a branch per click that does something
(`switch.<n>.single` / `.double` / `.long`). Toggle and step carry the switch's own steps and
start-low in their params; the coordinator resolves them per light (light > switch > house).
Wall-switch commands never hold.

`form` here is `{devices, buttons, steps, start_low}`: `devices` — `[{device_id, topic}]`;
`buttons` — `{"<device_id or topic>|<label>": {single, double, long?}}`, each click
`{do: "toggle" | "on" | "off" | None, targets: [...]}` or `{do: "step", light}`.

Also here, from 0.1's Wall switch recipe: `validate` (the form's own steps), `map` (each button and
what it does, for the expanded row), `switch_name`, and the words the `switch_*` filters say. An
entity's area name comes in `names` under `"area:<entity_id>"` (for "kitchen lights off"); a
switch's own name under its device id, else it is read from the topic.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..house import validate_house
from ..model import Action, Row, Trigger
from ..sentence import C, Part, W

CLICKS = ("single", "double", "long")
KINDS = {"toggle": "toggle", "on": "turn_on", "off": "turn_off"}
NOTHING = "—"


def split_key(key: str) -> tuple[str, str]:
    """"dev1|Top left" → ("dev1", "Top left")."""
    switch, _, label = key.rpartition("|")
    return switch, label


def _switch_of(form: Mapping, ref: str) -> tuple[str | None, str | None]:
    """(device id, topic) of the switch a button key names."""
    for d in form.get("devices") or ():
        if ref and ref in (d.get("device_id"), d.get("topic")):
            return d.get("device_id") or None, d.get("topic") or None
    return None, None


def _own(form: Mapping) -> dict[str, Any]:
    """The switch's own steps / start-low, as the toggle and step actions carry them."""
    out: dict[str, Any] = {}
    if form.get("steps"):
        out["steps"] = [int(x) for x in form["steps"]]
    if form.get("start_low"):
        out["start_low"] = dict(form["start_low"])
    return out


def _action(click: Mapping, own: Mapping) -> Action | None:
    do = click.get("do")
    if do == "step":
        return Action("step", (click["light"],), params=dict(own)) if click.get("light") else None
    targets = tuple(click.get("targets") or ())
    if do not in KINDS or not targets:
        return None
    return Action(KINDS[do], targets, params=dict(own) if do == "toggle" else {})


def expand(form: Mapping) -> tuple[Row, ...]:
    """The rows of every button that does something on a switch that is known."""
    own = _own(form)
    rows: list[Row] = []
    for n, (key, clicks) in enumerate((form.get("buttons") or {}).items(), start=1):
        device_id, topic = _switch_of(form, split_key(key)[0])
        label = split_key(key)[1]
        branches = {}
        for click in CLICKS:
            act = _action((clicks or {}).get(click) or {}, own)
            if act is not None:
                branches[click] = (Row(f"switch.{n}.{click}", "then", action=act),)
        if not branches or not (device_id or topic):
            continue
        rows.append(Row(f"switch.{n}.when", "when",
                        triggers=(Trigger("button", device_id=device_id, topic=topic, button=label),)))
        rows.append(Row(f"switch.{n}.button", "block", block="button", branches=branches, settings={
            "device_id": device_id, "topic": topic, "button": label,
            "clicks": {c: dict(v) for c, v in (clicks or {}).items() if c in branches}}))
    return tuple(rows)


def validate(form: Mapping) -> dict[str, str]:
    """Field → plain-word error: the switch's own steps and each light's, 2 to 6 as in Settings."""
    errors: dict[str, str] = {}
    if form.get("steps") and (err := validate_house({"steps": form["steps"]}).get("steps")):
        errors["steps"] = err
    for light, own in (form.get("lights") or {}).items():
        if (own or {}).get("steps") and (err := validate_house({"steps": own["steps"]}).get("steps")):
            errors[f"lights.{light}.steps"] = err
    return errors


# --- Words ---------------------------------------------------------------------

def _names(entities, names: Mapping[str, str]) -> list[str]:
    return [names.get(e) or e for e in entities]


def _area_lights(targets, names: Mapping[str, str]) -> str | None:
    """"kitchen": more than two lights, all in one area."""
    areas = {names.get(f"area:{t}") for t in targets}
    if len(targets) > 2 and len(areas) == 1 and None not in areas:
        return str(areas.pop()).lower()
    return None


def _on_off(click: Mapping, names: Mapping[str, str]) -> str:
    """"kitchen lights off" / "Hall LED, Porch Light on"."""
    targets = list(click.get("targets") or ())
    area = _area_lights(targets, names)
    who = f"{area} lights" if area else ", ".join(_names(targets, names))
    return f"{who} {click['do']}"


def does_something(click: Mapping | None) -> bool:
    click = click or {}
    if click.get("do") == "step":
        return bool(click.get("light"))
    return click.get("do") in KINDS and bool(click.get("targets"))


def _clicks(form: Mapping):
    """(label, click name, click) for every click that does something, in button order."""
    for key, clicks in (form.get("buttons") or {}).items():
        for c in CLICKS:
            if does_something((clicks or {}).get(c)):
                yield split_key(key)[1], c, clicks[c]


def _toggled(form: Mapping) -> list[str]:
    out: list[str] = []
    for _label, _c, click in _clicks(form):
        if click["do"] == "toggle":
            out += [t for t in click["targets"] if t not in out]
    return out


def _count(form: Mapping) -> str:
    n = len(form.get("buttons") or {})
    return f"{n} button" if n == 1 else f"{n} buttons"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    """"*4 buttons* · Kitchen LED, Staircase LED, kitchen lights off"."""
    parts = _names(_toggled(form), names)
    parts += [_on_off(click, names) for _l, _c, click in _clicks(form) if click["do"] in ("on", "off")]
    parts = list(dict.fromkeys(parts))  # a light two buttons act on is said once
    return " · ".join([f"*{_count(form)}*", ", ".join(parts)]) if parts else f"*{_count(form)}*"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def map(form: Mapping, names: Mapping[str, str]) -> list[tuple[str, str]]:  # noqa: A001 - the plan's name
    """Each button and what it does, for the expanded row: ("Bottom left", "Kitchen LED · double: brightness")."""
    out: list[tuple[str, str]] = []
    for key, clicks in (form.get("buttons") or {}).items():
        said: list[str] = []
        lit: list[str] = []
        for c in CLICKS:
            click = (clicks or {}).get(c)
            if not does_something(click):
                continue
            if click["do"] == "step":
                what = "brightness" if click["light"] in lit else f"{names.get(click['light']) or click['light']} brightness"
            elif click["do"] == "toggle":
                lit += list(click["targets"])
                what = ", ".join(_names(click["targets"], names))
            else:
                what = _on_off(click, names)
            said.append(_cap(what) if c == "single" else f"{c}: {what}")
        out.append((split_key(key)[1], " · ".join(said) or NOTHING))
    return out


def switch_name(form: Mapping, names: Mapping[str, str]) -> str:
    """The switch's name: its device's, else the middle of its action topic."""
    return named(form, names) or "a switch"


def named(form: Mapping, names: Mapping[str, str]) -> str | None:
    """The switch's name, or None while no switch is picked."""
    for d in form.get("devices") or ():
        if d.get("device_id") and names.get(d["device_id"]):
            return names[d["device_id"]]
        topic = str(d.get("topic") or "").strip("/")
        if topic:
            parts = topic.split("/")
            return parts[-2] if len(parts) >= 2 and parts[-1] == "action" else parts[-1]
    return None


def does(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """What the buttons do, after the switch's name: "→ toggle [Kitchen LED] [Staircase LED] · double
    click: brightness steps · top left: kitchen lights off"."""
    out: list[Part] = []
    toggled = _names(_toggled(form), names)
    rest: list[str] = []
    if any(click["do"] == "step" for _l, _c, click in _clicks(form)):
        rest.append("double click: brightness steps")
    for label, c, click in _clicks(form):
        if click["do"] in ("on", "off"):
            where = label.lower() if c == "single" else f"{label.lower()} {c}"
            rest.append(f"{where}: {_on_off(click, names)}")
    if toggled:
        out += [W("→ toggle"), *(C(n, "lt") for n in toggled)]
        if rest:
            out.append(W("· " + " · ".join(rest)))
    elif rest:
        out.append(W("→ " + " · ".join(rest)))
    else:
        out.append(W("→ nothing yet"))
    return out
