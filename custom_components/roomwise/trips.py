"""Trips: the staircase's calibration view. Pure module.

A trip is what `blocks.direction` records: `{at, dir: "up"|"down"|"near", s, m,
ignored, did}` (`at` aware, `s` seconds between the sensors, `m` the bottom
distance in metres). A walk-past is a reading at the bottom alone with a distance
(`near` with `m`); "missed" is a passage the given window or limit would not have
seen: slower than the window, or a trip up starting farther than the limit (the
limit only filters the bottom as the first sensor).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta, timezone, tzinfo
from math import floor

_DIR = {"up": "Up", "down": "Down", "near": "One end"}  # the canvas's dot stands for the arrow


def _num(v: float) -> str:
    return f"{v:g}"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def summary(trips: Iterable[Mapping], now: datetime, hours: float = 24) -> str:
    """"14 up, 17 down, 9 at one end only" over the last `hours` (ignored readings left out)."""
    start = now - timedelta(hours=hours)
    recent = [t for t in trips if start < t["at"] <= now and not t.get("ignored")]
    if not recent:
        return f"No trips in {_num(hours)} h"
    n = {d: sum(1 for t in recent if t["dir"] == d) for d in ("up", "down", "near")}
    return f"{n['up']} up, {n['down']} down, {n['near']} at one end only"


def what_if(trips: Iterable[Mapping], window_s: float, limit_m: float | None) -> dict:
    """With this window and bottom limit (None or 0 = off): trips missed, walk-pasts, of them ignored."""
    missed = walk_pasts = ignored = 0
    for t in trips:
        m = t.get("m")
        far = bool(limit_m) and m is not None and m > limit_m
        if t["dir"] in ("up", "down"):
            if (t.get("s") is not None and t["s"] > window_s) or (t["dir"] == "up" and far):
                missed += 1
        elif m is not None:
            walk_pasts += 1
            ignored += far
    return {"missed": missed, "walk_pasts": walk_pasts, "ignored": ignored}


def calibration_line(trips: Iterable[Mapping], window_s: float, limit_m: float | None) -> str:
    """What the window and limit do to these trips, and what half the window would miss."""
    trips = list(trips)
    now = what_if(trips, window_s, limit_m)
    where = f"With {_num(limit_m)} m at the bottom" if limit_m else "With no limit at the bottom"
    missed = "no trip missed" if not now["missed"] else f"{_plural(now['missed'], 'trip')} missed"
    walks = (f"{now['ignored']} of {now['walk_pasts']} walk-pasts ignored" if now["walk_pasts"]
             else "no walk-pasts")
    line = f"{where}: {missed}, {walks}."
    half = floor(window_s / 2 / 5) * 5
    if half > 0 and (n := what_if(trips, half, limit_m)["missed"]):
        line += f" At a {half} s window, {_plural(n, 'trip')} would be missed."
    return line


def dots(trips: Iterable[Mapping], window_s: float) -> list[dict]:
    """One dot per passage, placed by its seconds on a scale that ends at the window."""
    out = []
    for t in trips:
        if t["dir"] in ("up", "down") and t.get("s") is not None:
            pct = min(t["s"] / window_s, 1) * 100
            out.append({"cls": f"cd-dot {t['dir']}", "style": f"left:{pct:.1f}%"})
    return out


def rows(trips: Iterable[Mapping], tz: tzinfo = timezone.utc) -> list[dict]:
    """The trips table, newest first."""
    out = []
    for t in sorted(trips, key=lambda x: x["at"], reverse=True):
        out.append({
            "t": t["at"].astimezone(tz).strftime("%H:%M"),
            "dir": _DIR[t["dir"]],
            "dirCls": f"dir {t['dir']}",
            "s": f"{t['s']:.1f} s" if t.get("s") is not None else "—",
            "m": f"{_num(t['m'])} m" if t.get("m") is not None else "—",
            "did": t.get("did", ""),
        })
    return out
