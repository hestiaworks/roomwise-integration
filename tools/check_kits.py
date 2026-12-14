#!/usr/bin/env python3
"""Are the page's shared kits still byte-identical to Underfloor heating's?

The kits (the Settings kit and its methods, the phone patterns, the phone header and its icons) are
copied whole from the Underfloor heating page. Each one is cut out between its marker comments and
compared byte for byte.

    python3 tools/check_kits.py            # against ../underfloor-heating-integration
    python3 tools/check_kits.py --hashes   # print each kit's sha256, for tests/test_kits.py

CI cannot see the sibling repository, so tests/test_kits.py checks the hashes recorded when the
kits were copied; this tool checks against the live sibling.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "custom_components/roomwise/frontend/page"
UFH = ROOT.parent / "underfloor-heating-integration/custom_components/underfloor_heating/frontend/underfloor-heating-page.js"

def page_source() -> str:
    """The page's fragments joined with nothing in between (as custom_components.roomwise.page does)."""
    return "".join(p.read_bytes().decode("utf-8") for p in sorted(PARTS.glob("*.js"), key=lambda p: p.name))


# name -> (start marker, end marker, end included). The block runs from the start marker
# to the first end marker after it.
KITS: dict[str, tuple[str, str, bool]] = {
    "settings": ("// ---- Settings kit, shared by the Boiler and Underfloor heating pages", "// Make `target`'s children look like", False),
    "settings-methods": ("  // ---- settings kit: save bar, steppers, field errors, tab in the address", "  // ---- shared pieces", False),
    "phone-patterns": ("/* ===== phone patterns (shared by all modules) =====", "\n}\n", True),
    "phone-header": ("/* ===== phone header (\"Module header\" design, as on NSPanel Companion) =====", "\n}\n", True),
    "bar-icons": ("/** The phone header's icons:", "\n};\n", True),
}


def block(source: str, name: str) -> str:
    start, end, inclusive = KITS[name]
    a = source.index(start)
    b = source.index(end, a + len(start))
    return source[a:b + (len(end) if inclusive else 0)]


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    page = page_source()
    if "--hashes" in sys.argv:
        for name in KITS:
            print(f'    "{name}": "{digest(block(page, name))}",')
        return 0
    if not UFH.exists():
        print(f"Underfloor heating page not found at {UFH}")
        return 2
    ufh = UFH.read_text(encoding="utf-8")
    bad = 0
    for name in KITS:
        mine, theirs = block(page, name), block(ufh, name)
        same = mine == theirs
        bad += not same
        print(f"{'same     ' if same else 'DIFFERENT'} {name:17} {digest(mine)[:12]} {'' if same else digest(theirs)[:12] + ' in Underfloor heating'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
