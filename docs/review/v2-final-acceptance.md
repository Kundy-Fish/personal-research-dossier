# Final acceptance: Personal Research Dossier demo V2 (round 2)

**Verdict: ACCEPT WITH NOTES**

**Date:** Saturday 28 Nov 2026, ~11:28–11:30 AM (Asia/Hong_Kong)  
**Reviewer:** BOT, independent re-check on a fresh copy.  
**Tree checked:** `/tmp/demo-v2-accept` (venv / `node_modules` / `__pycache__` excluded from the copy). The original `/workspace/personal-research-dossier/demo-v2/` was not edited (mtimes of `figures.py` and `ROUND2-REPORT.md` unchanged).  
**Inputs:** `demo-v2/ROUND2-REPORT.md`, `docs/review/v2-round1-bot-check.md`, `docs/demo-v2-brief.md`, and the round-1 visual review screenshots in `/workspace/v2-demo-review-screenshots/` (caption-strip figures, seed “0”s / missing placeholder, clipped literature list). Diff against `/workspace/demo-v2-round1-snapshot.tgz` (unpacked only to `/tmp/demo-v2-round1-snap`, not over the original).  
**How:** README install in the copy (`python3 -m venv`, `pip install -e '.[dev]'`, `npm ci`, `npm test`, `npm run build`); `pytest -q`; `bash scripts/smoke.sh` (port 8799); HTTP walkthrough on `prd-demo-v2 serve --pack /tmp/prd-v2-accept-pack --port 18889 --offline` (`127.0.0.1` only) with isolated `PRD_DEMO_V2_CONFIG_DIR` / `PRD_DEMO_V2_CACHE_DIR`. Paper A / Paper E figure crops were extracted and visually inspected as PNGs. Live headed WebGL click-to-select was not re-run (same environment limitation as rounds 1–2). The acceptance server was stopped afterwards. Ports 8787 / 8788 were already in use and were not touched.

**Fixtures:** seed `SRC-0001`…`SRC-0004`; Paper A `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` → filed as `SRC-0005`; Paper E `paper-e-soil-moisture-tomato.pdf` → casual, then promoted as `SRC-0006`; the three negative fixtures.

---

## Test counts (this check, clean copy)

| Suite | Result |
| --- | --- |
| `.venv/bin/pytest -q` | **25 passed, 0 failed** (19 round-1 + 6 new / tightened) |
| `cd web && npm test` | **17 passed, 0 failed** (4 files; vitest 4.1.12) |
| `cd web && npm run build` | clean (`tsc -b && vite build`; bundle 746.88 kB JS, 12.29 kB CSS) |
| `bash scripts/smoke.sh` | **SMOKE OK** (port 8799; seed identity already “focused on benchmark leakage”) |
| HTTP acceptance loop | **39 / 39 checks passed** |

`npm audit` on the copy: **0 vulnerabilities**.

No source regressions versus the round-1 snapshot: no tracked source files were removed. New files match the round-2 report (`ROUND2-REPORT.md`, `web/src/graphSupport.ts`, `web/src/graphSupport.test.tsx`). Changed files are the ones Gemini listed (figures, identity, provenance, API, pack comments, seed README / vocabulary, Roadmap / ProvenanceGraph / CitationGraph / LiteratureList / styles / tests). Leftover `digest.cpython-313.pyc` / `mailer.cpython-313.pyc` are gone from the original tree’s `__pycache__`.

---

## Per-requirement status (V2 brief)

| Item | Status | Notes from this re-run |
| --- | --- | --- |
| **I1** Local-first pack storage | **Pass** | Filing Paper A wrote `sources/SRC-0005.md`, a PDF copy, `EV-0001`, relations, and a changelog line under `/tmp/prd-v2-accept-pack`. Config stayed at `/tmp/prd-v2-accept-config/config.yaml` (no secrets). Bind is `127.0.0.1:18889` only. No `localStorage`. |
| **I2** Offline summarization; no keys / cloud | **Pass** | Health `provider: offline`, “No model was called.” Card provenance `offline-extractive`. Remote endpoint 400 `remote_stub`. Non-loopback `ollama_url` rejected. |
| **I3** Reuse V1 pack format; V1 `demo/` untouched | **Pass** | Schema 0.1.0 Markdown/YAML. This check did not modify `demo/` or `demo-v2/`. |
| **I4** English | **Pass** | README, reports, UI copy, and payloads are in English. |
| **L1** Left: at most two panels | **Pass** | Literature list (inbox + casual nested) and citation network only. Absolute-path ingest is behind a closed `<details>`. `.lit-scroll` is `flex: 1; min-height: 0; overflow-y: auto`. |
| **L2** 3D citation network on the left, idle animation | **Pass** | Seed graph 4 nodes / 6 edges, each with `x,y,z`. After Paper A: 5/10; after promoting Paper E: 6/10, including `SRC-0006`. Idle yaw/bob is still clock-based and unit-tested. Live silky motion was confirmed in the earlier visual review and was not intentionally changed. |
| **L3** Hover / select / rotate / zoom | **Pass** (code + tests) | Hover highlight, larger pick spheres, drag-vs-click, in-place selection (scene effect depends on a data fingerprint, not `selectedId`). WebGL fallback is a clickable list (`data-fallback="webgl"`). **Live WebGL click-to-select was not re-confirmed in a headed browser in this acceptance** (honest residual; see notes). |
| **L4** Right side cooler / premium palette | **Pass** | Dark navy/ice scheme unchanged in spirit from round 1 (`#07090f`, teal `#7eb8b4`, gold for quotes). Not re-screenshotted here. |
| **L5** Bottom identity line, one line, updates | **Pass** | Seed: “You are an expert in LLM evaluation, focused on **benchmark leakage**.” Filing Paper A: same sentence, `library: 5`. Casual Paper E: text unchanged, `casual: 1`. Promote E: “You are an expert in LLM evaluation, focused on benchmark leakage, **also exploring soil moisture.**” (`library: 6`; tags `topic/soil-moisture`, `topic/horticulture`). CSS keeps it one line with more padding than round 1. |
| **F1** Golden quotes on the page; no daily push | **Pass** | Quotes + `push_note` (“…deferred until a later mobile app”) on seed and ingested cards. Health `push.enabled: false`. `/api/digest`, `/api/digest/preview`, `/api/digest/send`, `/api/mail/send` all 404. No `.eml` and no files written under `exports/digests/` (aside from the reserved `.gitkeep`). Seed README now states the folder is unused in V2. Mailpit/SMTP not required. |
| **F2** Roadmap + provenance; clickable traces; real images or honest placeholder | **Pass** | Paper A: Methodology 50 words (`pp. 1–2`), Explanation 54 (`pp. 3–6`, Figures 1–2), Novelty 51 (`p. 1`). Provenance 25 nodes / 30 edges. Seed cards use `kind: record` (UI label “Pack record”), **no** `sentence` / `page` nodes, and a “No source PDF is stored…” banner even when locators are empty. Roadmap `list-style: none` (no stray `0`). **Figure crops are real figures, not caption strips** — see sizes below. |
| **F3** Graph from pack records; selection sync | **Pass** | Built from pack relations. Click-to-select is implemented and unit-tested (including fallback). Live WebGL sync not re-probed here. |
| **Run / delivery** | **Pass** | README install on a clean copy served the built UI at `/` on the same origin. `ROUND2-REPORT.md` is present and accurate on the items re-checked. |

### Paper A / Paper E figure sizes (must-fix, visually confirmed)

Extracted at zoom 2 from the fixture PDFs in this copy; `thin=False` / `prefer_page=False`. PNGs were opened and show the actual drawings:

| Figure | Size (px) | What the crop contains |
| --- | --- | --- |
| Paper A Figure 1 | **1046×460** (was 1046×64 in round 1) | Bar chart of paraphrase gap by model scale (2.1…11.4) plus caption |
| Paper A Figure 2 | **1046×166** (was 1046×88) | Rewrite → Filter → Score → Aggregate pipeline plus caption |
| Paper E Figure 1 | **1046×342** | Line chart of root elongation vs soil moisture (15%…35%) plus caption |

The same sizes came back from `GET /api/cards/{job}/figures/…` after ingest and from the filed `SRC-0005` record. Page 4 of Paper A still renders at 952×1348 and still contains both figures.

---

## Feedback items (fixed or honestly declined)

| # | Item (source) | This check |
| --- | --- | --- |
| 1 | Paper A figure crops are caption bars (bot-check must-fix; visual shots 07 vs 08) | **Fixed.** Exact sizes above; crops visually show the chart and pipeline. Thin-crop detector and page-render fallback remain in the UI if a future PDF still crops badly. Tests now require a real minimum height / aspect. |
| 2 | Seed cards: honest no-PDF placeholder; no summary-as-page-evidence; no stray “0” (bot-check should-fix 1; visual review) | **Fixed.** `GET /api/cards/SRC-0001`…`0004`: `has_pdf: false`, provenance kinds are paper / point / record / source only (no sentence/page). Roadmap shows the placeholder. `list-style: none` on the roadmap. |
| 3 | Retag on promote; mint slugs from title/abstract; prefer specific tags (bot-check should-fix 2) | **Fixed.** Seed line is “benchmark leakage”, not “benchmarks”. Promoting Paper E adds `topic/soil-moisture` and `topic/horticulture` and changes the spoken line to include “also exploring soil moisture.” Casual filing does not move it. |
| 4 | 3D hover, WebGL fallback, no remount on selection, more reliable click (bot-check should-fix 3–4; visual review of click-to-select) | **Fixed in code and unit tests.** Hover, pick radius 0.32, fingerprint-based scene, fallback list. **Live headed-browser click-to-select / hover not re-confirmed here** — accepted as an honest decline (see notes). |
| 5 | Tuck the path field; literature list must scroll (visual review shots 01–02) | **Fixed in source.** Path ingest is a closed `<details>`; list container scrolls. Not re-screenshotted in this acceptance. |
| 6 | Provenance labels, identity room, inline figure framing (visual review shots 01, 09, 10) | **Fixed in source.** Pack-record label, taller SVG, identity `min-height: 3.25em`. |
| 7 | Leftover digest / mailer wording and `.pyc` (bot-check should-fix cleanup) | **Fixed.** Seed README and vocabulary no longer describe daily-refresh email as if it were written. Leftover `.pyc` files are gone. Unused `Pack.log_digest` is kept on purpose for pack-format compatibility (honest, acceptable). |
| 8 | Code-split Three.js, Playwright rewrite of `e2e_browser.py`, seed PDFs / typographic pages, Layer 2/3 disclosure (nice-to-have) | **Honestly declined**, as reported. Bundle is still ~747 kB. |
| 9 | Live-test real Ollama | **Declined, accepted.** No model on this box; `--offline` used throughout. |

---

## Remaining issues (notes, not blockers)

- Real Ollama (`qwen2.5:14b` or similar) is still untested on this box. The offline extractive path works and is honestly labelled.
- Live WebGL click-to-select and hover should be clicked once on a real desktop (the earlier visual review found a click-grid miss; the hit-testing fix is in code and tests, but was not re-probed in a headed browser here). Idle animation was already seen to be silky and was not changed.
- Production JS bundle remains large (~747 kB) because Three.js is included eagerly.
- Playwright E2E, Reveal-in-folder, and Windows/macOS were not exercised.
- Seed records still have no stored PDFs (honest placeholder, not invented artwork). Optional public-domain PDFs remain a later nicety.
- `Pack.log_digest` and an empty reserved `exports/digests/` directory remain in the pack skeleton; V2 does not write email.

None of these reopen a V2 brief requirement or the must-fix.

---

## Commit set

A GitHub-ready file list is at `/tmp/demo-v2-commit-files.txt`.

- **79 files** under `demo-v2/`.
- **No file is larger than 1 MB.** Combined size of the commit set is about 466 KiB.
- Excluded: `.venv`, `node_modules`, `web/dist`, `__pycache__`, `.pytest_cache`, `*.egg-info`, `*.tsbuildinfo`, secrets, and generated packs.

This acceptance write-up (`docs/review/v2-final-acceptance.md`) and the brief / round-1 bot-check live under `docs/` and are not in that `demo-v2/` list; upload them separately if the docs tree is part of the same commit.

## Live UI recheck (after this report)

A headed browser pass on `http://127.0.0.1:8788` after round 2 confirmed the must-fix and the previously unverified WebGL click-to-select:

- Paper A Figure 1 is the page-4 bar chart; Figure 2 is the Rewrite → Filter → Score → Aggregate pipeline. Clicking either, or `p. 4`, opens the source-viewer modal on the real page/figure.
- Clicking a non-MMLU node in the 3D network changed the right-hand paper (SRC-0001 → SRC-0003) and updated the list highlight.
- Idle animation remains smooth. Hover cursor changes to pointer; a pale hover highlight was not clearly photographed.
- Seed identity reads “You are an expert in LLM evaluation, focused on benchmark leakage.” Seed records show the no-PDF placeholder and no stray “0”.
- Remaining minor visual notes: the full-width identity footer can sit over the provenance legend at some viewport heights; after ingest, a fifth literature row is clipped until the list is scrolled; an unfiled Inbox paper is not added to the citation graph (likely intentional).
