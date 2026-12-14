#!/usr/bin/env node
/**
 * Render the Roomwise page against a stand-in Home Assistant (fixture.js, written by
 * make_fixture.py from view.py on every run, not committed) and take its picture, at desktop width and at 390 px (iPhone 13,
 * WebKit, the notch's 47 px in place of env(safe-area-inset-top)).
 *
 *   NODE_PATH=<dir with playwright> PYTHON=<venv>/bin/python node tools/preview/preview.mjs --screen Now --out /tmp/rw-now
 *
 * --screen    one of the canvas's screens: "Now", "Automations", "Automations · running now",
 *             "Automations · Relations", "New automation", "Bath fan · Now", "Bath fan · Settings",
 *             "Bath fan · Steps", "Staircase · Now", "Staircase · Settings", "Staircase · Steps",
 *             "Staircase · Trips", "Staircase switch · Settings", "Toilet fan · Now",
 *             "Toilet fan · Settings", "Gentle curtains · Settings", "Activity",
 *             "Activity · why open", "Settings"; 0.2: "Automations · Import from Home Assistant", "Recipes",
 *             "Recipe · Settings" | "Steps" | "Words" | "File", "Recipe · File · editing",
 *             "Settings · Electricity tariff", "Settings · Made by Roomwise", "Settings · Roomwise",
 *             "Washing machine · Now" | "Settings" | "Steps"; 0.3: "Blocks", "Blocks · remove" | "update" | "new",
 *             "Block · Settings" | "Steps" | "Settings · states" | "States" | "File" | "File · editing" | "Save confirm",
 *             "Staircase · Settings · by time of day" | "upgraded"; 0.3.3: "Staircase · YAML", "Landing stairs · Now" |
 *             "Settings" | "Steps" | "YAML" (it took its own steps), "Dryer presence · Steps" (a stored step that can't run as set)
 * --problems  One | None
 * --confirm   "Switching on Pantry light": the moving-over question under the Pantry light row
 * --expanded  an automation's name ("Bath fan"), opened in place on Automations
 * --save      "2 unsaved" | "Saved"     --stair-light "Not picked"     --add-menu (any value)
 * --click     a selector inside the page to click after it settles (repeatable, comma-separated)
 * --tariff    off: the Electricity tariff is off (Tariff sync is offered, its automation says nothing)
 * --only      desktop | phone
 * Writes <out>-desktop.png and <out>-phone.png and prints, per width, the page's scrollWidth and
 * anything that sticks out past the screen. It proves the page renders and how it looks, not that
 * the websocket is right.
 */
import { createRequire } from "node:module";
import { readFileSync, readdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { webkit, devices } = require("playwright");
const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../../custom_components/roomwise/frontend");
// The fixture is not committed: make it from view.py on every run.
try { execFileSync(process.env.PYTHON || "python3", [resolve(HERE, "make_fixture.py")], { stdio: ["ignore", "ignore", "pipe"] }); }
catch (e) { console.error("make_fixture.py failed: set PYTHON=<a python with the test requirements installed>"); process.exit(1); }
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? (args[i + 1] ?? "1") : d; };
const screen = opt("screen", "Now");
const out = opt("out", "/tmp/roomwise");
const clicks0 = (opt("click", "") || "").split(",").map((s) => s.trim()).filter(Boolean);
const only = opt("only", "");

// The canvas's screens: the address they open at, and what the page is told after it loads.
const WHO = { "Bath fan": "bath_fan", "Staircase": "staircase_lights", "Staircase switch": "staircase_down_switch",
  "Toilet fan": "toilet_fan", "Gentle curtains": "gentle_curtains", "Washing machine": "washing_machine",
  "Landing stairs": "landing_stairs", "Dryer presence": "dryer_presence" };
const TOP = { "Now": "#now", "Automations": "#automations", "Automations · running now": "#automations",
  "Automations · Relations": "#automations", "New automation": "#new", "Activity": "#activity",
  "Activity · why open": "#activity", "Settings": "#settings",
  // 0.2 (Roomwise 0.2.dc.html)
  "Automations · Import from Home Assistant": "#import", "Recipes": "#recipes",
  "Settings · Electricity tariff": "#settings/tariff", "Settings · Made by Roomwise": "#settings/made", "Settings · Roomwise": "#settings/roomwise",
  "Recipe · Settings": "#r/staircase/settings", "Recipe · Steps": "#r/staircase/steps", "Recipe · Words": "#r/staircase/words",
  "Recipe · File": "#r/staircase/file", "Recipe · File · editing": "#r/staircase/file",
  // 0.3: blocks
  "Blocks": "#blocks", "Blocks · remove": "#blocks", "Blocks · update": "#blocks", "Blocks · new": "#blocks",
  "Block · Settings": "#b/light_for_a_while/settings", "Block · Steps": "#b/light_for_a_while/steps",
  "Block · Settings · states": "#b/cycle_states/settings", "Block · States": "#b/cycle_states/states",
  "Block · File": "#b/cycle_states/file", "Block · File · editing": "#b/cycle_states/file",
  "Block · Save confirm": "#b/light_for_a_while/file",
  "Staircase · Settings · by time of day": "#a/staircase_lights/settings", "Staircase · Settings · upgraded": "#a/staircase_lights/settings" };
// screens that need a press before the picture
const PRESS = { "Blocks · remove": ["text=Remove"], "Blocks · update": ["text=Update available"], "Blocks · new": ["text=+ New block"], "Block · Save confirm": ["#rsave"] };
const clicks = [...clicks0];
const [who, part] = screen.includes(" · ") && WHO[screen.split(" · ")[0]] ? screen.split(" · ") : [null, null];
clicks.push(...(PRESS[screen] || []));
const hash = who ? `#a/${WHO[who]}${part === "Now" ? "" : "/" + part.toLowerCase()}` : TOP[screen];
if (!hash) { console.error(`unknown screen ${screen}`); process.exit(2); }
const state = {};
if (screen === "Automations · running now") state.run = true;
if (screen === "Automations · Relations") state.view = "Relations";
const expanded = opt("expanded", "");
const confirm = opt("confirm", "");
const preview = { screen, problems: opt("problems", "One"), save: opt("save", ""), stairLight: opt("stair-light", ""),
  addMenu: !!opt("add-menu", ""), tariffOff: opt("tariff", "") === "off" };

// Fonts as data URIs: the page is served from a made-up origin that has no /roomwise/frontend.
const PARTS = resolve(ROOT, "page");
const joined = readdirSync(PARTS).filter((f) => f.endsWith(".js")).sort()
  .map((f) => readFileSync(resolve(PARTS, f), "utf8")).join("");
const source = joined.replace(
  /url\('\/roomwise\/frontend\/fonts\/([^']+)'\)/g,
  (_m, f) => `url('data:font/woff2;base64,${readFileSync(resolve(ROOT, "fonts", f)).toString("base64")}')`);
const html = (page) => `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><body style="margin:0;background:#0E1012">
<script>window.PREVIEW=${JSON.stringify(preview)};window.PREVIEW_SCREEN=${JSON.stringify(screen)};window.PREVIEW_PROBLEMS=${JSON.stringify(preview.problems)};</script>
<script>${readFileSync(resolve(HERE, "fixture.js"), "utf8")}</script>
<script>${page}</script>
<roomwise-page></roomwise-page>
<script>const el=document.querySelector('roomwise-page'); el.hass=window.PREVIEW_HASS;
setTimeout(()=>{
  const card=(name)=>el._cards().find((c)=>c.name===name);
  Object.assign(el._s, ${JSON.stringify(state)});
  ${expanded ? `el._s.open=card(${JSON.stringify(expanded)})?.id ?? null;` : ""}
  ${confirm ? `const c=card(${JSON.stringify(confirm.replace(/^Switching on /, ""))}); if (c) el._s.ask={id:c.id,mode:"on"};` : ""}
  ${screen === "Recipe · File · editing" ? "const E=window.RW_FIXTURE.editor; el._edOpen(E.text, { line: E.line, col: E.col });" : ""}
  ${screen === "Block · File · editing" ? "const E=window.RW_FIXTURE.block_editor; setTimeout(()=>el._edOpen(E.text, { line: E.line, col: E.col }), 300);" : ""}
  ${screen === "Staircase · Settings · by time of day" ? `setTimeout(()=>{ const f = el._draft?.form; if (!f) return; f.lights = { day: { regular: ["light.hallway_led"], dimmable: ["light.staircase_led"], levels: { "light.staircase_led": 80 } }, evening: { regular: ["light.hallway_led"], dimmable: ["light.staircase_led", "light.fixture_rail_led"], levels: { "light.staircase_led": 40 } }, night: { regular: [], dimmable: ["light.staircase_led", "light.fixture_rail_led"] } }; el._render(); }, 300);` : ""}
  ${screen === "Block · Save confirm" ? "setTimeout(()=>{ if (el._rc) { el._rc.text += '# edited\\n'; el._render(); } }, 500);" : ""}
  ${opt("js", "")} ; el._render();
}, 400);</script>`;
const browser = await webkit.launch();
const sizes = [["desktop", { viewport: { width: 1280, height: 900 } }], ["phone", devices["iPhone 13"]]].filter(([n]) => !only || n === only);
for (const [name, ctx] of sizes) {
  const context = await browser.newContext(ctx);
  const p = await context.newPage();
  // On a phone the notch is there: 47 px, as an iPhone 13 has it.
  const page = name === "phone" ? source.replaceAll("env(safe-area-inset-top, 0px)", "47px") : source;
  await p.route("http://preview.roomwise/**", (r) => r.fulfill({ contentType: "text/html", body: html(page) }));
  await p.goto(`http://preview.roomwise/roomwise${hash}`, { waitUntil: "load" });
  await p.waitForTimeout(1000);
  for (const sel of clicks) {
    // "text=Hallway Motion Sensor": the first button with exactly those words
    await p.evaluate((s) => { const root = document.querySelector("roomwise-page").shadowRoot;
      const t = s.startsWith("text=") ? [...root.querySelectorAll("button")].find((b) => b.textContent.trim() === s.slice(5)) : root.querySelector(s);
      if (!t) throw new Error("no " + s); t.scrollIntoView({ block: "center" }); t.click(); }, sel);
    await p.waitForTimeout(450);
  }
  const report = await p.evaluate(() => {
    const root = document.querySelector("roomwise-page").shadowRoot;
    const vw = window.innerWidth;
    // Anything wider than the screen, not counting what sits inside a box that scrolls or clips sideways.
    const clipped = (el) => { for (let a = el.parentElement; a; a = a.parentElement) { const o = getComputedStyle(a).overflowX; if (o === "auto" || o === "scroll" || o === "hidden" || o === "clip") return a.closest(".bp") !== a; } return false; };
    const over = [...root.querySelectorAll("*")].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > vw + 0.5 || r.left < -0.5) && !clipped(e); })
      .slice(0, 8).map((e) => `sticks out: ${e.tagName.toLowerCase()}.${[...e.classList].join(".")} ${Math.round(e.getBoundingClientRect().left)}…${Math.round(e.getBoundingClientRect().right)}`);
    return { vw, scrollWidth: document.documentElement.scrollWidth, over, calls: window.PREVIEW_CALLS.map((c) => JSON.stringify(c)) };
  });
  await p.screenshot({ path: `${out}-${name}.png`, fullPage: true });
  console.log(name, `scrollWidth ${report.scrollWidth}`, `(screen ${report.vw})`);
  for (const line of report.over) console.log(" ", line);
  if (report.calls.length) for (const c of report.calls) console.log("  call", c);
  await context.close();
}
await browser.close();
