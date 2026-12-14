class RoomwisePage extends HTMLElement {
  constructor() {
    super();
    this._root = this.attachShadow({ mode: "open" });
    // area / run / view: the Automations filters; open: the row opened in place; ask: a switch
    // waiting for "turn the old one off" ({ id, mode: "on" | "off" }); qv: a quick stepper's value
    // sent and not yet back.
    // parea: New automation's area (an area id, null for House, undefined until picked)
    this._s = { route: routeOf(location.hash), area: "All", run: false, view: "List", open: null, ask: null, busy: null, qv: {}, parea: undefined };
    this._data = null;
    this._details = {};
    // Activity: which entries (all: Everything), what came back, the line opened for why, how many days show
    this._act = { all: false, data: null, sel: null, shown: 2 };
    // What the screens load once: the recipe tiles, a picker's candidates by role, house/get.
    this._recipes = null;
    this._book = null;
    // Import: which list, what came back, the ticked ones, the rows whose preview is open
    this._imp = { show: "new", data: null, sel: new Set(), open: new Set(), busy: false };
    // Recipes: the update panel open (its recipe id and what recipe/get said), "+ New recipe"'s form
    this._rec = { upd: null, update: null, add: null, rm: null };
    // Blocks: the same, for My blocks and the Library
    this._blk = { upd: null, update: null, add: null, rm: null };
    this._blocks = null;
    // The recipe on show (#r/<id>/<tab>): what recipe/get said, the model its tabs edit, the text it dumps to
    this._rc = null;
    this._cand = {};
    this._house = null;
    // The draft being edited ("a:<id>", "new:<recipe>" or "house"), an open picker or dropdown.
    this._editFor = null;
    this._pick = null;
    this._dd = null;
    // Click handlers made while drawing: data-act="fn" data-v="<index>".
    this._fns = [];
    this._settings = null;
    this._draft = null;
    this._error = null;
    this._fieldErr = null;
    this._root.addEventListener("click", (e) => {
      const sb = e.target.closest(".sb[data-sb]");
      if (sb) { if (e.detail === 0) this._stepBy(sb, Number(sb.dataset.sb)); return; }
      const ec = this._edc();
      if (ec?.ed?.ac && e.target.closest?.("[data-redit]")) { ec.ed.ac = null; this._render(); }
      this._click(e);
    });
    this._root.addEventListener("pointerdown", (e) => { if (e.target.closest(".sb[data-sb]")) this._holdStart(e); });
    for (const ev of ["pointerup", "pointercancel", "pointerleave"]) this._root.addEventListener(ev, () => this._holdStop());
    // a role=button (a curtain chip, a step chip, a click row) works from the keyboard too
    this._root.addEventListener("keydown", (e) => {
      if ((e.key === "Enter" || e.key === " ") && e.target?.matches?.('[role="button"][data-act]')) { e.preventDefault(); e.target.click(); }
    });
    // the File tab's editor: its suggestions take ↑ ↓ Enter Escape before the editor does
    this._root.addEventListener("keydown", (e) => this._edKey(e), true);
    this._root.addEventListener("value-changed", (e) => {
      if (e.target?.matches?.("ha-time-input[data-zt]")) this._zoneTime(e.target.dataset.zt, e.detail?.value ?? e.target.value ?? "");
      if (e.target?.matches?.("ha-code-editor[data-redit]")) this._edInput(e.detail?.value ?? e.target.value ?? "");
    });
    this._root.addEventListener("input", (e) => this._input(e));
    this._root.addEventListener("change", (e) => this._input(e));
    // Steps: a row dragged by its grip ⋮⋮ (a desk; on a phone ↑ ↓ move it)
    this._root.addEventListener("dragstart", (e) => {
      const grip = e.target.closest?.(".grip[draggable]");
      if (!grip) return;
      this._dragKey = grip.closest(".rwr, .irow").dataset.step;
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", this._dragKey);
    });
    this._root.addEventListener("dragover", (e) => { if (this._dragKey && e.target.closest?.(".rwr[data-step], .irow[data-step]")) e.preventDefault(); });
    this._root.addEventListener("drop", (e) => {
      const row = e.target.closest?.(".rwr[data-step], .irow[data-step]");
      if (!row || !this._dragKey) return;
      e.preventDefault();
      if (row.classList.contains("irow")) this._dropInput(this._dragKey, row.dataset.step);
      else if (this._s.route.top === "Recipe") this._rcOp({ op: "place", row_id: this._dragKey, before: row.dataset.step });
      else this._dropStep(this._dragKey, row.dataset.step);
      this._dragKey = null;
    });
    this._root.addEventListener("dragend", () => { this._dragKey = null; });
    this._onNav = () => this._follow();
  }

  set hass(value) {
    const first = !this._hass;
    this._hass = value;
    if (first && this.isConnected) this._connect();
  }

  get hass() {
    return this._hass;
  }

  set narrow(_v) {}
  set route(_v) {}
  set panel(_v) {}

  connectedCallback() {
    installFonts();
    window.addEventListener("hashchange", this._onNav);
    window.addEventListener("popstate", this._onNav);
    this._s.route = routeOf(location.hash);
    if (this._hass) this._connect();
    this._render();
  }

  disconnectedCallback() {
    window.removeEventListener("hashchange", this._onNav);
    window.removeEventListener("popstate", this._onNav);
    this._holdStop();
    clearTimeout(this._retry);
    clearTimeout(this._detailSoon);
    this._detailSoon = null;
    clearTimeout(this._actSoon);
    this._actSoon = null;
    this._moreSeen?.disconnect();
    this._moreAt = null;
    this._stopListen?.();
    if (this._unsub) this._unsub.then((u) => u()).catch(() => {});
    this._unsub = null;
    if (this._onReady) this._hass?.connection?.removeEventListener?.("ready", this._onReady);
    this._onReady = null;
  }

  _connect() {
    if (this._unsub) return;
    // Home Assistant back after a restart or a lost connection: subscribe again, read the screen again.
    if (!this._onReady) {
      this._onReady = () => this._reconnect();
      this._hass.connection.addEventListener?.("ready", this._onReady);
    }
    this._unsub = this._hass.connection.subscribeMessage((data) => {
      // Roomwise is unloading: its last word. Ask again in a while, as when it wasn't loaded.
      if (data && data.closed) { this._reconnect(UNLOADED, 5000); return; }
      this._data = data;
      this._settle();
      if (this._error === LOST || this._error === UNLOADED) this._error = null;
      this._refreshDetail();
      this._refreshActivity();
      if (!this._editing()) this._render();
    }, { type: "roomwise/subscribe" });
    this._unsub.catch((err) => {
      // Not loaded (yet, or reloading): ask again in a while.
      this._unsub = null;
      this._error = errCode(err) === "not_loaded" ? UNLOADED : errText(err);
      this._render();
      this._retry = setTimeout(() => this._connect(), 5000);
    });
    this._loadRoute();
  }

  /** The subscription is over (Roomwise unloaded, or Home Assistant reconnected): drop it, forget
   * what was read, and subscribe again (after `wait` ms; at once when the connection is back). */
  _reconnect(error = null, wait = 0) {
    const old = this._unsub;
    this._unsub = null;
    if (old) old.then((u) => u()).catch(() => {});
    this._stopListen?.();
    this._details = {};
    this._house = null;
    if (error) this._error = error;
    clearTimeout(this._retry);
    this._render();
    if (!this.isConnected) return;
    if (wait) this._retry = setTimeout(() => this._connect(), wait); else this._connect();
  }

  /** What the screen just opened needs that the subscription doesn't carry. */
  _loadRoute() {
    const r = this._s.route;
    if (!this._hass) return;
    if (r.aid != null) { this._loadDetail(); if (r.part === "YAML") this._loadYaml(); if (r.part === "Steps") this._candidates("presence"); if (r.part === "Settings") { this._loadAreas(); if (!this._house) this._loadHouse(); } }
    if (r.top === "New") { this._loadRecipes(); this._loadAreas(); }
    if (r.top === "Import") { this._loadRecipes(); this._loadImport(); }
    if (r.top === "Recipes") this._loadRecipes(true);
    if (r.top === "Recipe" && (this._rc?.rid !== r.rid || this._rc.kind === "block")) this._loadRecipe(r.rid);
    if (r.top === "Blocks") this._loadBlocks(true);
    if (r.top === "Recipe" && r.tab === "Steps") this._loadBlocks();
    if (r.top === "Block" && (this._rc?.rid !== r.rid || this._rc.kind !== "block")) this._loadBlock(r.rid);
    if (r.top === "Settings" && r.aid == null) { this._loadHouse(); this._loadHouseMore(); }
    if (r.top === "Activity" && r.aid == null) { this._act.shown = 2; this._loadActivity(); }
  }

  /** The last 14 days of activity (what Roomwise keeps); the page shows them a few days at a time. */
  async _loadActivity() {
    const all = this._act.all;
    const res = await this._ws({ type: "roomwise/activity", everything: all });
    if (res && this._act.all === all) { this._act.data = { days: res.days || [], foot: res.foot || "" }; this._render(); }
  }

  /** My recipes, the Library and the New automation tiles (read once; `again`: read them again). */
  async _loadRecipes(again = false) {
    if (this._recipes && !again) return;
    const res = await this._ws({ type: "roomwise/recipes" });
    if (res) { this._recipes = res.tiles || []; this._book = { mine: res.mine || [], library: res.library || [] }; this._render(); }
  }

  /** Import from Home Assistant: the list ("new": not in Roomwise yet, "all"). */
  async _loadImport() {
    const show = this._imp.show;
    this._imp.data = null;
    this._render();
    const res = await this._ws({ type: "roomwise/import/list", show });
    if (res && this._imp.show === show) { this._imp.data = res; this._render(); }
  }

  async _loadAreas() {
    if (this._cand.light) return;
    const res = await this._ws({ type: "roomwise/candidates", role: "light" });
    if (res) { this._cand.light = res; this._render(); }
  }

  async _loadHouse() {
    const res = await this._ws({ type: "roomwise/house/get" });
    if (res) { this._house = res; this._render(); }
  }

  /** The candidates a picker offers, by role (loaded once). */
  async _candidates(role) {
    if (this._cand[role]) return this._cand[role];
    const res = await this._ws({ type: "roomwise/candidates", role });
    if (res) { this._cand[role] = res; this._render(); }
    return res;
  }

  /** New data pushed: an automation's own screen follows it (a second later, at most once a second). */
  _refreshDetail() {
    const r = this._s.route;
    if (r.aid == null || r.part === "Settings" || r.part === "Steps" || this._detailSoon) return;
    this._detailSoon = setTimeout(() => { this._detailSoon = null; this._loadDetail(); }, 1000);
  }

  /** New data pushed while Activity shows: read it again (a few seconds later, at most that often). */
  _refreshActivity() {
    const r = this._s.route;
    if (r.top !== "Activity" || r.aid != null || this._actSoon) return;
    this._actSoon = setTimeout(() => { this._actSoon = null; this._loadActivity(); }, 5000);
  }

  async _loadDetail() {
    const id = this._s.route.aid;
    if (id == null || !this._hass) return;
    try {
      this._details[id] = await this._hass.callWS({ type: "roomwise/automation/get", automation_id: id });
    } catch (err) {
      this._error = errCode(err) === "not_found" ? "This automation is gone." : errText(err);
    }
    this._render();
  }

  _editing() {
    const a = this._root.activeElement;
    return a && (a.tagName === "INPUT" || a.tagName === "SELECT") && !a.readOnly;
  }

  _set(patch) {
    Object.assign(this._s, patch);
    this._render();
  }

  // ---- where the page is: the hash, so the phone's back goes back a screen ----------------------

  _go(hash) {
    if (location.hash !== hash) {
      try { history.pushState(history.state, "", location.pathname + location.search + hash); } catch (_e) { location.hash = hash; return; }
    }
    this._follow();
  }

  _follow() {
    const r = routeOf(location.hash);
    const was = this._s.route;
    if (r.top === was.top && r.aid === was.aid && r.part === was.part && r.recipe === was.recipe && r.rid === was.rid && r.tab === was.tab) {
      // Settings › a section: the same screen, scrolled to it
      if (r.anchor !== was.anchor) { was.anchor = r.anchor; this._scrolledTo = null; this._render(); }
      return;
    }
    // a recipe left with nothing unsaved is read again when next opened: it may change meanwhile
    // (Take it, Make it a setting, an edit in another editor), and a Save from a stale copy would undo that
    if ((was.top === "Recipe" || was.top === "Block") && (r.top !== was.top || r.rid !== was.rid) && !this._rcDirty()) this._rc = null;
    if (this._ay && (r.aid !== was.aid || r.part !== "YAML")) this._ay = null;
    if (r.top !== "New") this._folNew = null;
    this._fol = null;
    this._s.route = r;
    this._s.ask = null;
    this._saveAsk = null;
    this._error = null;
    this._pick = null;
    this._dd = null;
    this._confirmDel = false;
    // Settings and Steps are drafted from a fresh read only: a cached detail may predate a quick
    // change, another tab's save, or Steps saved here, and a draft made from it would save over them.
    if (r.aid != null && (r.part === "Settings" || r.part === "Steps")) delete this._details[r.aid];
    this._loadRoute();
    this._render();
    this.scrollTop = 0;
    this._root.querySelector("main")?.scrollIntoView?.({ block: "start" });
  }

  async _ws(msg) {
    try {
      this._error = null;
      return await this._hass.callWS(msg);
    } catch (err) {
      this._error = errText(err);
      this._render();
      return null;
    }
  }

  _input(e) {
    const el = e.target;
    if (el?.dataset?.eng) { if (e.type === "change") this._engineNum(el.dataset.eng, el.value); return; }
    if (el?.dataset?.zt && this._zed && el.tagName === "INPUT") { if (e.type === "change") this._zoneTime(el.dataset.zt, el.value); return; }
    if (el?.dataset?.zed && this._zed) {
      this._zed[el.dataset.zed] = el.value;
      if (e.type === "change") { this._render(); if (el.dataset.zed === "name") this._zoneOverlaps(); }
      return;
    }
    if (el?.dataset?.hname !== undefined) { if (e.type === "change") this._renameName(el.dataset.hname, el.value); return; }
    if (el?.dataset?.hid !== undefined) { if (e.type === "change") this._renameId(el.dataset.hid, el.value.trim()); return; }
    if (el?.dataset?.mk && this._mk) { this._mk[el.dataset.mk] = el.value; return; }
    if (el?.dataset?.mkset !== undefined && this._mk) { if (e.type === "change") { this._mk.setting = el.checked; this._render(); } return; }
    if (el?.dataset?.redit !== undefined && el.tagName === "TEXTAREA") { if (e.type === "input") this._edInput(el.value); return; }
    if (el?.dataset?.pickq !== undefined) { if (this._pick) { this._pick.q = el.value; this._render(); } return; }
    if (el?.dataset?.rname !== undefined) { if (this._rec.add) this._rec.add.name = el.value; return; }
    if (el?.dataset?.bname !== undefined) { if (this._blk.add) this._blk.add.name = el.value; return; }
    if (el?.dataset?.rin || el?.dataset?.rtpl || el?.dataset?.rsec || el?.dataset?.rfix !== undefined) { this._recipeInput(e); return; }
    if (!this._draft || !el?.dataset?.field) return;
    const path = el.dataset.field;
    let v;
    if (el.dataset.text !== undefined || el.type === "time") {
      v = el.value;
    } else {
      const raw = el.value.trim().replace(",", ".");
      if (raw === "") { v = el.dataset.nullable ? null : undefined; } else {
        v = Number(raw) * Number(el.dataset.scale || 1);
        if (!Number.isFinite(v)) v = undefined;
        else v = el.dataset.int ? Math.round(v) : Math.round(v * 1000) / 1000;
      }
      if (v === undefined) { this._refreshSaveBar(); return; }
    }
    // a value that follows the house becomes its own as a whole (a map, a start) on the first change
    if (el.dataset.seed && getAt(this._draft, el.dataset.seed) == null) setAt(this._draft, el.dataset.seed, JSON.parse(el.dataset.seedv));
    setAt(this._draft, path, v);
    if (this._fieldErr && this._fieldErr.field === path) this._fieldErr = null;
    if (this._stepsDraft()) this._previewSteps();
    // While typing only the save bar follows; a stepper or leaving the field redraws what depends on it.
    if (e.type === "change") this._render(); else this._refreshSaveBar();
  }

  /** A click handler made while drawing, as attributes for its button. */
  _on(f) {
    this._fns.push(f);
    return `data-act="fn" data-v="${this._fns.length - 1}"`;
  }

  // ---- events ---------------------------------------------------------------------------------

  _click(e) {
    const el = e.target.closest("[data-act]");
    if (!el || el.disabled) return;
    const act = el.dataset.act;
    const v = el.dataset.v;
    if (act === "ha-menu") { this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })); return; }
    if (act === "fn") { const f = this._fns[Number(v)]; if (f) f(el); return; }
    if (act === "save") { this._save(); return; }
    if (act === "revert") { this._revert(); return; }
    if (act === "go") this._go(v);
    else if (act === "goto-err") this._gotoErr();
    else if (act === "area") this._set({ area: v, open: null, ask: null });
    else if (act === "run") this._set({ run: !this._s.run, open: null, ask: null });
    else if (act === "view") this._set({ view: v, ask: null });
    else if (act === "expand") this._set({ open: this._s.open === v ? null : v });
    else if (act === "tog") this._toggle(v);
    else if (act === "ask-no") this._set({ ask: null });
    else if (act === "ask-yes") { const a = this._s.ask; if (a) this._switch(a.id, a.mode === "on", true); }
    else if (act === "ask-keep") { const a = this._s.ask; if (a) this._switch(a.id, false, false); }
    else if (act === "q") { const [id, field, dir] = v.split("|"); this._quickStep(id, field, Number(dir)); }
  }

  // ---- settings kit: save bar, steppers, field errors, tab in the address ----------------------

  _dirty() {
    return this._draft && this._settings ? countDiff(this._draft, this._settings) : 0;
  }

  _saveBar() {
    const n = this._dirty();
    const fe = this._fieldErr;
    const saved = this._savedAt && Date.now() - this._savedAt < 3000 && !n;
    const state = fe ? `<button type="button" class="save-state bad" id="save-state" data-act="goto-err">1 problem — ${esc(fe.msg)}</button>`
      : `<span class="save-state${n ? " dirty" : saved ? " ok" : ""}" id="save-state">${n ? `${n} unsaved change${n === 1 ? "" : "s"}` : saved ? "✓ Saved" : "No unsaved changes"}</span>`;
    const off = n ? "" : " disabled";
    // On a phone the bar sits at the bottom of the screen and is there only when it has something
    // to say: a change, a fresh ✓ or a problem. On a desk it stays in the header as it always was.
    const idle = !n && !saved && !fe;
    // The page keeps room under its last row while the bar is up; _render reads this for .bp.
    this._saveRoom = !idle;
    return `<div class="save-bar${idle ? " idle" : ""}">${state}<button class="btn quiet" id="revert-btn" data-act="revert"${off}>Revert</button><button class="btn primary" id="save-btn" data-act="save"${off}>Save</button></div>`;
  }

  _refreshSaveBar() {
    // While typing: patch the count and the buttons only, so the focused field is left alone.
    const st = this._root.getElementById("save-state");
    if (!st || this._fieldErr) return;
    const n = this._dirty();
    st.textContent = n ? `${n} unsaved change${n === 1 ? "" : "s"}` : "No unsaved changes";
    st.className = "save-state" + (n ? " dirty" : "");
    for (const id of ["revert-btn", "save-btn"]) { const b = this._root.getElementById(id); if (b) b.disabled = !n; }
    // Typing a change brings the phone's bottom bar up, and typing it back out puts the bar away:
    // this path never re-renders, so the bar would otherwise stay as the last render left it.
    st.closest(".save-bar")?.classList.toggle("idle", !n);
    st.closest(".bp")?.classList.toggle("save-room", !!n);
  }

  _fieldErrFor(field) {
    return this._fieldErr && this._fieldErr.field === field ? this._fieldErr.msg : "";
  }

  _gotoErr() {
    const fe = this._fieldErr;
    if (!fe) return;
    const el = this._root.querySelector(`[data-field="${CSS.escape(fe.field)}"]`);
    (el?.closest(".field, .row, td, div") || this._root.querySelector(".notice.error"))?.scrollIntoView({ block: "center", behavior: "smooth" });
    if (el) setTimeout(() => el.focus({ preventScroll: true }), 300);
  }

  _checkLimits() {
    // The page knows each field's limits; refuse before asking the server, at the field.
    for (const el of this._root.querySelectorAll("input[data-field]")) {
      const raw = el.value.trim();
      if (raw === "" && el.dataset.nullable) continue;
      const v = Number(raw), min = el.getAttribute("min"), max = el.getAttribute("max");
      const label = el.getAttribute("aria-label") || "This value";
      if (raw === "" || !Number.isFinite(v)) {
        if (el.getAttribute("inputmode") === "decimal" || el.type === "number") return { field: el.dataset.field, msg: `${label}: enter a number` };
        continue;
      }
      if ((min !== null && v < Number(min)) || (max !== null && v > Number(max))) {
        return { field: el.dataset.field, msg: `${label}: ${min !== null && max !== null ? `${min}–${max}` : min !== null ? `at least ${min}` : `at most ${max}`}` };
      }
    }
    return null;
  }

  _refused(err) {
    const code = errCode(err);
    if (code.startsWith("invalid:")) {
      this._fieldErr = { field: code.slice(8), msg: errText(err) };
      this._error = null;
      this._openFieldFor?.(this._fieldErr.field);
    } else {
      this._error = errText(err);
    }
    this._render();
    requestAnimationFrame(() => this._gotoErr());
  }

  _stepBy(btn, dir) {
    const input = btn.parentElement.querySelector("input");
    if (!input || input.disabled) return;
    const step = Number(input.getAttribute("step")) || 1;
    const min = input.getAttribute("min"), max = input.getAttribute("max");
    const cur = input.value.trim() === "" ? (min !== null ? Number(min) : 0) : Number(input.value);
    if (!Number.isFinite(cur)) return;
    const dec = (String(step).split(".")[1] || "").length;
    let v = Math.round((cur + dir * step) / step) * step;
    if (min !== null) v = Math.max(v, Number(min));
    if (max !== null) v = Math.min(v, Number(max));
    input.value = v.toFixed(dec);
    this._input({ target: input, type: "change" });
  }

  _holdStart(e) {
    const btn = e.target.closest(".sb");
    if (!btn || btn.disabled) return;
    e.preventDefault();
    const dir = Number(btn.dataset.sb);
    this._holdStop();
    this._stepBy(btn, dir);
    this._hold = setTimeout(() => { this._hold = setInterval(() => {
      const again = this._root.contains(btn) ? btn : null;
      if (!again || again.disabled) return this._holdStop();
      this._stepBy(again, dir);
    }, 90); }, 450);
  }

  _holdStop() {
    if (this._hold) { clearTimeout(this._hold); clearInterval(this._hold); this._hold = null; }
  }

  // ---- shared pieces --------------------------------------------------------------------------

  _cards() {
    return (this._data?.areas || []).flatMap((g) => g.cards);
  }

  _card(id) {
    return this._cards().find((c) => c.id === id) || null;
  }

  // ---- render ---------------------------------------------------------------------------------

  _render() {
    this._fns = [];
    this._ensureDraft();
    // The header is drawn first: its save bar says whether the page needs room for it at the bottom.
    this._saveRoom = false;
    const chrome = `<div class="chrome">${this._appbar()}${this._tabs()}</div>`;
    const body = this._data ? this._body() : this._error ? "" : `<main><div class="quiet-line">Connecting to Roomwise…</div></main>`;
    const html = `<style>${STYLES}</style><div class="rw bp${this._saveRoom ? " save-room" : ""}">${chrome}${
      this._error ? `<div class="notice error" role="alert">${esc(this._error)}</div>` : ""}${body}</div>`;
    if (html === this._html) return;
    this._html = html;
    if (!this._root.firstChild) {
      this._root.innerHTML = html;
    } else {
      // Patch in place: only what changed is touched, so the page never jumps to the top and no
      // control is swapped under a finger mid-tap.
      const next = document.createElement("template");
      next.innerHTML = html;
      morphChildren(this._root, next.content);
    }
    this._watchMore();
    this._edMount();
    this._timeMount();
    this._placePops();
    if (this._held().length) for (const b of this._root.querySelectorAll("#save-btn")) b.disabled = true;  // following again: Save waits for what the steps didn't say
    this._scrollToAnchor();
  }

  /** Activity: when the end of the shown days scrolls into sight, two more days show. */
  _watchMore() {
    const end = this._root.querySelector("[data-more]");
    if (end === this._moreAt) return;
    this._moreSeen?.disconnect();
    this._moreAt = end;
    if (!end || typeof IntersectionObserver === "undefined") return;
    this._moreSeen = new IntersectionObserver((seen) => {
      if (seen.some((x) => x.isIntersecting)) { this._act.shown += 2; this._render(); }
    }, { rootMargin: "400px" });
    this._moreSeen.observe(end);
  }

  _appbar() {
    const r = this._s.route;
    const draft = r.top === "New" && !!r.recipe;
    const under = r.top === "Import" || r.top === "Recipes" || r.top === "Blocks";
    const recipe = r.top === "Recipe" || r.top === "Block";
    const block = r.top === "Block";
    const inside = r.aid != null || draft || under || recipe;
    const name = recipe ? (this._rc?.model?.name || r.rid) : under ? UNDER_AUTOMATIONS[r.top] : draft ? (this._draft?.name || this._recipeName(r.recipe)) : this._card(r.aid)?.name || this._details[r.aid]?.name || "";
    // ☰ shows only on a phone, where Home Assistant hides its own header; inside an automation ‹
    // takes its place and goes back to the list (from a new one's draft, back to the recipes).
    const lead = recipe ? `<button type="button" class="bar-icon" data-act="go" data-v="${block ? "#blocks" : "#recipes"}" aria-label="Back to ${block ? "Blocks" : "Recipes"}">${BAR_ICONS.back}</button>`
      : inside
      ? `<button type="button" class="bar-icon" data-act="go" data-v="${draft ? "#new" : "#automations"}" aria-label="${draft ? "Back to New automation" : "Back to Automations"}">${BAR_ICONS.back}</button>`
      : `<button type="button" class="bar-icon" data-act="ha-menu" aria-label="Open Home Assistant menu">${BAR_ICONS.menu}</button>`;
    const title = recipe ? `<div class="crumb"><button type="button" data-act="go" data-v="${block ? "#blocks" : "#recipes"}">${block ? "Blocks" : "Recipes"}</button><span class="sep">/</span><span class="appname">${esc(name)}</span></div>`
      : inside
      ? `<div class="crumb"><button type="button" data-act="go" data-v="#automations">Automations</button><span class="sep">/</span><span class="appname">${esc(name)}</span></div>`
      : `<div class="appname">Roomwise</div>`;
    const editing = draft ? true : inside ? r.part === "Settings" || r.part === "Steps" : r.top === "Settings";
    const right = recipe ? this._recipeSaveBar() : editing ? this._saveBar()
      : !inside && r.top === "Automations" ? `<button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#import">Import from Home Assistant</button><button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#recipes">Recipes</button><button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#blocks">Blocks</button><button type="button" class="btn sm" data-act="go" data-v="#new">New automation</button>` : "";
    return `<div class="appbar">${lead}<span class="mark"></span>${title}<span class="small hide-sm">${esc(this._data?.period_word || "")}</span><span class="spacer"></span>${right}</div>`;
  }

  _tabs() {
    const r = this._s.route;
    const tab = (label, hash, on) => `<button class="${on ? "active" : ""}" role="tab" aria-selected="${on}" data-act="go" data-v="${esc(hash)}">${label}</button>`;
    if (r.aid != null) {
      const stairs = !!(this._card(r.aid)?.has_trips ?? this._details[r.aid]?.has_trips);
      const list = [...["Now", "Settings", "Steps", "YAML"], ...(stairs ? ["Trips"] : [])];
      return `<div class="tabs" role="tablist">${list.map((p) => tab(p, hashOf({ aid: r.aid, part: p }), p === r.part)).join("")}</div>`;
    }
    if (r.top === "Recipe") {
      return `<div class="tabs" role="tablist">${["Settings", "Steps", "Words", "File"].map((t) => tab(t, hashOf({ rid: r.rid, tab: t }), t === r.tab)).join("")}</div>`;
    }
    if (r.top === "Block") {
      const second = this._rc?.kind === "block" && this._rc.model?.kind === "states" ? "States" : "Steps";
      return `<div class="tabs" role="tablist">${["Settings", second, "File"].map((t) => tab(t, hashOf({ rid: r.rid, tab: t, block: true }), t === r.tab)).join("")}</div>`;
    }
    const cur = UNDER_AUTOMATIONS[r.top] ? "Automations" : r.top;
    return `<div class="tabs" role="tablist">${["Now", "Automations", "Activity", "Settings"].map((t) => tab(t, TOP_HASH[t], t === cur)).join("")}</div>`;
  }

  _body() {
    const r = this._s.route;
    if (r.aid != null) return this._automationScreen();
    if (r.top === "Now") return this._now();
    if (r.top === "Automations") return this._automations();
    if (r.top === "New") return r.recipe === "steps" ? this._stepsScreen(null) : r.recipe ? this._draftScreen() : this._newPick();
    if (r.top === "Settings") return this._houseSettings();
    if (r.top === "Import") return this._importScreen();
    if (r.top === "Recipes") return this._recipesScreen();
    if (r.top === "Recipe") return this._recipeScreen();
    if (r.top === "Blocks") return this._blocksScreen();
    if (r.top === "Block") return this._blockScreen();
    return this._activity();
  }

