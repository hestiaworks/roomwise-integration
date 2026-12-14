  // ---- Now ------------------------------------------------------------------------------------

  _now() {
    const d = this._data;
    const probs = d.problems || [];
    const problems = probs.length ? `<section><div class="sl">Problems <span class="est">· ${probs.length} open</span></div><div class="band">${
      probs.map((p) => this._problemRow(p)).join("")}</div></section>` : "";
    // "Nothing running. 34 automations are waiting · night until 07:58.": the first sentence bold
    const rest = String(d.nothing_line || "").replace(/^Nothing running\.\s*/, "");
    const happening = (d.now_rows || []).length
      ? d.now_rows.map((n) => `<button type="button" class="nrow" data-act="go" data-v="${esc(hashOf({ aid: n.id, part: "Now" }))}"><span class="dot ${esc(n.dot)}"></span><span class="nm">${esc(n.name)}<small>${esc(n.room)}</small></span><span class="st">${esc(n.state)}</span><span class="chev" aria-hidden="true">›</span></button>`).join("")
      : `<div class="quiet-line"><b>Nothing running.</b> ${esc(rest)}</div>`;
    const today = (d.today || []).length
      ? d.today.map((e) => `<div class="row log"><span class="time">${esc(e.t)}</span><div class="grow"><div>${esc(e.what)}</div><div class="sub">${esc(e.why)}</div></div></div>`).join("")
      : `<div class="quiet-line">Nothing yet today.</div>`;
    return `<main>${problems}
      <section><div class="sl">Happening now</div><div class="band">${happening}</div></section>
      <section><div class="sl">Today <span class="est">— what mattered</span></div><div class="band">${today}<div class="logfoot"><span class="small">${esc(d.today_line)}</span><button type="button" class="btn sm" data-act="go" data-v="#activity">All activity</button></div></div></section>
    </main>`;
  }

  _problemRow(p) {
    const [cls, word] = SEV[p.severity] || SEV.warning;
    // The automation's button opens its Settings, where what the problem is about is set.
    const open = p.automation_id ? `<button type="button" class="btn sm" data-act="go" data-v="${esc(hashOf({ aid: p.automation_id, part: "Settings" }))}">${esc(p.automation)}</button>` : "";
    return `<div class="row tall"><span class="${cls}">${word}</span><div class="grow"><div>${esc(p.title)}</div><div class="sub">${esc(p.detail)}</div></div>${open}</div>`;
  }

  // ---- Automations ----------------------------------------------------------------------------

  _automations() {
    const d = this._data;
    const s = this._s;
    const rooms = ["All", ...(d.areas || []).map((g) => g.room)];
    const area = rooms.includes(s.area) ? s.area : "All";
    const n = d.running_count || 0;
    const filters = rooms.map((label) => `<button type="button" class="fbtn${label === area ? " on" : ""}" aria-pressed="${label === area}" data-act="area" data-v="${esc(label)}">${esc(label)}</button>`).join("");
    const modes = ["List", "Relations"].map((m) => `<button class="${m === s.view ? "on" : ""}" aria-pressed="${m === s.view}" data-act="view" data-v="${m}">${m}</button>`).join("");
    // On a phone the header has room for New automation only: Import and Recipes sit under the list.
    const more = `<div class="rwadd show-sm" style="padding:0"><button type="button" class="btn sm quiet" data-act="go" data-v="#import">Import from Home Assistant</button><button type="button" class="btn sm quiet" data-act="go" data-v="#recipes">Recipes</button><button type="button" class="btn sm quiet" data-act="go" data-v="#blocks">Blocks</button></div>`;
    return `<main><div class="flt quiet" role="group" aria-label="Show">${filters}<button type="button" class="fbtn${s.run ? " on" : ""}" aria-pressed="${s.run}" data-act="run">● Running now · ${n}</button><span class="spacer"></span><div class="seg" role="group" aria-label="Show as">${modes}</div></div>${
      s.view === "Relations" ? this._relations(area) : this._list(area)}${more}</main>`;
  }

  _list(area) {
    const groups = (this._data.areas || [])
      .filter((g) => area === "All" || g.room === area)
      .map((g) => ({ ...g, cards: this._s.run ? g.cards.filter((c) => c.running) : g.cards }))
      .filter((g) => g.cards.length);
    const empty = this._s.run ? `<div class="quiet-line"><b>Nothing running.</b></div>` : `<div class="quiet-line">No automations here yet.</div>`;
    return `<section><div class="band">${groups.length ? groups.map((g) =>
      `<div class="grp"><span>${esc(g.room)}</span><span class="gst">${esc(g.state)}</span></div>${g.cards.map((c) => this._row(c)).join("")}`).join("") : empty}</div></section>`;
  }

  _row(c) {
    const s = this._s;
    const open = s.open === c.id;
    const on = !!c.on;
    // A light left off by hand is running (the filter counts it) but has no green bar.
    const run = on && c.running && !c.held;
    const line = (c.line || []).map((p) => `<span class="${esc(p.cls)}">${esc(p.text)}</span>`).join("");
    const busy = s.busy === c.id ? " disabled" : "";
    // The name opens the automation's Now; the ▾/▴ button opens the row in place.
    const more = open ? `aria-label="Show less of ${esc(c.name)}"` : `aria-label="Show more of ${esc(c.name)}"`;
    let html = `<div class="arow2 v2${!on ? " isoff" : run ? " run" : ""}${open ? " isopen" : ""}">`
      + `<button type="button" class="amain" data-act="go" data-v="${esc(hashOf({ aid: c.id, part: "Now" }))}"><span class="l1"><b class="nmlink">${esc(c.name)}</b><small>${esc(c.recipe)}</small></span><span class="l2">${line}</span>${c.replaced ? `<span class="l2"><span class="w">${esc(c.replaced)}</span></span>` : ""}</button>`
      + `<span class="ast${run ? " run" : ""}">${esc(c.short)}</span>`
      + `<button class="tog${on ? " on" : ""}" role="switch" aria-checked="${on}" aria-label="${esc(c.name)}" data-act="tog" data-v="${esc(c.id)}"${busy}><span class="track"></span>${on ? "On" : "Off"}</button>`
      + `<button type="button" class="xbtn" aria-expanded="${open}" ${more} data-act="expand" data-v="${esc(c.id)}">${open ? "▴" : "▾"}</button></div>`;
    if (s.ask && s.ask.id === c.id) html += this._confirm(c);
    if (open) html += this._expanded(c);
    return html;
  }

  _confirm(c) {
    // Old and new never both act: switching on turns the old one off in the same step; switching
    // off offers to turn it back on (or to leave both off).
    if (this._s.ask.mode === "on" && c.switch_on) {
      // an Appliance Cycle entry: the canvas's question, its entity id in mono
      const q = esc(c.switch_on.question).replace(/^(.+?\?)/, "<b>$1</b>").replace(/\b((?:binary_)?sensor\.[a-z0-9_]+)/g, '<span class="mono" style="color:var(--ink)">$1</span>');
      return `<div class="confirm-row" role="alertdialog" aria-label="Switch on"><span class="grow">${q}</span><button type="button" class="btn sm quiet" data-act="ask-no">Cancel</button><button type="button" class="btn sm primary" data-act="ask-yes">Switch on</button></div>`;
    }
    if (this._s.ask.mode === "on") {
      return `<div class="confirm-row" role="alertdialog" aria-label="Switch on"><span class="grow"><b>Switch on ${esc(c.name)}?</b> The old automation “${esc(c.old)}” does the same job. It is turned off in the same step, so the two never run together.</span><button type="button" class="btn sm quiet" data-act="ask-no">Cancel</button><button type="button" class="btn sm primary" data-act="ask-yes">Switch on, turn the old one off</button></div>`;
    }
    return `<div class="confirm-row" role="alertdialog" aria-label="Switch off"><span class="grow"><b>Switch off ${esc(c.name)}?</b> The old automation “${esc(c.old)}” did the same job. It can be turned back on in the same step.</span><button type="button" class="btn sm quiet" data-act="ask-no">Cancel</button><button type="button" class="btn sm" data-act="ask-keep">Switch off, leave the old one off</button><button type="button" class="btn sm primary" data-act="ask-yes">Switch off, turn the old one on</button></div>`;
  }

  _expanded(c) {
    let h = "";
    if (c.on && c.live) {
      const spark = c.spark
        ? `<svg class="spark" viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="${esc(c.spark_aria)}"><line x1="0" x2="100" y1="66" y2="66" stroke="var(--c-fan)" stroke-dasharray="4 3" vector-effect="non-scaling-stroke"></line><line x1="0" x2="100" y1="80" y2="80" stroke="var(--muted)" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"></line><polyline points="${esc(c.spark)}" fill="none" stroke="var(--c-down)" stroke-width="2" vector-effect="non-scaling-stroke"></polyline></svg>`
        : "";
      h += `<div class="card-live"><div class="lv"><b class="${esc(c.live_cls)}">${esc(c.live)}</b><small>${esc(c.live_sub)}</small></div>${spark}</div>`;
    }
    if ((c.map || []).length) {
      h += `<div class="bmap" aria-label="What each button does">${c.map.map((b) => `<div class="bm"><b>${esc(b.pos)}</b><span>${esc(b.act)}</span></div>`).join("")}</div>`;
    }
    if ((c.quick || []).length) h += `<div class="card-q">${c.quick.map((q) => this._quick(c, q)).join("")}</div>`;
    h += `<div class="aexp-f"><span class="grow small">${esc(c.foot)}</span><button type="button" class="btn sm" data-act="go" data-v="${esc(hashOf({ aid: c.id, part: "Steps" }))}">Steps</button><button type="button" class="btn sm primary" data-act="go" data-v="${esc(hashOf({ aid: c.id, part: "Settings" }))}">Settings</button></div>`;
    return `<div class="aexp">${h}</div>`;
  }

  _quick(c, q) {
    const key = `${c.id}|${q.field}`;
    const v = this._s.qv[key] ?? q.val;
    return `<span class="q"><span>${esc(q.label)}</span><span class="stp s"><button type="button" class="sb" aria-label="Less: ${esc(q.label)}" data-act="q" data-v="${esc(key)}|-1">−</button><input class="inp" value="${esc(v)}" aria-label="${esc(q.label)}, ${esc(q.unit)}" readonly><button type="button" class="sb" aria-label="More: ${esc(q.label)}" data-act="q" data-v="${esc(key)}|1">+</button></span><span>${esc(q.unit)}</span></span>`;
  }

  /** A quick stepper: the value goes in the unit it shows; the row shows it at once. */
  async _quickStep(id, field, dir) {
    const q = (this._card(id)?.quick || []).find((x) => x.field === field);
    if (!q) return;
    const key = `${id}|${field}`;
    const cur = Number(this._s.qv[key] ?? q.val);
    const pct = q.unit === "%";
    const value = Math.min(pct ? 100 : Infinity, Math.max(pct ? 1 : 0, Math.round((cur + dir * Number(q.step || 1)) * 10) / 10));
    if (!Number.isFinite(value) || value === cur) return;
    this._s.qv[key] = value;
    this._render();
    const res = await this._ws({ type: "roomwise/automation/quick", automation_id: id, field, value });
    if (!res || res.errors || res.confirm) {
      // a change that would remove helpers is made from its Settings, where it is asked (never here)
      if (res?.errors) this._error = Object.values(res.errors)[0];
      else if (res?.confirm) this._error = `${res.confirm} Change it in its Settings.`;
      if (this._s.qv[key] === value) delete this._s.qv[key];
      this._render();
    }
  }

  /** New data in: a stepper's value sent is dropped once the data says it too. */
  _settle() {
    for (const key of Object.keys(this._s.qv)) {
      const [id, field] = key.split("|");
      const q = (this._card(id)?.quick || []).find((x) => x.field === field);
      if (!q || Number(q.val) === Number(this._s.qv[key])) delete this._s.qv[key];
    }
  }

  _toggle(id) {
    const c = this._card(id);
    if (!c) return;
    if (c.old) { this._set({ ask: { id, mode: c.on ? "off" : "on" } }); return; }
    this._switch(id, !c.on, false);
  }

  async _switch(id, on, old) {
    this._s.ask = null;
    this._s.busy = id;
    this._render();
    await this._ws(on ? { type: "roomwise/automation/enable", automation_id: id, turn_old_off: old }
      : { type: "roomwise/automation/disable", automation_id: id, turn_old_on: old });
    this._s.busy = null;
    this._render();
  }

  // ---- one automation: Now, Trips ----------------------------------------------------------------

  _automationScreen() {
    const r = this._s.route;
    const d = this._details[r.aid];
    if (!d) return "<main></main>";
    if (r.part === "Now") return this._aNow(d);
    if (r.part === "Trips") return this._aTrips(d);
    if (r.part === "Settings") return this._aSettings(d);
    if (r.part === "YAML") return this._aYaml(d);
    return this._stepsScreen(d);
  }

  _aNow(d) {
    const does = `<section><div class="sl">What it does</div><div class="band"><div class="does" style="padding:14px 20px"><div class="say ro">${partsHtml(d.does)}</div></div></div></section>`;
    let now = `<div class="hero"><b class="${esc(d.hero_cls)}"${d.cycle?.state === "running" ? ' style="color:var(--c-fan)"' : ""}>${esc(d.hero)}</b><span class="small">${esc(d.hero_sub)}</span></div>`;
    if (d.cycle) now += this._cycleHtml(d);
    if (d.chart) now += this._humidityChart(d.chart);
    if (d.trip) now += this._lastTrip(d.trip) + this._tripDots(d.trip, "Today’s trips, seconds between the sensors. Orange: up. Blue: down.");
    if (d.cdown) now += `<div style="padding:0 20px 14px"><div class="meter" role="img" aria-label="${esc(d.cdown.aria)}"><div style="width:${Number(d.cdown.pct) || 0}%;background:var(--c-fan)"></div></div></div>`;
    if ((d.facts || []).length) now += `<div class="facts">${d.facts.map((f) => `<div><span class="k">${esc(f.k)}</span><span class="v">${esc(f.v)}</span></div>`).join("")}</div>`;
    const log = (d.log || []).length
      ? d.log.map((e) => `<div class="row log">${logTime(e.t, d.log)}<div class="grow"><div>${esc(e.what)}</div><div class="sub">${esc(e.why)}</div></div></div>`).join("")
      : `<div class="quiet-line">Nothing in the last 14 days.</div>`;
    const ask = this._s.ask?.id === d.id ? this._confirm({ id: d.id, name: d.name, old: d.old, switch_on: d.switch_on }) : "";
    const foot = d.switch_on ? `<div class="replaces">${esc(d.switch_on.foot)}${d.on ? "" : ` · <button type="button" class="lnk" ${this._on(() => this._set({ ask: { id: d.id, mode: "on" } }))}>Switch on</button>`}</div>` : "";
    const aside = d.replaced ? `<div class="replaces">${esc(d.replaced)}</div>` : "";
    return `<main>${ask}${this._ownBanner(d)}${aside}${does}<section><div class="sl">Now</div><div class="band">${now}</div></section>${this._madeBand(d)}<section><div class="sl">Its activity</div><div class="band">${log}</div></section>${foot}</main>`;
  }

  /** The bath fan's last 35 minutes: the humidity, the level from before, where it goes off. */
  _humidityChart(c) {
    const fan = c.fan_left != null ? `<line x1="${c.fan_left}" x2="${c.fan_left}" y1="0" y2="100" stroke="var(--ink)" opacity=".5" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"></line>` : "";
    return `<div class="hc">
          <div class="hc-p" role="img" aria-label="${esc(c.aria)}">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
              <rect x="0" y="${c.off_y}" width="100" height="${c.base_y - c.off_y}" fill="var(--c-fan)" opacity=".14"></rect>
              <line x1="0" x2="100" y1="${c.base_y}" y2="${c.base_y}" stroke="var(--muted)" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"></line>
              <line x1="0" x2="100" y1="${c.off_y}" y2="${c.off_y}" stroke="var(--c-fan)" stroke-dasharray="4 3" vector-effect="non-scaling-stroke"></line>
              <polyline points="${esc(c.points)}" fill="none" stroke="var(--c-down)" stroke-width="2" vector-effect="non-scaling-stroke"></polyline>
              ${fan}
            </svg>
            ${(c.y_labels || []).map((y) => `<span class="hc-y" style="top:${y.top}%">${esc(y.text)}</span>`).join("")}
            <span class="hc-r" style="top:${c.base_y}%;color:var(--muted)">before ${esc(g(c.baseline))}</span><span class="hc-r" style="top:${c.off_y}%;color:var(--c-fan)">off ≤ ${esc(g(c.off_at))}</span>
          </div>
          <div class="hc-x">${(c.x || []).map((x) => `<span style="left:${x.left}%">${esc(x.text)}</span>`).join("")}</div>
        </div>`;
  }

  /** The staircase's last trip: which end saw someone first, how soon the other did. */
  _lastTrip(t) {
    const l = t.last;
    if (!l) return "";
    const end = (e) => (e === "top" ? "Top" : "Bottom");
    const away = l.m != null ? ` · ${g(l.m)} m away` : "";
    const s = l.s != null ? `${g(l.s)} s` : "";
    const aria = `Last trip: ${l.first.end} sensor at ${l.first.at}, ${l.second.end} sensor ${l.s != null ? `${g(l.s)} seconds later` : "after"}${l.m != null ? `, ${g(l.m)} metres away` : ""}: going ${l.dir}`;
    const up = l.dir === "up";
    return `<div class="pass" role="img" aria-label="${esc(aria)}">
          <div class="pend"><b>${end(l.first.end)} · ${esc(l.first.name)}</b><small>saw someone ${esc(l.first.at)}${l.first.end === "bottom" ? esc(away) : ""}</small></div>
          <div class="parrow"${up ? ' style="color:var(--c-up)"' : ""}><span>${up ? "↑" : "↓"}</span><small>${esc(l.dir)}${s ? ` · ${s}` : ""}</small></div>
          <div class="pend"><b>${end(l.second.end)} · ${esc(l.second.name)}</b><small>${esc(l.second.at)}${l.second.end === "bottom" ? esc(away) : ""}</small></div>
        </div>`;
  }

  /** Each trip as a dot on the seconds between the sensors, the window at the end. */
  _tripDots(t, words) {
    const win = Number(t.window_s) || 30;
    const secs = (dir) => (t.rows || []).filter((r) => r.dirCls === `dir ${dir}`).map((r) => parseFloat(r.s)).filter(Number.isFinite);
    const span = (dir, list) => (list.length ? `${dir} trips take ${Math.min(...list).toFixed(1)} to ${Math.max(...list).toFixed(1)} seconds` : `no ${dir} trips`);
    const aria = `${span("Up", secs("up"))}, ${span("down", secs("down"))}; window ${g(win)} seconds`.replace(/^no Up/, "No up");
    const ticks = [];
    for (let v = 0; v <= win + 0.001; v += 10) ticks.push(v);
    if (ticks[ticks.length - 1] < win) ticks.push(win);
    const axis = ticks.map((v) => `<span style="left:${v === 0 ? 0 : Math.round(v / win * 1000) / 10}%">${v === 0 ? "0" : `${g(v)} s`}</span>`).join("");
    return `<div class="cd">
          <div class="small">${words}</div>
          <div class="cd-p" role="img" aria-label="${esc(aria)}">${(t.dots || []).map((x) => `<span class="${esc(x.cls)}" style="${esc(x.style)}"></span>`).join("")}<span class="cd-win" style="left:100%"></span></div>
          <div class="cd-x">${axis}</div>
        </div>`;
  }

  /** The staircase's calibration: the last 24 h of trips, and what the window and limit do to them. */
  _aTrips(d) {
    const t = d.trip;
    if (!t) return `<main><div class="quiet-line">Trips are kept for a staircase only.</div></main>`;
    const win = g(t.window_s);
    const rows = (t.rows || []).length
      ? t.rows.map((x) => `<div class="ct"><span class="t">${esc(x.t)}</span><span class="${esc(x.dirCls)}"><i></i>${esc(x.dir)}</span><span class="n">${esc(x.s)}</span><span class="n dist">${esc(x.m)}</span><span class="did">${esc(x.did)}</span></div>`).join("")
      : `<div class="quiet-line">No trips in 24 h.</div>`;
    return `<main>
      <section><div class="sl">Last 24 h <span class="est">— ${esc(t.summary)}</span></div><div class="band">
        ${this._tripDots(t, `Seconds between the two sensors. Orange: up. Blue: down. The line is the ${win} s window.`)}
        <div class="row"><div class="grow small">${esc(t.calibration)}</div><button type="button" class="btn sm" data-act="go" data-v="${esc(hashOf({ aid: d.id, part: "Settings" }))}">Change in Settings</button></div>
      </div></section>
      <section><div class="sl">Trips</div><div class="band"><div class="ct head"><span>Time</span><span>Direction</span><span class="n">Seconds</span><span class="n dist">Bottom</span><span>What it did</span></div>${rows}</div></section>
    </main>`;
  }

  /** An automation's Settings: its recipe's form (Task 36). */
  _aSettings(d) {
    if (!this._draft || this._editFor !== `a:${d.id}`) return "<main></main>";
    // Your own steps (or a recipe's steps made its own): its own times of day; the rows are Steps.
    const own = () => {
      const periods = this._periodsLine();
      return `${periods.form}<section><div class="sl">Steps <span class="est">— what it does</span></div><div class="band"><div class="does" style="padding:14px 20px"><div class="say ro">${partsHtml(d.does)}</div></div><div class="row"><div class="grow small">${periods.line}</div><button type="button" class="btn sm" data-act="go" data-v="${esc(hashOf({ aid: d.id, part: "Steps" }))}">Steps</button></div></div></section>${this._replaces(d.own_steps ? ["Its settings are its steps now: change them on Steps, or as YAML."] : [], { detail: d })}`;
    };
    const form = (d.recipe_id && this._recipeForm(d.recipe_id, { detail: d })) || own();
    const banner = d.recipe_id ? "" : this._ownBanner(d);
    const helpers = (d.made_for_ha || []).some((h) => h.enabled)
      ? `<div class="replaces">Deleting this automation removes its sensors from Home Assistant; you’re asked first and shown where they’re used.</div>` : "";
    return `<main>${this._askRow(`a:${d.id}`)}${banner}${this._nameSection({ room: true })}${form}${this._recipeFoot(d)}${helpers}${this._deleteSection(d)}</main>`;
  }

