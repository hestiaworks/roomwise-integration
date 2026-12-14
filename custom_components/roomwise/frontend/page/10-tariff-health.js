  // ---- Settings, after the house's own: the tariff, what Roomwise made, the engine, Health -------

  /** What Settings shows below the house's own: read once the screen opens (and after each change). */
  async _loadHouseMore() {
    const [tariff, made, unused, engine] = await Promise.all([
      this._ws({ type: "roomwise/tariff/get" }), this._ws({ type: "roomwise/made" }),
      this._ws({ type: "roomwise/unused" }), this._ws({ type: "roomwise/engine/get" })]);
    this._hs = { tariff, made: made || [], unused: unused || [], engine: engine?.engine || null };
    if ((this._hs.engine?.notify_targets || []).length) this._candidates("notify");  // the chips' names
    this._render();
  }

  async _reloadTariff() {
    const t = await this._ws({ type: "roomwise/tariff/get" });
    if (t && this._hs) { this._hs.tariff = t; this._render(); }
  }

  /** #settings/tariff, #settings/made, #settings/roomwise: scrolled to once their section is drawn. */
  _scrollToAnchor() {
    const r = this._s.route;
    if (r.top !== "Settings" || !r.anchor || this._scrolledTo === r.anchor || !this._hs) return;
    const el = this._root.querySelector(`[data-anchor="${r.anchor}"]`);
    if (!el) return;
    this._scrolledTo = r.anchor;
    requestAnimationFrame(() => el.scrollIntoView({ block: "start" }));
  }

  _houseMore() {
    const hs = this._hs;
    if (!hs) return "";
    return `${hs.tariff ? this._tariffHtml(hs.tariff) : ""}${this._madeHtml(hs.made, hs.unused)}${hs.engine ? this._engineHtml(hs.engine) : ""}${this._healthHtml()}`;
  }

  /** A zone's colour on today's bar and its swatch: the night zone blue, "the rest of the time"
   * the accent (its bar the wash), any other the next of the step colours. */
  _zoneLooks(t) {
    const others = ["var(--c-up)", "var(--c-fan)", "var(--c-when)", "var(--c-occ)"];
    let k = 0;
    const out = {};
    for (const z of t.tariff.zones || []) {
      if (z.name === t.night) out[z.name] = { sw: "background:var(--c-down);opacity:.6", bar: "background:var(--c-down);opacity:.4" };
      else if (z.rest) out[z.name] = { sw: "background:var(--accent)", bar: "background:var(--wash)" };
      else { const c = others[k++ % others.length]; out[z.name] = { sw: `background:${c}`, bar: `background:${c};opacity:.4` }; }
    }
    return out;
  }

  _price(p, cur) {
    return p == null || p === "" ? "—" : typeof p === "string" ? `from ${this._name(p)}` : `${Number(p).toFixed(2)} ${cur}/kWh`;
  }

  _tariffHtml(t) {
    const tf = t.tariff, cur = tf.currency || "UAH", now = t.now;
    const looks = this._zoneLooks(t);
    const two = (v) => (v == null ? "—" : Number(v).toFixed(2));
    const hero = now ? `<div class="hero"><b>${esc(now.zone)} · ${two(now.price)} ${esc(cur)}/kWh</b><span class="small">${now.until ? `until ${esc(now.until)}${now.next ? ` · then ${esc(now.next)}, ${two(now.price)} → ${two(now.next_price)} ${esc(cur)}/kWh` : ""}` : ""}</span></div>` : "";
    const clock = (pct) => { const m = Math.round(pct / 100 * 1440); return `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };
    const aria = (t.bars || []).map((b, i, all) => `${String(b.zone || "nothing").toLowerCase()} ${i === 0 ? `until ${clock(b.left + b.width)}` : i === all.length - 1 ? `from ${clock(b.left)}` : `${clock(b.left)} to ${clock(b.left + b.width)}`}`).join(", ");
    const bar = (t.bars || []).length ? `<div class="zbar" role="img" aria-label="Today: ${esc(aria)}">${t.bars.map((b) => `<div style="left:${b.left.toFixed(2)}%;width:${b.width.toFixed(2)}%;${looks[b.zone]?.bar || ""}"></div>`).join("")}<div style="left:${Number(t.now_pct || 0).toFixed(2)}%;width:2px;background:var(--ink)"></div></div>
      <div class="zax"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>` : "";
    const zed = this._zed;
    const zones = (tf.zones || []).map((z, i) => `<div class="zone"><span class="sw box" style="${looks[z.name]?.sw || ""}"></span><div class="zn">${esc(z.name)}</div><div class="zt">${esc(t.zone_words?.[i] || "")}</div><div class="zp">${esc(this._price(z.price, cur))}</div><button type="button" class="btn sm quiet" aria-expanded="${zed?.i === i}" ${this._on(() => this._zoneOpen(i))}>Edit</button></div>${zed?.i === i ? this._zoneEditor(zed, cur) : ""}`).join("");
    const check = (t.check || []).map((w) => `<div class="errl"><span>${esc(w)}</span></div>`).join("");
    const problems = (t.problems || []).map((p) => `<div class="row"><span class="small grow">${esc(p.title)}${p.detail ? ` · ${esc(p.detail)}` : ""}</span></div>`).join("");
    const ask = this._tAsk;
    const old = (tf.replaces || []).map((x) => x.name);
    const confirm = !ask ? "" : ask.mode === "on"
      ? `<div class="confirm-row" role="alertdialog" aria-label="Switch on"><span class="grow"><b>Switch on the electricity tariff?</b> ${esc(andList(ask.names))} ${ask.names.length === 1 ? "does" : "do"} the same job. It is turned off in the same step, so the two never run together.</span><button type="button" class="btn sm quiet" ${this._on(() => { this._tAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._tariffSwitch(true, true))}>Switch on, turn the old one off</button></div>`
      : `<div class="confirm-row" role="alertdialog" aria-label="Switch off"><span class="grow"><b>Switch off the electricity tariff?</b> ${esc(andList(old))} did the same job. It can be turned back on in the same step.</span><button type="button" class="btn sm quiet" ${this._on(() => { this._tAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm" ${this._on(() => this._tariffSwitch(false, false))}>Switch off, leave the old one off</button><button type="button" class="btn sm primary" ${this._on(() => this._tariffSwitch(false, true))}>Switch off, turn the old one on</button></div>`;
    const sub = tf.paused_reason === "old_on" ? "Paused: an old automation it replaces was turned on again." : "Roomwise sets the zone and the price, and switches the meters below.";
    const onRow = (tf.zones || []).length ? this._togRow("Follow this tariff", sub, tf.enabled, () => this._tariffToggle(tf), "Follow this tariff") : "";
    const names = (tf.zones || []).map((z) => z.name.toLowerCase()).sort();
    const meters = (tf.meters || []).map((m) => `<span class="chip">${esc(t.meter_names?.[m] || m)}<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(t.meter_names?.[m] || m)}" ${this._on(() => this._tariffSave({ meters: tf.meters.filter((x) => x !== m) }))}>✕</button></span>`).join("");
    const ents = (t.entities || []).map((e) => {
      const unit = e.key === "price" ? `<small>${esc(cur)}/kWh</small>` : "";
      return `<div class="ent"><div class="nm">${esc(e.name)}<small>${esc(TARIFF_ENTITY_WORDS[e.key] || "")}</small></div><span class="mono">${esc(e.id)}</span><div class="st">${esc(e.state || "—")}${unit}</div>${this._openBtn(e.id)}</div>`;
    }).join("");
    return `<section data-anchor="tariff">
      <div class="sl">Electricity tariff <span class="est">— a house setting, like Time of day</span></div>
      <div class="band">${hero}${bar}<div class="zones">${zones}</div>${zed && zed.i === -1 ? this._zoneEditor(zed, cur) : ""}${check}
        <div class="rwadd"><button type="button" class="btn sm" ${this._on(() => this._zoneOpen(-1))}>+ Add a zone</button><span class="small">e.g. a peak zone 08:00–11:00 and 20:00–22:00 · weekdays and weekends can differ · a price can come from a sensor</span></div>
        ${onRow}${confirm}${this._zed ? "" : this._askRow("tariff")}${problems}
      </div>
    </section>
    <section>
      <div class="sl">Utility meters <span class="est">— switched to the current zone by Roomwise</span></div>
      <div class="band">
        <div class="row tall"><div class="grow"><div>Meters that follow the zone</div><div class="chips" style="margin-top:6px">${meters}<button type="button" class="chip add" ${this._on(() => this._openPick("tariff/meters", "select", true, (x) => { if (!tf.meters.includes(x.id)) this._tariffSave({ meters: [...tf.meters, x.id] }); }))}>+ meter</button></div>${this._pickerFor("tariff/meters")}</div></div>
        ${names.length ? `<div class="row"><span class="small grow">Their tariff names must match the zones: ${esc(names.join(", "))}. Appliance automations can make these meters themselves instead.</span></div>` : ""}
      </div>
    </section>
    ${ents ? `<section><div class="sl">Made for Home Assistant</div><div class="band">${ents}</div></section>` : ""}
    ${(tf.replaces || []).length ? `<div class="replaces">Replaces the Tariff automation, the night-tariff time sensor, the price template and the two price inputs. Roomwise lists them under “No longer used” once nothing reads them.</div>` : ""}`;
  }

  /** Edit (or + Add a zone): its name, its price (a number or a sensor), its times, "the rest of the time". */
  _zoneOpen(i) {
    if (this._zed?.i === i) { this._zed = null; this._render(); return; }
    // a new zone opens with one empty range in each list (an empty range is dropped when it is saved)
    const z = i >= 0 ? this._hs.tariff.tariff.zones[i] : { name: "", price: null, every_day: [["", ""]], weekdays: [["", ""]], weekends: [["", ""]], rest: false };
    // the stored [from, to] spans become rows of two time pickers (a stored "7:00" reads as 07:00)
    const clock = (t) => /^\d{1,2}:\d\d/.test(String(t)) ? String(t).replace(/^(\d):/, "0$1:").slice(0, 5) : "";
    const ranges = (spans) => (spans || []).map((x) => [clock(x[0]), clock(x[1])]);
    this._zed = { i, name: z.name, from: typeof z.price === "string" ? "sensor" : "number", price: typeof z.price === "number" ? g(z.price) : "",
      sensor: typeof z.price === "string" ? z.price : null, split: i >= 0 && !!((z.weekdays || []).length || (z.weekends || []).length),
      every_day: ranges(z.every_day), weekdays: ranges(z.weekdays), weekends: ranges(z.weekends), rest: !!z.rest, err: [], overlap: {} };
    // Home Assistant's time input is asked for here; draw again when it is there
    timeInputReady().then((ok) => { if (ok && this._zed) this._render(); });
    this._zoneOverlaps();
    this._render();
  }

  /** The time pickers: Home Assistant's `ha-time-input` when it is defined (it follows your 24-hour setting),
   *  else the browser's own time input (the device's own picker). A stored "24:00" end shows as 00:00; the
   *  model keeps "24:00" until a picker changes it. */
  _timeInput(key, i, k, value, label) {
    const at = `${key}:${i}:${k}`;
    if (value === "24:00") value = "00:00";
    if (customElements.get("ha-time-input")) return `<ha-time-input data-zt="${at}" value="${esc(value ? value + ":00" : "")}" aria-label="${esc(label)}"></ha-time-input>`;
    return `<input class="inp" type="time" data-zt="${at}" value="${esc(value)}" aria-label="${esc(label)}" style="width:128px">`;
  }

  /** A time picked (`at` "every_day:0:1" = that range's To). */
  _zoneTime(at, value) {
    const [key, i, k] = at.split(":");
    const row = this._zed?.[key]?.[Number(i)];
    const v = String(value || "").slice(0, 5);
    if (!row || row[Number(k)] === v || (row[Number(k)] === "24:00" && v === "00:00")) return;
    row[Number(k)] = v;
    delete this._zed.overlap[`${key}:${i}`];   // its old answer is out of date; the next check says it again
    this._zed.err = [];
    this._render();
    this._zoneOverlaps();
  }

  /** Each range asked alone against the other zones, with the server's words for two zones covering one minute. */
  async _zoneOverlaps() {
    const z = this._zed;
    if (!z || !this._hs?.tariff) return;
    const others = (this._hs.tariff.tariff.zones || []).filter((_, n) => n !== z.i);
    const clock = /^([01]\d|2[0-3]):[0-5]\d$/;
    const name = z.name.trim() && !others.some((o) => o.name.trim().toLowerCase() === z.name.trim().toLowerCase()) ? z.name.trim() : "This zone";
    const asks = [];
    for (const key of ["every_day", "weekdays", "weekends"]) {
      if ((key === "every_day") === z.split) continue;
      z[key].forEach((r, i) => {
        if (!r.every((t) => clock.test(t)) || r[0] === r[1]) return;
        asks.push([`${key}:${i}`, { id: "", name, price: 0, every_day: [], weekdays: [], weekends: [], rest: false, [key]: [r] }]);
      });
    }
    const out = {};
    const mine = JSON.stringify(z.every_day) + JSON.stringify(z.weekdays) + JSON.stringify(z.weekends) + z.split + z.name;
    await Promise.all(asks.map(async ([at, zone]) => {
      const res = await this._ws({ type: "roomwise/tariff/check", zones: [...others, zone] });
      if (res?.overlaps?.length) out[at] = res.overlaps[0];
    }));
    if (this._zed !== z || mine !== JSON.stringify(z.every_day) + JSON.stringify(z.weekdays) + JSON.stringify(z.weekends) + z.split + z.name) return;
    if (JSON.stringify(out) !== JSON.stringify(z.overlap)) { z.overlap = out; this._render(); }
  }

  /** One day type's ranges: From and To pickers, "next day" when To is earlier, ✕, and "+ another time range". */
  _timeRanges(z, key, label) {
    const rows = z[key].map((r, i) => {
      const same = r[0] && r[0] === r[1];
      const words = same ? "From and To can’t be the same time." : z.overlap?.[`${key}:${i}`] || "";
      const next = r[0] && r[1] && r[1] < r[0] ? `<span class="small">next day</span>` : "";
      return `<div class="prc" style="flex-wrap:wrap;flex-basis:100%">${this._pairBox("From", this._timeInput(key, i, 0, r[0], `${label} range ${i + 1} from`))}${
        this._pairBox("To", this._timeInput(key, i, 1, r[1], `${label} range ${i + 1} to`))}${next}<button type="button" class="ib" aria-label="Remove ${esc(label)} range ${i + 1}" ${this._on(() => { z[key].splice(i, 1); z.err = []; this._render(); this._zoneOverlaps(); })}>✕</button>${ferrHtml(words)}</div>`;
    }).join("");
    const add = `<button type="button" class="chip add" ${this._on(() => { z[key].push(["", ""]); this._render(); })}>+ another time range</button>`;
    return this._field(esc(label), `${rows}${add}`);
  }

  _zoneEditor(z, cur) {
    const text = (label, key, hint = "") => this._field(esc(label), `<input class="inp" data-zed="${key}" value="${esc(z[key] ?? "")}" aria-label="${esc(label)}" style="width:100%">`, { hint });
    const from = this._ddHtml("zed-from", z.from === "sensor" ? "From a sensor" : "A number", [
      { label: "A number", on: z.from !== "sensor", pick: () => { z.from = "number"; } },
      { label: "From a sensor", on: z.from === "sensor", pick: () => { z.from = "sensor"; } }], "Price");
    const price = z.from === "sensor"
      ? `${from}<button type="button" class="btn sm${z.sensor ? " quiet" : ""}" ${this._on(() => this._openPick("zed/price", "sensor", false, (x) => { z.sensor = x.id; }))}>${z.sensor ? esc(this._name(z.sensor)) : "Pick"}</button>`
      : `${from}<input class="inp" inputmode="decimal" data-zed="price" value="${esc(z.price)}" aria-label="Price" style="width:96px"><span class="small">${esc(cur)}/kWh</span>`;
    const days = this._ddHtml("zed-days", z.split ? "Weekdays and weekends" : "Every day", [
      { label: "Every day", on: !z.split, pick: () => { z.split = false; this._zoneOverlaps(); } },
      { label: "Weekdays and weekends", on: z.split, pick: () => { z.split = true; this._zoneOverlaps(); } }], "Days");
    const times = z.split ? `${this._timeRanges(z, "weekdays", "Weekdays")}${this._timeRanges(z, "weekends", "Weekends")}` : this._timeRanges(z, "every_day", "Times");
    const err = (z.err || []).map((w) => `<div class="errl"><span>${esc(w)}</span></div>`).join("");
    return `<div class="zed" style="border-top:1px solid var(--line);border-bottom:1px solid var(--line)"><div class="form">${text("Name", "name")}${this._field("Price", price)}${this._pickerFor("zed/price")}${this._field("Days", days)}${times}</div>
      ${this._togRow("The rest of the time", "Any minute no other zone covers.", z.rest, () => { z.rest = !z.rest; this._render(); })}${err}${this._askRow("tariff")}
      <div class="rwadd">${z.i >= 0 ? `<button type="button" class="btn sm quiet" ${this._on(() => this._zoneSave(true))}>Delete zone</button>` : ""}<span style="flex:1"></span><button type="button" class="btn sm quiet" ${this._on(() => { this._zed = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._zoneSave(false))}>Save</button></div></div>`;
  }

  async _zoneSave(remove) {
    const z = this._zed, tf = this._hs.tariff.tariff;
    // a row left empty is dropped; the stored spans are the same [from, to] pairs as ever
    const spans = (rows) => (rows || []).filter((r) => r[0] || r[1]).map((r) => [r[0], r[1]]);
    const raw = String(z.price ?? "").trim().replace(",", ".");
    // a zone keeps its id through a rename and a reorder; a new one takes the next (z1, z2…)
    const next = Math.max(0, ...(tf.zones || []).map((x) => Number(/^z(\d+)$/.exec(x.id || "")?.[1] || 0))) + 1;
    const id = z.i >= 0 ? (tf.zones[z.i].id || "") : `z${next}`;
    const zone = { id, name: String(z.name || "").trim(), price: z.from === "sensor" ? z.sensor : raw === "" ? null : Number(raw),
      every_day: z.split ? [] : spans(z.every_day), weekdays: z.split ? spans(z.weekdays) : [], weekends: z.split ? spans(z.weekends) : [], rest: z.rest };
    if (!remove) {
      // refused here in words, before the server would read a half span or no price
      const err = [];
      const all = [...zone.every_day, ...zone.weekdays, ...zone.weekends];
      if (all.some((x) => !x[0] || !x[1])) err.push("Pick both times of each range.");
      if (all.some((x) => x[0] && x[0] === x[1])) err.push("From and To can’t be the same time.");
      if (all.some((x) => x[0] === "00:00" && x[1] === "00:00")) err.push("To cover the whole day, use “The rest of the time”.");
      if (zone.price == null || (typeof zone.price === "number" && !Number.isFinite(zone.price))) err.push("Give it a price.");
      if (Object.keys(z.overlap || {}).length) err.push(...new Set(Object.values(z.overlap)));
      if (err.length) { z.err = err; this._render(); return; }
    }
    const zones = [...tf.zones];
    if (remove) zones.splice(z.i, 1); else if (z.i >= 0) zones[z.i] = zone; else zones.push(zone);
    const errors = await this._tariffSave({ zones });
    if (errors) { if (errors !== "ask") z.err = errors; this._render(); return; }
    this._zed = null;
    this._render();
  }

  /** The tariff with a change: `{errors}` gives the zones' problems back; `{confirm}` (a zone deleted,
   *  helpers removed) is asked in a confirm-row first ("ask"); else it is read again. */
  async _tariffSave(change, confirm = false) {
    const res = await this._ws({ type: "roomwise/tariff/save", tariff: { ...this._hs.tariff.tariff, ...change }, ...(confirm ? { confirm: true } : {}) });
    if (!res) return null;
    if (res.errors) return res.errors.zones || [];
    if (res.confirm) {
      this._saveAsk = { where: "tariff", ...res, go: async () => {
        const errors = await this._tariffSave(change, true);
        if (errors && this._zed) this._zed.err = errors;
        else if (!errors) this._zed = null;
      } };
      return "ask";
    }
    await this._reloadTariff();
    return null;
  }

  _tariffToggle(tf) {
    if (tf.enabled && (tf.replaces || []).length) { this._tAsk = { mode: "off" }; this._render(); return; }
    this._tariffSwitch(!tf.enabled, false);
  }

  /** Switching it on while an old one it replaces is on asks first (old and new never both act). */
  async _tariffSwitch(on, old) {
    this._tAsk = null;
    try {
      this._error = null;
      await this._hass.callWS(on ? { type: "roomwise/tariff/enable", turn_old_off: old } : { type: "roomwise/tariff/disable", turn_old_on: old });
    } catch (err) {
      if (err.code === "old_on") this._tAsk = { mode: "on", names: err.names || [] };
      else this._error = errText(err);
    }
    this._recipes = null;   // New automation offers Tariff sync only while the tariff is off: read the tiles again
    await this._reloadTariff();
    this._render();
  }

  _madeHtml(made, unused) {
    const rows = made.map((e) => `<div class="ent"><div class="nm">${esc(e.name)}<small>${esc(e.by)}</small></div><span class="mono">${esc(e.id)}</span><div class="st">${esc(e.state || "—")}<small>${esc(e.sub)}</small></div>${this._openBtn(e.id)}</div>`).join("");
    const ask = this._uAsk;
    const clean = unused.map((u) => `<div class="clean"><div class="nm">${esc(u.name)}<small>${esc(u.why)}</small></div><span class="mono">${esc(u.id)}</span>${u.deletable && u.how ? `<button type="button" class="btn sm" ${this._on(() => { this._uAsk = u.id; this._render(); })}>Delete</button>` : "<span></span>"}</div>${ask === u.id ? `<div class="confirm-row" role="alertdialog" aria-label="Delete"><span class="grow">Delete ${esc(u.name)}? Nothing in Home Assistant reads it.</span><button type="button" class="btn sm quiet" ${this._on(() => { this._uAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._deleteUnused(u))}>Delete</button></div>` : ""}`).join("");
    return `<section data-anchor="made">
      <div class="sl">Made by Roomwise <span class="est">— entities your automations keep in Home Assistant</span></div>
      <div class="band">
        <div class="ent head"><span>Name</span><span>Entity id</span><span style="text-align:right">Now</span><span style="width:60px"></span></div>
        ${rows}
      </div>
    </section>
    <section>
      <div class="sl">No longer used <span class="est">— helpers you made by hand that nothing reads any more</span></div>
      <div class="band">${clean || `<div class="quiet-line">Nothing right now.</div>`}
        <div class="row"><span class="small grow">Each delete asks first. A helper still used anywhere in Home Assistant is never listed.</span></div>
      </div>
    </section>
    <div class="replaces">Each automation’s entities sit under one device named after it, in its area. Renaming an automation leaves entity ids alone.</div>`;
  }

  /** Home Assistant's own delete: a helper by its collection's command, a config entry's by its API. */
  async _deleteUnused(u) {
    this._uAsk = null;
    let ok;
    if (u.how === "config_entry") {
      try { this._error = null; await this._hass.callApi("DELETE", `config/config_entries/entry/${u.target_id}`); ok = true; } catch (err) { this._error = errText(err); }
    } else {
      const domain = u.how.split("/")[0];
      ok = await this._ws({ type: u.how, [`${domain}_id`]: u.target_id }) !== null;
    }
    if (ok) this._hs.unused = this._hs.unused.filter((x) => x.id !== u.id);
    this._render();
  }

  _engineHtml(en) {
    const num = (label, key, unit, aria, hint = "") => this._field(esc(label), `${stepperHtml(`<input class="inp" inputmode="decimal" data-eng="${key}" data-int="1" value="${esc(g(en[key]))}" min="1" step="1" aria-label="${esc(aria)}">`, { min: 1, value: en[key] })}<span class="small">${esc(unit)}</span>${ferrHtml(this._engErr?.[key])}`, { hint });
    const who = (en.notify_targets || []).map((n) => `<span class="chip">${esc(this._name(n))}<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(this._name(n))}" ${this._on(() => this._engineSave({ notify_targets: en.notify_targets.filter((x) => x !== n) }))}>✕</button></span>`).join("");
    return `<section data-anchor="roomwise">
      <div class="sl">Roomwise <span class="est">— how the engine behaves for every automation</span></div>
      <div class="band">
        ${this._togRow("Pause all automations", "For maintenance, guests, or when something looks wrong. Lights and fans stay as they are; nothing new happens until you switch it back. Your old automations are not turned on.", !!en.paused, () => this._engineSave({ paused: !en.paused }))}
        <div class="form">
          ${num("After a restart, catch up on what was missed", "catch_up_min", "min", "Catch up, minutes", en.overdue_off === false ? "A light due off 10 min ago goes off now; one due 3 h ago is left as it is and shows in Activity." : "A light due off 10 min ago goes off now. Older: turn-offs still happen (below), anything else is left as it is and shows in Activity.")}
          ${num("A sensor counts as gone after", "gone_after_min", "min", "Gone after, minutes", "Until then its last reading still counts.")}
          ${num("Keep Activity for", "keep_days", "days", "Keep Activity, days")}
          <div class="field"><span class="fl">Notices go to, unless an automation says otherwise</span><div class="chips">${who}<button type="button" class="chip add" ${this._on(() => this._openPick("engine/notify", "notify", true, (x) => { if (!en.notify_targets.includes(x.id)) this._engineSave({ notify_targets: [...en.notify_targets, x.id] }); }))}>+ who</button></div>${this._pickerFor("engine/notify")}${ferrHtml(this._engErr?.notify_targets)}</div>
        </div>
        ${this._togRow("After a restart, turn off what should already be off", "On: something due to go off longer ago than the catch-up above goes off now — if it is already off, nothing is sent (Activity: “Already off”); if it is on, it is turned off (“Turned off late after a restart”). Things due to turn on are still left as they were. Off: like Home Assistant’s own automations, everything older is left as it was.", en.overdue_off !== false, () => this._engineSave({ overdue_off: en.overdue_off === false }))}
      </div>
    </section>`;
  }

  /** A stepper or typed number: saved at once, like every engine setting (a held stepper once it stops). */
  _engineNum(key, value) {
    const v = Math.round(Number(String(value).trim().replace(",", ".")));
    if (!Number.isFinite(v) || !this._hs?.engine) return;
    this._hs.engine[key] = v;
    clearTimeout(this._engSoon);
    this._engSoon = setTimeout(() => this._engineSave({ [key]: v }), 400);
    this._render();
  }

  async _engineSave(change) {
    const engine = { ...this._hs.engine, ...change };
    this._hs.engine = engine;
    this._render();
    const res = await this._ws({ type: "roomwise/engine/save", engine });
    this._engErr = res?.errors || null;
    const got = await this._ws({ type: "roomwise/engine/get" });
    if (got && !this._engErr) this._hs.engine = got.engine;
    this._render();
  }

  _healthHtml() {
    const s = this._hass?.states?.["binary_sensor.roomwise_problems"];
    const on = s?.state === "on";
    const n = Number(s?.attributes?.count || 0);
    const sub = !s ? "" : on ? `${n} problem${n === 1 ? "" : "s"}` : "no problems";
    return `<section>
      <div class="sl">Health <span class="est">— one sensor for the panel or your phone</span></div>
      <div class="band">
        <div class="ent"><div class="nm">Roomwise problems<small>on while anything is on the Problems list · attributes: how many, which automations, since when</small></div><span class="mono">binary_sensor.roomwise_problems</span><div class="st">${esc(s?.state || "—")}<small>${esc(sub)}</small></div>${this._openBtn("binary_sensor.roomwise_problems")}</div>
        <div class="row"><span class="small grow">It turns on for: an automation that can’t run as set up, a sensor gone silent, an old automation turned on again by hand, Zigbee2MQTT not heard, a step that failed (a light that didn’t answer).</span></div>
      </div>
    </section>`;
  }

