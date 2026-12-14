# Roomwise integration

## The page

The page script lives in `custom_components/roomwise/frontend/page/` as ordered fragments. A
fragment is plain text and on its own is not valid JS: the class body runs across many of them.
`page.page_source()` joins them with nothing in between, once at setup (in the executor), and
`RoomwisePageView` serves the result at `/roomwise/page.js`. Tests, `tools/` and
`tools/preview/preview.mjs` read the same join. There are no ES modules and no build step.

| Part | Holds |
| --- | --- |
| `00-styles`, `01-styles` | file header, fonts, the page's CSS |
| `02-kits` | phone patterns, header, icons, Settings kit, date helpers |
| `03-words` | routes, menus, kinds, text helpers |
| `04-page` | `class RoomwisePage`: constructor, hass, hash, events, settings-kit methods, render |
| `05-now-automations` | Now, Automations, one automation's Now and Trips |
| `06-own-yaml` | own-steps line, YAML tab |
| `07-steps` | Steps rows |
| `08-activity-settings` | Activity, Settings forms (stair, fan, gentle) |
| `09-house-settings` | wall switch, motion form, house settings |
| `10-tariff-health` | tariff, made by Roomwise, engine, Health |
| `11-new-import-recipes` | New automation, Import, Recipes list |
| `12-blocks-drafts` | Blocks list, drafts |
| `13-kit-pieces-forms` | kit pieces, one form per recipe |
| `14-recipe-fields-chips` | recipe fields, appliance Now, chip popover |
| `15-block` | one block |
| `16-recipe`, `17-recipe-tabs` | one recipe: Settings, then Steps, Words, File |
| `18-relations-define` | Relations, end of class, `customElements.define` |

To find code, run `grep -n <text> custom_components/roomwise/frontend/page/*.js`, then read a line
range. Never cat all the parts. A part over 48,000 bytes fails a test: split it at a section
marker, with the next free number (names are `NN-name.js`, two digits, so order is by name).

## Commands

```sh
PY=<venv>/bin/python
$PY -m pytest tests/test_x.py -q -x --no-header -p no:warnings        # one file, failures only
$PY -m pytest -q > /tmp/pytest.log 2>&1; echo exit=$?                  # full suite, read the exit code
NODE_PATH=<dir with playwright> PYTHON=$PY node tools/preview/preview.mjs --screen Now --only phone --out /tmp/rw-now
$PY tools/check_kits.py --hashes                                       # kit hashes (must not change)
```
