"""Write `tests/golden/recipes_0_1.json` (or `recipes_0_2.json`): what every recipe says and builds.

Run once per release, from the repository root, with the test environment's Python:

    python tools/golden_recipes.py                            # at 0.1 (`15e48a7`)
    python tools/golden_recipes.py --release 0_2 --random 30  # at 0.2.2 (v0.3's first commit)

0.2 (`tests/test_recipe_golden_0_2.py` reads it): per Library recipe file its name, version, fields
and tile, and per case — the 0.1 golden's forms, `{}`, every input at its default, and `--random`
seeded forms from `tests/formgen.py` — the rows (default house), line, sentence and the outcome
words of every block step that has words.

0.1:
Per recipe: its name, version, fields, tile, and for each form — `{}`, every field at its
default, and every module-level `FORM`/`*_FORM` in the test modules whose keys are all the
recipe's fields — the rows it builds (default house), its list line and its sentence, in the
words `tests/test_recipe_golden.py` reads them with (its `NAMES`).

Recipes are written in id order; inside a form the keys keep their own order (a wall switch's
buttons are numbered in it), so the file is not key-sorted.
"""

from __future__ import annotations

import copy
import importlib
import json
import pkgutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tests  # noqa: E402
from custom_components.roomwise.recipes import RECIPES, ensure_library  # noqa: E402
from tests.test_recipe_golden import GOLDEN_PATH, field_dict, outputs, parts, plain  # noqa: E402


def test_forms() -> list[tuple[str, str, dict]]:
    """(module, name, form) for every module-level `FORM`/`*_FORM` dict in the test modules."""
    out = []
    for info in sorted(pkgutil.iter_modules(tests.__path__), key=lambda m: m.name):
        if not info.name.startswith("test_") or info.name == "test_recipe_golden":
            continue
        module = importlib.import_module(f"tests.{info.name}")
        for name, value in sorted(vars(module).items()):
            if (name == "FORM" or name.endswith("_FORM")) and isinstance(value, dict):
                out.append((info.name, name, copy.deepcopy(value)))
    return out


def forms_of(rid: str, found: list[tuple[str, str, dict]]) -> list[dict]:
    keys = {f.key for f in RECIPES[rid].fields}
    defaults = {f.key: copy.deepcopy(f.default) for f in RECIPES[rid].fields}
    forms: list[dict] = []
    for form in [{}, defaults, *(f for _, _, f in found if set(f) <= keys)]:
        if plain(form) not in [plain(f) for f in forms]:
            forms.append(form)
    return forms


def golden() -> dict:
    found = test_forms()
    out = {}
    for rid in sorted(RECIPES):
        r = RECIPES[rid]
        out[rid] = {
            "name": r.name,
            "version": r.version,
            "fields": [field_dict(f) for f in r.fields],
            "tile": parts(r.tile()),
            "cases": [{"form": form, **outputs(rid, form)} for form in map(plain, forms_of(rid, found))],
        }
    return out


def golden_0_2(random_count: int) -> dict:
    import random

    from custom_components.roomwise.recipes import LIBRARY
    from tests.formgen import random_form
    from tests.test_recipe_golden import GOLDEN
    from tests.test_recipe_golden_0_2 import SEED, record

    rng = random.Random(SEED)
    out = {}
    for rid in sorted(LIBRARY):
        r = LIBRARY[rid]
        defaults = {i.key: None if isinstance(i.default, str) and i.default.startswith("house.") else
                    copy.deepcopy(i.default) for i in r.inputs}
        forms: list[dict] = []
        old = [c["form"] for c in GOLDEN.get(rid, {}).get("cases", ())]
        for form in [*old, {}, defaults, *(random_form(r, rng) for _ in range(random_count))]:
            if plain(form) not in forms:
                forms.append(plain(form))
        out[rid] = record(r, forms)
    return out


def main() -> None:
    ensure_library()
    if "--release" in sys.argv and sys.argv[sys.argv.index("--release") + 1] == "0_2":
        from tests.test_recipe_golden_0_2 import GOLDEN_0_2_PATH

        n = int(sys.argv[sys.argv.index("--random") + 1]) if "--random" in sys.argv else 30
        GOLDEN_0_2_PATH.write_text(json.dumps(golden_0_2(n), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {GOLDEN_0_2_PATH.relative_to(ROOT)}")
        return
    GOLDEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN_PATH.write_text(json.dumps(golden(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {GOLDEN_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
