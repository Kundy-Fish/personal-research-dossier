# V2 Round 1 independent check (BOT)

**Date:** Saturday 28 Nov 2026, ~11:04–11:08 AM (Asia/Hong_Kong)  
**Tree checked:** a copy at `/tmp/demo-v2-verify` (original `/workspace/personal-research-dossier/demo-v2/` was not edited; mtimes of `api.py` / `ROUND1-REPORT.md` unchanged).  
**How:** README install in that copy (`python3 -m venv`, `pip install -e '.[dev]'`, `npm ci`, `npm run build`); `pytest -q`; `cd web && npm test`; `bash scripts/smoke.sh` (port 8799); HTTP walkthrough against `prd-demo-v2 serve --pack /tmp/prd-v2-verify-pack --port 18888 --offline` with isolated `PRD_DEMO_V2_CONFIG_DIR` / `PRD_DEMO_V2_CACHE_DIR`. The built UI at `/` was fetched over HTTP. Live WebGL/canvas paint was not confirmed in a headed browser (same environment limitation GPT reported). Figure crops were inspected as PNGs extracted from the fixture PDF.  
**Model path:** Ollama was not running. `--offline` used the labelled extractive fallback. Real `qwen2.5:14b` was not tested.  
**Server:** stopped after the check. Ports 8787 and 8788 were already in use (V1 / an existing V2 process) and were not touched.

**Fixtures used**

| Role | File / record | Title (as shown) |
| --- | --- | --- |
| Seed B–D (+1) | seed `SRC-0001`…`SRC-0004` | MMLU (2021), HELM (2022), Oren et al. 2023, Golchin & Surdeanu 2023 (no stored PDFs) |
| Paper A | `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` | *Paraphrase-Robust Contamination Audits for Multiple-Choice LLM Benchmarks* (Okafor & Velasquez, 2025) → filed as `SRC-0005` |
| Paper E | `fixtures/pdfs/paper-e-soil-moisture-tomato.pdf` | *Soil Moisture Thresholds for Root Elongation in Raised-Bed Tomato Cultivation* (Brightwater & Oduya, 2024) → filed casual, then promoted as `SRC-0006` |
| Negatives | `negative-scanned-no-text.pdf`, `negative-corrupt.pdf`, `negative-not-a-pdf.txt` | clear errors (see below) |

**Automated tests (copy):** pytest **19/19**, vitest **9/9** (3 files), TypeScript production build clean, `scripts/smoke.sh` **SMOKE OK**.

**First-pass bar used here:** no Fail on the V2 brief’s acceptance snapshot; at most a small number of Partials; must-fix only for defects that break a stated V2 feature on the advertised fixture. **This check: Pass on inherited constraints and on most V2 layout/feature items; Partial on supporting expanded images (figure crops). One must-fix.**

---

## Verdict against the V2 brief

### Inherited constraints — **Pass**

- **Local-first:** Pack folder is the system of record. Filing Paper A wrote `/tmp/prd-v2-verify-pack/sources/SRC-0005.md`, a PDF copy under `sources/files/SRC-0005/`, `evidence/EV-0001.md`, relations, and a changelog line. Config lived outside the pack at `/tmp/prd-v2-verify-config/config.yaml` (no secrets). The agent bound only `127.0.0.1:18888`. No `localStorage` / `sessionStorage` in the web source. Unfiled jobs stay in memory until filed (same as V1).
- **Offline summarization, no keys, no cloud:** Health reported `provider: offline`, “No model was called.” Card provenance was `offline-extractive`. `PUT /api/settings` with `remote_endpoint=https://example.com/v1` returned 400 `remote_stub`. Non-loopback `ollama_url=http://8.8.8.8:11434` was rejected. Default Ollama URL is loopback-only.
- **Pack format reused:** schema 0.1.0 Markdown/YAML pack; V1 `demo/` was not touched.
- **English:** README, report, UI copy, and this check’s payloads are in English.

### Left side: at most two panels, 3D citation network — **Pass**

`Studio.tsx` renders exactly two left panels: `LiteratureList` (library + unfiled inbox + casual as a nested subsection, not a third panel) and a “Citation network” panel wrapping `CitationGraph`. The 3D graph is on the left, not the right. Seed graph: 4 nodes / 6 edges, each with `x,y,z`. After filing Paper A: 5 nodes / 10 edges, including `SRC-0005`.

Idle motion is clock-based (`THREE.Clock.getElapsedTime` + `requestAnimationFrame`): continuous yaw plus per-node bob, with `OrbitControls.autoRotate = false` so motion is not pointer-driven. Unit tests in `graphIdle.test.ts` pass; the production bundle contains `requestAnimationFrame` and `getElapsedTime`. Orbit / zoom / pan and click-to-select are implemented. Brief-listed **hover** highlighting is not implemented on the 3D canvas (should-fix). The scene remounts when `selectedId` changes (already noted by GPT). There is no WebGL fallback. Live canvas paint was not confirmed in this environment.

### Right side: cooler, more premium palette — **Pass**

V2 CSS is a dark navy/ice scheme (`--bg: #07090f`, `--panel: #101826`, teal accent `#7eb8b4`, gold `#d4b07a` reserved for quotes and selection). V1 was a light paper/gray UI (`--bg: #f6f5f1`, blue `#3355cc`). This is a clear cooler redesign. Aesthetic judgment was not reviewed in a live headed browser.

Right-side content for a selected paper: three-point roadmap, provenance/traceability graph, clickable locators, figure/page images (when a PDF is stored), golden quotes, and the push-deferred note. V1 Layer 2/3 tabs are de-emphasized in the UI; the APIs remain (allowed deviation).

### Golden quotes on the page; no daily push — **Pass**

Paper A and seed `SRC-0001` each return three quotes plus `push_note`: “Golden quotes stay on this page by design. Daily push and email are deferred until a later mobile app.” Health has `push.enabled: false` and the same note. Settings copy says “Daily push and email are not available in V2.” `Quotes.tsx` renders quotes and the note without a click. `/api/digest`, `/api/digest/preview`, `/api/digest/send`, and `/api/mail/send` all 404. After ingest + file, the pack had no `.eml` and `exports/digests/` was empty (aside from a seed `.gitkeep`). Mailpit/SMTP are not required. There is no `digest.py` / `mailer.py` source in V2 (leftover `.pyc` files exist only in the *original* tree’s `__pycache__`; unused `Pack.log_digest` and a stale seed-pack README line remain — should-fix cleanup, not a send path).

### Three-point summary as a roadmap, plus provenance / traceability — **Partial**

**What works.** Ingest of Paper A (multipart drag-and-drop API and later absolute-path ingest) produced a ready card in well under a second on the offline path, with three labelled points in order:

| Point | Words | Locator | Traces | Figures attached |
| --- | ---: | --- | --- | --- |
| Methodology | 50 | pp. 1–2 | p. 1, p. 2 | none |
| Explanation | 54 | pp. 3–6 | p. 3–p. 6 | Figure 1 and Figure 2 (page 4) |
| Overall novelty | 51 | p. 1 | p. 1 | none |

Texts are paper-specific (paraphrase-robust contamination audit), not a generic template. Provenance is labelled `offline-extractive`. The provenance graph had 25 nodes / 30 edges (3 points, 2 figures, 6 pages, 9 sentences, 4 related sources). Page 1 and figure endpoints return valid `image/png`. `Roadmap.tsx` is a numbered vertical rail/flow with clickable trace buttons, not a flat list. Path re-ingest of the same PDF returned `duplicate` pointing at `SRC-0005`. Empty/invalid ingest JSON returns 400 (V1’s 500 on empty body is fixed).

**The Partial.** Extracted “expanded images” for Paper A — the fixture GPT’s report tells reviewers to drop in order to see figures — are **caption-only strips**, not the chart or the pipeline:

- Figure 1: 1046×64 px, caption text only (“Figure 1: Paraphrase gap…”).
- Figure 2: 1046×88 px, the caption plus a sliver of the box bottoms.

The full page-4 render (952×1348) clearly contains the bar chart (2.1…11.4 point gaps) and the Rewrite → Filter → Score → Aggregate pipeline. `_figure_top` in `figures.py` takes `max(..., prev.y1 + 4, cap.y0 - 320)`, so a text block just above the caption (tick labels / leftover words) pulls the crop down to the caption band. Clicking a figure in the roadmap or in the source modal still shows that broken crop (`PageViewer` prefers `figureId` over the page render). Clicking a page locator (`p. 4`) does open the real page, so traceability is not completely lost. Seed records (no PDF) have no locators and therefore **do not** show the roadmap’s honest “no source PDF” placeholder (`showPlaceholder` requires a locator or traces). Live API provenance for `SRC-0001` uses synthesized summary sentences, not the `kind: record` placeholder that `test_seed_provenance_uses_record_placeholder` checks with `doc=None`. GPT’s report overstates both of those seed behaviours.

### Bottom identity line — **Pass** (residual)

Seed: “You are an expert in LLM evaluation, focused on benchmarks.” (`library: 4`). CSS keeps it to one line (`white-space: nowrap; text-overflow: ellipsis`). Filing Paper A bumped `library` to 5; filing Paper E as casual left the text and library count unchanged (correct: casual is excluded); promoting E to the library bumped `library` to 6. The spoken sentence did not change in those steps, because:

1. Identity ranks `topic/*` counts; seed + Paper A still dominate (`llm-eval` 5, `benchmark` 3, `benchmark-leakage` 3). Ties are alphabetical, so “benchmarks” wins over “benchmark leakage” (GPT already noted this).
2. Topic tags are copied only from similar library papers (`_topic_tags`, similarity ≥ 1.5× threshold). Paper E was first filed as casual (no topic tags) and **promote does not retag**, so `SRC-0006` has only `source-type/paper` and `shelf/library`. A new research direction therefore never contributes a slug. Unit tests do show the line changing when a soil-moisture record is written with explicit topic tags onto an empty pack.

The line is recomputed and stays one line; the residual is that an off-topic library paper does not yet move the visible wording.

### 3D citation network quality / selection sync — **Pass** (with residuals noted under Left)

Graph is built from pack records and `cites` / `complements` relations. Node click calls `onSelect`, which drives the literature list and the right-hand paper view. Idle animation is implemented and unit-tested; live silky motion and “does not freeze when the pointer leaves” were not visually confirmed here. No hover affordance.

### Run and delivery — **Pass**

`demo-v2/README.md` documents exact install/run steps (port 8788 by default, `--port` override, isolated config dir). `demo-v2/ROUND1-REPORT.md` is present. A clean copy installed and served the built UI at `/` on the same origin as the API. Work is under `demo-v2/` plus this brief; this check did not modify `demo-v2/`.

---

## Bugs (with repro)

1. **Figure crops for Paper A are caption bars, not the figures.**  
   **Must-fix.**  
   Repro (no server required):

   ```bash
   cd /tmp/demo-v2-verify   # or demo-v2 after install
   .venv/bin/python - <<'PY'
   from pathlib import Path
   from prd_demo_v2.ingest import extract_pdf
   from prd_demo_v2.figures import extract_figures, render_page_png
   data = Path("fixtures/pdfs/paper-a-paraphrase-contamination.pdf").read_bytes()
   doc = extract_pdf(data, "a.pdf")
   for f in extract_figures(data, doc.content_hash):
       print(f.label, f.page, f.width, f.height)  # Figure 1 4 1046 64; Figure 2 4 1046 88
   png, w, h = render_page_png(data, 4)
   print("page 4", w, h)  # 952 1348, contains the real chart and pipeline
   PY
   ```

   Against a running agent: ingest Paper A, open the explanation step’s inline figures or click them in the source modal — you get the caption strip. Click the `p. 4` locator instead to see the real page. Likely cause: `prd_demo_v2/figures.py` `_figure_top` uses `max(margin, prev.y1 + 4, cap.y0 - 320)`, so nearby text above the caption collapses the crop. Tests only assert labels, PNG magic, and `width > 40 and height > 40`, so a 64-px-tall crop still passes.

2. **Seed papers with no stored PDF do not show the roadmap placeholder, and live provenance is not the “pack record” graph the unit test describes.**  
   Repro: `GET /api/cards/SRC-0001` on a seeded pack. `has_pdf` is false, every point has `locator: null` and empty `traces` / `figures`. `Roadmap.tsx` sets `showPlaceholder` only when `!has_pdf && (locator || traces.length)`, so the honest empty state is skipped. `provenance_graph` nodes are `paper` / `point` / `sentence` / `source` (13 nodes), not `kind: record`. `test_seed_provenance_uses_record_placeholder` passes only because it calls `provenance_graph(..., doc=None)`; the API builds a `Document` from the filed summary via `doc_for_record`, so those sentences are circular (the summary citing itself).

3. **Promote casual → library does not assign topic tags; off-topic ingest also cannot mint its own slugs.**  
   Repro: ingest `paper-e-soil-moisture-tomato.pdf`, `POST /api/cards/{id}/decision` with `{"shelf":"casual"}`, then `POST /api/records/SRC-0006/promote`. The record tags stay `source-type/paper` and `shelf/library`. `GET /api/identity` still says “You are an expert in LLM evaluation, focused on benchmarks.” even though `library` is 6. `_topic_tags` only copies topic slugs from similar library papers; promote never calls it.

No other functional break was found in the ingest → summary → file → graph → identity → no-email loop. Negatives were clear: scanned PDF `no_extractable_text` (paste title/abstract), corrupt `unreadable_pdf`, non-PDF `not_pdf`.

---

## Must-fix list

- Fix figure cropping so Paper A’s Figure 1 (bar chart) and Figure 2 (pipeline) are captured as supporting expanded images, not caption strips. Prefer falling back to (or deep-linking) the page render when a crop is implausibly short. Tighten tests to assert a minimum crop height / aspect that a real figure would meet, and that the crop is more than the caption text. Point the source modal at the page render when the crop is too thin, or at a repaired crop.

---

## Should-fix (Gemini / round 2)

- Show an honest “no source PDF stored” placeholder on seed records even when locators are missing; do not treat summary-derived sentences as page evidence. Align the unit test with the live `doc_for_record` path, or stop synthesizing a `Document` for records that have no PDF.
- Retag on promote, and derive topic slugs from the paper’s own title/abstract when nothing in the library is similar, so a new direction can move the identity line. Consider preferring more specific tags (`benchmark-leakage`) over generic alphabetic ties (`benchmark` → “benchmarks”).
- Add hover feedback on the 3D citation network (the brief lists hover alongside select / rotate / zoom). Confirm silky idle yaw in a real browser, including when the pointer leaves the panel; add a static fallback if WebGL is unavailable.
- Avoid remounting the WebGL scene on every `selectedId` change (update materials in place).
- Cleanup only, not a behaviour change: unused `Pack.log_digest` / `exports/digests` wording in `fixtures/seed-pack/README.md` still describes daily-refresh `.eml` + `.html` as if they were written; the original `demo-v2/src/prd_demo_v2/__pycache__/` still has leftover `digest.cpython-313.pyc` and `mailer.cpython-313.pyc` with no corresponding `.py`.
- Identity / quality residuals GPT already listed remain valid (bundle ~743 kB, eager Three.js, Ollama path untested on this box, Layer 2/3 hidden, figure-mention matching in source sentences).

---

## Nice-to-have

- Code-split the citation graph so first paint is lighter.
- Switch `scripts/e2e_browser.py` to Playwright if headless Chrome keeps hanging in this environment.
- Optional public-domain PDFs (or typographic page images) for seed records so the right-hand view is visually even with ingested papers.
- A discreet disclosure for V1 Layer 2/3 if reviewers still want that drill-down.

---

## Notes on GPT’s ROUND1-REPORT

Confirmed: two left panels; cooler dark palette in source; quotes + push-deferred note; no digest/email routes; offline ingest of Paper A with 3 quotes and a 25-node provenance graph; identity line; pack writes; tests 19/19 and 9/9; smoke script passes; `--offline` is not written to config; V1 `demo/` untouched.

Overstated or incomplete: (1) “Drop Paper A to see figures” currently shows caption crops, not the drawings on page 4; (2) seed provenance / figure area is not reliably the “stored as pack record” / honest placeholder described — that is only true when `doc is None`; (3) hover on the 3D graph is not implemented; (4) headless Chrome / live canvas paint remains unconfirmed, as reported.
