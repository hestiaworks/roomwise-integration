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
/* ===== phone patterns (shared by all modules) ===== */
@container page (max-width:760px){
 .sl{height:auto;min-height:14px;white-space:normal;flex-wrap:wrap;row-gap:4px}
 .sl .est{line-height:1.4}
 .status{white-space:nowrap}
 .appbar{flex-wrap:nowrap;gap:8px}
 .appname{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
 .appbar .btn{flex:none}
 .row{flex-wrap:wrap}
 .row > .grow{flex:1 1 220px}
 .row.tall:has(> .status.sev){display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;row-gap:6px;align-items:center}
 .row.tall:has(> .status.sev) > .status.sev{grid-column:1;grid-row:1;justify-self:start;min-width:0}
 .row.tall:has(> .status.sev) > .grow{grid-column:1 / -1;grid-row:2}
 .row.tall:has(> .status.sev) > :not(.status):not(.grow){grid-column:2;grid-row:1;justify-self:end}

 .rrow{grid-template-columns:auto auto minmax(0,1fr);row-gap:6px}
 .rrow .name{grid-column:1 / -1;white-space:normal}
 .rrow .status{min-width:0}
}
:host{display:block;height:100%}
.bp{min-height:100%;overflow-x:clip}
.appbar{min-height:calc(56px + env(safe-area-inset-top, 0px));padding-top:env(safe-area-inset-top, 0px)}
main{padding-bottom:calc(40px + env(safe-area-inset-bottom, 0px))}
/* ===== phone header ("Module header" design, as on NSPanel Companion) =====
   On a desk nothing here shows: ☰ is hidden and the save bar sits in the header as it always has. */
.save-bar{display:flex;align-items:center;gap:12px}
.bar-icon,.bar-action > svg{display:none}
@container page (max-width:760px){
 /* One line: ☰ (or ‹ on a sub-page), the name, its status and at most one icon. The actions used
    to share it, and the name was cut down to its first three letters to make room for them. The
    notch's inset goes on top of the 52px, not instead of any of it. */
 .appbar{min-height:calc(52px + env(safe-area-inset-top, 0px));padding:env(safe-area-inset-top, 0px) 8px 0;gap:4px;flex-wrap:nowrap}
 .bar-icon{display:flex;align-items:center;justify-content:center;flex:none;width:44px;height:44px;padding:0;border:0;border-radius:2px;background:transparent;color:var(--ink);cursor:pointer}
 .bar-icon:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
 .appbar .mark{margin-right:6px}
 .appname{font:700 18px/1.2 Barlow;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
 .appbar .status{padding:4px 8px;margin-left:4px}
 /* The header and the tabs stay at the top together: a bar with nothing under it reads as
    detached. 96px plus the notch, always. */
 .chrome{position:sticky;top:0;z-index:10;background:var(--canvas)}
 /* Save and Revert leave the header for the bottom of the screen, and only while there is
    something to save, something just saved or a problem to show. The page keeps room under its
    last row for the bar while it is there. */
 .save-bar{position:fixed;left:0;right:0;bottom:0;z-index:10;gap:8px;padding:10px 16px calc(10px + env(safe-area-inset-bottom, 0px));background:var(--surface);border-top:1px solid var(--line)}
 .save-bar.idle{display:none}
 .save-bar .save-state,.save-bar .save-state.ok,.save-bar button.save-state.bad{display:block;flex:1;min-width:0;max-width:none;font-size:14px;text-align:left;white-space:normal}
 .save-bar .btn{flex:none;height:44px}
 /* A class, not :has(): WebKit left the padding as it was when the bar came and went. */
 .bp.save-room main{padding-bottom:calc(88px + env(safe-area-inset-bottom, 0px))}
 /* A guide or setup: ‹ in the place of ☰, and "UNDERFLOOR HEATING" over the page's name. */
 .appbar > .back{display:none}
 .appbar .crumb{flex-direction:column;align-items:flex-start;gap:2px;min-width:0}
 .appbar .crumb a{font:600 11px/1 Barlow;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
 .appbar .crumb .sep{display:none}
 .appbar .crumb .appname{display:block;font:700 18px/1.15 Barlow;max-width:100%}
 /* Set up becomes an icon with its name kept for a screen reader. */
 .bar-action{width:44px;height:44px;padding:0;justify-content:center;flex:none;border:0;background:transparent;color:var(--muted)}
 .bar-action > svg{display:block}
 .bar-label{display:none}
}
/* Roomwise's own, beyond the canvas */
.notice{margin:16px 32px 0;padding:12px 20px;border:1px solid var(--danger);background:var(--danger-wash);font:400 13px/1.5 Barlow}
.stp.s .sb{min-height:28px}
.stp.s input.inp{width:44px}
.tog:disabled{opacity:.45;cursor:default}
.cd-x span{white-space:nowrap}
.cd-x span:last-child{transform:translateX(-100%)}
.picker .seg{flex-wrap:wrap;max-width:100%}
.show-sm{display:none}
textarea.tpl{display:block;width:calc(100% - 32px);min-height:96px;resize:vertical;font:400 14px/1.9 'Roboto Mono',monospace}
.irow .grip[draggable]{cursor:grab}
.irow-ed{padding:4px 16px 16px;background:var(--canvas)}
.say .pop{position:absolute}
.upd{border:0;cursor:pointer}
/* the File tab's editor: the text typed in a see-through textarea over its coloured copy */
.ed .edw{position:relative;display:inline-block;min-width:100%;vertical-align:top}
.ed .edw textarea{position:absolute;inset:0;width:100%;height:100%;margin:0;padding:0;border:0;outline:0;resize:none;overflow:hidden;background:transparent;color:transparent;caret-color:var(--ink);font:inherit;white-space:pre;tab-size:2}
.ed .edw textarea::selection{background:var(--wash);color:transparent}
.ed.ha{display:block;overflow:visible}
.ed.ha .src{padding:0;white-space:normal}
.ac div{cursor:pointer}
/* a pair of numbers under one label: each box has its own small label over it */
.pr{display:flex;flex-direction:column;gap:6px;min-width:0}
.prl{font:400 12px/1 Barlow,sans-serif;color:var(--muted)}
.prc{display:flex;align-items:center;gap:8px}
/* the Words tab's outcome lines: the tags one line each, in one column as wide as the widest */
.band.wl{display:grid;grid-template-columns:max-content minmax(0,1fr) auto}
.band.wl > *{grid-column:1 / -1}
.band.wl > .irow{grid-template-columns:max-content minmax(0,1fr) auto;grid-template-columns:subgrid}
.irow.wl .kw{white-space:nowrap;padding:0 10px}
.irow.wl .nm{font-weight:400}
@container page (max-width:760px){.notice{margin:12px 16px 0}
 .show-sm{display:flex}
 /* the canvas's three-column forms (time of day, brightness) are one column on a phone, as every form is */
 .form[style*="repeat(3"],.form[style*="repeat(2"]{grid-template-columns:minmax(0,1fr)!important}}
`;

/** The phone header's icons: stroke glyphs that take the text colour (the same as NSPanel Companion's). */
const BAR_ICONS = {
  menu: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  back: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
  setup: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
};

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---- Settings kit, shared by the Boiler and Underfloor heating pages -------------------------
const LOST = "Lost the connection to Home Assistant, reconnecting…";
// Home Assistant rejects in several shapes: {code, message}, {error: {code, message}}, a number.
const errText = (err) => {
  if (err == null) return "Something went wrong.";
  if (typeof err === "string") return err;
  const msg = err.message || err.error?.message || "";
  if (err === 3 || err.code === 3 || err.error?.code === 3 || /connection lost/i.test(msg)) return LOST;
  return msg || (typeof err.code === "string" ? err.code : "") || "Home Assistant refused the request.";
};
const errCode = (err) => (typeof err?.code === "string" ? err.code : typeof err?.error?.code === "string" ? err.error.code : "");
// Unsaved changes = leaves of the draft that differ from what is saved; changing one back makes it 0.
const countDiff = (a, b) => {
  if (a === b) return 0;
  const oa = a !== null && typeof a === "object", ob = b !== null && typeof b === "object";
  if (!oa || !ob) return (a ?? null) === (b ?? null) || (a != null && b != null && Number(a) === Number(b) && !isNaN(Number(a))) ? 0 : 1;
  if (Array.isArray(a) || Array.isArray(b)) return JSON.stringify(a) === JSON.stringify(b) ? 0 : 1;
  let n = 0;
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) n += countDiff(a[k], b[k]);
  return n;
};
const TABS = { now: "Now", history: "History", settings: "Settings" };
const tabFromHash = () => TABS[(location.hash || "").slice(1).toLowerCase()] || null;
// − / + around a number input. step, min and max are in the units shown.
const stepperHtml = (inputHtml, { min = null, max = null, value = null, err = "" } = {}) => {
  const v = value === "" || value == null ? null : Number(value);
  return `<span class="stp${err ? " err" : ""}"><button type="button" class="sb" data-sb="-1" aria-label="Less"${v != null && min != null && v <= min ? " disabled" : ""}>−</button>${inputHtml}<button type="button" class="sb" data-sb="1" aria-label="More"${v != null && max != null && v >= max ? " disabled" : ""}>+</button></span>`;
};
const ferrHtml = (err) => (err ? `<span class="ferr" role="alert">${esc(err)}</span>` : "");
const f1 = (v) => (v == null ? "—" : Number(v).toFixed(1));
const hhmm = (t) => {
  const d = new Date(t * 1000);
  return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
};
const ago = (t) => {
  if (t == null) return "never";
  const s = Math.max(0, Math.round(Date.now() / 1000 - t));
  return s < 90 ? s + " s ago" : Math.round(s / 60) + " min ago";
};
const SEV = { critical: ["status sev critical", "Critical"], warning: ["status sev waiting", "Warning"], info: ["status sev offline", "Info"] };
// Calendar days as local ISO strings ("2026-11-28"); noon avoids DST edges.
const isoOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const dOf = (iso) => new Date(iso + "T12:00");
const addDays = (iso, n) => { const d = dOf(iso); d.setDate(d.getDate() + n); return isoOf(d); };
const addMonths = (iso, n) => { const d = dOf(iso); d.setDate(1); d.setMonth(d.getMonth() + n); return isoOf(d); };
const monthEnd = (iso) => { const d = dOf(iso); d.setMonth(d.getMonth() + 1, 0); return isoOf(d); };
const daysIn = (a, b) => Math.round((dOf(b) - dOf(a)) / 86400000) + 1;
const MON = (iso) => dOf(iso).toLocaleDateString([], { month: "short" });
const dayMon = (iso) => `${dOf(iso).getDate()} ${MON(iso)}`;
const monthName = (iso, withYear) => dOf(iso).toLocaleDateString([], withYear ? { month: "long", year: "numeric" } : { month: "long" });
const fmtRange = (a, b) => {
  if (a === b) return dayMon(a);
  const thisYear = String(new Date().getFullYear());
  if (a.endsWith("-01") && b === monthEnd(a)) return monthName(a, !a.startsWith(thisYear));
  if (a.slice(0, 7) === b.slice(0, 7)) return `${dOf(a).getDate()} – ${dayMon(b)}`;
  return `${dayMon(a)} – ${dayMon(b)}`;
};
const minIso = (a, b) => (a < b ? a : b);
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "Thu 12 Nov" */
const dayLabel = (d) => `${DAYS[d.getDay()]} ${d.getDate()} ${MONTHS[d.getMonth()]}`;
/** "Thu 27 Nov 2025": with the year when it is not this one, for the moment compared with. */
const dayLabelY = (d) => `${dayLabel(d)}${d.getFullYear() !== new Date().getFullYear() ? ` ${d.getFullYear()}` : ""}`;
/** Epoch seconds of a wall-clock moment in a time zone (Home Assistant's), not the browser's. */
const zoneFull = {};
const zonedEpoch = (y, mo, d, h, tz) => {
  const want = Date.UTC(y, mo - 1, d, h);
  try {
    const f = (zoneFull[tz || ""] ||= new Intl.DateTimeFormat("en-US", { timeZone: tz || undefined, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }));
    let t = want;
    // The zone's offset at that moment, found by asking what its clock says; twice covers a DST edge.
    for (let i = 0; i < 3; i++) {
      const p = Object.fromEntries(f.formatToParts(new Date(t)).map((x) => [x.type, x.value]));
      const wall = Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day), Number(p.hour) % 24, Number(p.minute), Number(p.second));
      if (!Number.isFinite(wall)) throw new Error("unreadable");
      if (wall === want) break;
      t += want - wall;
    }
    return t / 1000;
  } catch (_e) {
    return new Date(y, mo - 1, d, h).getTime() / 1000;
  }
};
/** Today (or another moment) as YYYY-MM-DD in a time zone. */
const isoDayIn = (d, tz) => {
  try { return new Intl.DateTimeFormat("en-CA", { timeZone: tz || undefined, year: "numeric", month: "2-digit", day: "2-digit" }).format(d); } catch (_e) { return isoOf(d); }
};
/** A YYYY-MM-DD day at an hour in a time zone, in seconds. */
const dayAt = (iso, hour, tz) => { const [y, m, d] = String(iso).split("-").map(Number); return zonedEpoch(y, m, d, hour, tz); };
const maxIso = (a, b) => (a > b ? a : b);

// Make `target`'s children look like `source`'s, touching only what differs.
// Nodes are matched by position; a focused input keeps what is being typed.
function morphChildren(target, source) {
  const a = Array.from(target.childNodes);
  const b = Array.from(source.childNodes);
  for (let i = 0; i < b.length; i++) {
    if (!a[i]) { target.appendChild(b[i].cloneNode(true)); continue; }
    morphNode(a[i], b[i]);
  }
  for (let i = a.length - 1; i >= b.length; i--) target.removeChild(a[i]);
}

function morphNode(old, fresh) {
  if (old.nodeType !== fresh.nodeType || old.nodeName !== fresh.nodeName) {
    old.replaceWith(fresh.cloneNode(true));
    return;
  }
  if (old.nodeType === Node.TEXT_NODE || old.nodeType === Node.COMMENT_NODE) {
    if (old.nodeValue !== fresh.nodeValue) old.nodeValue = fresh.nodeValue;
    return;
  }
  if (old.nodeType !== Node.ELEMENT_NODE) return;
  if (old.tagName === "HA-CODE-EDITOR") return;   // its own editor lives inside; the page sets its value
  const focused = old === old.getRootNode().activeElement && (old.tagName === "INPUT" || old.tagName === "SELECT");
  for (const { name } of Array.from(old.attributes)) if (!fresh.hasAttribute(name)) old.removeAttribute(name);
  for (const { name, value } of Array.from(fresh.attributes)) {
    if (focused && name === "value") continue;
    if (old.getAttribute(name) !== value) old.setAttribute(name, value);
  }
  if (old.tagName === "INPUT" && !focused) {
    if (old.type === "checkbox") old.checked = fresh.hasAttribute("checked");
    else if (fresh.hasAttribute("value") && old.value !== fresh.getAttribute("value")) old.value = fresh.getAttribute("value");
  }
  if (old.tagName === "STYLE") {
    if (old.textContent !== fresh.textContent) old.textContent = fresh.textContent;
    return;
  }
  morphChildren(old, fresh);
}

// ---- Roomwise: where the page is ------------------------------------------------------------------
const UNLOADED = "Roomwise isn’t running, reconnecting…";
const TOP_HASH = { Now: "#now", Automations: "#automations", New: "#new", Activity: "#activity", Settings: "#settings",
  Import: "#import", Recipes: "#recipes", Blocks: "#blocks" };
// Screens under Automations: its tab stays lit, and the header leads back to it.
const UNDER_AUTOMATIONS = { New: "New automation", Import: "Import from Home Assistant", Recipes: "Recipes", Blocks: "Blocks" };
const PARTS = { now: "Now", settings: "Settings", steps: "Steps", yaml: "YAML", trips: "Trips" };
const RTABS = { settings: "Settings", steps: "Steps", words: "Words", file: "File" };
// a block's own tabs: the second one is Steps or States, as its file is built
const BTABS = { settings: "Settings", steps: "Steps", states: "States", file: "File" };

/** "#a/bath_fan/steps" → { top: "Automations", aid: "bath_fan", part: "Steps" }; "#new/fan" → a new
 * Fan's Settings, not saved yet; anything unknown is Now. */
const routeOf = (hash) => {
  const h = String(hash || "").replace(/^#/, "");
  const m = h.match(/^a\/([^/]+)(?:\/(now|settings|steps|yaml|trips))?$/);
  if (m) return { top: "Automations", aid: decodeURIComponent(m[1]), part: PARTS[m[2] || "now"], recipe: null };
  const rr = h.match(/^r\/([^/]+)(?:\/(settings|steps|words|file))?$/);
  if (rr) return { top: "Recipe", aid: null, part: null, recipe: null, rid: decodeURIComponent(rr[1]), tab: RTABS[rr[2] || "settings"] };
  const bb = h.match(/^b\/([^/]+)(?:\/(settings|steps|states|file))?$/);
  if (bb) return { top: "Block", aid: null, part: null, recipe: null, rid: decodeURIComponent(bb[1]), tab: BTABS[bb[2] || "settings"] };
  const st = h.match(/^settings\/(tariff|made|roomwise)$/);
  if (st) return { top: "Settings", aid: null, part: null, recipe: null, anchor: st[1] };
  const n = h.match(/^new\/([a-z0-9_]+)$/);
  if (n) return { top: "New", aid: null, part: null, recipe: n[1] };
  const top = Object.keys(TOP_HASH).find((k) => TOP_HASH[k] === `#${h.toLowerCase()}`);
  return { top: top || "Now", aid: null, part: null, recipe: null };
};

const hashOf = (r) => (r.rid != null ? `#${r.block ? "b" : "r"}/${encodeURIComponent(r.rid)}/${String(r.tab || "Settings").toLowerCase()}` : r.aid != null
  ? `#a/${encodeURIComponent(r.aid)}${r.part && r.part !== "Now" ? `/${r.part.toLowerCase()}` : ""}`
  : r.recipe ? "#new/" + r.recipe : r.top === "Settings" && r.anchor ? `#settings/${r.anchor}` : TOP_HASH[r.top] || "#now");

const clone = (v) => (v == null ? v : JSON.parse(JSON.stringify(v)));
/** A value in a draft by its path, "form/lights" or "lights/light.kitchen_led/steps" ("/": ids have dots). */
const getAt = (o, path) => String(path).split("/").reduce((a, k) => (a == null ? undefined : a[k]), o);
const setAt = (o, path, v) => {
  const ks = String(path).split("/");
  let a = o;
  for (const k of ks.slice(0, -1)) { if (a[k] == null || typeof a[k] !== "object") a[k] = {}; a = a[k]; }
  a[ks[ks.length - 1]] = v;
};
/** 2.6, 30, 0.5: a number as the page writes it. */
const g = (v) => (v == null || v === "" || !Number.isFinite(Number(v)) ? "" : String(Math.round(Number(v) * 100) / 100));
/** The sentence language: words and chips, as view.py sends them ({text, cls}). */
const partsHtml = (parts) => (parts || []).map((p) => `<span class="${esc(p.cls)}">${esc(p.text)}</span>`).join("");
// New automation: the tiles in the canvas's order (Tariff sync, not drawn, last before Your own steps).
const RECIPE_ORDER = ["motion_light", "staircase", "fan", "gentle_curtains", "wall_switch", "appliance", "recovery", "watchdog", "ha_start", "tariff"];
const OWN_TILE = [{ text: "When", cls: "w" }, { text: "…", cls: "chip ph" }, { text: "if", cls: "w" }, { text: "…", cls: "chip ph" },
  { text: "then", cls: "w" }, { text: "…", cls: "chip ph" }, { text: "— with any block", cls: "w" }];

// Steps: "+ Add a step" offers these (the canvas's eight); "BLOCK · more" opens the rest.
const ADD_MENU = [
  ["WHEN · something happens", "a sensor, a button, a light or fan, a time, Home Assistant starting", "when"],
  ["IF · only while", "a period, a sensor clear or busy, a light on, a value above or below", "if"],
  ["THEN · do", "lights, fans, switches, open or close curtains gently, a notification, any Home Assistant action", "then"],
  ["BLOCK · Direction", "two sensors: which saw someone first, and how soon", "direction"],
  ["BLOCK · Humidity baseline", "remembers humidity before a rise; done when it’s back near it", "humidity_baseline"],
  ["BLOCK · Clear the air", "a countdown that starts when a light goes off, or something else happens", "clear_air"],
  ["BLOCK · Presence light", "by period, off when nobody is seen, the turned-off-by-hand rule", "presence_light"],
  ["BLOCK · more", "stuck sensor, button clicks, double-click steps, appliance finished, recovery", "more"],
];
const ADD_MORE = [
  ["BLOCK · Stuck sensor", "a sensor unavailable or silent for a while: tell someone", "watchdog"],
  ["THEN · Dim one step", "a light’s next double-click step, up and back down", "step"],
  ["BLOCK · Appliance finished", "a washer or dryer started and finished: tell someone", "appliance_cycle"],
  ["BLOCK · Recovery", "power-cycle a device that looks stuck", "power_cycle"],
  ["BLOCK · Countdown", "done a while after something happens", "countdown"],
  ["BLOCK · Button clicks", "a wall switch’s clicks: the Wall switch recipe sets them", "wall_switch"],
];
// A WHEN, IF or THEN row's kind, picked by clicking its keyword: [id, words].
const WHEN_KINDS = [["state", "Something turns on or off"], ["time", "A time of day"], ["ha_start", "Home Assistant starts"]];
const IF_KINDS = [["period", "A time of day"], ["state", "Something is on or off"], ["numeric", "A value is above or below"]];
const THEN_KINDS = [["light_on", "Lights on"], ["light_off", "Lights off"], ["turn_on", "Turn on"], ["turn_off", "Turn off"],
  ["toggle", "Toggle"], ["notify", "Tell someone"], ["gentle_open", "Open curtains gently"], ["gentle_close", "Close curtains gently"]];
const ON_OFF = [["on", "on"], ["off", "off"]];
// A new row of each kind, as "+ Add a step" puts it in (the dashed chips are filled in next).
const NEW_ROWS = {
  when: { kind: "when", triggers: [{ kind: "state", to: "on" }] },
  if: { kind: "if", condition: { kind: "period", periods: ["evening", "night"] } },
  then: { kind: "then", action: { kind: "light_on", targets: [] } },
  step: { kind: "then", action: { kind: "step", targets: [] } },
  direction: { kind: "block", block: "direction", settings: { window_s: 30 }, branches: { up: [], down: [], one_end: [] } },
  humidity_baseline: { kind: "block", block: "humidity_baseline", settings: { by: 8, within_s: 600, margin: 5, max_s: 3600 }, branches: { on: [], done: [] } },
  clear_air: { kind: "block", block: "clear_air", settings: { after_s: 900, max_s: 3600, on_light_back: "cancel" }, branches: { done: [], at_most: [] } },
  presence_light: { kind: "block", block: "presence_light", settings: { sensors: [], lights: {} } },
  watchdog: { kind: "block", block: "watchdog", settings: { entities: [], for_min: 120, notify_targets: [] }, branches: { silent: [] } },
  appliance_cycle: { kind: "block", block: "appliance_cycle", settings: { targets: [] }, branches: { started: [], finished: [] } },
  power_cycle: { kind: "block", block: "power_cycle", settings: { max_attempts: 3 } },
  countdown: { kind: "block", block: "countdown", settings: { after_s: 600 }, branches: { done: [] } },
};
const PERIOD_NAMES = ["day", "evening", "night"];

// The recipes the canvas does not draw share one field renderer: their sections and words. Kinds:
// entity / entities (with the picker's role), bool, text, choice, action, and numbers (unit, scale:
// what one shown unit is in the stored one).
const NOTIFY = { key: "notify_targets", kind: "entities", label: "Tell", role: "notify", add: "+ phone" };
const GENERIC_FORMS = {
  appliance: [
    { title: "Appliance", items: [
      { key: "cycle_sensor", kind: "entity", label: "Its cycle sensor", role: "sensor" },
      { key: "appliance_name", kind: "text", label: "Its name in the message" },
      { key: "emoji", kind: "text", label: "Emoji" },
      { key: "currency", kind: "text", label: "Currency" }] },
    { title: "Tell", items: [NOTIFY,
      { key: "notify_start", kind: "bool", label: "When it starts" },
      { key: "notify_finish", kind: "bool", label: "When it finishes", sub: "How long it ran, energy and cost." }] },
  ],
  recovery: [
    { title: "Device", items: [
      { key: "device_name", kind: "text", label: "Its name in the message" },
      { key: "plug_switch", kind: "entity", label: "Its plug", role: "plug" },
      { key: "power_sensor", kind: "entity", label: "Power", role: "power" },
      { key: "voltage_sensor", kind: "entity", label: "Voltage", role: "voltage", optional: true }] },
    { title: "Stuck", est: "— the plug is on, the power this low and the voltage normal", items: [
      { key: "protection_power", kind: "number", label: "Power at most", unit: "W", hint: "0 W: never counts as stuck." },
      { key: "confirm_min", kind: "number", label: "For", unit: "min" },
      { key: "min_voltage", kind: "number", label: "Voltage from", unit: "V" },
      { key: "max_voltage", kind: "number", label: "Voltage up to", unit: "V" }] },
    { title: "Power-cycle", items: [
      { key: "auto_recovery", kind: "bool", label: "Power-cycle it by itself", sub: "Off: it is only written down." },
      { key: "off_s", kind: "number", label: "Off for", unit: "s" },
      { key: "settle_min", kind: "number", label: "Then check after", unit: "min" },
      { key: "max_attempts", kind: "number", label: "At most", unit: "times", min: 1 },
      { key: "reset_after_h", kind: "number", label: "Count again after normal for", unit: "h", min: 1 }] },
    { title: "Tell", items: [NOTIFY, { key: "notify_recovered", kind: "bool", label: "When it’s back" }] },
  ],
  watchdog: [
    { title: "Sensors", items: [
      { key: "entities", kind: "entities", label: "Sensors", role: "sensor", cls: "sn", add: "+ sensor" },
      { key: "when", kind: "choice", label: "Counts when it is", options: [{ v: "unavailable", label: "Unavailable" }, { v: "silent", label: "Silent: no reading at all" }] },
      { key: "for_min", kind: "number", label: "For", unit: "min", min: 1, step: 5 }] },
    { title: "Tell", items: [NOTIFY,
      { key: "title", kind: "text", label: "Title" },
      { key: "message", kind: "text", label: "Message", hint: "{name} and {since} are filled in." },
      { key: "phone_message", kind: "text", label: "On a phone" }] },
  ],
  ha_start: [
    { title: "After Home Assistant starts", items: [
      { key: "wait_min", kind: "number", label: "Wait", unit: "min" },
      { key: "action", kind: "action", label: "Then" }] },
  ],
  tariff: [
    { title: "Tariff", items: [
      { key: "source", kind: "entity", label: "Tariff from", role: "sensor" },
      { key: "selects", kind: "entities", label: "Selects to set", role: "select", add: "+ select" },
      { key: "on_option", kind: "text", label: "While it’s on" },
      { key: "off_option", kind: "text", label: "While it’s off" },
      { key: "at_start", kind: "bool", label: "Set them when Home Assistant starts" }] },
  ],
};

// The recipe screen: a kind's unit ("" for a plain number); the kinds that are not numbers; the house
// settings a number's default can follow ("house.<key>" in the file).
const KIND_UNITS = { seconds: "s", minutes: "min", hours: "h", metres: "m", percent: "%", watts: "W", number: "", price: "" };
const OTHER_KINDS = ["motion sensor", "sensor", "sensors", "light", "lights", "fan", "switch", "plug", "entity", "entities",
  "notify targets", "on/off", "text", "choice", "lights by time of day", "covers", "trigger", "action"];
const HOUSE_DEFAULTS = [["brightness.day", "Automation brightness by day"], ["brightness.evening", "Automation brightness in the evening"],
  ["brightness.night", "Automation brightness at night"], ["on_after_s", "Turn on after seen for"], ["off_after_s", "Turn off when nobody for"],
  ["pause_s", "Empty for, after off by hand"], ["silent_min", "A sensor silent for"]];
/** What a recipe's tabs draw, from recipe/get or recipe/dump. */
/** The block file's text with one more setting, outcome, remembered key or state written in (what the "+ Add …"
 * buttons do); `line` is where it is, for the File tab's cursor. A part written in a way this can't extend is left
 * as it is, and the cursor goes to it. */
const textInsert = (text, what) => {
  const lines = String(text || "").replace(/\n+$/, "").split("\n");
  const top = (key) => lines.findIndex((l) => l.startsWith(`${key}:`));
  const endOf = (i) => {
    let j = i + 1;
    while (j < lines.length && (lines[j].trim() === "" || /^\s/.test(lines[j]))) j += 1;
    while (j > i + 1 && lines[j - 1].trim() === "") j -= 1;
    return j;
  };
  const put = (at, add) => { lines.splice(at, 0, ...add); return { text: lines.join("\n") + "\n", line: at + 1 }; };
  // a name not in the file yet: a second "+ Add a setting" is new_setting_2, not a line YAML would swallow
  const fresh = (base) => {
    const src = lines.join("\n");
    let name = base, n = 2;
    while (new RegExp(`\\b${name}\\b`).test(src)) name = `${base}_${n++}`;
    return name;
  };
  const flow = (i, open, close, item) => {
    const m = lines[i].match(new RegExp(`^(\\w+:\\s*\\${open})(.*)(\\${close})(\\s*#.*)?$`));
    if (!m) return null;
    lines[i] = `${m[1]}${m[2].trim() ? `${m[2].trim()}, ` : ""}${item}${m[3]}${m[4] || ""}`;
    return { text: lines.join("\n") + "\n", line: i + 1 };
  };
  if (what === "input") {
    const i = top("inputs");
    const name = fresh("new_setting");
    if (i < 0) return put(lines.length, ["inputs:", `  ${name}: {type: text, label: New setting}`]);
    return /^inputs:\s*$/.test(lines[i]) ? put(endOf(i), [`  ${name}: {type: text, label: New setting}`]) : { text, line: i + 1 };
  }
  if (what === "output") {
    const i = top("outputs");
    const name = fresh("new_outcome");
    if (i < 0) return put(lines.length, [`outputs: [${name}]`]);
    return flow(i, "[", "]", name) || { text, line: i + 1 };
  }
  if (what === "remember") {
    const i = top("remember");
    const name = fresh("new_key");
    if (i < 0) return put(lines.length, [`remember: {${name}: null}`]);
    if (/^remember:\s*$/.test(lines[i])) return put(endOf(i), [`  ${name}: null`]);
    return flow(i, "{", "}", `${name}: null`) || { text, line: i + 1 };
  }
  const i = top("states");
  if (i < 0) return put(lines.length, ["states:", "  new_state:", "    on: []"]);
  return put(endOf(i), ["  new_state:", "    on: []"]);
};
/** A lights-by-time-of-day value with one light's cell changed (`mode`: "off" "—", "on", "same" (the house's level),
 * "own" at `pct`). The value given is left as it is. */
const setCell = (value, light, period, mode, pct = null) => {
  const v = clone(value || {});
  const p = v[period] || {};
  const regular = (p.regular || []).filter((e) => e !== light);
  const dimmable = [...(p.dimmable || [])];
  const levels = { ...(p.levels || {}) };
  delete levels[light];
  if (mode === "on") regular.push(light);
  if (mode === "same" || mode === "own") { if (!dimmable.includes(light)) dimmable.push(light); }
  else dimmable.splice(0, dimmable.length, ...dimmable.filter((e) => e !== light));
  if (mode === "own") levels[light] = pct;
  v[period] = { regular, dimmable, ...(Object.keys(levels).length ? { levels } : {}) };
  return v;
};
/** The value without a light, in every time of day. */
const removeLight = (value, light) => {
  let v = clone(value || {});
  for (const period of Object.keys(v)) v = setCell(v, light, period, "off");
  return v;
};
const RecipeTabs = (res) => ({ steps: res.steps || [], labels: res.labels || {}, preview: res.preview || [], preview_of: res.preview_of || null });
/** One line of YAML for the File tab: keys, quoted text, numbers and comments in the canvas's colours. */
const yamlLine = (line) => {
  let q = "", cut = -1;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === q && line[i - 1] !== "\\") q = ""; continue; }
    if (c === '"' || c === "'") q = c;
    else if (c === "#" && (i === 0 || /\s/.test(line[i - 1]))) { cut = i; break; }
  }
  const code = cut < 0 ? line : line.slice(0, cut), note = cut < 0 ? "" : line.slice(cut);
  const tok = /("(?:[^"\\]|\\.)*"|'[^']*'|[A-Za-z_][\w]*:(?=\s|$)|(?<![\w.$])-?\d+(?:\.\d+)?(?=[\s,}\]]|$))/g;
  let out = "", last = 0, m;
  while ((m = tok.exec(code))) {
    out += esc(code.slice(last, m.index));
    const t = m[0];
    out += `<span class="${t.startsWith('"') || t.startsWith("'") ? "s" : t.endsWith(":") ? "k" : "n"}">${esc(t)}</span>`;
    last = m.index + t.length;
  }
  return out + esc(code.slice(last)) + (note ? `<span class="c">${esc(note)}</span>` : "");
};

// 0.1's own forms: the inputs each draws itself. Any other input of the recipe (one added since,
// or a hand-made one) is drawn under them, in its section, by its kind.
// Settings › Electricity tariff › Made for Home Assistant: what each of its three entities is.
const TARIFF_ENTITY_WORDS = { zone: "the current zone’s name", price: "for the Energy dashboard · takes over your sensor, history kept",
  night: "kept while there are exactly two zones, for anything still using it" };
/** "A", "A and B", "A, B and C". */
const andList = (xs) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const BESPOKE_KEYS = {
  staircase: ["bottom", "top", "bottom_distance", "max_m", "window_s", "lights", "off_after_s",
    "one_end_s", "down_lights", "down_for_s", "keep_on_while"],
  fan: ["fan", "humidity", "light", "by_hand", "auto_rise_by", "auto_within_s", "auto_level", "margin", "after_s", "max_s",
    "handover_by", "handover_within_s", "start_event", "on_light_back"],
  gentle_curtains: ["covers", "open_min", "open_curve", "close_min", "close_curve", "every_s", "min_step", "tilt_gentle", "scale"],
  wall_switch: ["devices", "buttons", "steps", "start_low", "lights"],
  motion_light: ["sensors", "lights", "distance_sensors", "max_distance_m", "ranges", "pause_lights", "on_after_s", "off_after_s", "brightness"],
};
// A setting's kind → the picker's role (an entity), or the chips' role, class and add button (a list).
const LENGTH_UNITS = ["mm", "cm", "m", "km", "in", "ft", "yd", "mi"];
const ENTITY_KINDS = { "motion sensor": "presence", sensor: "sensor", light: "light", fan: "fan", switch: "plug", plug: "plug", entity: "sensor" };
const LIST_KINDS = { lights: ["light", "lt", "+ light"], sensors: ["sensor", "sn", "+ sensor"], entities: ["sensor", "", "+ add"],
  "notify targets": ["notify", "", "+ who"], meters: ["select", "", "+ meter"] };
const roleOf = (i) => {
  if (i.kind === "entities") return /select/.test(i.key) ? "select" : "sensor";
  const r = ENTITY_KINDS[i.kind] || (LIST_KINDS[i.kind] || [])[0];
  if (r !== "sensor") return r;
  return /power/.test(i.key) ? "power" : /voltage/.test(i.key) ? "voltage" : /distance/.test(i.key) ? "distance" : /humid/.test(i.key) ? "humidity" : "sensor";
};
// Inputs a form leaves to the page's own flows: the appliance's cycle sensor and "detects its own
// cycle" are set by switching it on (Roomwise takes the Appliance Cycle entry's sensor over).
const HIDDEN_INPUTS = { appliance: (f) => ["own_cycle", ...(f.own_cycle !== false ? ["cycle_sensor"] : [])] };
// A chip's unit → the kind of the setting "Make it a setting" makes of it.
const UNIT_KINDS = { m: "metres", s: "seconds", min: "minutes", h: "hours", "%": "percent", W: "watts" };
const human = (key) => { const t = String(key).replace(/_/g, " "); return t.charAt(0).toUpperCase() + t.slice(1); };
const lowerFirst = (t) => (t ? t.charAt(0).toLowerCase() + t.slice(1) : t);
const PERIOD_WORDS = { day: "Day", evening: "Evening", night: "Night" };
/** The small label over each box of a pair (`pair:`): the period its key names (evening_pct →
 *  "Evening"), else the paired input's own label, else the halves of "Running above · for", else
 *  each key in words. */
const pairLabels = (a, b) => {
  const period = (x) => String(x.key).split("_").map((w) => PERIOD_WORDS[w]).find(Boolean);
  if (period(a) && period(b)) return [period(a), period(b)];
  if (b.label) return [a.label || human(a.key), b.label];
  const halves = String(a.label || "").split(" · ");
  if (halves.length === 2 && halves.every((h) => h.trim())) return halves.map((h) => human(h.trim()));
  return [human(a.key), human(b.key)];
};
/** An activity row's time: "19:20", or "Yesterday 19:20" as the day over the time, in a column
 *  wide enough for it on every row of that log (a cycle's last line is often yesterday's). */
const logTime = (t, all) => {
  const days = (all || []).some((e) => / /.test(String(e.t || "")));
  const [day, time] = / /.test(String(t || "")) ? [String(t).replace(/ [^ ]+$/, ""), String(t).replace(/^.* /, "")] : ["", String(t || "")];
  return days ? `<span class="time day">${day ? `<small>${esc(day)}</small>` : ""}${esc(time)}</span>` : `<span class="time">${esc(time)}</span>`;
};

/** A new setting's key from its label: "Top sensor counts within" → top_sensor_counts_within, never one taken. */
const keyFrom = (label, inputs) => {
  const base = String(label || "setting").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 32).replace(/_+$/, "") || "setting";
  const taken = new Set((inputs || []).map((i) => i.key));
  let k = /^[a-z]/.test(base) ? base : `s_${base}`;
  const first = k;
  for (let n = 2; taken.has(k); n++) k = `${first}_${n}`;
  return k;
};

// The File tab's editor: a check this long after the last key; Home Assistant's code editor when it
// is there (the card helpers bring it; waited for at most 2 s), else a textarea over the coloured text.
const CHECK_AFTER_MS = 300;
const editorKind = async () => {
  if (customElements.get("ha-code-editor")) return "ha";
  if (!window.loadCardHelpers) return "plain";
  try { await window.loadCardHelpers?.(); } catch (_e) { return "plain"; }
  await Promise.race([customElements.whenDefined("ha-code-editor"), new Promise((r) => setTimeout(r, 2000))]);
  return customElements.get("ha-code-editor") ? "ha" : "plain";
};
// The tariff's time pickers: Home Assistant's `ha-time-input` is loaded lazily (a row of an input_datetime
// brings it in), so it is asked for the way the code editor is, through the card helpers, and waited for
// at most 2 s. Not there: the browser's own time input. Asked once per page life.
let timeInputLoad = null;
const timeInputReady = () => timeInputLoad || (timeInputLoad = (async () => {
  if (customElements.get("ha-time-input")) return true;
  try {
    const helpers = await window.loadCardHelpers?.();
    helpers?.createRowElement?.({ entity: "input_datetime.roomwise_time_probe" });
  } catch (_e) { return false; }
  await Promise.race([customElements.whenDefined("ha-time-input"), new Promise((r) => setTimeout(r, 2000))]);
  return !!customElements.get("ha-time-input");
})());
// Where completion is offered: after `type:`, `$`, `section:`, `block:`, and at a step's start.
const COMPLETES = /\btype:\s*[^,{}]*$|\$\w*$|\bsection:\s*\w*$|\bblock:\s*\w*$|^\s*-\s*\{?\s*\w*$/;
/** A problem's words with its suggestion bold, as drawn: "Did you mean <b>minutes</b>?". */
const problemWords = (p) => {
  const text = esc(p.text);
  if (!p.suggestion) return text;
  const b = `Did you mean <b style="font-family:Barlow">${esc(p.suggestion)}</b>?`;
  const plain = `Did you mean ${esc(p.suggestion)}?`;
  return text.includes(plain) ? text.replace(plain, b) : `${text} ${b}`;
};
/** A line's HTML with the word a problem quotes (“minuets”) underlined, outside the tags. */
const markBad = (html, word) => {
  if (!word) return html;
  const re = new RegExp(`(^|[^\\w])(${esc(word).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})(?!\\w)`);
  const parts = html.split(/(<[^>]+>)/);
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].startsWith("<") || !re.test(parts[i])) continue;
    parts[i] = parts[i].replace(re, '$1<span class="bad">$2</span>');
    return parts.join("");
  }
  return html;
};

const ARROW = '<span class="arr" aria-hidden="true"><svg width="20" height="12" viewBox="0 0 20 12"><path d="M1 6h15M12 2l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5"></path></svg></span>';

class RoomwisePage extends HTMLElement {
  constructor() {
    super();
    this._root = this.attachShadow({ mode: "open" });
    // area / run / view: the Automations filters; open: the row opened in place; ask: a switch
    // waiting for "turn the old one off" ({ id, mode: "on" | "off" }); qv: a quick stepper's value
    // sent and not yet back.
    // parea: New automation's area (an area id, null for House, undefined until picked)
    this._s = { route: routeOf(location.hash), area: "All", run: false, view: "List", open: null, ask: null, busy: null, qv: {}, parea: undefined };
    this._data = null;
    this._details = {};
    // Activity: which entries (all: Everything), what came back, the line opened for why, how many days show
    this._act = { all: false, data: null, sel: null, shown: 2 };
    // What the screens load once: the recipe tiles, a picker's candidates by role, house/get.
    this._recipes = null;
    this._book = null;
    // Import: which list, what came back, the ticked ones, the rows whose preview is open
    this._imp = { show: "new", data: null, sel: new Set(), open: new Set(), busy: false };
    // Recipes: the update panel open (its recipe id and what recipe/get said), "+ New recipe"'s form
    this._rec = { upd: null, update: null, add: null, rm: null };
    // Blocks: the same, for My blocks and the Library
    this._blk = { upd: null, update: null, add: null, rm: null };
    this._blocks = null;
    // The recipe on show (#r/<id>/<tab>): what recipe/get said, the model its tabs edit, the text it dumps to
    this._rc = null;
    this._cand = {};
    this._house = null;
    // The draft being edited ("a:<id>", "new:<recipe>" or "house"), an open picker or dropdown.
    this._editFor = null;
    this._pick = null;
    this._dd = null;
    // Click handlers made while drawing: data-act="fn" data-v="<index>".
    this._fns = [];
    this._settings = null;
    this._draft = null;
    this._error = null;
    this._fieldErr = null;
    this._root.addEventListener("click", (e) => {
      const sb = e.target.closest(".sb[data-sb]");
      if (sb) { if (e.detail === 0) this._stepBy(sb, Number(sb.dataset.sb)); return; }
      const ec = this._edc();
      if (ec?.ed?.ac && e.target.closest?.("[data-redit]")) { ec.ed.ac = null; this._render(); }
      this._click(e);
    });
    this._root.addEventListener("pointerdown", (e) => { if (e.target.closest(".sb[data-sb]")) this._holdStart(e); });
    for (const ev of ["pointerup", "pointercancel", "pointerleave"]) this._root.addEventListener(ev, () => this._holdStop());
    // a role=button (a curtain chip, a step chip, a click row) works from the keyboard too
    this._root.addEventListener("keydown", (e) => {
      if ((e.key === "Enter" || e.key === " ") && e.target?.matches?.('[role="button"][data-act]')) { e.preventDefault(); e.target.click(); }
    });
    // the File tab's editor: its suggestions take ↑ ↓ Enter Escape before the editor does
    this._root.addEventListener("keydown", (e) => this._edKey(e), true);
    this._root.addEventListener("value-changed", (e) => {
      if (e.target?.matches?.("ha-time-input[data-zt]")) this._zoneTime(e.target.dataset.zt, e.detail?.value ?? e.target.value ?? "");
      if (e.target?.matches?.("ha-code-editor[data-redit]")) this._edInput(e.detail?.value ?? e.target.value ?? "");
    });
    this._root.addEventListener("input", (e) => this._input(e));
    this._root.addEventListener("change", (e) => this._input(e));
    // Steps: a row dragged by its grip ⋮⋮ (a desk; on a phone ↑ ↓ move it)
    this._root.addEventListener("dragstart", (e) => {
      const grip = e.target.closest?.(".grip[draggable]");
      if (!grip) return;
      this._dragKey = grip.closest(".rwr, .irow").dataset.step;
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", this._dragKey);
    });
    this._root.addEventListener("dragover", (e) => { if (this._dragKey && e.target.closest?.(".rwr[data-step], .irow[data-step]")) e.preventDefault(); });
    this._root.addEventListener("drop", (e) => {
      const row = e.target.closest?.(".rwr[data-step], .irow[data-step]");
      if (!row || !this._dragKey) return;
      e.preventDefault();
      if (row.classList.contains("irow")) this._dropInput(this._dragKey, row.dataset.step);
      else if (this._s.route.top === "Recipe") this._rcOp({ op: "place", row_id: this._dragKey, before: row.dataset.step });
      else this._dropStep(this._dragKey, row.dataset.step);
      this._dragKey = null;
    });
    this._root.addEventListener("dragend", () => { this._dragKey = null; });
    this._onNav = () => this._follow();
  }

  set hass(value) {
    const first = !this._hass;
    this._hass = value;
    if (first && this.isConnected) this._connect();
  }

  get hass() {
    return this._hass;
  }

  set narrow(_v) {}
  set route(_v) {}
  set panel(_v) {}

  connectedCallback() {
    installFonts();
    window.addEventListener("hashchange", this._onNav);
    window.addEventListener("popstate", this._onNav);
    this._s.route = routeOf(location.hash);
    if (this._hass) this._connect();
    this._render();
  }

  disconnectedCallback() {
    window.removeEventListener("hashchange", this._onNav);
    window.removeEventListener("popstate", this._onNav);
    this._holdStop();
    clearTimeout(this._retry);
    clearTimeout(this._detailSoon);
    this._detailSoon = null;
    clearTimeout(this._actSoon);
    this._actSoon = null;
    this._moreSeen?.disconnect();
    this._moreAt = null;
    this._stopListen?.();
    if (this._unsub) this._unsub.then((u) => u()).catch(() => {});
    this._unsub = null;
    if (this._onReady) this._hass?.connection?.removeEventListener?.("ready", this._onReady);
    this._onReady = null;
  }

  _connect() {
    if (this._unsub) return;
    // Home Assistant back after a restart or a lost connection: subscribe again, read the screen again.
    if (!this._onReady) {
      this._onReady = () => this._reconnect();
      this._hass.connection.addEventListener?.("ready", this._onReady);
    }
    this._unsub = this._hass.connection.subscribeMessage((data) => {
      // Roomwise is unloading: its last word. Ask again in a while, as when it wasn't loaded.
      if (data && data.closed) { this._reconnect(UNLOADED, 5000); return; }
      this._data = data;
      this._settle();
      if (this._error === LOST || this._error === UNLOADED) this._error = null;
      this._refreshDetail();
      this._refreshActivity();
      if (!this._editing()) this._render();
    }, { type: "roomwise/subscribe" });
    this._unsub.catch((err) => {
      // Not loaded (yet, or reloading): ask again in a while.
      this._unsub = null;
      this._error = errCode(err) === "not_loaded" ? UNLOADED : errText(err);
      this._render();
      this._retry = setTimeout(() => this._connect(), 5000);
    });
    this._loadRoute();
  }

  /** The subscription is over (Roomwise unloaded, or Home Assistant reconnected): drop it, forget
   * what was read, and subscribe again (after `wait` ms; at once when the connection is back). */
  _reconnect(error = null, wait = 0) {
    const old = this._unsub;
    this._unsub = null;
    if (old) old.then((u) => u()).catch(() => {});
    this._stopListen?.();
    this._details = {};
    this._house = null;
    if (error) this._error = error;
    clearTimeout(this._retry);
    this._render();
    if (!this.isConnected) return;
    if (wait) this._retry = setTimeout(() => this._connect(), wait); else this._connect();
  }

  /** What the screen just opened needs that the subscription doesn't carry. */
  _loadRoute() {
    const r = this._s.route;
    if (!this._hass) return;
    if (r.aid != null) { this._loadDetail(); if (r.part === "YAML") this._loadYaml(); if (r.part === "Steps") this._candidates("presence"); if (r.part === "Settings") { this._loadAreas(); if (!this._house) this._loadHouse(); } }
    if (r.top === "New") { this._loadRecipes(); this._loadAreas(); }
    if (r.top === "Import") { this._loadRecipes(); this._loadImport(); }
    if (r.top === "Recipes") this._loadRecipes(true);
    if (r.top === "Recipe" && (this._rc?.rid !== r.rid || this._rc.kind === "block")) this._loadRecipe(r.rid);
    if (r.top === "Blocks") this._loadBlocks(true);
    if (r.top === "Recipe" && r.tab === "Steps") this._loadBlocks();
    if (r.top === "Block" && (this._rc?.rid !== r.rid || this._rc.kind !== "block")) this._loadBlock(r.rid);
    if (r.top === "Settings" && r.aid == null) { this._loadHouse(); this._loadHouseMore(); }
    if (r.top === "Activity" && r.aid == null) { this._act.shown = 2; this._loadActivity(); }
  }

  /** The last 14 days of activity (what Roomwise keeps); the page shows them a few days at a time. */
  async _loadActivity() {
    const all = this._act.all;
    const res = await this._ws({ type: "roomwise/activity", everything: all });
    if (res && this._act.all === all) { this._act.data = { days: res.days || [], foot: res.foot || "" }; this._render(); }
  }

  /** My recipes, the Library and the New automation tiles (read once; `again`: read them again). */
  async _loadRecipes(again = false) {
    if (this._recipes && !again) return;
    const res = await this._ws({ type: "roomwise/recipes" });
    if (res) { this._recipes = res.tiles || []; this._book = { mine: res.mine || [], library: res.library || [] }; this._render(); }
  }

  /** Import from Home Assistant: the list ("new": not in Roomwise yet, "all"). */
  async _loadImport() {
    const show = this._imp.show;
    this._imp.data = null;
    this._render();
    const res = await this._ws({ type: "roomwise/import/list", show });
    if (res && this._imp.show === show) { this._imp.data = res; this._render(); }
  }

  async _loadAreas() {
    if (this._cand.light) return;
    const res = await this._ws({ type: "roomwise/candidates", role: "light" });
    if (res) { this._cand.light = res; this._render(); }
  }

  async _loadHouse() {
    const res = await this._ws({ type: "roomwise/house/get" });
    if (res) { this._house = res; this._render(); }
  }

  /** The candidates a picker offers, by role (loaded once). */
  async _candidates(role) {
    if (this._cand[role]) return this._cand[role];
    const res = await this._ws({ type: "roomwise/candidates", role });
    if (res) { this._cand[role] = res; this._render(); }
    return res;
  }

  /** New data pushed: an automation's own screen follows it (a second later, at most once a second). */
  _refreshDetail() {
    const r = this._s.route;
    if (r.aid == null || r.part === "Settings" || r.part === "Steps" || this._detailSoon) return;
    this._detailSoon = setTimeout(() => { this._detailSoon = null; this._loadDetail(); }, 1000);
  }

  /** New data pushed while Activity shows: read it again (a few seconds later, at most that often). */
  _refreshActivity() {
    const r = this._s.route;
    if (r.top !== "Activity" || r.aid != null || this._actSoon) return;
    this._actSoon = setTimeout(() => { this._actSoon = null; this._loadActivity(); }, 5000);
  }

  async _loadDetail() {
    const id = this._s.route.aid;
    if (id == null || !this._hass) return;
    try {
      this._details[id] = await this._hass.callWS({ type: "roomwise/automation/get", automation_id: id });
    } catch (err) {
      this._error = errCode(err) === "not_found" ? "This automation is gone." : errText(err);
    }
    this._render();
  }

  _editing() {
    const a = this._root.activeElement;
    return a && (a.tagName === "INPUT" || a.tagName === "SELECT") && !a.readOnly;
  }

  _set(patch) {
    Object.assign(this._s, patch);
    this._render();
  }

  // ---- where the page is: the hash, so the phone's back goes back a screen ----------------------

  _go(hash) {
    if (location.hash !== hash) {
      try { history.pushState(history.state, "", location.pathname + location.search + hash); } catch (_e) { location.hash = hash; return; }
    }
    this._follow();
  }

  _follow() {
    const r = routeOf(location.hash);
    const was = this._s.route;
    if (r.top === was.top && r.aid === was.aid && r.part === was.part && r.recipe === was.recipe && r.rid === was.rid && r.tab === was.tab) {
      // Settings › a section: the same screen, scrolled to it
      if (r.anchor !== was.anchor) { was.anchor = r.anchor; this._scrolledTo = null; this._render(); }
      return;
    }
    // a recipe left with nothing unsaved is read again when next opened: it may change meanwhile
    // (Take it, Make it a setting, an edit in another editor), and a Save from a stale copy would undo that
    if ((was.top === "Recipe" || was.top === "Block") && (r.top !== was.top || r.rid !== was.rid) && !this._rcDirty()) this._rc = null;
    if (this._ay && (r.aid !== was.aid || r.part !== "YAML")) this._ay = null;
    if (r.top !== "New") this._folNew = null;
    this._fol = null;
    this._s.route = r;
    this._s.ask = null;
    this._saveAsk = null;
    this._error = null;
    this._pick = null;
    this._dd = null;
    this._confirmDel = false;
    // Settings and Steps are drafted from a fresh read only: a cached detail may predate a quick
    // change, another tab's save, or Steps saved here, and a draft made from it would save over them.
    if (r.aid != null && (r.part === "Settings" || r.part === "Steps")) delete this._details[r.aid];
    this._loadRoute();
    this._render();
    this.scrollTop = 0;
    this._root.querySelector("main")?.scrollIntoView?.({ block: "start" });
  }

  async _ws(msg) {
    try {
      this._error = null;
      return await this._hass.callWS(msg);
    } catch (err) {
      this._error = errText(err);
      this._render();
      return null;
    }
  }

  _input(e) {
    const el = e.target;
    if (el?.dataset?.eng) { if (e.type === "change") this._engineNum(el.dataset.eng, el.value); return; }
    if (el?.dataset?.zt && this._zed && el.tagName === "INPUT") { if (e.type === "change") this._zoneTime(el.dataset.zt, el.value); return; }
    if (el?.dataset?.zed && this._zed) {
      this._zed[el.dataset.zed] = el.value;
      if (e.type === "change") { this._render(); if (el.dataset.zed === "name") this._zoneOverlaps(); }
      return;
    }
    if (el?.dataset?.hname !== undefined) { if (e.type === "change") this._renameName(el.dataset.hname, el.value); return; }
    if (el?.dataset?.hid !== undefined) { if (e.type === "change") this._renameId(el.dataset.hid, el.value.trim()); return; }
    if (el?.dataset?.mk && this._mk) { this._mk[el.dataset.mk] = el.value; return; }
    if (el?.dataset?.mkset !== undefined && this._mk) { if (e.type === "change") { this._mk.setting = el.checked; this._render(); } return; }
    if (el?.dataset?.redit !== undefined && el.tagName === "TEXTAREA") { if (e.type === "input") this._edInput(el.value); return; }
    if (el?.dataset?.pickq !== undefined) { if (this._pick) { this._pick.q = el.value; this._render(); } return; }
    if (el?.dataset?.rname !== undefined) { if (this._rec.add) this._rec.add.name = el.value; return; }
    if (el?.dataset?.bname !== undefined) { if (this._blk.add) this._blk.add.name = el.value; return; }
    if (el?.dataset?.rin || el?.dataset?.rtpl || el?.dataset?.rsec || el?.dataset?.rfix !== undefined) { this._recipeInput(e); return; }
    if (!this._draft || !el?.dataset?.field) return;
    const path = el.dataset.field;
    let v;
    if (el.dataset.text !== undefined || el.type === "time") {
      v = el.value;
    } else {
      const raw = el.value.trim().replace(",", ".");
      if (raw === "") { v = el.dataset.nullable ? null : undefined; } else {
        v = Number(raw) * Number(el.dataset.scale || 1);
        if (!Number.isFinite(v)) v = undefined;
        else v = el.dataset.int ? Math.round(v) : Math.round(v * 1000) / 1000;
      }
      if (v === undefined) { this._refreshSaveBar(); return; }
    }
    // a value that follows the house becomes its own as a whole (a map, a start) on the first change
    if (el.dataset.seed && getAt(this._draft, el.dataset.seed) == null) setAt(this._draft, el.dataset.seed, JSON.parse(el.dataset.seedv));
    setAt(this._draft, path, v);
    if (this._fieldErr && this._fieldErr.field === path) this._fieldErr = null;
    if (this._stepsDraft()) this._previewSteps();
    // While typing only the save bar follows; a stepper or leaving the field redraws what depends on it.
    if (e.type === "change") this._render(); else this._refreshSaveBar();
  }

  /** A click handler made while drawing, as attributes for its button. */
  _on(f) {
    this._fns.push(f);
    return `data-act="fn" data-v="${this._fns.length - 1}"`;
  }

  // ---- events ---------------------------------------------------------------------------------

  _click(e) {
    const el = e.target.closest("[data-act]");
    if (!el || el.disabled) return;
    const act = el.dataset.act;
    const v = el.dataset.v;
    if (act === "ha-menu") { this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })); return; }
    if (act === "fn") { const f = this._fns[Number(v)]; if (f) f(el); return; }
    if (act === "save") { this._save(); return; }
    if (act === "revert") { this._revert(); return; }
    if (act === "go") this._go(v);
    else if (act === "goto-err") this._gotoErr();
    else if (act === "area") this._set({ area: v, open: null, ask: null });
    else if (act === "run") this._set({ run: !this._s.run, open: null, ask: null });
    else if (act === "view") this._set({ view: v, ask: null });
    else if (act === "expand") this._set({ open: this._s.open === v ? null : v });
    else if (act === "tog") this._toggle(v);
    else if (act === "ask-no") this._set({ ask: null });
    else if (act === "ask-yes") { const a = this._s.ask; if (a) this._switch(a.id, a.mode === "on", true); }
    else if (act === "ask-keep") { const a = this._s.ask; if (a) this._switch(a.id, false, false); }
    else if (act === "q") { const [id, field, dir] = v.split("|"); this._quickStep(id, field, Number(dir)); }
  }

  // ---- settings kit: save bar, steppers, field errors, tab in the address ----------------------

  _dirty() {
    return this._draft && this._settings ? countDiff(this._draft, this._settings) : 0;
  }

  _saveBar() {
    const n = this._dirty();
    const fe = this._fieldErr;
    const saved = this._savedAt && Date.now() - this._savedAt < 3000 && !n;
    const state = fe ? `<button type="button" class="save-state bad" id="save-state" data-act="goto-err">1 problem — ${esc(fe.msg)}</button>`
      : `<span class="save-state${n ? " dirty" : saved ? " ok" : ""}" id="save-state">${n ? `${n} unsaved change${n === 1 ? "" : "s"}` : saved ? "✓ Saved" : "No unsaved changes"}</span>`;
    const off = n ? "" : " disabled";
    // On a phone the bar sits at the bottom of the screen and is there only when it has something
    // to say: a change, a fresh ✓ or a problem. On a desk it stays in the header as it always was.
    const idle = !n && !saved && !fe;
    // The page keeps room under its last row while the bar is up; _render reads this for .bp.
    this._saveRoom = !idle;
    return `<div class="save-bar${idle ? " idle" : ""}">${state}<button class="btn quiet" id="revert-btn" data-act="revert"${off}>Revert</button><button class="btn primary" id="save-btn" data-act="save"${off}>Save</button></div>`;
  }

  _refreshSaveBar() {
    // While typing: patch the count and the buttons only, so the focused field is left alone.
    const st = this._root.getElementById("save-state");
    if (!st || this._fieldErr) return;
    const n = this._dirty();
    st.textContent = n ? `${n} unsaved change${n === 1 ? "" : "s"}` : "No unsaved changes";
    st.className = "save-state" + (n ? " dirty" : "");
    for (const id of ["revert-btn", "save-btn"]) { const b = this._root.getElementById(id); if (b) b.disabled = !n; }
    // Typing a change brings the phone's bottom bar up, and typing it back out puts the bar away:
    // this path never re-renders, so the bar would otherwise stay as the last render left it.
    st.closest(".save-bar")?.classList.toggle("idle", !n);
    st.closest(".bp")?.classList.toggle("save-room", !!n);
  }

  _fieldErrFor(field) {
    return this._fieldErr && this._fieldErr.field === field ? this._fieldErr.msg : "";
  }

  _gotoErr() {
    const fe = this._fieldErr;
    if (!fe) return;
    const el = this._root.querySelector(`[data-field="${CSS.escape(fe.field)}"]`);
    (el?.closest(".field, .row, td, div") || this._root.querySelector(".notice.error"))?.scrollIntoView({ block: "center", behavior: "smooth" });
    if (el) setTimeout(() => el.focus({ preventScroll: true }), 300);
  }

  _checkLimits() {
    // The page knows each field's limits; refuse before asking the server, at the field.
    for (const el of this._root.querySelectorAll("input[data-field]")) {
      const raw = el.value.trim();
      if (raw === "" && el.dataset.nullable) continue;
      const v = Number(raw), min = el.getAttribute("min"), max = el.getAttribute("max");
      const label = el.getAttribute("aria-label") || "This value";
      if (raw === "" || !Number.isFinite(v)) {
        if (el.getAttribute("inputmode") === "decimal" || el.type === "number") return { field: el.dataset.field, msg: `${label}: enter a number` };
        continue;
      }
      if ((min !== null && v < Number(min)) || (max !== null && v > Number(max))) {
        return { field: el.dataset.field, msg: `${label}: ${min !== null && max !== null ? `${min}–${max}` : min !== null ? `at least ${min}` : `at most ${max}`}` };
      }
    }
    return null;
  }

  _refused(err) {
    const code = errCode(err);
    if (code.startsWith("invalid:")) {
      this._fieldErr = { field: code.slice(8), msg: errText(err) };
      this._error = null;
      this._openFieldFor?.(this._fieldErr.field);
    } else {
      this._error = errText(err);
    }
    this._render();
    requestAnimationFrame(() => this._gotoErr());
  }

  _stepBy(btn, dir) {
    const input = btn.parentElement.querySelector("input");
    if (!input || input.disabled) return;
    const step = Number(input.getAttribute("step")) || 1;
    const min = input.getAttribute("min"), max = input.getAttribute("max");
    const cur = input.value.trim() === "" ? (min !== null ? Number(min) : 0) : Number(input.value);
    if (!Number.isFinite(cur)) return;
    const dec = (String(step).split(".")[1] || "").length;
    let v = Math.round((cur + dir * step) / step) * step;
    if (min !== null) v = Math.max(v, Number(min));
    if (max !== null) v = Math.min(v, Number(max));
    input.value = v.toFixed(dec);
    this._input({ target: input, type: "change" });
  }

  _holdStart(e) {
    const btn = e.target.closest(".sb");
    if (!btn || btn.disabled) return;
    e.preventDefault();
    const dir = Number(btn.dataset.sb);
    this._holdStop();
    this._stepBy(btn, dir);
    this._hold = setTimeout(() => { this._hold = setInterval(() => {
      const again = this._root.contains(btn) ? btn : null;
      if (!again || again.disabled) return this._holdStop();
      this._stepBy(again, dir);
    }, 90); }, 450);
  }

  _holdStop() {
    if (this._hold) { clearTimeout(this._hold); clearInterval(this._hold); this._hold = null; }
  }

  // ---- shared pieces --------------------------------------------------------------------------

  _cards() {
    return (this._data?.areas || []).flatMap((g) => g.cards);
  }

  _card(id) {
    return this._cards().find((c) => c.id === id) || null;
  }

  // ---- render ---------------------------------------------------------------------------------

  _render() {
    this._fns = [];
    this._ensureDraft();
    // The header is drawn first: its save bar says whether the page needs room for it at the bottom.
    this._saveRoom = false;
    const chrome = `<div class="chrome">${this._appbar()}${this._tabs()}</div>`;
    const body = this._data ? this._body() : this._error ? "" : `<main><div class="quiet-line">Connecting to Roomwise…</div></main>`;
    const html = `<style>${STYLES}</style><div class="rw bp${this._saveRoom ? " save-room" : ""}">${chrome}${
      this._error ? `<div class="notice error" role="alert">${esc(this._error)}</div>` : ""}${body}</div>`;
    if (html === this._html) return;
    this._html = html;
    if (!this._root.firstChild) {
      this._root.innerHTML = html;
    } else {
      // Patch in place: only what changed is touched, so the page never jumps to the top and no
      // control is swapped under a finger mid-tap.
      const next = document.createElement("template");
      next.innerHTML = html;
      morphChildren(this._root, next.content);
    }
    this._watchMore();
    this._edMount();
    this._timeMount();
    this._placePops();
    if (this._held().length) for (const b of this._root.querySelectorAll("#save-btn")) b.disabled = true;  // following again: Save waits for what the steps didn't say
    this._scrollToAnchor();
  }

  /** Activity: when the end of the shown days scrolls into sight, two more days show. */
  _watchMore() {
    const end = this._root.querySelector("[data-more]");
    if (end === this._moreAt) return;
    this._moreSeen?.disconnect();
    this._moreAt = end;
    if (!end || typeof IntersectionObserver === "undefined") return;
    this._moreSeen = new IntersectionObserver((seen) => {
      if (seen.some((x) => x.isIntersecting)) { this._act.shown += 2; this._render(); }
    }, { rootMargin: "400px" });
    this._moreSeen.observe(end);
  }

  _appbar() {
    const r = this._s.route;
    const draft = r.top === "New" && !!r.recipe;
    const under = r.top === "Import" || r.top === "Recipes" || r.top === "Blocks";
    const recipe = r.top === "Recipe" || r.top === "Block";
    const block = r.top === "Block";
    const inside = r.aid != null || draft || under || recipe;
    const name = recipe ? (this._rc?.model?.name || r.rid) : under ? UNDER_AUTOMATIONS[r.top] : draft ? (this._draft?.name || this._recipeName(r.recipe)) : this._card(r.aid)?.name || this._details[r.aid]?.name || "";
    // ☰ shows only on a phone, where Home Assistant hides its own header; inside an automation ‹
    // takes its place and goes back to the list (from a new one's draft, back to the recipes).
    const lead = recipe ? `<button type="button" class="bar-icon" data-act="go" data-v="${block ? "#blocks" : "#recipes"}" aria-label="Back to ${block ? "Blocks" : "Recipes"}">${BAR_ICONS.back}</button>`
      : inside
      ? `<button type="button" class="bar-icon" data-act="go" data-v="${draft ? "#new" : "#automations"}" aria-label="${draft ? "Back to New automation" : "Back to Automations"}">${BAR_ICONS.back}</button>`
      : `<button type="button" class="bar-icon" data-act="ha-menu" aria-label="Open Home Assistant menu">${BAR_ICONS.menu}</button>`;
    const title = recipe ? `<div class="crumb"><button type="button" data-act="go" data-v="${block ? "#blocks" : "#recipes"}">${block ? "Blocks" : "Recipes"}</button><span class="sep">/</span><span class="appname">${esc(name)}</span></div>`
      : inside
      ? `<div class="crumb"><button type="button" data-act="go" data-v="#automations">Automations</button><span class="sep">/</span><span class="appname">${esc(name)}</span></div>`
      : `<div class="appname">Roomwise</div>`;
    const editing = draft ? true : inside ? r.part === "Settings" || r.part === "Steps" : r.top === "Settings";
    const right = recipe ? this._recipeSaveBar() : editing ? this._saveBar()
      : !inside && r.top === "Automations" ? `<button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#import">Import from Home Assistant</button><button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#recipes">Recipes</button><button type="button" class="btn sm quiet hide-sm" data-act="go" data-v="#blocks">Blocks</button><button type="button" class="btn sm" data-act="go" data-v="#new">New automation</button>` : "";
    return `<div class="appbar">${lead}<span class="mark"></span>${title}<span class="small hide-sm">${esc(this._data?.period_word || "")}</span><span class="spacer"></span>${right}</div>`;
  }

  _tabs() {
    const r = this._s.route;
    const tab = (label, hash, on) => `<button class="${on ? "active" : ""}" role="tab" aria-selected="${on}" data-act="go" data-v="${esc(hash)}">${label}</button>`;
    if (r.aid != null) {
      const stairs = !!(this._card(r.aid)?.has_trips ?? this._details[r.aid]?.has_trips);
      const list = [...["Now", "Settings", "Steps", "YAML"], ...(stairs ? ["Trips"] : [])];
      return `<div class="tabs" role="tablist">${list.map((p) => tab(p, hashOf({ aid: r.aid, part: p }), p === r.part)).join("")}</div>`;
    }
    if (r.top === "Recipe") {
      return `<div class="tabs" role="tablist">${["Settings", "Steps", "Words", "File"].map((t) => tab(t, hashOf({ rid: r.rid, tab: t }), t === r.tab)).join("")}</div>`;
    }
    if (r.top === "Block") {
      const second = this._rc?.kind === "block" && this._rc.model?.kind === "states" ? "States" : "Steps";
      return `<div class="tabs" role="tablist">${["Settings", second, "File"].map((t) => tab(t, hashOf({ rid: r.rid, tab: t, block: true }), t === r.tab)).join("")}</div>`;
    }
    const cur = UNDER_AUTOMATIONS[r.top] ? "Automations" : r.top;
    return `<div class="tabs" role="tablist">${["Now", "Automations", "Activity", "Settings"].map((t) => tab(t, TOP_HASH[t], t === cur)).join("")}</div>`;
  }

  _body() {
    const r = this._s.route;
    if (r.aid != null) return this._automationScreen();
    if (r.top === "Now") return this._now();
    if (r.top === "Automations") return this._automations();
    if (r.top === "New") return r.recipe === "steps" ? this._stepsScreen(null) : r.recipe ? this._draftScreen() : this._newPick();
    if (r.top === "Settings") return this._houseSettings();
    if (r.top === "Import") return this._importScreen();
    if (r.top === "Recipes") return this._recipesScreen();
    if (r.top === "Recipe") return this._recipeScreen();
    if (r.top === "Blocks") return this._blocksScreen();
    if (r.top === "Block") return this._blockScreen();
    return this._activity();
  }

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

  // ---- Own steps: the line that says so, Follow again, Save as a new recipe -------------------------

  /** "Own steps · made from Staircase. Changes to the recipe don’t reach it." with its two actions; Follow
   *  asks inline (listing what is dropped). Nothing for an automation that never followed a recipe. */
  _ownBanner(d) {
    const o = d?.own_steps;
    if (!o) return "";
    const asked = this._fol?.aid === d.id;
    const follow = o.can_follow ? `<button type="button" class="btn sm" aria-expanded="${asked}" ${this._on(() => { this._fol = asked ? null : { aid: d.id }; this._render(); })}>Follow ${esc(o.name)} again</button>` : "";
    const save = `<button type="button" class="btn sm" ${this._on(() => { this._rec.add = { name: d.name, from: d.id, err: "" }; this._go("#recipes"); })}>Save as a new recipe</button>`;
    const sure = asked ? `<div class="confirm-row" role="alertdialog" aria-label="Follow ${esc(o.name)} again"><span class="grow"><b>Follow ${esc(o.name)} again?</b> Its own steps and every change you made to them are dropped. ${o.stored
      ? `It uses ${esc(o.name)} with the settings it had before.`
      : `It goes back to ${esc(o.name)}; its settings start from the recipe’s defaults and what its steps still say, and you check them before saving.`}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._fol = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._followAgain(d))}>Follow again</button></div>` : "";
    return `${this._askRow(`f:${d.id}`)}<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow"><b>Own steps</b> · made from ${esc(o.name)}. Changes to the recipe don’t reach it.</span>${follow}${save}</div>${sure}`;
  }

  /** automation/follow: back to the recipe with the settings it had. One made own before 0.3.3 has none
   *  kept: its settings open as a draft (the recipe’s defaults and what its steps still say), saved with Save. */
  async _followAgain(d, confirm = false) {
    const res = await this._ws({ type: "roomwise/automation/follow", automation_id: d.id, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._error = Object.values(res.errors)[0]; this._render(); return; }
    if (res.confirm) { this._saveAsk = { where: `f:${d.id}`, ...res, go: () => this._followAgain(d, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._fol = null;
    if (res.stored === false) {
      this._folNew = { aid: d.id, recipe_id: res.recipe_id, form: res.form, missing: res.missing || [], name: d.name, area_id: d.area_id ?? null };
      this._go(`#new/${res.recipe_id}`);
      return;
    }
    this._afterFollow(d.id);
  }

  _fieldLabel(key) { return String(key).replace(/_/g, " "); }

  /** Following again from steps that didn't say everything: the settings still to fill in (lights, say), which hold Save. */
  _held() {
    const f = this._folNew;
    const form = this._draft?.form || {};
    const empty = (v) => !v || (typeof v === "object" && !Array.isArray(v) && !Object.values(v).some((p) => (p?.regular || []).length || (p?.dimmable || []).length));
    return f && f.recipe_id === this._s.route.recipe ? (f.missing || []).filter((k) => empty(form[k])) : [];
  }

  _afterFollow(aid) {
    this._draft = null;
    this._editFor = null;
    this._ay = null;
    delete this._details[aid];
    this._folNew = null;
    this._go(hashOf({ aid, part: "Settings" }));
  }

  /** The draft's Save while following again (the recipe’s form, sent as it stands). */
  async _saveFollow(confirm = false) {
    const f = this._folNew;
    const d = this._draft;
    if (!f || !d || this._held().length) return;
    const res = await this._ws({ type: "roomwise/automation/follow", automation_id: f.aid, form: d.form, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    if (res.confirm) { this._saveAsk = { where: `new:${f.recipe_id}`, ...res, go: () => this._saveFollow(true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._afterFollow(f.aid);
  }

  // ---- YAML: an automation as text -----------------------------------------------------------------

  /** The automation as YAML (automation/dump); `steps`: a recipe automation's built rows too. Kept while
   *  you stay on the tab (a pushed update doesn't replace what you are typing). */
  async _loadYaml(steps = false) {
    const aid = this._s.route.aid;
    if (aid == null || !this._hass) return;
    if (this._ay && this._ay.aid === aid && !steps) return;
    this._ay = { aid, loading: true, text: "", saved: "", problems: [], ed: null, steps };
    this._render();
    const res = await this._ws({ type: "roomwise/automation/dump", automation_id: aid, ...(steps ? { steps: true } : {}) });
    if (!this._ay || this._ay.aid !== aid) return;
    if (!res) { this._ay = null; this._render(); return; }
    Object.assign(this._ay, { loading: false, text: res.text, saved: res.text, rev: res.rev });
    this._ay.ed = { kind: null, ac: null, acSeq: 0, checkT: null, quiet: false, opened: res.text, focusAt: null };
    this._render();
    const kind = await editorKind();
    if (this._ay?.aid === aid && this._ay.ed) { this._ay.ed.kind = kind; this._render(); }
  }

  /** automation/load with `dry`: the problems by line, nothing saved. */
  _yamlCheck(y, text) {
    y.pending = (async () => {
      const res = await this._ws({ type: "roomwise/automation/load", automation_id: y.aid, text, dry: true });
      if (this._ay !== y || y.text !== text || !res) return;
      y.problems = res.problems || [];
      this._render();
    })();
    return y.pending;
  }

  /** Save: the server reads and checks the text first; its problems (with their lines) come back and nothing is saved. */
  async _yamlSave(confirm = false) {
    const y = this._ay;
    if (!y || y.saving) return;
    if (y.ed) { clearTimeout(y.ed.checkT); y.ed.checkT = null; }
    y.saving = true;
    const res = await this._ws({ type: "roomwise/automation/load", automation_id: y.aid, text: y.text, rev: y.rev, ...(confirm ? { confirm: true } : {}) });
    y.saving = false;
    if (!res) { this._render(); return; }
    if (res.problems) { y.problems = res.problems; this._render(); return; }
    if (res.confirm) { this._saveAsk = { where: `y:${y.aid}`, ...res, go: () => this._yamlSave(true) }; this._render(); window.scrollTo?.(0, 0); return; }
    const aid = y.aid;
    this._ay = null;
    delete this._details[aid];
    this._savedAt = Date.now();
    await this._loadDetail();
    await this._loadYaml();
  }

  _aYaml(d) {
    const y = this._ay;
    const banner = this._ownBanner(d);
    if (!y || y.aid !== d.id || y.loading) return `<main>${banner}<div class="quiet-line">Reading the YAML…</div></main>`;
    const dirty = y.text !== y.saved;
    const probs = y.problems || [];
    const name = d.recipe_id ? d.recipe_from?.name || this._recipeName(d.recipe_id) : "";
    const hasSteps = /^steps:/m.test(y.text);
    // a recipe automation: its form here is the Settings form; steps written here make them its own
    const notice = d.recipe_id
      ? (hasSteps ? `<div class="quiet-line">Changing a step makes these this automation’s own steps. ${esc(name)} and the other automations made from it stay as they are.</div>`
        : `<div class="quiet-line">This is the ${esc(name)} recipe and its settings, as on Settings. To change a step, <button type="button" class="lnk"${dirty ? " disabled" : ` ${this._on(() => this._loadYaml(true))}`}>show the steps here</button>${dirty ? " (save or revert first)" : ""}.</div>`) : "";
    const file = `${d.id}.yaml`;
    const first = probs.length ? Number(probs[0].line) : 0;
    const { box } = this._codeBox(y, file, `Automation YAML editor${first ? `, line ${first} has a problem` : ""}`);
    const can = dirty && !probs.length && !y.saving;
    const state = dirty ? (probs.length ? `${probs.length} problem${probs.length === 1 ? "" : "s"}: nothing is saved while anything is wrong` : "Checked on the server before it is saved")
      : this._savedAt && Date.now() - this._savedAt < 3000 ? "✓ Saved" : "No unsaved changes";
    const actions = `<div class="rwadd"><button type="button" class="btn sm primary"${can ? ` ${this._on(() => this._yamlSave())}` : " disabled"}>Save</button><button type="button" class="btn sm quiet"${dirty ? ` ${this._on(() => { this._ay = null; this._loadYaml(y.steps); })}` : " disabled"}>Revert</button><span class="small">${esc(state)}</span></div>`;
    const ha = y.ed?.kind === "ha" ? " The page uses Home Assistant’s own code editor, so it looks and behaves like its YAML editor." : "";
    return `<main>${this._askRow(`y:${d.id}`)}${banner}${notice}<section><div class="sl">${esc(file)} <span class="est">— checked as you type; nothing is saved while anything is wrong</span></div><div class="band">${box}${actions}</div></section>
      <div class="replaces">Entity ids are written as they are. A MAKES step makes a helper in Home Assistant, so it is shown but can’t be changed here.${ha}</div></main>`;
  }

  /** A save the server asked about first (`{confirm, used}`: helpers it would take out of Home
   *  Assistant, a zone it would delete): the question, where they're used, Cancel and go on. */
  _askRow(where) {
    const a = this._saveAsk;
    if (!a || a.where !== where) return "";
    // asked about the draft as it was: a change since makes the question stale, and its button
    // would send the changed draft with confirm. The question goes; Save asks again.
    if (a.snap === undefined) a.snap = this._askSnap(where);
    else if (a.snap !== this._askSnap(where)) { this._saveAsk = null; return ""; }
    const used = (a.used || []).length ? ` Used in ${esc(a.used.join(", "))}.` : "";
    const button = a.button || (/^Delete /.test(a.confirm) ? "Delete" : "Save");
    return `<div class="confirm-row" role="alertdialog" aria-label="${esc(button)}"><span class="grow">${esc(a.confirm).replace(/^(.+?\?)/, "<b>$1</b>")}${used}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._saveAsk = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(async () => { this._saveAsk = null; if (a.snap === this._askSnap(where)) await a.go(); this._render(); })}>${esc(button)}</button></div>`;
  }

  /** What a save question was asked about: the draft (Settings, Steps) or the zone being edited. */
  _askSnap(where) {
    if (/^[as]:/.test(where)) return JSON.stringify(this._draft ?? null);
    if (where.startsWith("y:")) return this._ay?.text ?? "";
    if (where === "tariff") return JSON.stringify(this._zed ? { ...this._zed, err: null, overlap: null } : null);
    return "";
  }

  /** The foot of every automation's Settings: Delete, asked first in a confirm-row. */
  _deleteSection(d) {
    const ask = this._confirmDel;
    const busy = this._s.busy === d.id ? " disabled" : "";
    const back = d.on && d.old ? `<button type="button" class="btn sm"${busy} ${this._on(() => this._switch(d.id, false, true).then(() => this._loadDetail()))}>Switch off, turn the old one on</button>` : "";
    const again = d.old && d.can_import ? `<button type="button" class="btn sm"${busy} ${this._on(() => this._delete(d, true))}>Delete, import the old one again</button>` : "";
    const used = this._delAsk;
    if (used) {
      return `<section><div class="band"><div class="confirm-row" role="alertdialog" aria-label="Delete"><span class="grow">${esc(used.confirm).replace(/^(.+?\?)/, "<b>$1</b>")}${
        (used.used || []).length ? ` Used in ${esc(used.used.join(", "))}.` : " Nothing else in Home Assistant uses them."}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._delAsk = null; this._confirmDel = false; this._render(); })}>Cancel</button><button type="button" class="btn sm primary"${busy} ${this._on(() => this._delete(d, used.again, true))}>Delete</button></div></div></section>`;
    }
    const confirm = ask ? `<div class="confirm-row" role="alertdialog" aria-label="Delete"><span class="grow"><b>Delete ${esc(d.name)}?</b> It is switched off first; the old automation stays as it is.${
      d.on && d.old ? ` To run “${esc(d.old)}” again, switch this off with “turn the old one on” first.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._confirmDel = false; this._render(); })}>Cancel</button>${back}${again}<button type="button" class="btn sm primary"${busy} ${this._on(() => this._delete(d, false))}>Delete</button></div>` : "";
    return `<section><div class="band"><div class="row"><div class="grow small">Deleting it can’t be undone.</div><button type="button" class="btn sm" aria-expanded="${!!ask}" ${this._on(() => { this._confirmDel = !ask; this._render(); })}>Delete automation</button></div>${confirm}</div></section>`;
  }

  /** automation/delete; with `again`, the old automation it came from is imported again (switched off). */
  async _delete(d, again, confirm = false) {
    this._s.busy = d.id;
    this._render();
    const res = await this._ws({ type: "roomwise/automation/delete", automation_id: d.id, import_again: again, ...(confirm ? { confirm: true } : {}) });
    this._s.busy = null;
    if (!res) { this._render(); return; }  // refused: its words are in the notice
    // one that makes helpers asks first, and says where they are used
    if (res.confirm) { this._delAsk = { ...res, again }; this._render(); return; }
    this._delAsk = null;
    this._confirmDel = false;
    this._draft = null;
    this._editFor = null;
    delete this._details[d.id];
    this._s.open = (res.ids || [])[0] || null;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  // ---- Steps: the rows, editable ------------------------------------------------------------------

  /** Whether the draft on show is a Steps draft (an automation's, or a new one's). */
  _stepsDraft() {
    return !!this._editFor && (this._editFor.startsWith("s:") || this._editFor === "new:steps");
  }

  /** An automation's Steps (`d`), or a new one's (`#new/steps`, d null): the rows as the canvas words
   * them, each with ↑ ↓ ✕, chips that open what they change, and "+ Add a step". */
  _stepsScreen(d) {
    if (!this._draft || !Array.isArray(this._draft.rows) || !this._stepsDraft()) return "<main></main>";
    const steps = this._stepsNow(d);
    const name = d && d.recipe_id ? d.recipe_from?.name || this._recipeName(d.recipe_id) : "";
    // before the first change: one quiet line; after it, the automation is its own steps and says so
    const banner = d && d.recipe_id ? `<div class="quiet-line">Changing a step makes these this automation’s own steps. ${esc(name)} and the other automations made from it stay as they are.</div>` : d ? this._ownBanner(d) : "";
    const makes = steps.some((st) => st.kw === "MAKES");
    const cycle = (d?.made_for_ha || []).find((h) => h.key === "cycle" && h.enabled);
    const foot = d && d.recipe_id ? `<div class="replaces">Every chip offers the same two choices: change it here only (your own copy, as today), or make it a setting of the recipe so the form shows it.</div>`
      : cycle ? `<div class="replaces">Your own automations can use the cycle too: a WHEN step can watch <span class="mono">${esc(cycle.id)}</span> like any other sensor, e.g. “finished → turn the bathroom light red”.</div>` : "";
    const nameRow = d ? "" : this._nameSection();
    const top = this._rowErrors?.[""] ? `<div class="blkset" role="alert" style="grid-column:auto">${ferrHtml(this._rowErrors[""])}</div>` : "";
    const blockOf = (st) => (st.at ? st.at.split("/")[0] : st.kw === "BLOCK" ? st.ids[0] : null);
    let rows = "";
    steps.forEach((st, i) => {
      rows += this._stepRow(st, steps);
      const b = blockOf(st), next = steps[i + 1];
      if (b && (!next || !next.at || next.at.split("/")[0] !== b)) rows += this._emptyBranches(b);
    });
    const item = ([label, small, kind]) => {
      const [kw, rest] = label.split(" · ");
      return `<button type="button" role="menuitem" ${this._on(() => this._addStep(kind))}>${esc(kw)} · ${esc(rest)}<small>${esc(small)}</small></button>`;
    };
    const items = this._addMore ? [...ADD_MENU.filter((x) => x[2] !== "more"), ...ADD_MORE] : ADD_MENU;
    const menu = this._addOpen ? `<div class="addmenu" role="menu" aria-label="Add a step">${items.map(item).join("")}</div>` : "";
    return `<main>${d ? this._askRow(`s:${d.id}`) : ""}${banner}${nameRow}<section><div class="sl">Steps <span class="est">— when this happens, if that holds, then do this</span></div><div class="rws">${top}${rows}<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => { this._addOpen = !this._addOpen; this._addMore = false; this._render(); })}>+ Add a step</button><span class="small">${makes ? "blocks that can make something list it under “MAKES”" : "drag ⋮⋮ to reorder"}</span></div>${menu}</div></section>${foot}</main>`;
  }

  /** One row: grip, keyword, words and chips, ↑ ↓ ✕, the block's note, an open chip's editor, its problem. */
  _stepRow(st, steps) {
    const key = st.ids.join("+");
    const units = steps.filter((x) => x.at === st.at);
    const k = units.indexOf(st);
    // on a recipe's automation a sensor or number chip opens its popover: change it here, or make it a setting
    const d = this._details[this._s.route.aid];
    const pops = !!d?.recipe_id && this._s.route.aid != null;
    const parts = (st.parts || []).map((p, i) => {
      if (!String(p.cls).startsWith("chip")) return `<span class="${esc(p.cls)}">${esc(p.text)}</span>`;
      if (pops && p.edit && (p.edit.kind === "entity" || p.edit.kind === "number")) {
        const open = this._mk?.key === `${key}|${i}`;
        return `<span class="anchor"><button type="button" class="${esc(p.cls)}${open ? " sel" : ""}" aria-expanded="${open}" ${this._on(() => this._mkOpen(st, p, i))}>${esc(p.text)}</button>${open ? this._mkPop(d, p) : ""}</span>`;
      }
      return `<button type="button" class="${esc(p.cls)}"${p.edit ? ` ${this._on(() => this._openChip(st, p))}` : ""}>${esc(p.text)}</button>`;
    }).join("");
    const ib = (label, sym, f, off) => `<button type="button" class="ib" aria-label="${label}"${off ? " disabled" : ` ${this._on(f)}`}>${sym}</button>`;
    // a step stored before that can't run as set shows what is wrong, until it is changed (nothing is repaired)
    const stored = (id) => (d?.row_problems?.[id] && JSON.stringify(this._findRow(id)) === JSON.stringify(this._findRow(id, d.rows || [])) ? d.row_problems[id] : "");
    const err = st.ids.map((id) => this._rowErrors?.[id] || stored(id)).filter(Boolean).join(" ");
    // a WHEN, IF or THEN keyword opens what kind of step it is
    // (a step can carry more than one row: a THEN with the IF it reads as one; the keyword's own row)
    const row = st.ids.map((id) => this._findRow(id)).find((x) => x && x.kind === String(st.kw).toLowerCase()) || null;
    const kindOpen = this._chipEdit?.step === key && this._chipEdit.edit.kind === "row";
    const kw = row && ["when", "if", "then"].includes(row.kind)
      ? `<button type="button" class="${esc(st.kw_cls)}" aria-label="${esc(st.kw)}: what kind of step" aria-expanded="${kindOpen}" ${this._on(() => this._openKind(key, row.id))}>${esc(st.kw)}</button>`
      : `<span class="${esc(st.kw_cls)}">${esc(st.kw)}</span>`;
    // a WHEN of sensors takes another one: "+ sensor" (a new trigger in the same WHEN)
    const addSensor = row && row.kind === "when" && (row.triggers || []).length && row.triggers.every((t) => t.kind === "state")
      ? `<button type="button" class="chip add" ${this._on(() => this._addTrigger(row, key))}>+ sensor</button>` : "";
    return `<div class="rwr${st.ind ? " ind" : ""}" data-step="${esc(key)}" data-at="${esc(st.at)}"><span class="grip" aria-hidden="true"${st.ind ? "" : ' draggable="true"'}>${st.ind ? "" : "⋮⋮"}</span>${kw}<div class="say">${parts}${addSensor}</div><span class="ibs">${
      ib("Move up", "↑", () => this._moveStep(st, -1), k <= 0)}${ib("Move down", "↓", () => this._moveStep(st, 1), k < 0 || k >= units.length - 1)}${ib("Remove", "✕", () => this._removeStep(st))}</span>${
      st.note ? `<div class="blkset">${esc(st.note)}</div>` : ""}${this._chipEditor(key)}${err ? `<div class="blkset" role="alert">${ferrHtml(err)}${this._limitFix(st, err)}</div>` : ""}</div>`;
  }

  /** On a step whose line says a distance limit can't work (no distance sensor, or a sensor that can't see someone):
   *  one click takes the limit away, from the triggers the line is about. */
  _limitFix(st, err) {
    const bad = (t) => t && t.kind === "state" && Number(t.within_m) > 0 && (!t.distance || String(err).includes(`${t.entity} is not a motion, occupancy or presence sensor`));
    const rows = st.ids.map((id) => this._findRow(id)).filter((r) => r && (r.triggers || []).some(bad));
    if (!rows.length) return "";
    return ` <button type="button" class="btn sm quiet" ${this._on(() => {
      for (const r of rows) for (const t of r.triggers) if (bad(t)) { delete t.within_m; delete t.distance; }
      this._stepsChanged();
    })}>Remove the distance limit</button>`;
  }

  /** "+ sensor" on a WHEN: another trigger, turning on like the first; the picker opens for its sensor
   *  (motion, occupancy and presence sensors when the WHEN is about someone being seen). */
  _addTrigger(row, key) {
    const first = row.triggers[0] || {};
    row.triggers = [...row.triggers, { kind: "state", to: first.to ?? "on", ...(first.from != null ? { from: first.from } : {}) }];
    const i = row.triggers.length - 1;
    const path = `${this._rowPath(row.id)}/triggers/${i}/entity`;
    const sees = !!first.within_m || (this._cand.presence?.entities || []).some((x) => x.entity_id === first.entity);
    const role = sees ? "presence" : "sensor";
    this._chipEdit = { step: key, path, edit: { kind: "entity", id: row.id, path: `triggers/${i}/entity`, role } };
    // dismissed without a pick, the new trigger goes again: a sensor-less trigger is not left behind
    const dropIt = () => { if (!getAt(this._draft, path)) { row.triggers = row.triggers.filter((_, n) => n !== i); this._chipEdit = null; this._stepsChanged(); } };
    this._openPick(path, role, false, (x) => { setAt(this._draft, path, x.id); this._chipEdit = null; this._stepsChanged(); }, dropIt);
    this._previewSteps();
  }

  /** A block's outcomes with nothing under them yet: "+ then" puts a THEN row there. */
  _emptyBranches(blockId) {
    const b = this._findRow(blockId);
    return Object.entries(b?.branches || {}).filter(([, list]) => !list.length).map(([outcome]) =>
      `<div class="rwr ind"><span class="grip" aria-hidden="true"></span><span class="kw br">${esc(outcome.replace(/_/g, " "))}</span><div class="say"><button type="button" class="chip add" ${this._on(() => { b.branches[outcome].push(this._newRow("then")); this._stepsChanged(); })}>+ then</button></div></div>`).join("");
  }

  /** What the rows say now: the saved ones' words, else the words for the draft (steps/view). */
  _stepsNow(d) {
    const key = JSON.stringify(this._draft?.rows || []);
    if (d && JSON.stringify(d.rows || []) === key) return d.steps || [];
    if (this._stepsView && this._stepsView.key === key) return this._stepsView.steps;
    if (!this._stepsView || this._stepsView.key !== key) this._previewSteps();
    return this._stepsView?.steps || d?.steps || [];
  }

  /** Ask for the draft rows' words (a moment after the last change). */
  _previewSteps() {
    clearTimeout(this._previewSoon);
    this._previewSoon = setTimeout(async () => {
      const rows = this._draft?.rows;
      if (!rows) return;
      const key = JSON.stringify(rows);
      if (this._stepsView?.key === key || this._previewFor === key) return;
      if (!rows.length) { this._stepsView = { key, steps: [] }; this._render(); return; }
      this._previewFor = key;
      const aid = this._s.route.aid;
      const res = await this._ws({ type: "roomwise/steps/view", rows, ...(aid != null ? { automation_id: aid } : {}) });
      this._previewFor = null;
      if (res && JSON.stringify(this._draft?.rows || null) === key) { this._stepsView = { key, steps: res.steps || [] }; this._render(); }
    }, 120);
  }

  _stepsChanged() {
    this._render();
    this._previewSteps();
  }

  /** A row by its id, anywhere (in a branch too). */
  _findRow(id, rows = this._draft?.rows || []) {
    for (const r of rows) {
      if (r.id === id) return r;
      for (const sub of Object.values(r.branches || {})) { const f = this._findRow(id, sub); if (f) return f; }
    }
    return null;
  }

  /** "rows/3/branches/down/0": where a row is in the draft, for a chip's value. */
  _rowPath(id, rows = this._draft?.rows || [], base = "rows") {
    for (const [i, r] of rows.entries()) {
      if (r.id === id) return `${base}/${i}`;
      for (const [o, sub] of Object.entries(r.branches || {})) { const f = this._rowPath(id, sub, `${base}/${i}/branches/${o}`); if (f) return f; }
    }
    return null;
  }

  /** The list a step's rows are in: the top level (""), or a block's outcome ("<block id>/<outcome>"). */
  _rowsIn(at) {
    if (!at) return this._draft.rows;
    const i = at.lastIndexOf("/");
    return this._findRow(at.slice(0, i))?.branches?.[at.slice(i + 1)] || null;
  }

  /** Put a list's rows in the order of these steps (rows no step shows stay, at the end). */
  _setOrder(at, order) {
    const list = this._rowsIn(at);
    if (!list) return;
    const byId = new Map(list.map((r) => [r.id, r]));
    const used = new Set();
    const out = [];
    for (const u of order) for (const id of u.ids) if (byId.has(id) && !used.has(id)) { out.push(byId.get(id)); used.add(id); }
    for (const r of list) if (!used.has(r.id)) out.push(r);
    list.splice(0, list.length, ...out);
    this._stepsChanged();
  }

  _moveStep(st, dir) {
    const units = this._stepsNow(this._details[this._s.route.aid] || null).filter((x) => x.at === st.at);
    const k = units.findIndex((x) => x.ids.join("+") === st.ids.join("+"));
    if (k < 0 || k + dir < 0 || k + dir >= units.length) return;
    [units[k], units[k + dir]] = [units[k + dir], units[k]];
    this._setOrder(st.at, units);
  }

  _dropStep(fromKey, toKey) {
    if (fromKey === toKey) return;
    const units = this._stepsNow(this._details[this._s.route.aid] || null);
    const from = units.find((x) => x.ids.join("+") === fromKey), to = units.find((x) => x.ids.join("+") === toKey);
    if (!from || !to || from.at !== to.at) return;
    const list = units.filter((x) => x.at === from.at && x !== from);
    list.splice(list.indexOf(to) + (units.indexOf(from) < units.indexOf(to) ? 1 : 0), 0, from);
    this._setOrder(from.at, list);
  }

  _removeStep(st) {
    const list = this._rowsIn(st.at);
    if (!list) return;
    list.splice(0, list.length, ...list.filter((r) => !st.ids.includes(r.id)));
    this._chipEdit = null;
    this._pick = null;
    this._stepsChanged();
  }

  _newRow(kind) {
    const ids = new Set();
    const walk = (rows) => rows.forEach((r) => { ids.add(r.id); Object.values(r.branches || {}).forEach(walk); });
    walk(this._draft.rows);
    let n = 1;
    while (ids.has(`step.${n}`)) n += 1;
    return { id: `step.${n}`, ...clone(NEW_ROWS[kind]) };
  }

  _addStep(kind) {
    if (kind === "more") { this._addMore = true; this._render(); return; }
    if (kind === "wall_switch") { this._go("#new/wall_switch"); return; }
    this._draft.rows.push(this._newRow(kind));
    this._addOpen = false;
    this._addMore = false;
    this._stepsChanged();
  }

  /** A chip opens what it changes: the picker, a list of picks, a number, the times of day. */
  _openChip(st, p) {
    const e = p.edit;
    const base = this._rowPath(e.id);
    if (!base) return;
    const path = `${base}/${e.path}`;
    const same = this._chipEdit?.path === path;
    this._chipEdit = same ? null : { step: st.ids.join("+"), path, edit: e };
    this._pick = null;
    if (!same && e.kind === "entity") {
      this._openPick(path, e.role || "sensor", false, (x) => { setAt(this._draft, path, x.id); this._chipEdit = null; this._stepsChanged(); });
      return;
    }
    if (!same && e.kind === "entities") this._candidates(e.role || "light");
    this._render();
  }

  _openKind(stepKey, id) {
    const path = this._rowPath(id);
    if (!path) return;
    const same = this._chipEdit?.step === stepKey && this._chipEdit.edit.kind === "row";
    this._chipEdit = same ? null : { step: stepKey, path, edit: { kind: "row", id } };
    this._pick = null;
    this._dd = null;
    this._render();
  }

  /** What kind a WHEN, IF or THEN row is, and what that kind needs that has no chip: a trigger's
   * on or off, a time of day, a condition's on or off and above or below, a message. */
  _kindEditor(id, path, done) {
    const row = this._findRow(id);
    if (!row) return "";
    const dd = (key, list, cur, set, aria) => this._ddHtml(`dd:${path}/${key}`, (list.find(([k]) => k === cur) || [null, "Something else"])[1],
      list.map(([k, label]) => ({ label, on: k === cur, pick: () => { set(k); this._previewSteps(); } })), aria);
    let main = "", more = "";
    if (row.kind === "when") {
      const t = (row.triggers || [])[0] || {};
      main = dd("kind", WHEN_KINDS, t.kind, (k) => {
        if (k === t.kind) return;
        const next = k === "state" ? { kind: "state", to: "on" } : k === "time" ? { kind: "time", at: "07:00" } : { kind: "ha_start", wait_min: 0 };
        row.triggers = [next, ...(row.triggers || []).slice(1)];
      }, "What kind of WHEN");
      if (t.kind === "state") {
        const to = t.to === "on" || t.to === true ? "on" : t.to === "off" || t.to === false ? "off" : null;
        more = dd("to", [...ON_OFF.map(([k]) => [k, `turns ${k}`]), [null, "changes"]], to, (k) => { if (k == null) delete t.to; else t.to = k; }, "Turns on or off");
      } else if (t.kind === "time") {
        more = `<input class="inp" data-field="${esc(path)}/triggers/0/at" data-text value="${esc(t.at || "")}" inputmode="numeric" placeholder="07:00" aria-label="At, as 07:00" style="width:72px">`;
      }
    } else if (row.kind === "if") {
      const c = row.condition || {};
      const keep = c.entity ? { entity: c.entity } : {};
      main = dd("kind", IF_KINDS, c.kind, (k) => {
        if (k === c.kind) return;
        row.condition = k === "period" ? { kind: "period", periods: ["evening", "night"] } : k === "state" ? { kind: "state", ...keep, is: "on" } : { kind: "numeric", ...keep, above: 0 };
      }, "What kind of IF");
      if (c.kind === "state") {
        more = dd("is", ON_OFF.map(([k]) => [k, `is ${k}`]), c.is === true ? "on" : c.is === false ? "off" : c.is, (k) => { c.is = k; }, "Is on or off");
      } else if (c.kind === "numeric") {
        const side = c.above != null ? "above" : "below";
        more = dd("side", [["above", "above"], ["below", "below"]], side, (k) => {
          if (k === side) return;
          c[k] = c[side] ?? 0;
          delete c[side];
        }, "Above or below");
      }
    } else if (row.kind === "then") {
      const a = row.action || {};
      const cur = a.kind === "gentle" ? `gentle_${a.params?.to === "close" ? "close" : "open"}` : a.kind;
      const family = (k) => (k === "notify" ? "notify" : k.startsWith("gentle") ? "gentle" : "switch");
      main = dd("kind", THEN_KINDS, cur, (k) => {
        if (k === cur) return;
        const targets = family(k) === family(cur || "light_on") ? a.targets || [] : [];
        const timing = family(k) === "switch" ? { ...(a.after_s ? { after_s: a.after_s } : {}), ...(a.for_s ? { for_s: a.for_s } : {}) } : {};
        if (k.startsWith("gentle")) row.action = { kind: "gentle", targets, params: { to: k === "gentle_close" ? "close" : "open" } };
        else if (k === "notify") row.action = { kind: "notify", targets, params: { title: "Roomwise", message: "" } };
        else row.action = { kind: k, targets, ...timing, ...(k === "light_on" && a.kind === "light_on" && a.brightness != null ? { brightness: a.brightness } : {}) };
      }, "What kind of THEN");
      if (a.kind === "notify") {
        more = `<div class="form" style="padding:8px 0 0;width:100%">${this._textField("Title", `${path}/action/params/title`)}${this._textField("Message", `${path}/action/params/message`)}</div>`;
      }
    }
    return `<div class="inpu" style="flex-wrap:wrap">${main}${more}${done}</div>`;
  }

  _chipEditor(stepKey) {
    const ce = this._chipEdit;
    if (!ce || ce.step !== stepKey) return "";
    const { edit: e, path } = ce;
    const done = `<button type="button" class="btn sm quiet" ${this._on(() => { this._chipEdit = null; this._pick = null; this._render(); })}>Done</button>`;
    let body = "";
    if (e.kind === "entity") {
      body = this._pickerFor(path);
    } else if (e.kind === "entities") {
      const list = getAt(this._draft, path) || [];
      body = this._chipList(path, list, (v) => { setAt(this._draft, path, v); this._stepsChanged(); }, { cls: e.role === "light" ? "lt" : "", adds: [{ role: e.role || "light", label: "+ add" }] }) + `<div style="margin-top:8px">${done}</div>`;
    } else if (e.kind === "number") {
      body = `<div class="inpu">${this._num(path, { label: "Value", scale: e.scale || 1, min: e.min === undefined ? 0 : e.min, max: e.max ?? null, int: e.int !== false })}<span class="small">${esc(e.unit || "")}</span>${done}</div>`;
    } else if (e.kind === "row") {
      body = this._kindEditor(e.id, path, done);
    } else if (e.kind === "period_lights") {
      body = `${this._periodLights(path)}<div style="margin-top:8px">${done}</div>`;
    } else if (e.kind === "periods") {
      const cur = getAt(this._draft, path) || [];
      body = `<div class="flt" role="group" aria-label="Time of day">${PERIOD_NAMES.map((p) => `<button type="button" class="fbtn${cur.includes(p) ? " on" : ""}" aria-pressed="${cur.includes(p)}" ${this._on(() => {
        const next = PERIOD_NAMES.filter((x) => (x === p ? !cur.includes(p) : cur.includes(x)));
        if (next.length) { setAt(this._draft, path, next); this._stepsChanged(); }
      })}>${p}</button>`).join("")}${done}</div>`;
    }
    return body ? `<div class="blkset">${body}</div>` : "";
  }

  async _saveSteps(id, confirm = false) {
    if (!this._draft) return;
    const res = await this._ws({ type: "roomwise/automation/save", automation_id: id, rows: this._draft.rows, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._rowsRefused(res.errors); return; }
    // helpers it would take out of Home Assistant: asked first, saved on the row's Save
    if (res.confirm) { this._saveAsk = { where: `s:${id}`, ...res, go: () => this._saveSteps(id, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    this._rowErrors = {};
    this._savedAt = Date.now();
    setTimeout(() => this._render(), 3100);
    await this._loadDetail();
    const d = this._details[id];
    if (d && Array.isArray(d.rows)) {
      this._draft = { rows: clone(d.rows) };
      this._settings = clone(this._draft);
      this._stepsView = null;
      this._chipEdit = null;
    }
    this._render();
  }

  async _saveNewSteps() {
    const d = this._draft;
    const res = await this._ws({ type: "roomwise/automation/create", rows: d.rows, area_id: d.area_id, name: d.name });
    if (!res) return;
    if (res.errors) { this._rowsRefused(res.errors); return; }
    this._draft = null;
    this._editFor = null;
    this._s.open = res.id;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  /** The server's problems, each under its row ("name": at the Name field). */
  _rowsRefused(errors) {
    const { name, ...rows } = errors || {};
    this._rowErrors = rows;
    if (name) { this._showErrors({ name }, () => "name"); return; }
    this._render();
    requestAnimationFrame(() => this._root.querySelector('.rws [role="alert"]')?.scrollIntoView?.({ block: "center", behavior: "smooth" }));
  }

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

  // ---- New automation ----------------------------------------------------------------------------

  _recipeName(id) {
    return (this._recipes || []).find((t) => t.id === id)?.name || "";
  }

  /** The areas a new automation can go in (Home Assistant's), then House. */
  _areaList() {
    const areas = (this._cand.light?.areas || []).map((a) => ({ id: a.area_id, name: a.name }));
    return [...areas, { id: null, name: "House" }];
  }

  _parea() {
    const list = this._areaList();
    const want = this._s.parea;
    return want !== undefined && list.some((a) => a.id === want) ? want : list[0].id;
  }

  _newPick() {
    const parea = this._parea();
    const areas = this._areaList().map((a) => `<button type="button" class="fbtn${a.id === parea ? " on" : ""}" aria-pressed="${a.id === parea}" ${this._on(() => this._set({ parea: a.id }))}>${esc(a.name)}</button>`).join("");
    const order = (id) => { const i = RECIPE_ORDER.indexOf(id); return i < 0 ? RECIPE_ORDER.length : i; };
    const tiles = [...(this._recipes || [])].sort((a, b) => order(a.id) - order(b.id) || String(a.name).localeCompare(String(b.name)));
    // My recipes are tiles as they were; the Library's not added yet are a group of their own, and
    // picking one adds it to My recipes first (recipe/add) and then opens its form.
    const mine = new Set((this._book?.mine || []).map((x) => x.id));
    const tile = (name, parts, go) => `<button type="button" class="tilepick" ${this._on(() => { this._s.parea = parea; go(); })}><b>${esc(name)}</b><span class="say ro">${partsHtml(parts)}</span></button>`;
    const own = tiles.filter((t) => mine.has(t.id)), lib = tiles.filter((t) => !mine.has(t.id));
    const list = this._recipes ? [...own.map((t) => tile(t.name, t.tile, () => this._go("#new/" + t.id))),
      tile("Your own steps", OWN_TILE, () => this._go("#new/steps")),
      tile("From Home Assistant", [{ text: "an automation you have, brought in switched off", cls: "w" }], () => this._go("#import"))].join("") : "";
    const fromLib = this._recipes && lib.length ? `<section><div class="sl">From the Library</div><div class="tiles2">${
      lib.map((t) => tile(t.name, t.tile, () => this._addAndOpen(t.id))).join("")}</div></section>` : "";
    return `<main>
      <section><div class="sl">1 · Where</div><div class="flt" role="group" aria-label="Area">${areas}</div></section>
      <section><div class="sl">2 · What should it do <span class="est">— pick one; the dashed parts are what you fill in next</span></div><div class="tiles2">${list}</div></section>
      ${fromLib}
    </main>`;
  }

  /** A Library recipe picked on New automation: copied to My recipes, then its form opens. */
  async _addAndOpen(libraryId) {
    const res = await this._ws({ type: "roomwise/recipe/add", recipe_id: libraryId });
    if (!res) return;
    await this._loadRecipes(true);
    this._go("#new/" + res.id);
  }

  // ---- Import from Home Assistant ------------------------------------------------------------------

  _importScreen() {
    const im = this._imp;
    const d = im.data;
    const names = Object.fromEntries([...(this._book?.library || []), ...(this._book?.mine || []), ...(this._recipes || [])].map((x) => [x.id, x.name]));
    const filter = this._ddHtml("dd:import", im.show === "all" ? "All" : "Not imported yet",
      [["new", "Not imported yet"], ["all", "All"]].map(([k, label]) => ({ label, on: im.show === k, pick: () => {
        if (im.show === k) return;
        im.show = k; im.open.clear(); this._loadImport();
      } })), "Which automations");
    const row = (c) => {
      const can = c.becomes === "recipe" || c.becomes === "own";
      const on = can && im.sel.has(c.ha_id);
      const open = im.open.has(c.ha_id);
      const tag = c.becomes === "already" ? `<span class="tagr done">already in Roomwise</span>`
        : c.becomes === "unreadable" ? `<span class="tagr no">can’t be read</span>`
          : `<span class="tagr">becomes ${esc(c.becomes === "own" ? "your own steps" : names[c.recipe] || String(c.recipe || "").replace(/_/g, " "))}</span>`;
      const small = c.becomes === "unreadable" ? c.why || c.note : c.note;
      const box = `<input type="checkbox" aria-label="${esc(c.alias)}"${on ? " checked" : ""}${can ? ` ${this._on(() => { if (im.sel.has(c.ha_id)) im.sel.delete(c.ha_id); else im.sel.add(c.ha_id); this._render(); })}` : " disabled"}>`;
      const prev = can ? `<button type="button" class="btn sm quiet" aria-expanded="${open}" ${this._on(() => { if (open) im.open.delete(c.ha_id); else im.open.add(c.ha_id); this._render(); })}>Preview</button>` : "<span></span>";
      const line = open ? `<div class="aexp-f" style="border-top:0;padding-top:0"><span class="say ro" style="padding-left:38px">${(c.preview || []).length ? partsHtml(c.preview) : `<span class="w">${esc(c.why || "Nothing to show.")}</span>`}</span></div>` : "";
      return `<div class="imp${can ? "" : " dim2"}">${box}<div class="nm">${esc(c.alias)}${small ? `<small>${esc(small)}</small>` : ""}</div>${tag}${prev}</div>${line}`;
    };
    const rows = (d?.rows || []);
    const n = rows.filter((c) => im.sel.has(c.ha_id) && (c.becomes === "recipe" || c.becomes === "own")).length;
    const body = !d ? `<div class="quiet-line">Reading Home Assistant’s automations…</div>`
      : `${rows.map(row).join("") || `<div class="quiet-line">Nothing to import.</div>`}<div class="rwadd"><button type="button" class="btn sm primary"${n && !im.busy ? ` ${this._on(() => this._import())}` : " disabled"}>Import ${n}</button><span class="small">They arrive switched off; the old ones keep running until you switch each one on.</span></div>`;
    return `<main><section><div class="sl">Import from Home Assistant <span class="est">— any time, the ones you pick; each comes in switched off</span></div><div class="band"><div class="row"><span class="small grow">${esc(d?.line || "")}</span>${filter}</div>${body}</div></section></main>`;
  }

  /** The ticked ones brought in (import/run), switched off; the list opens on the first of them. */
  async _import() {
    const im = this._imp;
    const ids = (im.data?.rows || []).filter((c) => im.sel.has(c.ha_id) && (c.becomes === "recipe" || c.becomes === "own")).map((c) => c.ha_id);
    if (!ids.length) return;
    im.busy = true;
    this._render();
    const res = await this._ws({ type: "roomwise/import/run", ids });
    im.busy = false;
    if (!res) return;
    im.sel.clear();
    im.open.clear();
    this._s.open = (res.created || [])[0] || null;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  // ---- Recipes: My recipes and the Library -------------------------------------------------------

  _recipesScreen() {
    const b = this._book;
    if (!b) return "<main></main>";
    const rc = this._rec;
    const mine = b.mine.map((r) => {
      const open = rc.upd === r.id;
      const upd = r.update ? `<button type="button" class="upd" aria-expanded="${open}" ${this._on(() => this._openUpdate(open ? null : r.id))}>Update available</button>` : "";
      // never removed while an automation links to it: the button is off and the row says who
      const users = r.used_by || [];
      const made = (r.own_steps || []).length ? ` · ${andList(r.own_steps)} made from it, with own steps` : "";
      const sub = (users.length ? `Used by ${andList(users)}` : r.sub) + made;
      const asked = rc.rm && rc.rm.id === r.id;
      const remove = `<button type="button" class="btn sm quiet"${users.length ? ` disabled title="${esc(`Used by ${andList(users)} — delete or change those first.`)}"` : ` aria-expanded="${!!asked}" ${this._on(() => this._askRemove(r.id))}`}>Remove</button>`;
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro"><span class="w">${esc(sub)}</span></div><div class="acts">${upd}<button type="button" class="btn sm" data-act="go" data-v="#r/${esc(encodeURIComponent(r.id))}/settings">Edit</button>${remove}</div></div>${open ? this._updatePanel(r) : ""}${asked ? this._removeRow(r) : ""}`;
    }).join("");
    const lib = b.library.map((r) => {
      // the server names the copy no automation uses yet, so the offer stays after a reload
      const copy = r.copy;
      const make = r.added && copy ? `<button type="button" class="btn sm" data-act="go" data-v="#new/${esc(encodeURIComponent(copy))}">Make an automation from it</button>` : "";
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro"><span class="w">${esc(r.sub)}</span></div><div class="acts">${r.added
        ? `<button type="button" class="btn sm" disabled>Added</button>${make}`
        : `<button type="button" class="btn sm" ${this._on(() => this._addRecipe(r.id))}>Add to My recipes</button>`}</div></div>`;
    }).join("");
    return `<main>
      <section><div class="sl">My recipes <span class="est">— every recipe your automations use; all of them can be changed</span></div><div class="band">${mine}<div class="rwadd"><button type="button" class="btn sm" aria-expanded="${!!rc.add}" ${this._on(() => { rc.add = rc.add ? null : { name: "", from: null, err: "" }; this._render(); })}>+ New recipe</button><span class="small">from scratch, or from an automation’s own steps</span></div>${rc.add ? this._newRecipeForm() : ""}</div></section>
      <section><div class="sl">Library <span class="est">— recipes that come with Roomwise; later, shared ones too</span></div><div class="band"><div class="quiet-line">Recipes are templates. An automation is made from one with New automation.</div>${lib}</div></section>
      <div class="replaces">Recipes your automations used at the update to 0.2 were added to My recipes by themselves. “Update available”: the Library’s version improved; you see what changed and decide.</div>
    </main>`;
  }

  async _addRecipe(libraryId) {
    const res = await this._ws({ type: "roomwise/recipe/add", recipe_id: libraryId });
    if (!res) return;
    await this._loadRecipes(true);  // the row offers "Make an automation from it" (its `copy`)
  }

  /** "Remove" on a My recipes row: the server's question first (`{confirm, used}`); one an
   *  automation links to is drawn with its button off (the list is read again). */
  async _askRemove(id) {
    if (this._rec.rm?.id === id) { this._rec.rm = null; this._render(); return; }
    const res = await this._ws({ type: "roomwise/recipe/remove", recipe_id: id });
    if (!res) return;
    if ((res.used || []).length) { this._rec.rm = null; await this._loadRecipes(true); return; }
    this._rec.rm = { id, confirm: res.confirm };
    this._render();
  }

  _removeRow(r, st = this._rec, remove = (id) => this._removeRecipe(id)) {
    const q = st.rm.confirm || "";
    return `<div class="confirm-row" role="alertdialog" aria-label="Remove ${esc(r.name)}"><span class="grow">${esc(q).replace(/^(.+?\?)/, "<b>$1</b>")}</span><button type="button" class="btn sm quiet" ${this._on(() => { st.rm = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => remove(r.id))}>Remove</button></div>`;
  }

  /** Confirmed: the file is deleted and the recipe forgotten; the lists and New automation's tiles follow. */
  async _removeRecipe(id) {
    const res = await this._ws({ type: "roomwise/recipe/remove", recipe_id: id, confirm: true });
    this._rec.rm = null;
    if (res && this._rc && this._rc.rid === id) this._rc = null;
    await this._loadRecipes(true);
  }

  /** "+ New recipe": a name, and what it starts from — nothing, or an automation's own steps. */
  _newRecipeForm() {
    const a = this._rec.add;
    const own = this._cards().filter((c) => !c.recipe_id);
    const from = own.find((c) => c.id === a.from);
    // "Starts from" is a choice only when there is one: with no automation of its own steps it is a hint
    const starts = own.length
      ? `<div class="field"><span class="fl">Starts from</span><span class="hint">From scratch: an empty recipe. From an automation: a copy of its steps, which you can turn into settings.</span><div class="inpu">${
        this._ddHtml("dd:newrecipe", from ? from.name : "From scratch", [{ label: "From scratch", on: !from, pick: () => { a.from = null; } },
          ...own.map((c) => ({ label: c.name, on: c.id === a.from, pick: () => { a.from = c.id; if (!a.name) a.name = c.name; } }))], "Starts from")}</div></div>`
      : `<div class="field"><span class="fl">Starts from</span><span class="hint">To start from an automation’s own steps, make one with Your own steps first.</span></div>`;
    // one panel (no divider inside): the buttons line up with the fields' left edge and sit in its padding
    return `<div class="newrec"><div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-rname value="${esc(a.name)}" aria-label="Name" style="width:100%">${ferrHtml(a.err)}</div></div>${starts}</div><div class="rwadd"><button type="button" class="btn sm quiet" ${this._on(() => { this._rec.add = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._newRecipe())}>Make it</button></div></div>`;
  }

  async _newRecipe() {
    const a = this._rec.add;
    const input = this._root.querySelector("[data-rname]");
    if (input) a.name = input.value;
    const res = await this._ws({ type: "roomwise/recipe/new", name: a.name, ...(a.from ? { from_automation: a.from } : {}) });
    if (!res) return;
    if (res.errors) { a.err = Object.values(res.errors)[0]; this._render(); return; }
    this._rec.add = null;
    await this._loadRecipes(true);
    this._go(`#r/${encodeURIComponent(res.id)}/settings`);
  }

  /** "Update available": what the Library's version changes, the text diff and what would be lost. */
  async _openUpdate(id) {
    this._rec.upd = id;
    this._rec.update = null;
    this._render();
    if (!id) return;
    const res = await this._ws({ type: "roomwise/recipe/get", recipe_id: id });
    if (res && this._rec.upd === id) { this._rec.update = res.update; this._render(); }
  }

  _updatePanel(r, st = this._rec, take = (id, yes) => this._takeUpdate(id, yes)) {
    const u = st.update;
    if (!u) return `<div class="quiet-line">Reading the update…</div>`;
    const changes = (u.changes || []).map((c) => `<li>${esc(c)}</li>`).join("");
    const lost = (u.lost || []).length ? `<div class="sub" style="margin-top:6px">Would be lost: ${esc(u.lost.join(", "))}.</div>` : "";
    return `<div class="confirm-row" role="region" aria-label="The update for ${esc(r.name)}"><div class="grow"><b>${esc(r.name)}: the Library’s version ${esc(u.library)}, yours is from version ${esc(u.mine)}.</b>${changes ? `<ul style="margin:6px 0 0;padding-left:18px">${changes}</ul>` : ""}${lost}</div><button type="button" class="btn sm quiet" ${this._on(() => take(r.id, false))}>Keep mine</button><button type="button" class="btn sm primary" ${this._on(() => take(r.id, true))}>Take it</button></div>${
      u.diff ? `<pre class="code" aria-label="What changes in the file">${esc(u.diff)}</pre>` : ""}${this._askRow(`update:${r.id}`)}`;
  }

  async _takeUpdate(id, take, confirm = false) {
    const res = await this._ws({ type: "roomwise/recipe/update", recipe_id: id, take, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.confirm) { this._saveAsk = { where: `update:${id}`, ...res, button: "Take it", go: () => this._takeUpdate(id, take, true) }; this._render(); return; }
    if (res.problems) { this._error = (res.problems[0] || {}).text || null; this._render(); return; }
    if (this._rc?.rid === id) this._rc = null;  // Edit opens the version taken
    this._rec.upd = null;
    this._rec.update = null;
    await this._loadRecipes(true);
  }

  // ---- Blocks: My blocks and the Library (#blocks), as the Recipes screen is ------------------------

  async _loadBlocks(again = false) {
    if (this._blocks && !again) return;
    const res = await this._ws({ type: "roomwise/blocks" });
    if (res) { this._blocks = { mine: res.mine || [], library: res.library || [] }; this._render(); }
  }

  _blocksScreen() {
    const b = this._blocks;
    if (!b) return "<main></main>";
    const bc = this._blk;
    // "steps" / "states": a quiet tag in the Steps rows' keyword look
    const tag = (kind) => `<span class="kw br">${kind === "states" ? "states" : "steps"}</span>`;
    const mine = b.mine.map((r) => {
      const open = bc.upd === r.id;
      const upd = r.update ? `<button type="button" class="upd" aria-expanded="${open}" ${this._on(() => this._openBlockUpdate(open ? null : r.id))}>Update available</button>` : "";
      // never removed while a recipe or block uses it: the button is off and the row says who
      const users = [...(r.used_by?.recipes || []), ...(r.used_by?.blocks || []), ...(r.used_by?.own || [])];
      const sub = r.sub;  // what it does · used by N recipes
      const asked = bc.rm && bc.rm.id === r.id;
      const remove = `<button type="button" class="btn sm quiet"${users.length ? ` disabled title="${esc(`Used by ${andList(users)} — change those first.`)}"` : ` aria-expanded="${!!asked}" ${this._on(() => this._askRemoveBlock(r.id))}`}>Remove</button>`;
      return `<div class="lib"><b>${esc(r.name)}</b><div class="say ro">${tag(r.kind)}<span class="w">${esc(sub)}</span></div><div class="acts">${upd}<button type="button" class="btn sm" data-act="go" data-v="#b/${esc(encodeURIComponent(r.id))}/settings">Edit</button>${remove}</div></div>${open ? this._updatePanel(r, bc, (id, yes) => this._takeBlockUpdate(id, yes)) : ""}${asked ? this._removeRow(r, bc, (id) => this._removeBlock(id)) : ""}`;
    }).join("");
    const lib = b.library.map((r) => `<div class="lib"><b>${esc(r.name)}</b><div class="say ro">${tag(r.kind)}<span class="w">${esc(r.sub)}</span></div><div class="acts">${r.added
      ? `<button type="button" class="btn sm" disabled>Added</button>`
      : `<button type="button" class="btn sm" ${this._on(() => this._addBlock(r.id))}>Add to My blocks</button>`}</div></div>`).join("");
    return `<main>
      <section><div class="sl">My blocks <span class="est">— blocks your recipes use as steps; all of them can be changed</span></div><div class="band">${mine}<div class="rwadd"><button type="button" class="btn sm" aria-expanded="${!!bc.add}" ${this._on(() => { bc.add = bc.add ? null : { name: "", kind: "steps", err: "" }; this._render(); })}>+ New block</button><span class="small">built from steps, or as states</span></div>${bc.add ? this._newBlockForm() : ""}</div></section>
      <section><div class="sl">Library <span class="est">— blocks that come with Roomwise</span></div><div class="band"><div class="quiet-line">Blocks are pieces of recipes. A recipe uses one as a step.</div>${lib}</div></section>
      <div class="replaces">Change a block and the recipes and automations that use it follow, after Roomwise has asked. “Update available”: the Library’s version improved; you see what changed and decide.</div>
    </main>`;
  }

  async _addBlock(libraryId) {
    const res = await this._ws({ type: "roomwise/block/add", block_id: libraryId });
    if (res) await this._loadBlocks(true);
  }

  /** "Remove" on a My blocks row: the server's question first (`{confirm, used, refusal}`). */
  async _askRemoveBlock(id) {
    if (this._blk.rm?.id === id) { this._blk.rm = null; this._render(); return; }
    const res = await this._ws({ type: "roomwise/block/remove", block_id: id });
    if (!res) return;
    if (res.refusal || (res.used || []).length) {
      this._blk.rm = null;
      await this._loadBlocks(true);
      this._error = res.refusal || `Used by ${andList(res.used)} — change those first.`;  // an iPhone has no button title
      this._render();
      return;
    }
    const name = this._blocks?.mine.find((x) => x.id === id)?.name || id;
    this._blk.rm = { id, confirm: res.confirm || `Remove ‘${name}’ from My blocks? Its file is deleted. A Library block can be added again.` };
    this._render();
  }

  async _removeBlock(id) {
    const res = await this._ws({ type: "roomwise/block/remove", block_id: id, confirm: true });
    this._blk.rm = null;
    if (res && this._rc?.kind === "block" && this._rc.rid === id) this._rc = null;
    await this._loadBlocks(true);
  }

  /** "+ New block": a name, and what it is made of, steps or states. */
  _newBlockForm() {
    const a = this._blk.add;
    const made = [["steps", "Steps"], ["states", "States"]];
    const made_of = `<div class="field"><span class="fl">Made of</span><span class="hint">Steps: one thing after another, like a recipe. States: a machine that moves between states and remembers where it is.</span><div class="inpu">${
      this._ddHtml("dd:newblock", a.kind === "states" ? "States" : "Steps", made.map(([k, label]) => ({ label, on: a.kind === k, pick: () => { a.kind = k; } })), "Made of")}</div></div>`;
    return `<div class="newrec"><div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-bname value="${esc(a.name)}" aria-label="Name" style="width:100%">${ferrHtml(a.err)}</div></div>${made_of}</div><div class="rwadd"><button type="button" class="btn sm quiet" ${this._on(() => { this._blk.add = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._newBlock())}>Add</button></div></div>`;
  }

  async _newBlock() {
    const a = this._blk.add;
    const input = this._root.querySelector("[data-bname]");
    if (input) a.name = input.value;
    const res = await this._ws({ type: "roomwise/block/new", name: a.name, kind: a.kind });
    if (!res) return;
    if (res.errors) { a.err = Object.values(res.errors)[0]; this._render(); return; }
    this._blk.add = null;
    await this._loadBlocks(true);
    this._go(`#b/${encodeURIComponent(res.id)}/settings`);
  }

  async _openBlockUpdate(id) {
    this._blk.upd = id;
    this._blk.update = null;
    this._render();
    if (!id) return;
    const res = await this._ws({ type: "roomwise/block/get", block_id: id });
    if (res && this._blk.upd === id) { this._blk.update = res.update; this._render(); }
  }

  async _takeBlockUpdate(id, take, confirm = false) {
    const res = await this._ws({ type: "roomwise/block/update", block_id: id, take, ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.confirm) { this._saveAsk = { where: `update:${id}`, ...res, button: "Take it", go: () => this._takeBlockUpdate(id, take, true) }; this._render(); return; }
    if (res.problems && !res.ok) { this._error = (res.problems[0] || {}).text || null; this._render(); return; }
    if (this._rc?.kind === "block" && this._rc.rid === id) this._rc = null;
    this._blk.upd = null;
    this._blk.update = null;
    await this._loadBlocks(true);
  }

  /** A new automation's Settings: the recipe's form, not saved until Save (then created switched off). */
  _draftScreen() {
    const rid = this._s.route.recipe;
    if (!this._draft || this._editFor !== `new:${rid}`) return this._recipes && !this._recipeName(rid) ? `<main><div class="quiet-line">There is no recipe ${esc(rid)}.</div></main>` : "<main></main>";
    const f = this._folNew && this._folNew.recipe_id === rid ? this._folNew : null;
    if (f) {
      const note = `<div class="confirm-row" style="box-shadow:none;border:1px solid var(--line)"><span class="grow"><b>Follow ${esc(this._recipeName(rid))} again.</b> These settings start from the recipe’s defaults and what ${esc(f.name)}’s steps still say. Check them, then Save: its own steps are dropped.${this._held().length ? ` The steps no longer say ${esc(this._held().map((k) => this._fieldLabel(k)).join(", "))}: pick ${this._held().length === 1 ? "it" : "them"} to save.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { this._folNew = null; this._go(hashOf({ aid: f.aid, part: "Settings" })); })}>Cancel</button></div>`;
      return `<main>${this._askRow(`new:${rid}`)}${note}${this._recipeForm(rid, { isNew: true })}</main>`;
    }
    return `<main>${this._nameSection()}${this._recipeForm(rid, { isNew: true })}</main>`;
  }

  /** The Name section heading a draft; with `room`, the automation's area below it (Where). */
  _nameSection({ room = false } = {}) {
    const field = `<div class="form"><div class="field"><span class="fl">Name</span><div class="inpu"><input class="inp" data-field="name" data-text value="${esc(this._draft.name)}" aria-label="Name" style="width:100%">${ferrHtml(this._fieldErrFor("name"))}</div></div></div>`;
    const cur = this._draft.area_id ?? null;
    const where = room && this._cand.light ? `<div class="row tall"><div class="grow"><div>Where</div><div class="flt" role="group" aria-label="Area" style="margin-top:6px">${
      this._areaList().map((a) => `<button type="button" class="fbtn${a.id === cur ? " on" : ""}" aria-pressed="${a.id === cur}" ${this._on(() => this._setDraft("area_id", a.id))}>${esc(a.name)}</button>`).join("")}</div>${ferrHtml(this._fieldErrFor("area_id"))}</div></div>` : "";
    return `<section><div class="sl">Name</div><div class="band">${field}${where}</div></section>`;
  }

  // ---- drafts: an automation's Settings, a new one's, the house's --------------------------------

  _editKey() {
    const r = this._s.route;
    if (r.aid != null) return r.part === "Settings" ? `a:${r.aid}` : r.part === "Steps" ? `s:${r.aid}` : null;
    if (r.top === "New" && r.recipe) return `new:${r.recipe}`;
    if (r.top === "Settings") return "house";
    return null;
  }

  /** The draft for the screen on show, made once its data is in; leaving the screen drops it. */
  _ensureDraft() {
    const key = this._editKey();
    if (key === this._editFor && (this._draft || !key)) return;
    const base = key ? this._baseFor(key) : null;
    if (key && !base) return;  // not loaded yet
    this._editFor = base ? key : null;
    this._settings = base ? base.saved : null;
    this._draft = base ? clone(base.draft) : null;
    this._fieldErr = null;
    this._pick = null;
    this._dd = null;
    this._stepsView = null;
    this._chipEdit = null;
    this._rowErrors = {};
    this._addOpen = !!window.PREVIEW?.addMenu;
    this._addMore = false;
    this._stopListen?.();
  }

  _baseFor(key) {
    if (key === "house") {
      const h = this._house?.house || this._data?.house;
      if (!h) return null;
      return { draft: { house: clone(h) }, saved: { house: clone(h) } };
    }
    if (key === "new:steps") {
      if (!this._cand.light) return null;
      const area = this._areaList().find((a) => a.id === this._parea());
      const draft = { name: `${area && area.id != null ? area.name : "House"} automation`, area_id: area ? area.id : null, rows: [] };
      return { draft, saved: { ...clone(draft), new: true } };
    }
    if (key.startsWith("s:")) {
      const d = this._details[key.slice(2)];
      if (!d || !Array.isArray(d.rows)) return null;
      return { draft: { rows: clone(d.rows) }, saved: { rows: clone(d.rows) } };
    }
    if (key.startsWith("new:")) {
      const tile = (this._recipes || []).find((t) => `new:${t.id}` === key);
      if (!tile || !this._cand.light) return null;
      const form = {};
      for (const f of tile.fields || []) form[f.key] = clone(f.default);
      if (this._folNew && this._folNew.recipe_id === key.slice(4)) {
        const fn = this._folNew;
        const draft = { name: fn.name, area_id: fn.area_id, form: { ...form, ...clone(fn.form) }, overrides: {} };
        return { draft, saved: { ...clone(draft), new: true } };
      }
      const area = this._areaList().find((a) => a.id === this._parea());
      const name = area && area.id != null ? `${area.name} ${tile.name.charAt(0).toLowerCase()}${tile.name.slice(1)}` : tile.name;
      const draft = { name, area_id: area ? area.id : null, form, overrides: {} };
      // A new one has something to save from the start: the automation itself.
      return { draft, saved: { ...clone(draft), new: true } };
    }
    const d = this._details[key.slice(2)];
    if (!d) return null;
    const form = clone(d.form || {});
    for (const k of d.house_from || []) form[k] = null;
    const draft = { name: d.name, area_id: d.area_id ?? null, form, overrides: clone(d.overrides || {}) };
    // a wall switch's dimmable lights: their own steps and start-low are kept apart (house/get)
    if (d.recipe_id === "wall_switch") {
      if (!this._house) return null;
      draft.lights = {};
      for (const e of this._stepLights(form)) if (this._house.lights?.[e]) draft.lights[e] = clone(this._house.lights[e]);
    }
    return { draft, saved: clone(draft) };
  }

  _revert() {
    if (!this._draft) return;
    if (this._folNew) { const aid = this._folNew.aid; this._folNew = null; this._go(hashOf({ aid, part: "Settings" })); return; }
    if (this._editFor && this._editFor.startsWith("new:")) { this._go("#new"); return; }
    const { new: _n, ...saved } = clone(this._settings);
    this._draft = saved;
    this._fieldErr = null;
    this._pick = null;
    this._stepsView = null;
    this._chipEdit = null;
    this._rowErrors = {};
    this._render();
  }

  /** A server's {errors: {field: words}} at its field: the first one shows, as the kit does. */
  _showErrors(errors, pathOf) {
    const [key, msg] = Object.entries(errors || {})[0] || [];
    if (!key) return;
    this._fieldErr = { field: pathOf(key), msg };
    this._render();
    requestAnimationFrame(() => this._gotoErr());
  }

  async _save() {
    if (!this._draft || this._saving) return;
    const local = this._checkLimits();
    if (local) { this._fieldErr = local; this._render(); requestAnimationFrame(() => this._gotoErr()); return; }
    this._saving = true;
    try {
      const key = this._editFor;
      if (key === "house") await this._saveHouse();
      else if (key === "new:steps") await this._saveNewSteps();
      else if (key.startsWith("s:")) await this._saveSteps(key.slice(2));
      else if (key.startsWith("new:")) await this._saveNew(key.slice(4));
      else await this._saveAutomation(key.slice(2));
    } finally {
      this._saving = false;
    }
  }

  _formPath(key) {
    if (key === "name" || key === "area_id") return key;
    const light = String(key).match(/^lights\.(.+)\.steps$/);
    if (light) return `lights/${light[1]}/steps`;
    return this._draft && this._draft.form && key in this._draft.form ? `form/${key}` : `overrides/${key}`;
  }

  async _saveNew(recipe) {
    if (this._folNew && this._folNew.recipe_id === recipe) { await this._saveFollow(); return; }
    const d = this._draft;
    const res = await this._ws({ type: "roomwise/automation/create", recipe, area_id: d.area_id, form: d.form, name: d.name });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    // Its own times and house settings go in a second step: create takes the form only.
    if (Object.keys(d.overrides || {}).length) {
      const more = await this._ws({ type: "roomwise/automation/save", automation_id: res.id, overrides: d.overrides });
      if (!more || more.errors || more.confirm) {
        // It exists now: a second Save here would make another one. Its own Settings take over.
        const why = more?.errors ? Object.values(more.errors)[0] : more?.confirm || this._error;
        this._draft = null;
        this._editFor = null;
        this._go(hashOf({ aid: res.id, part: "Settings" }));
        this._error = `Made, switched off; its own settings weren’t saved: ${why}`;
        this._render();
        return;
      }
    }
    this._draft = null;
    this._editFor = null;
    this._s.open = res.id;
    this._s.area = "All";
    this._s.run = false;
    this._go("#automations");
  }

  async _saveAutomation(id, confirm = false) {
    const d = this._draft;
    if (!d) return;
    const hasForm = !!(this._details[id]?.fields || []).length;
    const moved = (d.area_id ?? null) !== (this._settings.area_id ?? null) ? { area_id: d.area_id ?? null } : {};
    const res = await this._ws({ type: "roomwise/automation/save", automation_id: id, name: d.name, overrides: d.overrides, ...moved, ...(hasForm ? { form: d.form } : {}), ...(confirm ? { confirm: true } : {}) });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => this._formPath(k)); return; }
    // helpers it would take out of Home Assistant: asked first, saved on the row's Save
    if (res.confirm) { this._saveAsk = { where: `a:${id}`, ...res, go: () => this._saveAutomation(id, true) }; this._render(); window.scrollTo?.(0, 0); return; }
    if (!(await this._saveLights())) return;
    this._settings = clone(this._draft);
    this._savedAt = Date.now();
    this._fieldErr = null;
    setTimeout(() => this._render(), 3100);
    await this._loadDetail();
  }

  /** A dimmable light's own steps and start-low, kept apart from any automation (lights/save). */
  async _saveLights() {
    const now = this._draft.lights || {}, was = this._settings.lights || {};
    for (const entity of new Set([...Object.keys(now), ...Object.keys(was)])) {
      if (!countDiff(now[entity] || {}, was[entity] || {})) continue;
      const own = now[entity] || {};
      const res = await this._ws({ type: "roomwise/lights/save", entity, steps: own.steps || null, start_low: own.start_low || null });
      if (!res) return false;
      if (res.errors) { this._showErrors(res.errors, () => `lights/${entity}/steps`); return false; }
    }
    if (this._house) {
      // a light set back to the switch's has no steps of its own any more
      const lights = { ...(this._house.lights || {}) };
      for (const entity of Object.keys(was)) if (!(entity in now)) delete lights[entity];
      this._house.lights = { ...lights, ...clone(now) };
    }
    return true;
  }

  async _saveHouse() {
    const res = await this._ws({ type: "roomwise/house/save", house: this._draft.house });
    if (!res) return;
    if (res.errors) { this._showErrors(res.errors, (k) => `house/${k}`); return; }
    this._settings = clone(this._draft);
    if (this._house) this._house.house = clone(this._draft.house);
    this._savedAt = Date.now();
    this._fieldErr = null;
    setTimeout(() => this._render(), 3100);
    this._render();
  }

  // ---- the Settings kit's pieces, as the canvas draws them --------------------------------------

  /** An entity's name: from the automation's names, a picker's candidates, Home Assistant, else its id. */
  _name(eid) {
    if (!eid) return "";
    if (eid === "persistent") return "Home Assistant";
    const d = this._details[this._s.route.aid];
    const fromCand = Object.values(this._cand).flatMap((c) => c?.entities || []).find((e) => e.entity_id === eid);
    return d?.names?.[eid] || fromCand?.name || this._hass?.states?.[eid]?.attributes?.friendly_name || eid;
  }

  /** − / + around a number; the value is kept in the draft in its own unit (`scale` × what shows). */
  _num(path, { label, scale = 1, step = 1, min = 0, max = null, int = true, fallback = null, nullable = false, zeroOff = false } = {}) {
    const raw = getAt(this._draft, path);
    // zeroOff: 0 means "off" here, and an off value shows what it would be (dimmed)
    const v = raw == null || (zeroOff && Number(raw) === 0) ? fallback : raw;
    const shown = v == null ? "" : g(Number(v) / scale);
    const input = `<input class="inp" inputmode="decimal" data-field="${esc(path)}" data-scale="${scale}"${int ? ' data-int="1"' : ""}${nullable ? ' data-nullable="1"' : ""} value="${esc(shown)}" step="${step}"${min != null ? ` min="${min}"` : ""}${max != null ? ` max="${max}"` : ""} aria-label="${esc(label)}">`;
    return stepperHtml(input, { min, max, value: shown, err: this._fieldErrFor(path) });
  }

  /** A form field: its label, its controls in a row (`.inpu`), a hint under it. */
  _field(label, controls, { hint = "", path = "", extra = "", cls = "field" } = {}) {
    const err = path ? ferrHtml(this._fieldErrFor(path)) : "";
    return `<div class="${cls}"><span class="fl">${label}</span><div class="inpu">${controls}${err}</div>${extra}${hint ? `<span class="hint">${hint}</span>` : ""}</div>`;
  }

  /** A number field with its unit: the commonest field there is. */
  _numField(label, path, unit, opts = {}) {
    return this._field(esc(label), `${this._num(path, { label: opts.aria || label, ...opts })}<span class="small">${esc(unit)}</span>`, { hint: opts.hint || "", path, extra: opts.extra || "" });
  }

  _textField(label, path, { hint = "" } = {}) {
    const v = getAt(this._draft, path);
    return this._field(esc(label), `<input class="inp" data-field="${esc(path)}" data-text value="${esc(v ?? "")}" aria-label="${esc(label)}" style="width:100%">`, { hint, path });
  }

  _tog(label, on, onClick) {
    return `<button type="button" class="tog${on ? " on" : ""}" role="switch" aria-checked="${on}" aria-label="${esc(label)}" ${this._on(onClick)}><span class="track"></span>${on ? "On" : "Off"}</button>`;
  }

  /** A row with a switch: what it is, what it means, on or off. */
  _togRow(title, sub, on, onClick, aria) {
    return `<div class="row tall"><div class="grow"><div>${title}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>${this._tog(aria || title, on, onClick)}</div>`;
  }

  _flip(path, fallback) {
    const v = getAt(this._draft, path);
    setAt(this._draft, path, !(v == null ? fallback : v));
    this._render();
  }

  _setDraft(path, v) {
    setAt(this._draft, path, v);
    if (this._fieldErr && this._fieldErr.field === path) this._fieldErr = null;
    this._render();
  }

  /** A dropdown: the button shows the choice; options are {label, pick, on}. */
  _ddHtml(key, label, options, aria = "") {
    const open = this._dd === key;
    const menu = open ? `<div class="dd-scrim" ${this._on(() => { this._dd = null; this._render(); })}></div><div class="dd-menu" role="listbox"${aria ? ` aria-label="${esc(aria)}"` : ""}>${options.map((o) => `<button type="button" class="dd-opt${o.on ? " on" : ""}" role="option" aria-selected="${!!o.on}" ${this._on(() => { this._dd = null; o.pick(); this._render(); })}>${esc(o.label)}</button>`).join("")}</div>` : "";
    return `<span class="dd"><button type="button" class="dd-btn" aria-haspopup="listbox" aria-expanded="${open}"${aria ? ` aria-label="${esc(aria)}"` : ""} ${this._on(() => { this._dd = open ? null : key; this._render(); })}>${esc(label)}</button>${menu}</span>`;
  }

  /** A list of picked entities as chips, each with ✕, and "+ light" that opens the picker. */
  _chips(path, { cls = "", role, add = "+ add", adds = null, min = 0 } = {}) {
    const list = getAt(this._draft, path) || [];
    const chips = list.map((e, i) => `<span class="chip${cls ? ` ${cls}` : ""}">${esc(this._name(e))}${list.length > min ? `<button type="button" class="ib" style="width:20px;height:20px" aria-label="Remove ${esc(this._name(e))}" ${this._on(() => this._setDraft(path, list.filter((_, k) => k !== i)))}>✕</button>` : ""}</span>`).join("");
    const buttons = (adds || (role ? [{ role, label: add }] : [])).map((a) => `<button type="button" class="chip add" ${this._on(() => this._openPick(path, a.role, true))}>${esc(a.label)}</button>`).join("");
    return `<div class="chips" style="margin-top:6px">${chips}${buttons}</div>${this._pickerFor(path)}`;
  }

  /** An entity picked by a row's Change (or Pick) button. */
  _entityRow(title, path, role, { sub = "", button = "Change", empty = "Not picked", optional = false } = {}) {
    const v = getAt(this._draft, path);
    const words = v ? `${esc(this._name(v))}${sub ? ` · ${sub}` : ""}` : esc(empty);
    const clear = optional && v ? `<button type="button" class="btn sm quiet" ${this._on(() => this._setDraft(path, null))}>Remove</button>` : "";
    return `<div class="row tall"><div class="grow"><div>${title}</div><div class="sub">${words}</div>${this._pickerFor(path)}${ferrHtml(this._fieldErrFor(path))}</div>${clear}<button type="button" class="btn sm${v ? " quiet" : ""}" ${this._on(() => this._openPick(path, role, false))}>${v ? esc(button) : "Pick"}</button></div>`;
  }

  _openPick(path, role, multi, onPick = null, onCancel = null) {
    this._pick = this._pick?.path === path ? null : { path, role, multi, q: "", onPick, onCancel };
    this._dd = null;
    if (this._pick) this._candidates(role);
    this._render();
    if (this._pick) requestAnimationFrame(() => this._root.querySelector("[data-pickq]")?.focus({ preventScroll: true }));
  }

  /** The picker under its field: search, then the candidates (the automation's area first). */
  _pickerFor(path) {
    const p = this._pick;
    if (!p || p.path !== path) return "";
    const c = this._cand[p.role];
    const area = this._details[this._s.route.aid]?.area_id ?? this._draft?.area_id ?? null;
    const q = (p.q || "").trim().toLowerCase();
    const have = getAt(this._draft, path);
    const taken = new Set(Array.isArray(have) ? have : have ? [have] : []);
    const items = p.role === "switch"
      ? (c?.devices || []).map((d) => ({ id: d.device_id, name: d.name, sub: d.topic, area: d.area, raw: d }))
      : (c?.entities || []).map((e) => ({ id: e.entity_id, name: e.name, sub: e.entity_id, area: e.area, raw: e }));
    const found = items.filter((x) => !q || `${x.name} ${x.sub}`.toLowerCase().includes(q))
      .sort((a, b) => (b.area === area && area != null) - (a.area === area && area != null) || String(a.name).localeCompare(String(b.name)))
      .slice(0, 60);
    const list = !c ? `<div class="quiet-line">Loading…</div>`
      : found.length ? found.map((x) => `<button type="button" class="${taken.has(x.id) ? "on" : ""}" ${this._on(() => this._picked(x))}>${esc(x.name)}<small>${esc(x.sub || "")}</small></button>`).join("")
        : `<div class="quiet-line">Nothing found.</div>`;
    return `<div class="picker"><input class="inp" data-pickq value="${esc(p.q || "")}" placeholder="Search" aria-label="Search"><div class="pk-results">${list}</div><div><button type="button" class="btn sm quiet" ${this._on(() => { const gone = p.onCancel; this._pick = null; this._render(); gone?.(); })}>Cancel</button></div></div>`;
  }

  _picked(x) {
    const p = this._pick;
    if (!p) return;
    this._pick = null;
    // a name for the chip at once, before any data comes back
    if (p.onPick) { p.onPick(x); this._render(); return; }
    if (p.multi) {
      const list = getAt(this._draft, p.path) || [];
      if (!list.includes(x.id)) this._setDraft(p.path, [...list, x.id]);
      else this._render();
    } else {
      this._setDraft(p.path, x.id);
    }
  }

  /** "Same as Settings · use its own" under a value that follows the house unless set here. */
  _fromLine(paths, ownValues, { same = "Same as Settings", own = "use its own" } = {}) {
    const following = paths.every((p) => getAt(this._draft, p) == null);
    if (following) {
      return `<span class="from">${esc(same)} · <button type="button" class="lnk" ${this._on(() => { paths.forEach((p, i) => setAt(this._draft, p, clone(ownValues[i]))); this._render(); })}>${esc(own)}</button></span>`;
    }
    return `<span class="from">Its own · <button type="button" class="lnk" ${this._on(() => { paths.forEach((p) => { setAt(this._draft, p, null); this._dropOverrideOf(p); }); this._render(); })}>same as Settings</button></span>`;
  }

  /** "Same as Settings" for a form value an automation held in its overrides (Roomwise keeps such a
   * value there, not in the form): the override goes too, so the house's value is used again. */
  _dropOverrideOf(path) {
    const m = String(path).match(/^form\/([^/]+)$/);
    const d = this._details[this._s.route.aid];
    const f = m && (d?.fields || []).find((x) => x.key === m[1]);
    if (!f || !f.house_key || !this._draft.overrides) return;
    const [key, sub] = f.house_key.split(".");
    const own = this._draft.overrides[key];
    if (sub && own && typeof own === "object") { delete own[sub]; if (!Object.keys(own).length) delete this._draft.overrides[key]; }
    else if (!sub) delete this._draft.overrides[key];
  }

  // ---- one form per recipe ------------------------------------------------------------------------

  /** A recipe's Settings: the drawn ones have their own layout; the rest share the field renderer. */
  _recipeForm(rid, ctx = {}) {
    ctx.rid = rid;
    ctx.info = this._infoFor(rid, ctx);
    ctx.used = new Set();
    // a version 2 copy (its lights are a plain list) keeps the generic form until it takes the update
    const v2stairs = rid === "staircase" && Array.isArray(this._draft?.form?.lights);
    if (rid === "staircase" && !v2stairs) return this._stairForm(ctx);
    if (rid === "fan") return this._fanForm(ctx);
    if (rid === "gentle_curtains") return this._gentleForm(ctx);
    if (rid === "wall_switch") return this._switchForm(ctx);
    if (rid === "motion_light") return this._motionForm(ctx);
    // any other recipe — a Library one, or one made by hand: its own sections, a field per input
    // (the 0.2 staircase also keeps its own times of day and its "Replaces …" line, as 0.2.1 drew them)
    const body = ctx.info?.sections?.length ? this._inputsForm(ctx.info, ctx)
      : GENERIC_FORMS[rid] ? this._genericForm(GENERIC_FORMS[rid], ctx) : "";
    if (!v2stairs) return body;
    const periods = this._periodsLine();
    return `${body}${periods.form}${this._replaces([periods.line], ctx)}`;
  }

  /** Sections of fields, each field by its kind (see GENERIC_FORMS). */
  _genericForm(sections, ctx) {
    const one = (f) => {
      const path = `form/${f.key}`;
      if (f.kind === "entity") return { row: this._entityRow(esc(f.label), path, f.role, { optional: f.optional }) };
      if (f.kind === "entities") return { row: `<div class="row tall"><div class="grow"><div>${esc(f.label)}</div>${this._chips(path, { cls: f.cls || "", role: f.role, add: f.add })}${ferrHtml(this._fieldErrFor(path))}</div></div>` };
      if (f.kind === "bool") return { row: this._togRow(esc(f.label), f.sub ? esc(f.sub) : "", getAt(this._draft, path) !== false && getAt(this._draft, path) != null ? true : false, () => this._flip(path, false)) };
      if (f.kind === "text") return { field: this._textField(f.label, path, { hint: f.hint ? esc(f.hint) : "" }) };
      if (f.kind === "choice") {
        const v = getAt(this._draft, path);
        const cur = f.options.find((o) => o.v === v) || f.options[0];
        return { field: this._field(esc(f.label), this._ddHtml(`dd:${path}`, cur.label, f.options.map((o) => ({ label: o.label, on: o.v === v, pick: () => setAt(this._draft, path, o.v) })), f.label), { hint: f.hint ? esc(f.hint) : "", path }) };
      }
      if (f.kind === "action") return { row: this._actionRow(f, path) };
      return { field: this._numField(f.label, path, f.unit || "", { scale: f.scale || 1, step: f.step || 1, min: f.min ?? 0, max: f.max ?? null, int: f.int !== false, hint: f.hint ? esc(f.hint) : "" }) };
    };
    return sections.map((sec) => {
      // rows stand alone; fields gather into a .form grid between them, as the canvas does
      let html = "", fields = [];
      const flush = () => { if (fields.length) html += `<div class="form">${fields.join("")}</div>`; fields = []; };
      for (const f of sec.items) {
        const out = one(f);
        if (out.row) { flush(); html += out.row; } else fields.push(out.field);
      }
      flush();
      return `<section><div class="sl">${esc(sec.title)}${sec.est ? ` <span class="est">${esc(sec.est)}</span>` : ""}</div><div class="band">${html}</div></section>`;
    }).join("");
  }

  /** After Home Assistant starts: what to do (restart an add-on, or switch something). */
  _actionRow(f, path) {
    const a = getAt(this._draft, path) || {};
    const kinds = [["addon_restart", "Restart an add-on"], ["turn_on", "Turn on"], ["turn_off", "Turn off"], ["toggle", "Toggle"]];
    const cur = kinds.find(([k]) => k === a.kind);
    const dd = this._ddHtml(`dd:${path}`, cur ? cur[1] : "Pick what to do", kinds.map(([k, label]) => ({
      label, on: k === a.kind, pick: () => setAt(this._draft, path, k === "addon_restart" ? { kind: k, params: { addon: a.params?.addon || "" } } : { kind: k, targets: a.targets || [] }) })), f.label);
    const more = !cur ? ""
      : a.kind === "addon_restart" ? `<div class="form" style="padding:12px 0 0">${this._textField("Add-on", `${path}/params/addon`, { hint: "Its slug, as in the add-on’s address." })}</div>`
        : this._chips(`${path}/targets`, { cls: "lt", adds: [{ role: "plug", label: "+ switch" }, { role: "light", label: "+ light" }] });
    return `<div class="row tall"><div class="grow"><div>${esc(f.label)}</div><div style="margin-top:6px">${dd}</div>${more}</div></div>`;
  }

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

  // ---- one recipe: Settings, Steps, Words, File (#r/<id>/<tab>) --------------------------------------
  // The Settings, Steps and Words tabs edit one model of the file; every change is written back by
  // recipe/dump, so the File tab always shows the text Save will send (comments survive only an edit
  // on the File tab). The model and text are kept while the tabs change, until Save or Revert.

  async _loadRecipe(rid) {
    this._rc = { rid, loading: true };
    const res = await this._ws({ type: "roomwise/recipe/get", recipe_id: rid });
    if (this._rc?.rid !== rid) return;
    if (!res) { this._rc = { rid, gone: true }; this._render(); return; }
    this._rc = {
      rid, file: res.file, text: res.text, savedText: res.text, model: res.model || null, saved: clone(res.model || null),
      problems: res.problems || [], tabs: RecipeTabs(res), used_by: res.used_by || [], own_steps: res.own_steps || [], update: res.update,
      edit: null, addSec: null, chip: null, hole: null, tplEdit: null, ask: null, seq: 0, pending: null,
    };
    this._render();
  }

  /** The model changed (or a Steps-tab `op` applies to it): written back by recipe/dump. */
  _rcChanged(op = null) {
    const rc = this._rc;
    if (!rc?.model) return;
    const seq = ++rc.seq;
    rc.ask = null;
    this._render();
    rc.pending = (async () => {
      // the file's text goes too: the comments written in it are kept
      const res = await this._ws({ type: "roomwise/recipe/dump", recipe_id: rc.rid, model: rc.model, ...(op ? { op } : {}), ...(rc.text ? { text: rc.text } : {}) });
      if (this._rc !== rc || rc.seq !== seq || !res) return;
      if (res.errors) { this._error = Object.values(res.errors)[0]; this._render(); return; }
      rc.model = res.model;
      rc.text = res.text;
      rc.problems = res.problems || [];
      if (res.steps) rc.tabs = RecipeTabs(res);
      this._render();
    })();
    return rc.pending;
  }

  _rcOp(op) {
    if (this._rc) this._rc.chip = null;
    return this._rcChanged(op);
  }

  _rcDirty() {
    const rc = this._rc;
    if (rc?.kind === "block") return rc.text !== rc.savedText ? 1 : 0;
    const n = rc?.model && rc.saved ? countDiff(rc.model, rc.saved) : 0;
    return n || (rc && rc.text !== rc.savedText ? 1 : 0);
  }

  _rcErrors() {
    return (this._rc?.problems || []).filter((p) => p.severity !== "warning");
  }

  /** Save and Revert in the header (at the bottom on a phone), as the settings kit draws them. */
  _recipeSaveBar() {
    const n = this._rcDirty();
    const bad = this._rcErrors().length;
    const saved = this._savedAt && Date.now() - this._savedAt < 3000 && !n;
    const state = bad ? `<button type="button" class="save-state bad" id="save-state" ${this._on(() => this._go(hashOf({ rid: this._rc.rid, tab: "File", block: this._rc.kind === "block" })))}>${bad} problem${bad === 1 ? "" : "s"} — see File</button>`
      : `<span class="save-state${n ? " dirty" : saved ? " ok" : ""}" id="save-state">${n ? `${n} unsaved change${n === 1 ? "" : "s"}` : saved ? "✓ Saved" : "No unsaved changes"}</span>`;
    const idle = !n && !saved && !bad;
    this._saveRoom = !idle;
    return `<div class="save-bar${idle ? " idle" : ""}">${state}<button class="btn quiet" id="revert-btn"${n ? ` ${this._on(() => this._recipeRevert())}` : " disabled"}>Revert</button><button class="btn primary" id="rsave"${n && !bad ? ` ${this._on(() => this._recipeSave(false))}` : " disabled"}>Save</button></div>`;
  }

  _recipeRevert() {
    const rc = this._rc;
    if (!rc) return;
    if (rc.ed) clearTimeout(rc.ed.checkT);
    Object.assign(rc, { model: clone(rc.saved), text: rc.savedText, edit: null, addSec: null, chip: null, tplEdit: null, ask: null, ed: null, seq: rc.seq + 1 });
    if (rc.kind === "block") this._loadBlock(rc.rid); else this._loadRecipe(rc.rid);
  }

  /** recipe/save: first without `confirm` (automations that would change are named in a confirm row). */
  async _recipeSave(confirm) {
    const rc = this._rc;
    if (!rc || this._saving) return;
    this._saving = true;
    try {
      if (rc.ed?.checkT) this._edCheck();
      await rc.pending;
      if (this._rcErrors().length) { this._render(); return; }
      const rid = rc.rid, text = rc.text;
      const res = await this._ws((rc.kind === "block" ? { type: "roomwise/block/save", block_id: rid, text, confirm } : { type: "roomwise/recipe/save", recipe_id: rid, text, confirm }));
      if (!res || this._rc !== rc) return;
      if (res.problems && !res.ok) { rc.problems = res.problems; this._render(); return; }
      if (res.confirm) { rc.ask = res; this._render(); window.scrollTo?.(0, 0); return; }
      this._savedAt = Date.now();
      setTimeout(() => this._render(), 3100);
      if (rc.kind === "block") { await this._loadBlock(rid); this._loadBlocks(true); } else { await this._loadRecipe(rid); this._loadRecipes(true); }
    } finally {
      this._saving = false;
    }
  }

  /** "Save Staircase? 1 automation uses it: Staircase. …": the question and the names bold, as drawn. */
  _saveConfirm(rc) {
    return rc.ask ? `<div class="confirm-row" role="alertdialog" aria-label="Save"><span class="grow">${esc(rc.ask.confirm)
      .replace(/^(Save .+?\?)/, "<b>$1</b>").replace(/(uses? it: )(.+?)(\.(?: |$))/, "$1<b>$2</b>$3")}${(rc.ask.used || []).length ? ` Used in ${esc(rc.ask.used.join(", "))}.` : ""}</span><button type="button" class="btn sm quiet" ${this._on(() => { rc.ask = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._recipeSave(true))}>${esc(rc.ask.button || "Save")}</button></div>` : "";
  }

  _recipeScreen() {
    const rc = this._rc;
    const r = this._s.route;
    if (!rc || rc.loading) return "<main></main>";
    if (rc.gone) return `<main><div class="quiet-line">There is no recipe ${esc(r.rid)}.</div></main>`;
    const ask = this._saveConfirm(rc);
    const mkAsk = this._mkAskRow();
    if (rc.ed && r.tab !== "File" && rc.text === rc.ed.opened) { clearTimeout(rc.ed.checkT); rc.ed = null; }
    if (r.tab === "File" || !rc.model) return `<main>${mkAsk}${ask}${this._recipeFile()}</main>`;
    const body = r.tab === "Steps" ? this._recipeSteps() : r.tab === "Words" ? this._recipeWords() : this._recipeSettings();
    return `<main>${mkAsk}${ask}${body}</main>`;
  }

  // -- Settings: one band per section, a row per input ----------------------------------------------

  /** The form's sections as fileformat.form_sections makes them: declared order, "Settings" when
   * none is declared, inputs in no declared section last under "Other". */
  _rcSections() {
    const m = this._rc.model;
    const inputs = m.inputs || [];
    if (!(m.sections || []).length) return [{ key: null, title: "Settings", sub: "", inputs }];
    const keys = new Set(m.sections.map((x) => x.key));
    const out = m.sections.map((x) => ({ ...x, inputs: inputs.filter((i) => i.section === x.key) }));
    const other = inputs.filter((i) => !keys.has(i.section));
    if (other.length) out.push({ key: "other", title: "Other", sub: "", inputs: other, other: true });
    return out;
  }

  _recipeSettings() {
    const rc = this._rc;
    const m = rc.model;
    const n = rc.used_by.length;
    const from = m.from ? `Your <b>${esc(m.name)}</b> recipe, added from the Library` : `Your <b>${esc(m.name)}</b> recipe`;
    const sub = !n ? "Not used by any automation yet."
      : m.from ? `Used by ${n} automation${n === 1 ? "" : "s"} · ${esc(rc.used_by.join(", "))}. When the Library’s ${esc(m.name)} improves, you’ll see what changed and decide whether to take it.`
        : `Used by ${n} automation${n === 1 ? "" : "s"} · ${esc(rc.used_by.join(", "))}.`;
    const made = (rc.own_steps || []).length ? ` ${esc(rc.own_steps.join(", "))} ${rc.own_steps.length === 1 ? "was" : "were"} made from it, with own steps: a change here doesn’t reach ${rc.own_steps.length === 1 ? "it" : "them"}.` : "";
    const head = `<section><div class="band"><div class="row tall"><div class="grow"><div>${from}</div><div class="sub">${sub}${made}</div></div><button type="button" class="btn sm quiet" data-act="go" data-v="#recipes">All recipes</button></div></div></section>`;
    const paired = new Set((m.inputs || []).map((i) => i.pair).filter(Boolean));
    const savedKeys = new Set((rc.saved?.inputs || []).map((i) => i.key));
    const secs = this._rcSections().map((sec, k) => {
      const rows = sec.inputs.filter((i) => !paired.has(i.key)).map((i) => this._inputRow(i, !savedKeys.has(i.key))).join("");
      const add = k === 0 ? `<div class="rwadd"><button type="button" class="btn sm" ${this._on(() => this._addInput(sec.key))}>+ Add a setting</button><span class="small">or click a chip on Steps and choose “Make it a setting”</span></div>` : "";
      return `<section><div class="sl">${esc(sec.title)}${sec.sub ? ` <span class="est">— ${esc(sec.sub)}</span>` : ""}</div><div class="band"><div class="ihead"><span></span><span>Setting</span><span>Kind</span><span>Default</span><span></span></div>${rows}${add}</div></section>`;
    }).join("");
    const card = this._cards().find((c) => c.recipe_id === rc.rid);
    const addSec = rc.addSec ? `<section><div class="band"><div class="form">${[["key", "Key"], ["title", "Title"], ["sub", "Sub"]].map(([f, label]) =>
      `<div class="field"><span class="fl">${label}</span><div class="inpu"><input class="inp" data-rsec="${f}" value="${esc(rc.addSec[f] || "")}" aria-label="${label}" style="width:100%"></div></div>`).join("")}</div><div class="rwadd" style="padding-top:0"><button type="button" class="btn sm quiet" ${this._on(() => { rc.addSec = null; this._render(); })}>Cancel</button><button type="button" class="btn sm primary" ${this._on(() => this._addSection())}>Add</button>${ferrHtml(rc.addSec.err)}</div></div></section>` : "";
    return `${head}${secs}${addSec}<div class="rwadd" style="padding:0"><button type="button" class="btn sm" ${this._on(() => { rc.addSec = rc.addSec ? null : { key: "", title: "", sub: "" }; this._render(); })}>+ Add a section</button>${
      card ? `<button type="button" class="btn sm quiet" data-act="go" data-v="${esc(hashOf({ aid: card.id, part: "Settings" }))}">Preview the form</button>` : ""}</div>`;
  }

  /** What a setting's row says: its name, the small line under it, its kind and its default. */
  _inputWords(i, inputs) {
    const pair = i.pair ? (inputs || []).find((x) => x.key === i.pair) : null;
    const k = KIND_UNITS[i.kind];
    const house = HOUSE_DEFAULTS.some(([hk]) => i.default === `house.${hk}`);
    const label = i.label || i.key.replace(/_/g, " ");
    const small = i.help || (house ? "Shows “Same as Settings” until changed"
      : i.optional ? "Optional · left out of the steps when none is picked"
        : i.default == null && k === undefined ? "Required" : "");
    const num = (v) => (typeof v === "number" ? g(v) : "");
    const empty = (v) => v == null || v === "" || (Array.isArray(v) && !v.length) || (typeof v === "object" && !Array.isArray(v) && !Object.keys(v).length);
    const dv = house ? "house"
      : k !== undefined && typeof i.default === "number" ? (pair && typeof pair.default === "number" ? `${num(i.default)} · ${num(pair.default)}${k ? ` ${k}` : ""}` : `${num(i.default)}${k ? ` ${k}` : ""}`)
        : typeof i.default === "boolean" ? (i.default ? "on" : "off")
          : empty(i.default) ? (i.optional ? "none" : "—") : typeof i.default === "string" ? i.default : "set";
    return { label, small, tt: pair ? `${i.kind} × 2` : i.kind, dv };
  }

  _inputRow(i, isNew) {
    const rc = this._rc;
    const { label, small, tt, dv } = this._inputWords(i, rc.model.inputs);
    const open = rc.edit === i.key;
    const row = `<div class="irow${isNew ? " new" : ""}" data-step="${esc(i.key)}"><span class="grip" aria-hidden="true" draggable="true">⋮⋮</span><span class="nm">${esc(label)}${isNew ? ` <span class="nb">New</span>` : ""}${small ? `<small>${esc(small)}</small>` : ""}</span><span class="tt">${esc(tt)}</span><span class="dv">${esc(dv)}</span><span style="display:flex;gap:4px;align-items:center">${this._inputArrows(i)}<button type="button" class="btn sm quiet" aria-expanded="${open}" ${this._on(() => { rc.edit = open ? null : i.key; this._render(); })}>${open ? "Done" : "Edit"}</button></span></div>`;
    return row + (open ? this._inputEditor(i, isNew) : "");
  }

  /** ↑ ↓ on a phone, where a grip can't be dragged: a setting moves past its neighbour in its section. */
  _inputArrows(i) {
    const list = this._rc.model.inputs || [];
    const mates = list.filter((x) => (x.section || null) === (i.section || null) && !list.some((p) => p.pair === x.key));
    const k = mates.indexOf(i);
    if (k < 0) return "";
    const ib = (label, sym, to, off) => `<button type="button" class="ib" aria-label="${label}"${off ? " disabled" : ` ${this._on(() => this._dropInput(i.key, to))}`}>${sym}</button>`;
    // down: before the one after the next (or last of the section)
    const down = () => {
      const next = mates[k + 1];
      if (!next) return;
      const all = this._rc.model.inputs;
      all.splice(all.indexOf(i), 1);
      all.splice(all.indexOf(next) + 1 + (next.pair ? 1 : 0), 0, i);
      this._rcChanged();
    };
    return `<span class="ibs show-sm">${ib("Move up", "↑", mates[k - 1]?.key, k <= 0)}<button type="button" class="ib" aria-label="Move down"${k >= mates.length - 1 ? " disabled" : ` ${this._on(down)}`}>↓</button></span>`;
  }

  /** Edit: label, kind, default (a number, or a house setting), help line, section, optional. */
  _inputEditor(i, isNew) {
    const rc = this._rc;
    const m = rc.model;
    const set = (field, v) => { i[field] = v; this._rcChanged(); };
    const text = (field, label) => `<div class="field"><span class="fl">${label}</span><div class="inpu"><input class="inp" data-rin="${esc(i.key)}|${field}" value="${esc(i[field] ?? "")}" aria-label="${label}" style="width:100%"></div></div>`;
    const kinds = Object.keys(KIND_UNITS).concat(OTHER_KINDS);
    const kind = this._field("Kind", this._ddHtml(`dd:rkind:${i.key}`, i.kind, kinds.map((x) => ({ label: x, on: x === i.kind, pick: () => set("kind", x) })), "Kind"));
    let dflt = "";
    if (KIND_UNITS[i.kind] !== undefined) {
      const hk = HOUSE_DEFAULTS.find(([key]) => i.default === `house.${key}`);
      const dd = this._ddHtml(`dd:rhouse:${i.key}`, hk ? hk[1] : "A number", [{ label: "A number", on: !hk, pick: () => set("default", typeof i.default === "number" ? i.default : 0) },
        ...HOUSE_DEFAULTS.map(([key, words]) => ({ label: words, on: hk && hk[0] === key, pick: () => set("default", `house.${key}`) }))], "Default");
      const box = hk ? "" : `<input class="inp" inputmode="decimal" data-rin="${esc(i.key)}|default" value="${esc(typeof i.default === "number" ? g(i.default) : "")}" aria-label="Default" style="width:80px"><span class="small">${esc(KIND_UNITS[i.kind])}</span>`;
      dflt = this._field("Default", `${box}${dd}`);
    } else if (i.kind === "text" || i.kind === "choice") {
      dflt = text("default", "Default");
    }
    const secs = m.sections || [];
    const section = secs.length ? this._field("Section", this._ddHtml(`dd:rsec:${i.key}`, (secs.find((x) => x.key === i.section) || { title: "Other" }).title,
      secs.map((x) => ({ label: x.title, on: x.key === i.section, pick: () => set("section", x.key) })), "Section")) : "";
    const optional = `<label class="chk"><input type="checkbox"${i.optional ? " checked" : ""} ${this._on(() => set("optional", !i.optional))}><span>Optional<small>left out of the steps when none is picked</small></span></label>`;
    const remove = `<button type="button" class="btn sm quiet" ${this._on(() => { m.inputs = m.inputs.filter((x) => x !== i); rc.edit = null; this._rcChanged(); })}>Remove</button>`;
    return `<div class="irow-ed"><div class="form" style="padding:12px 0">${isNew ? text("key", "Key") : ""}${text("label", "Label")}${kind}${dflt}${text("help", "Help line")}${section}<div class="field">${optional}</div></div><div class="inpu">${remove}</div></div>`;
  }

  /** A field typed on a recipe tab: the model follows; leaving the field (change) writes it back. */
  _recipeInput(e) {
    const rc = this._rc;
    const el = e.target;
    if (!rc?.model) return;
    const d = el.dataset;
    if (d.rsec) { if (rc.addSec) rc.addSec[d.rsec] = el.value; return; }
    if (d.rfix !== undefined) { if (rc.chip) rc.chip.fixed = el.value; return; }
    if (d.rtpl) {
      setAt(rc.model.words, d.rtpl, el.value);
      // "{" just typed: the inputs to pick from open under the editor
      const at = el.selectionStart ?? el.value.length;
      const hole = el.value.slice(0, at).endsWith("{");
      if (hole !== (rc.hole?.path === d.rtpl)) { rc.hole = hole ? { path: d.rtpl, at } : null; this._render(); }
      if (e.type === "change") this._rcChanged();
      return;
    }
    const [key, field] = d.rin.split("|");
    const i = (rc.model.inputs || []).find((x) => x.key === key);
    if (!i) return;
    let v = el.value;
    if (field === "default" && KIND_UNITS[i.kind] !== undefined) {
      const n = Number(String(v).trim().replace(",", "."));
      if (String(v).trim() === "" || !Number.isFinite(n)) return;
      v = n;
    }
    if (field === "key") {
      if (e.type !== "change") return;
      v = String(v).trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_");
      if (!v || rc.model.inputs.some((x) => x !== i && x.key === v)) return;
      if (rc.edit === i.key) rc.edit = v;
    }
    i[field] = v === "" && field !== "label" ? null : v;
    if (e.type === "change") this._rcChanged();
  }

  _addInput(section) {
    const rc = this._rc;
    const taken = new Set(rc.model.inputs.map((i) => i.key));
    let n = 1;
    while (taken.has(`setting_${n}`)) n += 1;
    const i = { key: `setting_${n}`, kind: "number", default: 0, label: "", help: "", section: section || null, optional: false, placeholder: null, pair: null, least: null, options: [] };
    rc.model.inputs.push(i);
    rc.edit = i.key;
    this._rcChanged();
  }

  _addSection() {
    const rc = this._rc;
    const a = rc.addSec;
    const key = String(a.key || a.title || "").trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "");
    if (!key || (rc.model.sections || []).some((x) => x.key === key)) { a.err = !key ? "Give it a key." : "There’s a section with that key."; this._render(); return; }
    rc.model.sections = [...(rc.model.sections || []), { key, title: a.title || key, sub: a.sub || "" }];
    rc.addSec = null;
    this._rcChanged();
  }

  /** A setting dragged by its grip onto another: it goes before that one, into its section. */
  _dropInput(fromKey, toKey) {
    const rc = this._rc;
    if (!rc?.model || fromKey === toKey) return;
    const list = rc.model.inputs;
    const from = list.find((i) => i.key === fromKey), to = list.find((i) => i.key === toKey);
    if (!from || !to) return;
    list.splice(list.indexOf(from), 1);
    list.splice(list.indexOf(to), 0, from);
    if ((rc.model.sections || []).length) from.section = to.section;
    this._rcChanged();
  }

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
