"""The Library: the ten recipes are YAML files, every one clean; no Python recipe is left."""

from __future__ import annotations

from pathlib import Path

from custom_components.roomwise.recipes import LIBRARY, LIBRARY_DIR as LIB_DIR
from custom_components.roomwise.recipes.fileformat import parse

COMPONENT = Path(__file__).parent.parent / "custom_components" / "roomwise"


def test_library_is_the_ten_and_clean():
    assert sorted(LIBRARY) == ["appliance", "fan", "gentle_curtains", "ha_start", "motion_light",
                               "recovery", "staircase", "tariff", "wall_switch", "watchdog"]
    for rid in LIBRARY:
        assert parse((LIB_DIR / f"{rid}.yaml").read_text(), rid)[1] == [], rid


def test_no_python_recipe_modules_left():
    assert sorted(p.name for p in (COMPONENT / "recipes").glob("*.py")) == [
        "__init__.py", "apply.py", "blockfile.py", "compile.py", "edit.py", "expand.py", "fileformat.py", "filters.py",
        "kinds.py", "kinds_buttons.py", "words.py"]
