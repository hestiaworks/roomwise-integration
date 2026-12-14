  // -- Steps: the automation's Steps editor over the recipe's steps, blanks dashed -----------------

  _recipeSteps() {
    const rc = this._rc;
    const steps = rc.tabs.steps || [];
    const ib = (label, sym, f, off) => `<button type="button" class="ib" aria-label="${label}"${off ? " disabled" : ` ${this._on(f)}`}>${sym}</button>`;
    const rows = steps.map((st) => {
      const units = steps.filter((x) => x.at === st.at);
      const k = units.indexOf(st);
      const id = st.ids[0];
      const parts = (st.parts || []).map((p, n) => {
        if (!String(p.cls).startsWith("chip")) return `<span class="${esc(p.cls)}">${esc(p.text)}</span>`;
        if (!p.edit) return `<button type="button" class="${esc(p.cls)}">${esc(p.text)}</button>`;
        const key = `${st.ids.join("+")}#${n}`;
        const open = rc.chip?.key === key;
        return `<span class="anchor"><button type="button" class="${esc(p.cls)}${open ? " sel" : ""}" aria-expanded="${open}" ${this._on(() => { rc.chip = open ? null : { key, edit: p.edit, fixed: "" }; this._render(); })}>${esc(p.text)}</button>${open ? this._chipPop(p) : ""}</span>`;
      }).join("");
      return `<div class="rwr${st.ind ? " ind" : ""}" data-step="${esc(id)}"><span class="grip" aria-hidden="true"${st.ind ? "" : ' draggable="true"'}>${st.ind ? "" : "⋮⋮"}</span><span class="${esc(st.kw_cls)}">${esc(st.kw)}</span><div class="say">${parts}</div><span class="ibs">${
        st.ind ? "" : ib("Move up", "↑", () => this._rcOp({ op: "move", row_id: id, dir: -1 }), k <= 0) + ib("Move down", "↓", () => this._rcOp({ op: "move", row_id: id, dir: 1 }), k >= units.length - 1)}${
        ib("Remove", "✕", () => this._rcOp({ op: "remove", row_id: id }))}</span>${st.note ? `<div class="blkset">${esc(st.note)}</div>` : ""}</div>`;
    }).join("");
    const item = ([label, small, kind]) => {
      const [kw, rest] = label.split(" · ");
      return `<button type="button" role="menuitem" ${this._on(() => this._rcAddStep(kind))}>${esc(kw)} · ${esc(rest)}<small>${esc(small)}</small></button>`;
    };
    const items = (rc.addMore ? [...ADD_MENU.filter((x) => x[2] !== "more"), ...ADD_MORE] : ADD_MENU).filter((x) => x[2] !== "wall_switch");
    // My blocks, under their own heading: picking one puts it in as a step, its settings filled in next
    const mine = this._blocks?.mine || [];
    const mineItems = mine.map((b) => `<button type="button" role="menuitem" ${this._on(() => { rc.addOpen = false; this._rcOp({ op: "add", at: "", row: { kind: "block", block: b.id, settings: {} } }); })}>BLOCK · ${esc(b.name)}<small>${b.kind === "states" ? "a block built as states" : "a block built from steps"}</small></button>`).join("");
    const group = mineItems ? `<div class="sl" role="presentation" style="grid-column:1 / -1;height:auto;margin:0;padding:12px 16px 4px;background:var(--canvas)">Blocks</div>${mineItems}` : "";
    const menu = rc.addOpen ? `<div class="addmenu" role="menu" aria-label="Add a step">${items.map(item).join("")}${group}</div>` : "";
    return `<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow">The recipe’s steps. Dashed chips are blanks, filled from each automation’s settings. A plain chip is the same for every automation.</span></div>
      <section><div class="sl">Steps <span class="est">— the same editor as an automation’s</span></div><div class="rws">${rows}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { rc.addOpen = !rc.addOpen; rc.addMore = false; this._render(); })}>+ Add a step</button><span class="small">drag ⋮⋮ to reorder</span></div>${menu}</div></section>`;
  }

  _rcAddStep(kind) {
    const rc = this._rc;
    if (kind === "more") { rc.addMore = true; this._render(); return; }
    rc.addOpen = false;
    rc.addMore = false;
    const { kind: k, ...rest } = clone(NEW_ROWS[kind]);
    this._rcOp({ op: "add", at: "", row: { kind: k, ...rest } });
  }

  /** A chip's choices: one of the recipe's settings (a dashed blank), or a fixed value. */
  _chipPop(p) {
    const rc = this._rc;
    const e = p.edit;
    const labels = rc.tabs.labels || {};
    const set = (value) => this._rcOp({ op: "set", row_id: e.id, path: e.path, value });
    // a blank offers the settings of its own kind (a motion sensor's chip: the motion sensors)
    const all = rc.model.inputs || [];
    const was = e.blank && all.find((i) => i.key === e.blank);
    const fit = was ? all.filter((i) => i.kind === was.kind) : all;
    const inputs = fit.map((i) => `<button type="button" class="po${e.blank === i.key ? " on" : ""}" ${this._on(() => set(`$${i.key}`))}>${esc(labels[i.key] || i.label || i.key)}<span class="small" style="margin-left:auto">${esc(i.kind)}</span></button>`).join("");
    const unit = e.kind === "number" ? e.unit || "" : "";
    const fixed = () => {
      const raw = String(rc.chip?.fixed ?? "").trim();
      if (!raw) return;
      const value = e.kind === "number" ? Number(raw.replace(",", ".")) * Number(e.scale || 1)
        : e.kind === "entities" || e.kind === "periods" ? raw.split(/[\s,]+/).filter(Boolean) : raw;
      if (e.kind === "number" && !Number.isFinite(value)) return;
      set(value);
    };
    return `<div class="pop" role="dialog" aria-label="${esc(p.text)}"><div class="ph">A setting<small>filled from each automation’s settings</small></div>${inputs}<div class="ph">A fixed value<small>the same for every automation</small></div><div class="pf"><div class="field wide"><div class="inpu"><input class="inp" data-rfix value="${esc(rc.chip?.fixed ?? (e.blank ? "" : p.text))}" aria-label="A fixed value" style="width:100%"><span class="small">${esc(unit)}</span></div></div></div><div class="pa"><button type="button" class="btn sm primary" ${this._on(fixed)}>Use this value</button><button type="button" class="btn sm quiet" ${this._on(() => { rc.chip = null; this._render(); })}>Cancel</button></div></div>`;
  }

  // -- Words: the sentence and each outcome's line, as templates ------------------------------------

  /** A words template with its holes as their setting's name: `{ }` and `[ ]` coloured. */
  _tplHtml(text) {
    const labels = this._rc.tabs.labels || {};
    let out = "", depth = 0;
    const src = String(text || "");
    for (let i = 0; i < src.length; i++) {
      const c = src[i];
      if (c === "{") {
        const end = src.indexOf("}", i);
        if (end < 0) { out += esc(src.slice(i)); break; }
        const inner = src.slice(i + 1, end);
        const key = inner.split("|")[0];
        out += `<span class="v">{${esc(labels[key] || key)}}</span>`;
        i = end;
      } else if (c === "[" || c === "]" || (c === "|" && depth > 0)) {
        depth += c === "[" ? 1 : c === "]" ? -1 : 0;
        out += `<span class="o">${c}</span>`;
      } else out += esc(c);
    }
    return out;
  }

  /** A template, drawn; Edit (or a click) turns it into its text, where "{" offers the settings. */
  _tplEditor(path, { quoted = false } = {}) {
    const rc = this._rc;
    const v = getAt(rc.model.words, path) ?? "";
    if (rc.tplEdit !== path) return null;
    const holes = rc.hole?.path === path ? `<div class="pop" style="position:static;width:auto;margin:0 16px 16px" role="listbox" aria-label="Settings">${(rc.model.inputs || []).map((i) =>
      `<button type="button" class="po" role="option" aria-selected="false" ${this._on(() => this._insertHole(path, i.key))}>${esc((rc.tabs.labels || {})[i.key] || i.label || i.key)}<span class="small" style="margin-left:auto">{${esc(i.key)}}</span></button>`).join("")}</div>` : "";
    return `<textarea class="tpl" data-rtpl="${esc(path)}" aria-label="${quoted ? "Its line" : "What it does"}">${esc(v)}</textarea>${holes}`;
  }

  _insertHole(path, key) {
    const rc = this._rc;
    const v = String(getAt(rc.model.words, path) ?? "");
    const at = rc.hole?.at ?? v.length;
    setAt(rc.model.words, path, `${v.slice(0, at)}${key}}${v.slice(at)}`);
    rc.hole = null;
    this._rcChanged();
  }

  /** Each outcome's Activity line: `say.so` where the file has one, else `did`. */
  _outcomeLines() {
    const outs = this._rc.model.words?.outcomes || {};
    return Object.entries(outs).map(([o, w]) => {
      if (typeof w === "string") return [o, `outcomes/${o}`];
      if (w && typeof w.say === "object" && w.say && typeof w.say.so === "string") return [o, `outcomes/${o}/say/so`];
      if (w && typeof w.say === "string") return [o, `outcomes/${o}/say`];
      return [o, `outcomes/${o}/did`];
    });
  }

  _recipeWords() {
    const rc = this._rc;
    const t = rc.tabs;
    if (!rc.model.words) rc.model.words = {};
    const open = (path) => this._on(() => { rc.tplEdit = rc.tplEdit === path ? null : path; rc.hole = null; this._render(); });
    const does = this._tplEditor("does") ?? `<div class="tpl" role="button" tabindex="0" aria-label="Edit what it does" ${open("does")}>${this._tplHtml(rc.model.words.does)}</div>`;
    const preview = t.preview_of ? `<div class="row tall"><div class="grow"><div class="small">Preview · with ${esc(t.preview_of)}’s settings</div><div class="say ro">${partsHtml(t.preview)}</div></div></div>` : "";
    const lines = this._outcomeLines().map(([o, path]) => {
      const ed = this._tplEditor(path, { quoted: true });
      const v = getAt(rc.model.words, path) ?? "";
      return `<div class="irow wl"><span class="kw br">${esc(o.replace(/_/g, " "))}</span><span class="nm">“${this._tplHtml(v).replace(/class="v"/g, 'style="color:var(--accent-ink)"').replace(/class="o"/g, 'style="color:var(--c-blk)"')}”</span><button type="button" class="btn sm quiet" aria-expanded="${rc.tplEdit === path}" ${open(path)}>${rc.tplEdit === path ? "Done" : "Edit"}</button></div>${ed || ""}`;
    }).join("");
    const outcomes = lines ? `<section><div class="sl">Activity and Trips <span class="est">— one line per outcome</span></div><div class="band wl">${lines}</div></section>` : "";
    return `<section><div class="sl">What it does <span class="est">— the sentence on Now and in the list</span></div><div class="band">${does}<div class="legendline"><span><span style="color:var(--accent-ink)">{ }</span> a setting, shown as its chip</span><span><span style="color:var(--c-blk)">[ ]</span> only when the settings inside are filled</span><span>Type { to pick a setting</span></div>${preview}</div></section>
      ${outcomes}<div class="replaces">Leave a sentence empty and Roomwise writes a plain one from the steps, so a quick recipe still reads well.</div>`;
  }

  // -- File: the same recipe as YAML -----------------------------------------------------------------

  _recipeFile() {
    const rc = this._rc;
    if (rc.ed) return this._recipeEditor();
    const path = `/config/${rc.file}`;
    const name = String(rc.file || "").split("/").pop() || `${rc.rid}.yaml`;
    const copy = () => navigator.clipboard?.writeText(rc.text).catch(() => {});
    const download = () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([rc.text], { type: "text/yaml" }));
      a.download = name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    };
    const problems = (rc.problems || []).map((p) => `<div class="row"><span class="small" style="white-space:nowrap">line ${esc(p.line)}</span><span class="grow">${esc(p.text)}${p.suggestion ? ` Did you mean <b>${esc(p.suggestion)}</b>?` : ""}</span></div>`).join("");
    const lines = String(rc.text || "").replace(/\n$/, "").split("\n").map((l) => `<span class="cl">${yamlLine(l) || "&nbsp;"}</span>`).join("");
    return `<section>${rc.kind === "block" ? `<div class="sl">The block as a file <span class="est">— the same block as the other tabs; edit either</span></div>` : `<div class="sl">The recipe as a file <span class="est">— the same recipe as the other tabs; edit either</span></div>`}<div class="band"><div class="row"><span class="small grow">${esc(path)}</span><button type="button" class="btn sm" ${this._on(() => this._edOpen())}>Edit</button><button type="button" class="btn sm quiet" ${this._on(copy)}>Copy</button><button type="button" class="btn sm quiet" ${this._on(download)}>Download</button></div>${problems}<pre class="code">${lines}</pre></div></section>
      <div class="replaces">Edit the file in any editor; Roomwise reads it again when it changes and shows a Problem if a line doesn’t fit.</div>`;
  }

  // -- File · editing: checked as you type, completion where the cursor is -----------------------------

  /** Opens the editor (with `text` and the cursor at `at` = {line, col}, as the preview opens it). */
  async _edOpen(text = null, at = null) {
    const rc = this._rc;
    if (!rc || rc.loading || rc.gone) return;
    if (text != null) rc.text = text;
    rc.ed = { kind: null, ac: null, acSeq: 0, checkT: null, quiet: false, opened: rc.savedText, focusAt: at };
    this._render();
    const kind = await editorKind();
    if (this._rc !== rc || !rc.ed) return;
    rc.ed.kind = kind;
    this._render();
    if (text != null) this._edCheck();
  }

  _recipeEditor() {
    const rc = this._rc;
    const name = String(rc.file || "").split("/").pop() || `${rc.rid}.yaml`;
    const probs = rc.problems || [];
    const errs = [...new Set(probs.filter((p) => p.severity !== "warning").map((p) => Number(p.line)))];
    const label = `${rc.kind === "block" ? "Block" : "Recipe"} file editor${errs.length ? `, line ${errs[0]} has a problem` : ""}`;
    const { box } = this._codeBox(rc, name, label);
    const ha = rc.ed.kind === "ha" ? " The page uses Home Assistant’s own code editor, so it looks and behaves like its YAML editor." : "";
    return `<section><div class="sl">${esc(name)} <span class="est">— checked as you type; Save stays off while anything is wrong</span></div><div class="band">${box}</div></section>
      <div class="replaces">Completion offers what fits where the cursor is: setting kinds after <span class="mono">type:</span>, your inputs after <span class="mono">$</span>, step and block names, and entity ids from Home Assistant.${ha}</div>`;
  }

  /** The code editor and the problems under it (`line N` and the words): Home Assistant's editor
   *  when it is there, else a textarea over the coloured text. `rc` holds `ed`, `text`, `problems`. */
  _codeBox(rc, name, label) {
    const probs = rc.problems || [];
    const errs = [...new Set(probs.filter((p) => p.severity !== "warning").map((p) => Number(p.line)))];
    const ac = this._edAc();
    let ed;
    if (rc.ed.kind === "ha") {
      ed = `<div class="ed ha" role="group" aria-label="${esc(label)}"><div class="src"><ha-code-editor mode="yaml" autocomplete-entities data-redit aria-label="${esc(name)}"></ha-code-editor>${ac}</div></div>`;
    } else {
      const lines = String(rc.text ?? "").split("\n");
      const bad = new Map(probs.map((p) => [Number(p.line), (String(p.text).match(/“([^”]+)”/) || [])[1]]));
      const gut = lines.map((_, i) => `<span${errs.includes(i + 1) ? ' class="e"' : ""}>${i + 1}</span>`).join("");
      const src = lines.map((l, i) => `<span class="cl">${markBad(yamlLine(l), bad.get(i + 1)) || "&nbsp;"}</span>`).join("");
      // until it's known whether Home Assistant's editor comes, the text shows as it will look
      const ta = rc.ed.kind === "plain" ? `<textarea data-redit spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" aria-label="${esc(name)}">${esc(rc.text)}</textarea>` : "";
      ed = `<div class="ed" role="group" aria-label="${esc(label)}"><div class="gut">${gut}</div><div class="src"><div class="edw">${src}${ta}</div>${ac}</div></div>`;
    }
    const errl = probs.map((p) => `<div class="errl"><b>line ${esc(p.line)}</b><span>${problemWords(p)}</span></div>`).join("");
    return { box: `${ed}${errl}`, errs };
  }

  /** The suggestions, drawn under the cursor's line. */
  _edAc() {
    const a = this._edc().ed.ac;
    if (!a || !a.items.length) return "";
    return `<div class="ac" role="listbox" aria-label="Suggestions" style="left:${a.left}px;top:${a.top}">${a.items.map((x, i) =>
      `<div${i === a.on ? ' class="on"' : ""} role="option" aria-selected="${i === a.on}" ${this._on(() => this._edPick(i))}>${esc(x.text)} <small>${esc(x.detail || "")}</small></div>`).join("")}</div>`;
  }

  /** After drawing: Home Assistant's editor gets the text once and `hass` each time; a cursor asked for is put. */
  /** Home Assistant's time inputs take their value and locale as properties, not attributes. */
  _timeMount() {
    for (const el of this._root.querySelectorAll("ha-time-input[data-zt]")) {
      el.hass = this._hass;
      el.locale = this._hass?.locale;
      const v = el.getAttribute("value") || "";
      if (el.value !== v) el.value = v;
    }
  }

  /** The editor on show: the recipe's File tab, or an automation's YAML tab. */
  _edc() {
    const r = this._s.route;
    return r.aid != null && r.part === "YAML" ? this._ay : this._rc;
  }

  _edMount() {
    const rc = this._edc();
    const ed = rc?.ed;
    if (!ed?.kind) return;
    const el = this._root.querySelector("[data-redit]");
    if (!el) return;
    if (el.tagName === "HA-CODE-EDITOR") {
      el.hass = this._hass;
      if (!el._rwFilled) { el._rwFilled = true; el.value = rc.text; }
    }
    const at = ed.focusAt;
    if (!at) return;
    ed.focusAt = null;
    const text = String(rc.text ?? "");
    const off = text.split("\n").slice(0, at.line - 1).reduce((n, l) => n + l.length + 1, 0) + at.col;
    setTimeout(() => {
      if (el.tagName === "TEXTAREA") { el.focus(); el.setSelectionRange(off, off); } else el.codemirror?.dispatch({ selection: { anchor: off } });
      this._edComplete();
    }, 0);
  }

  /** Where the cursor is in whichever editor shows: the text, the offset, its line, column and the line before it. */
  _edCaret() {
    const el = this._root.querySelector("[data-redit]");
    if (!el) return null;
    let text, at;
    if (el.tagName === "TEXTAREA") { text = el.value; at = el.selectionStart ?? text.length; } else {
      const cm = el.codemirror;
      if (!cm) return null;
      text = cm.state.doc.toString();
      at = cm.state.selection.main.head;
    }
    const head = text.slice(0, at);
    const before = head.slice(head.lastIndexOf("\n") + 1);
    return { el, text, at, line: head.split("\n").length, col: before.length, before };
  }

  /** A key typed (or the text changed in Home Assistant's editor): checked after a pause, completion asked. */
  _edInput(text) {
    const rc = this._edc();
    if (!rc?.ed) return;
    rc.text = text;
    clearTimeout(rc.ed.checkT);
    rc.ed.checkT = setTimeout(() => this._edCheck(), CHECK_AFTER_MS);
    if (rc.ed.quiet) { rc.ed.quiet = false; rc.ed.ac = null; } else this._edComplete();
    this._render();
  }

  /** recipe/check: the problems by line; a text that reads gives the other tabs its model. */
  _edCheck() {
    const rc = this._edc();
    if (!rc?.ed) return null;
    clearTimeout(rc.ed.checkT);
    rc.ed.checkT = null;
    const text = rc.text;
    if (rc === this._ay) return this._yamlCheck(rc, text);
    rc.pending = (async () => {
      const res = await this._ws((rc.kind === "block" ? { type: "roomwise/block/check", block_id: rc.rid, text } : { type: "roomwise/recipe/check", recipe_id: rc.rid, text }));
      if (this._edc() !== rc || rc.text !== text || !res) return;
      rc.problems = res.problems || [];
      if (rc.kind === "block") { if (res.kind) { rc.model = res; rc.tabs = RecipeTabs(res); } } else
      if (res.model) { rc.model = res.model; rc.tabs = RecipeTabs(res); if (!rc.saved) rc.saved = clone(res.model); }
      this._render();
    })();
    return rc.pending;
  }

  /** recipe/complete when the cursor is where something fits; the list closes anywhere else. */
  async _edComplete() {
    const rc = this._edc();
    const c = this._edCaret();
    if (!rc?.ed || !c || rc === this._ay) return;
    const seq = ++rc.ed.acSeq;
    if (!COMPLETES.test(c.before)) { if (rc.ed.ac) { rc.ed.ac = null; this._render(); } return; }
    const res = await this._ws((rc.kind === "block" ? { type: "roomwise/block/complete", text: c.text, line: c.line, col: c.col } : { type: "roomwise/recipe/complete", text: c.text, line: c.line, col: c.col }));
    if (this._edc() !== rc || !rc.ed || seq !== rc.ed.acSeq) return;
    const items = (res?.suggestions || []).slice(0, 8);
    rc.ed.ac = items.length ? { items, on: 0, ...this._edAcPlace(c, items.length) } : null;
    this._render();
  }

  /** The list's place in .src: under the cursor's line, kept inside what shows of the editor. */
  _edAcPlace(c, n) {
    const src = this._root.querySelector(".ed .src");
    if (c.el.tagName !== "TEXTAREA") {
      const p = c.el.codemirror?.coordsAtPos?.(c.at);
      const box = src?.getBoundingClientRect();
      if (!p || !box) return { left: 16, top: "12px" };
      return { left: Math.max(0, Math.min(Math.round(p.left - box.left), box.width - 284)), top: `${Math.round(p.bottom - box.top + 4)}px` };
    }
    const probe = document.createElement("span");
    probe.textContent = "0000000000";
    probe.style.cssText = "position:absolute;visibility:hidden;white-space:pre";
    c.el.parentElement.appendChild(probe);
    const ch = probe.getBoundingClientRect().width / 10 || 7.8;
    probe.remove();
    const ed = src.closest(".ed");
    const room = ed.scrollLeft + ed.clientWidth - 44 - 284;
    // under the line when the list fits there, else above it (the editor clips what sticks out)
    const lines = c.text.split("\n").length, rows = Math.min(8, n) * 29.4 / 22.1;
    const top = lines - c.line >= rows || c.line - 1 < rows ? `calc(12px + 1.7em * ${c.line})` : `calc(12px + 1.7em * ${c.line - 1} - ${Math.ceil(Math.min(8, n) * 29.4)}px)`;
    return { left: Math.round(Math.max(0, Math.min(16 + c.col * ch, room))), top };
  }

  /** A suggestion taken: it replaces what was typed of it. */
  _edPick(i) {
    const rc = this._edc();
    const a = rc?.ed?.ac;
    const c = this._edCaret();
    if (!a || !c || !a.items[i]) return;
    const s = a.items[i].text;
    const typeAt = c.before.match(/\btype:\s*([^,{}]*)$/);
    const cut = s.startsWith("$") ? (c.before.match(/\$\w*$/) || [""])[0].length : typeAt ? typeAt[1].length : (c.before.match(/\w*$/) || [""])[0].length;
    const from = c.at - cut;
    rc.ed.ac = null;
    rc.ed.quiet = true;
    if (c.el.tagName === "TEXTAREA") {
      c.el.value = c.text.slice(0, from) + s + c.text.slice(c.at);
      c.el.focus();
      c.el.setSelectionRange(from + s.length, from + s.length);
      this._edInput(c.el.value);
    } else {
      c.el.codemirror.dispatch({ changes: { from, to: c.at, insert: s }, selection: { anchor: from + s.length } });
      c.el.codemirror.focus();
    }
  }

  /** ↑ ↓ move through the suggestions, Enter or Tab takes one, Escape closes them. */
  _edKey(e) {
    const a = this._edc()?.ed?.ac;
    if (!a || !e.composedPath?.().some((n) => n?.dataset?.redit !== undefined)) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") a.on = (a.on + (e.key === "ArrowDown" ? 1 : -1) + a.items.length) % a.items.length;
    else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); e.stopPropagation(); this._edPick(a.on); return; }
    else if (e.key === "Escape") this._edc().ed.ac = null;
    else { if (/^(ArrowLeft|ArrowRight|Home|End|PageUp|PageDown)$/.test(e.key)) { this._edc().ed.ac = null; this._render(); } return; }
    e.preventDefault();
    e.stopPropagation();
    this._render();
  }

