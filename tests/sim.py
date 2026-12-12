"""Random event orders through the pure engine, with restarts (the random-sequence tests).

`Sim` is the coordinator's running loop without Home Assistant: every input goes through
`engine.handle`, every command through the same holds rule (`holds.apply`), a sensor that goes
unavailable through the same `GoneHold`, and a restart through the same save, catch-up and
`start` as `Coordinator.async_start` — in the same order, through `catch_up`'s own functions
(`split`, `only_turns_off`, `after_start`), with "turn off what should already be off" on for even
seeds and off for odd ones. Pause all is there too: while paused only a Wall switch automation
(or one mid power-cycle) hears anything, and ending it catches up as `async_set_engine` does.
`events` makes the inputs: sensors (on, off, gone), numbers (distance, humidity, power, voltage),
button presses, lights by hand, waits, Pause all on and off, and restarts (sensors that changed
while Home Assistant was off read as changed some time back, not at the start).

`Sim.check` (after every event) and the restart itself raise with the seed, the event's index
and the last 20 events when an invariant breaks:

1. a held light is never off (nor turned off by a command while someone still holds it);
2. every timer fires or is cancelled: nothing is due in the past;
3. memory reads back as saved: the run state, the holds and the gone sensors survive JSON;
4. a sensor the Watchdog remembers as out is timed, told, or was left as it was (said in Activity);
5. a state machine is always in one of its declared states, and each of its timers is `after` or
   `for.<that state>.<n>`.

Besides one automation per Library recipe, two use blocks (made from the recipes below, kept as
their own steps so the Library's list doesn't change): `washer_states` (the appliance cycle as a
state machine, turning a light off as "finished" ends) and `hall_lfaw` (lights for a while, a
block built from steps). `use_sim_blocks()` puts their block files in use; the caller takes them
out again (`recipes.use_blocks({})`).
"""
from __future__ import annotations

import json
import random
from collections import deque
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any

from custom_components.roomwise import blocks, catch_up, engine, holds
from custom_components.roomwise.blocks.machine import MachineBlock
from custom_components.roomwise.blocks.base import Ctx, Reading
from custom_components.roomwise.catch_up import HA_OFF, PAUSED
from custom_components.roomwise.engine import EngineInput, RunState
from custom_components.roomwise.gone import DOMAINS as GONE_DOMAINS
from custom_components.roomwise.gone import GONE, GoneHold
from custom_components.roomwise.holds import HoldBook
from custom_components.roomwise.house import HouseSettings
from custom_components.roomwise.model import Automation
from custom_components.roomwise.recipes import ensure_library, new_from_recipe, rows_of, use_blocks
from custom_components.roomwise.recipes.blockfile import parse_block
from custom_components.roomwise.recipes.compile import build_rows
from custom_components.roomwise.recipes.fileformat import parse

from .blockfiles import CYCLE_STATES_OFF_AFTER, LIGHT_FOR_A_WHILE
from .stairs import v3

T0 = datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)
CATCH_UP = timedelta(minutes=30)   # Settings' defaults
GONE_AFTER = timedelta(minutes=10)
RUNAWAY = 500                       # runs one event may cause before it counts as a loop

# --- the house -------------------------------------------------------------------------------

A, B, C = "light.a", "light.b", "light.c"
M1, M2 = "binary_sensor.motion_one", "binary_sensor.motion_two"
BOTTOM, TOP = "binary_sensor.stairs_bottom", "binary_sensor.stairs_top"
DIST = "sensor.stairs_distance"
HUM, FAN = "sensor.bath_humidity", "fan.bath"
PLUG, POWER, VOLT = "switch.boiler_plug", "sensor.boiler_power", "sensor.boiler_voltage"
WASH = "sensor.washer_power"
SOURCE, SELECT = "binary_sensor.night_tariff", "select.tariff"
COVER = "cover.made_up_curtain"
DEVICE, TOPIC = "made_up_switch", "zigbee2mqtt/Made Up Switch/action"


def _lights(*dimmable: str) -> dict:
    return {p: {"regular": [], "dimmable": list(dimmable)} for p in ("day", "evening", "night")}


FORMS: dict[str, tuple[str, dict]] = {
    "motion_one": ("motion_light", {"sensors": [M1], "lights": _lights(A, B), "off_after_s": 60}),
    "motion_two": ("motion_light", {"sensors": [M2], "lights": _lights(B, C), "distance_sensors": [DIST],
                                    "max_distance_m": 2.0}),
    # 0.2's form, read as version 3 reads it (lights by time of day)
    "stairs": ("staircase", v3({"bottom": BOTTOM, "top": TOP, "bottom_distance": DIST, "lights": [C],
                                "down_lights": [A], "keep_on_while": M2})),
    "switch": ("wall_switch", {"devices": [{"device_id": DEVICE, "topic": TOPIC}], "buttons": {
        f"{DEVICE}|Top left": {"single": {"do": "toggle", "targets": [A]},
                               "double": {"do": "on", "targets": [B]},
                               "long": {"do": "off", "targets": [C]}}}}),
    "fan": ("fan", {"fan": FAN, "humidity": HUM, "light": B}),
    "recovery": ("recovery", {"device_name": "Made up boiler", "plug_switch": PLUG, "power_sensor": POWER,
                              "voltage_sensor": VOLT, "protection_power": 5, "auto_recovery": True}),
    "watchdog": ("watchdog", {"entities": [M1, BOTTOM], "for_min": 30}),
    "appliance": ("appliance", {"power": WASH, "appliance_name": "Made up washer", "notify_targets": ["notify.phone"]}),
    "tariff": ("tariff", {"source": SOURCE, "selects": [SELECT]}),
    "ha_start": ("ha_start", {"action": {"kind": "turn_on", "targets": [C]}, "wait_min": 5}),
    "curtains": ("gentle_curtains", {"covers": [COVER]}),
}


WASHER_STATES = """\
recipe: washer_states
name: Washer states
inputs:
  power:  {type: sensor, label: Power}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: washer.cycle, block: cycle_states, with: {power: $power, lights: $lights}}
"""

HALL_LFAW = """\
recipe: hall_lfaw
name: Hall for a while
inputs:
  sensor: {type: motion sensor, label: Sensor}
  lights: {type: lights, default: [], label: Lights}
steps:
  - {id: hall.when, when: [{sensor: $sensor, to: "on"}]}
  - {id: hall.lit, block: light_for_a_while, with: {lights: $lights, for_s: 90}}
"""

BLOCK_FORMS: dict[str, tuple[str, dict]] = {
    "washer_states": (WASHER_STATES, {"power": WASH, "lights": [A]}),
    "hall_lfaw": (HALL_LFAW, {"sensor": M1, "lights": [C]}),
}


def use_sim_blocks() -> None:
    """`cycle_states` (turning its lights off as "finished" ends) and `light_for_a_while` in use."""
    files = {bid: parse_block(text, bid, {})[0] for bid, text in (
        ("cycle_states", CYCLE_STATES_OFF_AFTER), ("light_for_a_while", LIGHT_FOR_A_WHILE))}
    use_blocks(files)


def house_of_every_recipe() -> dict[str, Automation]:
    """One switched-on automation per Library recipe, and the two that use blocks; every light
    has at least two holders."""
    ensure_library()
    use_sim_blocks()
    out = {}
    for aid, (rid, form) in FORMS.items():
        a = new_from_recipe(rid, None, form, aid.replace("_", " ").capitalize())
        out[aid] = replace(a, id=aid, enabled=True)
    for aid, (text, form) in BLOCK_FORMS.items():
        name = aid.replace("_", " ").capitalize()
        r, problems = parse(text, aid)
        assert r is not None, problems
        out[aid] = Automation(id=aid, name=name, enabled=True, rows=build_rows(r, form, HouseSettings(), name=name))
    return out


# --- the events ------------------------------------------------------------------------------

@dataclass(frozen=True)
class SimEvent:
    kind: str                      # state, hand, press, wait, pause (on or off), restart, day
    entity: str | None = None
    value: Any = None
    seconds: float = 0.0
    data: dict = field(default_factory=dict)

    def __str__(self) -> str:
        if self.kind in ("wait", "restart", "day"):
            return f"{self.kind} {self.seconds:g} s"
        if self.kind == "pause":
            return "pause all on/off"
        if self.kind == "press":
            return f"press {self.data.get('button')} {self.value}"
        return f"{self.kind} {self.entity} → {self.value}"


def _number(rng: random.Random, entity: str) -> str:
    if rng.random() < 0.06:
        return "unavailable"
    if "distance" in entity:
        return f"{rng.uniform(0.2, 4.0):.2f}"
    if "humidity" in entity:
        return f"{rng.choice((45, 50, 55, 62, 70, 80, 90)) + rng.randint(-2, 2)}"
    if "voltage" in entity:
        return f"{rng.choice((150, 200, 215, 230, 240, 265))}"
    if "power" in entity:
        return f"{rng.choice((0, 0.5, 3, 8, 40, 400, 1800))}"
    if "tariff" in entity:
        return rng.choice(("night", "day"))
    return f"{rng.randint(0, 100)}"


def _entities(automations) -> tuple[list[str], list[str], list[str], list[dict]]:
    """(binary sensors, numeric sensors, things switched by hand, buttons) the automations use."""
    watched: set[str] = set()
    buttons: list[dict] = []
    for a in automations.values():
        rows = rows_of(a, HouseSettings())
        watched |= engine.watched(a, rows)
        for r in rows:
            for t in r.triggers if r.kind == "when" else ():
                if t.kind == "button":
                    buttons.append({"device_id": t.device_id, "topic": t.topic, "button": t.button})
            for act in [r.action] if r.action is not None else []:
                watched |= set(act.targets)
            for branch in r.branches.values() if r.branches else ():
                for b in branch:
                    if b.action is not None:
                        watched |= set(b.action.targets)
    binary = sorted(e for e in watched if e.startswith("binary_sensor."))
    numbers = sorted(e for e in watched if e.startswith("sensor."))
    hand = sorted(e for e in watched if e.split(".", 1)[0] in ("light", "switch", "fan"))
    return binary, numbers, hand, buttons


def events(rng: random.Random, automations, n: int) -> list[SimEvent]:
    """`n` random inputs for these automations, then a day's wait."""
    binary, numbers, hand, buttons = _entities(automations)
    out: list[SimEvent] = []
    for _ in range(n):
        x = rng.random()
        if x < 0.28 and binary:
            v = rng.choices(("on", "off", "unavailable", "unknown"), (45, 45, 8, 2))[0]
            out.append(SimEvent("state", rng.choice(binary), v))
        elif x < 0.45 and numbers:
            e = rng.choice(numbers)
            out.append(SimEvent("state", e, _number(rng, e)))
        elif x < 0.57 and hand:
            out.append(SimEvent("hand", rng.choice(hand), rng.choice(("on", "off"))))
        elif x < 0.64 and buttons:
            out.append(SimEvent("press", value=rng.choice(("single", "double", "long")),
                                data=dict(rng.choice(buttons))))
        elif x < 0.945:
            y = rng.random()
            s = rng.uniform(1, 120) if y < 0.6 else rng.uniform(120, 1800) if y < 0.9 else rng.uniform(1800, 7200)
            out.append(SimEvent("wait", seconds=round(s, 3)))
        elif x < 0.965:
            out.append(SimEvent("pause"))
        else:
            out.append(SimEvent("restart", seconds=round(rng.uniform(5, 3 * 3600), 3)))
    out.append(SimEvent("day", seconds=86400))
    return out


# --- the simulation --------------------------------------------------------------------------

def _period(now: datetime) -> str:
    h = now.hour
    return "day" if 7 <= h < 17 else "evening" if 17 <= h < 22 else "night"


_EFFECT = {"light_on": "on", "turn_on": "on", "light_off": "off", "turn_off": "off"}


@dataclass
class Sim:
    automations: dict[str, Automation]
    seed: int = 0
    house: HouseSettings = field(default_factory=HouseSettings)
    now: datetime = T0

    def __post_init__(self) -> None:
        self.paused = False
        self.overdue_off = self.seed % 2 == 0
        self.told: set[tuple[str, str]] = set()   # (automation, sensor) the Watchdog told about
        self.left: set[tuple[str, str]] = set()   # (automation, key) left as it was, in Activity
        self.rows = {aid: rows_of(a, self.house) for aid, a in self.automations.items()}
        self.watching = {aid: engine.watched(a, self.rows[aid]) for aid, a in self.automations.items()}
        self.world: dict[str, Reading] = {}
        self.runs: dict[str, RunState] = {aid: RunState.empty() for aid in self.automations}
        self.book = HoldBook()
        self.gone = GoneHold(GONE_AFTER)
        self.last: deque[str] = deque(maxlen=20)
        self.index = -1
        self.queue: deque[tuple[str, EngineInput, bool]] = deque()
        binary, numbers, hand, _ = _entities(self.automations)
        for e in binary + hand:
            self.world[e] = Reading("off", changed=self.now)
        for e in numbers:
            self.world[e] = Reading(_number(random.Random(e), e).replace("unavailable", "1"), changed=self.now)
        self._started(HA_OFF)

    # -- Pause all --

    def hears(self, aid: str) -> bool:
        """`Coordinator.hears`: all, unless paused — then a Wall switch automation, or one whose plug
        a power-cycle has off."""
        if not self.paused:
            return True
        if any(t.kind == "button" for r in self.rows[aid] if r.kind == "when" for t in r.triggers):
            return True
        return any(isinstance(mem, dict) and mem.get("in_progress") for mem in self.runs[aid].memory.values())

    def pause(self) -> None:
        if not self.paused:
            self.paused = True
            return
        paused = {aid for aid in self.automations if not self.hears(aid)}
        self.paused = False
        self._catch_up_and_start(PAUSED, paused, ha_start=False)

    # -- the invariants --

    def fail(self, what: str) -> None:
        raise AssertionError(f"seed {self.seed}, event {self.index}: {what}\nlast events:\n  "
                             + "\n  ".join(self.last))

    def check(self) -> None:
        for light in self.book.to_dict():
            if (r := self.world.get(light)) is None or r.state != "on":
                self.fail(f"{light} is {r.state if r else 'unknown'} while {self.book.holders(light)} hold it")
        for aid, run in self.runs.items():
            due = engine.next_due(run)
            if due is not None and due < self.now and self.hears(aid):  # paused: due when it ends
                self.fail(f"{aid}: {sorted(run.timers)} {sorted(run.pending)} due {due}, now {self.now}")
        for aid, rows in self.rows.items():
            for r in rows:
                if r.kind != "block" or r.block != "watchdog":
                    continue
                mem = self.runs[aid].memory.get(r.id) or {}
                self.told = {(x, e) for x, e in self.told if x != aid or e in mem}
                for e in mem:
                    key = f"{r.id}:{e}"
                    if key not in self.runs[aid].timers and (aid, e) not in self.told and (aid, key) not in self.left:
                        self.fail(f"{aid}: {e} is out, but nothing is timed, told or left for it")
        if (due := self.gone.next_due()) is not None and due < self.now:
            self.fail(f"a gone sensor's hold ended at {due} and was never delivered (now {self.now})")
        self._machines_declared()

    def _machines_declared(self) -> None:
        """Invariant 5: each machine in a declared state, each of its timers `after` or `for.<state>.<n>`."""
        for aid, rows in self.rows.items():
            for r in rows:
                block = blocks.REGISTRY.get(r.block or "") if r.kind == "block" else None
                if not isinstance(block, MachineBlock):
                    continue
                mem = self.runs[aid].memory.get(r.id)
                state = mem.get("state") if isinstance(mem, dict) else None
                if mem is not None and state not in block.file.states:
                    self.fail(f"{aid}: {r.id} is in “{state}”, which its file doesn't declare")
                for key in self.runs[aid].timers:
                    row_id, _, name = key.rpartition(":")
                    if row_id != r.id:
                        continue
                    sname, _, n = name.removeprefix("for.").rpartition(".")
                    if name != "after" and not (name.startswith("for.") and sname == state and n.isdigit()):
                        self.fail(f"{aid}: timer {key} while in “{state}”")

    # -- one event --

    def step(self, ev: SimEvent) -> None:
        self.index += 1
        self.last.append(f"#{self.index} {ev}")
        try:
            if ev.kind == "state":
                self._set(ev.entity, ev.value, hand=False)
            elif ev.kind == "hand":
                self._set(ev.entity, ev.value, hand=True)
            elif ev.kind == "press":
                data = {**ev.data, "click": ev.value, "payload": ""}
                for aid in self.automations:
                    self.queue.append((aid, EngineInput("button", data=data), True))
            elif ev.kind in ("wait", "day"):
                self.advance(self.now + timedelta(seconds=ev.seconds))
            elif ev.kind == "restart":
                self.restart(timedelta(seconds=ev.seconds))
            elif ev.kind == "pause":
                self.pause()
            self._pump()
            self.advance(self.now)  # `_arm_timer`: a timer armed in the past fires at once
        except AssertionError:
            raise
        except Exception as err:  # an automation that breaks is a bug the coordinator would only log
            self.fail(f"{type(err).__name__}: {err}")

    def _set(self, eid: str, value: str, *, hand: bool) -> None:
        old = self.world.get(eid)
        attrs = dict(old.attrs) if old else {}
        self._change(eid, Reading(value, attrs, changed=self.now, reported=self.now), hand)

    def _change(self, eid: str, new: Reading, hand: bool) -> None:
        """`Coordinator._changed`: same state is no change; a gone sensor is held first."""
        old = self.world.get(eid)
        self.world[eid] = new
        if old is not None and old.state == new.state:
            return
        if eid.split(".", 1)[0] in GONE_DOMAINS:
            deliver, _ = self.gone.seen(eid, new, self.now, old=old)
            if not deliver:
                return
            old = self.gone.old(eid) or old
        self._deliver(eid, old, new, hand)

    def _deliver(self, eid: str, old: Reading | None, new: Reading, hand: bool) -> None:
        owners: tuple[str, ...] = ()
        if hand and new.state == "off":
            owners = self.book.drop_all(eid)
        for aid in owners:
            self.queue.append((aid, EngineInput("state", entity=eid, old=old, new=new, by_hand=True), False))
        for aid, ids in self.watching.items():
            if aid not in owners and eid in ids and self.hears(aid):
                self.queue.append((aid, EngineInput("state", entity=eid, old=old, new=new, by_hand=hand), False))

    def _pump(self) -> None:
        n = 0
        while self.queue:
            n += 1
            if n > RUNAWAY:
                self.fail(f"more than {RUNAWAY} runs from one event: a loop")
            self._run(*self.queue.popleft())

    def _ctx(self) -> Ctx:
        states = {**self.world, **self.gone.overlay()}
        return Ctx(now=self.now, period=_period(self.now), states=states, house=self.house, names={})

    def _run(self, aid: str, inp: EngineInput, pressed: bool) -> None:
        if not self.hears(aid):
            return  # `async_run`: nothing reaches a paused automation
        a = self.automations[aid]
        eff = engine.handle(a, self.rows[aid], self.runs[aid], inp, self._ctx())
        self.runs[aid] = eff.run
        self._told(aid, eff.commands)
        for cmd in eff.commands:
            self._execute(aid, cmd, pressed or inp.kind == "button")

    def _told(self, aid: str, commands) -> None:
        for cmd in commands:
            if cmd.action.kind == "notify" and cmd.why.endswith(" silent"):
                self.told.add((aid, cmd.why.removesuffix(" silent")))

    def _execute(self, aid: str, cmd, pressed: bool) -> None:
        """`Coordinator._execute`: each target through `holds.apply`, then to the world."""
        act = cmd.action
        if act.kind == "gentle":
            return
        for t in act.targets:
            one = replace(cmd, action=replace(act, targets=(t,)))
            was_on = self._is_on(t)
            if holds.apply(self.book, aid, one, pressed, now=self.now, is_on=self._is_on) == "skip":
                continue
            goes_off = act.kind in holds.OFF or (act.kind == "toggle" and was_on)
            if goes_off and self.book.holders(t):
                self.fail(f"{aid} turned {t} off while {self.book.holders(t)} hold it")
            state = _EFFECT.get(act.kind)
            if act.kind == "toggle":
                state = "off" if was_on else "on"
            elif act.kind == "select":
                state = str(act.params.get("option"))
            if state is None or "." not in t:
                continue  # a notification, a service call: nothing the house reads back
            old = self.world.get(t)
            self._change(t, Reading(state, dict(old.attrs) if old else {}, changed=self.now), pressed)

    def _is_on(self, eid: str) -> bool:
        return (r := self.world.get(eid)) is not None and r.state == "on"

    # -- time --

    def _next(self) -> datetime | None:
        times = [d for aid, run in self.runs.items() if self.hears(aid) and (d := engine.next_due(run)) is not None]
        if (g := self.gone.next_due()) is not None:
            times.append(g)
        for aid, rows in self.rows.items():
            if (t := engine.next_time(rows, self.now, timezone.utc)) is not None:
                times.append(t)
        return min(times, default=None)

    def advance(self, to: datetime) -> None:
        """The clock moves to `to`: gone holds end, timers and time-of-day triggers fire, in time order."""
        for _ in range(100000):
            at = self._next()
            if at is None or at > to:
                break
            self.now = max(at, self.now)
            for eid in self.gone.due(self.now):
                if (new := self.gone.reading(eid)) is not None:
                    self._deliver(eid, self.gone.old(eid), new, False)
            self._pump()
            for aid in self.automations:
                if not self.hears(aid):
                    continue  # `_fire_due`: due when Pause all ends
                for key in _due_keys(self.runs[aid], self.now):
                    self.queue.append((aid, EngineInput("timer", key=key), False))
            for aid, rows in self.rows.items():
                if engine.next_time(rows, self.now - timedelta(seconds=1), timezone.utc) == self.now:
                    self.queue.append((aid, EngineInput("time", data={"at": self.now}), False))
            self._pump()
        else:
            self.fail("time never got past the timers")
        self.now = max(self.now, to)

    # -- a restart --

    def restart(self, off_for: timedelta) -> None:
        """Home Assistant stops, is off for `off_for` (sensors change meanwhile, unheard) and starts."""
        saved = json.loads(json.dumps({
            "runs": {aid: run.to_dict() for aid, run in self.runs.items()},
            "holds": self.book.to_dict(), "gone": self.gone.to_dict(),
        }))
        runs = {aid: RunState.from_dict(d) for aid, d in saved["runs"].items()}
        for aid, run in runs.items():
            if run != self.runs[aid]:
                self.fail(f"{aid}'s run state reads back as {run}, saved {self.runs[aid]}")
        book = HoldBook.from_dict(saved["holds"])
        if {k: set(v) for k, v in book.to_dict().items()} != {k: set(v) for k, v in self.book.to_dict().items()}:
            self.fail(f"the holds read back as {book.to_dict()}, saved {self.book.to_dict()}")
        gone = GoneHold.from_dict(saved["gone"], GONE_AFTER)
        if gone.overlay() != self.gone.overlay() or gone.next_due() != self.gone.next_due():
            self.fail(f"the gone sensors read back as {gone.to_dict()}, saved {self.gone.to_dict()}")
        self.runs, self.book, self.gone = runs, book, gone
        self.now += off_for
        rng = random.Random(f"{self.seed}:{self.index}")
        for eid in sorted(self.world):
            if eid.split(".", 1)[0] in GONE_DOMAINS and rng.random() < 0.3:
                v = rng.choice(("on", "off")) if eid.startswith("binary_sensor.") else _number(rng, eid)
                # it changed some time while Home Assistant was off, not as it started
                self.world[eid] = Reading(v, changed=self.now - off_for * rng.random())
        self._started(HA_OFF)

    def _started(self, late: str) -> None:
        """`Coordinator.async_start`: gone sensors that are back, catch-up, `start`, `ha_start`."""
        for eid in list(self.gone.overlay()):
            r = self.world.get(eid)
            if r is not None and r.state not in GONE:
                self.gone.seen(eid, r, self.now)
        self._catch_up_and_start(late, None, ha_start=True)
        # `_arm_gone`: a hold that ended while Home Assistant was off ends now
        for eid in self.gone.due(self.now):
            if (new := self.gone.reading(eid)) is not None:
                self._deliver(eid, self.gone.old(eid), new, False)
        self._pump()

    def _catch_up_and_start(self, late: str, only: set[str] | None, *, ha_start: bool) -> None:
        """`Coordinator._catch_up`, `start`, `_left_again` (and `ha_start` after a restart)."""
        hearing = [aid for aid in self.automations if (only is None or aid in only) and self.hears(aid)]
        runs = {aid: self.runs[aid] for aid in hearing}
        fire, drop = catch_up.split(catch_up.overdue(runs, self.now), self.now, CATCH_UP)
        for _due, aid, key in fire:
            self.queue.append((aid, EngineInput("timer", key=key, late=True, data={"late": late}), False))
            self._pump()
        left: set[tuple[str, str]] = set()
        for _due, aid, key in drop:
            if self.overdue_off and self._overdue_off(aid, key, late):
                continue
            self._let_go(aid, key)
            self.left.add((aid, key))
            left.add((aid, key))
        for aid in hearing:
            self.queue.append((aid, EngineInput("start"), False))
        self._pump()
        again, fresh = catch_up.after_start({aid: self.runs[aid] for aid in hearing}, self.now, CATCH_UP, left)
        for _due, aid, key in again:
            self._let_go(aid, key)
        for _due, aid, key in fresh:
            self.queue.append((aid, EngineInput("timer", key=key, late=True, data={"late": late}), False))
            self._pump()
        if ha_start:
            for aid in self.automations:
                self.queue.append((aid, EngineInput("ha_start"), False))
            self._pump()

    def _overdue_off(self, aid: str, key: str, late: str) -> bool:
        """`Coordinator._overdue_off`: run now if all it does is turn things off."""
        run = self.runs[aid]
        if key not in run.timers and key not in run.pending:
            return True
        eff = engine.handle(self.automations[aid], self.rows[aid], run,
                            EngineInput("timer", key=key, late=True, data={"late": late}), self._ctx())
        if not catch_up.only_turns_off(run, eff.commands, eff.run, empty=catch_up.empty_counts(self.rows[aid], key)):
            return False
        self.runs[aid] = eff.run
        for cmd in eff.commands:
            for t in cmd.action.targets:
                if self._is_on(t):
                    self._execute(aid, replace(cmd, action=replace(cmd.action, targets=(t,))), False)
                elif aid in self.book.holders(t):
                    self.book.release(t, aid)
        self._pump()
        return True

    def _let_go(self, aid: str, key: str) -> None:
        self.runs[aid], lights = catch_up.drop(self.runs[aid], key)
        for light, owners in self.book.to_dict().items():
            if aid in owners and (lights is None or light in lights):
                self.book.release(light, aid)


def _due_keys(run: RunState, now: datetime) -> list[str]:
    due = [(t, k) for k, t in run.timers.items() if t <= now]
    due += [(p.due, k) for k, p in run.pending.items() if not p.kept and p.due <= now]
    return [k for _t, k in sorted(due)]
