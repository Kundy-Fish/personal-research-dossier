# Final acceptance: Personal Research Dossier demo (round 2)

**Verdict: ACCEPT WITH NOTES**

**Date:** Friday 27 Nov 2026, ~11:50–11:53 AM Pacific Time (America/Los_Angeles)  
**Reviewer:** BOT, independent re-check (same method as `round1-bot-check.md`).  
**Tree checked:** a fresh copy at `/tmp/demo-accept`. The original `/workspace/personal-research-dossier/demo/` was not edited.  
**Inputs:** `demo/ROUND2-REPORT.md`, `docs/review/round1-review.md`, `docs/review/round1-bot-check.md`, design `docs/demo-design.md`. Diff against `/workspace/demo-round1-snapshot.tgz`.  
**How:** README install in the copy (`python3 -m venv`, `pip install -e '.[dev]'`, `npm ci`, `npm test`, `npm run build`); pytest; HTTP walkthrough on `prd-demo serve --port 18887` (`127.0.0.1` only) with isolated `PRD_DEMO_CONFIG_DIR` / `PRD_DEMO_CACHE_DIR`. After ingesting Paper A, the agent was stopped and started again to test unfiled-card persistence, then the rest of the six-requirement loop was run. Playwright E2E was not re-run in this check (`[e2e]` is an optional extra; pointer-drag is covered by the new jsdom component tests, which did run). Real Ollama was not present.

**Fixtures:** Paper A `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` (*Paraphrase-Robust Contamination Audits…*, Okafor & Velasquez, 2025) → filed after restart as `SRC-0005`; seed `SRC-0001`…`SRC-0004`; Paper E `paper-e-soil-moisture-tomato.pdf` → `SRC-0006` casual; the three negative fixtures.

---

## Test counts (this check, clean copy)

| Suite | Result |
| --- | --- |
| `python -m pytest -q` | **53 passed, 0 failed, 0 warnings** (27 round-1 + 26 new) |
| `cd web && npm test` | **11 passed, 0 failed** (2 files; vitest 4.1.12) |
| `cd web && npm run build` | clean |
| `cd web && npm audit` | **0 vulnerabilities** (was 3 in round 1) |
| HTTP acceptance loop | **70 / 70 checks passed** (incl. empty-body 400s and a full agent restart) |

No regressions versus the round-1 snapshot: no source files were removed; new files match the round-2 report (`jobstore.py`, `tests/test_round2.py`, `web/src/CardView.test.tsx`, `ROUND2-REPORT.md`); the listed backend, frontend, scripts, and docs files were changed as claimed.

---

## Per-requirement status

| ID | Status | Notes from this re-run |
| --- | --- | --- |
| **R1** Instant 3-point summary | **Pass** | Paper A ready with Methodology / Explanation / Overall novelty (53 / 57 / 52 words, locators, topic-specific). Offline provenance labelled. The extractive seam is gone: novelty now ends “They release a paraphrase generation…”, not “First, the authors release…”. Duplicate path-ingest still points at `SRC-0005`. |
| **R2** Three layers × three options | **Pass** | Fixed titles, 3×3. Layer 2 names `SRC-0001`…`SRC-0004` with cited sentences. Layer 3 still has “Hypothesis, not evidence” and “not in this pack, unverified”. Paper E: three honest empty states (best similarity 0.05), Layer 3 still works. |
| **R3** Swipe library / casual | **Pass** | After restart, right-swipe filed Paper A as `SRC-0005` (Markdown, PDF copy, `EV-0001`, relations). Paper E filed as casual `SRC-0006` and survived reload. Undo deletes the record and does not reuse the id. Pointer-drag / arrow-key logic is covered by vitest (`swipe.test.ts` + `CardView.test.tsx`). Live Playwright was not re-run here. |
| **R4** Daily refresh | **Pass** | Preview does not write files. Send now wrote `2026-11-27-SRC-0004.eml` + `.html` (library quote, not generic; casual not featured). Honest “NOT delivered by SMTP” without Mailpit. Empty library refused. `/api/health` reports `schedule.next_run` `2026-11-28T08:00-08:00`; startup logs the next run. Firing at 08:00 was not re-waited in this check (Doubao already observed it in round 1). |
| **R5** Local-first | **Pass** | Pack is the system of record; config stayed under `/tmp/prd-accept-config`. Bind is `127.0.0.1` only. Rename/restore of the pack folder drops and returns the library. **Unfiled cards now persist** in `<cache>/jobs/<pack_id>/` and were restored after a real process kill + `prd-demo serve` restart (same job id, title, novelty text, Layer 2; still no `SRC-` id). Filing removes the cache entry. `GET /api/jobs` lists “Not filed yet” cards. |
| **R6** Free vs paid | **Pass** | Flag off: ingest, summary, Layer 1 and swipe still work; Layers 2–3 and digest Preview/Send are locked; no digest files; no payment rail. |
| **G1–G5** | **Pass** | README install from a clean copy works; no secrets in the commit set; pack path is real; loopback-only model/SMTP (non-loopback `smtp_host` rejected; remote endpoint still refused as a stub); scanned / corrupt / non-PDF and ollama-strict outage all fail clearly, and a paper can still be filed without AI text. |

First-pass bar (no Fail on R1–R6, at most two Partials, no Fail on G2 or G3/G4) remains met, with the round-1 residuals that were in scope now fixed.

---

## Feedback items (fixed or honestly declined)

| # | Item (source) | This check |
| --- | --- | --- |
| 1 | Empty/invalid `POST /api/ingest` must be 400, not 500 (BOT bug 1; Doubao residual) | **Fixed.** Empty body, whitespace, invalid JSON, non-object JSON, missing `path`, relative path, and malformed multipart all returned **HTTP 400** with codes `empty_body` / `bad_json` / `no_path` / `bad_path` / `bad_multipart` and a hint of what to send. Still 400 at the end of the loop. |
| 2 | Persist unfiled cards across restart (Doubao should-fix 1; BOT residual) | **Fixed.** Live: ingest Paper A → kill agent → `prd-demo serve` again → same card, summary, provenance, and Layer 2; then filed as `SRC-0005`. Stored under the cache, not the pack; no `SRC-` id until swipe. |
| 3 | Smoother offline wording; drop “First, the authors…” (BOT residual; Doubao nice-to-have) | **Fixed.** Novelty is now “The authors’ contribution is the first audit… They argue… They release…”. |
| 4 | Harden offline summarizer on real/two-column PDFs; add a non-synthetic fixture (Doubao should-fix 2) | **Partly done; real OA PDF declined (accepted).** Two-column reading-order + heading fixes are in code and covered by new pytest fixtures (`two_column_pdf_bytes`). No third-party PDF was shipped, with a clear licence/size reason. A local-path opt-in test remains a reasonable later item. |
| 5 | Disambiguate Layer 2 citations when surname+year collide (Doubao should-fix 3) | **Fixed in code and tests** (`test_colliding_citation_*`). Paper A Layer 2 behaviour is unchanged and still correct. Not separately re-probed with a Hendrycks pair over HTTP. |
| 6 | `npm audit` vitest / tinypool (Doubao should-fix 4; BOT residual) | **Fixed.** vitest 4.1.12; `npm audit` is clean. |
| 7 | Live pointer-drag / arrow-key verification (BOT residual; Doubao should-fix 5) | **Done in the tree; this check ran the unit/component tests, not Playwright.** New `CardView.test.tsx` plus documented `pip install -e ".[e2e]"`. `smoke.sh` now refuses to switch a pack already open. Windows/macOS and Reveal-in-folder remain untested (declined; no those machines here). |
| 8 | Scheduler wording / next-run visibility (Doubao should-fix 6; BOT residual) | **Fixed.** README / ROUND1 erratum, startup log, and `/api/health.schedule.next_run` all present and accurate. |
| 9 | FastAPI TestClient httpx warning (BOT residual; Doubao nice-to-have) | **Silenced via pytest filterwarnings, not migrated to httpx2.** pytest reports 0 warnings. Honest and acceptable. |
| 10 | Test real Ollama / `qwen2.5:14b` (both residuals) | **Declined, accepted.** No Ollama on this box. Fake-Ollama tests remain; should be run on the user’s PC. |
| 11 | Other nice-to-haves (DOI ingest, Mailpit helper, `DEMO_ROOT` packaging, Layer 2 “shared terms: rather”) | **Honestly declined.** Quoted Layer 2 sentences are still shown; TF-IDF rationales were left unchanged on purpose. |

---

## Remaining issues (notes, not blockers)

- Real Ollama path still untested on this box.
- No shipped real open-access PDF; two-column behaviour is covered by a synthetic fixture.
- Layer 2 complement rationales can still mention weak shared terms (e.g. “rather”).
- Playwright browser E2E and Reveal-in-folder were not re-run in this acceptance; Windows/macOS untested.
- The remote-model stub error still says “round-1 demo (stub)” — cosmetic only.
- Optional nice-to-haves (DOI/URL ingest, Mailpit helper, non-editable `DEMO_ROOT`) are still out of scope.

None of these reopen R1–R6 or G2–G4.

---

## Commit set

A GitHub-ready file list is at `/tmp/demo-commit-files.txt`.

- **65 files** under `demo/`.
- Excludes `.venv`, `node_modules`, `web/dist`, caches, `__pycache__`, egg-info, `*.tsbuildinfo`, `.env`, logs, generated user packs, and secrets (none found).
- Includes intended fixtures under `demo/fixtures/`, source, tests, prompts, scripts, README, and the two round reports.
- **No file is larger than 1 MB.**
- **No folder is deeper than 4 levels** under `demo/` (deepest: `demo/fixtures/seed-pack/dossiers/llm-eval-leakage/dossier.md`).

The verify server on `127.0.0.1:18887` was stopped after this check.
