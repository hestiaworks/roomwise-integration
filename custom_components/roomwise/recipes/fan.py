"""The Fan recipe: one automation per fan — humidity and clear the air. Pure module.

Turned on two ways, each switchable: by hand (the wall switch or the fan itself), and
automatically when the humidity rises (or reaches a level; either may be off: 0). The off
side is the Fan off rule block (`blocks/fan.py`): how the fan came on decides how it goes
off; at most `max_s` whatever the rule.

Rows, as drawn on the Steps screen: `fan.when` (the fan turned on by hand · or the humidity
rises / reaches the level), `fan.if_rose` and `fan.then` (fan on — only on a rise or the
level: by hand it is on already), `fan.rule` (the block) with branches `rise` → `fan.rise`,
`by_hand` → `fan.by_hand`, `at_most` → `fan.at_most`, each turning the fan off. A fan with
no humidity sensor (the toilet's reports too rarely to tell a rise) has no fan-on rows.
Every command holds the fan.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..blocks.countdown import as_trigger
from ..house import HouseSettings
from ..model import Action, Condition, Row, Trigger
from ..sentence import C, P, Part, W, num, placeholder
from . import Field, RecipeDef, register

ID = "fan"
WHEN, IF_ROSE, THEN, RULE = "fan.when", "fan.if_rose", "fan.then", "fan.rule"
RISE, BY_HAND, AT_MOST = "fan.rise", "fan.by_hand", "fan.at_most"
_HOLDS = {"holds": True}
_VERB = {"off": "goes off", "on": "comes on"}

FIELDS = (
    Field("fan", "entity", None),
    Field("humidity", "entity", None),
    Field("light", "entity", None),
    Field("by_hand", "bool", True),
    Field("auto_rise_by", "percent", 8),
    Field("auto_within_s", "seconds", 600),
    Field("auto_level", "percent", 75),
    Field("margin", "percent", 5),
    Field("after_s", "seconds", 900, least=1),
    Field("max_s", "seconds", 3600, least=1),
    Field("handover_by", "percent", None),          # None: the automatic rise's
    Field("handover_within_s", "seconds", None),
    Field("start_event", "trigger", None),          # None: the light turns off
    Field("on_light_back", "choice", "cancel"),     # "cancel" | "restart"
)
_RULE_KEYS = ("auto_rise_by", "auto_within_s", "auto_level", "margin", "after_s", "max_s",
              "handover_by", "handover_within_s", "start_event", "on_light_back")


def _v(form: Mapping, key: str):
    v = form.get(key)
    return next(f.default for f in FIELDS if f.key == key) if v is None else v


def _by_hand(form: Mapping) -> bool:
    return form.get("by_hand") is not False


def _rises(form: Mapping) -> bool:
    return bool(form.get("humidity")) and bool(_v(form, "auto_rise_by"))


def _levels(form: Mapping) -> bool:
    return bool(form.get("humidity")) and bool(_v(form, "auto_level"))


def build(form: Mapping, house: HouseSettings, name: str = "") -> tuple[Row, ...]:
    fan, hum = form.get("fan"), form.get("humidity")
    triggers = []
    if _by_hand(form):
        triggers.append(Trigger("state", entity=fan, to="on", by_hand=True))
    if _rises(form):
        triggers.append(Trigger("rise", entity=hum, by=_v(form, "auto_rise_by"), within_s=_v(form, "auto_within_s")))
    if _levels(form):
        triggers.append(Trigger("level", entity=hum, above=_v(form, "auto_level")))
    rows = [Row(WHEN, "when", triggers=tuple(triggers))]
    if _rises(form) or _levels(form):
        rows += [Row(IF_ROSE, "if", condition=Condition("trigger", triggers=("rise", "level"))),
                 Row(THEN, "then", action=Action("turn_on", (fan,)), settings=_HOLDS)]
    settings = {"fan": fan, "humidity": hum, "light": form.get("light"), "name": name or None,
                "by_hand": _by_hand(form), **{k: _v(form, k) for k in _RULE_KEYS}}

    def off(row_id: str) -> tuple[Row, ...]:
        return (Row(row_id, "then", action=Action("turn_off", (fan,)), settings=_HOLDS),)

    branches = {"rise": off(RISE), "by_hand": off(BY_HAND), "at_most": off(AT_MOST)}
    return (*rows, Row(RULE, "block", block="fan_rule", settings=settings, branches=branches))


# --- Words ---------------------------------------------------------------------

def _t(seconds: float) -> str:
    return num(seconds, "s→min") if seconds and seconds % 60 == 0 else num(seconds, "s")


def _name(entity: str | None, names: Mapping[str, str], fallback: str) -> str:
    return (names.get(entity) or entity) if entity else fallback


def _after(form: Mapping, names: Mapping[str, str]) -> str:
    """What the clear-the-air countdown waits for: "the light goes off" (the default)."""
    ev, light = as_trigger(form.get("start_event")), form.get("light")
    if ev is None or ev.entity == light:
        if not light:
            return "the fan starts"
        subject, to = "the light", ev.to if ev is not None else "off"
    else:
        subject, to = _name(ev.entity, names, "it"), ev.to
    return f"{subject} {_VERB.get(to, 'changes')}"


def _automatic(form: Mapping) -> str:
    if _rises(form):
        return f"humidity rises *{num(_v(form, 'auto_rise_by'), '%')}* in *{_t(_v(form, 'auto_within_s'))}*"
    return f"humidity reaches *{num(_v(form, 'auto_level'), '%')}*"


def line(form: Mapping, names: Mapping[str, str]) -> str:
    clear = f"*{_t(_v(form, 'after_s'))}* after {_after(form, names)}"
    if not (_rises(form) or _levels(form)):
        return f"By hand → off {clear} · at most *{_t(_v(form, 'max_s'))}*"
    start = f"By hand, or {_automatic(form)}" if _by_hand(form) else _automatic(form).capitalize()
    out = f"{start} → fan on · off at *+{num(_v(form, 'margin'), '%')}*"
    return f"{out}, or {clear}" if _by_hand(form) else out


def describe(form: Mapping, names: Mapping[str, str]) -> list[Part]:
    fan = C(_name(form.get("fan"), names, ""), "fn") if form.get("fan") else placeholder("fan")
    after, most = C(_t(_v(form, "after_s")), "num"), C(_t(_v(form, "max_s")), "num")
    if not (_rises(form) or _levels(form)):
        light = form.get("light")
        if light and not form.get("start_event"):
            return [W("Turned on by hand →"), fan, W("off"), after, W("after"), C(_name(light, names, ""), "lt"),
                    W("goes off · at most"), most]
        return [W("Turned on by hand →"), fan, W("off"), after, W(f"after {_after(form, names)} · at most"), most]
    hum = C(_name(form.get("humidity"), names, "humidity"), "sn")
    if _rises(form):
        how = [W("rises"), C(num(_v(form, "auto_rise_by"), "%"), "num"), W("within"),
               C(_t(_v(form, "auto_within_s")), "num")]
    else:
        how = [W("reaches"), C(num(_v(form, "auto_level"), "%"), "num")]
    out = [W("By hand, or when" if _by_hand(form) else "When"), hum, *how, W("→"), fan, W("on · off at"),
           C(f"+{num(_v(form, 'margin'), '%')}", "num")]
    if _by_hand(form):
        return [*out, W("above before, or"), after, W(f"after {_after(form, names)} · at most"), most]
    return [*out, W("above before · at most"), most]


def tile() -> list[Part]:
    d = {}
    return [W("By hand, or when"), P("humidity"), W("rises"), C(num(_v(d, "auto_rise_by"), "%"), "num"), W("within"),
            C(_t(_v(d, "auto_within_s")), "num"), W("→"), P("fan"), W("on · off at"),
            C(f"+{num(_v(d, 'margin'), '%')}", "num"), W("above before, or"), C(_t(_v(d, "after_s")), "num"),
            W("after"), P("the light"), W("goes off")]


RECIPE = register(RecipeDef(ID, "Fan", 1, FIELDS, build, describe, line, tile))
