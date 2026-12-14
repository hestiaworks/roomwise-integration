  // ---- Steps: the rows, editable ------------------------------------------------------------------

  /** Whether the draft on show is a Steps draft (an automation's, or a new one's). */
  _stepsDraft() {
    return !!this._editFor && (this._editFor.startsWith("s:") || this._editFor === "new:steps");
  }

  /** An automation's Steps (`d`), or a new one's (`#new/steps`, d null): the rows as the canvas words
   * them, each with ↑ ↓ ✕, chips that open what they change, and "+ Add a step". */
  _stepsScreen(d) {
    if (!this._draft || !Array.isArray(this._draft.rows) || !this._stepsDraft()) return "<main></main>";
    const steps = this._stepsNow(d);
    const name = d && d.recipe_id ? d.recipe_from?.name || this._recipeName(d.recipe_id) : "";
    // before the first change: one quiet line; after it, the automation is its own steps and says so
    const banner = d && d.recipe_id ? `<div class="quiet-line">Changing a step makes these this automation’s own steps. ${esc(name)} and the other automations made from it stay as they are.</div>` : d ? this._ownBanner(d) : "";
    const makes = steps.some((st) => st.kw === "MAKES");
    const cycle = (d?.made_for_ha || []).find((h) => h.key === "cycle" && h.enabled);
    const foot = d && d.recipe_id ? `<div class="replaces">Every chip offers the same two choices: change it here only (your own copy, as today), or make it a setting of the recipe so the form shows it.</div>`
      : cycle ? `<div class="replaces">Your own automations can use the cycle too: a WHEN step can watch <span class="mono">${esc(cycle.id)}</span> like any other sensor, e.g. “finished → turn the bathroom light red”.</div>` : "";
    const nameRow = d ? "" : this._nameSection();
    const top = this._rowErrors?.[""] ? `<div class="blkset" role="alert" style="grid-column:auto">${ferrHtml(this._rowErrors[""])}</div>` : "";
    const blockOf = (st) => (st.at ? st.at.split("/")[0] : st.kw === "BLOCK" ? st.ids[0] : null);
    let rows = "";
    steps.forEach((st, i) => {
      rows += this._stepRow(st, steps);
      const b = blockOf(st), next = steps[i + 1];
      if (b && (!next || !next.at || next.at.split("/")[0] !== b)) rows += this._emptyBranches(b);
    });
    const item = ([label, small, kind]) => {
      const [kw, rest] = label.split(" · ");
      return `<button type="button" role="menuitem" ${this._on(() => this._addStep(kind))}>${esc(kw)} · ${esc(rest)}<small>${esc(small)}</small></button>`;
    };
    const items = this._addMore ? [...ADD_MENU.filter((x) => x[2] !== "more"), ...ADD_MORE] : ADD_MENU;
    const menu = this._addOpen ? `<div class="addmenu" role="menu" aria-label="Add a step">${items.map(item).join("")}</div>` : "";
    return `<main>${d ? this._askRow(`s:${d.id}`) : ""}${banner}${nameRow}<section><div class="sl">Steps <span class="est">— when this happens, if that holds, then do this</span></div><div class="rws">${top}${rows}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { this._addOpen = !this._addOpen; this._addMore = false; this._render(); })}>+ Add a step</button><span class="small">${makes ? "blocks that can make something list it under “MAKES”" : "drag ⋮⋮ to reorder"}</span></div>${menu}</div></section>${foot}</main>`;
  }

  /** One row: grip, keyword, words and chips, ↑ ↓ ✕, the block's note, an open chip's editor, its problem. */
  _stepRow(st, steps) {
    const key = st.ids.join("+");
    const units = steps.filter((x) => x.at === st.at);
    const k = units.indexOf(st);
    // on a recipe's automation a sensor or number chip opens its popover: change it here, or make it a setting
    const d = this._details[this._s.route.aid];
    const pops = !!d?.recipe_id && this._s.route.aid != null;
    const parts = (st.parts || []).map((p, i) => {
      if (!String(p.cls).startsWith("chip")) return `<span class="${esc(p.cls)}">${esc(p.text)}</span>`;
      if (pops && p.edit && (p.edit.kind === "entity" || p.edit.kind === "number")) {
        const open = this._mk?.key === `${key}|${i}`;
        return `<span class="anchor"><button type="button" class="${esc(p.cls)}${open ? " sel" : ""}" aria-expanded="${open}" ${this._on(() => this._mkOpen(st, p, i))}>${esc(p.text)}</button>${open ? this._mkPop(d, p) : ""}</span>`;
      }
      return `<button type="button" class="${esc(p.cls)}"${p.edit ? ` ${this._on(() => this._openChip(st, p))}` : ""}>${esc(p.text)}</button>`;
    }).join("");
    const ib = (label, sym, f, off) => `<button type="button" class="ib" aria-label="${label}"${off ? " disabled" : ` ${this._on(f)}`}>${sym}</button>`;
    // a step stored before that can't run as set shows what is wrong, until it is changed (nothing is repaired)
    const stored = (id) => (d?.row_problems?.[id] && JSON.stringify(this._findRow(id)) === JSON.stringify(this._findRow(id, d.rows || [])) ? d.row_problems[id] : "");
    const err = st.ids.map((id) => this._rowErrors?.[id] || stored(id)).filter(Boolean).join(" ");
    // a WHEN, IF or THEN keyword opens what kind of step it is
    // (a step can carry more than one row: a THEN with the IF it reads as one; the keyword's own row)
    const row = st.ids.map((id) => this._findRow(id)).find((x) => x && x.kind === String(st.kw).toLowerCase()) || null;
    const kindOpen = this._chipEdit?.step === key && this._chipEdit.edit.kind === "row";
    const kw = row && ["when", "if", "then"].includes(row.kind)
      ? `<button type="button" class="${esc(st.kw_cls)}" aria-label="${esc(st.kw)}: what kind of step" aria-expanded="${kindOpen}" ${this._on(() => this._openKind(key, row.id))}>${esc(st.kw)}</button>`
      : `<span class="${esc(st.kw_cls)}">${esc(st.kw)}</span>`;
    // a WHEN of sensors takes another one: "+ sensor" (a new trigger in the same WHEN)
    const addSensor = row && row.kind === "when" && (row.triggers || []).length && row.triggers.every((t) => t.kind === "state")
      ? `<button type="button" class="chip add" ${this._on(() => this._addTrigger(row, key))}>+ sensor</button>` : "";
    return `<div class="rwr${st.ind ? " ind" : ""}" data-step="${esc(key)}" data-at="${esc(st.at)}"><span class="grip" aria-hidden="true"${st.ind ? "" : ' draggable="true"'}>${st.ind ? "" : "⋮⋮"}</span>${kw}<div class="say">${parts}${addSensor}</div><span class="ibs">${
      ib("Move up", "↑", () => this._moveStep(st, -1), k <= 0)}${ib("Move down", "↓", () => this._moveStep(st, 1), k < 0 || k >= units.length - 1)}${ib("Remove", "✕", () => this._removeStep(st))}</span>${
      st.note ? `<div class="blkset">${esc(st.note)}</div>` : ""}${this._chipEditor(key)}${err ? `<div class="blkset" role="alert">${ferrHtml(err)}${this._limitFix(st, err)}</div>` : ""}</div>`;
  }

  /** On a step whose line says a distance limit can't work (no distance sensor, or a sensor that can't see someone):
   *  one click takes the limit away, from the triggers the line is about. */
  _limitFix(st, err) {
    const bad = (t) => t && t.kind === "state" && Number(t.within_m) > 0 && (!t.distance || String(err).includes(`${t.entity} is not a motion, occupancy or presence sensor`));
    const rows = st.ids.map((id) => this._findRow(id)).filter((r) => r && (r.triggers || []).some(bad));
    if (!rows.length) return "";
    return ` <button type="button" class="btn sm quiet" ${this._on(() => {
      for (const r of rows) for (const t of r.triggers) if (bad(t)) { delete t.within_m; delete t.distance; }
      this._stepsChanged();
    })}>Remove the distance limit</button>`;
  }

  /** "+ sensor" on a WHEN: another trigger, turning on like the first; the picker opens for its sensor
   *  (motion, occupancy and presence sensors when the WHEN is about someone being seen). */
  _addTrigger(row, key) {
    const first = row.triggers[0] || {};
    row.triggers = [...row.triggers, { kind: "state", to: first.to ?? "on", ...(first.from != null ? { from: first.from } : {}) }];
    const i = row.triggers.length - 1;
    const path = `${this._rowPath(row.id)}/triggers/${i}/entity`;
    const sees = !!first.within_m || (this._cand.presence?.entities || []).some((x) => x.entity_id === first.entity);
    const role = sees ? "presence" : "sensor";
    this._chipEdit = { step: key, path, edit: { kind: "entity", id: row.id, path: `triggers/${i}/entity`, role } };
    // dismissed without a pick, the new trigger goes again: a sensor-less trigger is not left behind
    const dropIt = () => { if (!getAt(this._draft, path)) { row.triggers = row.triggers.filter((_, n) => n !== i); this._chipEdit = null; this._stepsChanged(); } };
    this._openPick(path, role, false, (x) => { setAt(this._draft, path, x.id); this._chipEdit = null; this._stepsChanged(); }, dropIt);
    this._previewSteps();
  }

  /** A block's outcomes with nothing under them yet: "+ then" puts a THEN row there. */
  _emptyBranches(blockId) {
    const b = this._findRow(blockId);
    return Object.entries(b?.branches || {}).filter(([, list]) => !list.length).map(([outcome]) =>
      `<div class="rwr ind"><span class="grip" aria-hidden="true"></span><span class="kw br">${esc(outcome.replace(/_/g, " "))}</span><div class="say"><button type="button" class="chip add" ${this._on(() => { b.branches[outcome].push(this._newRow("then")); this._stepsChanged(); })}>+ then</button></div></div>`).join("");
  }

  /** What the rows say now: the saved ones' words, else the words for the draft (steps/view). */
  _stepsNow(d) {
    const key = JSON.stringify(this._draft?.rows || []);
    if (d && JSON.stringify(d.rows || []) === key) return d.steps || [];
    if (this._stepsView && this._stepsView.key === key) return this._stepsView.steps;
    if (!this._stepsView || this._stepsView.key !== key) this._previewSteps();
    return this._stepsView?.steps || d?.steps || [];
  }

  /** Ask for the draft rows' words (a moment after the last change). */
  _previewSteps() {
    clearTimeout(this._previewSoon);
    this._previewSoon = setTimeout(async () => {
      const rows = this._draft?.rows;
      if (!rows) return;
      const key = JSON.stringify(rows);
      if (this._stepsView?.key === key || this._previewFor === key) return;
      if (!rows.length) { this._stepsView = { key, steps: [] }; this._render(); return; }
      this._previewFor = key;
      const aid = this._s.route.aid;
      const res = await this._ws({ type: "roomwise/steps/view", rows, ...(aid != null ? { automation_id: aid } : {}) });
      this._previewFor = null;
      if (res && JSON.stringify(this._draft?.rows || null) === key) { this._stepsView = { key, steps: res.steps || [] }; this._render(); }
    }, 120);
  }

  _stepsChanged() {
    this._render();
    this._previewSteps();
  }

  /** A row by its id, anywhere (in a branch too). */
  _findRow(id, rows = this._draft?.rows || []) {
    for (const r of rows) {
      if (r.id === id) return r;
      for (const sub of Object.values(r.branches || {})) { const f = this._findRow(id, sub); if (f) return f; }
    }
    return null;
  }

  /** "rows/3/branches/down/0": where a row is in the draft, for a chip's value. */
  _rowPath(id, rows = this._draft?.rows || [], base = "rows") {
    for (const [i, r] of rows.entries()) {
      if (r.id === id) return `${base}/${i}`;
      for (const [o, sub] of Object.entries(r.branches || {})) { const f = this._rowPath(id, sub, `${base}/${i}/branches/${o}`); if (f) return f; }
    }
    return null;
  }

  /** The list a step's rows are in: the top level (""), or a block's outcome ("<block id>/<outcome>"). */
  _rowsIn(at) {
    if (!at) return this._draft.rows;
    const i = at.lastIndexOf("/");
    return this._findRow(at.slice(0, i))?.branches?.[at.slice(i + 1)] || null;
  }

  /** Put a list's rows in the order of these steps (rows no step shows stay, at the end). */
  _setOrder(at, order) {
    const list = this._rowsIn(at);
    if (!list) return;
    const byId = new Map(list.map((r) => [r.id, r]));
    const used = new Set();
    const out = [];
    for (const u of order) for (const id of u.ids) if (byId.has(id) && !used.has(id)) { out.push(byId.get(id)); used.add(id); }
    for (const r of list) if (!used.has(r.id)) out.push(r);
    list.splice(0, list.length, ...out);
    this._stepsChanged();
  }

  _moveStep(st, dir) {
    const units = this._stepsNow(this._details[this._s.route.aid] || null).filter((x) => x.at === st.at);
    const k = units.findIndex((x) => x.ids.join("+") === st.ids.join("+"));
    if (k < 0 || k + dir < 0 || k + dir >= units.length) return;
    [units[k], units[k + dir]] = [units[k + dir], units[k]];
    this._setOrder(st.at, units);
  }

  _dropStep(fromKey, toKey) {
    if (fromKey === toKey) return;
    const units = this._stepsNow(this._details[this._s.route.aid] || null);
    const from = units.find((x) => x.ids.join("+") === fromKey), to = units.find((x) => x.ids.join("+") === toKey);
    if (!from || !to || from.at !== to.at) return;
    const list = units.filter((x) => x.at === from.at && x !== from);
    list.splice(list.indexOf(to) + (units.indexOf(from) < units.indexOf(to) ? 1 : 0), 0, from);
    this._setOrder(from.at, list);
  }

  _removeStep(st) {
    const list = this._rowsIn(st.at);
    if (!list) return;
    list.splice(0, list.length, ...list.filter((r) => !st.ids.includes(r.id)));
    this._chipEdit = null;
    this._pick = null;
    this._stepsChanged();
  }

  _newRow(kind) {
    const ids = new Set();
    const walk = (rows) => rows.forEach((r) => { ids.add(r.id); Object.values(r.branches || {}).forEach(walk); });
    walk(this._draft.rows);
    let n = 1;
    while (ids.has(`step.${n}`)) n += 1;
    return { id: `step.${n}`, ...clone(NEW_ROWS[kind]) };
  }

  _addStep(kind) {
    if (kind === "more") { this._addMore = true; this._render(); return; }
    if (kind === "wall_switch") { this._go("#new/wall_switch"); return; }
    this._draft.rows.push(this._newRow(kind));
    this._addOpen = false;
    this._addMore = false;
    this._stepsChanged();
  }

  /** A chip opens what it changes: the picker, a list of picks, a number, the times of day. */
  _openChip(st, p) {
    const e = p.edit;
    const base = this._rowPath(e.id);
    if (!base) return;
    const path = `${base}/${e.path}`;
    const same = this._chipEdit?.path === path;
    this._chipEdit = same ? null : { step: st.ids.join("+"), path, edit: e };
    this._pick = null;
    if (!same && e.kind === "entity") {
      this._openPick(path, e.role || "sensor", false, (x) => { setAt(this._draft, path, x.id); this._chipEdit = null; this._stepsChanged(); });
      return;
    }
    if (!same && e.kind === "entities") this._candidates(e.role || "light");
    this._render();
  }

  _openKind(stepKey, id) {
    const path = this._rowPath(id);
    if (!path) return;
    const same = this._chipEdit?.step === stepKey && this._chipEdit.edit.kind === "row";
    this._chipEdit = same ? null : { step: stepKey, path, edit: { kind: "row", id } };
    this._pick = null;
    this._dd = null;
    this._render();
  }

  /** What kind a WHEN, IF or THEN row is, and what that kind needs that has no chip: a trigger's
   * on or off, a time of day, a condition's on or off and above or below, a message. */
  _kindEditor(id, path, done) {
    const row = this._findRow(id);
    if (!row) return "";
    const dd = (key, list, cur, set, aria) => this._ddHtml(`dd:${path}/${key}`, (list.find(([k]) => k === cur) || [null, "Something else"])[1],
      list.map(([k, label]) => ({ label, on: k === cur, pick: () => { set(k); this._previewSteps(); } })), aria);
    let main = "", more = "";
    if (row.kind === "when") {
      const t = (row.triggers || [])[0] || {};
      main = dd("kind", WHEN_KINDS, t.kind, (k) => {
        if (k === t.kind) return;
        const next = k === "state" ? { kind: "state", to: "on" } : k === "time" ? { kind: "time", at: "07:00" } : { kind: "ha_start", wait_min: 0 };
        row.triggers = [next, ...(row.triggers || []).slice(1)];
      }, "What kind of WHEN");
      if (t.kind === "state") {
        const to = t.to === "on" || t.to === true ? "on" : t.to === "off" || t.to === false ? "off" : null;
        more = dd("to", [...ON_OFF.map(([k]) => [k, `turns ${k}`]), [null, "changes"]], to, (k) => { if (k == null) delete t.to; else t.to = k; }, "Turns on or off");
      } else if (t.kind === "time") {
        more = `<input class="inp" data-field="${esc(path)}/triggers/0/at" data-text value="${esc(t.at || "")}" inputmode="numeric" placeholder="07:00" aria-label="At, as 07:00" style="width:72px">`;
      }
    } else if (row.kind === "if") {
      const c = row.condition || {};
      const keep = c.entity ? { entity: c.entity } : {};
      main = dd("kind", IF_KINDS, c.kind, (k) => {
        if (k === c.kind) return;
        row.condition = k === "period" ? { kind: "period", periods: ["evening", "night"] } : k === "state" ? { kind: "state", ...keep, is: "on" } : { kind: "numeric", ...keep, above: 0 };
      }, "What kind of IF");
      if (c.kind === "state") {
        more = dd("is", ON_OFF.map(([k]) => [k, `is ${k}`]), c.is === true ? "on" : c.is === false ? "off" : c.is, (k) => { c.is = k; }, "Is on or off");
      } else if (c.kind === "numeric") {
        const side = c.above != null ? "above" : "below";
        more = dd("side", [["above", "above"], ["below", "below"]], side, (k) => {
          if (k === side) return;
          c[k] = c[side] ?? 0;
          delete c[side];
        }, "Above or below");
      }
    } else if (row.kind === "then") {
      const a = row.action || {};
      const cur = a.kind === "gentle" ? `gentle_${a.params?.to === "close" ? "close" : "open"}` : a.kind;
      const family = (k) => (k === "notify" ? "notify" : k.startsWith("gentle") ? "gentle" : "switch");
      main = dd("kind", THEN_KINDS, cur, (k) => {
        if (k === cur) return;
        const targets = family(k) === family(cur || "light_on") ? a.targets || [] : [];
        const timing = family(k) === "switch" ? { ...(a.after_s ? { after_s: a.after_s } : {}), ...(a.for_s ? { for_s: a.for_s } : {}) } : {};
        if (k.startsWith("gentle")) row.action = { kind: "gentle", targets, params: { to: k === "gentle_close" ? "close" : "open" } };
        else if (k === "notify") row.action = { kind: "notify", targets, params: { title: "Roomwise", message: "" } };
        else row.action = { kind: k, targets, ...timing, ...(k === "light_on" && a.kind === "light_on" && a.brightness != null ? { brightness: a.brightness } : {}) };
      }, "What kind of THEN");
      if (a.kind === "notify") {
        more = `<div class="form" style="padding:8px 0 0;width:100%">${this._textField("Title", `${path}/action/params/title`)}${this._textField("Message", `${path}/action/params/message`)}</div>`;
      }
    }
    return `<div class="inpu" style="flex-wrap:wrap">${main}${more}${done}</div>`;
  }

  _chipEditor(stepKey) {
    const ce = this._chipEdit;
    if (!ce || ce.step !== stepKey) return "";
    const { edit: e, path } = ce;
    const done = `<button type="button" class="btn sm quiet" ${this._on(() => { this._chipEdit = null; this._pick = null; this._render(); })}>Done</button>`;
    let body = "";
    if (e.kind === "entity") {
      body = this._pickerFor(path);
    } else if (e.kind === "entities") {
      const list = getAt(this._draft, path) || [];
      body = this._chipList(path, list, (v) => { setAt(this._draft, path, v); this._stepsChanged(); }, { cls: e.role === "light" ? "lt" : "", adds: [{ role: e.role || "light", label: "+ add" }] }) + `<div style="margin-top:8px">${done}</div>`;
    } else if (e.kind === "number") {
      body = `<div class="inpu">${this._num(path, { label: "Value", scale: e.scale || 1, min: e.min === undefined ? 0 : e.min, max: e.max ?? null, int: e.int !== false })}<span class="small">${esc(e.unit || "")}</span>${done}</div>`;
    } else if (e.kind === "row") {
      body = this._kindEditor(e.id, path, done);
    } else if (e.kind === "period_lights") {
      body = `${this._periodLights(path)}<div style="margin-top:8px">${done}</div>`;
    } else if (e.kind === "periods") {
      const cur = getAt(this._draft, path) || [];
      body = `<div class="flt" role="group" aria-label="Time of day">${PERIOD_NAMES.map((p) => `<button type="button" class="fbtn${cur.includes(p) ? " on" : ""}" aria-pressed="${cur.includes(p)}" ${this._on(() => {
        const next = PERIOD_NAMES.filter((x) => (x === p ? !cur.includes(p) : cur.includes(x)));
        if (next.length) { setAt(this._draft, path, next); this._stepsChanged(); }
      })}>${p}</button>`).join("")}${done}</div>`;
    }
    return body ? `<div class="blkset">${body}</div>` : "";
  }

  async _saveSteps(id, confirm = false) {
    if (!this._draft) return;
    const res = await this._ws({ type: "roomwise/automation/save", automation_id: id, rows: this._draft.rows, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._rowsRefused(res.errors); return; }
    // helpers it would take out of Home Assistant: asked first, saved on the row's Save
    if (res.confirm) { this._saveAsk = { where: `s:${id}`, ...res, go: () => this._saveSteps(id, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._rowErrors = {};
    this._savedAt = Date.now();
    setTimeout(() => this._render(), 3100);
    await this._loadDetail();
    const d = this._details[id];
    if (d && Array.isArray(d.rows)) {
      this._draft = { rows: clone(d.rows) };
      this._settings = clone(this._draft);
      this._stepsView = null;
      this._chipEdit = null;
    }
    this._render();
  }

  async _saveNewSteps() {
    const d = this._draft;
    const res = await this._ws({ type: "roomwise/automation/create", rows: d.rows, area_id: d.area_id, name: d.name });
    if (!res) return;
    if (res.errors) { this._rowsRefused(res.errors); return; }
    this._draft = null;
    this._editFor = null;
    this._s.open = res.id;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  /** The server's problems, each under its row ("name": at the Name field). */
  _rowsRefused(errors) {
    const { name, ...rows } = errors || {};
    this._rowErrors = rows;
    if (name) { this._showErrors({ name }, () => "name"); return; }
    this._render();
    requestAnimationFrame(() => this._root.querySelector('.rws [role="alert"]')?.scrollIntoView?.({ block: "center", behavior: "smooth" }));
  }

