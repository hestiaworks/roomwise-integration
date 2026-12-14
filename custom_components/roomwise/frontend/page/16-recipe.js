  // ---- one recipe: Settings, Steps, Words, File (#r/<id>/<tab>) --------------------------------------
  // The Settings, Steps and Words tabs edit one model of the file; every change is written back by
  // recipe/dump, so the File tab always shows the text Save will send (comments survive only an edit
  // on the File tab). The model and text are kept while the tabs change, until Save or Revert.

  async _loadRecipe(rid) {
    this._rc = { rid, loading: true };
    const res = await this._ws({ type: "roomwise/recipe/get", recipe_id: rid });
    if (this._rc?.rid !== rid) return;
    if (!res) { this._rc = { rid, gone: true }; this._render(); return; }
    this._rc = {
      rid, file: res.file, text: res.text, savedText: res.text, model: res.model || null, saved: clone(res.model || null),
      problems: res.problems || [], tabs: RecipeTabs(res), used_by: res.used_by || [], own_steps: res.own_steps || [], update: res.update,
      edit: null, addSec: null, chip: null, hole: null, tplEdit: null, ask: null, seq: 0, pending: null,
    };
    this._render();
  }

  /** The model changed (or a Steps-tab `op` applies to it): written back by recipe/dump. */
  _rcChanged(op = null) {
    const rc = this._rc;
    if (!rc?.model) return;
    const seq = ++rc.seq;
    rc.ask = null;
    this._render();
    rc.pending = (async () => {
      // the file's text goes too: the comments written in it are kept
      const res = await this._ws({ type: "roomwise/recipe/dump", recipe_id: rc.rid, model: rc.model, ...(op ? { op } : {}), ...(rc.text ? { text: rc.text } : {}) });
      if (this._rc !== rc || rc.seq !== seq || !res) return;
      if (res.errors) { this._error = Object.values(res.errors)[0]; this._render(); return; }
      rc.model = res.model;
      rc.text = res.text;
      rc.problems = res.problems || [];
      if (res.steps) rc.tabs = RecipeTabs(res);
      this._render();
    })();
    return rc.pending;
  }

  _rcOp(op) {
    if (this._rc) this._rc.chip = null;
    return this._rcChanged(op);
  }

  _rcDirty() {
    const rc = this._rc;
    if (rc?.kind === "block") return rc.text !== rc.savedText ? 1 : 0;
    const n = rc?.model && rc.saved ? countDiff(rc.model, rc.saved) : 0;
    return n || (rc && rc.text !== rc.savedText ? 1 : 0);
  }

  _rcErrors() {
    return (this._rc?.problems || []).filter((p) => p.severity !== "warning");
  }

  /** Save and Revert in the header (at the bottom on a phone), as the settings kit draws them. */
  _recipeSaveBar() {
    const n = this._rcDirty();
    const bad = this._rcErrors().length;
    const saved = this._savedAt && Date.now() - this._savedAt < 3000 && !n;
    const state = bad ? `<button type="button" class="save-state bad" id="save-state" ${this._on(() => this._go(hashOf({ rid: this._rc.rid, tab: "File", block: this._rc.kind === "block" })))}>${bad} problem${bad === 1 ? "" : "s"} — see File</button>`
      : `<span class="save-state${n ? " dirty" : saved ? " ok" : ""}" id="save-state">${n ? `${n} unsaved change${n === 1 ? "" : "s"}` : saved ? "✓ Saved" : "No unsaved changes"}</span>`;
    const idle = !n && !saved && !bad;
    this._saveRoom = !idle;
    return `<div class="save-bar${idle ? " idle" : ""}">${state}<button class="btn quiet" id="revert-btn"${n ? ` ${this._on(() => this._recipeRevert())}` : " disabled"}>Revert</button><button class="btn primary" id="rsave"${n && !bad ? ` ${this._on(() => this._recipeSave(false))}` : " disabled"}>Save</button></div>`;
  }

  _recipeRevert() {
    const rc = this._rc;
    if (!rc) return;
    if (rc.ed) clearTimeout(rc.ed.checkT);
    Object.assign(rc, { model: clone(rc.saved), text: rc.savedText, edit: null, addSec: null, chip: null, tplEdit: null, ask: null, ed: null, seq: rc.seq + 1 });
    if (rc.kind === "block") this._loadBlock(rc.rid); else this._loadRecipe(rc.rid);
  }

  /** recipe/save: first without `confirm` (automations that would change are named in a confirm row). */
  async _recipeSave(confirm) {
    const rc = this._rc;
    if (!rc || this._saving) return;
    this._saving = true;
    try {
      if (rc.ed?.checkT) this._edCheck();
      await rc.pending;
      if (this._rcErrors().length) { this._render(); return; }
      const rid = rc.rid, text = rc.text;
      const res = await this._ws((rc.kind === "block" ? { type: "roomwise/block/save", block_id: rid, text, confirm } : { type: "roomwise/recipe/save", recipe_id: rid, text, confirm }));
      if (!res || this._rc !== rc) return;
      if (res.problems && !res.ok) { rc.problems = res.problems; this._render(); return; }
      if (res.confirm) { rc.ask = res; this._render(); window.scrollTo?.(0, 0); return; }
      this._savedAt = Date.now();
      setTimeout(() => this._render(), 3100);
      if (rc.kind === "block") { await this._loadBlock(rid); this._loadBlocks(true); } else { await this._loadRecipe(rid); this._loadRecipes(true); }
    } finally {
      this._saving = false;
    }
  }

  /** "Save Staircase? 1 automation uses it: Staircase. …": the question and the names bold, as drawn. */
  _saveConfirm(rc) {
    return rc.ask ? `<div class="confirm-row" role="alertdialog" aria-label="Save"><span class="grow">${esc(rc.ask.confirm)
      .replace(/^(Save .+?\?)/, "<b>$1</b>").replace(/(uses? it: )(.+?)(\.(?: |$))/, "$1<b>$2</b>$3")}${(rc.ask.used || []).length ? ` Used in ${esc(rc.ask.used.join(", "))}.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { rc.ask = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._recipeSave(true))}>${esc(rc.ask.button || "Save")}</button></div>` : "";
  }

  _recipeScreen() {
    const rc = this._rc;
    const r = this._s.route;
    if (!rc || rc.loading) return "<main></main>";
    if (rc.gone) return `<main><div class="quiet-line">There is no recipe ${esc(r.rid)}.</div></main>`;
    const ask = this._saveConfirm(rc);
    const mkAsk = this._mkAskRow();
    if (rc.ed && r.tab !== "File" && rc.text === rc.ed.opened) { clearTimeout(rc.ed.checkT); rc.ed = null; }
    if (r.tab === "File" || !rc.model) return `<main>${mkAsk}${ask}${this._recipeFile()}</main>`;
    const body = r.tab === "Steps" ? this._recipeSteps() : r.tab === "Words" ? this._recipeWords() : this._recipeSettings();
    return `<main>${mkAsk}${ask}${body}</main>`;
  }

  // -- Settings: one band per section, a row per input ----------------------------------------------

  /** The form's sections as fileformat.form_sections makes them: declared order, "Settings" when
   * none is declared, inputs in no declared section last under "Other". */
  _rcSections() {
    const m = this._rc.model;
    const inputs = m.inputs || [];
    if (!(m.sections || []).length) return [{ key: null, title: "Settings", sub: "", inputs }];
    const keys = new Set(m.sections.map((x) => x.key));
    const out = m.sections.map((x) => ({ ...x, inputs: inputs.filter((i) => i.section === x.key) }));
    const other = inputs.filter((i) => !keys.has(i.section));
    if (other.length) out.push({ key: "other", title: "Other", sub: "", inputs: other, other: true });
    return out;
  }

  _recipeSettings() {
    const rc = this._rc;
    const m = rc.model;
    const n = rc.used_by.length;
    const from = m.from ? `Your <b>${esc(m.name)}</b> recipe, added from the Library` : `Your <b>${esc(m.name)}</b> recipe`;
    const sub = !n ? "Not used by any automation yet."
      : m.from ? `Used by ${n} automation${n === 1 ? "" : "s"} · ${esc(rc.used_by.join(", "))}. When the Library’s ${esc(m.name)} improves, you’ll see what changed and decide whether to take it.`
        : `Used by ${n} automation${n === 1 ? "" : "s"} · ${esc(rc.used_by.join(", "))}.`;
    const made = (rc.own_steps || []).length ? ` ${esc(rc.own_steps.join(", "))} ${rc.own_steps.length === 1 ? "was" : "were"} made from it, with own steps: a change here doesn’t reach ${rc.own_steps.length === 1 ? "it" : "them"}.` : "";
    const head = `<section><div class="band"><div class="row tall"><div class="grow"><div>${from}</div><div class="sub">${sub}${made}</div></div><button type="button" class="btn sm quiet" data-act="go" data-v="#recipes">All recipes</button></div></div></section>`;
    const paired = new Set((m.inputs || []).map((i) => i.pair).filter(Boolean));
    const savedKeys = new Set((rc.saved?.inputs || []).map((i) => i.key));
    const secs = this._rcSections().map((sec, k) => {
      const rows = sec.inputs.filter((i) => !paired.has(i.key)).map((i) => this._inputRow(i, !savedKeys.has(i.key))).join("");
      const add = k === 0 ? `<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => this._addInput(sec.key))}>+ Add a setting</button><span class="small">or click a chip on Steps and choose “Make it a setting”</span></div>` : "";
      return `<section><div class="sl">${esc(sec.title)}${sec.sub ? ` <span class="est">— ${esc(sec.sub)}</span>` : ""}</div><div class="band"><div class="ihead"><span></span><span>Setting</span><span>Kind</span><span>Default</span><span></span></div>${rows}${add}</div></section>`;
    }).join("");
    const card = this._cards().find((c) => c.recipe_id === rc.rid);
    const addSec = rc.addSec ? `<section><div class="band"><div class="form">${[["key", "Key"], ["title", "Title"], ["sub", "Sub"]].map(([f, label]) =>
      `<div class="field"><span class="fl">${label}</span><div class="inpu"><input class="inp" data-rsec="${f}" value="${esc(rc.addSec[f] || "")}" aria-label="${label}" style="width:100%"></div></div>`).join("")}</div><div class="rwadd" style="padding-top:0"><button type="button" class="btn sm quiet" ${this._on(() => { rc.addSec = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._addSection())}>Add</button>${ferrHtml(rc.addSec.err)}</div></div></section>` : "";
    return `${head}${secs}${addSec}<div class="rwadd" style="padding:0"><button type="button" class="btn sm" ${this._on(() => { rc.addSec = rc.addSec ? null : { key: "", title: "", sub: "" }; this._render(); })}>+ Add a section</button>${
      card ? `<button type="button" class="btn sm quiet" data-act="go" data-v="${esc(hashOf({ aid: card.id, part: "Settings" }))}">Preview the form</button>` : ""}</div>`;
  }

  /** What a setting's row says: its name, the small line under it, its kind and its default. */
  _inputWords(i, inputs) {
    const pair = i.pair ? (inputs || []).find((x) => x.key === i.pair) : null;
    const k = KIND_UNITS[i.kind];
    const house = HOUSE_DEFAULTS.some(([hk]) => i.default === `house.${hk}`);
    const label = i.label || i.key.replace(/_/g, " ");
    const small = i.help || (house ? "Shows “Same as Settings” until changed"
      : i.optional ? "Optional · left out of the steps when none is picked"
        : i.default == null && k === undefined ? "Required" : "");
    const num = (v) => (typeof v === "number" ? g(v) : "");
    const empty = (v) => v == null || v === "" || (Array.isArray(v) && !v.length) || (typeof v === "object" && !Array.isArray(v) && !Object.keys(v).length);
    const dv = house ? "house"
      : k !== undefined && typeof i.default === "number" ? (pair && typeof pair.default === "number" ? `${num(i.default)} · ${num(pair.default)}${k ? ` ${k}` : ""}` : `${num(i.default)}${k ? ` ${k}` : ""}`)
        : typeof i.default === "boolean" ? (i.default ? "on" : "off")
          : empty(i.default) ? (i.optional ? "none" : "—") : typeof i.default === "string" ? i.default : "set";
    return { label, small, tt: pair ? `${i.kind} × 2` : i.kind, dv };
  }

  _inputRow(i, isNew) {
    const rc = this._rc;
    const { label, small, tt, dv } = this._inputWords(i, rc.model.inputs);
    const open = rc.edit === i.key;
    const row = `<div class="irow${isNew ? " new" : ""}" data-step="${esc(i.key)}"><span class="grip" aria-hidden="true" draggable="true">⋮⋮</span><span class="nm">${esc(label)}${isNew ? ` <span class="nb">New</span>` : ""}${small ? `<small>${esc(small)}</small>` : ""}</span><span class="tt">${esc(tt)}</span><span class="dv">${esc(dv)}</span><span style="display:flex;gap:4px;align-items:center">${this._inputArrows(i)}<button type="button" class="btn sm quiet" aria-expanded="${open}" ${this._on(() => { rc.edit = open ? null : i.key; this._render(); })}>${open ? "Done" : "Edit"}</button></span></div>`;
    return row + (open ? this._inputEditor(i, isNew) : "");
  }

  /** ↑ ↓ on a phone, where a grip can't be dragged: a setting moves past its neighbour in its section. */
  _inputArrows(i) {
    const list = this._rc.model.inputs || [];
    const mates = list.filter((x) => (x.section || null) === (i.section || null) && !list.some((p) => p.pair === x.key));
    const k = mates.indexOf(i);
    if (k < 0) return "";
    const ib = (label, sym, to, off) => `<button type="button" class="ib" aria-label="${label}"${off ? " disabled" : ` ${this._on(() => this._dropInput(i.key, to))}`}>${sym}</button>`;
    // down: before the one after the next (or last of the section)
    const down = () => {
      const next = mates[k + 1];
      if (!next) return;
      const all = this._rc.model.inputs;
      all.splice(all.indexOf(i), 1);
      all.splice(all.indexOf(next) + 1 + (next.pair ? 1 : 0), 0, i);
      this._rcChanged();
    };
    return `<span class="ibs show-sm">${ib("Move up", "↑", mates[k - 1]?.key, k <= 0)}<button type="button" class="ib" aria-label="Move down"${k >= mates.length - 1 ? " disabled" : ` ${this._on(down)}`}>↓</button></span>`;
  }

  /** Edit: label, kind, default (a number, or a house setting), help line, section, optional. */
  _inputEditor(i, isNew) {
    const rc = this._rc;
    const m = rc.model;
    const set = (field, v) => { i[field] = v; this._rcChanged(); };
    const text = (field, label) => `<div class="field"><span class="fl">${label}</span><div class="inpu"><input class="inp" data-rin="${esc(i.key)}|${field}" value="${esc(i[field] ?? "")}" aria-label="${label}" style="width:100%"></div></div>`;
    const kinds = Object.keys(KIND_UNITS).concat(OTHER_KINDS);
    const kind = this._field("Kind", this._ddHtml(`dd:rkind:${i.key}`, i.kind, kinds.map((x) => ({ label: x, on: x === i.kind, pick: () => set("kind", x) })), "Kind"));
    let dflt = "";
    if (KIND_UNITS[i.kind] !== undefined) {
      const hk = HOUSE_DEFAULTS.find(([key]) => i.default === `house.${key}`);
      const dd = this._ddHtml(`dd:rhouse:${i.key}`, hk ? hk[1] : "A number", [{ label: "A number", on: !hk, pick: () => set("default", typeof i.default === "number" ? i.default : 0) },
        ...HOUSE_DEFAULTS.map(([key, words]) => ({ label: words, on: hk && hk[0] === key, pick: () => set("default", `house.${key}`) }))], "Default");
      const box = hk ? "" : `<input class="inp" inputmode="decimal" data-rin="${esc(i.key)}|default" value="${esc(typeof i.default === "number" ? g(i.default) : "")}" aria-label="Default" style="width:80px"><span class="small">${esc(KIND_UNITS[i.kind])}</span>`;
      dflt = this._field("Default", `${box}${dd}`);
    } else if (i.kind === "text" || i.kind === "choice") {
      dflt = text("default", "Default");
    }
    const secs = m.sections || [];
    const section = secs.length ? this._field("Section", this._ddHtml(`dd:rsec:${i.key}`, (secs.find((x) => x.key === i.section) || { title: "Other" }).title,
      secs.map((x) => ({ label: x.title, on: x.key === i.section, pick: () => set("section", x.key) })), "Section")) : "";
    const optional = `<label class="chk"><input type="checkbox"${i.optional ? " checked" : ""} ${this._on(() => set("optional", !i.optional))}><span>Optional<small>left out of the steps when none is picked</small></span></label>`;
    const remove = `<button type="button" class="btn sm quiet" ${this._on(() => { m.inputs = m.inputs.filter((x) => x !== i); rc.edit = null; this._rcChanged(); })}>Remove</button>`;
    return `<div class="irow-ed"><div class="form" style="padding:12px 0">${isNew ? text("key", "Key") : ""}${text("label", "Label")}${kind}${dflt}${text("help", "Help line")}${section}<div class="field">${optional}</div></div><div class="inpu">${remove}</div></div>`;
  }

  /** A field typed on a recipe tab: the model follows; leaving the field (change) writes it back. */
  _recipeInput(e) {
    const rc = this._rc;
    const el = e.target;
    if (!rc?.model) return;
    const d = el.dataset;
    if (d.rsec) { if (rc.addSec) rc.addSec[d.rsec] = el.value; return; }
    if (d.rfix !== undefined) { if (rc.chip) rc.chip.fixed = el.value; return; }
    if (d.rtpl) {
      setAt(rc.model.words, d.rtpl, el.value);
      // "{" just typed: the inputs to pick from open under the editor
      const at = el.selectionStart ?? el.value.length;
      const hole = el.value.slice(0, at).endsWith("{");
      if (hole !== (rc.hole?.path === d.rtpl)) { rc.hole = hole ? { path: d.rtpl, at } : null; this._render(); }
      if (e.type === "change") this._rcChanged();
      return;
    }
    const [key, field] = d.rin.split("|");
    const i = (rc.model.inputs || []).find((x) => x.key === key);
    if (!i) return;
    let v = el.value;
    if (field === "default" && KIND_UNITS[i.kind] !== undefined) {
      const n = Number(String(v).trim().replace(",", "."));
      if (String(v).trim() === "" || !Number.isFinite(n)) return;
      v = n;
    }
    if (field === "key") {
      if (e.type !== "change") return;
      v = String(v).trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_");
      if (!v || rc.model.inputs.some((x) => x !== i && x.key === v)) return;
      if (rc.edit === i.key) rc.edit = v;
    }
    i[field] = v === "" && field !== "label" ? null : v;
    if (e.type === "change") this._rcChanged();
  }

  _addInput(section) {
    const rc = this._rc;
    const taken = new Set(rc.model.inputs.map((i) => i.key));
    let n = 1;
    while (taken.has(`setting_${n}`)) n += 1;
    const i = { key: `setting_${n}`, kind: "number", default: 0, label: "", help: "", section: section || null, optional: false, placeholder: null, pair: null, least: null, options: [] };
    rc.model.inputs.push(i);
    rc.edit = i.key;
    this._rcChanged();
  }

  _addSection() {
    const rc = this._rc;
    const a = rc.addSec;
    const key = String(a.key || a.title || "").trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "");
    if (!key || (rc.model.sections || []).some((x) => x.key === key)) { a.err = !key ? "Give it a key." : "There’s a section with that key."; this._render(); return; }
    rc.model.sections = [...(rc.model.sections || []), { key, title: a.title || key, sub: a.sub || "" }];
    rc.addSec = null;
    this._rcChanged();
  }

  /** A setting dragged by its grip onto another: it goes before that one, into its section. */
  _dropInput(fromKey, toKey) {
    const rc = this._rc;
    if (!rc?.model || fromKey === toKey) return;
    const list = rc.model.inputs;
    const from = list.find((i) => i.key === fromKey), to = list.find((i) => i.key === toKey);
    if (!from || !to) return;
    list.splice(list.indexOf(from), 1);
    list.splice(list.indexOf(to), 0, from);
    if ((rc.model.sections || []).length) from.section = to.section;
    this._rcChanged();
  }

