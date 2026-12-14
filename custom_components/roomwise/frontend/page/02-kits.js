/* ===== phone patterns (shared by all modules) ===== */
@container page (max-width:760px){
 .sl{height:auto;min-height:14px;white-space:normal;flex-wrap:wrap;row-gap:4px}
 .sl .est{line-height:1.4}
 .status{white-space:nowrap}
 .appbar{flex-wrap:nowrap;gap:8px}
 .appname{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
 .appbar .btn{flex:none}
 .row{flex-wrap:wrap}
 .row > .grow{flex:1 1 220px}
 .row.tall:has(> .status.sev){display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;row-gap:6px;align-items:center}
 .row.tall:has(> .status.sev) > .status.sev{grid-column:1;grid-row:1;justify-self:start;min-width:0}
 .row.tall:has(> .status.sev) > .grow{grid-column:1 / -1;grid-row:2}
 .row.tall:has(> .status.sev) > :not(.status):not(.grow){grid-column:2;grid-row:1;justify-self:end}

 .rrow{grid-template-columns:auto auto minmax(0,1fr);row-gap:6px}
 .rrow .name{grid-column:1 / -1;white-space:normal}
 .rrow .status{min-width:0}
}
:host{display:block;height:100%}
.bp{min-height:100%;overflow-x:clip}
.appbar{min-height:calc(56px + env(safe-area-inset-top, 0px));padding-top:env(safe-area-inset-top, 0px)}
main{padding-bottom:calc(40px + env(safe-area-inset-bottom, 0px))}
/* ===== phone header ("Module header" design, as on NSPanel Companion) =====
   On a desk nothing here shows: ☰ is hidden and the save bar sits in the header as it always has. */
.save-bar{display:flex;align-items:center;gap:12px}
.bar-icon,.bar-action > svg{display:none}
@container page (max-width:760px){
 /* One line: ☰ (or ‹ on a sub-page), the name, its status and at most one icon. The actions used
    to share it, and the name was cut down to its first three letters to make room for them. The
    notch's inset goes on top of the 52px, not instead of any of it. */
 .appbar{min-height:calc(52px + env(safe-area-inset-top, 0px));padding:env(safe-area-inset-top, 0px) 8px 0;gap:4px;flex-wrap:nowrap}
 .bar-icon{display:flex;align-items:center;justify-content:center;flex:none;width:44px;height:44px;padding:0;border:0;border-radius:2px;background:transparent;color:var(--ink);cursor:pointer}
 .bar-icon:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
 .appbar .mark{margin-right:6px}
 .appname{font:700 18px/1.2 Barlow;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
 .appbar .status{padding:4px 8px;margin-left:4px}
 /* The header and the tabs stay at the top together: a bar with nothing under it reads as
    detached. 96px plus the notch, always. */
 .chrome{position:sticky;top:0;z-index:10;background:var(--canvas)}
 /* Save and Revert leave the header for the bottom of the screen, and only while there is
    something to save, something just saved or a problem to show. The page keeps room under its
    last row for the bar while it is there. */
 .save-bar{position:fixed;left:0;right:0;bottom:0;z-index:10;gap:8px;padding:10px 16px calc(10px + env(safe-area-inset-bottom, 0px));background:var(--surface);border-top:1px solid var(--line)}
 .save-bar.idle{display:none}
 .save-bar .save-state,.save-bar .save-state.ok,.save-bar button.save-state.bad{display:block;flex:1;min-width:0;max-width:none;font-size:14px;text-align:left;white-space:normal}
 .save-bar .btn{flex:none;height:44px}
 /* A class, not :has(): WebKit left the padding as it was when the bar came and went. */
 .bp.save-room main{padding-bottom:calc(88px + env(safe-area-inset-bottom, 0px))}
 /* A guide or setup: ‹ in the place of ☰, and "UNDERFLOOR HEATING" over the page's name. */
 .appbar > .back{display:none}
 .appbar .crumb{flex-direction:column;align-items:flex-start;gap:2px;min-width:0}
 .appbar .crumb a{font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
 .appbar .crumb .sep{display:none}
 .appbar .crumb .appname{display:block;font:700 18px/1.15 Barlow;max-width:100%}
 /* Set up becomes an icon with its name kept for a screen reader. */
 .bar-action{width:44px;height:44px;padding:0;justify-content:center;flex:none;border:0;background:transparent;color:var(--muted)}
 .bar-action > svg{display:block}
 .bar-label{display:none}
}
/* Roomwise's own, beyond the canvas */
.notice{margin:16px 32px 0;padding:12px 20px;border:1px solid var(--danger);background:var(--danger-wash);font:400 13px/1.5 Barlow}
.stp.s .sb{min-height:28px}
.stp.s input.inp{width:44px}
.tog:disabled{opacity:.45;cursor:default}
.cd-x span{white-space:nowrap}
.cd-x span:last-child{transform:translateX(-100%)}
.picker .seg{flex-wrap:wrap;max-width:100%}
.show-sm{display:none}
textarea.tpl{display:block;width:calc(100% - 32px);min-height:96px;resize:vertical;font:400 14px/1.9 'Roboto Mono',monospace}
.irow .grip[draggable]{cursor:grab}
.irow-ed{padding:4px 16px 16px;background:var(--canvas)}
.say .pop{position:absolute}
.upd{border:0;cursor:pointer}
/* the File tab's editor: the text typed in a see-through textarea over its coloured copy */
.ed .edw{position:relative;display:inline-block;min-width:100%;vertical-align:top}
.ed .edw textarea{position:absolute;inset:0;width:100%;height:100%;margin:0;padding:0;border:0;outline:0;resize:none;overflow:hidden;background:transparent;color:transparent;caret-color:var(--ink);font:inherit;white-space:pre;tab-size:2}
.ed .edw textarea::selection{background:var(--wash);color:transparent}
.ed.ha{display:block;overflow:visible}
.ed.ha .src{padding:0;white-space:normal}
.ac div{cursor:pointer}
/* a pair of numbers under one label: each box has its own small label over it */
.pr{display:flex;flex-direction:column;gap:6px;min-width:0}
.prl{font:400 12px/1 Barlow,sans-serif;color:var(--muted)}
.prc{display:flex;align-items:center;gap:8px}
/* the Words tab's outcome lines: the tags one line each, in one column as wide as the widest */
.band.wl{display:grid;grid-template-columns:max-content minmax(0,1fr) auto}
.band.wl > *{grid-column:1 / -1}
.band.wl > .irow{grid-template-columns:max-content minmax(0,1fr) auto;grid-template-columns:subgrid}
.irow.wl .kw{white-space:nowrap;padding:0 10px}
.irow.wl .nm{font-weight:400}
@container page (max-width:760px){.notice{margin:12px 16px 0}
 .show-sm{display:flex}
 /* the canvas's three-column forms (time of day, brightness) are one column on a phone, as every form is */
 .form[style*="repeat(3"],.form[style*="repeat(2"]{grid-template-columns:minmax(0,1fr)!important}}
`;

/** The phone header's icons: stroke glyphs that take the text colour (the same as NSPanel Companion's). */
const BAR_ICONS = {
  menu: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  back: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
  setup: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
};

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---- Settings kit, shared by the Boiler and Underfloor heating pages -------------------------
const LOST = "Lost the connection to Home Assistant, reconnecting…";
// Home Assistant rejects in several shapes: {code, message}, {error: {code, message}}, a number.
const errText = (err) => {
  if (err == null) return "Something went wrong.";
  if (typeof err === "string") return err;
  const msg = err.message || err.error?.message || "";
  if (err === 3 || err.code === 3 || err.error?.code === 3 || /connection lost/i.test(msg)) return LOST;
  return msg || (typeof err.code === "string" ? err.code : "") || "Home Assistant refused the request.";
};
const errCode = (err) => (typeof err?.code === "string" ? err.code : typeof err?.error?.code === "string" ? err.error.code : "");
// Unsaved changes = leaves of the draft that differ from what is saved; changing one back makes it 0.
const countDiff = (a, b) => {
  if (a === b) return 0;
  const oa = a !== null && typeof a === "object", ob = b !== null && typeof b === "object";
  if (!oa || !ob) return (a ?? null) === (b ?? null) || (a != null && b != null && Number(a) === Number(b) && !isNaN(Number(a))) ? 0 : 1;
  if (Array.isArray(a) || Array.isArray(b)) return JSON.stringify(a) === JSON.stringify(b) ? 0 : 1;
  let n = 0;
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) n += countDiff(a[k], b[k]);
  return n;
};
const TABS = { now: "Now", history: "History", settings: "Settings" };
const tabFromHash = () => TABS[(location.hash || "").slice(1).toLowerCase()] || null;
// − / + around a number input. step, min and max are in the units shown.
const stepperHtml = (inputHtml, { min = null, max = null, value = null, err = "" } = {}) => {
  const v = value === "" || value == null ? null : Number(value);
  return `<span class="stp${err ? " err" : ""}"><button type="button" class="sb" data-sb="-1" aria-label="Less"${v != null && min != null && v <= min ? " disabled" : ""}>−</button>${inputHtml}<button type="button" class="sb" data-sb="1" aria-label="More"${v != null && max != null && v >= max ? " disabled" : ""}>+</button></span>`;
};
const ferrHtml = (err) => (err ? `<span class="ferr" role="alert">${esc(err)}</span>` : "");
const f1 = (v) => (v == null ? "—" : Number(v).toFixed(1));
const hhmm = (t) => {
  const d = new Date(t * 1000);
  return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
};
const ago = (t) => {
  if (t == null) return "never";
  const s = Math.max(0, Math.round(Date.now() / 1000 - t));
  return s < 90 ? s + " s ago" : Math.round(s / 60) + " min ago";
};
const SEV = { critical: ["status sev critical", "Critical"], warning: ["status sev waiting", "Warning"], info: ["status sev offline", "Info"] };
// Calendar days as local ISO strings ("2026-11-28"); noon avoids DST edges.
const isoOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const dOf = (iso) => new Date(iso + "T12:00");
const addDays = (iso, n) => { const d = dOf(iso); d.setDate(d.getDate() + n); return isoOf(d); };
const addMonths = (iso, n) => { const d = dOf(iso); d.setDate(1); d.setMonth(d.getMonth() + n); return isoOf(d); };
const monthEnd = (iso) => { const d = dOf(iso); d.setMonth(d.getMonth() + 1, 0); return isoOf(d); };
const daysIn = (a, b) => Math.round((dOf(b) - dOf(a)) / 86400000) + 1;
const MON = (iso) => dOf(iso).toLocaleDateString([], { month: "short" });
const dayMon = (iso) => `${dOf(iso).getDate()} ${MON(iso)}`;
const monthName = (iso, withYear) => dOf(iso).toLocaleDateString([], withYear ? { month: "long", year: "numeric" } : { month: "long" });
const fmtRange = (a, b) => {
  if (a === b) return dayMon(a);
  const thisYear = String(new Date().getFullYear());
  if (a.endsWith("-01") && b === monthEnd(a)) return monthName(a, !a.startsWith(thisYear));
  if (a.slice(0, 7) === b.slice(0, 7)) return `${dOf(a).getDate()} – ${dayMon(b)}`;
  return `${dayMon(a)} – ${dayMon(b)}`;
};
const minIso = (a, b) => (a < b ? a : b);
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "Thu 12 Nov" */
const dayLabel = (d) => `${DAYS[d.getDay()]} ${d.getDate()} ${MONTHS[d.getMonth()]}`;
/** "Thu 27 Nov 2025": with the year when it is not this one, for the moment compared with. */
const dayLabelY = (d) => `${dayLabel(d)}${d.getFullYear() !== new Date().getFullYear() ? ` ${d.getFullYear()}` : ""}`;
/** Epoch seconds of a wall-clock moment in a time zone (Home Assistant's), not the browser's. */
const zoneFull = {};
const zonedEpoch = (y, mo, d, h, tz) => {
  const want = Date.UTC(y, mo - 1, d, h);
  try {
    const f = (zoneFull[tz || ""] ||= new Intl.DateTimeFormat("en-US", { timeZone: tz || undefined, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }));
    let t = want;
    // The zone's offset at that moment, found by asking what its clock says; twice covers a DST edge.
    for (let i = 0; i < 3; i++) {
      const p = Object.fromEntries(f.formatToParts(new Date(t)).map((x) => [x.type, x.value]));
      const wall = Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day), Number(p.hour) % 24, Number(p.minute), Number(p.second));
      if (!Number.isFinite(wall)) throw new Error("unreadable");
      if (wall === want) break;
      t += want - wall;
    }
    return t / 1000;
  } catch (_e) {
    return new Date(y, mo - 1, d, h).getTime() / 1000;
  }
};
/** Today (or another moment) as YYYY-MM-DD in a time zone. */
const isoDayIn = (d, tz) => {
  try { return new Intl.DateTimeFormat("en-CA", { timeZone: tz || undefined, year: "numeric", month: "2-digit", day: "2-digit" }).format(d); } catch (_e) { return isoOf(d); }
};
/** A YYYY-MM-DD day at an hour in a time zone, in seconds. */
const dayAt = (iso, hour, tz) => { const [y, m, d] = String(iso).split("-").map(Number); return zonedEpoch(y, m, d, hour, tz); };
const maxIso = (a, b) => (a > b ? a : b);

// Make `target`'s children look like `source`'s, touching only what differs.
// Nodes are matched by position; a focused input keeps what is being typed.
function morphChildren(target, source) {
  const a = Array.from(target.childNodes);
  const b = Array.from(source.childNodes);
  for (let i = 0; i < b.length; i++) {
    if (!a[i]) { target.appendChild(b[i].cloneNode(true)); continue; }
    morphNode(a[i], b[i]);
  }
  for (let i = a.length - 1; i >= b.length; i--) target.removeChild(a[i]);
}

function morphNode(old, fresh) {
  if (old.nodeType !== fresh.nodeType || old.nodeName !== fresh.nodeName) {
    old.replaceWith(fresh.cloneNode(true));
    return;
  }
  if (old.nodeType === Node.TEXT_NODE || old.nodeType === Node.COMMENT_NODE) {
    if (old.nodeValue !== fresh.nodeValue) old.nodeValue = fresh.nodeValue;
    return;
  }
  if (old.nodeType !== Node.ELEMENT_NODE) return;
  if (old.tagName === "HA-CODE-EDITOR") return;   // its own editor lives inside; the page sets its value
  const focused = old === old.getRootNode().activeElement && (old.tagName === "INPUT" || old.tagName === "SELECT");
  for (const { name } of Array.from(old.attributes)) if (!fresh.hasAttribute(name)) old.removeAttribute(name);
  for (const { name, value } of Array.from(fresh.attributes)) {
    if (focused && name === "value") continue;
    if (old.getAttribute(name) !== value) old.setAttribute(name, value);
  }
  if (old.tagName === "INPUT" && !focused) {
    if (old.type === "checkbox") old.checked = fresh.hasAttribute("checked");
    else if (fresh.hasAttribute("value") && old.value !== fresh.getAttribute("value")) old.value = fresh.getAttribute("value");
  }
  if (old.tagName === "STYLE") {
    if (old.textContent !== fresh.textContent) old.textContent = fresh.textContent;
    return;
  }
  morphChildren(old, fresh);
}

