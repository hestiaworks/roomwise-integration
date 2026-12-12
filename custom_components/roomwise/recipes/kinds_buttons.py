"""The `buttons` step kind: a wall switch's buttons expanded into rows. Pure module.

Code, not file: one lane per button, in form order — `switch.<n>.when` (the button is pressed)
and `switch.<n>.button` (the Button block) with a branch per click that does something
(`switch.<n>.single` / `.double` / `.long`). Toggle and step carry the switch's own steps and
start-low in their params; the coordinator resolves them per light (light > switch > house).
Wall-switch commands never hold.

`form` here is `{devices, buttons, steps, start_low}`: `devices` — `[{device_id, topic}]`;
`buttons` — `{"<device_id or topic>|<label>": {single, double, long?}}`, each click
`{do: "toggle" | "on" | "off" | None, targets: [...]}` or `{do: "step", light}`.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..model import Action, Row, Trigger

CLICKS = ("single", "double", "long")
KINDS = {"toggle": "toggle", "on": "turn_on", "off": "turn_off"}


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
