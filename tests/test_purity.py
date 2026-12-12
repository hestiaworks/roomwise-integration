"""Pure modules import nothing from Home Assistant.

Checked on the syntax tree, not the text: an `import`/`from ... import` of a module starting
with `homeassistant`, and an `__import__(...)`/`importlib.import_module(...)` whose first
argument names one. The word itself may appear in strings and comments.
"""

import ast
from pathlib import Path

from custom_components.roomwise import const

COMPONENT = Path(__file__).parents[1] / "custom_components/roomwise"
HA = "homeassistant"


def _is_ha(name: str | None) -> bool:
    return bool(name) and (name == HA or name.startswith(HA + "."))


def ha_imports(src: str) -> list[str]:
    """Every Home Assistant module the source imports, in order."""
    found: list[str] = []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if _is_ha(a.name)]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and _is_ha(node.module):
            found.append(node.module)
        elif isinstance(node, ast.Call) and node.args:
            f = node.func
            called = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            arg = node.args[0]
            if called in ("__import__", "import_module") and isinstance(arg, ast.Constant) \
                    and isinstance(arg.value, str) and _is_ha(arg.value):
                found.append(arg.value)
    return found


def test_pure_list_is_not_empty():
    # 0.2: the ten Python recipe modules became Library files (38 modules left)
    assert len(const.PURE_MODULES) >= 35


def test_the_check_finds_every_kind_of_import():
    assert ha_imports("import homeassistant.core") == ["homeassistant.core"]
    assert ha_imports("from homeassistant.const import X") == ["homeassistant.const"]
    assert ha_imports("import importlib\nimportlib.import_module('homeassistant.util')") == ["homeassistant.util"]
    assert ha_imports("__import__('homeassistant')") == ["homeassistant"]
    assert ha_imports("x = 'homeassistant'  # homeassistant\nimport homeassistantish") == []
    assert ha_imports("from .homeassistant import y") == []


def test_pure_modules_import_no_home_assistant():
    present = [n for n in const.PURE_MODULES if (COMPONENT / f"{n.replace('.', '/')}.py").exists()]
    for name in present:  # test_every_pure_module_exists checks none is missing
        src = (COMPONENT / f"{name.replace('.', '/')}.py").read_text()
        assert ha_imports(src) == [], name


def test_every_pure_module_exists():
    missing = [n for n in const.PURE_MODULES if not (COMPONENT / f"{n.replace('.', '/')}.py").exists()]
    assert missing == []
