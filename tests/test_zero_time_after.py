from datetime import timedelta

from custom_components.roomwise.blocks.base import Input
from .blocktest import T0
from .test_fix_wave_blocks import TICK, _ctx


def test_m2_ping_pong_stops_with_a_real_clock():
    """As in Home Assistant: each run gets its own utcnow(), a few ms after the timer's due time."""
    memory = {"state": "a", "since": T0.isoformat(), "vars": {}, "held": {}}
    now = T0
    runaway = ""
    states = []
    for _ in range(30):
        now += timedelta(milliseconds=3)
        res = TICK.step({}, memory, Input("timer", timer="after"), _ctx(now))
        memory, runaway = res.memory, res.runaway
        states.append(memory["state"])
        if runaway:
            assert res.timers == ()  # the loop ends: nothing re-armed
            break
        assert [t.at <= now for t in res.timers] == [True]  # re-armed at once
    print("\n", len(states), "changes, runaway:", repr(runaway), "burst:", memory.get("burst"))
    assert runaway
