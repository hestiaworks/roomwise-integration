// ---- Roomwise: where the page is ------------------------------------------------------------------
const UNLOADED = "Roomwise isn’t running, reconnecting…";
const TOP_HASH = { Now: "#now", Automations: "#automations", New: "#new", Activity: "#activity", Settings: "#settings",
  Import: "#import", Recipes: "#recipes", Blocks: "#blocks" };
// Screens under Automations: its tab stays lit, and the header leads back to it.
const UNDER_AUTOMATIONS = { New: "New automation", Import: "Import from Home Assistant", Recipes: "Recipes", Blocks: "Blocks" };
const PARTS = { now: "Now", settings: "Settings", steps: "Steps", yaml: "YAML", trips: "Trips" };
const RTABS = { settings: "Settings", steps: "Steps", words: "Words", file: "File" };
// a block's own tabs: the second one is Steps or States, as its file is built
const BTABS = { settings: "Settings", steps: "Steps", states: "States", file: "File" };

/** "#a/bath_fan/steps" → { top: "Automations", aid: "bath_fan", part: "Steps" }; "#new/fan" → a new
 * Fan's Settings, not saved yet; anything unknown is Now. */
const routeOf = (hash) => {
  const h = String(hash || "").replace(/^#/, "");
  const m = h.match(/^a\/([^/]+)(?:\/(now|settings|steps|yaml|trips))?$/);
  if (m) return { top: "Automations", aid: decodeURIComponent(m[1]), part: PARTS[m[2] || "now"], recipe: null };
  const rr = h.match(/^r\/([^/]+)(?:\/(settings|steps|words|file))?$/);
  if (rr) return { top: "Recipe", aid: null, part: null, recipe: null, rid: decodeURIComponent(rr[1]), tab: RTABS[rr[2] || "settings"] };
  const bb = h.match(/^b\/([^/]+)(?:\/(settings|steps|states|file))?$/);
  if (bb) return { top: "Block", aid: null, part: null, recipe: null, rid: decodeURIComponent(bb[1]), tab: BTABS[bb[2] || "settings"] };
  const st = h.match(/^settings\/(tariff|made|roomwise)$/);
  if (st) return { top: "Settings", aid: null, part: null, recipe: null, anchor: st[1] };
  const n = h.match(/^new\/([a-z0-9_]+)$/);
  if (n) return { top: "New", aid: null, part: null, recipe: n[1] };
  const top = Object.keys(TOP_HASH).find((k) => TOP_HASH[k] === `#${h.toLowerCase()}`);
  return { top: top || "Now", aid: null, part: null, recipe: null };
};

const hashOf = (r) => (r.rid != null ? `#${r.block ? "b" : "r"}/${encodeURIComponent(r.rid)}/${String(r.tab || "Settings").toLowerCase()}` : r.aid != null
  ? `#a/${encodeURIComponent(r.aid)}${r.part && r.part !== "Now" ? `/${r.part.toLowerCase()}` : ""}`
  : r.recipe ? "#new/" + r.recipe : r.top === "Settings" && r.anchor ? `#settings/${r.anchor}` : TOP_HASH[r.top] || "#now");

const clone = (v) => (v == null ? v : JSON.parse(JSON.stringify(v)));
/** A value in a draft by its path, "form/lights" or "lights/light.kitchen_led/steps" ("/": ids have dots). */
const getAt = (o, path) => String(path).split("/").reduce((a, k) => (a == null ? undefined : a[k]), o);
const setAt = (o, path, v) => {
  const ks = String(path).split("/");
  let a = o;
  for (const k of ks.slice(0, -1)) { if (a[k] == null || typeof a[k] !== "object") a[k] = {}; a = a[k]; }
  a[ks[ks.length - 1]] = v;
};
/** 2.6, 30, 0.5: a number as the page writes it. */
const g = (v) => (v == null || v === "" || !Number.isFinite(Number(v)) ? "" : String(Math.round(Number(v) * 100) / 100));
/** The sentence language: words and chips, as view.py sends them ({text, cls}). */
const partsHtml = (parts) => (parts || []).map((p) => `<span class="${esc(p.cls)}">${esc(p.text)}</span>`).join("");
// New automation: the tiles in the canvas's order (Tariff sync, not drawn, last before Your own steps).
const RECIPE_ORDER = ["motion_light", "staircase", "fan", "gentle_curtains", "wall_switch", "appliance", "recovery", "watchdog", "ha_start", "tariff"];
const OWN_TILE = [{ text: "When", cls: "w" }, { text: "…", cls: "chip ph" }, { text: "if", cls: "w" }, { text: "…", cls: "chip ph" },
  { text: "then", cls: "w" }, { text: "…", cls: "chip ph" }, { text: "— with any block", cls: "w" }];

// Steps: "+ Add a step" offers these (the canvas's eight); "BLOCK · more" opens the rest.
const ADD_MENU = [
  ["WHEN · something happens", "a sensor, a button, a light or fan, a time, Home Assistant starting", "when"],
  ["IF · only while", "a period, a sensor clear or busy, a light on, a value above or below", "if"],
  ["THEN · do", "lights, fans, switches, open or close curtains gently, a notification, any Home Assistant action", "then"],
  ["BLOCK · Direction", "two sensors: which saw someone first, and how soon", "direction"],
  ["BLOCK · Humidity baseline", "remembers humidity before a rise; done when it’s back near it", "humidity_baseline"],
  ["BLOCK · Clear the air", "a countdown that starts when a light goes off, or something else happens", "clear_air"],
  ["BLOCK · Presence light", "by period, off when nobody is seen, the turned-off-by-hand rule", "presence_light"],
  ["BLOCK · more", "stuck sensor, button clicks, double-click steps, appliance finished, recovery", "more"],
];
const ADD_MORE = [
  ["BLOCK · Stuck sensor", "a sensor unavailable or silent for a while: tell someone", "watchdog"],
  ["THEN · Dim one step", "a light’s next double-click step, up and back down", "step"],
  ["BLOCK · Appliance finished", "a washer or dryer started and finished: tell someone", "appliance_cycle"],
  ["BLOCK · Recovery", "power-cycle a device that looks stuck", "power_cycle"],
  ["BLOCK · Countdown", "done a while after something happens", "countdown"],
  ["BLOCK · Button clicks", "a wall switch’s clicks: the Wall switch recipe sets them", "wall_switch"],
];
// A WHEN, IF or THEN row's kind, picked by clicking its keyword: [id, words].
const WHEN_KINDS = [["state", "Something turns on or off"], ["time", "A time of day"], ["ha_start", "Home Assistant starts"]];
const IF_KINDS = [["period", "A time of day"], ["state", "Something is on or off"], ["numeric", "A value is above or below"]];
const THEN_KINDS = [["light_on", "Lights on"], ["light_off", "Lights off"], ["turn_on", "Turn on"], ["turn_off", "Turn off"],
  ["toggle", "Toggle"], ["notify", "Tell someone"], ["gentle_open", "Open curtains gently"], ["gentle_close", "Close curtains gently"]];
const ON_OFF = [["on", "on"], ["off", "off"]];
// A new row of each kind, as "+ Add a step" puts it in (the dashed chips are filled in next).
const NEW_ROWS = {
  when: { kind: "when", triggers: [{ kind: "state", to: "on" }] },
  if: { kind: "if", condition: { kind: "period", periods: ["evening", "night"] } },
  then: { kind: "then", action: { kind: "light_on", targets: [] } },
  step: { kind: "then", action: { kind: "step", targets: [] } },
  direction: { kind: "block", block: "direction", settings: { window_s: 30 }, branches: { up: [], down: [], one_end: [] } },
  humidity_baseline: { kind: "block", block: "humidity_baseline", settings: { by: 8, within_s: 600, margin: 5, max_s: 3600 }, branches: { on: [], done: [] } },
  clear_air: { kind: "block", block: "clear_air", settings: { after_s: 900, max_s: 3600, on_light_back: "cancel" }, branches: { done: [], at_most: [] } },
  presence_light: { kind: "block", block: "presence_light", settings: { sensors: [], lights: {} } },
  watchdog: { kind: "block", block: "watchdog", settings: { entities: [], for_min: 120, notify_targets: [] }, branches: { silent: [] } },
  appliance_cycle: { kind: "block", block: "appliance_cycle", settings: { targets: [] }, branches: { started: [], finished: [] } },
  power_cycle: { kind: "block", block: "power_cycle", settings: { max_attempts: 3 } },
  countdown: { kind: "block", block: "countdown", settings: { after_s: 600 }, branches: { done: [] } },
};
const PERIOD_NAMES = ["day", "evening", "night"];

// The recipes the canvas does not draw share one field renderer: their sections and words. Kinds:
// entity / entities (with the picker's role), bool, text, choice, action, and numbers (unit, scale:
// what one shown unit is in the stored one).
const NOTIFY = { key: "notify_targets", kind: "entities", label: "Tell", role: "notify", add: "+ phone" };
const GENERIC_FORMS = {
  appliance: [
    { title: "Appliance", items: [
      { key: "cycle_sensor", kind: "entity", label: "Its cycle sensor", role: "sensor" },
      { key: "appliance_name", kind: "text", label: "Its name in the message" },
      { key: "emoji", kind: "text", label: "Emoji" },
      { key: "currency", kind: "text", label: "Currency" }] },
    { title: "Tell", items: [NOTIFY,
      { key: "notify_start", kind: "bool", label: "When it starts" },
      { key: "notify_finish", kind: "bool", label: "When it finishes", sub: "How long it ran, energy and cost." }] },
  ],
  recovery: [
    { title: "Device", items: [
      { key: "device_name", kind: "text", label: "Its name in the message" },
      { key: "plug_switch", kind: "entity", label: "Its plug", role: "plug" },
      { key: "power_sensor", kind: "entity", label: "Power", role: "power" },
      { key: "voltage_sensor", kind: "entity", label: "Voltage", role: "voltage", optional: true }] },
    { title: "Stuck", est: "— the plug is on, the power this low and the voltage normal", items: [
      { key: "protection_power", kind: "number", label: "Power at most", unit: "W", hint: "0 W: never counts as stuck." },
      { key: "confirm_min", kind: "number", label: "For", unit: "min" },
      { key: "min_voltage", kind: "number", label: "Voltage from", unit: "V" },
      { key: "max_voltage", kind: "number", label: "Voltage up to", unit: "V" }] },
    { title: "Power-cycle", items: [
      { key: "auto_recovery", kind: "bool", label: "Power-cycle it by itself", sub: "Off: it is only written down." },
      { key: "off_s", kind: "number", label: "Off for", unit: "s" },
      { key: "settle_min", kind: "number", label: "Then check after", unit: "min" },
      { key: "max_attempts", kind: "number", label: "At most", unit: "times", min: 1 },
      { key: "reset_after_h", kind: "number", label: "Count again after normal for", unit: "h", min: 1 }] },
    { title: "Tell", items: [NOTIFY, { key: "notify_recovered", kind: "bool", label: "When it’s back" }] },
  ],
  watchdog: [
    { title: "Sensors", items: [
      { key: "entities", kind: "entities", label: "Sensors", role: "sensor", cls: "sn", add: "+ sensor" },
      { key: "when", kind: "choice", label: "Counts when it is", options: [{ v: "unavailable", label: "Unavailable" }, { v: "silent", label: "Silent: no reading at all" }] },
      { key: "for_min", kind: "number", label: "For", unit: "min", min: 1, step: 5 }] },
    { title: "Tell", items: [NOTIFY,
      { key: "title", kind: "text", label: "Title" },
      { key: "message", kind: "text", label: "Message", hint: "{name} and {since} are filled in." },
      { key: "phone_message", kind: "text", label: "On a phone" }] },
  ],
  ha_start: [
    { title: "After Home Assistant starts", items: [
      { key: "wait_min", kind: "number", label: "Wait", unit: "min" },
      { key: "action", kind: "action", label: "Then" }] },
  ],
  tariff: [
    { title: "Tariff", items: [
      { key: "source", kind: "entity", label: "Tariff from", role: "sensor" },
      { key: "selects", kind: "entities", label: "Selects to set", role: "select", add: "+ select" },
      { key: "on_option", kind: "text", label: "While it’s on" },
      { key: "off_option", kind: "text", label: "While it’s off" },
      { key: "at_start", kind: "bool", label: "Set them when Home Assistant starts" }] },
  ],
};

// The recipe screen: a kind's unit ("" for a plain number); the kinds that are not numbers; the house
// settings a number's default can follow ("house.<key>" in the file).
const KIND_UNITS = { seconds: "s", minutes: "min", hours: "h", metres: "m", percent: "%", watts: "W", number: "", price: "" };
const OTHER_KINDS = ["motion sensor", "sensor", "sensors", "light", "lights", "fan", "switch", "plug", "entity", "entities",
  "notify targets", "on/off", "text", "choice", "lights by time of day", "covers", "trigger", "action"];
const HOUSE_DEFAULTS = [["brightness.day", "Automation brightness by day"], ["brightness.evening", "Automation brightness in the evening"],
  ["brightness.night", "Automation brightness at night"], ["on_after_s", "Turn on after seen for"], ["off_after_s", "Turn off when nobody for"],
  ["pause_s", "Empty for, after off by hand"], ["silent_min", "A sensor silent for"]];
/** What a recipe's tabs draw, from recipe/get or recipe/dump. */
/** The block file's text with one more setting, outcome, remembered key or state written in (what the "+ Add …"
 * buttons do); `line` is where it is, for the File tab's cursor. A part written in a way this can't extend is left
 * as it is, and the cursor goes to it. */
const textInsert = (text, what) => {
  const lines = String(text || "").replace(/\n+$/, "").split("\n");
  const top = (key) => lines.findIndex((l) => l.startsWith(`${key}:`));
  const endOf = (i) => {
    let j = i + 1;
    while (j < lines.length && (lines[j].trim() === "" || /^\s/.test(lines[j]))) j += 1;
    while (j > i + 1 && lines[j - 1].trim() === "") j -= 1;
    return j;
  };
  const put = (at, add) => { lines.splice(at, 0, ...add); return { text: lines.join("\n") + "\n", line: at + 1 }; };
  // a name not in the file yet: a second "+ Add a setting" is new_setting_2, not a line YAML would swallow
  const fresh = (base) => {
    const src = lines.join("\n");
    let name = base, n = 2;
    while (new RegExp(`\\b${name}\\b`).test(src)) name = `${base}_${n++}`;
    return name;
  };
  const flow = (i, open, close, item) => {
    const m = lines[i].match(new RegExp(`^(\\w+:\\s*\\${open})(.*)(\\${close})(\\s*#.*)?$`));
    if (!m) return null;
    lines[i] = `${m[1]}${m[2].trim() ? `${m[2].trim()}, ` : ""}${item}${m[3]}${m[4] || ""}`;
    return { text: lines.join("\n") + "\n", line: i + 1 };
  };
  if (what === "input") {
    const i = top("inputs");
    const name = fresh("new_setting");
    if (i < 0) return put(lines.length, ["inputs:", `  ${name}: {type: text, label: New setting}`]);
    return /^inputs:\s*$/.test(lines[i]) ? put(endOf(i), [`  ${name}: {type: text, label: New setting}`]) : { text, line: i + 1 };
  }
  if (what === "output") {
    const i = top("outputs");
    const name = fresh("new_outcome");
    if (i < 0) return put(lines.length, [`outputs: [${name}]`]);
    return flow(i, "[", "]", name) || { text, line: i + 1 };
  }
  if (what === "remember") {
    const i = top("remember");
    const name = fresh("new_key");
    if (i < 0) return put(lines.length, [`remember: {${name}: null}`]);
    if (/^remember:\s*$/.test(lines[i])) return put(endOf(i), [`  ${name}: null`]);
    return flow(i, "{", "}", `${name}: null`) || { text, line: i + 1 };
  }
  const i = top("states");
  if (i < 0) return put(lines.length, ["states:", "  new_state:", "    on: []"]);
  return put(endOf(i), ["  new_state:", "    on: []"]);
};
/** A lights-by-time-of-day value with one light's cell changed (`mode`: "off" "—", "on", "same" (the house's level),
 * "own" at `pct`). The value given is left as it is. */
const setCell = (value, light, period, mode, pct = null) => {
  const v = clone(value || {});
  const p = v[period] || {};
  const regular = (p.regular || []).filter((e) => e !== light);
  const dimmable = [...(p.dimmable || [])];
  const levels = { ...(p.levels || {}) };
  delete levels[light];
  if (mode === "on") regular.push(light);
  if (mode === "same" || mode === "own") { if (!dimmable.includes(light)) dimmable.push(light); }
  else dimmable.splice(0, dimmable.length, ...dimmable.filter((e) => e !== light));
  if (mode === "own") levels[light] = pct;
  v[period] = { regular, dimmable, ...(Object.keys(levels).length ? { levels } : {}) };
  return v;
};
/** The value without a light, in every time of day. */
const removeLight = (value, light) => {
  let v = clone(value || {});
  for (const period of Object.keys(v)) v = setCell(v, light, period, "off");
  return v;
};
const RecipeTabs = (res) => ({ steps: res.steps || [], labels: res.labels || {}, preview: res.preview || [], preview_of: res.preview_of || null });
/** One line of YAML for the File tab: keys, quoted text, numbers and comments in the canvas's colours. */
const yamlLine = (line) => {
  let q = "", cut = -1;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === q && line[i - 1] !== "\\") q = ""; continue; }
    if (c === '"' || c === "'") q = c;
    else if (c === "#" && (i === 0 || /\s/.test(line[i - 1]))) { cut = i; break; }
  }
  const code = cut < 0 ? line : line.slice(0, cut), note = cut < 0 ? "" : line.slice(cut);
  const tok = /("(?:[^"\\]|\\.)*"|'[^']*'|[A-Za-z_][\w]*:(?=\s|$)|(?<![\w.$])-?\d+(?:\.\d+)?(?=[\s,}\]]|$))/g;
  let out = "", last = 0, m;
  while ((m = tok.exec(code))) {
    out += esc(code.slice(last, m.index));
    const t = m[0];
    out += `<span class="${t.startsWith('"') || t.startsWith("'") ? "s" : t.endsWith(":") ? "k" : "n"}">${esc(t)}</span>`;
    last = m.index + t.length;
  }
  return out + esc(code.slice(last)) + (note ? `<span class="c">${esc(note)}</span>` : "");
};

// 0.1's own forms: the inputs each draws itself. Any other input of the recipe (one added since,
// or a hand-made one) is drawn under them, in its section, by its kind.
// Settings › Electricity tariff › Made for Home Assistant: what each of its three entities is.
const TARIFF_ENTITY_WORDS = { zone: "the current zone’s name", price: "for the Energy dashboard · takes over your sensor, history kept",
  night: "kept while there are exactly two zones, for anything still using it" };
/** "A", "A and B", "A, B and C". */
const andList = (xs) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const BESPOKE_KEYS = {
  staircase: ["bottom", "top", "bottom_distance", "max_m", "window_s", "lights", "off_after_s",
    "one_end_s", "down_lights", "down_for_s", "keep_on_while"],
  fan: ["fan", "humidity", "light", "by_hand", "auto_rise_by", "auto_within_s", "auto_level", "margin", "after_s", "max_s",
    "handover_by", "handover_within_s", "start_event", "on_light_back"],
  gentle_curtains: ["covers", "open_min", "open_curve", "close_min", "close_curve", "every_s", "min_step", "tilt_gentle", "scale"],
  wall_switch: ["devices", "buttons", "steps", "start_low", "lights"],
  motion_light: ["sensors", "lights", "distance_sensors", "max_distance_m", "ranges", "pause_lights", "on_after_s", "off_after_s", "brightness"],
};
// A setting's kind → the picker's role (an entity), or the chips' role, class and add button (a list).
const LENGTH_UNITS = ["mm", "cm", "m", "km", "in", "ft", "yd", "mi"];
const ENTITY_KINDS = { "motion sensor": "presence", sensor: "sensor", light: "light", fan: "fan", switch: "plug", plug: "plug", entity: "sensor" };
const LIST_KINDS = { lights: ["light", "lt", "+ light"], sensors: ["sensor", "sn", "+ sensor"], entities: ["sensor", "", "+ add"],
  "notify targets": ["notify", "", "+ who"], meters: ["select", "", "+ meter"] };
const roleOf = (i) => {
  if (i.kind === "entities") return /select/.test(i.key) ? "select" : "sensor";
  const r = ENTITY_KINDS[i.kind] || (LIST_KINDS[i.kind] || [])[0];
  if (r !== "sensor") return r;
  return /power/.test(i.key) ? "power" : /voltage/.test(i.key) ? "voltage" : /distance/.test(i.key) ? "distance" : /humid/.test(i.key) ? "humidity" : "sensor";
};
// Inputs a form leaves to the page's own flows: the appliance's cycle sensor and "detects its own
// cycle" are set by switching it on (Roomwise takes the Appliance Cycle entry's sensor over).
const HIDDEN_INPUTS = { appliance: (f) => ["own_cycle", ...(f.own_cycle !== false ? ["cycle_sensor"] : [])] };
// A chip's unit → the kind of the setting "Make it a setting" makes of it.
const UNIT_KINDS = { m: "metres", s: "seconds", min: "minutes", h: "hours", "%": "percent", W: "watts" };
const human = (key) => { const t = String(key).replace(/_/g, " "); return t.charAt(0).toUpperCase() + t.slice(1); };
const lowerFirst = (t) => (t ? t.charAt(0).toLowerCase() + t.slice(1) : t);
const PERIOD_WORDS = { day: "Day", evening: "Evening", night: "Night" };
/** The small label over each box of a pair (`pair:`): the period its key names (evening_pct →
 *  "Evening"), else the paired input's own label, else the halves of "Running above · for", else
 *  each key in words. */
const pairLabels = (a, b) => {
  const period = (x) => String(x.key).split("_").map((w) => PERIOD_WORDS[w]).find(Boolean);
  if (period(a) && period(b)) return [period(a), period(b)];
  if (b.label) return [a.label || human(a.key), b.label];
  const halves = String(a.label || "").split(" · ");
  if (halves.length === 2 && halves.every((h) => h.trim())) return halves.map((h) => human(h.trim()));
  return [human(a.key), human(b.key)];
};
/** An activity row's time: "19:20", or "Yesterday 19:20" as the day over the time, in a column
 *  wide enough for it on every row of that log (a cycle's last line is often yesterday's). */
const logTime = (t, all) => {
  const days = (all || []).some((e) => / /.test(String(e.t || "")));
  const [day, time] = / /.test(String(t || "")) ? [String(t).replace(/ [^ ]+$/, ""), String(t).replace(/^.* /, "")] : ["", String(t || "")];
  return days ? `<span class="time day">${day ? `<small>${esc(day)}</small>` : ""}${esc(time)}</span>` : `<span class="time">${esc(time)}</span>`;
};

/** A new setting's key from its label: "Top sensor counts within" → top_sensor_counts_within, never one taken. */
const keyFrom = (label, inputs) => {
  const base = String(label || "setting").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 32).replace(/_+$/, "") || "setting";
  const taken = new Set((inputs || []).map((i) => i.key));
  let k = /^[a-z]/.test(base) ? base : `s_${base}`;
  const first = k;
  for (let n = 2; taken.has(k); n++) k = `${first}_${n}`;
  return k;
};

// The File tab's editor: a check this long after the last key; Home Assistant's code editor when it
// is there (the card helpers bring it; waited for at most 2 s), else a textarea over the coloured text.
const CHECK_AFTER_MS = 300;
const editorKind = async () => {
  if (customElements.get("ha-code-editor")) return "ha";
  if (!window.loadCardHelpers) return "plain";
  try { await window.loadCardHelpers?.(); } catch (_e) { return "plain"; }
  await Promise.race([customElements.whenDefined("ha-code-editor"), new Promise((r) => setTimeout(r, 2000))]);
  return customElements.get("ha-code-editor") ? "ha" : "plain";
};
// The tariff's time pickers: Home Assistant's `ha-time-input` is loaded lazily (a row of an input_datetime
// brings it in), so it is asked for the way the code editor is, through the card helpers, and waited for
// at most 2 s. Not there: the browser's own time input. Asked once per page life.
let timeInputLoad = null;
const timeInputReady = () => timeInputLoad || (timeInputLoad = (async () => {
  if (customElements.get("ha-time-input")) return true;
  try {
    const helpers = await window.loadCardHelpers?.();
    helpers?.createRowElement?.({ entity: "input_datetime.roomwise_time_probe" });
  } catch (_e) { return false; }
  await Promise.race([customElements.whenDefined("ha-time-input"), new Promise((r) => setTimeout(r, 2000))]);
  return !!customElements.get("ha-time-input");
})());
// Where completion is offered: after `type:`, `$`, `section:`, `block:`, and at a step's start.
const COMPLETES = /\btype:\s*[^,{}]*$|\$\w*$|\bsection:\s*\w*$|\bblock:\s*\w*$|^\s*-\s*\{?\s*\w*$/;
/** A problem's words with its suggestion bold, as drawn: "Did you mean <b>minutes</b>?". */
const problemWords = (p) => {
  const text = esc(p.text);
  if (!p.suggestion) return text;
  const b = `Did you mean <b style="font-family:Barlow">${esc(p.suggestion)}</b>?`;
  const plain = `Did you mean ${esc(p.suggestion)}?`;
  return text.includes(plain) ? text.replace(plain, b) : `${text} ${b}`;
};
/** A line's HTML with the word a problem quotes (“minuets”) underlined, outside the tags. */
const markBad = (html, word) => {
  if (!word) return html;
  const re = new RegExp(`(^|[^\\w])(${esc(word).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})(?!\\w)`);
  const parts = html.split(/(<[^>]+>)/);
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].startsWith("<") || !re.test(parts[i])) continue;
    parts[i] = parts[i].replace(re, '$1<span class="bad">$2</span>');
    return parts.join("");
  }
  return html;
};

const ARROW = '<span class="arr" aria-hidden="true"><svg width="20" height="12" viewBox="0 0 20 12"><path d="M1 6h15M12 2l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5"></path></svg></span>';

