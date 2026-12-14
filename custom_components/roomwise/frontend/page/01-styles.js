/* steps */
.rws{border:1px solid var(--line);background:var(--surface)}
.rwr{display:grid;grid-template-columns:24px 66px minmax(0,1fr) auto;align-items:start;gap:10px 12px;padding:12px 16px}
.rws > * + *{border-top:1px solid var(--line)}
.rwr.ind{padding-left:52px;background:linear-gradient(90deg,transparent 30px,var(--line) 30px,var(--line) 31px,transparent 31px)}
.grip{color:var(--disabled);font:700 14px/30px Barlow;text-align:center;cursor:grab;user-select:none}
.kw{height:30px;display:flex;align-items:center;justify-content:center;border-radius:2px;font:700 11px/1 Barlow;letter-spacing:.12em}
.kw.when{background:var(--raised);color:var(--c-when);box-shadow:inset 3px 0 0 var(--c-when)}
.kw.if{background:var(--raised);color:var(--muted)}
.kw.then{background:var(--wash);color:var(--accent-ink)}
.kw.blk{background:var(--raised);color:var(--c-blk);box-shadow:inset 3px 0 0 var(--c-blk)}
.kw.br{background:transparent;border:1px solid var(--line);color:var(--ink);letter-spacing:.02em;font-size:12px}
button.kw{width:100%;padding:0;border:0;cursor:pointer}
.say{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font:400 14px/30px Barlow;min-width:0}
.say .w{color:var(--muted)}
.say b{font-weight:600}
.blkset{grid-column:3 / 5;padding:8px 12px;background:var(--canvas);border:1px solid var(--line);font:400 13px/1.5 Barlow;color:var(--muted)}
.ibs{display:flex;gap:2px}
.ib{width:30px;height:30px;padding:0;border:1px solid transparent;border-radius:2px;background:transparent;color:var(--muted);font:600 14px/1 Barlow;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.ib:hover{border-color:var(--line);color:var(--ink)}
.rwadd{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px 16px}
.addmenu{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line)}
.addmenu button{display:flex;flex-direction:column;gap:3px;align-items:flex-start;padding:10px 16px;border:0;background:var(--canvas);color:var(--ink);text-align:left;font:600 14px/1.3 Barlow;cursor:pointer}
.addmenu button small{font:400 12px/1.4 Barlow;color:var(--muted)}
.addmenu button:hover{background:var(--raised)}
/* humidity mini chart */
.hc{padding:14px 20px 10px}
.hc-p{position:relative;height:110px;margin:0 64px 0 30px}
.hc-p svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.hc-y{position:absolute;left:-30px;width:24px;text-align:right;font:400 11px/1 Barlow;color:var(--muted);transform:translateY(-50%)}
.hc-r{position:absolute;left:calc(100% + 6px);transform:translateY(-50%);font:600 11px/1 Barlow;white-space:nowrap}
.hc-x{position:relative;height:14px;margin:6px 64px 0 30px;font:400 11px/1 Barlow;color:var(--muted)}
.hc-x span{position:absolute;transform:translateX(-50%);white-space:nowrap}
/* trips */
.cd{padding:16px 20px 12px;display:flex;flex-direction:column;gap:10px}
.cd-p{position:relative;height:54px;margin:0 8px;background:var(--canvas);border:1px solid var(--line)}
.cd-dot{position:absolute;width:10px;height:10px;border-radius:50%;transform:translate(-50%,-50%)}
.cd-dot.up{background:var(--c-up);top:30%}
.cd-dot.down{background:var(--c-down);top:70%}
.cd-win{position:absolute;top:-6px;bottom:-6px;width:2px;background:var(--ink)}
.cd-x{position:relative;height:14px;margin:0 8px;font:400 11px/1 Barlow;color:var(--muted)}
.cd-x span{position:absolute;transform:translateX(-50%)}
.ct{display:grid;grid-template-columns:60px 128px 70px 82px minmax(0,1fr);align-items:center;gap:12px;padding:10px 20px;font:400 14px/1.4 Barlow}
.ct.head{min-height:34px;font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.ct .t{font:500 13px/1.4 'Roboto Mono',monospace}
.ct .n{font:500 13px/1.4 'Roboto Mono',monospace;text-align:right}
.ct .did{color:var(--muted);font-size:13px}
.dir{justify-self:start;display:inline-flex;align-items:center;gap:6px;font:600 13px/1 Barlow}
.dir i{width:10px;height:10px;border-radius:50%;display:inline-block;flex:none}
.dir.up i{background:var(--c-up)}.dir.down i{background:var(--c-down)}.dir.near i{background:var(--disabled)}
/* relations */
.rl{display:grid;grid-template-columns:minmax(0,230px) 26px minmax(0,250px) 26px minmax(0,1fr);align-items:center;padding:12px 20px}
.rl .srcs{display:flex;flex-direction:column;gap:6px;min-width:0}
.node{display:flex;flex-direction:column;gap:2px;padding:8px 12px;border:1px solid var(--line);border-radius:2px;background:var(--canvas);color:var(--ink);text-align:left;font:400 14px/1.3 Barlow;cursor:pointer;min-width:0}
.node b{font-weight:600}
.node small{font:400 12px/1.3 Barlow;color:var(--muted)}
.node.sensor{box-shadow:inset 3px 0 0 var(--ok)}
.node.button{box-shadow:inset 3px 0 0 var(--c-when)}
.node.event{box-shadow:inset 3px 0 0 var(--muted)}
.node.blk{background:transparent;border-style:dashed;border-color:var(--c-blk)}
.node.blk b{color:var(--c-blk)}
.arr{display:flex;justify-content:center;color:var(--disabled)}
.outs{display:flex;flex-wrap:wrap;gap:6px}
/* recipe picker */
.pick{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr) 16px;align-items:center;gap:6px 20px;width:100%;padding:14px 20px;border:0;background:transparent;color:var(--ink);text-align:left;font:400 14px/1.4 Barlow;cursor:pointer}
.pick:hover{background:var(--raised)}
.pick b{font:600 15px/1.3 Barlow}
.pick .what{color:var(--muted);font-size:13px}
@container page (max-width:760px){
 .nrow{grid-template-columns:12px minmax(0,1fr) 16px;padding:10px 16px}
 .nrow .st{grid-column:2;grid-row:2}
 .nrow .chev{grid-column:3;grid-row:1 / span 2}
 .grp,.quiet-line,.hero,.facts > div,.confirm-row{padding-left:16px;padding-right:16px}
 .arow{grid-template-columns:minmax(0,1fr) auto 16px;padding:10px 16px}
 .arow .st{grid-column:1 / 3;grid-row:2}
 .arow .chev{grid-column:3;grid-row:1 / span 2}
 .rwr{grid-template-columns:66px minmax(0,1fr) auto;padding:12px}
 .rwr .grip{display:none}
 .rwr .say{grid-column:1 / -1;grid-row:2}
 .rwr .ibs{grid-column:3;grid-row:1}
 .rwr.ind{padding-left:24px;background:var(--canvas)}
 .blkset{grid-column:1 / -1}
 .addmenu{grid-template-columns:minmax(0,1fr)}
 .ct{grid-template-columns:52px minmax(0,1fr) auto;gap:4px 10px;padding:10px 16px}
 .ct.head{display:none}
 .ct .dist{display:none}
 .ct .did{grid-column:1 / -1}
 .rl{grid-template-columns:minmax(0,1fr);row-gap:6px;padding:12px 16px}
 .rl .arr{transform:rotate(90deg);height:18px}
 .pick{grid-template-columns:minmax(0,1fr) 16px;padding:14px 16px}
 .pick .what{grid-column:1;grid-row:2}
 .cd,.hc{padding-left:16px;padding-right:16px}
}

/* Roomwise: automation cards */
.rw{--c-occ:#7FB069}.rw.light{--c-occ:#3F7A2A}
.flt{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.flt .spacer{flex:1}
.fbtn{height:30px;padding:0 12px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--muted);font:600 13px/1 Barlow;cursor:pointer;white-space:nowrap}
.fbtn.on{background:var(--wash);border-color:var(--accent);color:var(--accent-ink)}
.fbtn:focus-visible,.card-h .onm:focus-visible,.tilepick:focus-visible,.alog:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.area{display:flex;flex-direction:column;gap:10px}
.area-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}
.area-h b{font:700 18px/1.2 Barlow}
.area-h span{font:400 13px/1.4 Barlow;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}
.card{border:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column;min-width:0}
.card.run{box-shadow:inset 4px 0 0 var(--ok)}
.card.held{box-shadow:inset 4px 0 0 var(--pending)}
.card.isoff{background:transparent;border-style:dashed}
.card-h{display:flex;align-items:center;gap:12px;padding:14px 16px 6px}
.card-h .onm{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px;border:0;background:none;padding:0;color:var(--ink);text-align:left;cursor:pointer}
.card-h .onm b{font:600 16px/1.25 Barlow}
.card-h .onm small{font:400 12px/1.3 Barlow;color:var(--muted)}
.does{padding:2px 16px 12px}
.say.ro{font:400 13px/28px Barlow;gap:4px 6px}
.say.ro .chip{min-height:24px;padding:0 8px;font-size:12px;cursor:default}
.chip.ph{border-style:dashed;background:transparent;color:var(--muted)}
.card-live{display:flex;align-items:center;gap:14px;padding:10px 16px;border-top:1px solid var(--line);background:var(--canvas)}
.card-live .lv{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.card-live .lv b{font:700 17px/1.25 Barlow}
.card-live .lv b.down{color:var(--c-down)}
.card-live .lv small{font:400 12px/1.4 Barlow;color:var(--muted)}
.spark{flex:none;width:120px;height:36px}
.card-q{display:flex;flex-wrap:wrap;gap:8px 18px;padding:10px 16px;border-top:1px solid var(--line)}
.q{display:inline-flex;align-items:center;gap:8px;font:400 12px/1.2 Barlow;color:var(--muted);white-space:nowrap}
.stp.s .inp{width:44px;height:28px;font-size:13px}
.stp.s .sb{width:26px;height:28px;font-size:15px}
.card-f{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:8px 16px;border-top:1px solid var(--line);font:400 12px/1.4 Barlow;color:var(--muted)}
.card-f .grow{flex:1 1 160px;min-width:0}
.bmap{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:4px 16px 12px}
.bm{background:var(--canvas);padding:8px 10px;font:400 12px/1.4 Barlow;color:var(--muted);min-width:0}
.bm b{display:block;font:600 11px/1.3 Barlow;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.bm span{color:var(--ink)}
.more{padding:12px 16px;border:1px dashed var(--line);font:400 13px/1.45 Barlow;color:var(--muted)}
/* recipe tiles */
.tiles2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.tilepick{display:flex;flex-direction:column;gap:6px;padding:14px 16px;border:1px solid var(--line);background:var(--surface);color:var(--ink);text-align:left;cursor:pointer;min-width:0}
.tilepick:hover{background:var(--raised)}
.tilepick > b{font:600 16px/1.25 Barlow}
/* last trip + why (as drawn in A / B / C) */
.pass{display:grid;grid-template-columns:minmax(0,1fr) 130px minmax(0,1fr);align-items:center;gap:12px;padding:14px 20px}
.pend{display:flex;flex-direction:column;gap:2px;padding:10px 12px;border:1px solid var(--line);background:var(--canvas);box-shadow:inset 3px 0 0 var(--c-occ);font:400 13px/1.35 Barlow}
.pend b{font:600 14px/1.3 Barlow}.pend small{color:var(--muted)}
.parrow{display:flex;flex-direction:column;align-items:center;gap:4px;font:700 20px/1 Barlow;color:var(--c-down)}
.parrow small{font:600 12px/1 Barlow;color:var(--ink)}
.alog{width:100%;border:0;background:transparent;color:var(--ink);text-align:left;cursor:pointer;font:400 14px/1.5 Barlow}
.alog:hover{background:var(--raised)}
.alog.sel{background:var(--wash)}
.whyb{background:var(--canvas);border-top:1px solid var(--line)}
.why-s{padding:14px 20px 4px 76px;font:400 15px/1.55 Barlow}
.chain{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;padding:10px 20px 14px 76px}
.cn{display:flex;flex-direction:column;gap:2px;padding:8px 12px;border:1px solid var(--line);border-radius:2px;background:var(--surface);min-width:0;font:400 13px/1.35 Barlow}
.cn b{font:600 14px/1.3 Barlow}.cn small{color:var(--muted)}
.cn.sensor{box-shadow:inset 3px 0 0 var(--c-occ)}
.cn.blk{border-style:dashed;border-color:var(--c-blk);background:transparent}.cn.blk b{color:var(--c-blk)}
.cn.light{background:var(--wash);border-color:transparent}.cn.light b{color:var(--accent-ink)}
.cn.cond{box-shadow:inset 3px 0 0 var(--muted)}
.cn.no{opacity:.6}
.carr{display:flex;align-items:center;color:var(--disabled)}
/* wall switch */
.swgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line)}
.swb{background:var(--surface);padding:14px 16px;display:flex;flex-direction:column;gap:6px;min-width:0}
.swb .pos{font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.swb .clk{display:grid;grid-template-columns:56px minmax(0,1fr);gap:8px;align-items:start}
.swb .clk > span:first-child{font:600 12px/28px Barlow;color:var(--muted)}
@container page (max-width:760px){
 .cards,.tiles2{grid-template-columns:minmax(0,1fr)}
 .card-live{flex-wrap:wrap}
 .spark{width:100%}
 .pass{grid-template-columns:minmax(0,1fr);padding:14px 16px}
 .parrow{flex-direction:row}
 .why-s,.chain{padding-left:16px;padding-right:16px}
 .swgrid{grid-template-columns:minmax(0,1fr)}
}

/* Automations: calm rows that open in place */
.flt.quiet .fbtn{height:26px;padding:0 10px;font-size:12px;font-weight:500;background:transparent;border-color:transparent}
.flt.quiet .fbtn.on{background:var(--raised);border-color:var(--line);color:var(--ink)}
.grp .gst{margin-left:auto;padding-left:16px;letter-spacing:0;text-transform:none;font:400 12px/1.3 Barlow;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.arow2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,210px) auto 16px;align-items:center;gap:4px 16px;padding:10px 20px;min-height:64px}
.arow2.run{box-shadow:inset 3px 0 0 var(--ok)}
.arow2.isopen{background:var(--raised)}
.arow2.isoff .amain{opacity:.62}
.amain{display:flex;flex-direction:column;gap:3px;min-width:0;border:0;background:none;padding:0;color:var(--ink);text-align:left;cursor:pointer}
.amain:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.amain .l1{display:flex;align-items:baseline;gap:10px;min-width:0}
.amain .l1 b{font:600 15px/1.3 Barlow;white-space:nowrap}
.amain .l1 small{font:400 12px/1.3 Barlow;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.amain .l2{font:400 13px/1.4 Barlow;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.amain .l2 .k{color:var(--ink)}
.ast{font:400 13px/1.35 Barlow;color:var(--muted);text-align:right;min-width:0}
.ast.run{color:var(--ok);font-weight:600}
.aexp{background:var(--canvas)}
.aexp > .card-live:first-child{border-top:0}
.aexp .bmap{margin:12px 20px}
.aexp .card-live,.aexp .card-q{padding-left:20px;padding-right:20px}
.aexp-f{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:10px 20px;border-top:1px solid var(--line)}
.aexp-f .grow{flex:1 1 160px}
@container page (max-width:760px){
 .arow2{grid-template-columns:minmax(0,1fr) auto;padding:10px 16px}
 .arow2 .chev{display:none}
 .amain{grid-column:1;grid-row:1}
 .amain .l1{flex-wrap:wrap;gap:2px 8px}
 .amain .l2{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
 .arow2 .tog{grid-column:2;grid-row:1}
 .ast{grid-column:1 / -1;grid-row:2;text-align:left}
 .grp .gst{white-space:normal}
 .aexp .card-live,.aexp .card-q,.aexp-f{padding-left:16px;padding-right:16px}
 .aexp .bmap{margin:12px 16px}
}
/* 0.2: the list row's own expand button, the name opens Now */
.xbtn{flex:none;width:44px;height:44px;display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:2px;background:var(--surface);color:var(--ink);font:600 16px/1 Barlow;cursor:pointer}
.xbtn:hover{background:var(--raised)}
.xbtn[aria-expanded=true]{background:var(--wash);border-color:transparent;color:var(--accent-ink)}
.xbtn:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.arow2.v2{grid-template-columns:minmax(0,1fr) minmax(0,210px) auto 44px}
.amain .l1 b.nmlink{text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
@container page (max-width:640px){
 .arow2.v2{grid-template-columns:minmax(0,1fr) auto 44px}
 .arow2.v2 .ast{display:none}
}
/* 0.2: Import from Home Assistant, My recipes and the Library */
.nb{flex:none;padding:3px 8px;border-radius:999px;background:var(--wash);color:var(--accent-ink);font:600 11px/1 Barlow;letter-spacing:.08em;text-transform:uppercase}
.rcard{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:6px 16px;padding:14px 20px}
.rcard b{font:600 15px/1.3 Barlow}
.rcard .say{grid-column:1 / 2}
.rcard .acts{grid-row:1 / 3;grid-column:2;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.legendline{display:flex;flex-wrap:wrap;gap:8px 20px;padding:12px 16px;font:400 12px/1.4 Barlow;color:var(--muted)}
.code{margin:0;padding:16px 20px;background:var(--canvas);font:400 13px/1.6 'Roboto Mono',monospace;color:var(--ink);overflow-x:auto;white-space:pre}
.code .k{color:var(--c-when)}.code .s{color:var(--accent-ink)}.code .c{color:var(--muted)}.code .n{color:var(--c-fan)}
.code .cl{display:block;min-height:1.6em}
/* 0.2: the recipe screen — Settings, Steps, Words */
.pop{position:absolute;top:calc(100% + 8px);left:0;z-index:20;width:min(440px,calc(100vw - 48px));background:var(--raised);border:1px solid var(--line);border-radius:2px;box-shadow:0 12px 32px rgba(0,0,0,.4);font:400 14px/1.4 Barlow;color:var(--ink);white-space:normal}
.rw.light .pop{box-shadow:0 12px 32px rgba(0,0,0,.14)}
.pop > * + *{border-top:1px solid var(--line)}
.pop .ph{padding:12px 16px;font:600 14px/1.3 Barlow}
.pop .ph small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}
.pop .po{display:flex;align-items:center;gap:10px;width:100%;min-height:40px;padding:8px 16px;border:0;background:none;color:var(--ink);font:500 14px/1.3 Barlow;text-align:left;cursor:pointer}
.pop .po:hover{background:var(--surface)}
.pop .po.on{background:var(--wash);box-shadow:inset 3px 0 0 var(--accent)}
.pop .pf{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;padding:14px 16px}
.pop .pf .wide{grid-column:1 / -1}
.pop .pa{display:flex;flex-direction:column;gap:8px;padding:12px 16px}
.pop .pa .btn{justify-content:center}
.anchor{position:relative;display:inline-flex}
.chip.sel{outline:2px solid var(--accent);outline-offset:1px}
.chk{display:flex;align-items:flex-start;gap:10px;font:600 14px/1.35 Barlow;cursor:pointer}
.chk input{width:18px;height:18px;margin:1px 0 0;accent-color:var(--accent);flex:none}
.chk small{display:block;font:400 12px/1.4 Barlow;color:var(--muted)}
.irow{display:grid;grid-template-columns:24px minmax(0,1.3fr) minmax(0,1fr) minmax(0,.8fr) auto;align-items:center;gap:12px;padding:12px 16px}
.irow.new{box-shadow:inset 3px 0 0 var(--accent);background:linear-gradient(90deg,var(--wash),transparent 60%)}
.irow .nm{font:600 14px/1.3 Barlow;min-width:0}
.irow .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}
.tt{justify-self:start;padding:4px 8px;border:1px solid var(--line);border-radius:2px;font:500 12px/1 'Roboto Mono',monospace;color:var(--muted);white-space:nowrap}
.dv{font:500 13px/1.3 'Roboto Mono',monospace;color:var(--ink)}
.ihead{display:grid;grid-template-columns:24px minmax(0,1.3fr) minmax(0,1fr) minmax(0,.8fr) auto;gap:12px;padding:8px 16px;font:600 11px/1 Barlow;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.ihead span:last-child{width:58px}
.tpl{padding:14px 16px;font:400 14px/1.9 'Roboto Mono',monospace;color:var(--ink);background:var(--canvas);border:1px solid var(--line);margin:16px;white-space:normal;overflow-wrap:anywhere}
.tpl .v{color:var(--accent-ink)}
.tpl .o{color:var(--c-blk)}
@container page (max-width:640px){
 .irow,.ihead{grid-template-columns:20px minmax(0,1fr) auto}
 .irow .tt,.irow .dv,.ihead span:nth-child(3),.ihead span:nth-child(4){display:none}
 .pop .pf{grid-template-columns:minmax(0,1fr)}
}
@container page (max-width:640px){
 .rcard{grid-template-columns:minmax(0,1fr)}
 .rcard .acts{grid-row:auto;grid-column:1;justify-content:flex-start}
}
.imp{display:grid;grid-template-columns:24px minmax(0,1.4fr) minmax(0,1fr) auto;align-items:center;gap:6px 14px;padding:12px 20px}
.imp input{width:18px;height:18px;margin:0;accent-color:var(--accent)}
.imp .nm{font:600 14px/1.3 Barlow}.imp .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}
.imp.dim2 .nm{color:var(--muted)}
.tagr{justify-self:start;padding:4px 8px;border-radius:2px;font:500 12px/1 Barlow;background:var(--ok-wash);color:var(--ok);white-space:nowrap}
.tagr.no{background:var(--raised);color:var(--muted)}.tagr.done{background:var(--wash);color:var(--accent-ink)}
@container page (max-width:640px){
 .imp{grid-template-columns:24px minmax(0,1fr)}
 .imp .tagr,.imp .btn{grid-column:2}
}
.lib{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 16px;padding:14px 20px}
.lib b{font:600 15px/1.3 Barlow}
.lib .say{grid-column:1}
.lib .acts{grid-row:1 / 3;grid-column:2;display:flex;gap:8px;align-items:center}
.upd{flex:none;padding:3px 8px;border-radius:999px;background:var(--ok-wash);color:var(--ok);font:600 11px/1 Barlow;letter-spacing:.06em}
@container page (max-width:640px){
 .lib{grid-template-columns:minmax(0,1fr)}
 .lib .acts{grid-row:auto;grid-column:1}
}
/* 0.2.1: a Library row's two buttons and My recipes' three wrap on a phone; the + New recipe panel */
.lib .acts{flex-wrap:wrap}
.newrec .form{padding:20px 20px 16px}
.newrec .rwadd{padding:0 20px 20px}
/* 0.2: helpers — Made for Home Assistant, the washing machine's cycle */
.kw.mk{background:var(--raised);color:var(--c-fan);box-shadow:inset 3px 0 0 var(--c-fan)}
.ent{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.2fr) minmax(0,1fr) auto;align-items:center;gap:8px 16px;padding:12px 20px}
.ent .nm{font:600 14px/1.3 Barlow;min-width:0}
.ent .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}
.ent .st{font:500 14px/1.3 Barlow;text-align:right}
.ent .st small{display:block;font:400 12px/1.4 Barlow;color:var(--muted)}
.ent.head{padding:8px 20px;font:600 11px/1 Barlow;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.idbox{display:flex;align-items:center;gap:0;border:1px solid var(--line);border-radius:2px;background:var(--canvas);height:36px;min-width:0}
.idbox span{padding:0 0 0 10px;font:400 13px/1 'Roboto Mono',monospace;color:var(--muted);white-space:nowrap}
.idbox input{flex:1;min-width:0;height:34px;border:0;background:transparent;color:var(--ink);font:400 13px/1 'Roboto Mono',monospace;padding:0 10px 0 0}
.pw{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line)}
.pw > div{background:var(--surface);padding:12px 20px;display:flex;flex-direction:column;gap:4px}
.pw .k{font:400 12px/1.3 Barlow;color:var(--muted)}
.pw .v{font:600 18px/1.2 Barlow}
.cyc{display:flex;align-items:center;gap:0;padding:4px 20px 16px}
.cyc span{flex:1;text-align:center;padding:8px 4px;font:600 12px/1 Barlow;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);border:1px solid var(--line);background:var(--canvas)}
.cyc span + span{border-left:0}
.cyc span.on{background:var(--c-fan);border-color:var(--c-fan);color:var(--on-accent)}
.pwc{padding:4px 20px 16px}
.pwc svg{display:block;width:100%;height:90px}
.pwx{display:flex;justify-content:space-between;font:400 12px/1 Barlow;color:var(--muted);padding:6px 0 0}
@container page (max-width:640px){
 .ent{grid-template-columns:minmax(0,1fr) auto}
 .ent .mono,.ent.head span:nth-child(2),.ent.head span:nth-child(3){display:none}
 .pw{grid-template-columns:minmax(0,1fr)}
}
/* 0.2: Settings — the electricity tariff, No longer used */
.zones{display:flex;flex-direction:column}
.zone{display:grid;grid-template-columns:14px minmax(0,1fr) minmax(0,1.6fr) minmax(0,1fr) auto;align-items:center;gap:10px 16px;padding:12px 20px}
.zone + .zone{border-top:1px solid var(--line)}
.zone .sw{width:12px;height:12px}
.zone .zn{font:600 14px/1.3 Barlow}
.zone .zt{font:400 13px/1.4 Barlow;color:var(--muted)}
.zone .zp{font:500 14px/1.3 'Roboto Mono',monospace;text-align:right}
.zbar{position:relative;height:28px;margin:4px 20px 0;border:1px solid var(--line);background:var(--canvas)}
.zbar > div{position:absolute;top:0;bottom:0}
.zax{display:flex;justify-content:space-between;padding:6px 20px 14px;font:400 12px/1 Barlow;color:var(--muted)}
.clean{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) auto;align-items:center;gap:6px 16px;padding:12px 20px}
.clean .nm{font:600 14px/1.3 Barlow}
.clean .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted);margin-top:2px}
@container page (max-width:640px){
 .zone{grid-template-columns:14px minmax(0,1fr) auto}
 .zone .zt,.zone .zp{grid-column:2 / -1;text-align:left}
 .clean{grid-template-columns:minmax(0,1fr) auto}
 .clean .mono{display:none}
}
/* 0.2: the File tab's editor */
.ed{display:grid;grid-template-columns:44px minmax(0,1fr);background:var(--canvas);font:400 13px/1.7 'Roboto Mono',monospace;overflow-x:auto}
.ed .gut{padding:12px 0;text-align:right;color:var(--disabled);border-right:1px solid var(--line);user-select:none}
.ed .gut span{display:block;padding-right:10px}
.ed .gut span.e{color:var(--danger);font-weight:500}
.ed .src{padding:12px 16px;white-space:pre;color:var(--ink);position:relative}
.ed .src span.cl{display:block}
.ed .k{color:var(--c-when)}.ed .s{color:var(--accent-ink)}.ed .n{color:var(--c-fan)}.ed .c{color:var(--muted)}
.ed .bad{text-decoration:underline wavy var(--danger);text-underline-offset:3px}
.ac{position:absolute;left:236px;top:calc(12px + 1.7em * 8);z-index:5;min-width:280px;background:var(--raised);border:1px solid var(--line);box-shadow:0 8px 24px rgba(0,0,0,.35);font:400 13px/1 Barlow}
.ac div{display:flex;justify-content:space-between;gap:16px;padding:8px 12px;color:var(--ink);white-space:nowrap}
.ac div.on{background:var(--wash);box-shadow:inset 3px 0 0 var(--accent)}
.ac small{color:var(--muted);font:400 12px/1 'Roboto Mono',monospace}
.errl{display:flex;gap:10px;align-items:baseline;padding:10px 20px;background:var(--danger-wash);font:400 13px/1.45 Barlow}
.errl b{color:var(--danger);font:600 12px/1 'Roboto Mono',monospace;white-space:nowrap}
`;

const STYLES = `${KIT_STYLES}${CANVAS_STYLES}
