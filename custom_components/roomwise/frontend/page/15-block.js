  // ---- one block: Settings, Steps or States, File (#b/<id>/<tab>) -----------------------------------
  // The recipe screen's code with `rc.kind === "block"`: one save bar, one confirm row, one File editor.
  // A block's Settings and States show what its file says; a change is made in the file ("Edit in the
  // file", "+ Add a state" put the cursor where it goes), and `block/check` redraws the tabs as you type.

  async _loadBlock(bid) {
    this._rc = { kind: "block", rid: bid, loading: true };
    const res = await this._ws({ type: "roomwise/block/get", block_id: bid });
    if (this._rc?.rid !== bid || this._rc.kind !== "block") return;
    if (!res) { this._rc = { kind: "block", rid: bid, gone: true }; this._render(); return; }
    this._rc = {
      kind: "block", rid: bid, file: res.file, text: res.text, savedText: res.text, model: res.kind ? res : null, saved: null,
      problems: res.problems || [], tabs: RecipeTabs(res), used_by: res.used_by || {}, update: res.update,
      edit: null, ed: null, ask: null, seq: 0, pending: null,
    };
    this._render();
  }

  /** The File tab, with the cursor at `line` (what "Edit in the file" and "+ Add …" do); `text` first when given. */
  _blockAt(line, text = null) {
    const rc = this._rc;
    if (!rc) return;
    if (text != null) rc.text = text;
    this._go(hashOf({ rid: rc.rid, tab: "File", block: true }));
    this._edOpen(null, { line, col: 0 });
    if (text != null) this._edCheck();
  }

  /** The line of a top-level key, or of a name under it (`inputs:` › `power:`), for "Edit in the file". */
  _lineOf(key, name = null) {
    const lines = String(this._rc?.text || "").split("\n");
    const top = lines.findIndex((l) => l.startsWith(`${key}:`));
    if (top < 0) return 1;
    if (name == null) return top + 1;
    for (let n = top + 1; n < lines.length; n += 1) {
      if (lines[n] && !/^\s/.test(lines[n]) && !lines[n].startsWith("#")) break;
      if (new RegExp(key === "steps" ? `\\bid:\\s*["']?${name}["']?\\s*[,}]?` : `^\\s+"?${name}"?:`).test(lines[n])) return n + 1;
    }
    return top + 1;
  }

  _blockScreen() {
    const rc = this._rc;
    const r = this._s.route;
    if (!rc || rc.loading || rc.kind !== "block") return "<main></main>";
    if (rc.gone) return `<main><div class="quiet-line">There is no block ${esc(r.rid)}.</div></main>`;
    const ask = this._saveConfirm(rc);
    if (rc.ed && r.tab !== "File" && rc.text === rc.ed.opened) { clearTimeout(rc.ed.checkT); rc.ed = null; }
    if (r.tab === "File" || !rc.model) return `<main>${ask}${this._recipeFile()}</main>`;
    const states = rc.model.kind === "states";
    const body = r.tab === "Settings" ? this._blockSettings() : states ? this._blockStates() : this._blockSteps();
    return `<main>${ask}${body}</main>`;
  }

  _blockSettings() {
    const rc = this._rc;
    const m = rc.model;
    const users = [...(rc.used_by.recipes || []), ...(rc.used_by.blocks || []), ...(rc.used_by.own || [])];
    const from = /^from:/m.test(rc.text) ? `Your <b>${esc(m.name)}</b> block, added from the Library` : `Your <b>${esc(m.name)}</b> block`;
    const sub = !users.length ? "Not used by any recipe yet."
      : /^from:/m.test(rc.text) ? `Used by ${esc(users.join(", "))}. When the Library’s ${esc(m.name)} improves, you’ll see what changed and decide whether to take it.`
        : `Used by ${esc(users.join(", "))}.`;
    const head = `<section><div class="band"><div class="row tall"><div class="grow"><div>${from}</div><div class="sub">${sub}</div></div><button type="button" class="btn sm quiet" data-act="go" data-v="#blocks">All blocks</button></div></div></section>`;
    const byKey = new Map((m.inputs || []).map((i) => [i.key, i]));
    const paired = new Set((m.inputs || []).map((i) => i.pair).filter(Boolean));
    const edit = (line) => `<button type="button" class="btn sm quiet" ${this._on(() => this._blockAt(line))}>Edit in the file</button>`;
    const secs = (m.sections || []).map((sec, k) => {
      const rows = sec.inputs.filter((key) => !paired.has(key)).map((key) => {
        const i = byKey.get(key);
        const { label, small, tt, dv } = this._inputWords(i, m.inputs);
        return `<div class="irow" data-step="${esc(i.key)}"><span class="grip" aria-hidden="true"></span><span class="nm">${esc(label)}${small ? `<small>${esc(small)}</small>` : ""}</span><span class="tt">${esc(tt)}</span><span class="dv">${esc(dv)}</span><span style="display:flex;gap:4px;align-items:center">${edit(this._lineOf("inputs", i.key))}</span></div>`;
      }).join("");
      const add = k === 0 ? `<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { const t = textInsert(rc.text, "input"); this._blockAt(t.line, t.text); })}>+ Add a setting</button></div>` : "";
      return `<section><div class="sl">${esc(sec.title)}${sec.sub ? ` <span class="est">— ${esc(sec.sub)}</span>` : ""}</div><div class="band"><div class="ihead"><span></span><span>Setting</span><span>Kind</span><span>Default</span><span></span></div>${rows}${add}</div></section>`;
    }).join("");
    const gives = (m.outputs || []).map((o) => `<div class="irow" data-step="${esc(o)}"><span class="grip" aria-hidden="true"></span><span class="nm">${esc(o.replace(/_/g, " "))}</span><span class="tt">outcome</span><span class="dv"></span><span style="display:flex;gap:4px;align-items:center">${edit(this._lineOf("outputs"))}</span></div>`).join("");
    const givesBand = `<section><div class="sl">Gives <span class="est">— the outcomes a recipe can branch on</span></div><div class="band">${gives}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { const t = textInsert(rc.text, "output"); this._blockAt(t.line, t.text); })}>+ Add an outcome</button></div></div></section>`;
    const mem = Object.entries(m.remember || {}).map(([k, v]) => `<div class="irow" data-step="${esc(k)}"><span class="grip" aria-hidden="true"></span><span class="nm">${esc(k.replace(/_/g, " "))}</span><span class="tt">remembered</span><span class="dv">${esc(v == null ? "nothing" : String(v))}</span><span style="display:flex;gap:4px;align-items:center">${edit(this._lineOf("remember"))}</span></div>`).join("");
    const memBand = m.kind === "states" ? `<section><div class="sl">Remembers <span class="est">— kept through restarts</span></div><div class="band"><div class="ihead"><span></span><span>Remembers</span><span></span><span>Starts as</span><span></span></div>${mem}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { const t = textInsert(rc.text, "remember"); this._blockAt(t.line, t.text); })}>+ Add</button></div></div></section>` : "";
    return `${head}${secs}${givesBand}${memBand}`;
  }

  /** A steps block's Steps: the rows as a recipe's Steps tab words them, a `give` as a row "gives <outcome>". */
  _blockSteps() {
    const rc = this._rc;
    const rows = (rc.tabs.steps || []).map((st) => {
      const parts = (st.parts || []).map((p) => (String(p.cls).startsWith("chip")
        ? `<button type="button" class="${esc(p.cls)}" ${this._on(() => this._blockAt(this._lineOf("steps", st.ids[0]) || 1))}>${esc(p.text)}</button>`
        : `<span class="${esc(p.cls)}">${esc(p.text)}</span>`)).join("");
      return `<div class="rwr${st.ind ? " ind" : ""}" data-step="${esc(st.ids[0])}"><span class="grip" aria-hidden="true"></span><span class="${esc(st.kw_cls)}">${esc(st.kw)}</span><div class="say">${parts}</div><span class="ibs"></span>${st.note ? `<div class="blkset">${esc(st.note)}</div>` : ""}</div>`;
    }).join("");
    return `<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow">The block’s steps. Dashed chips are its settings, filled in by the recipe that uses it. A step that gives an outcome is where the recipe’s branch for it goes.</span></div>
      <section><div class="sl">Steps <span class="est">— the same editor as an automation’s</span></div><div class="rws">${rows}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => this._blockAt(this._lineOf("steps")))}>Edit in the file</button><span class="small">a click on a chip opens its line</span></div></div></section>`;
  }

  /** A states block's States: a section per state, a row per way out, "WHEN … → goes to …". */
  _blockStates() {
    const rc = this._rc;
    const m = rc.model;
    const labels = Object.fromEntries((m.inputs || []).map((i) => [i.key, i.label || i.key.replace(/_/g, " ")]));
    const say = (v) => {
      const k = typeof v === "string" && v.startsWith("$") ? v.slice(1) : null;
      return k ? { text: labels[k] || k, cls: "chip ph" } : { text: String(v), cls: "chip" };
    };
    const time = (v) => (typeof v === "number" ? `${v} s` : v);
    const chip = (p, line) => `<button type="button" class="${esc(p.cls)}" title="Edit in the file" ${this._on(() => this._blockAt(line))}>${esc(p.text)}</button>`;
    const w = (t) => `<span class="w">${esc(t)}</span>`;
    const way = (x, kw) => {
      const line = x.line || 1;
      const ev = x.when || {};
      const parts = [];
      if (ev.sensor != null) {
        parts.push(chip(say(ev.sensor), line));
        if (ev.above != null) parts.push(w("goes above"), chip(say(ev.above), line));
        else if (ev.below != null) parts.push(w("goes below"), chip(say(ev.below), line));
        else { parts.push(w("changes")); if (ev.from != null) parts.push(w("from"), chip(say(ev.from), line)); if (ev.to != null) parts.push(w("to"), chip(say(ev.to), line)); }
      }
      if (x.for) parts.push(w("for"), chip(say(typeof x.for === "number" ? time(x.for) : x.for), line));
      const cond = x.if;
      if (cond && typeof cond === "object") {
        const what = cond.memory ?? cond.state ?? cond.numeric;
        const op = cond.older_than != null ? "older than" : cond.above != null ? "above" : cond.below != null ? "below" : "is";
        const val = cond.older_than ?? cond.above ?? cond.below ?? cond.is;
        if (what != null) parts.push(w("· only if"), chip(say(typeof what === "string" ? what.replace(/_/g, " ") : what), line), w(op), chip(say(typeof val === "number" ? time(val) : val), line));
        else if (cond.period) parts.push(w("· only in"), chip({ text: [].concat(cond.period).join(", "), cls: "chip" }, line));
      }
      if (x.go) parts.push(w("→ goes to"), chip({ text: x.go, cls: "chip" }, line));
      if (x.give) parts.push(w("· gives"), chip({ text: x.give, cls: "chip" }, line));
      return `<div class="rwr" data-step="${esc(`${line}`)}"><span class="grip" aria-hidden="true"></span><span class="${kw === "after" ? "kw br" : "kw when"}">${esc(kw === "after" ? "after" : "WHEN")}</span><div class="say">${parts.join(" ")}</div><span class="ibs"></span></div>`;
    };
    const afterRow = (x) => {
      const line = x.line || 1;
      const parts = [chip(say(x.for), line), w("→ goes to"), chip({ text: x.go, cls: "chip" }, line)];
      if (x.give) parts.push(w("· gives"), chip({ text: x.give, cls: "chip" }, line));
      return `<div class="rwr" data-step="${esc(`${line}`)}"><span class="grip" aria-hidden="true"></span><span class="kw br">after</span><div class="say">${parts.join(" ")}</div><span class="ibs"></span></div>`;
    };
    const secs = (m.states || []).map((st) => {
      const start = st.start ? ` <span class="est">start</span>` : "";
      const ways = (st.ways || []).map((x) => way(x, "when")).join("") + (st.after ? afterRow(st.after) : "");
      const empty = ways ? "" : `<div class="quiet-line">No way out of this state.</div>`;
      return `<section><div class="sl">${esc(st.name)}${start}</div><div class="rws">${ways}${empty}</div></section>`;
    }).join("");
    return `<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow">The block’s states. It starts in the one marked start and moves on the ways written under each state. A click on a chip opens that line in the file.</span></div>
      ${secs}<div class="rwadd" style="padding:0"><button type="button" class="btn sm" ${this._on(() => { const t = textInsert(rc.text, "state"); this._blockAt(t.line, t.text); })}>+ Add a state</button><button type="button" class="btn sm quiet" ${this._on(() => this._blockAt(this._lineOf("states")))}>Edit in the file</button></div>`;
  }

