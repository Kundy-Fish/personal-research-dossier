# Demo V2 — Round 2 report (Gemini)

Second-pass revision under `demo-v2/` only. V1 in `demo/` was not modified. The round-1 snapshot at `/workspace/demo-v2-round1-snapshot.tgz` was not overwritten. No git commit.

## 1. Feedback applied

### Must-fix — Paper A figure crops are caption strips
**Source:** `docs/review/v2-round1-bot-check.md` (Bugs §1 / Must-fix list); live screenshot `07-after-ingest-summary-figures.png` (thin caption bars) vs `08-locator-modal-page-4-figures.png` (real page-4 chart and pipeline).

**Cause:** `_figure_top` in `figures.py` used `max(..., prev.y1 + 4, cap.y0 - 320)`, so tick labels, legend text and in-figure words immediately above the caption pulled the crop down onto the caption band (Figure 1 1046×64, Figure 2 1046×88).

**Change:**
- `src/prd_demo_v2/figures.py` — `_figure_top` now treats short labels / in-figure words as annotations, uses vector drawings (and images) to find the real graphic top, and stops at the previous caption or a section heading / body paragraph. `is_implausible_crop()` flags caption-like strips (height &lt; 120 px at zoom 2, or height/width &lt; 0.10, or no taller than twice the caption). Thin crops are marked `thin` / `prefer_page` on figure meta so the UI can deep-link the page render. Figure cache directory bumped to `figures-v2` so round-1 caption strips are not reused.
- `web/src/Roadmap.tsx`, `ProvenanceGraph.tsx`, `api.ts` — if a crop is still marked thin, the inline card and the source modal use the page render, not the strip.

**Result on the advertised fixtures (zoom 2):** Paper A Figure 1 **1046×460** (bar chart), Figure 2 **1046×166** (Rewrite → Filter → Score → Aggregate pipeline); Paper E Figure 1 **1046×342** (line chart). All `thin=False`.

**Tests:** tightened `test_paper_a_figures_extracted_from_captions` (min height / aspect, more than a caption); added `test_implausible_crop_rejects_caption_strips`, `test_paper_e_figure_is_more_than_the_caption`; frontend test that a thin figure opens `/pages/{n}` and does not pass `figureId`.

### Should-fix 1 — Honest “no source PDF stored” placeholder; no summary-as-page-evidence
**Source:** bot-check Bugs §2 / Should-fix bullet 1; live screenshots of SRC-0001 (no placeholder, “Source sentence” soup, stray “0”s).

**Change:**
- `api.py` `enrich_card` and `provenance.py` — a `Document` synthesised from a filed summary (`source == "record"` or `n_pages == 0`) is no longer used as page evidence. Seed cards now get `kind: record` nodes (`stored_as`) instead of circular summary sentences.
- `Roadmap.tsx` — shows a single “No source PDF is stored for this record…” banner whenever `has_pdf` is false, even if locators / traces are empty.
- The stray “0” under each seed summary point was the browser `::marker` of an `<ol>` whose `li`s were `display: grid` (list counters stuck at 0). `.roadmap` / `.road-step` now have `list-style: none`. Conditional renders no longer use `value && <elm>` with a possibly-zero page number.

**Tests:** `test_seed_provenance_uses_record_placeholder` now also asserts no `sentence` / `page` nodes; new `test_seed_card_provenance_is_record_not_summary_sentences` goes through the live `GET /api/cards/SRC-0001` path; frontend test for the placeholder and no stray `0`.

### Should-fix 2 — Retag on promote; mint slugs from title/abstract; prefer specific tags
**Source:** bot-check Bugs §3 / Should-fix bullet 2.

**Change:**
- `api.py` `_topic_tags` — if nothing in the library is similar enough to copy `topic/*` tags from, mint slugs from the paper’s own title/abstract (`identity.derive_topic_slugs`). Promote already called `_topic_tags`; it now actually receives slugs for an off-topic paper (Paper E → `topic/soil-moisture`, `topic/horticulture`).
- `identity.py` — ties are broken by specificity (hyphenated refinements beat a generic alphabetic neighbour), so the seed line is “focused on **benchmark leakage**”, not “benchmarks”. A distinct new direction that is not in the top two slugs is appended as “, also exploring …”, so promoting Paper E onto the seed library moves the spoken line while staying one line.

**Tests:** `test_derive_topic_slugs_from_title_and_abstract`, `test_identity_prefers_specific_tags_over_alphabetic_ties`, `test_promote_retags_offtopic_paper_and_moves_identity` (ingest E → casual → promote; tags appear; identity text changes and mentions soil moisture / horticulture).

### Should-fix 3 — 3D hover, WebGL fallback, no remount, click-to-select
**Source:** bot-check Left-side residuals / Should-fix bullets 3–4; live review (idle animation visible and silky; a click grid never moved the right-hand paper off MMLU).

**Change:** `CitationGraph.tsx` + new `graphSupport.ts`
- Hover highlight, cursor, and a slight scale-up.
- Invisible pick spheres (`PICK_RADIUS = 0.32`, vs visible 0.13) and `setSize(w, h, true)` so hit-testing matches the visible canvas. Clicks that were part of an orbit drag are ignored.
- Scene effect depends on a data fingerprint, **not** `selectedId`; highlight is updated in place.
- If WebGL is unavailable, a static clickable list of the same papers is shown instead of a blank panel.

Idle yaw / bob is unchanged (clock-based, already unit-tested; live review already confirmed silky motion).

**Tests:** fingerprint stability, NDC helper, fallback click-to-select (`data-fallback="webgl"` in jsdom). Live WebGL click-to-select was not re-confirmed in a headed browser on this box (see Declined).

### Should-fix 4 — Literature panel: tuck the path field; list must scroll
**Source:** parent brief / live screenshots `01-home-viewport.png`, `02-home-fullpage.png` (visible `/absolute/path/paper.pdf` field; SRC-0004 clipped).

**Change:** `LiteratureList.tsx` — absolute-path ingest is behind a closed `<details>` (“Open from a local path”). `.lit-scroll` is `flex: 1; min-height: 0; overflow-y: auto`. The left column’s first row is slightly taller (`minmax(200px, 44%)`) now that the path form is tucked away, so four seed items can sit in the list without being clipped.

**Tests:** path field lives in a closed `<details>`; all four library rows render in the scroll container.

### Should-fix 5 — Provenance labels, stray “0”, inline figures, identity room
**Source:** parent brief / live screenshots `01`, `09`, `10`.

**Change:**
- `ProvenanceGraph.tsx` — shorter labels, no repeated “Source sentence” text, collision hiding, tooltips, taller SVG (320 px), staggered evidence-row layout in `provenance.py`. Pack-record nodes are labelled “Pack record”.
- Stray “0” — see Should-fix 1 (list markers).
- Inline figure cards — `object-fit: contain`, max-height, white background; thin crops fall back to the page render (the locator modal already showed page 4 well).
- `.identity` — more padding (16–18 px), 16 px type, `min-height: 3.25em`, flex-centered.

**Tests:** pack-record graph has no “Source sentence” labels; identity bar keeps class `identity`.

### Should-fix 6 — Cleanup of leftover digest / mailer wording and pyc
**Source:** bot-check Should-fix cleanup bullet.

**Change:**
- Deleted leftover `src/prd_demo_v2/__pycache__/digest.cpython-313.pyc` and `mailer.cpython-313.pyc` (no corresponding `.py` in V2).
- `fixtures/seed-pack/README.md` — no longer describes daily-refresh `.eml` + `.html` as if they were written; notes that `exports/digests/` is reserved and unused in V2.
- `fixtures/seed-pack/tags/vocabulary.yaml` — shelf note no longer mentions a daily refresh.
- `Pack.log_digest` is unchanged (unused, not a send path) and now documents that V2 does not write daily-refresh email.

## 2. Declined (with reasons)

- **Live headed-browser confirmation of WebGL click-to-select / hover.** This environment’s headless Chrome was already reported as hanging (dbus/UPower); this pass has no browser/desktop subagent. Hit-testing was fixed in code and covered by unit tests plus a clickable WebGL-fallback test. Silky idle motion was already confirmed in the live review and was not changed. A reviewer should click a node once on their own PC to confirm selection sync in WebGL.
- **Nice-to-have items** from the bot-check (code-split Three.js ~747 kB bundle, Playwright rewrite of `e2e_browser.py`, optional public-domain PDFs / typographic pages for seed records, Layer 2/3 disclosure). Out of the should-fix list; left for a later pass.
- **Real Ollama path.** No local model was running on this box (`--offline` used throughout). Same residual as round 1.
- **Removing `Pack.log_digest`.** Unused, but kept for pack-format compatibility rather than deleting a pack API in a UI/revision pass.

## 3. New and tightened tests

**Backend (pytest)**
- Tightened: `test_paper_a_figures_extracted_from_captions`, `test_seed_provenance_uses_record_placeholder`
- Added: `test_implausible_crop_rejects_caption_strips`, `test_paper_e_figure_is_more_than_the_caption`, `test_seed_card_provenance_is_record_not_summary_sentences`, `test_promote_retags_offtopic_paper_and_moves_identity`, `test_identity_prefers_specific_tags_over_alphabetic_ties`, `test_derive_topic_slugs_from_title_and_abstract`

**Frontend (vitest)**
- Added in `ui.test.tsx`: no-PDF placeholder + no stray 0; thin figure opens the page render; tucked path field + four-item list; pack-record labels; identity bar class.
- Added `graphSupport.test.tsx`: graph fingerprint (no remount on object identity), pointer NDC, WebGL-fallback click-to-select.

## 4. Test commands and results

All run from `demo-v2/` on this box (28 Nov 2026, Asia/Hong_Kong).

**Before (round 1 / this checkout, unchanged):**

```bash
.venv/bin/pytest -q          # 19 passed in 0.86s
cd web && npm test           # 9 passed in 3 files
```

**After:**

```bash
.venv/bin/pytest -q          # 25 passed in 1.09s
cd web && npm test           # 17 passed in 4 files
cd web && npm run build      # tsc -b && vite build, clean
bash scripts/smoke.sh        # SMOKE OK on port 8799
```

- Backend: **19 → 25 passed**, 0 failed.
- Frontend: **9 → 17 passed**, 0 failed.
- Production UI build succeeded. Bundle still ~747 kB because Three.js is included eagerly (nice-to-have code-split declined).
- `bash scripts/smoke.sh`: health (`push.enabled: false`), seed identity now “You are an expert in LLM evaluation, focused on benchmark leakage.”, 4-node/6-edge graph, ingest Paper A (2 figures, 3 quotes, 25 provenance nodes), page PNG render, file to library as `SRC-0005`, identity library count 5. Server stopped afterwards. Ports 8787 / 8788 were already in use and were not touched.

## 5. Notes for acceptance

- Drop Paper A (`fixtures/pdfs/paper-a-paraphrase-contamination.pdf`) to see the real bar chart and pipeline as supporting images; click a figure or `p. 4` to open the page (or the repaired crop).
- Open a seed record (e.g. MMLU) to see the no-PDF placeholder and a pack-record provenance node, not invented page evidence.
- Ingest Paper E, keep as casual, then promote: identity gains “also exploring soil moisture.”
- 3D network: hover should highlight a node; click should select it without rebuilding the scene; without WebGL, a static list is shown instead of a blank panel.
