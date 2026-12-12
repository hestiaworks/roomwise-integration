"""Copies from 0.2: the words 0.2's Library said with recipe-only filters, and their upgrade. Pure module.

0.2's "Add to My recipes" copied a Library file whole, its `words:` included. Five of them named
word filters 0.3 no longer has (their words are in the files now, `GENERAL_FILTERS`), so such a copy
would not read. `WORDS_0_2` keeps those five `words:` sections as 0.2 shipped them — data, never
filters. `upgrade_words` gives a copy whose `words:` are exactly these (whitespace aside) the
Library's 0.3 `words:` block, every other line and comment as it was; anything else (an edited
copy, a 0.3 file) is left as it is, so it runs at most once per file. `RecipeBook` runs it at the
start, on the files and on the store's last good texts, before they are read.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import yaml

from .recipes.fileformat import RecipeFile, _split_comment, dump, keep_comments, parse

WORDS_0_2: dict[str, dict[str, str]] = {
    "fan": {
        "does": "{humidity|fan_start} {fan|chip:fn} {humidity|fan_off} · at most {max_s|minutes|chip:num}",
        "line": "{humidity|fan_line}",
        "tile": "By hand, or when {humidity|ph:humidity} rises {auto_rise_by} within {auto_within_s|minutes|chip:num} → "
                "{fan|ph:fan} on · off at {margin|plus|chip:num} above before, or {after_s|minutes|chip:num} after "
                "{light|ph:the light} goes off",
    },
    "wall_switch": {
        "does": "Each button of {devices|switch_name|chip:sn} {buttons|switch_does}",
        "line": "{buttons|switch_line}",
        "tile": "Each button of {devices|ph:a switch} → toggle, on, off or brightness steps for {buttons|ph:lights}",
    },
    "gentle_curtains": {
        "does": "{covers|curtains|chip:lt} open over {open_min} in short moves, {open_curve|curve_how} · close over "
                "{close_min} {close_curve|curve_how}",
        "line": "Opens over *{open_min}*, {open_curve|curve} · closes over *{close_min}*{close_curve|curve_unless_even}",
        "tile": "{covers|ph:curtains} open over {open_min} in short moves, {open_curve|curve_how} · close over {close_min}",
    },
    "appliance": {
        "does": "{cycle_sensor|appliance|chip:sn} {notify_start|appliance_when} → tell {notify_targets|chip:lt} "
                "{notify_finish|either:time, energy and cost/the time}",
        "line": "{appliance_name|or:The appliance} {notify_start|appliance_when} → tell "
                "{notify_targets|names|or:someone} {notify_finish|either:time, energy and cost/the time}",
        "tile": "{cycle_sensor|ph:An appliance} finishes → tell {notify_targets|ph:someone} time, energy and cost",
    },
    "ha_start": {
        "does": "Home Assistant starts → wait {wait_min} → {action|action_words|chip:lt}",
        "line": "Home Assistant starts → wait *{wait_min}* → {action|action_words|or:nothing yet}",
        "tile": "Home Assistant starts → wait {wait_min} → {action|ph:do something}",
    },
}


def _norm(v: Any) -> Any:
    """Words compared as said: each run of spaces (and line breaks) one space, ends trimmed."""
    if isinstance(v, str):
        return " ".join(v.split())
    if isinstance(v, Mapping):
        return {str(k): _norm(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_norm(x) for x in v]
    return v


_WORDS_KEY = re.compile(r"^words:[ \t]*(#.*)?$")


def _words_block(lines: list[str]) -> tuple[int, int] | None:
    """Where a file's block-style `words:` is: (its key's line, the line after its last indented
    line); None when it has none, or writes it in flow style (`words: {…}`)."""
    start = next((i for i, line in enumerate(lines) if _WORDS_KEY.match(line)), None)
    if start is None:
        return None
    end = start + 1
    for i in range(start + 1, len(lines)):
        if lines[i][:1] in (" ", "\t"):
            end = i + 1
        elif lines[i].strip():
            break
    return start, end


def _with_words(text: str, lib_text: str) -> str | None:
    """`text` with its `words:` block in place of the Library's: every other line as it was; the
    person's comments inside the old block kept, as whole lines under `words:`."""
    lines, lib_lines = text.splitlines(), lib_text.splitlines()
    at, lib_at = _words_block(lines), _words_block(lib_lines)
    if at is None or lib_at is None:
        return None
    (start, end), (ls, le) = at, lib_at
    notes = []
    for line in lines[start:end]:
        body, note = _split_comment(line)
        if note and body.strip():
            notes.append(f"  {note}")
        elif line.strip().startswith("#"):
            notes.append(line)
    if (head_note := _split_comment(lines[start])[1]) and f"  {head_note}" in notes:
        notes.remove(f"  {head_note}")  # `words:  # note` keeps its note on its line
    head = lines[start] if _split_comment(lines[start])[1] else lib_lines[ls]
    out = [*lines[:start], head, *notes, *lib_lines[ls + 1:le], *lines[end:]]
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def upgrade_words(text: str, file_id: str, library: Mapping[str, RecipeFile]) -> str | None:
    """A My copy's text with the Library's 0.3 words in place of its 0.2 ones, every other line and
    comment as it was; `None` when there is nothing to do: its `from:` isn't one of the five, its
    words aren't exactly 0.2's, or the rest of it doesn't read."""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    if not isinstance(data, Mapping):
        return None
    from_ = data.get("from")
    lib_id = from_.get("recipe") if isinstance(from_, Mapping) else None
    if lib_id not in WORDS_0_2 or lib_id not in library:
        return None
    if _norm(data.get("words")) != _norm(WORDS_0_2[lib_id]):
        return None
    bare, _problems = parse(text, file_id, words=False)
    if bare is None:
        return None
    lib = library[lib_id]
    new = _with_words(text, lib.text) if lib.text else None
    if new is None:  # `words:` in flow style: the file written again, its comments kept
        new = keep_comments(text, dump(replace(bare, words=dict(lib.words))))
    r = parse(new, file_id)[0]
    return new if r is not None and dict(r.words) == dict(lib.words) else None
