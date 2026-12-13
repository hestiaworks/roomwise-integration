"""The manifest Home Assistant and HACS read."""

import json
from pathlib import Path

from custom_components.roomwise import const

ROOT = Path(__file__).parents[1]
COMPONENT = ROOT / "custom_components/roomwise"


def _manifest() -> dict:
    return json.loads((COMPONENT / "manifest.json").read_text())


def test_manifest():
    m = _manifest()
    assert (m["domain"], m["version"], m["config_flow"]) == ("roomwise", "0.3.0", True)
    assert m["iot_class"] == "local_push" and m["integration_type"] == "service"
    assert m["dependencies"] == ["frontend", "http"]
    # hassfest's known categories (homeassistant/components/homeassistant/strings.json, 2026.12); HACS warns without
    assert m["categories"] == ["lighting", "helpers"]
    assert m["after_dependencies"] == ["mqtt", "automation", "sun", "notify", "persistent_notification", "hassio",
                                       "input_boolean", "counter",  # helper states exist when old switches import
                                       "lovelace"]  # dashboards are searched for where a helper is used


def test_versions_agree():
    assert const.VERSION == _manifest()["version"] == "0.3.0"
    assert const.PAGE_MODULE_URL.endswith("?v=0.3.0")


def test_hacs_json():
    assert json.loads((ROOT / "hacs.json").read_text()) == {
        "name": "Roomwise",
        "render_readme": True,
        "homeassistant": "2025.6.0",
    }


def test_translations_match_strings():
    strings = json.loads((COMPONENT / "strings.json").read_text())
    assert json.loads((COMPONENT / "translations/en.json").read_text()) == strings
