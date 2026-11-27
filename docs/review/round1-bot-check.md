# Round 1 independent check (BOT)

**Date:** Friday 27 Nov 2026, ~11:32–11:37 AM Pacific Time (America/Los_Angeles)  
**Tree checked:** a copy at `/tmp/demo-verify` (original `/workspace/personal-research-dossier/demo/` was not edited).  
**How:** README install in that copy (`python3 -m venv`, `pip install -e '.[dev]'`, `npm ci`, `npm test`, `npm run build`); `pytest`; HTTP walkthrough against `prd-demo serve --port 18787` on `127.0.0.1` with isolated `PRD_DEMO_CONFIG_DIR` / `PRD_DEMO_CACHE_DIR`. No Playwright on the box, so pointer-drag was reviewed in source + vitest, not in a live browser.  
**Model path:** Ollama was not running. Default `auto` used the labelled offline extractive fallback. Real `qwen2.5:14b` was not tested.

**Fixtures used**

| Role | File / record | Title (as shown) |
| --- | --- | --- |
| Paper A | `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` | *Paraphrase-Robust Contamination Audits for Multiple-Choice LLM Benchmarks* (Okafor & Velasquez, 2025) → filed as `SRC-0005` |
| Papers B–D (+1) | seed `SRC-0001`…`SRC-0004` | MMLU (2021), HELM (2022), Oren et al. 2023, Golchin & Surdeanu 2023 |
| Paper E | `fixtures/pdfs/paper-e-soil-moisture-tomato.pdf` | *Soil Moisture Thresholds for Root Elongation in Raised-Bed Tomato Cultivation* (Brightwater & Oduya, 2024) → filed as `SRC-0006` |
| Negatives | `negative-scanned-no-text.pdf`, `negative-corrupt.pdf`, `negative-not-a-pdf.txt` | clear errors (see G5) |

**Automated tests (copy):** pytest **27/27** (one Starlette/`httpx` deprecation warning), vitest **5/5**, TypeScript production build clean.

**First-pass bar (design §8):** no Fail on R1–R6; at most two Partials among R1–R6; no Fail on G2 or G3/G4. **This check: Pass on R1–R6 and G1–G5. No must-fix items for that bar.**

---

## Verdict against the six brief requirements

### R1 Instant three-point summary — **Pass**

Ingest of Paper A completed in well under a second (offline path) with a progress strip of extract → hash → three-point summary → Layer 2 match. The card shows exactly three labelled points in the required order: Methodology (53 words, `pp. 1–2`), Explanation (57 words, `pp. 3–4`), Overall novelty (54 words, `p. 1`). All three are specific to this paper’s paraphrase-contamination audit (not a generic template). Provenance is labelled `offline-extractive` with an honest note that no model was called. No `SRC-` id is allocated until swipe. Re-ingest of the same PDF (upload or absolute local path) returns status `duplicate` and points at `SRC-0005`. Core ingest still works with `demo_unlock_premium` off.

Residual quality (not a Fail): the novelty paragraph is a slightly awkward extractive stitch — the last sentence starts “First, the authors release…”. GPT already flagged weaker offline quality on real two-column PDFs; this fixture still meets the professional / 40–80 word bar.

### R2 Three layers × three options — **Pass**

All three tabs are present with the design’s fixed slot titles. Each layer returns exactly three options.

- **Layer 1 (This paper, free):** Methods and setup / How the argument works / Novelty, assumptions, and limits; items have locators and `grounded: true`.
- **Layer 2 (In my library, paid):** Continues → `SRC-0003` (quoted “builds on … Oren et al. (2023)”); Complements → `SRC-0001` and `SRC-0002` with citing sentences; Tension → `SRC-0004` with contrast wording vs Golchin & Surdeanu. Only real seed ids; none invented.
- **Layer 3 (New viewpoints, paid):** all three slots labelled **Hypothesis, not evidence**; adjacent-thread citations labelled **not in this pack, unverified**; note that nothing is written as a claim.
- **Paper E:** Layer 2 is three honest empty states (“No clear predecessor…”, “No library paper on the same thread yet.”, “No strong contradiction in your library yet.”), best similarity 0.05, no tie to B–D. Layer 3 still returns three slots.

Residual: Layer 2 complement rationales can include weak TF-IDF tokens (e.g. “shared terms: … rather”). The quoted citing sentences are still correct. The Layer 3 hypothesis label is supplied by the API, not hardcoded in the JS bundle — the UI renders `slot.label`.

### R3 Swipe library / casual — **Pass**

HTTP `POST /api/cards/{id}/decision` with `shelf: library` filed Paper A as `SRC-0005` (`shelf/library`, PDF copy, Markdown summary, `EV-0001` excerpt, `ai-candidate` relations, changelog). `shelf: casual` filed Paper E as `SRC-0006` (kept, not deleted). Both shelves survive `POST /api/pack/reload`. Undo removes the record and files, and the id is not reused (undone `SRC-0005`, next file `SRC-0006`). `POST /api/records/SRC-0006/promote` moves casual → library.

UI: `CardView.tsx` implements pointer-drag (`onPointerDown/Move/Up` + `decideSwipe`), arrow keys, both buttons, and a short-drag confirm. `web/src/swipe.test.ts` covers right/left commit, confirm threshold, cancel, and arrow mapping. **This check did not drive a real-browser drag** (Playwright not installed).

### R4 Daily refresh — **Pass**

With a non-empty library, Preview returns a subject and body citing a real library item and **does not write files**. Send now wrote:

- `/tmp/prd-verify-pack/exports/digests/2026-11-27-SRC-0004.eml`
- `/tmp/prd-verify-pack/exports/digests/2026-11-27-SRC-0004.html`

The message is a short quote-like hook from *Time Travel in LLMs…* (`SRC-0004`), plus method / why-it-matters / pack-context bullets and a localhost deep link. It is not a generic headline. Mailpit was not running; the API set `smtp.delivered: false` and said **NOT delivered by SMTP**, while still writing the files. Empty-library Preview/Send return an honest empty state and do not write a digest. Casual items were not featured. APScheduler is wired (`digest_time: 08:00`, `schedule_enabled: true`) but **was not observed firing** in this check; *Send now* is the official demo path and works.

### R5 Local-first — **Pass**

The pack folder is the system of record. Summaries, shelf tags, relations, changelog, PDF copies, and digests are ordinary files. Machine config lived at `/tmp/prd-verify-config/config.yaml` (outside the pack). The agent binds **only** `127.0.0.1:18787`. Default egress is localhost (Ollama / Mailpit); non-loopback `smtp_host` (`8.8.8.8`) is rejected; remote model endpoint is refused as a stub. Renaming the pack folder and reloading makes the library unavailable; restoring the folder brings it back. No cloud account. The browser is not used as storage for filed records (unfiled cards are in-memory jobs only — see residuals).

### R6 Free vs paid — **Pass**

With `demo_unlock_premium: false`: ingest + three-point summary + Layer 1 + swipe still work and write a library record; Layers 2–3 and digest Preview/Send return `locked` with “Premium — locked. Turn on demo_unlock_premium in Settings to try it (no payment in this demo).”; no digest files are written. The card metadata marks Layers 2–3 as `premium: true`. Turning the flag back on unlocks Layer 2. No payment vendor, card, or account. Home badges “Premium — unlocked for this demo” / “Premium — locked”.

---

## Gate items (G1–G5)

| Item | Verdict | Notes |
| --- | --- | --- |
| G1 Layout / no secrets | **Pass** | README matches the tree (documented extras: `llm.py`, `textutil.py`, `fixtures.py`, `scripts/`). No hardcoded API keys or mail passwords. |
| G2 Clean checkout | **Pass** | Following README on a clean copy started the UI at `/`. Python 3.13, Node 24. Tools, Ollama fallback, and Mailpit / `.eml` behaviour are documented. |
| G3 Pack path is real | **Pass** | Health reports the pack path; records are visible in Markdown; delete/rename + reload drops the library; restore brings it back. |
| G4 Locality | **Pass** | Loopback bind; localhost-only model/SMTP; remote stub refused; digest states only the short text leaves the agent. |
| G5 Failures | **Pass** (one minor bug below) | Scanned PDF: “No extractable text… paste a title and abstract…”. Corrupt PDF: “could not be read…”. Non-PDF: “This file is not a PDF.” Model-strict (`provider=ollama`) outage: clear `model_unavailable` diagnostic, and the paper can still be filed without AI text. SMTP miss is not claimed as delivered. Library left intact. |

---

## Bugs (with repro)

1. **`POST /api/ingest` with an empty/invalid JSON body returns HTTP 500** instead of 400.  
   Repro (against a running agent):  
   `curl -X POST http://127.0.0.1:<port>/api/ingest -H 'Content-Type: application/json' -d ''`  
   Body: `{"detail":{"code":"internal","message":"JSONDecodeError: Expecting value: line 1 column 1 (char 0)"}}`.  
   The process stays up and the library is unchanged. Valid multipart uploads and `{"path": "/abs/file.pdf"}` work. Low severity; not a requirement Fail.

No other functional bugs were found in the six-requirement loop.

---

## Must-fix list

None for first-pass acceptance of R1–R6 / G2 / G3–G4.

---

## Should-fix / round-2 residuals

- Catch invalid ingest JSON and return 400 (bug 1).
- Live-test pointer-drag, arrow-key swipe, and Reveal-in-folder on a real desktop browser (Windows/macOS still untested). This review only covered the decision API plus UI source/unit tests.
- Test the real Ollama path (`qwen2.5:14b` or `llama3.1:8b`) for latency and JSON validation.
- Observe or fix the 08:00 APScheduler job (wiring exists; firing was not seen here or in GPT’s report).
- Tighten offline extractive stitching (novelty “First, the authors…”) and Layer 2 TF-IDF rationales (weak shared terms).
- Unfiled ingest cards live only in agent memory and are lost on restart (documented; jobs expire with the process).
- Dev-only `npm audit`: vitest / `@vitest/mocker` (moderate) and `tinypool` (critical). Not in the production UI runtime, but worth bumping test tooling.
- FastAPI TestClient `httpx` deprecation warning during pytest.

Deviations listed in `demo/README.md` / `ROUND1-REPORT.md` (default `auto` offline fallback, deterministic Layer 2, digest rotation by last *sends* rather than calendar days, undo keeps the id counter) were confirmed and are consistent with a running demo when Ollama is absent.
