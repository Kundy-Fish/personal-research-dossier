# Round-1 review: Personal Research Dossier demo

**Reviewer role only.** No code was changed in `demo/` or elsewhere. This file is the only output of the review. Scoring follows [`evaluation-criteria.md`](evaluation-criteria.md). The design brief remains the source of truth; concept-only features are not required.

**Subject:** GPT first-pass demo at `/workspace/personal-research-dossier/demo/` (read with `demo/ROUND1-REPORT.md`, `demo/README.md`, and `docs/demo-design.md`).

**Reviewed:** 2026-11-27, America/Los_Angeles.  
**How it was run:** The demo tree was left untouched. A throwaway copy was made at `/tmp/round1-run`, with a venv at `/tmp/round1-venv` and isolated `PRD_DEMO_CONFIG_DIR=/tmp/round1-cfg`, `PRD_DEMO_CACHE_DIR=/tmp/round1-cache`. Install followed the README (`pip install -e ".[dev]"`, `cd web && npm ci && npm run build`). The agent was started as `prd-demo serve --pack /tmp/round1-pack --offline --port 8795` (loopback only). No model API keys were set and no outbound model or production-SMTP calls were made. Ollama was not present; the labelled offline extractive path was used.

**Fixtures used (record for the rubric):**

| Role | File / record | Title |
| --- | --- | --- |
| Paper A | `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` | *Paraphrase-Robust Contamination Audits for Multiple-Choice LLM Benchmarks* (Lin Okafor, Mara Velasquez, 2025) — synthetic CC0 fixture |
| Papers B–D (+1) | seed pack `SRC-0001`…`SRC-0004` | MMLU; HELM; Oren et al. 2023; Golchin & Surdeanu 2023 — all pre-tagged `shelf/library` |
| Paper E | `fixtures/pdfs/paper-e-soil-moisture-tomato.pdf` | *Soil Moisture Thresholds for Root Elongation in Raised-Bed Tomato Cultivation* (2024) |
| Negatives | `negative-scanned-no-text.pdf`, `negative-corrupt.pdf`, `negative-not-a-pdf.txt` | error-handling cases |

**Claims in `ROUND1-REPORT.md` were not taken at face value.** They were checked by install, tests, live API, pack-file inspection, and one process restart. One report claim was **wrong**: the daily scheduler *does* fire (see R4).

---

## Score table vs the acceptance bar

Acceptance bar from the rubric: **no Fail on R1–R6**, at most two Partials among R1–R6, **no Fail on G2**, **no Fail on G3 or G4**.

| ID | Requirement | Score | Points | Notes (one line) |
| --- | --- | --- | --- | --- |
| R1 | Instant 3-point summary (methodology, explanation, overall novelty) | **Pass** | 2 | Immediate labelled three-point card on Paper A; 50/54/53 words; specific; offline path clearly labelled. |
| R2 | Three drill-down layers, exactly three options each | **Pass** | 2 | Three layers × three fixed options; Layer 2 names real library `SRC-` ids; Layer 3 is hypothesis-labelled; Paper E wrote no library relations. |
| R3 | Swipe left/right: library vs casual reading | **Pass** | 2 | Right → `SRC-0005` library, left → `SRC-0006` casual, persisted; pointer/keyboard/button implemented and unit-tested. Live OS drag not re-run here (no Playwright). |
| R4 | Daily refresh summaries, emailed, from the user’s library | **Pass** | 2 | Preview + Send now write `.eml` from `shelf/library`; honest “NOT delivered” without a catcher; delivered to a localhost `aiosmtpd`; cron fired at a configured local time. |
| R5 | Local-first; web page is only an entry point | **Pass** | 2 | Pack folder is the system of record; process restart restored shelves and summaries; binds `127.0.0.1` only; no account. |
| R6 | Free ingest-and-summarize vs paid digests and deeper cross-library analysis | **Pass** | 2 | Flag off: core + Layer 1 still work; Layers 2–3 and digest are locked and labelled Premium; no payment rail. |
| **R subtotal** |  |  | **12 / 12** |  |
| G1 | Code quality / reviewability | **Pass** | 2 | Layout and README match; no secrets in source; three npm audit issues are in dev test deps (see should-fix). |
| G2 | Run-from-scratch setup on a PC | **Pass** | 2 | Clean copy install, pytest 27/27, vitest 5/5, UI build, and `prd-demo serve --offline` all succeeded from the README. |
| G3 | Local-first / data-ownership checks | **Pass** | 2 | Documented pack path is accurate; summaries and shelf tags are visible in ordinary Markdown; deleting the folder is tested. |
| G4 | No data leaving the machine unless configured | **Pass** | 2 | Loopback bind; Ollama/SMTP hosts must be localhost; remote model stub is refused; offline ingest made no model call. |
| G5 | Error handling | **Pass** | 2 | Unreadable/non-PDF/scanned inputs, model outage (unit), and mail-catcher failure are clear and do not claim success or wipe the library. |
| **G subtotal** |  |  | **10 / 10** |  |
| **Total** |  |  | **22 / 22** |  |

**Verdict: Acceptable first pass.** There are **no must-fix items** that would hold the demo under the rubric’s bar. Round 2 should still take the should-fix list below, especially unfiled-job durability and real-PDF summarizer quality.

---

## R1. Instant three-point summary — Pass (2 / 2)

**Restatement checked:** drop a paper → concise Methodology / Explanation / Overall novelty, specific and professional.

**Evidence**

- Live ingest of Paper A against the seeded pack (`POST /api/ingest`, then poll `/api/jobs/{id}`) returned `status=ready` in **0.01 s** in offline mode, with progress stages `extract` → `hash` → `summarize` → `match` all `done`. No `SRC-` id was allocated before the decision (`src_id: null`).
- The card used the required heads, in order, as implemented in `src/prd_demo/summarize.py` (`HEADS` / `HEAD_LABELS`, lines 23–24) and `web/src/CardView.tsx` (lines 6–8, 105–110).
- Word counts and locators (live, generator `offline-extractive`, prompt_id `extractive.v1`):
  - **Methodology** (50 words, `pp. 1–2`): paraphrase-robust audit, five meaning-preserving variants, accuracy gap, rewriting-model checks.
  - **Explanation** (54 words, `pp. 3–4`): held-out gap ≈ 0.3 points; MMLU drop attributed to canonical wording.
  - **Overall novelty** (53 words, `p. 1`): first audit separating memorised surface form from transferable knowledge without training data. The last sentence starts mid-sequence (“First, the authors release…”), an extractive seam, but the point is still about *this* paper.
- Provenance on the card: “Offline mode. Sentences selected from the paper and lightly rephrased; no model was called.” Footer/health reported `provider: offline` and “no model calls.”
- pytest: `tests/test_api_flow.py::test_full_loop_persists_on_disk` asserts the three summary keys; 27/27 passed.

**Limits (do not drop the score to Partial for this demo, but see should-fix):** the shipped Paper A is a clean, single-column synthetic PDF written to match the demo. A real open-access alternative (arXiv:2405.00332) was *not* downloaded in this review (no outbound paper fetch). The ROUND1-REPORT note that the offline summarizer is weaker on real two-column PDFs was therefore not independently retested, and is still a quality risk for “any paper.” DOI / URL / title ingest is not built (optional in the rubric).

---

## R2. Three drill-down layers, exactly three options each — Pass (2 / 2)

**Evidence**

Live Paper A card advertised three layers with exactly three slot titles each (`api.py` layer descriptors around lines 33–37; also on the card payload):

1. **This paper** (free): Methods and setup / How the argument works / Novelty, assumptions, and limits.
2. **In my library** (Premium): Continues / builds on / Complements / same thread / Tension / complicates.
3. **New viewpoints** (Premium): A gap this paper leaves open / A follow-up test / An adjacent thread not in your library.

Live Layer 1 (offline) returned three slots of grounded items with page locators (e.g. 9-model eval, 1,200 held-out questions, 2,000 bootstrap resamples).

Live Layer 2 named **real library records**, later written to `/tmp/round1-pack/indexes/relations.jsonl` as `ai-candidate` edges (distinct from the seed’s `human-confirmed` edges):

- `SRC-0005` → `SRC-0003` `continues` (“builds on this library item”)
- `SRC-0005` → `SRC-0001` and `SRC-0002` `complements` (same thread / shared terms)
- `SRC-0005` → `SRC-0004` `contradicts` (cites with contrast wording)

Layer 3 is assembled in `src/prd_demo/connect.py` (`_assemble3`, around lines 316–322) with `label: "Hypothesis, not evidence"` and `citation_label: "not in this pack, unverified"`. Options are fixed, not random (`connect.py` note: “no reshuffle on refresh”).

Paper E contrast: after filing, `relations.jsonl` contained **no** edges `from: SRC-0006`. pytest and the e2e script expect honest empty copy such as “No clear predecessor” (`scripts/e2e_browser.py`). This review did not re-print the live Layer 2 empty strings after the first job (the first dump was truncated), but the absence of E-relations on disk plus the passing API tests are consistent with the requirement.

---

## R3. Swipe left/right: library vs casual reading — Pass (2 / 2)

**Mapping (documented and coded):** right = Add to library, left = Casual reading (`web/src/swipe.ts` lines 1–22; buttons and hints in `web/src/CardView.tsx` around lines 91–166). Arrow keys and buttons are fallbacks; short drags ask for confirmation; an Undo toast calls `/api/cards/{id}/undo`.

**Live API (equivalent of the two swipe outcomes):**

- Paper A → `POST .../decision {"shelf":"library"}` → `SRC-0005`, tag `shelf/library` in `sources/SRC-0005.md`, PDF copied to `sources/files/SRC-0005/`.
- Paper E → `{"shelf":"casual"}` → `SRC-0006`, tag `shelf/casual` in `sources/SRC-0006.md`.
- After a full process restart, shelves were still `library = SRC-0001…SRC-0005`, `casual = SRC-0006`.

vitest `web/src/swipe.test.ts`: **5/5 passed**.

**Gap:** this review did not drive a real pointer-drag in a browser (Playwright is optional and was not installed in the throwaway venv). The ROUND1-REPORT also marks real OS drag / keyboard swipe as untested on Windows/macOS. The implementation is present and the decisions persist; this is recorded as a should-fix *verification*, not a Partial (the rubric’s Partial is for “buttons only, no swipe” or a choice that does not survive reload).

---

## R4. Daily refresh, delivered by email — Pass (2 / 2)

**Evidence**

- `GET /api/digest/preview` and `POST /api/digest/send` produce a short, quote-like digest **from `shelf/library`**, not from casual reading. First send featured **SRC-0004** (*Time Travel in LLMs…*, 2023) with a hook from that record, method/why-it-matters bullets, and a pack relation to SRC-0003. Files: `exports/digests/2026-11-27-SRC-0004.eml` and `.html`. Subject started with `Daily refresh · Fri 27 Nov`.
- With nothing on `127.0.0.1:1025`, the API still wrote the file, set `smtp.attempted=true`, `smtp.delivered=false`, and said the catcher was **NOT delivered** (`mailer.py` around lines 39–64; changelog: “local catcher: not delivered”). This is honest, not a false success.
- With an in-process **aiosmtpd** catcher on `127.0.0.1:1025` (Mailpit was not installed; this is the same class of credential-less localhost catcher the tests use), `POST /api/digest/send` returned: *“Written 2026-11-27-SRC-0005.eml (+ .html) and delivered to the local catcher at 127.0.0.1:1025.”* `indexes/digests.jsonl` records `smtp_delivered: true` for SRC-0005 at 11:35:15-08:00.
- **Scheduler:** `ROUND1-REPORT.md` said the 08:00 job was “wiring only; not observed firing.” That is **incorrect as a statement about the mechanism**. After `PUT /api/settings` with `digest_time=11:36`, a new file `2026-11-27-SRC-0001.eml` appeared at **11:36:00-08:00** (America/Los_Angeles) while the agent was open (`api.py` `restart_scheduler` / `scheduled_send`, lines 609–634). The job runs only while the agent is open, as documented; there is no OS login-item scheduler (a design non-goal).

---

## R5. Local-first; web page is only an entry point — Pass (2 / 2)

**Evidence**

- System of record: `/tmp/round1-pack` (chosen at `prd-demo init ... --seed`). Ordinary files include `sources/SRC-XXXX.md` (YAML front matter, `shelf/library` or `shelf/casual`, `## Methodology` / `## Explanation` / `## Overall novelty`), PDF copies, `evidence/EV-0001.md`, `indexes/*.jsonl`, `exports/digests/*.eml`, `logs/changelog.md`. Documented in README §5 and accurate on disk.
- Machine-local config was ` /tmp/round1-cfg/config.yaml` (override `PRD_DEMO_CONFIG_DIR`), not inside the pack. Default path is `~/.config/prd-demo/config.yaml` (`config.py` lines 3–4, 31–35, 92).
- The agent bound **only** to `127.0.0.1:8795` (`config.HOST`, `__main__.py` `uvicorn.run(..., host=HOST)`). No cloud account was required. `--offline` completed ingest-and-summarize.
- After `kill` of pid 74372 and a fresh `prd-demo serve --pack /tmp/round1-pack --offline --port 8795`, health reported the same counts (`library: 5`, `casual: 1`) and SRC-0005’s methodology text was still present. Browser storage was not needed.
- A headless Chrome `--dump-dom` of `http://127.0.0.1:8795/` loaded the SPA shell (`<title>Personal Research Dossier — demo</title>`) and the footer copy: “The page is only an entry point; nothing durable is stored in the browser.” The dump caught the pre-fetch state (“Connecting to the local agent…”, “Pack: not chosen”); that is expected for a static dump before React effects, not evidence that the pack failed to load.
- Documented limitation: an *unfiled* card lives only in agent memory until swipe (README §5; ROUND1-REPORT). Restart before swipe loses the card. That does not violate R5 for *filed* library/casual data, but it is a should-fix for demo robustness.

---

## R6. Free core vs paid advanced features — Pass (2 / 2)

**Evidence**

- Paid surfaces are visibly badged in the UI (`Home.tsx` around lines 100–107: “Premium — unlocked for this demo” / “Premium — locked”; `CardView.tsx` layer tabs). Layers 2–3 and the daily refresh are `premium: True` in `api.py` (lines 33–40, `LOCKED_MSG`).
- Live: `PUT /api/settings {"demo_unlock_premium": false}` set `health.premium_unlocked=false`. `POST /api/digest/send` returned `{locked: true, ok: false, message: "Premium — locked. Turn on demo_unlock_premium in Settings…"}`. `GET /api/cards/SRC-0005/layers/2` and `/layers/3` were locked; **Layer 1 still returned three slots**. pytest `test_premium_flag_off_keeps_core_flow` also shows ingest + summary + swipe succeeding with the flag off, and digest locked.
- The default is `demo_unlock_premium: true` so a reviewer can exercise paid features without a store. No card or payment provider is required. Flag restored to true after the check.

---

## General checks

### G1. Code quality — Pass (2 / 2)

Clear `demo/` layout (agent in `src/prd_demo`, UI in `web/src`, prompts, fixtures, tests, scripts). README sections match the tree and the implemented-vs-stubbed table is largely accurate (except the scheduler-firing claim, corrected under R4). Search found **no hardcoded API keys, mail passwords, or tokens**; `secrets.token_hex` in `pack.py` is only used to mint pack ids. Settings validation rejects non-localhost SMTP and Ollama URLs (live 400s) and refuses `remote_endpoint` as a round-1 stub.

Nits, not fails: a Starlette/httpx `TestClient` deprecation warning during pytest; `web/` npm audit reported **3 vulnerabilities (1 moderate, 2 critical)** in *dev* packages (`vitest` / `tinypool`), not in the built UI served from `web/dist`. `.venv`, `.pytest_cache`, `*.egg-info`, and `web/dist` exist in the original working tree but are gitignored.

### G2. Run-from-scratch on a PC — Pass (2 / 2)

On a clean copy at `/tmp/round1-run` (Python 3.13.5, Node v24.22.1), README install succeeded: editable install with `[dev]`, `npm ci`, `tsc -b && vite build` (Vite 7.3.8), vitest 5/5, pytest **27 passed** in 1.98 s, `prd-demo init /tmp/round1-pack --seed`, and `prd-demo serve --offline`. Offline behaviour without Ollama is documented and worked. Node is required once to build `web/dist` (gitignored), as the README says. This review used a venv *outside* the copy (`/tmp/round1-venv`) and isolated config/cache dirs so the original `demo/` tree was not written to.

### G3. Data ownership — Pass (2 / 2)

The reviewer could locate, read, and would be able to copy `/tmp/round1-pack` as ordinary files. Shelf tags and the three-point summary are visible in Markdown (not only PDFs). pytest `test_deleting_the_pack_folder_makes_the_library_disappear` passed. Cache under `PRD_DEMO_CACHE_DIR` is documented as safe to delete.

### G4. No data leaving the machine unless configured — Pass (2 / 2)

README §5 states what may leave the machine. Observed: bind `127.0.0.1` only; `--offline` health message “no model calls”; Ollama URL and SMTP host validators require loopback (`config.py` lines 18, 60–78); `PUT` of `smtp.gmail.com`, `https://api.example.com` as `ollama_url`, and a remote endpoint all returned 400. Digest SMTP, when used, targeted only `127.0.0.1:1025`. No API key was present or required. Real Ollama and remote-OpenAI paths were not exercised (Ollama absent; remote is a refused stub).

### G5. Error handling — Pass (2 / 2)

Live negatives:

- scanned PDF → `no_extractable_text`, message offers paste title/abstract or cancel (OCR correctly out of scope);
- corrupt PDF → `unreadable_pdf`;
- `negative-not-a-pdf.txt` → `not_pdf`.

Catcher-down digest: written, **not** claimed delivered. pytest also covers model outage (`model_provider=ollama`, `ollama_url=http://127.0.0.1:9`): diagnostic `model_unavailable`, paper still fileable “without AI text,” existing library intact; empty-library digest returns `ok: false` / “Library empty,” not a generic quote.

---

## What this review did not run

- Real Ollama / `qwen2.5:14b` (not installed; no attempt to pull a model).
- Playwright browser walk-through (`scripts/e2e_browser.py`); Playwright was not in the throwaway venv. Chrome `--dump-dom` only confirmed the shell loads.
- Interactive pointer-drag or keyboard swipe in a visible window.
- Real two-column open-access PDF (no outbound download).
- Mailpit UI at `:8025` (aiosmtpd was used instead).
- Windows or macOS.
- `bash scripts/smoke.sh` against the long-lived review agent (the script **switches the running agent to a new pack**; it was read, not executed, to avoid clobbering `/tmp/round1-pack` mid-review).

---

## Modification suggestions for Gemini, round 2

Do not treat these as a rewrite. The first pass already meets the acceptance bar. Prefer small, testable patches.

### Must-fix

**None.** Nothing in R1–R6 or G2–G4 failed, and nothing observed would, by itself, block an acceptable first-pass rating.

### Should-fix

1. **Persist unfiled ingest jobs across agent restart.** Today the unsaved card lives only in memory (`README.md` §5; job state in `src/prd_demo/api.py`). If the process exits before swipe, the three-point summary and Layer 2 match are lost (no `SRC-` id, by design, but the *work* should still come back). Write a recoverable job file under the pack or cache (e.g. `indexes/jobs/` or the cache dir) and reload it on `serve`. Add a pytest that creates a ready job, tears down the app, starts a new one on the same pack, and gets the same card.

2. **Harden the offline summarizer on real PDFs, and add one non-synthetic fixture to CI.** `src/prd_demo/summarize.py` (`offline_summary`, `_pick` / `_compose`) did well on the shipped four-page fixture, but the last novelty sentence already shows an extractive seam (“First, the authors release…”). Add a regression test (and, if licensing allows, a small real OA PDF under `fixtures/pdfs/` or a documented local path) so two-column layout fragments and missed authors fail the test. Keep the provenance label.

3. **Disambiguate Layer 2 citations when first author + year collide.** ROUND1-REPORT flags Hendrycks 2021 MATH vs MMLU. In `src/prd_demo/connect.py` (`find_citation`, `_in_references`, `match_library`), require a title token or venue cue before claiming a citation, and add a unit test with two library records that share surname+year.

4. **Trim or pin the UI test-dependency advisories.** In `/tmp/round1-run/web`, `npm audit` reported critical `tinypool` issues via `vitest`. This does not ship in `web/dist`, but round 2 should upgrade or pin `web/package.json` so `npm ci && npm test` is clean, without a forced breaking upgrade as the only note.

5. **Make browser swipe verification part of the default review path, or clearly optional with a one-command setup.** `scripts/e2e_browser.py` already covers drag-right / drag-left and Layer 2 empty states, but it is optional and needs Playwright + Chrome. Add Playwright to an extra optional extra, or document a single install line, and run it in CI when Chrome is present. Do not let `smoke.sh` be the only happy-path script: it switches the *running* agent’s pack (`scripts/smoke.sh` header) — document that warning more loudly, or make it use a separate port.

6. **Correct the round-1 report / README wording about the scheduler.** The cron job *does* fire while the agent is open (`api.py` `scheduled_send`). Replace “never observed firing” with “fires at `digest_time` local time only while `prd-demo serve` is running; not an OS login item.” Optionally log a one-line “next daily refresh at …” on startup to make this obvious in a demo.

### Nice-to-have

- Optional DOI / URL / title ingest (rubric optional path for R1).
- A helper script or short README blurb to start Mailpit and open `http://127.0.0.1:8025`, so reviewers who do not know `aiosmtpd` can still open a real inbox.
- Friendlier novelty/explanation stitching so extractive points do not start with leftover list adverbs (“First,”).
- Packaging: resolve `DEMO_ROOT` / `WEB_DIST_DIR` safely if the package is ever installed non-editable (`config.py` `parents[2]` assumes the repo layout).
- Silence or update the FastAPI `TestClient` httpx deprecation warning.
- Keyboard-swipe and Reveal-in-folder checks on Windows/macOS, when those machines are available.
- Leave EndNote/Zotero, OCR, payments, and remote-model opt-in as later work unless product scope changes; the remote-model stub should stay refused until a clear “text leaves this machine” acknowledgement exists.

---

## Overall

The first-pass demo is a complete, local, reviewable loop: drop PDF → three-point summary → three×three drill-down → library vs casual → daily-refresh email from the library, with a visible free/paid split and solid error handling. Tests passed in a clean install; live API and pack files agreed with the README except for the scheduler-firing note, which this review found works.

**Recommended action for round 2:** keep the architecture; do not rebuild. Land the should-fix items (unfiled-job persistence, real-PDF summarizer regression, citation disambiguation, npm audit, documented e2e/smoke pack-switching hazard, scheduler docs). Re-review against the same rubric; the acceptance bar is already met.
