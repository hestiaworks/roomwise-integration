  // ---- Activity: what happened, and why ----------------------------------------------------------

  _activity() {
    const a = this._act;
    const seg = [["key", "What mattered"], ["all", "Everything"]].map(([k, label]) => {
      const on = (k === "all") === a.all;
      return `<button class="${on ? "on" : ""}" aria-pressed="${on}" ${this._on(() => {
        if (on) return;
        Object.assign(a, { all: k === "all", sel: null, shown: 2, data: null });
        this._loadActivity();
        this._render();
      })}>${label}</button>`;
    }).join("");
    const days = a.data?.days || [];
    const line = (day, e) => {
      const key = `${day.day}|${e.t}|${e.what}`;
      const open = a.sel === key;
      const chain = e.chain || [];
      const why = open ? `<div class="whyb"><div class="why-s">${esc(e.sentence || e.why)}</div>${chain.length ? `<div class="chain" aria-label="What led to it">${
        chain.map((n, i) => `<div class="cn ${esc(n.cls)}"><b>${esc(n.name)}</b><small>${esc(n.sub)}</small></div>${i < chain.length - 1 ? '<span class="carr" aria-hidden="true">→</span>' : ""}`).join("")}</div>` : ""}</div>` : "";
      return `<button type="button" class="row log alog${open ? " sel" : ""}" aria-expanded="${open}" ${this._on(() => { a.sel = open ? null : key; this._render(); })}><span class="time">${esc(e.t)}</span><span class="grow"><span style="display:block">${esc(e.what)}</span><span class="sub" style="display:block">${esc(e.why)}</span></span><span class="small src">${esc(e.src)}</span></button>${why}`;
    };
    const body = !a.data ? `<div class="quiet-line">Loading…</div>`
      : !days.length ? `<div class="quiet-line">Nothing in the last 14 days.</div>`
        : days.slice(0, a.shown).map((d) => `<div class="logday">${esc(d.day)}</div>${(d.rows || []).map((e) => line(d, e)).join("")}`).join("")
          + (a.shown < days.length ? `<div data-more class="quiet-line">Loading…</div>` : "");
    const foot = a.data?.foot ? `<div class="logfoot"><span class="small">${esc(a.data.foot)}</span></div>` : "";
    return `<main><section>
      <div class="sl sl-ctl">Activity <span class="est">— what happened · tap a line for why</span>
        <div class="seg" role="group" aria-label="Which entries">${seg}</div>
      </div>
      <div class="band">${body}${foot}</div>
    </section></main>`;
  }

  // ---- Settings: the drawn recipes, then the house ------------------------------------------------

  /** The house settings as saved (the draft's fallbacks for "Same as Settings"). */
  _houseNow() {
    return this._house?.house || this._data?.house || {};
  }

  /** Chips from a list kept anywhere (a closure sets it), ✕ on each, add buttons opening the picker. */
  _chipList(key, list, set, { cls = "", adds = [], label = (e) => this._name(e), single = false } = {}) {
    const chips = (list || []).map((e, i) => `<span class="chip${cls ? ` ${cls}` : ""}">${esc(label(e))}<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(label(e))}" ${this._on(() => { set(list.filter((_, k) => k !== i)); this._render(); })}>✕</button></span>`).join("");
    const buttons = adds.map((a) => `<button type="button" class="chip add" ${this._on(() => this._openPick(key, a.role, !single, (x) => set(single ? [x.id] : [...(list || []).filter((e) => e !== x.id), x.id])))}>${esc(a.label)}</button>`).join("");
    return `<div class="chips" style="margin-top:6px">${chips}${buttons}</div>${this._pickerFor(key)}`;
  }

  /** "Evening from sunset, night from 23:00": a start in words, as a sentence's middle has it. */
  _startWords(st) {
    if (!st) return "";
    const off = Number(st.offset_min) || 0;
    if (st.kind === "fixed") return st.time;
    return off ? `${Math.abs(off)} min ${off > 0 ? "after" : "before"} ${st.kind}` : st.kind;
  }

  /** A period's start as a dropdown (at sunrise, at sunset, at a time) with its minutes or its time. */
  _startField(label, path, fallback) {
    const st = getAt(this._draft, path) || fallback || { kind: "fixed", time: "00:00", offset_min: 0 };
    const off = Number(st.offset_min) || 0;
    const word = st.kind === "fixed" ? `At ${st.time}` : off ? `${Math.abs(off)} min ${off > 0 ? "after" : "before"} ${st.kind}` : `At ${st.kind}`;
    const set = (v) => setAt(this._draft, path, v);
    const opts = [
      { label: "At sunrise", on: st.kind === "sunrise" && !off, pick: () => set({ kind: "sunrise", time: st.time, offset_min: 0 }) },
      { label: "At sunset", on: st.kind === "sunset" && !off, pick: () => set({ kind: "sunset", time: st.time, offset_min: 0 }) },
      { label: "Before or after sunrise", on: st.kind === "sunrise" && !!off, pick: () => set({ kind: "sunrise", time: st.time, offset_min: off || 30 }) },
      { label: "Before or after sunset", on: st.kind === "sunset" && !!off, pick: () => set({ kind: "sunset", time: st.time, offset_min: off || 30 }) },
      { label: "At a time", on: st.kind === "fixed", pick: () => set({ kind: "fixed", time: st.time || "23:00", offset_min: 0 }) },
    ];
    const seed = getAt(this._draft, path) == null ? ` data-seed="${esc(path)}" data-seedv="${esc(JSON.stringify(st))}"` : "";
    const more = st.kind === "fixed"
      ? `<div class="inpu"><input class="inp" data-text inputmode="numeric" pattern="([01]\\d|2[0-3]):[0-5]\\d" placeholder="23:00" data-field="${esc(path)}/time"${seed} value="${esc(st.time)}" aria-label="${esc(label)}, time, as 23:00" style="width:72px"></div>`
      : off ? `<div class="inpu">${this._num(`${path}/offset_min`, { label: `${label}, minutes after (less than 0: before)`, min: -240, max: 240, step: 5, fallback: off }).replace("<input ", `<input${seed} `)}<span class="small">min after</span></div>` : "";
    return `<div class="field"><span class="fl">${esc(label)}</span>${this._ddHtml(`dd:${path}`, word, opts, label)}${more}</div>`;
  }

  /** "Evening from sunset, night from 23:00, as in Settings · use its own times" — or its own. */
  _periodsLine({ evening = true, day = false } = {}) {
    const h = this._houseNow();
    const keys = [...(day ? ["day"] : []), ...(evening ? ["evening"] : []), "night"];
    const own = keys.some((k) => getAt(this._draft, `overrides/${k}`) != null);
    const words = keys.map((k, i) => `${i ? k : k.charAt(0).toUpperCase() + k.slice(1)} from ${this._startWords(getAt(this._draft, `overrides/${k}`) || h[k])}`).join(", ");
    if (!own) return { line: `${esc(words)}, as in Settings · <button type="button" class="lnk" ${this._on(() => { keys.forEach((k) => setAt(this._draft, `overrides/${k}`, clone(h[k]))); this._render(); })}>use its own times</button>`, form: "" };
    const form = `<section><div class="sl">Time of day <span class="est">— its own</span></div><div class="band"><div class="form" style="grid-template-columns:repeat(${keys.length},minmax(0,1fr))">${
      keys.map((k) => this._startField(`${k.charAt(0).toUpperCase() + k.slice(1)} starts`, `overrides/${k}`, h[k])).join("")}</div></div></section>`;
    return { line: `${esc(words)}, its own · <button type="button" class="lnk" ${this._on(() => { keys.forEach((k) => delete this._draft.overrides[k]); this._render(); })}>same as Settings</button>`, form };
  }

  /** The words under a form: what it replaces, and how. */
  _replaces(lines, ctx, { gentle = false } = {}) {
    const d = ctx.detail;
    const out = [...lines];
    if (d?.replaced) out.push(esc(d.replaced));
    if (d && !gentle) {
      out.push(d.old ? (d.on ? `Replaces the old automation “${esc(d.old)}”, turned off when this was switched on.`
        : `Replaces the old automation “${esc(d.old)}”; it is turned off when this is switched on.`) : "New — no old automation did this.");
    }
    return out.length ? `<div class="replaces">${out.join("<br>")}</div>` : "";
  }

  /** A share of a light, steppers for evening and night: "Same as Settings" unless set here. */
  _pctPair(label, paths, fallbacks, arias, extra = "", names = ["Evening", "Night"]) {
    const steppers = paths.map((p, i) => this._pairBox(names[i], this._num(p, { label: arias[i], min: 1, max: 100, step: 5, fallback: fallbacks[i] }),
      i === paths.length - 1 ? `<span class="small">%</span>` : "")).join("");
    return this._field(esc(label), steppers, { path: paths[0], extra });
  }

  /** One box of a pair: its own small label over the stepper (and the unit beside it). */
  _pairBox(name, stepper, unit = "") {
    return `<span class="pr"><span class="prl">${esc(name)}</span><span class="prc">${stepper}${unit}</span></span>`;
  }

  /** Lights by time of day, a level per light: a row per light, its Day, Evening and Night each "—" (off then),
   * "On", "Same as Settings" or "Own level". `house`: the house's level of each time of day. */
  _levelTable(path, house = {}, quiet = false) {
    const v = getAt(this._draft, path) || {};
    // a light stays in the table when its last time of day is set to "—", until its ✕ is pressed
    if (this._keepFor !== this._draft) { this._keepFor = this._draft; this._keep = {}; }
    const keep = (this._keep[path] ||= []);
    const lights = [];
    for (const period of PERIOD_NAMES) for (const e of [...(v[period]?.dimmable || []), ...(v[period]?.regular || [])]) if (!lights.includes(e)) lights.push(e);
    for (const e of lights) if (!keep.includes(e)) keep.push(e);
    for (const e of keep) if (!lights.includes(e)) lights.push(e);
    const put = (next) => { setAt(this._draft, path, next); this._render(); };
    const rows = lights.map((light) => {
      const cells = PERIOD_NAMES.map((period) => {
        const p = v[period] || {};
        const mode = (p.regular || []).includes(light) ? "on" : (p.dimmable || []).includes(light) ? (p.levels?.[light] != null ? "own" : "same") : "off";
        const label = { off: "—", on: "On", same: `Same as Settings${house[period] != null ? ` · ${house[period]} %` : ""}`, own: "Own level" }[mode];
        const opts = [["off", "—"], ["on", "On"], ["same", `Same as Settings${house[period] != null ? ` · ${house[period]} %` : ""}`], ["own", "Own level"]]
          .map(([m, text]) => ({ label: text, on: m === mode, pick: () => { setAt(this._draft, path, setCell(v, light, period, m, m === "own" ? (p.levels?.[light] ?? house[period] ?? 100) : null)); } }));
        const name = `${this._name(light)}, ${period}`;
        const stepper = mode === "own"
          ? this._num(`${path}/${period}/levels/${light}`, { label: `${name}, level`, min: 1, max: 100, step: 5, fallback: house[period] })
          : "";
        const caption = mode === "off" ? `<span class="small">Off at that time</span>` : "";
        return this._pairBox(period.charAt(0).toUpperCase() + period.slice(1), `${this._ddHtml(`dd:${path}/${light}/${period}`, label, opts, name)}${stepper}`, mode === "own" ? `<span class="small">%</span>` : caption);
      }).join("");
      return `<div class="row tall"><div class="grow">${this._chipList(`${path}#${light}`, [light], () => { keep.splice(0, keep.length, ...keep.filter((x) => x !== light)); put(removeLight(v, light)); }, { cls: "lt" })}<div class="form" style="grid-template-columns:repeat(3,minmax(0,1fr))">${cells}</div></div></div>`;
    }).join("");
    const add = `<div class="row"><div class="grow small">${lights.length || quiet ? "" : "No lights yet."}</div><button type="button" class="btn sm" ${this._on(() => this._openPick(`${path}#add`, "light", false, (x) => {
      // a new light: off by day, the house's level in the evening and at night
      if (!lights.includes(x.id)) setAt(this._draft, path, setCell(setCell(v, x.id, "evening", "same"), x.id, "night", "same"));
    }))}>+ light</button></div>${this._pickerFor(`${path}#add`)}`;
    return `${rows}${add}<div style="padding:0 20px 14px"><span class="from">A light off at a time of day shows —. Same as Settings follows Settings › Time of day.</span></div>`;
  }

  // Staircase ------------------------------------------------------------------------------------------
  _stairForm(ctx) {
    const f = this._draft.form;
    const h = this._houseNow();
    const t = ctx.detail?.trip;
    const secs = (dir) => (t?.rows || []).filter((r) => r.dirCls === `dir ${dir}`).map((r) => parseFloat(r.s)).filter(Number.isFinite);
    const range = (l) => (l.length ? `${g(Math.min(...l))}–${g(Math.max(...l))} s` : "");
    const up = range(secs("up")), down = range(secs("down"));
    const seen = up || down ? `${up ? `Up takes ${up} here` : ""}${up && down ? ", " : ""}${down ? `${up ? "down" : "Down takes"} ${down}` : ""}. See Trips.` : "See Trips.";
    // the top sensor lighting a room of its own, in another automation
    const top = f.top ? (this._data?.relations || []).find((l) => l.open !== ctx.detail?.id && l.srcs.some((x) => x.name === this._name(f.top))) : null;
    const topSub = top ? `it also lights the ${esc(top.room.split(" · ")[0].toLowerCase())}, in its own automation` : "";
    // the house's level of each time of day, as this automation sees it (its own times and levels included)
    const house = ctx.detail?.house_brightness || h.brightness || {};
    const keep = f.keep_on_while;
    const keepDd = this._ddHtml("dd:keep", keep ? this._name(keep) : "Nobody", [
      { label: "Nobody", on: !keep, pick: () => setAt(this._draft, "form/keep_on_while", null) },
      ...(this._cand.presence?.entities || []).map((e) => ({ label: e.name, on: e.entity_id === keep, pick: () => setAt(this._draft, "form/keep_on_while", e.entity_id) })),
    ], "Longer while someone is seen by");
    if (!this._cand.presence) this._candidates("presence");
    const periods = this._periodsLine();
    return `<section><div class="sl">Sensors <span class="est">— the order they see you in is the direction</span></div><div class="band">
        ${this._entityRow("Bottom of the stairs", "form/bottom", "presence")}
        ${this._entityRow("Top of the stairs", "form/top", "presence", { sub: topSub })}
        ${this._entityRow("Bottom sensor’s distance", "form/bottom_distance", "distance", { optional: true, sub: esc(ctx.detail?.also?.[f.bottom_distance] || "") })}
        <div class="form">
          ${this._numField("The other sensor within", "form/window_s", "s", { aria: "The other sensor within, seconds", min: 1, step: 5, hint: esc(seen) })}
          ${this._numField("Bottom sensor counts within", "form/max_m", "m", { aria: "Bottom sensor counts within, metres", step: 0.1, int: false, hint: "Farther is someone walking past on the 1st floor. 0 m: any distance." })}
        </div>${this._extras(ctx, "sensors")}</div></section>
      <section><div class="sl">The stairs <span class="est">— both directions, by time of day</span></div><div class="band">
        <div class="row tall"><div class="grow"><div>Lights</div></div></div>
        ${this._levelTable("form/lights", house)}
        <div class="form">
          ${this._numField("Off after you’ve left", "form/off_after_s", "s", { aria: "Off after you have left, seconds" })}
          ${this._numField("Only one end saw someone: off after", "form/one_end_s", "s", { aria: "Only one end saw someone: off after, seconds" })}
        </div>${this._extras(ctx, "stairs")}</div></section>
      <section><div class="sl">Going down <span class="est">— also a light on the 1st floor</span></div><div class="band">
        <div class="row tall"><div class="grow"><div>Lights</div>${Object.values(f.down_lights || {}).some((p) => (p.dimmable || []).length || (p.regular || []).length) ? "" : `<div class="sub">Not picked. The stairs work without it: going down just lights the stairs.</div>`}</div></div>
        ${this._levelTable("form/down_lights", house, true)}
        <div class="form">
          ${this._numField("On for", "form/down_for_s", "min", { aria: "On for, minutes", scale: 60, min: 1 })}
          ${this._field("Longer while someone is seen by", keepDd, { hint: "Or nobody: just the minutes." })}
        </div>${this._extras(ctx, "down")}</div></section>
      ${this._extras(ctx)}${periods.form}${this._replaces([periods.line], ctx)}`;
  }

  // Fan ----------------------------------------------------------------------------------------------
  _fanForm(ctx) {
    const f = this._draft.form;
    const room = (ctx.detail?.room || this._areaList().find((a) => a.id === this._draft.area_id)?.name || "room").toLowerCase();
    // On only with a humidity sensor: without one the recipe has nothing to watch. Off is stored as
    // 0 and 0; the dimmed steppers show what it would be (the values from before, else 8 and 75).
    const humOn = !!f.humidity && !!(Number(f.auto_rise_by) || Number(f.auto_level));
    const was = { by: Number(this._humWas?.by) || Number(f.auto_rise_by) || 8, level: Number(this._humWas?.level) || Number(f.auto_level) || 75 };
    const flipHum = () => {
      if (humOn) { this._humWas = { by: f.auto_rise_by, level: f.auto_level }; f.auto_rise_by = 0; f.auto_level = 0; this._render(); return; }
      f.auto_rise_by = was.by; f.auto_level = was.level;
      if (!f.humidity) { this._openPick("form/humidity", "humidity", false); return; }
      this._render();
    };
    const humNote = humOn || f.humidity ? "A bath or shower. The humidity from before the rise is remembered."
      : `Off here: the ${room}’s sensor reports humidity too rarely to tell a rise.`;
    const dimHum = humOn ? "form" : "form dim";
    const rise = (byPath, inPath, byFall, inFall, aria, zeroOff = false) => this._field(aria[0],
      `${this._num(byPath, { label: `${aria[0]}, percent`, fallback: byFall, zeroOff })}<span class="small">% within</span>${this._num(inPath, { label: "Within, minutes", scale: 60, min: 1, fallback: inFall })}<span class="small">min</span>`, { path: byPath, hint: aria[1] });
    const start = f.start_event;
    const startDd = this._ddHtml("dd:start", start ? `${this._name(start.entity)} goes off` : "The light goes off", [
      { label: "The light goes off", on: !start, pick: () => { f.start_event = null; } },
      { label: "Another light or sensor goes off…", on: !!start, pick: () => this._openPick("form/start_event", "sensor", false, (x) => { f.start_event = { kind: "state", entity: x.id, to: "off" }; }) },
    ], "Count down from");
    const backDd = this._ddHtml("dd:back", f.on_light_back === "restart" ? "Starts it over" : "Stops the countdown", [
      { label: "Stops the countdown", on: f.on_light_back !== "restart", pick: () => { f.on_light_back = "cancel"; } },
      { label: "Starts it over", on: f.on_light_back === "restart", pick: () => { f.on_light_back = "restart"; } },
    ], "The light on again");
    return `<section><div class="sl">Devices</div><div class="band">
        ${this._entityRow("Fan", "form/fan", "fan")}
        ${this._entityRow("Humidity", "form/humidity", "humidity", { optional: true })}
        ${this._entityRow("The room’s light", "form/light", "light", { sub: "its going off starts the clear-the-air countdown" })}
      </div></section>
      <section><div class="sl">Turn on <span class="est">— either way, or both</span></div><div class="band">
        ${this._togRow("By hand", "The wall switch or the fan itself. Roomwise then only decides when to turn it off.", f.by_hand !== false, () => { f.by_hand = f.by_hand === false; this._render(); }, "Turn on by hand")}
        ${this._togRow("Automatically when the humidity rises", esc(humNote), humOn, flipHum, "Turn on when the humidity rises")}
        <div class="${dimHum}">
          ${rise("form/auto_rise_by", "form/auto_within_s", was.by, 600, ["Rises by", ""], !humOn)}
          ${this._numField("Or reaches", "form/auto_level", "%", { aria: "Or reaches, percent", max: 100, fallback: was.level, zeroOff: !humOn, hint: "Either can be off: set it to 0." })}
        </div></div></section>
      <section><div class="sl">Turn off <span class="est">— the rule depends on how it came on</span></div><div class="band">
        <div class="row tall"><div class="grow"><div>After a humidity rise</div><div class="sub">Off when the humidity is back to where it was before, plus a margin — it never gets quite back.</div></div></div>
        <div class="${dimHum}">${this._numField("Back to before, plus", "form/margin", "%", { aria: "Margin, percent", max: 100 })}</div>
        <div class="row tall"><div class="grow"><div>Clear the air</div><div class="sub">Turned on by hand and the humidity didn’t rise: a countdown that starts when the light goes off. A real rise meanwhile hands over to the rule above.</div></div></div>
        <div class="form">
          ${this._numField("After the light goes off", "form/after_s", "min", { aria: "After the light goes off, minutes", scale: 60, hint: "Light never on: counted from when the fan started. Light on again: the countdown waits." })}
          ${this._numField("At most, whatever the rule", "form/max_s", "min", { aria: "At most, minutes", scale: 60, min: 1, step: 5, hint: "So a light left on can’t run the fan for ever." })}
          ${rise("form/handover_by", "form/handover_within_s", was.by, f.auto_within_s || 600, ["Counts as a real rise from", "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed."])}
          ${this._field("Count down from", startDd, { extra: this._pickerFor("form/start_event") })}
          ${this._field("The light on again", backDd)}
        </div></div></section>
      ${this._extras(ctx)}${this._replaces([], ctx)}`;
  }

  // Gentle curtains -----------------------------------------------------------------------------------
  _gentleForm(ctx) {
    const f = this._draft.form;
    const room = ctx.detail?.room || this._areaList().find((a) => a.id === this._draft.area_id)?.name || "Room";
    const covers = f.covers || [];
    const chips = covers.map((c, i) => `<span class="chip" role="button" tabindex="0" title="Gentle or normal" ${this._on(() => { c.variant = c.variant === "normal" ? "gentle" : "normal"; this._render(); })}>${esc(this._name(c.entity))}${c.variant === "normal" ? " · normal" : ""}<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(this._name(c.entity))}" ${this._on(() => { f.covers = covers.filter((_, k) => k !== i); this._render(); })}>✕</button></span>`).join("");
    const add = `<button type="button" class="chip add" ${this._on(() => this._openPick("form/covers", "cover", true, (x) => { if (!covers.some((c) => c.entity === x.id)) f.covers = [...covers, { entity: x.id, variant: "gentle" }]; }))}>+ curtain</button>`;
    // the curves, as the gentle mover plans them: a preset's points (or the curve's own)
    const PRESET = { open: { slow_start: [[0, 0], [0.25, 6], [0.5, 25], [0.75, 56], [1, 100]], even: [[0, 0], [1, 100]] },
      close: { slow_start: [[0, 100], [0.25, 94], [0.5, 75], [0.75, 44], [1, 0]], even: [[0, 100], [1, 0]] } };
    const pts = (dir) => { const v = f[`${dir}_curve`]; return Array.isArray(v) ? v : PRESET[dir][v] || PRESET[dir].even; };
    const longest = Math.max(Number(f.open_min) || 0, Number(f.close_min) || 0, 1);
    const line = (dir) => pts(dir).map(([t, p]) => `${g(t * (Number(f[`${dir}_min`]) || 0) / longest * 100)},${g(100 - p)}`).join(" ");
    const moves = (min) => Math.max(1, Math.ceil((Number(min) || 0) * 60 / (Number(f.every_s) || 150)));
    const curveWord = (v) => (v === "slow_start" ? "slow at first then faster" : v === "even" ? "even" : "along its own curve");
    const aria = `Opening: ${g(f.open_min)} minutes, ${curveWord(f.open_curve)}, in ${moves(f.open_min)} moves. Closing: ${g(f.close_min)} minutes, ${curveWord(f.close_curve)}, in ${moves(f.close_min)} moves.`;
    const curveDd = (dir) => this._ddHtml(`dd:${dir}`, f[`${dir}_curve`] === "slow_start" ? "Slow start" : f[`${dir}_curve`] === "even" ? "Even" : "Its own curve", [
      { label: "Slow start", on: f[`${dir}_curve`] === "slow_start", pick: () => { f[`${dir}_curve`] = "slow_start"; } },
      { label: "Even", on: f[`${dir}_curve`] === "even", pick: () => { f[`${dir}_curve`] = "even"; } },
    ], dir === "open" ? "Opening curve" : "Closing curve");
    const scaleDd = this._ddHtml("dd:scale", f.scale === "closed_is_100" ? "100 % is closed" : "100 % is open", [
      { label: "100 % is open", on: f.scale !== "closed_is_100", pick: () => { f.scale = "open_is_100"; } },
      { label: "100 % is closed", on: f.scale === "closed_is_100", pick: () => { f.scale = "closed_is_100"; } },
    ], "Position");
    return `<section><div class="sl">Curtains</div><div class="band">
        <div class="row tall"><div class="grow"><div>Which curtains</div><div class="chips" style="margin-top:6px">${chips}${add}</div>${this._pickerFor("form/covers")}<div class="sub">Roomwise keeps one “${esc(room)} Curtains · gentle” cover for panels, HomeKit and scenes.</div></div></div>
      </div></section>
      <section><div class="sl">How they move <span class="est">— a few short moves with pauses, along a curve</span></div><div class="band">
        <div class="hc">
          <div class="hc-p" style="height:130px" role="img" aria-label="${esc(aria)}">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
              <polyline points="${line("open")}" fill="none" stroke="var(--c-up)" stroke-width="2" vector-effect="non-scaling-stroke"></polyline>
              <polyline points="${line("close")}" fill="none" stroke="var(--c-down)" stroke-width="2" stroke-dasharray="5 3" vector-effect="non-scaling-stroke"></polyline>
            </svg>
            <span class="hc-y" style="top:0%">open</span><span class="hc-y" style="top:100%">shut</span>
            <span class="hc-r" style="top:0%;color:var(--c-up)">opening</span><span class="hc-r" style="top:100%;color:var(--c-down)">closing</span>
          </div>
          <div class="hc-x"><span style="left:0%">0</span><span style="left:50%">${g(longest / 2)} min</span><span style="left:100%">${g(longest)} min</span></div>
        </div>
        <div class="form">
          ${this._field("Open over", `${this._num("form/open_min", { label: "Open over, minutes", min: 1, step: 5 })}<span class="small">min</span>${curveDd("open")}`, { path: "form/open_min" })}
          ${this._field("Close over", `${this._num("form/close_min", { label: "Close over, minutes", min: 1, step: 5 })}<span class="small">min</span>${curveDd("close")}`, { path: "form/close_min" })}
          ${this._numField("A move every", "form/every_s", "s", { aria: "A move every, seconds", min: 10, step: 10 })}
          ${this._numField("Smallest move", "form/min_step", "%", { aria: "Smallest move, percent", min: 1, max: 100, hint: "Smaller moves are joined into the next one." })}
          ${this._field("Position", scaleDd)}
        </div>
        ${this._togRow("Gently by tilt too", "A tilt asked of the gentle cover goes there gently as well.", f.tilt_gentle === true, () => { f.tilt_gentle = !f.tilt_gentle; this._render(); })}
      </div></section>
      ${this._extras(ctx)}${this._replaces(["“Open gently” and “Close gently” can also be used as a step in any automation, e.g. at a wake-up time.",
        "Replaces the Gentle Cover module for this room; it is switched off for the room when this is switched on."], ctx, { gentle: true })}`;
  }
