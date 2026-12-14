/**
 * Roomwise — the page.
 *
 * One file, one shadow root, no build step, built from the canvas page "Roomwise"
 * (project/Roomwise.dc.html, the source of truth for layout and wording). The canvas's own
 * stylesheet is copied below verbatim; the shared kits (Settings kit, phone patterns, phone
 * header and its icons) are byte-identical copies of the Underfloor heating page's
 * (tools/check_kits.py). It reads everything over roomwise/*.
 *
 * Where it is: the address's hash — #now, #automations, #new, #activity, #settings, one
 * automation as #a/<id>, #a/<id>/settings, #a/<id>/steps, #a/<id>/trips, and a new one being made
 * as #new/<recipe> (its Settings, not saved yet) or #new/steps — so a phone's back goes back a screen.
 */

const FONT_FACES = `
@font-face { font-family:Barlow; font-style:normal; font-weight:400; font-display:swap;
  src:url('/roomwise/frontend/fonts/barlow-400.woff2') format('woff2'); }
@font-face { font-family:Barlow; font-style:normal; font-weight:500; font-display:swap;
  src:url('/roomwise/frontend/fonts/barlow-500.woff2') format('woff2'); }
@font-face { font-family:Barlow; font-style:normal; font-weight:600; font-display:swap;
  src:url('/roomwise/frontend/fonts/barlow-600.woff2') format('woff2'); }
@font-face { font-family:Barlow; font-style:normal; font-weight:700; font-display:swap;
  src:url('/roomwise/frontend/fonts/barlow-700.woff2') format('woff2'); }
@font-face { font-family:'Roboto Mono'; font-style:normal; font-weight:400 500; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-mono-latin.woff2') format('woff2'); }
/* Barlow has no Cyrillic: names such as "Датчик у коридорі" are drawn in Roboto, as Android draws them on
   the panel, instead of the browser's serif. Last, so a Cyrillic letter looks here first. */
@font-face { font-family:Barlow; font-style:normal; font-weight:400; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-cyrillic.woff2') format('woff2');
  unicode-range:U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
@font-face { font-family:Barlow; font-style:normal; font-weight:500; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-cyrillic.woff2') format('woff2');
  unicode-range:U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
@font-face { font-family:Barlow; font-style:normal; font-weight:600; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-cyrillic.woff2') format('woff2');
  unicode-range:U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
@font-face { font-family:Barlow; font-style:normal; font-weight:700; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-cyrillic.woff2') format('woff2');
  unicode-range:U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
@font-face { font-family:'Roboto Mono'; font-style:normal; font-weight:400 500; font-display:swap;
  src:url('/roomwise/frontend/fonts/roboto-mono-cyrillic.woff2') format('woff2');
  unicode-range:U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }`;

// @font-face inside a shadow root is ignored by Chromium, so the faces go in the document.
const installFonts = () => {
  const id = "roomwise-fonts";
  if (document.getElementById(id)) return;
  const style = document.createElement("style");
  style.id = id;
  style.textContent = FONT_FACES;
  document.head.appendChild(style);
};

// The Settings kit's own look (save bar, steppers, field errors), as the Underfloor heating page has it.
const KIT_STYLES = `
.save-state{font:400 13px/1.2 Barlow,sans-serif;color:var(--muted);white-space:nowrap}
.save-state.dirty{color:var(--accent-ink)}
.save-state.ok{color:var(--ok)}
button.save-state.bad{border:0;background:none;padding:0;color:var(--danger);text-decoration:underline;cursor:pointer;white-space:normal;text-align:right;max-width:280px}
.btn:disabled{opacity:.45;cursor:default}
.stp{display:inline-flex;align-items:stretch;flex:none;border:1px solid var(--line);border-radius:2px;background:var(--canvas)}
.stp input.inp{border:0;border-radius:0;width:68px;min-width:0;text-align:center;padding:0 4px;-moz-appearance:textfield;appearance:textfield}
.stp .inp::-webkit-outer-spin-button,.stp .inp::-webkit-inner-spin-button{-webkit-appearance:none;margin:0}
.stp .sb{width:36px;min-height:36px;border:0;background:var(--raised);color:var(--ink);font:500 18px/1 Barlow,sans-serif;cursor:pointer;touch-action:manipulation;-webkit-user-select:none;user-select:none;padding:0}
.stp .sb:first-child{border-right:1px solid var(--line)}
.stp .sb:last-child{border-left:1px solid var(--line)}
.stp .sb:disabled{color:var(--disabled);cursor:default}
.stp .sb:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.stp.err{border-color:var(--danger)}
.inpu{flex-wrap:wrap}
.ferr{flex-basis:100%;font:400 13px/1.4 Barlow,sans-serif;color:var(--danger)}
@container page (max-width:760px){.save-state{display:none}.save-state.ok,button.save-state.bad{display:inline;max-width:150px}}
`;

// The canvas's stylesheet, verbatim (only the page's own `body` rule and the canvas's phone frame left out).
const CANVAS_STYLES = `
.rw{--canvas:#0E1012;--surface:#171B1F;--raised:#242B33;--wash:#33200F;--ink:#F2F5F7;--muted:#949CA3;--disabled:#4A5158;--line:#2F373E;--accent:#F36D21;--accent-ink:#FF9455;--on-accent:#0E1012;--danger:#D24A3F;--ok:#34C759;--ok-wash:#12301E;--pending:#FF9500;--c-flow:#F36D21;--c-return:#5B9BEF;--c-set:#F2F5F7;--c-flame:#FF9500;--c-base:#3A434C;--c-hw:#B08CF0;--danger-wash:#3A1714;--c-fsup:#E0B84A;--c-fret:#4FB3A0;
--c-plan:#FF9500;--c-off:#5B9BEF;--c-batt:#4FB3A0;
min-height:100vh;background:var(--canvas);color:var(--ink);font:400 14px/1.5 Barlow,system-ui,sans-serif;font-variant-numeric:tabular-nums}
.rw.light{--canvas:#EFF1EE;--surface:#FFFFFF;--raised:#E4E7E2;--wash:#FFE4D4;--ink:#14171A;--muted:#636A65;--disabled:#A8ADA6;--line:#C7CCC6;--accent-ink:#C9560F;--on-accent:#FFFFFF;--danger:#C0392B;--ok:#147A4D;--ok-wash:#DFF7EB;--c-return:#2E6FE0;--c-set:#14171A;--c-flame:#D97A00;--c-base:#C9CEC8;--c-hw:#7A4FD0;--danger-wash:#FBE3E0;--c-fsup:#A8780A;--c-fret:#1F8A75;
--c-plan:#D97A00;--c-off:#2E6FE0;--c-batt:#1F8A75}
.rw *,.rw *::before,.rw *::after{box-sizing:border-box}
.rw{container:page / inline-size}
.rw button,.rw input,.rw select{font-family:Barlow,system-ui,sans-serif;font-variant-numeric:tabular-nums}
.appbar{min-height:calc(56px + env(safe-area-inset-top, 0px));display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:env(safe-area-inset-top, 0px) 32px 0;border-bottom:1px solid var(--line)}
.mark{width:8px;height:8px;background:var(--accent);flex:none}
.appname{font:700 15px/1 Barlow}
.spacer{flex:1}
.id{font:500 12px/1.4 'Roboto Mono',monospace;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tabs{height:44px;display:flex;padding:0 32px;border-bottom:1px solid var(--line);overflow-x:auto}
.tabs button{height:100%;border:0;border-radius:0;background:transparent;color:var(--muted);padding:0 16px;font:600 14px/1 Barlow;cursor:pointer}
.tabs button:hover{color:var(--ink)}
.tabs button.active{color:var(--ink);box-shadow:inset 0 -2px 0 var(--accent)}
.btn{height:36px;padding:0 16px;display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:2px;background:var(--raised);color:var(--ink);font:600 14px/1 Barlow;cursor:pointer;white-space:nowrap}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.btn.quiet{background:transparent;border-color:transparent;color:var(--muted)}
.btn.sm{height:28px;padding:0 12px;font-size:13px}
.btn:focus-visible,.tabs button:focus-visible,.seg button:focus-visible,.rw input:focus-visible,.rw select:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.btn:disabled{opacity:.45;cursor:default}
main{max-width:1180px;margin:0 auto;padding:32px;display:flex;flex-direction:column;gap:32px}
section{min-width:0}
.sl{font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:12px;height:14px;display:flex;align-items:center;gap:10px;white-space:nowrap;overflow:hidden}
.sl .est{letter-spacing:0;text-transform:none;font-weight:400;font-size:12px;overflow:hidden;text-overflow:ellipsis}
.band{border:1px solid var(--line);background:var(--surface)}
.band > * + *{border-top:1px solid var(--line)}
.band > .legend,.band > .chartnote{border-top:0}
.row{min-height:44px;display:flex;align-items:center;gap:12px;padding:8px 20px}
.row.tall{min-height:60px;padding:12px 20px}
.row.tall .grow{display:flex;flex-direction:column;gap:4px}
.row > .val{flex:none;text-align:right}
.row .grow{flex:1;min-width:0}
.row .sub{font:400 13px/1.4 Barlow;color:var(--muted)}
.status{flex:none;padding:5px 10px;border-radius:999px;font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase}
.status.online{background:var(--ok-wash);color:var(--ok)}
.status.waiting{background:var(--wash);color:var(--pending)}
.status.offline{background:var(--raised);color:var(--muted)}
.status.critical{background:var(--danger-wash);color:var(--danger)}
.status.sev{min-width:84px;text-align:center}
.read.warnv{color:var(--pending)}
.rw.light .read.warnv{color:#A85A00}
.grid{display:grid;gap:1px;background:var(--line);border:1px solid var(--line)}
.g4{grid-template-columns:repeat(4,minmax(0,1fr))}
.cell{background:var(--surface);padding:16px 20px;display:flex;flex-direction:column;gap:6px;min-width:0}
.lbl{font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.big{font:700 30px/1.1 Barlow}
.read{font:700 20px/1.2 Barlow}
.unit{font:600 15px/1 Barlow;color:var(--muted);margin-left:2px}
.small{font:400 13px/1.45 Barlow;color:var(--muted)}
.meter{height:6px;background:var(--raised);position:relative;margin-top:4px}
.meter > div{position:absolute;inset:0 auto 0 0;background:var(--c-batt)}
.meter .mk{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--muted)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:2px;overflow:hidden}
.seg button{height:32px;border:0;border-right:1px solid var(--line);background:var(--surface);color:var(--muted);padding:0 14px;font:600 13px/1 Barlow;cursor:pointer}
.seg button:last-child{border-right:0}
.seg button.on{background:var(--accent);color:var(--on-accent)}
.seg.zoom button{min-width:36px;font-size:16px;padding:0 10px}
.seg.zoom button:disabled,.pnav:disabled{color:var(--disabled);cursor:default}
.toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
.dd{position:relative;display:inline-block}
.dd-btn{height:36px;padding:0 32px 0 12px;background:var(--canvas);border:1px solid var(--line);border-radius:2px;font:500 14px/1 Barlow,sans-serif;color:var(--ink);position:relative;white-space:nowrap;cursor:pointer;text-align:left}
.dd-btn::after{content:'▾';position:absolute;right:12px;top:50%;transform:translateY(-50%);color:var(--muted)}
.dd-btn:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.dd-scrim{position:fixed;inset:0;z-index:19}
.dd-menu{position:absolute;top:calc(100% + 4px);left:0;min-width:100%;z-index:20;background:var(--raised);border:1px solid var(--line);border-radius:2px;padding:4px 0;box-shadow:0 8px 24px rgba(0,0,0,.35)}
.rw.light .dd-menu{box-shadow:0 8px 24px rgba(0,0,0,.12)}
.dd-opt{display:flex;align-items:center;gap:12px;width:100%;height:36px;padding:0 16px 0 36px;position:relative;color:var(--ink);white-space:nowrap;cursor:pointer;border:0;background:none;font:400 14px/1 Barlow;text-align:left}
.dd-opt:hover{background:var(--surface)}
.dd-opt.on{background:var(--wash);box-shadow:inset 3px 0 0 var(--accent)}
.dd-opt.on::before{content:'✓';position:absolute;left:14px;color:var(--accent-ink)}
.dd-opt .meta{margin-left:auto;color:var(--muted);font:500 12px/1 'Roboto Mono',monospace}
.check{display:inline-flex;align-items:center;gap:8px;font:400 13px/1 Barlow;color:var(--ink);cursor:pointer}
.check input{width:16px;height:16px;accent-color:#F36D21;margin:0}
.tog{flex:none;display:inline-flex;align-items:center;gap:10px;background:none;border:0;padding:0;cursor:pointer;color:var(--ink);font:600 13px/1 Barlow}
.tog .track{position:relative;width:44px;height:26px;border-radius:13px;background:var(--raised);border:1px solid var(--line);transition:background .15s}
.tog .track::after{content:"";position:absolute;top:2px;left:2px;width:20px;height:20px;border-radius:50%;background:var(--muted);transition:transform .15s,background .15s}
.tog.on .track{background:var(--accent);border-color:var(--accent)}
.tog.on .track::after{transform:translateX(18px);background:var(--on-accent)}
.tog:focus-visible .track{outline:2px solid var(--accent);outline-offset:2px}
.pbar{position:relative;gap:10px}
.pgroup{display:inline-flex;gap:4px;align-items:center}
.pnav{width:36px;padding:0;justify-content:center;font-size:16px}
.pbtn{min-width:0;font-weight:600}
.lg{display:inline-flex;align-items:center;gap:6px;background:none;border:1px solid var(--line);border-radius:2px;padding:4px 8px;color:var(--muted);font:400 12px/1 Barlow;cursor:pointer}
.lg.off{opacity:.55;text-decoration:line-through}
.lg:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.legend{display:flex;flex-wrap:wrap;gap:16px;padding:0 20px 14px;font:400 12px/1 Barlow;color:var(--muted);align-items:center}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{width:14px;height:3px;display:inline-block}
.sw.box{height:10px;width:10px}
.sw.dash{background:none;border-top:2px dashed var(--muted);height:0}
.form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;padding:20px}
.field{display:flex;flex-direction:column;gap:6px;min-width:0}
.field .fl{font:600 12px/1 Barlow;color:var(--muted)}
.field .hint{font:400 12px/1.5 Barlow;color:var(--muted)}
.inp{height:36px;padding:0 10px;border:1px solid var(--line);border-radius:2px;background:var(--canvas);color:var(--ink);font:400 14px/1 Barlow;width:100%}
.save-state{font:400 13px/1.2 Barlow;color:var(--muted);white-space:nowrap}
.save-state.dirty{color:var(--accent-ink)}
.save-state.ok{color:var(--ok)}
.save-state.bad{color:var(--danger);text-decoration:underline;cursor:pointer;white-space:normal;max-width:260px}
.stp{display:inline-flex;align-items:stretch;flex:none;border:1px solid var(--line);border-radius:2px;background:var(--canvas)}
.stp .inp{border:0;border-radius:0;width:64px;text-align:center;padding:0 4px}
.stp .sb{width:34px;height:36px;border:0;background:var(--raised);color:var(--ink);font:500 18px/1 Barlow;cursor:pointer;touch-action:manipulation}
.stp .sb:first-child{border-right:1px solid var(--line)}
.stp .sb:last-child{border-left:1px solid var(--line)}
.inpu{display:flex;align-items:center;gap:8px}
.inpu .inp{width:96px}
.dim{opacity:.5;pointer-events:none}
.confirm{display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:14px 20px;background:var(--wash)}
.confirm .grow{flex:1 1 220px}
.notlinked{display:flex;align-items:center;gap:12px;padding:14px 20px;border:1px dashed var(--line);color:var(--muted);font:400 13px/1.4 Barlow}
.info-wrap{position:relative;display:inline-flex;align-items:center;vertical-align:middle;margin-left:6px;flex:none}
.info{position:relative;width:20px;height:20px;padding:0;border:1px solid var(--line);border-radius:50%;background:transparent;color:var(--muted);font:600 12px/1 Barlow,sans-serif;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;flex:none}
.info::before{content:'';position:absolute;inset:-12px}
.info:hover{color:var(--ink);border-color:var(--muted)}
.info:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.info-pop{position:absolute;top:calc(100% + 8px);left:-8px;z-index:20;width:max-content;max-width:min(300px,calc(100vw - 32px));background:var(--raised);border:1px solid var(--line);border-radius:2px;padding:12px 14px;box-shadow:0 8px 24px rgba(0,0,0,.35);font:400 13px/1.45 Barlow,sans-serif;color:var(--ink);letter-spacing:0;text-transform:none;white-space:normal;text-align:left}
.rw.light .info-pop{box-shadow:0 8px 24px rgba(0,0,0,.12)}
.info-pop b{display:block;font:600 14px/1.3 Barlow,sans-serif;margin-bottom:4px}
.codeline{display:flex;align-items:center}
.code{flex:none;font:500 13px/1 'Roboto Mono',monospace;color:var(--ink)}
.mono{font:400 12px/1.4 'Roboto Mono',monospace;color:var(--muted);overflow-wrap:anywhere}
.optional{font:400 12px/1 Barlow;color:var(--muted);margin-left:6px}
.col-read{flex:none;font:700 17px/1.2 Barlow;white-space:nowrap}
.picker{padding:12px 16px;display:flex;flex-direction:column;gap:8px;background:var(--canvas)}
.pk-results{max-height:220px;overflow:auto;border:1px solid var(--line)}
.pk-results button{display:flex;flex-direction:column;align-items:flex-start;gap:2px;width:100%;padding:8px 12px;border:0;border-top:1px solid var(--line);background:none;color:var(--ink);text-align:left;cursor:pointer;font:400 14px/1.3 Barlow}
.pk-results button:first-child{border-top:0}
.pk-results button.on{background:var(--wash)}
.pk-results small{font:400 11px/1.3 'Roboto Mono',monospace;color:var(--muted)}
.log{align-items:flex-start}
.log .time{flex:none;width:44px;padding-top:2px;font:500 13px/1.4 'Roboto Mono',monospace;color:var(--muted)}
.log .time.day{width:64px}
.log .time.day small{display:block;font:500 10px/1.3 'Roboto Mono',monospace}
.log .src{flex:none;width:120px;text-align:right;padding-top:2px}
.kpinote{margin-top:10px}

/* Backup power: 24 h timelines */
.tl{padding:16px 20px 14px;display:flex;flex-direction:column;gap:14px}
.tl-row{display:grid;grid-template-columns:84px minmax(0,1fr);gap:12px;align-items:center}
.tl-day{font:600 13px/1.2 Barlow}
.tl-day small{display:block;font:400 12px/1.3 Barlow;color:var(--muted)}
.tl-bar{position:relative;height:28px;background:var(--raised)}
.tl-plan{position:absolute;top:0;bottom:0;border:2px solid var(--c-plan);background:repeating-linear-gradient(135deg,transparent 0 5px,rgba(255,149,0,.22) 5px 8px)}
.tl-off{position:absolute;top:7px;bottom:7px;background:var(--c-off)}
.tl-now{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink);z-index:2}
.tl-now span{position:absolute;bottom:calc(100% + 2px);left:50%;transform:translateX(-50%);font:600 10px/1 Barlow;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);white-space:nowrap}
.tl-grid{position:absolute;top:0;bottom:0;width:1px;background:var(--line)}
.tl-ax{position:relative;height:14px;margin-left:96px;font:400 11px/1 Barlow;color:var(--muted)}
.tl-ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.tl-ax span:first-child{transform:none}
.tl-ax span:last-child{transform:translateX(-100%)}
.tl-txt{grid-column:2;font:400 13px/1.45 Barlow;color:var(--muted)}
.tl-txt b{color:var(--ink);font-weight:600}

.tabs .tw{margin-left:8px;font:600 12px/1 Barlow;color:var(--accent-ink)}
.sl.sl-ctl{height:auto;min-height:32px;overflow:visible}
.sl-ctl .seg{margin-left:auto;text-transform:none;letter-spacing:0}
.log .gbtn{margin-top:6px}
.log.each{padding-left:44px;background:var(--canvas)}
.log.each .grow > div:first-child{color:var(--muted)}
.logfoot{display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:10px 20px}
.logfoot .small{flex:1 1 260px}
.logday{padding:10px 20px;background:var(--canvas);font:600 12px/1.4 Barlow;color:var(--muted)}
.qc-st{display:flex;align-items:center;gap:8px;margin-top:4px;font:400 13px/1.4 Barlow;color:var(--ink)}
.qc-dot{width:8px;height:8px;border-radius:50%;background:var(--disabled);flex:none}
.qc-dot.ok{background:var(--ok)}
@container page (max-width:760px){
 .appbar,.tabs{padding-left:16px;padding-right:16px}
 .appbar{flex-wrap:nowrap;gap:8px}
 .appname{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
 .appbar .btn{flex:none}
 main{padding:20px 16px;gap:24px}
 .row,.row.tall{padding-left:16px;padding-right:16px}
 .row{flex-wrap:wrap}
 .row > .grow{flex:1 1 220px}
 .sl{height:auto;min-height:14px;white-space:normal;flex-wrap:wrap;row-gap:4px}
 .sl .est{line-height:1.4}
 .status{white-space:nowrap}
 .row.tall:has(> .status.sev){display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;row-gap:6px;align-items:center}
 .row.tall:has(> .status.sev) > .status.sev{grid-column:1;grid-row:1;justify-self:start;min-width:0}
 .row.tall:has(> .status.sev) > .grow{grid-column:1 / -1;grid-row:2}
 .row.tall:has(> .status.sev) > :not(.status):not(.grow){grid-column:2;grid-row:1;justify-self:end}
 .g4{grid-template-columns:repeat(2,minmax(0,1fr))}
 .form{grid-template-columns:minmax(0,1fr);padding:16px}
 .cell{padding:14px 16px}
 .big{font-size:26px}
 .hide-sm{display:none}
 .save-state{display:none}
 .save-state.bad,.save-state.ok{display:inline;max-width:140px;white-space:normal}
 .log .src{display:none}
 .bc{--gr:62px;padding:14px 12px 10px}
 .bc-rl{font-size:10px}
 .nx{padding:16px}
 .nx .time{font-size:30px}
 .nx-warn{padding:10px 16px}
 .askq{padding:14px 16px}
 .askq .qbtns .btn{flex:1 1 120px;justify-content:center}
 .answered{padding:12px 16px}
 .tl{padding:14px 16px 12px}
 .tl-row{grid-template-columns:minmax(0,1fr)}
 .tl-txt{grid-column:1}
 .tl-ax{margin-left:0}
 .tl-ax span.m{display:none}
 .ob{padding:14px 12px 10px}
 .ob-plot,.ob-days{gap:4px}
 .ob-val{font-size:10px}
 .ol{grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;padding:12px 16px}
 .ol.head{display:none}
 .ol .t{grid-column:1;grid-row:1}
 .ol .status{grid-column:2;grid-row:1;justify-self:end}
 .ol .d{grid-column:1;grid-row:2;color:var(--muted);font-size:13px}
 .ol .len{grid-column:2;grid-row:2;text-align:right}
 .ol .ac{grid-column:1 / -1;font-size:13px;color:var(--muted)}
 .ol .r{grid-column:1 / -1;text-align:left;font-size:13px;color:var(--muted)}
 .found{padding:12px 16px}
 .who,.evrow{padding:14px 16px}
 .lk-row{padding:14px 16px}
 .lk-head > .btn{margin-left:auto}
 .lk-flow{grid-template-columns:minmax(0,1fr);gap:2px}
 .lk-facts span + span::before{display:none}
 .lk-facts{flex-direction:column}
 .sl-ctl .seg{margin-left:0}
 .log.each{padding-left:28px}
 .logfoot,.logday,.dz-warn,.dw-head,.dw-foot{padding-left:16px;padding-right:16px}
 .dw,.dw.idle{grid-template-columns:minmax(0,1fr) auto;row-gap:6px;padding:12px 16px}
 .dw.head,.dw.idle.head{display:none}
 .dw .nm{grid-column:1;grid-row:1}
 .dw .w{grid-column:2;grid-row:1}
 .dw .room{grid-column:1 / -1;font-size:13px}
 .dw .track{grid-column:1 / -1}
 .dw .how{grid-column:1 / -1}
}

/* Roomwise */
.rw{--c-up:#F36D21;--c-down:#5B9BEF;--c-blk:#B08CF0;--c-fan:#4FB3A0;--c-when:#5B9BEF}
.rw.light{--c-down:#2E6FE0;--c-blk:#7A4FD0;--c-fan:#1F8A75;--c-when:#2E6FE0}
.crumb{display:flex;align-items:center;gap:8px;min-width:0}
.crumb button{border:0;background:none;padding:0;color:var(--muted);font:600 15px/1 Barlow;cursor:pointer;white-space:nowrap}
.crumb button:hover{color:var(--ink)}
.crumb .sep{color:var(--disabled)}
.crumb .appname{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.crumb button:focus-visible,.arow:focus-visible,.nrow:focus-visible,.node:focus-visible,.lnk:focus-visible,.ib:focus-visible,.chip:focus-visible,.pick:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.lnk{padding:0;border:0;background:none;color:var(--accent-ink);font:600 13px/1.4 Barlow;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.quiet-line{padding:14px 20px;font:400 14px/1.45 Barlow;color:var(--muted)}
.quiet-line b{color:var(--ink);font-weight:600}
.chev{flex:none;color:var(--muted)}
.dot{flex:none;width:8px;height:8px;border-radius:50%;background:var(--disabled)}
.dot.on{background:var(--ok)}.dot.warn{background:var(--pending)}.dot.down{background:var(--c-down)}
/* Now rows */
.nrow{display:grid;grid-template-columns:12px minmax(0,1fr) minmax(0,1.3fr) 16px;align-items:center;gap:12px;width:100%;min-height:52px;padding:10px 20px;border:0;background:transparent;color:var(--ink);text-align:left;font:400 14px/1.4 Barlow;cursor:pointer}
.nrow:hover{background:var(--raised)}
.nrow .nm{font-weight:600;min-width:0}
.nrow .nm small{display:block;font:400 12px/1.4 Barlow;color:var(--muted)}
.nrow .st{color:var(--ink);min-width:0}
/* automation list */
.grp{min-height:36px;display:flex;align-items:center;padding:0 20px;background:var(--canvas);font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.arow{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1.5fr) auto 16px;align-items:center;gap:8px 16px;padding:10px 20px;min-height:56px;cursor:pointer}
.arow:hover{background:var(--raised)}
.arow .nm{display:flex;flex-direction:column;gap:2px;min-width:0}
.arow .nm b{font:600 15px/1.3 Barlow}
.arow .nm small{font:400 12px/1.3 Barlow;color:var(--muted)}
.arow .st{font:400 13px/1.4 Barlow;color:var(--ink);min-width:0}
.arow .st.off{color:var(--muted)}
.confirm-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:12px 20px;background:var(--wash);box-shadow:inset 3px 0 0 var(--accent);font:400 13px/1.45 Barlow}
.confirm-row .grow{flex:1 1 280px}
/* automation Now */
.hero{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;padding:16px 20px}
.hero b{font:700 28px/1.1 Barlow}
.hero b.down{color:var(--c-down)}.hero b.up{color:var(--c-up)}
.facts > div{min-height:40px;display:flex;align-items:center;gap:12px;padding:8px 20px;font:400 14px/1.35 Barlow}
.facts > div + div{border-top:1px solid var(--line)}
.facts .k{flex:1;min-width:0;color:var(--muted)}
.facts .v{text-align:right}
/* forms */
.chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.chip{display:inline-flex;align-items:center;gap:6px;min-height:30px;padding:0 10px;border:1px solid var(--line);border-radius:2px;background:var(--canvas);color:var(--ink);font:500 13px/1.2 Barlow;cursor:pointer;white-space:nowrap}
.chip.lt{background:var(--wash);border-color:transparent;color:var(--accent-ink)}
.chip.fn{color:var(--c-fan)}
.chip.add{border-style:dashed;background:transparent;color:var(--muted)}
.chip.num{font-family:'Roboto Mono',monospace}
.chip.sn{box-shadow:inset 3px 0 0 var(--ok)}
.from{font:400 12px/1.4 Barlow;color:var(--muted)}
.replaces{font:400 13px/1.45 Barlow;color:var(--muted)}
