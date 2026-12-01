# Hede — One Employee, One Truth · working prototype

A read-only reconciliation engine with a steward workspace, built to be demonstrated on a laptop
with no network, no install and no database.

**Run it locally:** double-click `index.html`, or run `run_demo.ps1` to rebuild first.
**Run it online:** `https://hedephilip.github.io/hede-one-employee-one-truth/` — same file, no server, no backend. See *Turn on the live link* below; until that switch is flipped, use the local file.

---

## Turn on the live link (one time, about 30 seconds)

The repository is complete and public, but GitHub does not serve `index.html` as a web page until Pages is enabled once:

1. Open <https://github.com/hedephilip/hede-one-employee-one-truth/settings/pages>
2. **Source:** Deploy from a branch
3. **Branch:** `main`, folder `/ (root)` → **Save**
4. Wait about a minute, then open <https://hedephilip.github.io/hede-one-employee-one-truth/>

Nothing else is required. The page has no backend, no build step and no external requests, so what loads is byte-for-byte the file in this repository.

---

## What runs today

| Layer | Status | Where |
|---|---|---|
| Deterministic identity resolution | working | `engine.py` — normalise, anchor match, name fallback, confidence |
| Contradiction detection (5 rules) | working | `engine.py` — badge, payroll, orphan payee, cost centre, role code |
| Impact scoring | working | `engine.py` — `impact = min(100, round(S × C × B))` |
| Blast-radius traversal | working | `engine.py` — dependency map, downstream object list |
| Steward queue and approval | working | `Hede_Prototype.html` — rank, evidence, stage, audit log |
| Benchmark harness | working | `engine.py run` — recall and false positives against planted truth |

## What is simulated

The dataset is synthetic: 5 employees, 5 planted defects, 5 clean records. It is **not** Emirates
data and does not claim to be. The Oracle HCM and SAP Payroll connectors are described in the
solution note but are not in this build — the engine reads CSV files that stand in for them.

That distinction is deliberate and is stated on screen: `synthetic demo dataset (Hede)`.

---

## The 60-second demo path

1. **Open.** Header shows 5/5 planted defects, 0 false positives, 100% recall, 5 findings ranked.
2. **Click the top card — impact 99.** "Terminated employee holds an active access pass." Point at the
   evidence line: swipe `2026-11-28` after termination `2026-03-14`.
3. **Scroll to blast radius.** Five downstream objects, named, before anything is changed.
4. **Change a number.** Type `0.90` into confidence and watch the score fall — the arithmetic is the
   same arithmetic a steward can do on paper.
5. **Press "Stage correction".** The card turns green, the approval log records the steward and the
   time, and nothing is written. That is the whole trust claim, demonstrated in one click.

## What a judge can verify without you

- `python engine.py run` prints recall and false positives against the planted truth.
- `findings.json` holds every score with its three inputs.
- The page has zero external references: no CDN, no font, no API. Search the file for `http`.
- Staged corrections never touch `data/*.csv`; the audit log is the only state that changes.

## Files

```
engine.py            deterministic engine + dataset generator (stdlib only)
build_html.py        injects the run into a single-file page
Hede_Prototype.html  the demo — self-contained, 13 KB, opens offline
findings.json        the last run, with inputs and scores
data/                synthetic source systems + ground_truth.csv
run_demo.ps1         rebuild and open in one step
```

## Limits, stated plainly

- Reads CSV, not Oracle or SAP. The connector layer is pilot work.
- Five rules, not fifty. They cover the five classes in the solution note.
- No persistence beyond the browser session, by design — a demo that writes is a demo that breaks.
