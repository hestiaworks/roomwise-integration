"""The page is cut into ordered parts, joined once at setup and served from /roomwise/page.js."""

import re
import shutil
import subprocess

import pytest
from homeassistant.components.http.static import CACHE_HEADER

from custom_components.roomwise import const
from custom_components.roomwise.page import PARTS_DIR, page_parts, page_source

MAX_PART_BYTES = 48_000


def test_part_names():
    names = sorted(p.name for p in PARTS_DIR.iterdir())
    assert all(re.fullmatch(r"\d\d-[a-z0-9-]+\.js", n) for n in names), names
    assert len(names) >= 15
    assert [p.name for p in page_parts()] == names


def test_part_size():
    for p in page_parts():
        assert p.stat().st_size <= MAX_PART_BYTES, f"{p.name} is over {MAX_PART_BYTES} bytes: split it at a section marker, see CLAUDE.md"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_join_is_valid_js(tmp_path):
    f = tmp_path / "page.mjs"
    f.write_text(page_source(), encoding="utf-8")
    res = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr[:500]


async def test_view_serves_the_join(hass, rw, hass_client_no_auth):
    client = await hass_client_no_auth()
    res = await client.get(const.PAGE_MODULE_URL)
    assert res.status == 200
    assert res.content_type == "application/javascript"
    assert res.headers["Cache-Control"] == CACHE_HEADER
    assert await res.text() == page_source()


def test_old_file_is_gone():
    assert not (PARTS_DIR.parent / "roomwise-page.js").exists()
