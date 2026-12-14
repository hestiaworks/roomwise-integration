"""The page's shared kits are byte-identical copies of the Underfloor heating page's.

Each kit is cut out between its marker comments (tools/check_kits.py) and its sha256 compared with
the one recorded when it was copied. CI cannot see the sibling repository;
`python3 tools/check_kits.py` compares against it live.
"""

import importlib.util
from pathlib import Path

import pytest

from custom_components.roomwise.page import page_source

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_kits", ROOT / "tools/check_kits.py")
check_kits = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_kits)

# Recorded from underfloor-heating-integration on 2026-12-11 (the same as Backup power's, from UFH 0.5.5).
UFH_KITS = {
    "settings": "98be609d734c48d6f7fbbf2c49986b4abeaf9636e16b46500241fb35f282e634",
    "settings-methods": "027391bd1f6f61e6e783aee2d9eb7430e295c77fd24336464627a753099df756",
    "phone-patterns": "643bebed43849e392c1bc23bc26da35b7d8009f34ee3627a21201c10404d6c3f",
    "phone-header": "69f3ec9c1daade3840e0093728deb841cfb3b464a346f8caee804e7f6222272c",
    "bar-icons": "6ea0d29de4a61e850a3e4c24b44f1a97ae8de8189f709ad975efedb278e8d047",
}


@pytest.fixture(scope="module")
def page() -> str:
    return page_source()


@pytest.mark.parametrize("name", list(UFH_KITS))
def test_kits_byte_identical_to_ufh(page, name):
    assert set(UFH_KITS) == set(check_kits.KITS)
    assert check_kits.digest(check_kits.block(page, name)) == UFH_KITS[name], (
        f"the {name} kit differs from Underfloor heating's; copy it again whole (tools/check_kits.py)")


def test_kits_are_wired_in(page):
    # the save bar's room at the bottom of a phone screen is a class toggled from script
    assert "save-room" in page and "this._saveBar()" in page
    assert 'data-act="ha-menu"' in page and "BAR_ICONS.menu" in page and "BAR_ICONS.back" in page
