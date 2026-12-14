  // ---- the Settings kit's pieces, as the canvas draws them --------------------------------------

  /** An entity's name: from the automation's names, a picker's candidates, Home Assistant, else its id. */
  _name(eid) {
    if (!eid) return "";
    if (eid === "persistent") return "Home Assistant";
    const d = this._details[this._s.route.aid];
    const fromCand = Object.values(this._cand).flatMap((c) => c?.entities || []).find((e) => e.entity_id === eid);
    return d?.names?.[eid] || fromCand?.name || this._hass?.states?.[eid]?.attributes?.friendly_name || eid;
  }

  /** − / + around a number; the value is kept in the draft in its own unit (`scale` × what shows). */
  _num(path, { label, scale = 1, step = 1, min = 0, max = null, int = true, fallback = null, nullable = false, zeroOff = false } = {}) {
    const raw = getAt(this._draft, path);
    // zeroOff: 0 means "off" here, and an off value shows what it would be (dimmed)
    const v = raw == null || (zeroOff && Number(raw) === 0) ? fallback : raw;
    const shown = v == null ? "" : g(Number(v) / scale);
    const input = `<input class="inp" inputmode="decimal" data-field="${esc(path)}" data-scale="${scale}"${int ? ' data-int="1"' : ""}${nullable ? ' data-nullable="1"' : ""} value="${esc(shown)}" step="${step}"${min != null ? ` min="${min}"` : ""}${max != null ? ` max="${max}"` : ""} aria-label="${esc(label)}">`;
    return stepperHtml(input, { min, max, value: shown, err: this._fieldErrFor(path) });
  }

  /** A form field: its label, its controls in a row (`.inpu`), a hint under it. */
  _field(label, controls, { hint = "", path = "", extra = "", cls = "field" } = {}) {
    const err = path ? ferrHtml(this._fieldErrFor(path)) : "";
    return `<div class="${cls}"><span class="fl">${label}</span><div class="inpu">${controls}${err}</div>${extra}${hint ? `<span class="hint">${hint}</span>` : ""}</div>`;
  }

  /** A number field with its unit: the commonest field there is. */
  _numField(label, path, unit, opts = {}) {
    return this._field(esc(label), `${this._num(path, { label: opts.aria || label, ...opts })}<span class="small">${esc(unit)}</span>`, { hint: opts.hint || "", path, extra: opts.extra || "" });
  }

  _textField(label, path, { hint = "" } = {}) {
    const v = getAt(this._draft, path);
    return this._field(esc(label), `<input class="inp" data-field="${esc(path)}" data-text value="${esc(v ?? "")}" aria-label="${esc(label)}" style="width:100%">`, { hint, path });
  }

  _tog(label, on, onClick) {
    return `<button type="button" class="tog${on ? " on" : ""}" role="switch" aria-checked="${on}" aria-label="${esc(label)}" ${this._on(onClick)}><span class="track"></span>${on ? "On" : "Off"}</button>`;
  }

  /** A row with a switch: what it is, what it means, on or off. */
  _togRow(title, sub, on, onClick, aria) {
    return `<div class="row tall"><div class="grow"><div>${title}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>${this._tog(aria || title, on, onClick)}</div>`;
  }

  _flip(path, fallback) {
    const v = getAt(this._draft, path);
    setAt(this._draft, path, !(v == null ? fallback : v));
    this._render();
  }

  _setDraft(path, v) {
    setAt(this._draft, path, v);
    if (this._fieldErr && this._fieldErr.field === path) this._fieldErr = null;
    this._render();
  }

  /** A dropdown: the button shows the choice; options are {label, pick, on}. */
  _ddHtml(key, label, options, aria = "") {
    const open = this._dd === key;
    const menu = open ? `<div class="dd-scrim" ${this._on(() => { this._dd = null; this._render(); })}></div><div class="dd-menu" role="listbox"${aria ? ` aria-label="${esc(aria)}"` : ""}>${options.map((o) => `<button type="button" class="dd-opt${o.on ? " on" : ""}" role="option" aria-selected="${!!o.on}" ${this._on(() => { this._dd = null; o.pick(); this._render(); })}>${esc(o.label)}</button>`).join("")}</div>` : "";
    return `<span class="dd"><button type="button" class="dd-btn" aria-haspopup="listbox" aria-expanded="${open}"${aria ? ` aria-label="${esc(aria)}"` : ""} ${this._on(() => { this._dd = open ? null : key; this._render(); })}>${esc(label)}</button>${menu}</span>`;
  }

  /** A list of picked entities as chips, each with ✕, and "+ light" that opens the picker. */
  _chips(path, { cls = "", role, add = "+ add", adds = null, min = 0 } = {}) {
    const list = getAt(this._draft, path) || [];
    const chips = list.map((e, i) => `<span class="chip${cls ? ` ${cls}` : ""}">${esc(this._name(e))}${list.length > min ? `<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(this._name(e))}" ${this._on(() => this._setDraft(path, list.filter((_, k) => k !== i)))}>✕</button>` : ""}</span>`).join("");
    const buttons = (adds || (role ? [{ role, label: add }] : [])).map((a) => `<button type="button" class="chip add" ${this._on(() => this._openPick(path, a.role, true))}>${esc(a.label)}</button>`).join("");
    return `<div class="chips" style="margin-top:6px">${chips}${buttons}</div>${this._pickerFor(path)}`;
  }

  /** An entity picked by a row's Change (or Pick) button. */
  _entityRow(title, path, role, { sub = "", button = "Change", empty = "Not picked", optional = false } = {}) {
    const v = getAt(this._draft, path);
    const words = v ? `${esc(this._name(v))}${sub ? ` · ${sub}` : ""}` : esc(empty);
    const clear = optional && v ? `<button type="button" class="btn sm quiet" ${this._on(() => this._setDraft(path, null))}>Remove</button>` : "";
    return `<div class="row tall"><div class="grow"><div>${title}</div><div class="sub">${words}</div>${this._pickerFor(path)}${ferrHtml(this._fieldErrFor(path))}</div>${clear}<button type="button" class="btn sm${v ? " quiet" : ""}" ${this._on(() => this._openPick(path, role, false))}>${v ? esc(button) : "Pick"}</button></div>`;
  }

  _openPick(path, role, multi, onPick = null, onCancel = null) {
    this._pick = this._pick?.path === path ? null : { path, role, multi, q: "", onPick, onCancel };
    this._dd = null;
    if (this._pick) this._candidates(role);
    this._render();
    if (this._pick) requestAnimationFrame(() => this._root.querySelector("[data-pickq]")?.focus({ preventScroll: true }));
  }

  /** The picker under its field: search, then the candidates (the automation's area first). */
  _pickerFor(path) {
    const p = this._pick;
    if (!p || p.path !== path) return "";
    const c = this._cand[p.role];
    const area = this._details[this._s.route.aid]?.area_id ?? this._draft?.area_id ?? null;
    const q = (p.q || "").trim().toLowerCase();
    const have = getAt(this._draft, path);
    const taken = new Set(Array.isArray(have) ? have : have ? [have] : []);
    const items = p.role === "switch"
      ? (c?.devices || []).map((d) => ({ id: d.device_id, name: d.name, sub: d.topic, area: d.area, raw: d }))
      : (c?.entities || []).map((e) => ({ id: e.entity_id, name: e.name, sub: e.entity_id, area: e.area, raw: e }));
    const found = items.filter((x) => !q || `${x.name} ${x.sub}`.toLowerCase().includes(q))
      .sort((a, b) => (b.area === area && area != null) - (a.area === area && area != null) || String(a.name).localeCompare(String(b.name)))
      .slice(0, 60);
    const list = !c ? `<div class="quiet-line">Loading…</div>`
      : found.length ? found.map((x) => `<button type="button" class="${taken.has(x.id) ? "on" : ""}" ${this._on(() => this._picked(x))}>${esc(x.name)}<small>${esc(x.sub || "")}</small></button>`).join("")
        : `<div class="quiet-line">Nothing found.</div>`;
    return `<div class="picker"><input class="inp" data-pickq value="${esc(p.q || "")}" placeholder="Search" aria-label="Search"><div class="pk-results">${list}</div><div><button type="button" class="btn sm quiet" ${this._on(() => { const gone = p.onCancel; this._pick = null; this._render(); gone?.(); })}>Cancel</button></div></div>`;
  }

  _picked(x) {
    const p = this._pick;
    if (!p) return;
    this._pick = null;
    // a name for the chip at once, before any data comes back
    if (p.onPick) { p.onPick(x); this._render(); return; }
    if (p.multi) {
      const list = getAt(this._draft, p.path) || [];
      if (!list.includes(x.id)) this._setDraft(p.path, [...list, x.id]);
      else this._render();
    } else {
      this._setDraft(p.path, x.id);
    }
  }

  /** "Same as Settings · use its own" under a value that follows the house unless set here. */
  _fromLine(paths, ownValues, { same = "Same as Settings", own = "use its own" } = {}) {
    const following = paths.every((p) => getAt(this._draft, p) == null);
    if (following) {
      return `<span class="from">${esc(same)} · <button type="button" class="lnk" ${this._on(() => { paths.forEach((p, i) => setAt(this._draft, p, clone(ownValues[i]))); this._render(); })}>${esc(own)}</button></span>`;
    }
    return `<span class="from">Its own · <button type="button" class="lnk" ${this._on(() => { paths.forEach((p) => { setAt(this._draft, p, null); this._dropOverrideOf(p); }); this._render(); })}>same as Settings</button></span>`;
  }

  /** "Same as Settings" for a form value an automation held in its overrides (Roomwise keeps such a
   * value there, not in the form): the override goes too, so the house's value is used again. */
  _dropOverrideOf(path) {
    const m = String(path).match(/^form\/([^/]+)$/);
    const d = this._details[this._s.route.aid];
    const f = m && (d?.fields || []).find((x) => x.key === m[1]);
    if (!f || !f.house_key || !this._draft.overrides) return;
    const [key, sub] = f.house_key.split(".");
    const own = this._draft.overrides[key];
    if (sub && own && typeof own === "object") { delete own[sub]; if (!Object.keys(own).length) delete this._draft.overrides[key]; }
    else if (!sub) delete this._draft.overrides[key];
  }

  // ---- one form per recipe ------------------------------------------------------------------------

  /** A recipe's Settings: the drawn ones have their own layout; the rest share the field renderer. */
  _recipeForm(rid, ctx = {}) {
    ctx.rid = rid;
    ctx.info = this._infoFor(rid, ctx);
    ctx.used = new Set();
    // a version 2 copy (its lights are a plain list) keeps the generic form until it takes the update
    const v2stairs = rid === "staircase" && Array.isArray(this._draft?.form?.lights);
    if (rid === "staircase" && !v2stairs) return this._stairForm(ctx);
    if (rid === "fan") return this._fanForm(ctx);
    if (rid === "gentle_curtains") return this._gentleForm(ctx);
    if (rid === "wall_switch") return this._switchForm(ctx);
    if (rid === "motion_light") return this._motionForm(ctx);
    // any other recipe — a Library one, or one made by hand: its own sections, a field per input
    // (the 0.2 staircase also keeps its own times of day and its "Replaces …" line, as 0.2.1 drew them)
    const body = ctx.info?.sections?.length ? this._inputsForm(ctx.info, ctx)
      : GENERIC_FORMS[rid] ? this._genericForm(GENERIC_FORMS[rid], ctx) : "";
    if (!v2stairs) return body;
    const periods = this._periodsLine();
    return `${body}${periods.form}${this._replaces([periods.line], ctx)}`;
  }

  /** Sections of fields, each field by its kind (see GENERIC_FORMS). */
  _genericForm(sections, ctx) {
    const one = (f) => {
      const path = `form/${f.key}`;
      if (f.kind === "entity") return { row: this._entityRow(esc(f.label), path, f.role, { optional: f.optional }) };
      if (f.kind === "entities") return { row: `<div class="row tall"><div class="grow"><div>${esc(f.label)}</div>${this._chips(path, { cls: f.cls || "", role: f.role, add: f.add })}${ferrHtml(this._fieldErrFor(path))}</div></div>` };
      if (f.kind === "bool") return { row: this._togRow(esc(f.label), f.sub ? esc(f.sub) : "", getAt(this._draft, path) !== false && getAt(this._draft, path) != null ? true : false, () => this._flip(path, false)) };
      if (f.kind === "text") return { field: this._textField(f.label, path, { hint: f.hint ? esc(f.hint) : "" }) };
      if (f.kind === "choice") {
        const v = getAt(this._draft, path);
        const cur = f.options.find((o) => o.v === v) || f.options[0];
        return { field: this._field(esc(f.label), this._ddHtml(`dd:${path}`, cur.label, f.options.map((o) => ({ label: o.label, on: o.v === v, pick: () => setAt(this._draft, path, o.v) })), f.label), { hint: f.hint ? esc(f.hint) : "", path }) };
      }
      if (f.kind === "action") return { row: this._actionRow(f, path) };
      return { field: this._numField(f.label, path, f.unit || "", { scale: f.scale || 1, step: f.step || 1, min: f.min ?? 0, max: f.max ?? null, int: f.int !== false, hint: f.hint ? esc(f.hint) : "" }) };
    };
    return sections.map((sec) => {
      // rows stand alone; fields gather into a .form grid between them, as the canvas does
      let html = "", fields = [];
      const flush = () => { if (fields.length) html += `<div class="form">${fields.join("")}</div>`; fields = []; };
      for (const f of sec.items) {
        const out = one(f);
        if (out.row) { flush(); html += out.row; } else fields.push(out.field);
      }
      flush();
      return `<section><div class="sl">${esc(sec.title)}${sec.est ? ` <span class="est">${esc(sec.est)}</span>` : ""}</div><div class="band">${html}</div></section>`;
    }).join("");
  }

  /** After Home Assistant starts: what to do (restart an add-on, or switch something). */
  _actionRow(f, path) {
    const a = getAt(this._draft, path) || {};
    const kinds = [["addon_restart", "Restart an add-on"], ["turn_on", "Turn on"], ["turn_off", "Turn off"], ["toggle", "Toggle"]];
    const cur = kinds.find(([k]) => k === a.kind);
    const dd = this._ddHtml(`dd:${path}`, cur ? cur[1] : "Pick what to do", kinds.map(([k, label]) => ({
      label, on: k === a.kind, pick: () => setAt(this._draft, path, k === "addon_restart" ? { kind: k, params: { addon: a.params?.addon || "" } } : { kind: k, targets: a.targets || [] }) })), f.label);
    const more = !cur ? ""
      : a.kind === "addon_restart" ? `<div class="form" style="padding:12px 0 0">${this._textField("Add-on", `${path}/params/addon`, { hint: "Its slug, as in the add-on’s address." })}</div>`
        : this._chips(`${path}/targets`, { cls: "lt", adds: [{ role: "plug", label: "+ switch" }, { role: "light", label: "+ light" }] });
    return `<div class="row tall"><div class="grow"><div>${esc(f.label)}</div><div style="margin-top:6px">${dd}</div>${more}</div></div>`;
  }

