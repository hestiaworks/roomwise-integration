  // ---- Own steps: the line that says so, Follow again, Save as a new recipe -------------------------

  /** "Own steps · made from Staircase. Changes to the recipe don’t reach it." with its two actions; Follow
   *  asks inline (listing what is dropped). Nothing for an automation that never followed a recipe. */
  _ownBanner(d) {
    const o = d?.own_steps;
    if (!o) return "";
    const asked = this._fol?.aid === d.id;
    const follow = o.can_follow ? `<button type="button" class="btn sm" aria-expanded="${asked}" ${this._on(() => { this._fol = asked ? null : { aid: d.id }; this._render(); })}>Follow ${esc(o.name)} again</button>` : "";
    const save = `<button type="button" class="btn sm" ${this._on(() => { this._rec.add = { name: d.name, from: d.id, err: "" }; this._go("#recipes"); })}>Save as a new recipe</button>`;
    const sure = asked ? `<div class="confirm-row" role="alertdialog" aria-label="Follow ${esc(o.name)} again"><span class="grow"><b>Follow ${esc(o.name)} again?</b> Its own steps and every change you made to them are dropped. ${o.stored
      ? `It uses ${esc(o.name)} with the settings it had before.`
      : `It goes back to ${esc(o.name)}; its settings start from the recipe’s defaults and what its steps still say, and you check them before saving.`}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._fol = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._followAgain(d))}>Follow again</button></div>` : "";
    return `${this._askRow(`f:${d.id}`)}<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow"><b>Own steps</b> · made from ${esc(o.name)}. Changes to the recipe don’t reach it.</span>${follow}${save}</div>${sure}`;
  }

  /** automation/follow: back to the recipe with the settings it had. One made own before 0.3.3 has none
   *  kept: its settings open as a draft (the recipe’s defaults and what its steps still say), saved with Save. */
  async _followAgain(d, confirm = false) {
    const res = await this._ws({ type: "roomwise/automation/follow", automation_id: d.id, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._error = Object.values(res.errors)[0]; this._render(); return; }
    if (res.confirm) { this._saveAsk = { where: `f:${d.id}`, ...res, go: () => this._followAgain(d, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._fol = null;
    if (res.stored === false) {
      this._folNew = { aid: d.id, recipe_id: res.recipe_id, form: res.form, missing: res.missing || [], name: d.name, area_id: d.area_id ?? null };
      this._go(`#new/${res.recipe_id}`);
      return;
    }
    this._afterFollow(d.id);
  }

  _fieldLabel(key) { return String(key).replace(/_/g, " "); }

  /** Following again from steps that didn't say everything: the settings still to fill in (lights, say), which hold Save. */
  _held() {
    const f = this._folNew;
    const form = this._draft?.form || {};
    const empty = (v) => !v || (typeof v === "object" && !Array.isArray(v) && !Object.values(v).some((p) => (p?.regular || []).length || (p?.dimmable || []).length));
    return f && f.recipe_id === this._s.route.recipe ? (f.missing || []).filter((k) => empty(form[k])) : [];
  }

  _afterFollow(aid) {
    this._draft = null;
    this._editFor = null;
    this._ay = null;
    delete this._details[aid];
    this._folNew = null;
    this._go(hashOf({ aid, part: "Settings" }));
  }

  /** The draft's Save while following again (the recipe’s form, sent as it stands). */
  async _saveFollow(confirm = false) {
    const f = this._folNew;
    const d = this._draft;
    if (!f || !d || this._held().length) return;
    const res = await this._ws({ type: "roomwise/automation/follow", automation_id: f.aid, form: d.form, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    if (res.confirm) { this._saveAsk = { where: `new:${f.recipe_id}`, ...res, go: () => this._saveFollow(true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._afterFollow(f.aid);
  }

  // ---- YAML: an automation as text -----------------------------------------------------------------

  /** The automation as YAML (automation/dump); `steps`: a recipe automation's built rows too. Kept while
   *  you stay on the tab (a pushed update doesn't replace what you are typing). */
  async _loadYaml(steps = false) {
    const aid = this._s.route.aid;
    if (aid == null || !this._hass) return;
    if (this._ay && this._ay.aid === aid && !steps) return;
    this._ay = { aid, loading: true, text: "", saved: "", problems: [], ed: null, steps };
    this._render();
    const res = await this._ws({ type: "roomwise/automation/dump", automation_id: aid, ...(steps ? { steps: true } : {}) });
    if (!this._ay || this._ay.aid !== aid) return;
    if (!res) { this._ay = null; this._render(); return; }
    Object.assign(this._ay, { loading: false, text: res.text, saved: res.text, rev: res.rev });
    this._ay.ed = { kind: null, ac: null, acSeq: 0, checkT: null, quiet: false, opened: res.text, focusAt: null };
    this._render();
    const kind = await editorKind();
    if (this._ay?.aid === aid && this._ay.ed) { this._ay.ed.kind = kind; this._render(); }
  }

  /** automation/load with `dry`: the problems by line, nothing saved. */
  _yamlCheck(y, text) {
    y.pending = (async () => {
      const res = await this._ws({ type: "roomwise/automation/load", automation_id: y.aid, text, dry: true });
      if (this._ay !== y || y.text !== text || !res) return;
      y.problems = res.problems || [];
      this._render();
    })();
    return y.pending;
  }

  /** Save: the server reads and checks the text first; its problems (with their lines) come back and nothing is saved. */
  async _yamlSave(confirm = false) {
    const y = this._ay;
    if (!y || y.saving) return;
    if (y.ed) { clearTimeout(y.ed.checkT); y.ed.checkT = null; }
    y.saving = true;
    const res = await this._ws({ type: "roomwise/automation/load", automation_id: y.aid, text: y.text, rev: y.rev, ...(confirm ? { confirm: true } : {}) });
    y.saving = false;
    if (!res) { this._render(); return; }
    if (res.problems) { y.problems = res.problems; this._render(); return; }
    if (res.confirm) { this._saveAsk = { where: `y:${y.aid}`, ...res, go: () => this._yamlSave(true) }; this._render(); window.scrollTo?.(0, 0); return; }
    const aid = y.aid;
    this._ay = null;
    delete this._details[aid];
    this._savedAt = Date.now();
    await this._loadDetail();
    await this._loadYaml();
  }

  _aYaml(d) {
    const y = this._ay;
    const banner = this._ownBanner(d);
    if (!y || y.aid !== d.id || y.loading) return `<main>${banner}<div class="quiet-line">Reading the YAML…</div></main>`;
    const dirty = y.text !== y.saved;
    const probs = y.problems || [];
    const name = d.recipe_id ? d.recipe_from?.name || this._recipeName(d.recipe_id) : "";
    const hasSteps = /^steps:/m.test(y.text);
    // a recipe automation: its form here is the Settings form; steps written here make them its own
    const notice = d.recipe_id
      ? (hasSteps ? `<div class="quiet-line">Changing a step makes these this automation’s own steps. ${esc(name)} and the other automations made from it stay as they are.</div>`
        : `<div class="quiet-line">This is the ${esc(name)} recipe and its settings, as on Settings. To change a step, <button type="button" class="lnk"${dirty ? " disabled" : ` ${this._on(() => this._loadYaml(true))}`}>show the steps here</button>${dirty ? " (save or revert first)" : ""}.</div>`) : "";
    const file = `${d.id}.yaml`;
    const first = probs.length ? Number(probs[0].line) : 0;
    const { box } = this._codeBox(y, file, `Automation YAML editor${first ? `, line ${first} has a problem` : ""}`);
    const can = dirty && !probs.length && !y.saving;
    const state = dirty ? (probs.length ? `${probs.length} problem${probs.length === 1 ? "" : "s"}: nothing is saved while anything is wrong` : "Checked on the server before it is saved")
      : this._savedAt && Date.now() - this._savedAt < 3000 ? "✓ Saved" : "No unsaved changes";
    const actions = `<div class="rwadd"><button type="button" class="btn sm primary"${can ? ` ${this._on(() => this._yamlSave())}` : " disabled"}>Save</button><button type="button" class="btn sm quiet"${dirty ? ` ${this._on(() => { this._ay = null; this._loadYaml(y.steps); })}` : " disabled"}>Revert</button><span class="small">${esc(state)}</span></div>`;
    const ha = y.ed?.kind === "ha" ? " The page uses Home Assistant’s own code editor, so it looks and behaves like its YAML editor." : "";
    return `<main>${this._askRow(`y:${d.id}`)}${banner}${notice}<section><div class="sl">${esc(file)} <span class="est">— checked as you type; nothing is saved while anything is wrong</span></div><div class="band">${box}${actions}</div></section>
      <div class="replaces">Entity ids are written as they are. A MAKES step makes a helper in Home Assistant, so it is shown but can’t be changed here.${ha}</div></main>`;
  }

  /** A save the server asked about first (`{confirm, used}`: helpers it would take out of Home
   *  Assistant, a zone it would delete): the question, where they're used, Cancel and go on. */
  _askRow(where) {
    const a = this._saveAsk;
    if (!a || a.where !== where) return "";
    // asked about the draft as it was: a change since makes the question stale, and its button
    // would send the changed draft with confirm. The question goes; Save asks again.
    if (a.snap === undefined) a.snap = this._askSnap(where);
    else if (a.snap !== this._askSnap(where)) { this._saveAsk = null; return ""; }
    const used = (a.used || []).length ? ` Used in ${esc(a.used.join(", "))}.` : "";
    const button = a.button || (/^Delete /.test(a.confirm) ? "Delete" : "Save");
    return `<div class="confirm-row" role="alertdialog" aria-label="${esc(button)}"><span class="grow">${esc(a.confirm).replace(/^(.+?\?)/, "<b>$1</b>")}${used}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._saveAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(async () => { this._saveAsk = null; if (a.snap === this._askSnap(where)) await a.go(); this._render(); })}>${esc(button)}</button></div>`;
  }

  /** What a save question was asked about: the draft (Settings, Steps) or the zone being edited. */
  _askSnap(where) {
    if (/^[as]:/.test(where)) return JSON.stringify(this._draft ?? null);
    if (where.startsWith("y:")) return this._ay?.text ?? "";
    if (where === "tariff") return JSON.stringify(this._zed ? { ...this._zed, err: null, overlap: null } : null);
    return "";
  }

  /** The foot of every automation's Settings: Delete, asked first in a confirm-row. */
  _deleteSection(d) {
    const ask = this._confirmDel;
    const busy = this._s.busy === d.id ? " disabled" : "";
    const back = d.on && d.old ? `<button type="button" class="btn sm"${busy} ${this._on(() => this._switch(d.id, false, true).then(() => this._loadDetail()))}>Switch off, turn the old one on</button>` : "";
    const again = d.old && d.can_import ? `<button type="button" class="btn sm"${busy} ${this._on(() => this._delete(d, true))}>Delete, import the old one again</button>` : "";
    const used = this._delAsk;
    if (used) {
      return `<section><div class="band"><div class="confirm-row" role="alertdialog" aria-label="Delete"><span class="grow">${esc(used.confirm).replace(/^(.+?\?)/, "<b>$1</b>")}${
        (used.used || []).length ? ` Used in ${esc(used.used.join(", "))}.` : " Nothing else in Home Assistant uses them."}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._delAsk = null; this._confirmDel = false; this._render(); })}>Cancel</button><button type="button" class="btn sm primary"${busy} ${this._on(() => this._delete(d, used.again, true))}>Delete</button></div></div></section>`;
    }
    const confirm = ask ? `<div class="confirm-row" role="alertdialog" aria-label="Delete"><span class="grow"><b>Delete ${esc(d.name)}?</b> It is switched off first; the old automation stays as it is.${
      d.on && d.old ? ` To run “${esc(d.old)}” again, switch this off with “turn the old one on” first.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._confirmDel = false; this._render(); })}>Cancel</button>${back}${again}<button type="button" class="btn sm primary"${busy} ${this._on(() => this._delete(d, false))}>Delete</button></div>` : "";
    return `<section><div class="band"><div class="row"><div class="grow small">Deleting it can’t be undone.</div><button type="button" class="btn sm" aria-expanded="${!!ask}" ${this._on(() => { this._confirmDel = !ask; this._render(); })}>Delete automation</button></div>${confirm}</div></section>`;
  }

  /** automation/delete; with `again`, the old automation it came from is imported again (switched off). */
  async _delete(d, again, confirm = false) {
    this._s.busy = d.id;
    this._render();
    const res = await this._ws({ type: "roomwise/automation/delete", automation_id: d.id, import_again: again, ...(confirm ? { confirm: true } : {}) });
    this._s.busy = null;
    if (!res) { this._render(); return; }  // refused: its words are in the notice
    // one that makes helpers asks first, and says where they are used
    if (res.confirm) { this._delAsk = { ...res, again }; this._render(); return; }
    this._delAsk = null;
    this._confirmDel = false;
    this._draft = null;
    this._editFor = null;
    delete this._details[d.id];
    this._s.open = (res.ids || [])[0] || null;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

