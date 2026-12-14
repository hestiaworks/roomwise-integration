"""Constants shared across Roomwise."""

DOMAIN = "roomwise"
# The entry's one choice, made when Roomwise is added: copy the old automations (switched off).
IMPORT_OLD = "import_old"
# The device classes of a sensor that can "see someone" (the Presence picker and a trigger's distance limit).
PRESENCE_CLASSES = ("motion", "occupancy", "presence")
VERSION = "0.3.3"

PAGE_COMPONENT = "roomwise-page"
PAGE_URL_PATH = "roomwise"
PAGE_MODULE_URL = f"/{DOMAIN}/frontend/roomwise-page.js?v={VERSION}"

# Modules that must stay free of any `homeassistant` import. Each appears in
# its own task; tests/test_purity.py checks the ones that exist.
PURE_MODULES: tuple[str, ...] = (
    "periods", "house", "model", "engine", "timed", "holds", "origin", "activity",
    "sentence", "trips", "problems", "importer", "view",
    "blocks.base", "blocks.presence", "blocks.pause", "blocks.gates", "blocks.direction",
    "blocks.humidity", "blocks.countdown", "blocks.fan", "blocks.button", "blocks.steps",
    "blocks.appliance", "blocks.cycle", "blocks.recovery", "blocks.watchdog", "blocks.basic",
    "gentle.curve", "gentle.planner", "gentle.room_moves", "gentle.options", "gentle.block",
    "recipes.fileformat", "recipes.kinds", "recipes.filters", "recipes.kinds_buttons", "recipes.compile",
    "recipes.words", "recipes.apply", "recipes.edit", "helper_specs", "copies_0_2", "tariff_zones", "gone", "catch_up",
    "recipes.blockfile", "recipes.expand", "blocks.machine",
)
