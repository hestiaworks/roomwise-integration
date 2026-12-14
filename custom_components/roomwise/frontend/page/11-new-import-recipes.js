  // ---- New automation ----------------------------------------------------------------------------

  _recipeName(id) {
    return (this._recipes || []).find((t) => t.id === id)?.name || "";
  }

  /** The areas a new automation can go in (Home Assistant's), then House. */
  _areaList() {
    const areas = (this._cand.light?.areas || []).map((a) => ({ id: a.area_id, name: a.name }));
    return [...areas, { id: null, name: "House" }];
  }

  _parea() {
    const list = this._areaList();
    const want = this._s.parea;
    return want !== undefined && list.some((a) => a.id === want) ? want : list[0].id;
  }

  _newPick() {
    const parea = this._parea();
    const areas = this._areaList().map((a) => `<button type="button" class="fbtn${a.id === parea ? " on" : ""}" aria-pressed="${a.id === parea}" ${this._on(() => this._set({ parea: a.id }))}>${esc(a.name)}</button>`).join("");
    const order = (id) => { const i = RECIPE_ORDER.indexOf(id); return i < 0 ? RECIPE_ORDER.length : i; };
    const tiles = [...(this._recipes || [])].sort((a, b) => order(a.id) - order(b.id) || String(a.name).localeCompare(String(b.name)));
    // My recipes are tiles as they were; the Library's not added yet are a group of their own, and
    // picking one adds it to My recipes first (recipe/add) and then opens its form.
    const mine = new Set((this._book?.mine || []).map((x) => x.id));
    const tile = (name, parts, go) => `<button type="button" class="tilepick" ${this._on(() => { this._s.parea = parea; go(); })}><b>${esc(name)}</b><span class="say ro">${partsHtml(parts)}</span></button>`;
    const own = tiles.filter((t) => mine.has(t.id)), lib = tiles.filter((t) => !mine.has(t.id));
    const list = this._recipes ? [...own.map((t) => tile(t.name, t.tile, () => this._go("#new/" + t.id))),
      tile("Your own steps", OWN_TILE, () => this._go("#new/steps")),
      tile("From Home Assistant", [{ text: "an automation you have, brought in switched off", cls: "w" }], () => this._go("#import"))].join("") : "";
    const fromLib = this._recipes && lib.length ? `<section><div class="sl">From the Library</div><div class="tiles2">${
      lib.map((t) => tile(t.name, t.tile, () => this._addAndOpen(t.id))).join("")}</div></section>` : "";
    return `<main>
      <section><div class="sl">1 · Where</div><div class="flt" role="group" aria-label="Area">${areas}</div></section>
      <section><div class="sl">2 · What should it do <span class="est">— pick one; the dashed parts are what you fill in next</span></div><div class="tiles2">${list}</div></section>
      ${fromLib}
    </main>`;
  }

  /** A Library recipe picked on New automation: copied to My recipes, then its form opens. */
  async _addAndOpen(libraryId) {
    const res = await this._ws({ type: "roomwise/recipe/add", recipe_id: libraryId });
    if (!res) return;
    await this._loadRecipes(true);
    this._go("#new/" + res.id);
  }

  // ---- Import from Home Assistant ------------------------------------------------------------------

  _importScreen() {
    const im = this._imp;
    const d = im.data;
    const names = Object.fromEntries([...(this._book?.library || []), ...(this._book?.mine || []), ...(this._recipes || [])].map((x) => [x.id, x.name]));
    const filter = this._ddHtml("dd:import", im.show === "all" ? "All" : "Not imported yet",
      [["new", "Not imported yet"], ["all", "All"]].map(([k, label]) => ({ label, on: im.show === k, pick: () => {
        if (im.show === k) return;
        im.show = k; im.open.clear(); this._loadImport();
      } })), "Which automations");
    const row = (c) => {
      const can = c.becomes === "recipe" || c.becomes === "own";
      const on = can && im.sel.has(c.ha_id);
      const open = im.open.has(c.ha_id);
      const tag = c.becomes === "already" ? `<span class="tagr done">already in Roomwise</span>`
        : c.becomes === "unreadable" ? `<span class="tagr no">can’t be read</span>`
          : `<span class="tagr">becomes ${esc(c.becomes === "own" ? "your own steps" : names[c.recipe] || String(c.recipe || "").replace(/_/g, " "))}</span>`;
      const small = c.becomes === "unreadable" ? c.why || c.note : c.note;
      const box = `<input type="checkbox" aria-label="${esc(c.alias)}"${on ? " checked" : ""}${can ? ` ${this._on(() => { if (im.sel.has(c.ha_id)) im.sel.delete(c.ha_id); else im.sel.add(c.ha_id); this._render(); })}` : " disabled"}>`;
      const prev = can ? `<button type="button" class="btn sm quiet" aria-expanded="${open}" ${this._on(() => { if (open) im.open.delete(c.ha_id); else im.open.add(c.ha_id); this._render(); })}>Preview</button>` : "<span></span>";
      const line = open ? `<div class="aexp-f" style="border-top:0;padding-top:0"><span class="say ro" style="padding-left:38px">${(c.preview || []).length ? partsHtml(c.preview) : `<span class="w">${esc(c.why || "Nothing to show.")}</span>`}</span></div>` : "";
      return `<div class="imp${can ? "" : " dim2"}">${box}<div class="nm">${esc(c.alias)}${small ? `<small>${esc(small)}</small>` : ""}</div>${tag}${prev}</div>${line}`;
    };
    const rows = (d?.rows || []);
    const n = rows.filter((c) => im.sel.has(c.ha_id) && (c.becomes === "recipe" || c.becomes === "own")).length;
    const body = !d ? `<div class="quiet-line">Reading Home Assistant’s automations…</div>`
      : `${rows.map(row).join("") || `<div class="quiet-line">Nothing to import.</div>`}<div class="rwadd"><button type="button" class="btn sm primary"${n && !im.busy ? ` ${this._on(() => this._import())}` : " disabled"}>Import ${n}</button><span class="small">They arrive switched off; the old ones keep running until you switch each one on.</span></div>`;
    return `<main><section><div class="sl">Import from Home Assistant <span class="est">— any time, the ones you pick; each comes in switched off</span></div><div class="band"><div class="row"><span class="small grow">${esc(d?.line || "")}</span>${filter}</div>${body}</div></section></main>`;
  }

  /** The ticked ones brought in (import/run), switched off; the list opens on the first of them. */
  async _import() {
    const im = this._imp;
    const ids = (im.data?.rows || []).filter((c) => im.sel.has(c.ha_id) && (c.becomes === "recipe" || c.becomes === "own")).map((c) => c.ha_id);
    if (!ids.length) return;
    im.busy = true;
    this._render();
    const res = await this._ws({ type: "roomwise/import/run", ids });
    im.busy = false;
    if (!res) return;
    im.sel.clear();
    im.open.clear();
    this._s.open = (res.created || [])[0] || null;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  // ---- Recipes: My recipes and the Library -------------------------------------------------------

  _recipesScreen() {
    const b = this._book;
    if (!b) return "<main></main>";
    const rc = this._rec;
    const mine = b.mine.map((r) => {
      const open = rc.upd === r.id;
      const upd = r.update ? `<button type="button" class="upd" aria-expanded="${open}" ${this._on(() => this._openUpdate(open ? null : r.id))}>Update available</button>` : "";
      // never removed while an automation links to it: the button is off and the row says who
      const users = r.used_by || [];
      const made = (r.own_steps || []).length ? ` · ${andList(r.own_steps)} made from it, with own steps` : "";
      const sub = (users.length ? `Used by ${andList(users)}` : r.sub) + made;
      const asked = rc.rm && rc.rm.id === r.id;
      const remove = `<button type="button" class="btn sm quiet"${users.length ? ` disabled title="${esc(`Used by ${andList(users)} — delete or change those first.`)}"` : ` aria-expanded="${!!asked}" ${this._on(() => this._askRemove(r.id))}`}>Remove</button>`;
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro"><span class="w">${esc(sub)}</span></div><div class="acts">${upd}<button type="button" class="btn sm" data-act="go" data-v="#r/${esc(encodeURIComponent(r.id))}/settings">Edit</button>${remove}</div></div>${open ? this._updatePanel(r) : ""}${asked ? this._removeRow(r) : ""}`;
    }).join("");
    const lib = b.library.map((r) => {
      // the server names the copy no automation uses yet, so the offer stays after a reload
      const copy = r.copy;
      const make = r.added && copy ? `<button type="button" class="btn sm" data-act="go" data-v="#new/${esc(encodeURIComponent(copy))}">Make an automation from it</button>` : "";
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro"><span class="w">${esc(r.sub)}</span></div><div class="acts">${r.added
        ? `<button type="button" class="btn sm" disabled>Added</button>${make}`
        : `<button type="button" class="btn sm" ${this._on(() => this._addRecipe(r.id))}>Add to My recipes</button>`}</div></div>`;
    }).join("");
    return `<main>
      <section><div class="sl">My recipes <span class="est">— every recipe your automations use; all of them can be changed</span></div><div class="band">${mine}<div class="rwadd"><button type="button" class="btn sm" aria-expanded="${!!rc.add}" ${this._on(() => { rc.add = rc.add ? null : { name: "", from: null, err: "" }; this._render(); })}>+ New recipe</button><span class="small">from scratch, or from an automation’s own steps</span></div>${rc.add ? this._newRecipeForm() : ""}</div></section>
      <section><div class="sl">Library <span class="est">— recipes that come with Roomwise; later, shared ones too</span></div><div class="band"><div class="quiet-line">Recipes are templates. An automation is made from one with New automation.</div>${lib}</div></section>
      <div class="replaces">Recipes your automations used at the update to 0.2 were added to My recipes by themselves. “Update available”: the Library’s version improved; you see what changed and decide.</div>
    </main>`;
  }

  async _addRecipe(libraryId) {
    const res = await this._ws({ type: "roomwise/recipe/add", recipe_id: libraryId });
    if (!res) return;
    await this._loadRecipes(true);  // the row offers "Make an automation from it" (its `copy`)
  }

  /** "Remove" on a My recipes row: the server's question first (`{confirm, used}`); one an
   *  automation links to is drawn with its button off (the list is read again). */
  async _askRemove(id) {
    if (this._rec.rm?.id === id) { this._rec.rm = null; this._render(); return; }
    const res = await this._ws({ type: "roomwise/recipe/remove", recipe_id: id });
    if (!res) return;
    if ((res.used || []).length) { this._rec.rm = null; await this._loadRecipes(true); return; }
    this._rec.rm = { id, confirm: res.confirm };
    this._render();
  }

  _removeRow(r, st = this._rec, remove = (id) => this._removeRecipe(id)) {
    const q = st.rm.confirm || "";
    return `<div class="confirm-row" role="alertdialog" aria-label="Remove ${esc(r.name)}"><span class="grow">${esc(q).replace(/^(.+?\?)/, "<b>$1</b>")}</span><button type="button" class="btn sm quiet" ${this._on(() => { st.rm = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => remove(r.id))}>Remove</button></div>`;
  }

  /** Confirmed: the file is deleted and the recipe forgotten; the lists and New automation's tiles follow. */
  async _removeRecipe(id) {
    const res = await this._ws({ type: "roomwise/recipe/remove", recipe_id: id, confirm: true });
    this._rec.rm = null;
    if (res && this._rc && this._rc.rid === id) this._rc = null;
    await this._loadRecipes(true);
  }

  /** "+ New recipe": a name, and what it starts from — nothing, or an automation's own steps. */
  _newRecipeForm() {
    const a = this._rec.add;
    const own = this._cards().filter((c) => !c.recipe_id);
    const from = own.find((c) => c.id === a.from);
    // "Starts from" is a choice only when there is one: with no automation of its own steps it is a hint
    const starts = own.length
      ? `<div class="field"><span class="fl">Starts from</span><span class="hint">From scratch: an empty recipe. From an automation: a copy of its steps, which you can turn into settings.</span><div class="inpu">${
        this._ddHtml("dd:newrecipe", from ? from.name : "From scratch", [{ label: "From scratch", on: !from, pick: () => { a.from = null; } },
          ...own.map((c) => ({ label: c.name, on: c.id === a.from, pick: () => { a.from = c.id; if (!a.name) a.name = c.name; } }))], "Starts from")}</div></div>`
      : `<div class="field"><span class="fl">Starts from</span><span class="hint">To start from an automation’s own steps, make one with Your own steps first.</span></div>`;
    // one panel (no divider inside): the buttons line up with the fields' left edge and sit in its padding
    return `<div class="newrec"><div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-rname value="${esc(a.name)}" aria-label="Name" style="width:100%">${ferrHtml(a.err)}</div></div>${starts}</div><div class="rwadd"><button type="button" class="btn sm quiet" ${this._on(() => { this._rec.add = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._newRecipe())}>Make it</button></div></div>`;
  }

  async _newRecipe() {
    const a = this._rec.add;
    const input = this._root.querySelector("[data-rname]");
    if (input) a.name = input.value;
    const res = await this._ws({ type: "roomwise/recipe/new", name: a.name, ...(a.from ? { from_automation: a.from } : {}) });
    if (!res) return;
    if (res.errors) { a.err = Object.values(res.errors)[0]; this._render(); return; }
    this._rec.add = null;
    await this._loadRecipes(true);
    this._go(`#r/${encodeURIComponent(res.id)}/settings`);
  }

  /** "Update available": what the Library's version changes, the text diff and what would be lost. */
  async _openUpdate(id) {
    this._rec.upd = id;
    this._rec.update = null;
    this._render();
    if (!id) return;
    const res = await this._ws({ type: "roomwise/recipe/get", recipe_id: id });
    if (res && this._rec.upd === id) { this._rec.update = res.update; this._render(); }
  }

  _updatePanel(r, st = this._rec, take = (id, yes) => this._takeUpdate(id, yes)) {
    const u = st.update;
    if (!u) return `<div class="quiet-line">Reading the update…</div>`;
    const changes = (u.changes || []).map((c) => `<li>${esc(c)}</li>`).join("");
    const lost = (u.lost || []).length ? `<div class="sub" style="margin-top:6px">Would be lost: ${esc(u.lost.join(", "))}.</div>` : "";
    return `<div class="confirm-row" role="region" aria-label="The update for ${esc(r.name)}"><div class="grow"><b>${esc(r.name)}: the Library’s version ${esc(u.library)}, yours is from version ${esc(u.mine)}.</b>${changes ? `<ul style="margin:6px 0 0;padding-left:18px">${changes}</ul>` : ""}${lost}</div><button type="button" class="btn sm quiet" ${this._on(() => take(r.id, false))}>Keep mine</button><button type="button" class="btn sm primary" ${this._on(() => take(r.id, true))}>Take it</button></div>${
      u.diff ? `<pre class="code" aria-label="What changes in the file">${esc(u.diff)}</pre>` : ""}${this._askRow(`update:${r.id}`)}`;
  }

  async _takeUpdate(id, take, confirm = false) {
    const res = await this._ws({ type: "roomwise/recipe/update", recipe_id: id, take, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.confirm) { this._saveAsk = { where: `update:${id}`, ...res, button: "Take it", go: () => this._takeUpdate(id, take, true) }; this._render(); return; }
    if (res.problems) { this._error = (res.problems[0] || {}).text || null; this._render(); return; }
    if (this._rc?.rid === id) this._rc = null;  // Edit opens the version taken
    this._rec.upd = null;
    this._rec.update = null;
    await this._loadRecipes(true);
  }

