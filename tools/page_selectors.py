#!/usr/bin/env python3
"""Every CSS selector the page defines, for tests/test_page_design.py::test_no_new_selectors.

The page's look lives in its CSS template strings (`FONT_FACES` and every `*STYLES`). Each rule's
selector list is split on `,` with its whitespace normalised; the bodies of `@container` and
`@media` count as rules, `@font-face` blocks are skipped.

    python3 tools/page_selectors.py            # print the selectors, sorted, one per line
    python3 tools/page_selectors.py --record   # write tests/golden/page_selectors_0_2_2.txt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "custom_components/roomwise/frontend/page"


def page_source() -> str:
    """The page's fragments joined with nothing in between (as custom_components.roomwise.page does)."""
    return "".join(p.read_bytes().decode("utf-8") for p in sorted(PARTS.glob("*.js"), key=lambda p: p.name))


RECORDED = ROOT / "tests/golden/page_selectors_0_2_2.txt"

_TEMPLATE = re.compile(r"^const (FONT_FACES|[A-Z_]*STYLES) = `(.*?)`;$", re.M | re.S)
_NESTING = ("@container", "@media", "@supports")


def _css(js: str) -> str:
    text = "\n".join(m.group(2) for m in _TEMPLATE.finditer(js))
    text = re.sub(r"\$\{[^}]*\}", "", text)
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def _skip_block(css: str, i: int) -> int:
    """From just after an opening `{`, the index just after its matching `}`."""
    depth = 1
    while i < len(css) and depth:
        depth += {"{": 1, "}": -1}.get(css[i], 0)
        i += 1
    return i


def _split(prelude: str) -> list[str]:
    """A selector list on its top-level commas (not those inside `:is(…)` and the like)."""
    parts, depth, attr, cur = [], 0, False, ""
    for c in prelude:
        attr = (attr or c == "[") and c != "]"  # `[style*="repeat(3"]`: its `(` is text
        if not attr:
            depth += {"(": 1, ")": -1}.get(c, 0)
        if c == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += c
    return [*parts, cur]


def selectors(js: str) -> set[str]:
    css, out, i, start = _css(js), set(), 0, 0
    while i < len(css):
        c = css[i]
        if c == "}":  # the end of an @container/@media body
            i += 1
            start = i
            continue
        if c != "{":
            i += 1
            continue
        prelude = " ".join(css[start:i].split())
        i += 1
        if prelude.startswith(_NESTING):
            start = i
            continue
        if not prelude.startswith("@"):
            out.update(s for s in (" ".join(p.split()) for p in _split(prelude)) if s)
        i = _skip_block(css, i)
        start = i
    return out


def main() -> int:
    found = sorted(selectors(page_source()))
    if "--record" in sys.argv:
        RECORDED.write_text("".join(f"{s}\n" for s in found))
        print(f"{len(found)} selectors -> {RECORDED.relative_to(ROOT)}")
    else:
        print("\n".join(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
