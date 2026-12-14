  // ---- Blocks: My blocks and the Library (#blocks), as the Recipes screen is ------------------------

  async _loadBlocks(again = false) {
    if (this._blocks && !again) return;
    const res = await this._ws({ type: "roomwise/blocks" });
    if (res) { this._blocks = { mine: res.mine || [], library: res.library || [] }; this._render(); }
  }

  _blocksScreen() {
    const b = this._blocks;
    if (!b) return "<main></main>";
    const bc = this._blk;
    // "steps" / "states": a quiet tag in the Steps rows' keyword look
    const tag = (kind) => `<span class="kw br">${kind === "states" ? "states" : "steps"}</span>`;
    const mine = b.mine.map((r) => {
      const open = bc.upd === r.id;
      const upd = r.update ? `<button type="button" class="upd" aria-expanded="${open}" ${this._on(() => this._openBlockUpdate(open ? null : r.id))}>Update available</button>` : "";
      // never removed while a recipe or block uses it: the button is off and the row says who
      const users = [...(r.used_by?.recipes || []), ...(r.used_by?.blocks || []), ...(r.used_by?.own || [])];
      const sub = r.sub;  // what it does · used by N recipes
      const asked = bc.rm && bc.rm.id === r.id;
      const remove = `<button type="button" class="btn sm quiet"${users.length ? ` disabled title="${esc(`Used by ${andList(users)} — change those first.`)}"` : ` aria-expanded="${!!asked}" ${this._on(() => this._askRemoveBlock(r.id))}`}>Remove</button>`;
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro">${tag(r.kind)}<span class="w">${esc(sub)}</span></div><div class="acts">${upd}<button type="button" class="btn sm" data-act="go" data-v="#b/${esc(encodeURIComponent(r.id))}/settings">Edit</button>${remove}</div></div>${open ? this._updatePanel(r, bc, (id, yes) => this._takeBlockUpdate(id, yes)) : ""}${asked ? this._removeRow(r, bc, (id) => this._removeBlock(id)) : ""}`;
    }).join("");
    const lib = b.library.map((r) => `<div class="lib"><b>${esc(r.name)}</b><div class="say ro">${tag(r.kind)}<span class="w">${esc(r.sub)}</span></div><div class="acts">${r.added
      ? `<button type="button" class="btn sm" disabled>Added</button>`
      : `<button type="button" class="btn sm" ${this._on(() => this._addBlock(r.id))}>Add to My blocks</button>`}</div></div>`).join("");
    return `<main>
      <section><div class="sl">My blocks <span class="est">— blocks your recipes use as steps; all of them can be changed</span></div><div class="band">${mine}<div class="rwadd"><button type="button" class="btn sm" aria-expanded="${!!bc.add}" ${this._on(() => { bc.add = bc.add ? null : { name: "", kind: "steps", err: "" }; this._render(); })}>+ New block</button><span class="small">built from steps, or as states</span></div>${bc.add ? this._newBlockForm() : ""}</div></section>
      <section><div class="sl">Library <span class="est">— blocks that come with Roomwise</span></div><div class="band"><div class="quiet-line">Blocks are pieces of recipes. A recipe uses one as a step.</div>${lib}</div></section>
      <div class="replaces">Change a block and the recipes and automations that use it follow, after Roomwise has asked. “Update available”: the Library’s version improved; you see what changed and decide.</div>
    </main>`;
  }

  async _addBlock(libraryId) {
    const res = await this._ws({ type: "roomwise/block/add", block_id: libraryId });
    if (res) await this._loadBlocks(true);
  }

  /** "Remove" on a My blocks row: the server's question first (`{confirm, used, refusal}`). */
  async _askRemoveBlock(id) {
    if (this._blk.rm?.id === id) { this._blk.rm = null; this._render(); return; }
    const res = await this._ws({ type: "roomwise/block/remove", block_id: id });
    if (!res) return;
    if (res.refusal || (res.used || []).length) {
      this._blk.rm = null;
      await this._loadBlocks(true);
      this._error = res.refusal || `Used by ${andList(res.used)} — change those first.`;  // an iPhone has no button title
      this._render();
      return;
    }
    const name = this._blocks?.mine.find((x) => x.id === id)?.name || id;
    this._blk.rm = { id, confirm: res.confirm || `Remove ‘${name}’ from My blocks? Its file is deleted. A Library block can be added again.` };
    this._render();
  }

  async _removeBlock(id) {
    const res = await this._ws({ type: "roomwise/block/remove", block_id: id, confirm: true });
    this._blk.rm = null;
    if (res && this._rc?.kind === "block" && this._rc.rid === id) this._rc = null;
    await this._loadBlocks(true);
  }

  /** "+ New block": a name, and what it is made of, steps or states. */
  _newBlockForm() {
    const a = this._blk.add;
    const made = [["steps", "Steps"], ["states", "States"]];
    const made_of = `<div class="field"><span class="fl">Made of</span><span class="hint">Steps: one thing after another, like a recipe. States: a machine that moves between states and remembers where it is.</span><div class="inpu">${
      this._ddHtml("dd:newblock", a.kind === "states" ? "States" : "Steps", made.map(([k, label]) => ({ label, on: a.kind === k, pick: () => { a.kind = k; } })), "Made of")}</div></div>`;
    return `<div class="newrec"><div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-bname value="${esc(a.name)}" aria-label="Name" style="width:100%">${ferrHtml(a.err)}</div></div>${made_of}</div><div class="rwadd"><button type="button" class="btn sm quiet" ${this._on(() => { this._blk.add = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._newBlock())}>Add</button></div></div>`;
  }

  async _newBlock() {
    const a = this._blk.add;
    const input = this._root.querySelector("[data-bname]");
    if (input) a.name = input.value;
    const res = await this._ws({ type: "roomwise/block/new", name: a.name, kind: a.kind });
    if (!res) return;
    if (res.errors) { a.err = Object.values(res.errors)[0]; this._render(); return; }
    this._blk.add = null;
    await this._loadBlocks(true);
    this._go(`#b/${encodeURIComponent(res.id)}/settings`);
  }

  async _openBlockUpdate(id) {
    this._blk.upd = id;
    this._blk.update = null;
    this._render();
    if (!id) return;
    const res = await this._ws({ type: "roomwise/block/get", block_id: id });
    if (res && this._blk.upd === id) { this._blk.update = res.update; this._render(); }
  }

  async _takeBlockUpdate(id, take, confirm = false) {
    const res = await this._ws({ type: "roomwise/block/update", block_id: id, take, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.confirm) { this._saveAsk = { where: `update:${id}`, ...res, button: "Take it", go: () => this._takeBlockUpdate(id, take, true) }; this._render(); return; }
    if (res.problems && !res.ok) { this._error = (res.problems[0] || {}).text || null; this._render(); return; }
    if (this._rc?.kind === "block" && this._rc.rid === id) this._rc = null;
    this._blk.upd = null;
    this._blk.update = null;
    await this._loadBlocks(true);
  }

  /** A new automation's Settings: the recipe's form, not saved until Save (then created switched off). */
  _draftScreen() {
    const rid = this._s.route.recipe;
    if (!this._draft || this._editFor !== `new:${rid}`) return this._recipes && !this._recipeName(rid) ? `<main><div class="quiet-line">There is no recipe ${esc(rid)}.</div></main>` : "<main></main>";
    const f = this._folNew && this._folNew.recipe_id === rid ? this._folNew : null;
    if (f) {
      const note = `<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow"><b>Follow ${esc(this._recipeName(rid))} again.</b> These settings start from the recipe’s defaults and what ${esc(f.name)}’s steps still say. Check them, then Save: its own steps are dropped.${this._held().length ? ` The steps no longer say ${esc(this._held().map((k) => this._fieldLabel(k)).join(", "))}: pick ${this._held().length === 1 ? "it" : "them"} to save.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._folNew = null; this._go(hashOf({ aid: f.aid, part: "Settings" })); })}>Cancel</button></div>`;
      return `<main>${this._askRow(`new:${rid}`)}${note}${this._recipeForm(rid, { isNew: true })}</main>`;
    }
    return `<main>${this._nameSection()}${this._recipeForm(rid, { isNew: true })}</main>`;
  }

  /** The Name section heading a draft; with `room`, the automation's area below it (Where). */
  _nameSection({ room = false } = {}) {
    const field = `<div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-field="name" data-text value="${esc(this._draft.name)}" aria-label="Name" style="width:100%">${ferrHtml(this._fieldErrFor("name"))}</div></div></div>`;
    const cur = this._draft.area_id ?? null;
    const where = room && this._cand.light ? `<div class="row tall"><div class="grow"><div>Where</div><div class="flt" role="group" aria-label="Area" style="margin-top:6px">${
      this._areaList().map((a) => `<button type="button" class="fbtn${a.id === cur ? " on" : ""}" aria-pressed="${a.id === cur}" ${this._on(() => this._setDraft("area_id", a.id))}>${esc(a.name)}</button>`).join("")}</div>${ferrHtml(this._fieldErrFor("area_id"))}</div></div>` : "";
    return `<section><div class="sl">Name</div><div class="band">${field}${where}</div></section>`;
  }

  // ---- drafts: an automation's Settings, a new one's, the house's --------------------------------

  _editKey() {
    const r = this._s.route;
    if (r.aid != null) return r.part === "Settings" ? `a:${r.aid}` : r.part === "Steps" ? `s:${r.aid}` : null;
    if (r.top === "New" && r.recipe) return `new:${r.recipe}`;
    if (r.top === "Settings") return "house";
    return null;
  }

  /** The draft for the screen on show, made once its data is in; leaving the screen drops it. */
  _ensureDraft() {
    const key = this._editKey();
    if (key === this._editFor && (this._draft || !key)) return;
    const base = key ? this._baseFor(key) : null;
    if (key && !base) return;  // not loaded yet
    this._editFor = base ? key : null;
    this._settings = base ? base.saved : null;
    this._draft = base ? clone(base.draft) : null;
    this._fieldErr = null;
    this._pick = null;
    this._dd = null;
    this._stepsView = null;
    this._chipEdit = null;
    this._rowErrors = {};
    this._addOpen = !!window.PREVIEW?.addMenu;
    this._addMore = false;
    this._stopListen?.();
  }

  _baseFor(key) {
    if (key === "house") {
      const h = this._house?.house || this._data?.house;
      if (!h) return null;
      return { draft: { house: clone(h) }, saved: { house: clone(h) } };
    }
    if (key === "new:steps") {
      if (!this._cand.light) return null;
      const area = this._areaList().find((a) => a.id === this._parea());
      const draft = { name: `${area && area.id != null ? area.name : "House"} automation`, area_id: area ? area.id : null, rows: [] };
      return { draft, saved: { ...clone(draft), new: true } };
    }
    if (key.startsWith("s:")) {
      const d = this._details[key.slice(2)];
      if (!d || !Array.isArray(d.rows)) return null;
      return { draft: { rows: clone(d.rows) }, saved: { rows: clone(d.rows) } };
    }
    if (key.startsWith("new:")) {
      const tile = (this._recipes || []).find((t) => `new:${t.id}` === key);
      if (!tile || !this._cand.light) return null;
      const form = {};
      for (const f of tile.fields || []) form[f.key] = clone(f.default);
      if (this._folNew && this._folNew.recipe_id === key.slice(4)) {
        const fn = this._folNew;
        const draft = { name: fn.name, area_id: fn.area_id, form: { ...form, ...clone(fn.form) }, overrides: {} };
        return { draft, saved: { ...clone(draft), new: true } };
      }
      const area = this._areaList().find((a) => a.id === this._parea());
      const name = area && area.id != null ? `${area.name} ${tile.name.charAt(0).toLowerCase()}${tile.name.slice(1)}` : tile.name;
      const draft = { name, area_id: area ? area.id : null, form, overrides: {} };
      // A new one has something to save from the start: the automation itself.
      return { draft, saved: { ...clone(draft), new: true } };
    }
    const d = this._details[key.slice(2)];
    if (!d) return null;
    const form = clone(d.form || {});
    for (const k of d.house_from || []) form[k] = null;
    const draft = { name: d.name, area_id: d.area_id ?? null, form, overrides: clone(d.overrides || {}) };
    // a wall switch's dimmable lights: their own steps and start-low are kept apart (house/get)
    if (d.recipe_id === "wall_switch") {
      if (!this._house) return null;
      draft.lights = {};
      for (const e of this._stepLights(form)) if (this._house.lights?.[e]) draft.lights[e] = clone(this._house.lights[e]);
    }
    return { draft, saved: clone(draft) };
  }

  _revert() {
    if (!this._draft) return;
    if (this._folNew) { const aid = this._folNew.aid; this._folNew = null; this._go(hashOf({ aid, part: "Settings" })); return; }
    if (this._editFor && this._editFor.startsWith("new:")) { this._go("#new"); return; }
    const { new: _n, ...saved } = clone(this._settings);
    this._draft = saved;
    this._fieldErr = null;
    this._pick = null;
    this._stepsView = null;
    this._chipEdit = null;
    this._rowErrors = {};
    this._render();
  }

  /** A server's {errors: {field: words}} at its field: the first one shows, as the kit does. */
  _showErrors(errors, pathOf) {
    const [key, msg] = Object.entries(errors || {})[0] || [];
    if (!key) return;
    this._fieldErr = { field: pathOf(key), msg };
    this._render();
    requestAnimationFrame(() => this._gotoErr());
  }

  async _save() {
    if (!this._draft || this._saving) return;
    const local = this._checkLimits();
    if (local) { this._fieldErr = local; this._render(); requestAnimationFrame(() => this._gotoErr()); return; }
    this._saving = true;
    try {
      const key = this._editFor;
      if (key === "house") await this._saveHouse();
      else if (key === "new:steps") await this._saveNewSteps();
      else if (key.startsWith("s:")) await this._saveSteps(key.slice(2));
      else if (key.startsWith("new:")) await this._saveNew(key.slice(4));
      else await this._saveAutomation(key.slice(2));
    } finally {
      this._saving = false;
    }
  }

  _formPath(key) {
    if (key === "name" || key === "area_id") return key;
    const light = String(key).match(/^lights\.(.+)\.steps$/);
    if (light) return `lights/${light[1]}/steps`;
    return this._draft && this._draft.form && key in this._draft.form ? `form/${key}` : `overrides/${key}`;
  }

  async _saveNew(recipe) {
    if (this._folNew && this._folNew.recipe_id === recipe) { await this._saveFollow(); return; }
    const d = this._draft;
    const res = await this._ws({ type: "roomwise/automation/create", recipe, area_id: d.area_id, form: d.form, name: d.name });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    // Its own times and house settings go in a second step: create takes the form only.
    if (Object.keys(d.overrides || {}).length) {
      const more = await this._ws({ type: "roomwise/automation/save", automation_id: res.id, overrides: d.overrides });
      if (!more || more.errors || more.confirm) {
        // It exists now: a second Save here would make another one. Its own Settings take over.
        const why = more?.errors ? Object.values(more.errors)[0] : more?.confirm || this._error;
        this._draft = null;
        this._editFor = null;
        this._go(hashOf({ aid: res.id, part: "Settings" }));
        this._error = `Made, switched off; its own settings weren’t saved: ${why}`;
        this._render();
        return;
      }
    }
    this._draft = null;
    this._editFor = null;
    this._s.open = res.id;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  async _saveAutomation(id, confirm = false) {
    const d = this._draft;
    if (!d) return;
    const hasForm = !!(this._details[id]?.fields || []).length;
    const moved = (d.area_id ?? null) !== (this._settings.area_id ?? null) ? { area_id: d.area_id ?? null } : {};
    const res = await this._ws({ type: "roomwise/automation/save", automation_id: id, name: d.name, overrides: d.overrides, ...moved, ...(hasForm ? { form: d.form } : {}), ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    // helpers it would take out of Home Assistant: asked first, saved on the row's Save
    if (res.confirm) { this._saveAsk = { where: `a:${id}`, ...res, go: () => this._saveAutomation(id, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    if (!(await this._saveLights())) return;
    this._settings = clone(this._draft);
    this._savedAt = Date.now();
    this._fieldErr = null;
    setTimeout(() => this._render(), 3100);
    await this._loadDetail();
  }

  /** A dimmable light's own steps and start-low, kept apart from any automation (lights/save). */
  async _saveLights() {
    const now = this._draft.lights || {}, was = this._settings.lights || {};
    for (const entity of new Set([...Object.keys(now), ...Object.keys(was)])) {
      if (!countDiff(now[entity] || {}, was[entity] || {})) continue;
      const own = now[entity] || {};
      const res = await this._ws({ type: "roomwise/lights/save", entity, steps: own.steps || null, start_low: own.start_low || null });
      if (!res) return false;
      if (res.errors) { this._showErrors(res.errors, () => `lights/${entity}/steps`); return false; }
    }
    if (this._house) {
      // a light set back to the switch's has no steps of its own any more
      const lights = { ...(this._house.lights || {}) };
      for (const entity of Object.keys(was)) if (!(entity in now)) delete lights[entity];
      this._house.lights = { ...lights, ...clone(now) };
    }
    return true;
  }

  async _saveHouse() {
    const res = await this._ws({ type: "roomwise/house/save", house: this._draft.house });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => `house/${k}`); return; }
    this._settings = clone(this._draft);
    if (this._house) this._house.house = clone(this._draft.house);
    this._savedAt = Date.now();
    this._fieldErr = null;
    setTimeout(() => this._render(), 3100);
    this._render();
  }

