# Round 2 report (Gemini revision)

**Date:** Fri 27 Nov 2026, ~11:39–11:50 AM PT (America/Los_Angeles).
**Scope:** only files under `demo/` were edited. `docs/` and everything else were left alone. Nothing was committed, pushed or sent. The round-1 snapshot `/workspace/demo-round1-snapshot.tgz` was read for diffing and left unchanged.
**Inputs applied:** Doubao's review `docs/review/round1-review.md`, in two parts: "Modification suggestions for Gemini, round 2" (should-fix 1–6 and nice-to-haves) and its "Bugs / Should-fix residuals" list. BOT's check `docs/review/round1-bot-check.md` ("Bugs" and "Should-fix / round-2 residuals"). Where the two documents list the same item, it is cited once with both sources.

**Result:** every should-fix was done except two parts: the real Ollama run and a real (non-synthetic) PDF in CI. Both are declined below with reasons. All 27 round-1 pytest tests and all 5 round-1 vitest tests still pass. There are 26 new pytest tests and 6 new vitest tests. `npm audit` is now clean. The Playwright browser walk-through passes on this box with headless Chrome.

---

## Test results: before → after

| Suite | Command (from `demo/`) | Round 1 (baseline, run first) | Round 2 (final) |
| --- | --- | --- | --- |
| Backend | `source .venv/bin/activate && python -m pytest -q` | **27 passed, 0 failed**, 1 warning (Starlette/httpx deprecation) | **53 passed, 0 failed**, 0 warnings |
| Frontend unit | `cd web && npm test` | **5 passed, 0 failed** (1 file), vitest 3.2.7 | **11 passed, 0 failed** (2 files), vitest 4.1.12 |
| TS + build | `cd web && npm run build` | clean | clean (also after a fresh `npm ci`) |
| Dev-dep audit | `cd web && npm audit` | **3 vulnerabilities (1 moderate, 2 critical)** | **0 vulnerabilities** |
| API smoke | `URL=http://127.0.0.1:8799 PACK=/tmp/r2-pack bash scripts/smoke.sh` against `prd-demo serve --port 8799 --offline` (isolated config/cache dirs) | not run in round-1 review | **SMOKE OK**. The new empty-body check returns 400. The new guard refuses a second run against an agent that already has a pack open (exit 3). |
| Browser E2E | `CHROME=/usr/bin/google-chrome python scripts/e2e_browser.py --url http://127.0.0.1:8799 --pack /tmp/r2-e2e-pack --shots /tmp/r2-shots` | not run by either reviewer (no Playwright) | **E2E OK**. Real pointer-drag right and left, arrow-key swipe, the "Not filed yet" list, Layers 1–3 and the digest were all exercised in headless Chrome. |
| Restart check (manual, live) | ingest → `pkill` agent → `prd-demo serve` again → `GET /api/jobs`, `GET /api/cards/<job>` | the card was lost on restart | the same card, summary and provenance come back |

---

## Per feedback item

### 1. Empty or invalid `POST /api/ingest` body returns 500 instead of 400 (Bug 1 in BOT check; Bug 1 / residual in Doubao review)
**Fixed.** `src/prd_demo/api.py` (`ingest`): the body is now read with `request.body()` and checked before use:
- empty or whitespace body → **400 `empty_body`**
- invalid JSON or undecodable bytes → **400 `bad_json`**
- JSON that is not an object, or has no `path` → **400 `no_path`**
- malformed multipart → **400 `bad_multipart`**

Each message says what to send instead. Relative or missing paths still return 400 `bad_path`.
**Tests:** `tests/test_round2.py::test_ingest_bad_bodies_are_400` (8 parametrized cases), `test_ingest_relative_or_missing_path_is_400`, `test_ingest_malformed_multipart_is_400`, `test_ingest_by_json_path_still_works`. `scripts/smoke.sh` also asserts the 400.

### 2. Unfiled cards persist to disk, not only in memory (Doubao should-fix 1; BOT residual)
**Fixed.**
- **Where they are stored.** The new module `src/prd_demo/jobstore.py` writes each unfiled job that has a card to the machine-local cache: `<cache>/jobs/<pack_id>/<job_id>.json`, holding the document, summary, provenance and computed layers, plus `.bin` with the PDF bytes so the card can still be filed after a restart. I chose the cache rather than the pack because the design says "extracts live in the cache until a decision" (`docs/demo-design.md`, the `SRC-` allocation row). No `SRC-` id is burned and the pack stays clean.
- **Wiring in `api.py`.** The card is saved when ingest finishes and when a layer is computed. It is deleted on file or cancel, and saved again on Undo. Saved cards are restored at startup when a pack is remembered, and on `POST /api/pack/open`.
- **Restore rules.** Restored cards are scoped to their pack. Broken files, cards older than 30 days, and cards whose PDF has since been filed are dropped.
- **Failure handling.** A cache write failure never breaks ingest or filing.
- **Listing and UI.** New `GET /api/jobs` lists unfiled cards. Home (`web/src/Home.tsx`, `web/src/api.ts`, `styles.css`) shows them under **"Not filed yet"** with links back to each card. The `404 no_job` message was updated.
- **README.** The §5 cache entry now documents this.

**Tests:**
- `test_unfiled_card_survives_restart_and_can_be_filed` is the scenario Doubao asked for: ready job → app torn down → new app on the same pack → same card and same Layer 2 → file it → PDF copied, and the cache entry is gone.
- `test_restarted_app_with_remembered_pack_restores_jobs`
- `test_cancel_and_undo_update_the_saved_card`
- `test_saved_job_is_dropped_if_the_pdf_was_filed_meanwhile`
- `test_broken_or_expired_saved_jobs_are_ignored`
- `test_unfiled_jobs_are_scoped_to_their_pack`

The E2E covers the Home list.

### 3. Smoother offline-summary wording; the "First, the authors…" seam (BOT residual; Doubao should-fix 2 and nice-to-have)
**Fixed** in `src/prd_demo/summarize.py`:
- `smooth_sentence` drops leading list and discourse markers ("First,", "Moreover,", "(ii)", …) once a sentence is lifted out of context. It only does this when at least 5 words remain.
- A point that would open with "Their …" now opens with "The authors' …".
- `smooth_join` turns a repeated "The authors … The authors …" into "… They …".
- The same smoothing is applied to Layer 1 items.
- `_pick` no longer puts near-duplicate sentences in one point (abstracts often restate a result). When two sentences nearly match, it keeps the longer one.
- The provenance note now reads: "Offline summary: sentences are taken from the paper itself and lightly reworded (third person, list markers removed). No model was called." In `auto` mode it opens with "Ollama isn't running, so this is the offline summary: …". The offline label is kept, as both reviews require.

Paper A's novelty point now ends "… They release a paraphrase generation and validation pipeline for multiple-choice items." Its content is unchanged and the seam is gone. All three points are still 50–54 words.
**Tests:** `test_no_dangling_list_markers_in_offline_summary`, `test_smooth_helpers`, `test_offline_provenance_note_reads_cleanly`. The round-1 summary tests (word bounds, "first" present, determinism) still pass.

### 4. Harden the offline summarizer on real PDFs; add a non-synthetic fixture to CI (Doubao should-fix 2)
**Partly done; the real-PDF fixture is declined.**
- **Done: two-column reading order.** This fixed a real bug: `ingest.py` read text blocks in (y, x) order, which interleaves the two columns of a two-column paper and glues half-sentences from different columns together. The new `reading_order()` reads the left column, then the right, between full-width blocks such as the title and abstract. Single-column pages behave exactly as before.
- **Done: heading detection.** The new `_looks_like_heading()` stops wrapped body lines such as "discussion, and agreement…" from being taken as section headings. This bug only surfaced once columns were read correctly.
- **Done: regression fixture.** A synthetic two-column page is built in code, so no new binary is shipped: `fixtures.two_column_pdf_bytes()` (`TWO_COL`). One paragraph wraps from the bottom of the left column to the top of the right one.
- **Tests.** `test_two_column_pdf_reads_columns_in_order` checks title, both authors, year, the sentence that crosses columns, and that no spurious Discussion section appears. `test_two_column_summary_has_no_layout_fragments` checks that every summary sentence is complete and that the duplicated result appears only once. I confirmed both tests **fail** with the round-1 (y, x) ordering and pass with the fix.
- **Declined: a real open-access PDF in `fixtures/pdfs/`.** Shipping a third-party paper needs a per-file licence check and adds megabytes to the repo. The reviews also ran with no outbound paper fetch, and I kept to that. The synthetic two-column fixture reproduces the failure modes Doubao named (column fragments, missed authors) deterministically. A real-paper test, opt-in through an environment variable pointing at a local file, is a reasonable round-3 item.

### 5. Disambiguate Layer 2 citations when first author and year collide, e.g. Hendrycks 2021 MMLU vs MATH (Doubao should-fix 3)
**Fixed** in `src/prd_demo/connect.py`. `match_library` groups library records by first-author surname and year, then passes the colliding "peers" to `find_citation`.
- **With a reference list:** the reference entry must contain at least 2 of the record's title words *and* match this record better than every peer. One reference can no longer be claimed by two records.
- **Without a reference list:** a bare "Hendrycks et al. (2021)" is treated as ambiguous and neither record is claimed. A claim needs a title word that is unique to one record, in the citing sentence or the one after it.
- **No collision:** behaviour is unchanged from round 1.
- **Venue cue:** not added. In-text citations rarely name the venue, so title words are the cue used.

**Tests:** `test_colliding_citation_resolved_by_reference_list`, `test_colliding_citation_without_reference_list_needs_a_title_cue`, `test_no_collision_keeps_round1_behaviour`. The round-1 Layer 2 expectations for Paper A still pass (`SRC-0003` continues, `SRC-0004` tension).

### 6. `npm audit`: vitest / `@vitest/mocker` (moderate) and `tinypool` (critical) (Doubao should-fix 4; BOT residual)
**Fixed.** In `web/package.json` and the lockfile, vitest moved from ^3.2.0 to **^4.1.12**. That is the patched 4.x line, which works with Vite 7 and Node 24. I did not take the `npm audit fix --force` jump to vitest 5. `npm ci && npm test && npm run build` is clean and `npm audit` reports 0 vulnerabilities. `jsdom` was added as a dev dependency for the new component test. Nothing changes in the shipped `web/dist` runtime.

### 7. Live pointer-drag and arrow-key swipe verification; pointer-drag test (BOT residual and the parent's "pointer-drag swipe test if feasible"; Doubao should-fix 5)
**Done.**
- **Component test.** The new `web/src/CardView.test.tsx` renders the real `CardView` in jsdom with the API mocked, then sends real `PointerEvent`s. It covers: long right drag → `library`, long left drag → `casual`, short drag → confirm prompt and nothing filed, the card follows the pointer, drags that start on a button are ignored, and ArrowLeft files the card. A mutation check (flipping the drag sign) makes 3 of these tests fail, so they are not vacuous.
- **Small robustness fix in `CardView.tsx`.** Pointer-up now decides from the release position kept in a ref, not from the last rendered `dx`. A fast flick that ends before React re-renders the last move is no longer under-counted. Missing `setPointerCapture` is now tolerated.
- **Browser walk-through.** `scripts/e2e_browser.py` now also covers the arrow-key swipe and the "Not filed yet" list. It has a documented one-line setup through the new optional extra `pip install -e ".[e2e]"` in `pyproject.toml`. It **passed in headless Chrome on this box**.
- **`smoke.sh` pack switching.** `scripts/smoke.sh` now carries a loud header warning. It **refuses** to switch an agent that already has a pack open unless `ALLOW_SWITCH=1`. README §6 shows how to run smoke and E2E against a throwaway agent on another port.
- **Declined: Windows and macOS runs, Reveal-in-folder, and making E2E part of CI.** No Windows or macOS machine or desktop file manager was available here, and the repo has no CI configuration to add it to (that would mean editing outside `demo/`).

### 8. Scheduler wording (Doubao should-fix 6; BOT residual "observe or fix the 08:00 job")
**Fixed.** Doubao observed the job firing, so the mechanism works and needed no code fix.
- **README:** the table row now says it fires at `digest_time` local time only while `prd-demo serve` is running, and is not an OS login item.
- **`ROUND1-REPORT.md`:** got a one-paragraph erratum at the top. GPT's original text is otherwise untouched.
- **Startup log:** `api.py` now prints "prd-demo: next daily refresh at 2026-11-28T08:00-08:00 …" (seen in the live run).
- **Health:** `/api/health` gains `schedule {enabled, digest_time, next_run, note}`.

**Test:** `test_health_reports_next_daily_refresh` checks a scheduler-enabled app with `digest_time=07:45`.

### 9. FastAPI TestClient httpx deprecation warning (Doubao nice-to-have; BOT residual)
**Silenced, not migrated.** `pyproject.toml` gets a `filterwarnings` entry matching only that Starlette message, with a comment. It is a test-transport notice from Starlette, not a demo bug. Moving to `httpx2` would mean pinning a new, untested transport for no user-visible gain. pytest now reports 0 warnings.

### 10. Test the real Ollama path, e.g. `qwen2.5:14b` (Doubao and BOT residual)
**Declined (not feasible here).** This box has no Ollama and no GPU, and pulling a 9 GB model was out of scope. The model path is still covered by the round-1 fake-Ollama tests (JSON validation, unknown-id stripping). It should be run on the user's PC.

### 11. Other nice-to-haves from Doubao, not done
- **DOI / URL / title ingest** (optional in the rubric): not done, because it needs outbound metadata lookups.
- **Mailpit helper script:** not done. README §10 already explains how to start Mailpit.
- **`DEMO_ROOT` packaging:** not done. Non-editable installs are not a demo path.
- **Layer 2 "shared terms" rationales** (BOT residual, "weak TF-IDF tokens such as 'rather'"): not changed this round. Quoted citing sentences are already shown where they exist. Filtering the terms needs a better vocabulary than the stopword list and risks the empty-state behaviour that tests depend on. This is a low-risk round-3 item.

---

## Files changed (all under `demo/`)
- **Backend:** `src/prd_demo/api.py`, `ingest.py`, `summarize.py`, `connect.py`, `fixtures.py`; new `src/prd_demo/jobstore.py`
- **Frontend:** `web/src/CardView.tsx`, `Home.tsx`, `api.ts`, `styles.css`, `web/package.json`, `web/package-lock.json`; new `web/src/CardView.test.tsx`
- **Tests:** new `tests/test_round2.py`. The round-1 test files are unchanged.
- **Scripts and config:** `scripts/smoke.sh`, `scripts/e2e_browser.py`, `pyproject.toml` (new `e2e` extra, warning filter, description)
- **Docs inside `demo/`:** `README.md`, `ROUND1-REPORT.md` (erratum only), and this file

Local, gitignored side effects: Playwright was installed into `demo/.venv`, `web/node_modules` was refreshed, and `web/dist` was rebuilt. Scratch runs used `/tmp/r2-*` only.
