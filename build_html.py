"""Build the single-file, offline demo from findings.json.

    python build_html.py   ->  Hede_Prototype.html

No CDN, no fonts, no network calls. Double-click and it runs.
"""
import json, os
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Hede — One Employee, One Truth</title>
<style>
  :root{
    --ink:#0F1A2A; --paper:#F7F5F1; --red:#C8102E; --steel:#6B7A8C;
    --line:#DCD5C8; --good:#1F6B3F; --goodbg:#E8F3EC; --hot:#FBF1F2;
  }
  *{box-sizing:border-box}
  html,body{margin:0;height:100%}
  body{background:var(--paper);color:var(--ink);font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.45}
  header{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;padding:18px 26px 14px;border-bottom:2px solid var(--ink)}
  .brand h1{margin:0;font-size:22px;letter-spacing:-.3px}
  .brand p{margin:3px 0 0;color:var(--steel);font-size:12px}
  .metrics{display:flex;gap:10px;flex-wrap:wrap;justify-content:flex-end}
  .chip{border:1px solid var(--line);background:#fff;padding:6px 10px;border-radius:2px;font-size:11.5px}
  .chip b{font-size:15px;color:var(--red);margin-right:4px}
  .chip.ok b{color:var(--good)}
  main{display:grid;grid-template-columns:390px 1fr;gap:0;height:calc(100% - 96px)}
  .queue{border-right:1px solid var(--line);overflow:auto;padding:14px 12px}
  .qlabel{font-size:10px;letter-spacing:1.6px;color:var(--steel);padding:0 4px 8px}
  .card{border:1px solid var(--line);border-left:3px solid var(--red);background:#fff;padding:10px 12px;margin-bottom:8px;cursor:pointer}
  .card:hover{border-color:var(--steel)}
  .card.active{border-left-color:var(--ink);box-shadow:0 0 0 1px var(--ink) inset}
  .card.staged{border-left-color:var(--good);background:var(--goodbg)}
  .crow{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
  .score{font-size:20px;font-weight:bold;color:var(--red);line-height:1}
  .card.staged .score{color:var(--good)}
  .ctitle{font-size:12.5px;font-weight:bold;margin:4px 0 2px;line-height:1.25}
  .csys{font-size:10.5px;color:var(--steel)}
  .detail{overflow:auto;padding:18px 26px 26px}
  .dhead{display:flex;align-items:flex-start;gap:18px;border-bottom:1px solid var(--line);padding-bottom:12px}
  .big{font-size:46px;font-weight:bold;line-height:.9;color:var(--red)}
  .dt h2{margin:0 0 3px;font-size:19px;letter-spacing:-.2px}
  .dt p{margin:0;color:var(--steel);font-size:12px}
  .body{margin:0;font-size:13.5px;max-width:760px}
  h3{font-size:10px;letter-spacing:1.6px;color:var(--steel);margin:18px 0 7px;font-weight:bold}
  ul.ev{margin:0;padding-left:16px;max-width:780px}
  ul.ev li{margin-bottom:4px;font-size:12.5px}
  .pills{display:flex;gap:8px;flex-wrap:wrap}
  .pill{background:#fff;border:1px solid var(--line);padding:5px 9px;font-size:11.5px}
  .chain{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
  .node{background:#fff;border:1px solid var(--line);border-top:2px solid var(--red);padding:6px 9px;font-size:11.5px;white-space:nowrap}
  .arrow{color:var(--red);font-size:13px}
  .fix{background:#EDE8DF;border-left:3px solid var(--red);padding:10px 13px;max-width:780px;font-size:13px}
  .calc{display:flex;align-items:flex-end;gap:10px;flex-wrap:wrap;background:#0F1A2A;color:#E8EDF4;padding:12px 14px;max-width:780px}
  .calc label{display:block;font-size:9.5px;letter-spacing:1.2px;color:#8C9AAC;margin-bottom:3px}
  .calc input{width:74px;background:#17263A;border:1px solid #3A4A61;color:#fff;padding:5px 6px;font:inherit;font-size:13px}
  .calcout{font-size:20px;font-weight:bold;color:#fff;margin-left:8px}
  .formula{max-width:780px;margin-top:6px;font-size:11px;color:var(--steel)}
  .actions{display:flex;gap:10px;margin-top:16px;align-items:center}
  button{font:inherit;cursor:pointer;border:1px solid var(--ink);background:var(--ink);color:#fff;padding:9px 16px;border-radius:2px}
  button:hover{background:#1B2B42}
  button.ghost{background:transparent;color:var(--ink)}
  button:disabled{opacity:.45;cursor:default}
  .audit{margin-top:22px;border-top:1px solid var(--line);padding-top:12px}
  .log{font-size:12px;color:var(--steel)}
  .log div{padding:5px 0;border-bottom:1px dotted var(--line)}
  .log b{color:var(--good)}
  .foot{position:fixed;bottom:0;left:0;right:0;background:var(--ink);color:#8C9AAC;font-size:10.5px;padding:6px 26px;display:flex;justify-content:space-between}
  .foot span:last-child{color:#C9D2DE}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>Hede · One Employee, One Truth</h1>
    <p>Read-only reconciliation · deterministic scoring · every correction approved by a steward</p>
  </div>
  <div class="metrics" id="metrics"></div>
</header>

<main>
  <section class="queue">
    <div class="qlabel">STEWARD QUEUE — RANKED BY IMPACT</div>
    <div id="queue"></div>
  </section>

  <section class="detail" id="detail"></section>
</main>

<div class="foot">
  <span id="dsline"></span>
  <span>No network access · no write to any source system · <span id="selfcheck"></span></span>
</div>

<script>
const DATA = __DATA__;
const state = { selected: 0, staged: {}, log: [] };

function esc(s){ return String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
function recompute(S,C,B){ return Math.min(100, Math.floor(S*C*B + 0.5 - 1e-9)); }

function renderMetrics(){
  const m = DATA.metrics;
  const checks = DATA.findings.filter(f => recompute(f.severity,f.confidence,f.blast_radius) === f.impact).length;
  document.getElementById('metrics').innerHTML = [
    `<div class="chip ok"><b>${m.caught}/${m.planted}</b>planted defects recovered</div>`,
    `<div class="chip ok"><b>${m.false_positives}</b>false positives</div>`,
    `<div class="chip"><b>${m.recall_pct}%</b>recall</div>`,
    `<div class="chip"><b>${DATA.findings.length}</b>findings ranked</div>`
  ].join('');
  document.getElementById('selfcheck').textContent = `self-check: ${checks}/${DATA.findings.length} scores reproduce`;
  document.getElementById('dsline').textContent = `${DATA.dataset} · engine run ${DATA.generated}`;
}

function renderQueue(){
  document.getElementById('queue').innerHTML = DATA.findings.map((f,i) => `
    <div class="card ${i===state.selected?'active':''} ${state.staged[f.key]?'staged':''}" onclick="select(${i})">
      <div class="crow"><div class="score">${f.impact}</div><div class="csys">${esc(f.method)}</div></div>
      <div class="ctitle">${esc(f.title)}</div>
      <div class="csys">${esc(f.systems)}</div>
    </div>`).join('');
}

function select(i){ state.selected = i; renderQueue(); renderDetail(); }

function renderDetail(){
  const f = DATA.findings[state.selected];
  const staged = !!state.staged[f.key];
  const calc = recompute(f.severity,f.confidence,f.blast_radius);
  document.getElementById('detail').innerHTML = `
    <div class="dhead">
      <div class="big">${f.impact}</div>
      <div class="dt">
        <h2>${esc(f.title)}</h2>
        <p>${esc(f.systems)} · ${esc(f.rule)}</p>
      </div>
    </div>

    <h3>WHAT IS WRONG</h3>
    <p class="body">${esc(f.detail)}</p>

    <h3>EVIDENCE FROM THE SOURCE RECORDS</h3>
    <ul class="ev">${f.evidence.map(e=>`<li>${esc(e)}</li>`).join('')}</ul>

    <h3>HOW THE IDENTITY WAS ESTABLISHED</h3>
    <div class="pills">
      <div class="pill">method: <b>${esc(f.method)}</b></div>
      <div class="pill">confidence: <b>${f.confidence.toFixed(2)}</b></div>
      <div class="pill">severity base: <b>${f.severity}</b></div>
      <div class="pill">blast radius: <b>${f.blast_radius.toFixed(2)}</b></div>
    </div>

    <h3>BLAST RADIUS — ${f.downstream.length} DOWNSTREAM OBJECTS IF YOU CHANGE THIS</h3>
    <div class="chain">
      ${f.downstream.map((d,i)=>`<div class="node">${esc(d)}</div>` + (i<f.downstream.length-1?'<span class="arrow">→</span>':'')).join('')}
    </div>

    <h3>SUGGESTED CORRECTION</h3>
    <div class="fix">${esc(f.fix)}</div>

    <h3>RECOMPUTE THE SCORE BY HAND</h3>
    <div class="calc">
      <div><label>SEVERITY</label><input id="inS" type="number" value="${f.severity}" oninput="recalc()"></div>
      <div><label>CONFIDENCE</label><input id="inC" type="number" step="0.01" value="${f.confidence.toFixed(2)}" oninput="recalc()"></div>
      <div><label>BLAST RADIUS</label><input id="inB" type="number" step="0.01" value="${f.blast_radius.toFixed(2)}" oninput="recalc()"></div>
      <div class="calcout">= <span id="out">${calc}</span></div>
    </div>
    <p class="formula">Impact = min(100, round(Severity × Confidence × BlastRadius)). Change any input and the number moves exactly as the engine's did.</p>

    <div class="actions">
      <button onclick="approve('${f.key}')" ${staged?'disabled':''}>${staged?'Staged — awaiting write':'Stage correction for approval'}</button>
      <button class="ghost" onclick="select(0)">Reset view</button>
      <span class="csys" id="msg">${staged?'Staged only. Nothing was written to a source system.':''}</span>
    </div>

    <div class="audit">
      <h3>APPROVAL LOG</h3>
      <div class="log" id="log"></div>
    </div>`;
  renderLog();
}

function recalc(){
  const S=+document.getElementById('inS').value, C=+document.getElementById('inC').value, B=+document.getElementById('inB').value;
  document.getElementById('out').textContent = recompute(S,C,B);
}

function approve(key){
  const f = DATA.findings.find(x=>x.key===key);
  state.staged[key] = true;
  const t = new Date().toLocaleTimeString();
  state.log.unshift(`${t} — ${key} staged · impact ${f.impact} · approved by steward (demo) · no write issued`);
  renderQueue(); renderDetail();
}

function renderLog(){
  const el = document.getElementById('log');
  if(!el) return;
  el.innerHTML = state.log.length
    ? state.log.map(l=>`<div><b>STAGED</b> · ${esc(l)}</div>`).join('')
    : '<div>No approvals yet. Nothing is applied without one.</div>';
}

renderMetrics(); renderQueue(); renderDetail();
</script>
</body>
</html>
"""


def main():
    with open(os.path.join(BASE, "findings.json"), encoding="utf-8") as f:
        data = json.load(f)
    out = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    path = os.path.join(BASE, "Hede_Prototype.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"Wrote {path} ({len(out)/1024:.0f} KB, self-contained, no network calls)")


if __name__ == "__main__":
    main()

