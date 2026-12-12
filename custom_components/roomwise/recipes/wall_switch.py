"""The Wall switch recipe: what each button of a switch does. Pure module.

Form: `devices` — the switch, `[{device_id, topic}]` (`device_id` None while Zigbee2MQTT
hasn't announced it: presses are then matched on the action topic); `buttons` —
`{"<device_id or topic>|<label>": {single, double, long?}}`, each click
`{do: "toggle" | "on" | "off" | None, targets: [...]}` or `{do: "step", light}` (the next
brightness step); `steps` / `start_low` — the switch's own (None: the house's); `lights` —
the shared per-light settings, shown here but kept in `ConfigStore.lights` (the page saves
them there; building ignores this copy).

Rows: one lane per button, in form order — `switch.<n>.when` (the button is pressed) and
`switch.<n>.button` (the Button block) with a branch per click that does something
(`switch.<n>.single` / `.double` / `.long`). Toggle and step carry the switch's own steps
and start-low in their params; the coordinator resolves them per light (light > switch >
house). Wall-switch commands never hold.

Words: an entity's area name comes in `names` under `"area:<entity_id>"` (for "kitchen
lights off"); a switch's own name under its device id, else it is read from the topic.
"""

from __future__ import annotations

from collections.abc import Mapping
from ..house import HouseSettings, validate_house
from ..model import Row
from ..sentence import C, P, Part, W, placeholder
from . import Field, RecipeDef, register
from .kinds_buttons import CLICKS, expand, split_key
from .kinds_buttons import KINDS as _KINDS

ID = "wall_switch"
NOTHING = "—"

FIELDS = (
    Field("devices", "switches", []),
    Field("buttons", "buttons", {}),
    Field("steps", "steps", None, house_key="steps"),
    Field("start_low", "start_low", None, house_key="start_low"),
    Field("lights", "light_settings", {}),
)


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    return expand(form)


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


def _does(click: Mapping | None) -> bool:
    click = click or {}
    if click.get("do") == "step":
        return bool(click.get("light"))
    return click.get("do") in _KINDS and bool(click.get("targets"))


def _clicks(form: Mapping):
    """(label, click name, click) for every click that does something, in button order."""
    for key, clicks in (form.get("buttons") or {}).items():
        for c in CLICKS:
            if _does((clicks or {}).get(c)):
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
            if not _does(click):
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
    return _named(form, names) or "a switch"


def _named(form: Mapping, names: Mapping[str, str]) -> str | None:
    """The switch's name, or None while no switch is picked."""
    for d in form.get("devices") or ():
        if d.get("device_id") and names.get(d["device_id"]):
            return names[d["device_id"]]
        topic = str(d.get("topic") or "").strip("/")
        if topic:
            parts = topic.split("/")
            return parts[-2] if len(parts) >= 2 and parts[-1] == "action" else parts[-1]
    return None


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    """"Each button of [Staircase Down Switch] → toggle [Kitchen LED] [Staircase LED] · double click:
    brightness steps · top left: kitchen lights off"."""
    name = _named(form, names)
    out: list[Part] = [W("Each button of"), C(name, "sn") if name else placeholder("switch")]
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


def tile() -> list[Part]:
    return [W("Each button of"), P("a switch"), W("→ toggle, on, off or brightness steps for"), P("lights")]


RECIPE = register(RecipeDef(ID, "Wall switch", 1, FIELDS, build, describe, line, tile))
