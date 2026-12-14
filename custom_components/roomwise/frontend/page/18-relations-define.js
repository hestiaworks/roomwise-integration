  // ---- Relations: what makes each light and fan run --------------------------------------------

  _relations(area) {
    const lanes = (this._data.relations || []).filter((l) => area === "All" || l.room.startsWith(`${area} · `));
    const go = (l) => `data-act="go" data-v="${esc(hashOf({ aid: l.open, part: "Settings" }))}"`;
    const body = lanes.length ? lanes.map((l) => `<div class="grp">${esc(l.room)}</div><div class="rl"><div class="srcs">${
      l.srcs.map((x) => `<button type="button" class="${esc(x.cls)}" ${go(l)}><b>${esc(x.name)}</b><small>${esc(x.sub)}</small></button>`).join("")}</div>${ARROW}<button type="button" class="node blk" ${go(l)}><b>${esc(l.block)}</b><small>${esc(l.sub)}</small></button>${ARROW}<div class="outs">${
      l.outs.map((o) => `<button type="button" class="${esc(o.cls)}" ${go(l)}>${esc(o.name)}</button>`).join("")}</div></div>`).join("")
      : `<div class="quiet-line">No light or fan is run by an automation here.</div>`;
    return `<section><div class="band">${body}</div><div class="small" style="margin-top:10px">What makes each light and fan run. Click anything to open the automation that does it.</div></section>`;
  }
}

customElements.get("ha-panel-roomwise-page") || customElements.define("ha-panel-roomwise-page", RoomwisePage);
// The plain name, for a preview or a dashboard that embeds the page.
customElements.get("roomwise-page") || customElements.define("roomwise-page", class extends RoomwisePage {});
