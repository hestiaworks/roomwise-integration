"""Pure modules import nothing from Home Assistant."""

from pathlib import Path

from custom_components.roomwise import const

COMPONENT = Path(__file__).parents[1] / "custom_components/roomwise"


def test_pure_list_is_not_empty():
    assert len(const.PURE_MODULES) >= 40


def test_pure_modules_import_no_home_assistant():
    present = [n for n in const.PURE_MODULES if (COMPONENT / f"{n.replace('.', '/')}.py").exists()]
    for name in present:  # modules appear task by task; Task 39 asserts every one exists
        src = (COMPONENT / f"{name.replace('.', '/')}.py").read_text()
        assert "homeassistant" not in src, name
