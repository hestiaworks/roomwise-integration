
  // Wall switch ---------------------------------------------------------------------------------------
  _stepLights(form) {
    const out = [];
    for (const clicks of Object.values(form.buttons || {})) for (const c of Object.values(clicks || {})) if (c && c.do === "step" && c.light && !out.includes(c.light)) out.push(c.light);
    return out;
  }

  /** "Bottom right · single → toggle Staircase LED": one click of one button, in the sentence language. */
  _clickSay(c) {
    if (!c || !c.do) return `<span class="w">nothing</span>`;
    if (c.do === "step") return c.light ? `<span class="chip lt">${esc(this._name(c.light))}</span><span class="w">next brightness step</span>` : `<span class="w">nothing</span>`;
    const verb = { toggle: "toggle", on: "turn on", off: "turn off" }[c.do] || c.do;
    const t = c.targets || [];
    return t.length ? `<span class="w">${verb}</span>${t.map((e) => `<span class="chip lt">${esc(this._name(e))}</span>`).join("")}` : `<span class="w">nothing</span>`;
  }

  _clickEditor(key, click) {
    const f = this._draft.form;
    const cur = f.buttons?.[key]?.[click] || {};
    const put = (v) => { f.buttons = { ...(f.buttons || {}) }; f.buttons[key] = { ...(f.buttons[key] || {}), [click]: v }; };
    const kinds = [["", "Nothing"], ["toggle", "Toggle"], ["on", "Turn on"], ["off", "Turn off"], ["step", "Brightness step"]];
    const seg = `<div class="seg" role="group" aria-label="What it does">${kinds.map(([k, label]) => `<button type="button" class="${(cur.do || "") === k ? "on" : ""}" aria-pressed="${(cur.do || "") === k}" ${this._on(() => {
      put(k === "" ? { do: null } : k === "step" ? { do: "step", light: cur.light || (cur.targets || [])[0] || null } : { do: k, targets: cur.targets || (cur.light ? [cur.light] : []) }); this._render(); })}>${label}</button>`).join("")}</div>`;
    const pickKey = `clk:${key}:${click}`;
    const what = cur.do === "step"
      ? this._chipList(pickKey, cur.light ? [cur.light] : [], (l) => put({ do: "step", light: l[0] || null }), { cls: "lt", adds: cur.light ? [] : [{ role: "light", label: "+ light" }], single: true })
      : cur.do ? this._chipList(pickKey, cur.targets || [], (l) => put({ do: cur.do, targets: l }), { cls: "lt", adds: [{ role: "light", label: "+ light" }, { role: "fan", label: "+ fan or switch" }] }) : "";
    return `<div class="picker" style="grid-column:1 / -1">${seg}${what}<div><button type="button" class="btn sm quiet" ${this._on(() => { this._clkEdit = null; this._render(); })}>Done</button></div></div>`;
  }

  /** The switch's buttons: the device's own list (switch/buttons) with what the form gives each. */
  _buttonList(form) {
    const out = [];
    const seen = new Set();
    for (const dev of form.devices || []) {
      const ref = dev.device_id || dev.topic;
      const read = dev.device_id ? this._buttons?.[dev.device_id] : null;
      if (dev.device_id && read === undefined) this._loadButtons(dev.device_id);
      for (const b of read?.buttons || []) {
        const key = `${ref}|${b.button}`;
        if (!seen.has(key)) { seen.add(key); out.push({ key, label: b.button, clicks: [] }); }
        const item = out.find((x) => x.key === key);
        if (!item.clicks.includes(b.click)) item.clicks.push(b.click);
      }
    }
    for (const [key, clicks] of Object.entries(form.buttons || {})) {
      let item = out.find((x) => x.key === key);
      if (!item) { item = { key, label: key.slice(key.lastIndexOf("|") + 1), clicks: [] }; out.push(item); }
      for (const c of Object.keys(clicks || {})) if (!item.clicks.includes(c)) item.clicks.push(c);
    }
    for (const item of out) {
      if (!item.clicks.length) item.clicks = ["single", "double"];
      item.clicks.sort((a, b) => ["single", "double", "long"].indexOf(a) - ["single", "double", "long"].indexOf(b));
    }
    return out;
  }

  async _loadButtons(deviceId) {
    this._buttons = this._buttons || {};
    if (deviceId in this._buttons) return;
    this._buttons[deviceId] = null;
    const res = await this._ws({ type: "roomwise/switch/buttons", device_id: deviceId });
    this._buttons[deviceId] = res || { buttons: [] };
    this._render();
  }

  /** "press one on the wall to find it here": each press while the screen is open opens its button. */
  _listen(form) {
    const ids = (form.devices || []).map((d) => d.device_id).filter(Boolean);
    const want = ids.join(",");
    if (!this._hass || this._listenFor === want) return;
    this._stopListen();
    this._listenFor = want;
    this._listens = ids.map((device_id) => {
      const p = this._hass.connection.subscribeMessage((ev) => {
        // Roomwise unloading: listen again once the screen is drawn after it is back
        if (ev && ev.closed) { this._stopListen(); return; }
        const key = `${device_id}|${ev.button}`;
        this._heard = { ...(this._heard || {}), [key]: ev.at };
        this._clkEdit = `${key}|${ev.click}`;
        this._render();
        requestAnimationFrame(() => this._root.querySelector(`[data-key="${CSS.escape(key)}"]`)?.scrollIntoView({ block: "center", behavior: "smooth" }));
      }, { type: "roomwise/switch/listen", device_id });
      p.catch(() => {});
      return p;
    });
  }

  _stopListen() {
    for (const p of this._listens || []) Promise.resolve(p).then((u) => typeof u === "function" && u()).catch(() => {});
    this._listens = [];
    this._listenFor = null;
  }

  /** A list of brightness steps as chips: ✕ takes one away, "+ step" adds one, a click edits one. */
  _stepsChips(path, fallback, onChange) {
    const own = getAt(this._draft, path);
    const list = own || fallback || [];
    const mine = () => { if (getAt(this._draft, path) == null) setAt(this._draft, path, clone(list)); };
    const chips = list.map((v, i) => {
      if (this._stepEdit === `${path}#${i}`) {
        return `<span class="chip num">${this._num(`${path}/${i}`, { label: `Step ${i + 1}, percent`, min: 1, max: 100, step: 5 }).replace('class="stp', 'class="stp s')} %<button type="button" class="ib" style="width:20px;height:20px" aria-label="Done" ${this._on(() => { this._stepEdit = null; this._render(); })}>✓</button></span>`;
      }
      return `<span class="chip num" role="button" tabindex="0" ${this._on(() => { mine(); this._stepEdit = `${path}#${i}`; onChange?.(); this._render(); })}>${esc(g(v))} %<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove the ${esc(g(v))} % step" ${this._on(() => { if (list.length > 2) { mine(); setAt(this._draft, path, getAt(this._draft, path).filter((_, k) => k !== i)); this._stepEdit = null; onChange?.(); } this._render(); })}>✕</button></span>`;
    }).join("");
    const add = list.length < 6 ? `<button type="button" class="chip add" ${this._on(() => {
      mine();
      const cur = getAt(this._draft, path);
      // the middle of the widest gap (from 0, between steps, up to 100)
      const edges = [0, ...cur, 100];
      let best = 0;
      for (let i = 1; i < edges.length; i++) if (edges[i] - edges[i - 1] > edges[best + 1] - edges[best]) best = i - 1;
      const v = Math.max(1, Math.min(100, Math.round((edges[best] + edges[best + 1]) / 2)));
      if (!cur.includes(v)) setAt(this._draft, path, [...cur, v].sort((a, b) => a - b));
      onChange?.();
      this._render();
    })}>+ step</button>` : "";
    return `<div class="chips" style="margin-top:6px">${chips}${add}</div>${ferrHtml(this._fieldErrFor(path))}`;
  }

  _switchForm(ctx) {
    const f = this._draft.form;
    const h = this._houseNow();
    this._listen(f);
    const buttons = this._buttonList(f);
    const names = (f.devices || []).map((d) => this._switchName(d)).join(", ");
    const at = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "" : `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
    const grid = buttons.map((b) => {
      const heard = this._heard?.[b.key];
      const rows = b.clicks.map((c) => {
        const open = this._clkEdit === `${b.key}|${c}`;
        return `<div class="clk" role="button" tabindex="0" aria-expanded="${open}" ${this._on(() => { this._clkEdit = open ? null : `${b.key}|${c}`; this._render(); })}><span>${esc(c.charAt(0).toUpperCase() + c.slice(1))}</span><div class="say ro">${this._clickSay(f.buttons?.[b.key]?.[c])}</div></div>${open ? this._clickEditor(b.key, c) : ""}`;
      }).join("");
      return `<div class="swb" data-key="${esc(b.key)}"><span class="pos">${esc(b.label)}${heard ? ` · last pressed ${esc(at(heard))}` : ""}</span>${rows}</div>`;
    }).join("");
    const pickSwitch = this._entityRowFn("Switch", "switch", (x) => { f.devices = [...(f.devices || []), { device_id: x.id, topic: x.raw.topic || null }]; });
    const stepsSub = getAt(this._draft, "form/steps") == null
      ? `2 to 6 steps. Same as Settings · <button type="button" class="lnk" ${this._on(() => { f.steps = clone(h.steps || [5, 25, 50, 75, 100]); this._render(); })}>use its own for this switch</button>`
      : `2 to 6 steps. Its own · <button type="button" class="lnk" ${this._on(() => { f.steps = null; this._render(); })}>same as Settings</button>`;
    const low = (p, label, sub, aria) => {
      const own = f.start_low;
      const on = (own && own[p] != null ? own[p] : h.start_low?.[p]) === true;
      return this._togRow(label, sub, on, () => { f.start_low = { ...(h.start_low || {}), ...(own || {}), [p]: !on }; this._render(); }, aria);
    };
    const lights = this._stepLights(f).map((e) => this._lightRow(e, f.steps || h.steps)).join("");
    return `<section><div class="sl">Buttons <span class="est">— ${esc(names || "No switch yet")} · ${buttons.length} button${buttons.length === 1 ? "" : "s"} · press one on the wall to find it here</span></div>
        <div class="band">${(f.devices || []).length ? `<div class="swgrid">${grid}</div>` : ""}${pickSwitch}</div></section>
      <section><div class="sl">Dimmable lights <span class="est">— where a light starts when this switch turns it on, and what a double click does</span></div><div class="band">
        <div class="grp">Toggled on by its wall switch</div>
        ${low("evening", "Evening", "A toggle click starts at the lowest step. Off: it comes on as it was.", "Start at the lowest step in the evening")}
        ${low("night", "Night", "A toggle click starts at the lowest step. Off: it comes on as it was.", "Start at the lowest step at night")}
        <div class="row tall"><div class="grow"><div>Day</div><div class="sub">By day it comes on as it was.</div></div></div>
        <div class="grp">Double click on a wall switch<span class="gst">one step per double click, up then back down; the light has to be on</span></div>
        <div class="row tall"><div class="grow"><div>Steps</div>${this._stepsChips("form/steps", h.steps)}<div class="sub">${stepsSub}</div></div></div>
        ${lights}
      </div>
      <div class="small" style="margin-top:10px">Remembers each light’s step and direction itself — no helpers. Shared by every switch that controls the light, and kept through a restart.</div></section>
      ${this._extras(ctx)}${this._replaces(["A light turned off here counts as turned off by hand, so a motion light leaves it off until the room is empty."], ctx)}`;
  }

  _switchName(d) {
    if (d.device_id && this._details[this._s.route.aid]?.names?.[d.device_id]) return this._details[this._s.route.aid].names[d.device_id];
    const dev = (this._cand.switch?.devices || []).find((x) => x.device_id === d.device_id);
    if (dev) return dev.name;
    const m = String(d.topic || "").match(/^[^/]+\/(.+)\/action$/);
    return m ? m[1] : d.device_id || d.topic || "";
  }

  /** "+ switch": one more switch (or the first) for this automation's buttons. */
  _entityRowFn(title, role, onPick) {
    const key = "form/devices";
    return `<div class="row"><div class="grow small">${(this._draft.form.devices || []).length ? "Another switch can share these buttons’ work." : "Pick the switch on the wall."}${this._pickerFor(key)}</div><button type="button" class="btn sm" ${this._on(() => this._openPick(key, role, false, onPick))}>+ switch</button></div>`;
  }

  /** A dimmable light's own steps and start-low (lights/save), else the switch's. */
  _lightRow(entity, fallback) {
    const path = `lights/${entity}`;
    const own = getAt(this._draft, `${path}/steps`);
    const name = esc(this._name(entity));
    if (own == null) {
      return `<div class="row tall"><div class="grow"><div>${name}</div><div class="sub">Its steps: the switch’s · <button type="button" class="lnk" ${this._on(() => { setAt(this._draft, `${path}/steps`, clone(fallback || [5, 25, 50, 75, 100])); this._render(); })}>use its own for this light</button></div></div></div>`;
    }
    const sl = getAt(this._draft, `${path}/start_low`) || {};
    const check = (p, label) => `<label class="check"><input type="checkbox"${sl[p] ? " checked" : ""} ${this._on(() => { setAt(this._draft, `${path}/start_low`, { ...sl, [p]: !sl[p] }); this._render(); })}>${label}</label>`;
    return `<div class="row tall"><div class="grow"><div>${name}</div>${this._stepsChips(`${path}/steps`, fallback)}<div class="sub" style="display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:6px">${check("evening", "Start at the lowest step in the evening")}${check("night", "Start at the lowest step at night")}<span>Its own · <button type="button" class="lnk" ${this._on(() => { delete this._draft.lights[entity]; this._render(); })}>the switch’s</button></span></div></div></div>`;
  }

  // Motion light (not drawn: the same pieces) ------------------------------------------------------------
  _periodLights(base) {
    return ["day", "evening", "night"].map((p) => {
      const lp = `${base}/${p}`;
      return `<div class="row tall"><div class="grow"><div>${p.charAt(0).toUpperCase() + p.slice(1)}</div>${
        this._chipList(`${lp}/dimmable`, getAt(this._draft, `${lp}/dimmable`) || [], (l) => setAt(this._draft, `${lp}/dimmable`, l), { cls: "lt", adds: [{ role: "light", label: "+ dimmable light" }] })}${
        this._chipList(`${lp}/regular`, getAt(this._draft, `${lp}/regular`) || [], (l) => setAt(this._draft, `${lp}/regular`, l), { adds: [{ role: "light", label: "+ on/off light" }] })}</div></div>`;
    }).join("");
  }

  _motionForm(ctx) {
    const f = this._draft.form;
    const h = this._houseNow();
    const b = h.brightness || {};
    const bAt = (p) => this._num(`form/brightness/${p}`, { label: `${p.charAt(0).toUpperCase() + p.slice(1)} brightness`, min: 1, max: 100, step: 5, fallback: b[p] })
      .replace("<input ", f.brightness == null ? `<input data-seed="form/brightness" data-seedv="${esc(JSON.stringify(b))}" ` : "<input ");
    const ov = (k) => getAt(this._draft, `overrides/${k}`);
    const ovOn = (k) => (ov(k) != null ? ov(k) : h[k]) === true;
    const ranges = (f.ranges || []).map((r, i) => `<div class="row tall"><div class="grow"><div style="display:flex;gap:12px;align-items:center"><span>Range ${i + 1}</span><button type="button" class="btn sm quiet" ${this._on(() => { f.ranges = f.ranges.filter((_, k) => k !== i); this._render(); })}>Remove</button></div></div></div>
        <div class="form">${this._textField("Name", `form/ranges/${i}/name`)}${this._field("From · to", `${this._num(`form/ranges/${i}/from_m`, { label: "From, metres", step: 0.1, int: false })}${this._num(`form/ranges/${i}/to_m`, { label: "To, metres", step: 0.1, int: false })}<span class="small">m</span>`, { path: `form/ranges/${i}/from_m` })}</div>
        ${this._periodLights(`form/ranges/${i}/lights`)}`).join("");
    const emptyLights = () => ({ day: { regular: [], dimmable: [] }, evening: { regular: [], dimmable: [] }, night: { regular: [], dimmable: [] } });
    const periods = this._periodsLine({ day: true });
    return `<section><div class="sl">Sensors</div><div class="band">
        <div class="row tall"><div class="grow"><div>Sees someone</div>${this._chips("form/sensors", { cls: "sn", role: "presence", add: "+ sensor" })}</div></div>
        <div class="row tall"><div class="grow"><div>Distance</div>${this._chips("form/distance_sensors", { cls: "sn", role: "distance", add: "+ sensor" })}</div></div>
        <div class="form">${this._numField("Counts within", "form/max_distance_m", "m", { aria: "Counts within, metres", step: 0.1, int: false, nullable: true, hint: "Empty or 0 m: any distance." })}</div>
      </div></section>
      <section><div class="sl">Lights <span class="est">— by time of day</span></div><div class="band">
        ${this._periodLights("form/lights")}
        <div class="form" style="grid-template-columns:repeat(3,minmax(0,1fr))">
          ${["day", "evening", "night"].map((p) => this._field(p.charAt(0).toUpperCase() + p.slice(1), `${bAt(p)}<span class="small">%</span>`, { path: `form/brightness/${p}` })).join("")}
        </div>
        <div style="padding:0 20px 14px">${this._fromLine(["form/brightness"], [b])}</div>
      </div></section>
      <section><div class="sl">Distance ranges <span class="est">— other lights by how far away someone is</span></div><div class="band">
        ${ranges}<div class="row"><div class="grow small">${(f.ranges || []).length ? "" : "None: the lights above, at any distance within the limit."}</div><button type="button" class="btn sm" ${this._on(() => { f.ranges = [...(f.ranges || []), { name: "", from_m: 0, to_m: 1, lights: emptyLights() }]; this._render(); })}>+ range</button></div>
      </div></section>
      <section><div class="sl">When someone is seen</div><div class="band"><div class="form">
        ${this._numField("Turn on after they’ve been seen for", "form/on_after_s", "s", { aria: "Turn on after, seconds", fallback: h.on_after_s, extra: this._fromLine(["form/on_after_s"], [h.on_after_s]) })}
        ${this._numField("Turn off when nobody is seen for", "form/off_after_s", "s", { aria: "Turn off when nobody is seen for, seconds", fallback: h.off_after_s, extra: this._fromLine(["form/off_after_s"], [h.off_after_s]) })}
      </div></div></section>
      <section><div class="sl">A light turned off by hand</div><div class="band">
        ${this._togRow("Leave it off until the room is empty", this._fromLine(["overrides/pause", "overrides/pause_s"], [h.pause, h.pause_s]), ovOn("pause"), () => { this._draft.overrides.pause = !ovOn("pause"); this._render(); })}
        <div class="${ovOn("pause") ? "form" : "form dim"}">${this._numField("Empty for", "overrides/pause_s", "s", { aria: "Empty for, seconds", fallback: h.pause_s })}</div>
        <div class="row tall"><div class="grow"><div>Lights that count</div>${f.pause_lights == null ? `<div class="sub">Its own lights · <button type="button" class="lnk" ${this._on(() => { f.pause_lights = []; this._render(); })}>pick others</button></div>` : this._chips("form/pause_lights", { cls: "lt", role: "light", add: "+ light" })}</div></div>
      </div></section>
      <section><div class="sl">A sensor that stops talking</div><div class="band">
        ${this._togRow("Treat it as nobody there", this._fromLine(["overrides/guard", "overrides/guard_min"], [h.guard, h.guard_min]), ovOn("guard"), () => { this._draft.overrides.guard = !ovOn("guard"); this._render(); }, "Treat a silent sensor as nobody there")}
        <div class="${ovOn("guard") ? "form" : "form dim"}">${this._numField("Silent for", "overrides/guard_min", "min", { aria: "Silent for, minutes", min: 1, fallback: h.guard_min })}</div>
      </div></section>
      ${this._extras(ctx)}${periods.form}${this._replaces([periods.line], ctx)}`;
  }

  // The house: Settings -----------------------------------------------------------------------------------
  _houseSettings() {
    if (!this._draft || this._editFor !== "house") return "<main></main>";
    const h = this._draft.house;
    const dl = this._data?.day_line;
    const fill = { night: "background:var(--c-down);opacity:.35", evening: "background:var(--wash)", day: "" };
    const timeline = dl ? `<div class="tl">
        <div class="tl-row"><div class="tl-day">${esc(dl.day)}<small>${esc(dl.sun)}</small></div>
          <div class="tl-bar" aria-label="${esc(dl.aria)}">${(dl.spans || []).filter((s) => fill[s.period]).map((s) => `<div style="position:absolute;top:0;bottom:0;left:${s.left}%;width:${s.width}%;${fill[s.period]}"></div>`).join("")}<div class="tl-now" style="left:${dl.now_pct}%"><span>now</span></div></div>
          <div class="tl-txt">${(dl.parts || []).map((p) => `<b>${esc(p.name)}</b> ${esc(p.when)}`).join(" · ")}</div>
        </div>
        <div class="tl-ax"><span style="left:0%">00:00</span><span class="m" style="left:25%">06:00</span><span style="left:50%">12:00</span><span class="m" style="left:75%">18:00</span><span style="left:100%">24:00</span></div>
      </div>` : "";
    const pct = (p, label) => this._field(label, `${this._num(`house/brightness/${p}`, { label: `${label} brightness when an automation turns it on`, min: 1, max: 100, step: 5 })}<span class="small">%</span>`, { path: `house/brightness/${p}` });
    const tog = (k, label, aria) => this._tog(aria || label, h[k] === true, () => { h[k] = !h[k]; this._render(); });
    const lowFlip = (p) => () => { h.start_low = { ...(h.start_low || {}), [p]: !h.start_low?.[p] }; this._render(); };
    return `<main>
      <section><div class="sl">Time of day <span class="est">— every automation uses these unless it has its own</span></div><div class="band">${timeline}
        <div class="form" style="grid-template-columns:repeat(3,minmax(0,1fr))">${this._startField("Day starts", "house/day")}${this._startField("Evening starts", "house/evening")}${this._startField("Night starts", "house/night")}</div>
      </div></section>
      <section><div class="sl">Dimmable lights <span class="est">— how bright a light comes on, and how a double click dims it</span></div><div class="band">
        <div class="grp">Turned on by an automation<span class="gst">a motion light, the staircase</span></div>
        <div class="form" style="grid-template-columns:repeat(3,minmax(0,1fr))">${pct("day", "Day")}${pct("evening", "Evening")}${pct("night", "Night")}</div>
        <div class="grp">Toggled on by its wall switch</div>
        ${this._togRow("Evening", "A toggle click starts at the lowest step. Off: it comes on as it was.", h.start_low?.evening === true, lowFlip("evening"), "Start at the lowest step in the evening")}
        ${this._togRow("Night", "A toggle click starts at the lowest step. Off: it comes on as it was.", h.start_low?.night === true, lowFlip("night"), "Start at the lowest step at night")}
        <div class="row tall"><div class="grow"><div>Day</div><div class="sub">By day it comes on as it was.</div></div></div>
        <div class="grp">Double click on a wall switch<span class="gst">one step per double click, up then back down; the light has to be on</span></div>
        <div class="row tall"><div class="grow"><div>Steps</div>${this._stepsChips("house/steps", h.steps)}<div class="sub">2 to 6 steps. A switch or a light can have its own.</div></div></div>
      </div>
      <div class="small" style="margin-top:10px">Roomwise remembers each light’s step and direction itself — no helpers needed.</div></section>
      <section><div class="sl">When someone is seen</div><div class="band"><div class="form">
        ${this._numField("Turn on after they’ve been seen for", "house/on_after_s", "s", { aria: "Turn on after, seconds" })}
        ${this._numField("Turn off when nobody is seen for", "house/off_after_s", "s", { aria: "Turn off when nobody is seen for, seconds" })}
      </div></div></section>
      <section><div class="sl">A light turned off by hand</div><div class="band">
        <div class="row tall"><div class="grow"><div>Leave it off until the room is empty</div><div class="sub">Turned off while someone is there, it stays off until nobody is seen for the time below. Roomwise turning a light off never counts.</div></div>${tog("pause", "Leave it off until the room is empty")}</div>
        <div class="${h.pause ? "form" : "form dim"}">${this._numField("Empty for", "house/pause_s", "s", { aria: "Empty for, seconds" })}</div>
      </div></section>
      <section><div class="sl">A sensor that stops talking</div><div class="band">
        <div class="row tall"><div class="grow"><div>Treat it as nobody there</div><div class="sub">A sensor that says “someone is here” but sends nothing at all for this long is stuck: its lights go off and it shows under Problems.</div></div>${tog("guard", "Treat it as nobody there", "Treat a silent sensor as nobody there")}</div>
        <div class="${h.guard ? "form" : "form dim"}">${this._numField("Silent for", "house/guard_min", "min", { aria: "Silent for, minutes", min: 1 })}</div>
        <div class="form">${this._numField("A humidity sensor shows under Problems after", "house/silent_min", "min", { aria: "A humidity sensor shows under Problems after, minutes", min: 1, step: 10, fallback: 120 })}</div>
      </div></section>
      ${this._houseMore()}
    </main>`;
  }

