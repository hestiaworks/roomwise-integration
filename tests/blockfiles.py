"""Block files the block tests share: a steps block and a state machine, as the Library's will read
(Task 11 ships its own copies), and `Edit`, one change to one of them with the line it is on.

`on` and `off` as step ids are written in quotes: YAML reads a bare `on` as yes.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
from typing import Any

LIGHT_FOR_A_WHILE = """\
block: light_for_a_while
name: Lights for a while
kind: steps
version: 1
inputs:
  lights: {type: lights, label: Lights}
  for_s:  {type: seconds, default: 60, label: Off after}
outputs: [done]
steps:
  - {id: "on", then: {light_on: $lights}, holds: true}
  - {id: "off", then: {light_off: $lights, after: $for_s}, holds: true}
  - {id: done, give: done}
words:
  does: "{lights} on, off after {for_s|minutes}"
"""

CYCLE_STATES = """\
block: cycle_states
name: Appliance cycle (states)
kind: states
version: 1
inputs:
  power:        {type: sensor, label: Power}
  start_w:      {type: watts, default: 10, label: Running above}
  start_min:    {type: minutes, default: 2, label: for}
  idle_w:       {type: watts, default: 5, label: Finished below}
  finish_min:   {type: minutes, default: 3, label: for}
  finished_min: {type: minutes, default: 60, label: Shows “finished” for}
  lockout_min:  {type: minutes, default: 5, label: Ignore a restart within}
outputs: [started, finished]
remember: {started_at: null, finished_at: null}
start: idle
states:
  idle:
    on:
      - when: {sensor: $power, above: $start_w}
        for: $start_min
        if: {memory: finished_at, older_than: $lockout_min}
        go: running
        set: {started_at: now}
        give: started
        say: "Started: {power} above {start_w} for {start_min}"
  running:
    on:
      - {when: {sensor: $power, below: $idle_w}, for: $finish_min, go: finished, set: {finished_at: now}, give: finished}
  finished:
    after: {in: $finished_min, go: idle}
makes:
  state: {value: state, domain: sensor, name: "{automation_name} cycle", options: [idle, running, finished]}
"""

# The cycle with a light to turn off as "finished" ends (the random sequences, catch-up's overdue off).
CYCLE_STATES_OFF_AFTER = CYCLE_STATES.replace(
    "after: {in: $finished_min, go: idle}", "after: {in: $finished_min, go: idle, do: [{light_off: $lights}]}").replace(
    "  lockout_min:", "  lights:       {type: lights, default: [], label: Lights}\n  lockout_min:")


@dataclass(frozen=True)
class Edit:
    """`parse_block(*edit)`: the edited text, its file id and the other blocks; `line`: where the
    change is (the first line holding `at`)."""

    text: str
    file_id: str
    at: str
    known: Mapping[str, Any] | None = None

    def __iter__(self):
        return iter((self.text, self.file_id, self.known))

    @property
    def line(self) -> int:
        return next(i for i, ln in enumerate(self.text.split("\n"), 1) if self.at in ln)


def edit(base: str, old: str, new: str, at: str, file_id: str | None = None, known=None) -> Edit:
    assert old in base, old
    fid = file_id or base.split("\n", 1)[0].removeprefix("block: ")
    return Edit(base.replace(old, new, 1), fid, at, known)
