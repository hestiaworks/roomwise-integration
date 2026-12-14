  // ---- Settings from the recipe: its sections, a field per input by its kind -----------------------

  /** What the form is drawn from: the automation's detail, or for a new one what recipe/get says. */
  _infoFor(rid, ctx) {
    const d = ctx.detail;
    if (d && Array.isArray(d.sections)) return d;
    this._finfo = this._finfo || {};
    if (!(rid in this._finfo) && this._hass) {
      this._finfo[rid] = null;
      this._hass.callWS({ type: "roomwise/recipe/get", recipe_id: rid }).then((res) => {
        const byKey = Object.fromEntries((res.inputs || []).map((i) => [i.key, i]));
        this._finfo[rid] = { sections: (res.sections || []).map((s) => ({ ...s, inputs: (s.inputs || []).map((k) => byKey[k]).filter(Boolean) })),
          inputs: res.inputs || [], new_inputs: [], recipe_from: null, also: {} };
        this._render();
      }).catch(() => { this._finfo[rid] = { sections: [], inputs: [] }; });
    }
    return this._finfo[rid];
  }

  /** The inputs a bespoke 0.1 form doesn't draw, in one section (`sec`) or, left over, as sections of their own. */
  _extras(ctx, sec = null) {
    const info = ctx.info;
    if (!info?.sections?.length || !this._draft?.form) return "";
    const known = new Set(BESPOKE_KEYS[ctx.rid] || []);
    const pick = (s) => this._shown(s.inputs, ctx).filter((i) => !known.has(i.key) && !ctx.used.has(i.key));
    if (sec != null) {
      const s = info.sections.find((x) => x.key === sec);
      const list = s ? pick(s) : [];
      list.forEach((i) => ctx.used.add(i.key));
      return this._inputsHtml(list, ctx);
    }
    return info.sections.map((s) => {
      const list = pick(s);
      list.forEach((i) => ctx.used.add(i.key));
      return list.length ? this._sectionHtml(s, this._inputsHtml(list, ctx)) : "";
    }).join("");
  }

  /** A section's inputs that show: not the second of a pair, not one the page sets by itself. */
  _shown(inputs, ctx) {
    const all = ctx.info.inputs || [];
    const seconds = new Set(all.map((i) => i.pair).filter(Boolean));
    const hidden = new Set((HIDDEN_INPUTS[ctx.rid] || (() => []))(this._draft.form || {}));
    return (inputs || []).filter((i) => !seconds.has(i.key) && !hidden.has(i.key));
  }

  _sectionHtml(s, inner) {
    return `<section><div class="sl">${esc(s.title)}${s.sub ? ` <span class="est">— ${esc(s.sub)}</span>` : ""}</div><div class="band">${inner}</div></section>`;
  }

  /** The form from the recipe's sections (any recipe without a 0.1 form of its own). */
  _inputsForm(info, ctx) {
    const d = ctx.detail;
    const helpers = (d?.made_for_ha || []).filter((h) => h.enabled);
    let madeDrawn = false;
    const out = info.sections.map((s) => {
      let inner = this._inputsHtml(this._shown(s.inputs, ctx), ctx);
      if (d && (s.key === "made" || s.title === "Made for Home Assistant") && helpers.length) {
        const onoff = s.inputs.filter((i) => i.kind === "on/off").map((i) => i.key);
        inner = this._madeFields(d, onoff) + inner;
        madeDrawn = true;
      }
      return inner ? this._sectionHtml(s, inner) : "";
    }).join("");
    const made = d && helpers.length && !madeDrawn
      ? this._sectionHtml({ title: "Made for Home Assistant", sub: "other automations and dashboards can use it" }, this._madeFields(d, [])) : "";
    return out + made;
  }

  /** Rows stand alone; fields gather into a .form grid between them, as the canvas does. */
  _inputsHtml(list, ctx) {
    let html = "", fields = [];
    const flush = () => { if (fields.length) html += `<div class="form">${fields.join("")}</div>`; fields = []; };
    for (const i of list) {
      const out = this._inputHtml(i, ctx);
      if (out.row) { flush(); html += out.row; } else if (out.field) fields.push(out.field);
    }
    flush();
    return html;
  }

  /** One input, drawn by its kind; one the recipe gained since this automation was saved says "New". */
  _inputHtml(i, ctx) {
    const info = ctx.info;
    const path = `form/${i.key}`;
    const isNew = (info.new_inputs || []).includes(i.key);
    const nb = isNew ? ' <span class="nb">New</span>' : "";
    const label = esc(i.label || human(i.key));
    const help = i.help ? esc(i.help) : "";
    const newField = (html) => (isNew ? html.replace('<span class="fl">', '<span class="fl" style="display:flex;align-items:center;gap:8px">') : html);
    if (ENTITY_KINDS[i.kind]) {
      const v = getAt(this._draft, path);
      const bits = [];
      const st = v ? this._hass?.states?.[v] : null;
      if (st && i.kind === "sensor" && st.state !== "" && Number.isFinite(Number(st.state))) {
        const unit = st.attributes?.unit_of_measurement;
        // a distance sensor reading 0 sees no one (an mmWave sensor sets it when presence goes off)
        bits.push(Number(st.state) === 0 && LENGTH_UNITS.includes(unit) ? "now nobody"
          : `now ${Number(st.state).toLocaleString("en-US")}${unit ? ` ${unit}` : ""}`);
      }
      if (v && info.also?.[v]) bits.push(info.also[v]);
      if (i.help) bits.push(lowerFirst(i.help).replace(/\.$/, ""));
      const title = `${label}${i.optional ? ' <span class="small">· optional</span>' : ""}${nb}`;
      return { row: this._entityRow(title, path, roleOf(i), { sub: bits.map(esc).join(" · "), optional: i.optional, empty: i.help || "Not picked" }) };
    }
    if (LIST_KINDS[i.kind]) {
      const [, cls, add] = LIST_KINDS[i.kind];
      const notes = (getAt(this._draft, path) || []).filter((e) => info.also?.[e]).map((e) => `<div class="sub">${esc(this._name(e))}: ${esc(info.also[e])}</div>`).join("");
      return { row: `<div class="row tall"><div class="grow"><div>${label}${nb}</div>${help ? `<div class="sub">${help}</div>` : ""}${this._chips(path, { cls, role: roleOf(i), add })}${notes}${ferrHtml(this._fieldErrFor(path))}</div></div>` };
    }
    if (i.kind === "on/off") {
      const v = getAt(this._draft, path);
      const on = v == null ? i.default === true : !!v;
      return { row: this._togRow(`${label}${nb}`, help, on, () => { setAt(this._draft, path, !on); this._render(); }, i.label || human(i.key)) };
    }
    if (KIND_UNITS[i.kind] !== undefined) {
      const house = (x) => (typeof x?.default === "string" && x.default.startsWith("house.") ? getAt(this._houseNow(), x.default.slice(6).replace(/\./g, "/")) : null);
      const pair = i.pair ? (info.inputs || []).find((x) => x.key === i.pair) : null;
      const one = (x, aria) => this._num(`form/${x.key}`, { label: aria, int: !["metres", "price"].includes(x.kind), step: x.kind === "metres" ? 0.1 : x.kind === "percent" ? 5 : 1,
        min: x.least ?? 0, max: x.kind === "percent" ? 100 : null, fallback: house(x) });
      const unit = (x) => (KIND_UNITS[x.kind] ? `<span class="small">${esc(KIND_UNITS[x.kind])}</span>` : "");
      const both = pair ? [i, pair] : [i];
      const names = pair ? pairLabels(i, pair) : [];
      const aria = (k) => `${i.label || human(i.key)}: ${names[k]}`;
      const controls = !pair ? `${one(i, i.label || human(i.key))}${unit(i)}`
        : KIND_UNITS[pair.kind] === KIND_UNITS[i.kind]
          ? `${this._pairBox(names[0], one(i, aria(0)))}${this._pairBox(names[1], one(pair, aria(1)), unit(i))}`
          : both.map((x, k) => this._pairBox(names[k], one(x, aria(k)), unit(x))).join("");
      const linked = both.filter((x) => house(x) != null);
      const extra = linked.length ? this._fromLine(linked.map((x) => `form/${x.key}`), linked.map(house)) : "";
      return { field: newField(this._field(`${label}${nb}`, controls, { hint: help, path, extra })) };
    }
    if (i.kind === "text") {
      const v = getAt(this._draft, path);
      return { field: newField(this._field(`${label}${nb}`, `<input class="inp" data-field="${esc(path)}" data-text value="${esc(v ?? "")}" aria-label="${label}" style="width:100%">`, { hint: help, path })) };
    }
    if (i.kind === "choice") {
      const v = getAt(this._draft, path) ?? i.default;
      const opts = (i.options || []).map((o) => ({ label: human(o), on: o === v, pick: () => setAt(this._draft, path, o) }));
      return { field: newField(this._field(`${label}${nb}`, this._ddHtml(`dd:${path}`, v ? human(v) : "Pick one", opts, i.label || human(i.key)), { hint: help, path })) };
    }
    if (i.per_light) return { row: `<div class="row tall"><div class="grow"><div>${label}${nb}</div>${help ? `<div class="sub">${help}</div>` : ""}</div></div>${this._levelTable(path, ctx.detail?.house_brightness || this._houseNow().brightness || {})}` };
    if (i.kind === "action") return { row: this._actionRow({ label: i.label || human(i.key) }, path) };
    // the structured kinds (lights by time of day, covers, a trigger, …) are set on Steps
    return { row: `<div class="row tall"><div class="grow"><div>${label}${nb}</div><div class="sub">${help || "Set on Steps"}</div></div></div>` };
  }

  /** "Made for Home Assistant" on Settings: each helper's name and entity id (a new id asks first). */
  _madeFields(d, onoff) {
    const list = (d.made_for_ha || []).filter((h) => h.enabled && !onoff.some((k) => String(h.key).startsWith(`${k}_`)));
    return list.map((h) => {
      const [dom, ...rest] = String(h.id).split(".");
      const obj = rest.join(".");
      const ask = this._renameAsk?.key === h.key ? `<div class="confirm-row" role="alertdialog" aria-label="Rename"><span class="grow"><b>${esc(this._renameAsk.confirm)}</b>${
        (this._renameAsk.used || []).length ? ` Used in ${esc(this._renameAsk.used.join(", "))}.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._renameAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._renameId(h.key, this._renameAsk.objectId, true))}>Rename</button></div>` : "";
      const err = this._renameErr?.key === h.key ? ferrHtml(this._renameErr.text) : "";
      const kept = h.key === "cycle" && d.switch_on ? `<span class="hint">Kept from the Appliance Cycle entry, so its history carries on.</span>` : "";
      return `<div class="form"><div class="field"><span class="fl">${esc(human(h.key))} ${esc(h.sub || "")} · name</span><input class="inp" data-hname="${esc(h.id)}" value="${esc(h.name)}" aria-label="${esc(human(h.key))} name"></div><div class="field"><span class="fl">Entity id</span><div class="idbox"><span>${esc(dom)}.</span><input data-hid="${esc(h.key)}" value="${esc(obj)}" aria-label="Entity id"></div>${err}${kept}</div></div>${ask}`;
    }).join("");
  }

  /** helper/rename: asked first (where it is used), then with `confirm: true`. */
  async _renameId(key, objectId, confirm = false) {
    const d = this._details[this._s.route.aid];
    if (!d) return;
    const res = await this._ws({ type: "roomwise/helper/rename", automation_id: d.id, key, object_id: objectId, confirm });
    this._renameErr = null;
    this._renameAsk = null;
    if (res?.errors) this._renameErr = { key, text: res.errors.object_id };
    else if (res?.confirm) this._renameAsk = { key, objectId, ...res };
    else if (res) await this._loadDetail();
    this._render();
  }

  /** A helper's name: Home Assistant's own name for the entity. */
  async _renameName(eid, name) {
    await this._ws({ type: "config/entity_registry/update", entity_id: eid, name: String(name).trim() || null });
    this._loadDetail();
  }

  /** "Open in Home Assistant": its more-info dialog. */
  /** "Open": the entity's own dialog in Home Assistant. */
  _openBtn(eid, label = "Open") {
    return `<button type="button" class="btn sm quiet" ${this._on(() => this._moreInfo(eid))}>${esc(label)}</button>`;
  }

  _moreInfo(eid) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: eid }, bubbles: true, composed: true }));
  }

  /** The foot of a recipe-linked automation's Settings. */
  _recipeFoot(d) {
    const rf = d?.recipe_from;
    if (!rf) return "";
    return `<div class="replaces">Made from your <b>${esc(rf.name)}</b> recipe · <button type="button" class="lnk" data-act="go" data-v="${esc(hashOf({ rid: rf.id, tab: "Settings" }))}">edit the recipe</button> · a change there updates every automation made from it.</div>`;
  }

  // ---- Now: Made for Home Assistant, an appliance's cycle -------------------------------------------

  _madeBand(d) {
    const list = (d.made_for_ha || []).filter((h) => h.enabled);
    if (!list.length) return "";
    const rows = list.map((h) => `<div class="ent"><div class="nm">${esc(h.name)}<small>${esc(h.kinds || h.sub || "")}</small></div><span class="mono">${esc(h.id)}</span><div class="st">${esc(h.state || "—")}${h.unit ? `<small>${esc(h.unit)}</small>` : ""}</div><button type="button" class="btn sm quiet" ${this._on(() => this._moreInfo(h.id))}>Open in Home Assistant</button></div>`).join("");
    return `<section><div class="sl">Made for Home Assistant <span class="est">— lives as long as this automation</span></div><div class="band">${rows}</div></section>`;
  }

  _cycleHtml(d) {
    const c = d.cycle;
    const states = [["idle", "Idle"], ["running", "Running"], ["finished", "Finished"]];
    if (c.state === "paused") states.splice(2, 0, ["paused", "Paused"]);
    const cyc = `<div class="cyc" aria-label="Cycle: ${states.map(([k]) => (k === c.state ? `${k} (now)` : k)).join(", ")}">${states.map(([k, w]) => (k === c.state ? `<span class="on">${w}</span>` : `<span>${w}</span>`)).join("")}</div>`;
    const chart = c.points ? `<div class="pwc" role="img" aria-label="${esc(c.aria)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="100" y1="${Number(c.idle_y)}" y2="${Number(c.idle_y)}" stroke="var(--muted)" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"></line><polyline points="${esc(c.points)}" fill="none" stroke="var(--c-fan)" stroke-width="2" vector-effect="non-scaling-stroke"></polyline></svg><div class="pwx"><span>${esc(c.start)}</span><span>${esc(c.idle)}</span><span>${esc(c.now)}</span></div></div>` : "";
    const pw = (d.pw || []).length ? `<div class="pw">${d.pw.map((f) => `<div><span class="k">${esc(f.k)}</span><span class="v">${esc(f.v)}</span></div>`).join("")}</div>` : "";
    return cyc + chart + pw;
  }

  // ---- Steps: a chip's own popover — change it here, or make it a setting of the recipe -------------

  _mkOpen(st, p, idx) {
    const key = `${st.ids.join("+")}|${idx}`;
    if (this._mk?.key === key) { this._mk = null; this._render(); return; }
    const d = this._details[this._s.route.aid];
    const e = p.edit;
    const fedKey = d?.chip_inputs?.[`${e.id}/${e.path}`];
    const fedI = (d?.inputs || []).find((i) => i.key === fedKey);
    this._chipEdit = null;
    this._pick = null;
    this._mk = { key, st, edit: e, opt: null, setting: !!d?.recipe_id, label: "", help: "", section: fedI?.section || d?.sections?.[0]?.key || null,
      first: String(fedI?.label || p.text).split(" ")[0] };
    if (e.kind === "number") this._mk.label = fedI?.label || "";
    this._render();
  }

  _mkOpt(k, st, p) {
    const m = this._mk;
    if (k === "pick") { this._mk = null; this._openChip(m.st, p); return; }
    m.opt = m.opt === k ? null : k;
    const trig = m.edit.path.replace(/\/entity$/, "");
    const base = this._rowPath(m.edit.id);
    if (m.opt === "within") {
      // the limit comes with its distance sensor: nothing is set until one is picked
      m.label = `${m.first} sensor counts within`;
      this._candidates("distance");
    } else if (m.opt === "for") {
      m.label = `${m.first} sensor sees someone for`;
      if (getAt(this._draft, `${base}/${trig}/for_s`) == null) setAt(this._draft, `${base}/${trig}/for_s`, 5);
    }
    this._render();
  }

  /** The field the popover changes: a number chip's own value, or what an option adds to a sensor. */
  _mkField() {
    const m = this._mk;
    const e = m.edit;
    if (e.kind === "number") return { path: e.path, label: m.label || "Value", unit: e.unit || "", kind: UNIT_KINDS[e.unit] || "number", int: e.int !== false, scale: e.scale || 1, min: e.min ?? 0, max: e.max ?? null };
    const trig = e.path.replace(/\/entity$/, "");
    if (m.opt === "within") return { path: `${trig}/within_m`, label: "Only within", unit: "m", kind: "metres", int: false, scale: 1, step: 0.1, distance: `${trig}/distance` };
    if (m.opt === "for") return { path: `${trig}/for_s`, label: "For", unit: "s", kind: "seconds", int: true, scale: 1, step: 5 };
    return null;
  }

  _mkPop(d, p) {
    const m = this._mk;
    const e = m.edit;
    const name = d.recipe_from?.name || this._recipeName(d.recipe_id);
    const fedKey = d.chip_inputs?.[`${e.id}/${e.path}`];
    const fedI = (d.inputs || []).find((i) => i.key === fedKey);
    const head = `<div class="ph">${esc(p.text)}${fedI ? `<small>${esc(fedI.label || human(fedKey))} · comes from the recipe’s “${esc(fedI.label || human(fedKey))}” setting</small>` : ""}</div>`;
    const trigger = e.kind === "entity" && /^triggers\/\d+\/entity$/.test(e.path);
    const o = (k, text) => `<button type="button" class="po${m.opt === k ? " on" : ""}" ${this._on(() => this._mkOpt(k, null, p))}>${text}</button>`;
    // "sees someone" options only for a sensor that can: a motion, occupancy or presence sensor
    const sees = trigger && (this._cand.presence?.entities || []).some((x) => x.entity_id === getAt(this._draft, `${this._rowPath(e.id)}/${e.path}`));
    const opts = trigger ? `<div>${o("pick", "Pick another sensor")}${sees ? `${o("within", "Count it only within a distance")}${o("for", "Only once it has seen someone for a while")}` : ""}</div>` : "";
    const f = this._mkField();
    if (!f) return `<div class="pop" role="dialog" aria-label="${esc(p.text)}">${head}${opts}</div>`;
    const base = this._rowPath(e.id);
    let dist = "", cur = null;
    if (f.distance) {
      cur = getAt(this._draft, `${base}/${f.distance}`);
      const list = this._cand.distance?.entities || [];
      const limit = `${base}/${f.path}`;
      dist = `<div class="field"><span class="fl">Distance from</span>${this._ddHtml(`dd:mk-distance`, cur ? this._name(cur) : "Not picked", [
        { label: "Not picked", on: !cur, pick: () => { setAt(this._draft, `${base}/${f.distance}`, null); setAt(this._draft, limit, null); } },
        ...list.map((x) => ({ label: x.name, on: x.entity_id === cur, pick: () => { setAt(this._draft, `${base}/${f.distance}`, x.entity_id); if (getAt(this._draft, limit) == null) setAt(this._draft, limit, 1.5); } }))], "Distance from")}${list.length ? "" : `<span class="hint">No distance sensor found: one with the distance class, or reading in metres.</span>`}</div>`;
    }
    // a distance limit is offered only with its distance sensor
    const field = f.distance && !cur ? "" : `<div class="field"><span class="fl">${esc(f.label)}</span><div class="inpu">${this._num(`${base}/${f.path}`, { label: `${f.label}, ${f.kind}`, int: f.int, scale: f.scale, step: f.step || 1, min: f.min ?? 0, max: f.max ?? null })}<span class="small">${esc(f.unit)}</span></div></div>`;
    // a value the recipe already fills from a setting can only change here (the setting is on Settings)
    // (a distance limit stays this automation's own: a recipe setting for it would leave its followers with no distance sensor)
    const settable = !!d.recipe_id && !d.chip_inputs?.[`${e.id}/${f.path}`] && !f.distance;
    const secs = d.sections || [];
    const sec = secs.find((s) => s.key === m.section);
    const more = settable ? `<label class="chk wide"><input type="checkbox" data-mkset${m.setting ? " checked" : ""}><span>Make it a setting of the recipe<small>Every automation made from it gets this field in Settings</small></span></label>${m.setting
      ? `<div class="field"><span class="fl">Label</span><input class="inp" data-mk="label" value="${esc(m.label)}" aria-label="Label"></div><div class="field"><span class="fl">Section</span>${this._ddHtml("dd:mk-section", sec ? sec.title : "None", secs.map((s) => ({ label: s.title, on: s.key === m.section, pick: () => { m.section = s.key; } })), "Section")}</div><div class="field wide"><span class="fl">Help line</span><input class="inp" data-mk="help" value="${esc(m.help)}" aria-label="Help line"></div>` : ""}` : "";
    const toRecipe = settable && m.setting;
    const add = toRecipe ? `<button type="button" class="btn primary" ${this._on(() => this._mkSave(d, f, "recipe"))}>Add to the ${esc(name)} recipe</button>` : "";
    const own = `<button type="button" class="btn${toRecipe ? " quiet" : " primary"}" ${this._on(() => this._mkSave(d, f, "own"))}>Only this automation · it becomes your own copy</button>`;
    const lib = toRecipe && d.recipe_from?.library ? `<span class="small">${esc(name)} came from the Library, so this first makes it yours to change and keeps this automation linked. Library updates never overwrite yours.</span>` : "";
    return `<div class="pop" role="dialog" aria-label="${esc(p.text)}">${head}${opts}<div class="pf">${f.distance ? dist + field : field + dist}${more}</div><div class="pa">${add}${own}${lib}</div></div>`;
  }

  /** automation/make_setting: `recipe` (asked first when other automations change: the recipe's
   * Settings shows the question), or `own` (this one becomes its own copy with the value). */
  async _mkSave(d, f, to) {
    const m = this._mk;
    const base = this._rowPath(m.edit.id);
    const value = getAt(this._draft, `${base}/${f.path}`);
    if (f.distance && !getAt(this._draft, `${base}/${f.distance}`)) { this._error = "Pick the distance sensor first."; this._render(); return; }
    if (value == null) { this._error = "Set a value first."; this._render(); return; }
    const label = String(m.label || f.label).trim();
    const msg = { type: "roomwise/automation/make_setting", automation_id: d.id, row_id: m.edit.id, path: f.path, value, to,
      input: { key: keyFrom(label, d.inputs), kind: f.kind, label, section: m.section || null, help: String(m.help || "").trim() } };
    const distance = f.distance ? getAt(this._draft, `${base}/${f.distance}`) : undefined;
    return this._mkSend(d, f, to, msg, distance);
  }

  async _mkSend(d, f, to, msg, distance) {
    if (to === "own" && f.distance && distance) {
      // its own copy gets the distance sensor first: a limit with none is refused
      const pre = { ...msg, path: f.distance, value: distance };
      const first = await this._ws(pre);
      if (!first) return;
      if (first.errors) { this._error = Object.values(first.errors)[0]; this._render(); return; }
      if (first.confirm) {
        this._saveAsk = { where: `s:${d.id}`, ...first, go: async () => { const again = await this._ws({ ...pre, confirm: true }); if (again && !again.errors) await this._mkSend(d, f, to, msg, null); } };
        this._render();
        return;
      }
      distance = null;
    }
    const res = await this._ws(msg);
    if (!res) return;
    if (res.errors) { this._error = Object.values(res.errors)[0]; this._render(); return; }
    if (to === "own" && res.confirm) {
      // its own copy would take helpers out of Home Assistant: asked on its Steps first
      this._saveAsk = { where: `s:${d.id}`, ...res, go: () => this._mkSend(d, f, to, { ...msg, confirm: true }, distance) };
      this._render();
      return;
    }
    this._mk = null;
    if (to === "own") {
      this._draft = null;
      this._editFor = null;
      await this._loadDetail();
      return;
    }
    const rid = d.recipe_id;
    this._mkAsk = res.confirm ? { msg, res, rid, aid: d.id } : null;
    if (this._rc?.rid === rid) this._rc = null;  // its Settings read again: the new setting shows
    delete this._details[d.id];
    this._draft = null;
    this._editFor = null;
    this._go(hashOf({ rid, tab: "Settings" }));
  }

  /** On the recipe's Settings after "Add to the … recipe": the save's question, when others change. */
  _mkAskRow() {
    const a = this._mkAsk;
    if (!a || a.rid !== this._s.route.rid) return "";
    return `<div class="confirm-row" role="alertdialog" aria-label="Save"><span class="grow">${esc(a.res.confirm).replace(/^(.+?\?)/, "<b>$1</b>")}${(a.res.used || []).length ? ` Used in ${esc(a.res.used.join(", "))}.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._mkAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(async () => {
      const res = await this._ws({ ...a.msg, confirm: true });
      if (!res) return;
      this._mkAsk = null;
      await this._loadRecipe(a.rid);
      this._loadRecipes(true);
    })}>${esc(a.res.button || "Save")}</button></div>`;
  }

  /** A popover that would stick out past the screen's right edge moves left (a chip near the edge, on a phone). */
  _placePops() {
    const vw = window.innerWidth || document.documentElement.clientWidth;
    for (const el of this._root.querySelectorAll(".anchor > .pop, .say .pop")) {
      el.style.transform = "";
      const r = el.getBoundingClientRect();
      let shift = Math.min(0, vw - 8 - r.right);
      if (r.left + shift < 8) shift = 8 - r.left;
      if (shift) el.style.transform = `translateX(${Math.round(shift)}px)`;
    }
  }

