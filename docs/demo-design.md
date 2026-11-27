# Demo Design Spec: Personal Research Dossier (PC-Side Demo)

**Status:** Agreed implementation spec for the first build.
**Sources:** [demo-brief.md](demo-brief.md), [demo-proposal-gemini.md](proposals/demo-proposal-gemini.md), [demo-proposal-gpt.md](proposals/demo-proposal-gpt.md), [evaluation-criteria.md](review/evaluation-criteria.md). Where the proposals disagree, this file is the decision. The brief wins over both proposals; Doubao's rubric is the acceptance bar.

**Goal.** A researcher on a single laptop completes one loop in about five to seven minutes: drop a PDF, read a professional three-point summary, drill three layers of three options, swipe the paper into *Library* or *Casual reading*, and open a daily-refresh message drawn from that library. The web page is only an entry point; the evidence pack on disk is the system of record.

**Non-goals.** Live EndNote/Zotero sync, accounts, hosted backends, OCR, a graph canvas, team sharing, payment providers, and real production SMTP credentials.

## 1. Step-by-step UI flow

All screens are served at `http://127.0.0.1:8787`. No account. The pack path stays visible in the footer, with *Reveal pack in folder*.

1. **First launch.** A setup screen: "This dossier lives in a folder on this computer." The user creates a pack, opens an existing one, or clicks *Load the demo seed pack* (copies the shipped Markdown/YAML seed into the chosen folder). The screen states that the page is only an entry point and that records are ordinary files. Model health (Ollama) is shown but does not block opening the pack. *Open dossier* goes to Home.

2. **Home.** Center: a drop zone — "Drop a PDF, or choose a file already on this computer." Left: *Library* and *Casual reading* counts; seed papers start on Library. Top right: a *Daily refresh* strip, badged *Premium — unlocked for this demo*, with *Preview today's refresh* and *Send now*. A quiet line notes that EndNote or Zotero remains the bibliography of record; this folder is the evidence layer. Keyboard focus lands on the drop zone.

3. **Ingest.** Dropping a PDF opens a progress strip on the same page: extracting text → hashing → writing the three-point summary → matching the library for Layer 2. Bibliographic fields appear as soon as they exist. No `SRC-` id is allocated until the swipe (abandoned drops must not burn ids). Re-dropping the same SHA-256 offers to open the existing record. Scanned or empty PDFs fail with "no extractable text"; the user may paste a title/abstract or cancel. A model outage is a single diagnostic with Retry; the user can still file the paper without AI text.

4. **Summary card (main screen).** Header: title, authors, year, identifier if any. Then exactly three labelled points, always in this order: **Methodology**, **Explanation**, **Overall novelty**. Each point is a short professional paragraph (about two to four sentences, roughly 40–80 words), specific to this paper, optionally with a locator such as `pp. 4–6`. No long report by default. Below: three tabs, one active; swipe controls stay pinned: *Casual reading* on the left, *Add to library* on the right, with arrow-key hints. Paid tabs show a *Premium* badge and stay usable while `demo_unlock_premium` is on; if the flag is off, those tabs show a one-line locked state and the free path still works.

5. **Three layers × three options.** Options are compact rows. Choosing one expands a short panel under the card; *Collapse* returns to the three options. The summary stays visible. Option bodies may load lazily. Failures in Layers 2–3 must not block Layer 1 or the swipe.

   - **Layer 1 — This paper** (free). Grounded only in the dropped document.
     1. *Methods and setup* — design, data, baselines, what was measured.
     2. *How the argument works* — how the result is supposed to follow.
     3. *Novelty, assumptions, and limits* — what is new, what is assumed, what is not established.
     Closely paraphrased lines show a locator; ungrounded lines are marked **ungrounded**.

   - **Layer 2 — In my library** (paid, unlocked in the demo). Grounded only in pack records tagged `shelf/library`. The model may cite only ids the agent supplies; unknown ids are stripped.
     1. *Continues / builds on* — one library paper this work extends.
     2. *Complements / same thread* — one or a few library papers on the same claim or topic.
     3. *Tension / complicates* — one library paper in real disagreement, not merely a different topic.
     Each option shows title, year, and `SRC-` id. If a slot has no honest match, it stays visible ("No strong contradiction in your library yet"). The system must not invent a library paper. Empty library: all three slots use that honest empty state; Layer 3 still works. A click on a related `SRC-` opens a read-only peek; *Back* returns to the unsaved card. No graph canvas.

   - **Layer 3 — New viewpoints** (paid, unlocked in the demo). Explicitly outside the pack; each item is labelled **Hypothesis, not evidence**.
     1. *A gap this paper leaves open*
     2. *A follow-up test* — one concrete measurement, ablation, or replication.
     3. *An adjacent thread not in your library* — at most one or two suggested starting citations from model knowledge, marked **not in this pack, unverified**.
     No live web search. Nothing from Layer 3 is written as a claim.

   Slot *titles* are fixed so the UI is learnable. Slot *content* is deterministic for a given paper and pack (seeded by the file `content_hash`), so reviews are reproducible. This is documented; there is no silent reshuffle on refresh.

6. **Swipe.** Three equivalent controls, all required: pointer-drag left/right on the card, `←` / `→`, and the two buttons. Right / `→` / primary button = add to personal library. Left / `←` / secondary button = keep as casual reading. Short accidental drags ask for confirm. This is not a Tinder stack: after a decision, the user returns to Home. An *Undo* toast (about eight seconds) reverts the shelf write.

   - **Library.** The agent allocates the next `SRC-` id, copies the PDF into `sources/files/SRC-XXXX/`, and writes `sources/SRC-XXXX.md` with bibliographic front matter, the three-point summary, Layer 1 notes, provenance, and tag `shelf/library`. One optional `evidence/EV-XXXX.md` may hold a grounded excerpt. Layer 2 proposals are stored as `ai-candidate` relations in `indexes/relations.jsonl`. A toast names the id and path. Casual items can later be *Moved to library*.
   - **Casual.** Same `SRC-` file and PDF copy, tag `shelf/casual`, short annotation. No relations committed to default Layer 2 or the digest rotator.

7. **Shelves.** Separate Library and Casual lists. Rows show year, title, `SRC-` id, and whether a three-point summary exists. Opening a row shows the same card (read-only if already filed, with a promote action for casual items). *Reload pack* re-reads disk after an external Markdown edit.

8. **Daily refresh.** *Preview* shows the exact subject and body that will be produced: a short, quote-like hook from one *Library* item (not Casual), the title / year / `SRC-` id, two or three supporting bullets (pack context, not a new essay), and a localhost deep link to that card. Rotation skips items featured in the last seven days (or the library size if smaller). *Send now* always writes `exports/digests/YYYY-MM-DD-SRC-XXXX.eml` and a sibling `.html` in the pack, which the reviewer can open as a real message. If a local catcher (Mailpit or equivalent at `127.0.0.1:1025`, no credentials) is running, the same message is also handed to that SMTP stub. Preview does not send. Empty library: a clear "library empty" state, no generic quote. A local 08:00 schedule may run while the agent is up; *Send now* is the official demo path. The UI states that only the short digest leaves the machine, never the PDF or the pack.

9. **Settings.** Pack path, model endpoint and name, optional localhost SMTP host/port (no credentials required for the default catcher; no production secrets in the repo or the pack), digest time, `demo_unlock_premium`, *Reveal pack in folder*. Machine-local config lives at `~/.config/prd-demo/config.yaml` (or the OS equivalent), never inside the pack.

## 2. Tech stack

Minimal, all local:

| Layer | Choice |
| --- | --- |
| Agent | Python 3.11+, FastAPI, Uvicorn, Pydantic. One command: `prd-demo serve`. |
| Pack I/O | Markdown + YAML on disk (PyYAML). No SQLite source of truth. |
| PDF text | PyMuPDF. Digital PDFs only. |
| Model | Ollama at `127.0.0.1:11434` by default (`qwen2.5:14b`, or `llama3.1:8b` if RAM is tight). Prompts live in the repo and ask for strict JSON; the agent validates before display or write. An optional user-owned OpenAI-compatible endpoint is off by default and requires an explicit "paper text will leave this machine" acknowledgement. No vendor key is shipped. |
| UI | Vite, React, TypeScript, small hand-written CSS. In the demo build, the agent serves the compiled static files on `127.0.0.1:8787` so Node is not required at showtime. |
| Mail | Generate `.eml` + HTML on disk (required). Optional SMTP to a localhost catcher (Mailpit recommended, no credentials). No cloud mail SaaS, no shipped passwords. |
| Scheduler | APScheduler in the agent process, documented as "runs while the agent is open." |
| Bind | Hard-coded `127.0.0.1`. CORS only the local UI origin. No auth (no remote surface). |

A single README path should create a virtualenv, install the package, start the agent, and open the loopback URL. Extracted text and raw model JSON may be cached under `~/.cache/prd-demo/` by `content_hash` and can be deleted at any time.

The agent is the only writer of pack files. The UI stores nothing durable in `localStorage` or IndexedDB. Suggested local API: `GET /api/health`; `POST /api/ingest` (PDF upload or absolute local path → job id); `GET /api/jobs/{id}`; `GET /api/papers/{src_id}` and layer option bodies; `POST /api/cards/{id}/decision` (`{ "shelf": "library" | "casual" }`) plus undo; `GET /api/shelves/{library|casual}`; `GET /api/records/{id}`; `POST /api/pack/reload`; `GET /api/digest/preview` and `POST /api/digest/send`; `GET/PUT /api/settings`.

## 3. Folder layout

Implementation root (create this tree; do not invent a second app path):

```text
/workspace/personal-research-dossier/demo/
├── README.md                 # install, Ollama, Mailpit, fixture note, 5–7 min script
├── pyproject.toml
├── src/prd_demo/
│   ├── __main__.py           # prd-demo init | serve
│   ├── api.py
│   ├── ingest.py
│   ├── summarize.py          # 3-point + Layer 1 prompts
│   ├── connect.py            # Layers 2–3, id validation, empty states
│   ├── pack.py               # v0.1 subset read/write/validate
│   ├── digest.py
│   ├── mailer.py             # .eml/HTML writer + optional localhost SMTP
│   └── config.py
├── web/                      # Vite + React UI
├── prompts/                  # versioned prompt templates
└── fixtures/seed-pack/       # Markdown/YAML only; no copyrighted PDFs
```

The user's pack is a folder they choose, not a database inside `demo/`:

```text
<pack-root>/
├── dossier.yaml              # pack id, schema 0.1.0, id counters
├── README.md
├── dossiers/                 # one topic overview (seed: LLM-eval / leakage)
├── sources/                  # SRC-XXXX.md and files/SRC-XXXX/
├── evidence/                 # optional EV-XXXX.md excerpts
├── tags/vocabulary.yaml
├── logs/changelog.md
├── indexes/                  # generated: relations.jsonl, digests.jsonl, …
└── exports/digests/          # written .eml and .html messages
```

Machine-local, outside the pack: `~/.config/prd-demo/config.yaml`, `~/.cache/prd-demo/`.

The seed pack ships at least four library sources on one adjacent topic (enough for Doubao's Papers B–D), with human-written three-point summaries and a few pre-authored Layer 2 relations. No third-party PDFs in the repo. The README names one open-access paper the presenter can drop as Paper A, and one clearly unrelated paper as the contrast (Paper E). If a permissively licensed fixture PDF is added later, it lives under `demo/fixtures/` and is documented.

## 4. Data model

Follow the v0.1 subset in `docs/dossier-outline.md`. The agent allocates pack-global ids from `dossier.yaml` counters; models never invent ids. Generated `indexes/` can be rebuilt from Markdown and the manifest.

- `sources/SRC-XXXX.md` — bibliographic front matter, `content_hash`, optional `file:` pointer, tags including `source-type/paper` and `shelf/library` or `shelf/casual`, the three-point summary, optional Layer 1 notes, and generation provenance (model, prompt id, time).
- `evidence/EV-XXXX.md` — only when a grounded excerpt is kept (`type: excerpt` or `analysis`, with `sources: [{id, locator}]`).
- `indexes/relations.jsonl` — `from`, `to`, `rel` (`continues` / `complements` / `contradicts`), `status` (`ai-candidate` / `human-confirmed`), short rationale. Derived; rebuildable.
- Draft `CLM-` / `Q-` records are **out of the minimal demo**. A later *Save as open question* control may be stretch work.
- Casual items are omitted from relation defaults and from digest rotation.
- Core ingest-and-summarize must remain usable with `demo_unlock_premium` false. Paid views must not write records a core reader cannot round-trip.

## 5. How the six brief requirements are met

1. **Instant three-point summary.** PDF drop (or local path) is the ingest path. A progress state is required. The first visible result is three labelled points — Methodology, Explanation, Overall novelty — professional, concise, and specific to the paper. Streaming tokens is best-effort; a blocking load of about 10–20 seconds with a progress strip is acceptable. Alternative DOI/URL ingest is stretch, not required to pass.

2. **Three drill-down layers, three options each.** The three tabs and the nine slot titles in §1 are fixed and always visible as three-plus-three. Layer 1 is about this paper; Layer 2 names real library `SRC-` records when a match exists and stays honest when it does not (including an unrelated contrast paper); Layer 3 is labelled as outside the pack. Content is deterministic, not reshuffled.

3. **Swipe left/right.** Pointer-drag on the card is a required control, not a polish item, because the reviewer rubric scores button-only as Partial. Keyboard and buttons are equal fallbacks. Right = library, left = casual. Both persist on disk and survive relaunch and a browser site-data clear.

4. **Daily refresh by email.** Library-only, quote-like digest, triggered by *Send now*. Delivery artifact is a real `.eml` (and HTML) in the pack, plus optional localhost SMTP to a catcher. No real mail credentials. A scheduled job may exist but must not be the only trigger.

5. **Local-first.** The pack folder on the laptop is the system of record. Closing the browser or clearing site storage must not drop the library. No cloud account for the core path. Default model is local. The only configured egress is optional remote-model opt-in, or the digest send to a local catcher / written file.

6. **Free vs paid.** Free: ingest, three-point summary, Layer 1, swipe, shelves, pack files. Paid (badged, unlocked by a local flag): Layer 2, Layer 3, daily-refresh send. No payment vendor, no card, no account. Core flow works with the flag off.

## 6. Real vs mocked

**Real (required to ship):** pack read/write and id allocation; digital PDF ingest and hashing; local (or user-opt-in) three-point summary and Layer 1 panels; Layer 2 matching against the on-disk library with honest empty/contrast states; Layer 3 hypothesis panels with unverified labels; pointer-drag + keyboard + button swipe and shelf persistence; localhost UI on loopback; digest preview; `.eml`/HTML writer; optional Mailpit SMTP path; premium badges and `demo_unlock_premium`; seed pack; failure copy listed in §1; README that can start the demo from a clean checkout.

**Mocked or deferred:** two-way EndNote/Zotero sync and RIS/BibTeX/DOI import (Home may mention an EndNote export as a later convenience); payment, accounts, cloud sync; OCR; live web search for Layer 3; claim/question authoring UI; graph canvas; OS login-item scheduling; production SMTP / third-party mail; token streaming if the blocking progress path already works.

## 7. Where the proposals disagreed, and what was chosen

| Topic | Gemini | GPT | Decision and why |
| --- | --- | --- | --- |
| Implementation root | Unspecified agent/UI trees | `apps/demo/` | Use `demo/` at the repo root, as assigned for this build. |
| Layer 2 slots | Continues / Complements / Tensions (edge types) | Support / Tension / Same-thread (often via claims) | Merge: *Continues*, *Complements / same thread*, *Tension*. Ground in `SRC-` records, not a claim graph. Claims are not required by the brief or the rubric, so the lighter model is the buildable one. |
| Layer 3 slots | Gap, follow-up test, adjacent thread | Unclaimed hypothesis, adjacent thread, candidate open question | Take Gemini's more concrete trio. Label all three *Hypothesis*. |
| When to allocate `SRC-` | Draft file during ingest | Only at swipe | GPT. Avoids burning ids on canceled drops; extracts live in the cache until a decision. |
| How much to write on swipe | Summary on `SRC-`, optional one excerpt; claims omitted | Three `EV-` files plus an optional draft `CLM-` | Gemini-light. Enough for local-first review; defer the claim graph. |
| Option randomness | Partly random among top Layer 2 matches | Hash-stable so the card does not reshuffle | GPT. Reproducible reviews (including the unrelated-paper contrast) beat a live reshuffle. Documented as fixed slots with deterministic content. |
| Pointer-drag swipe | Required, equal to keys and buttons | "Nice-to-have" | Gemini. Doubao's R3 scores button-only as Partial. Drag must ship. |
| Email | User SMTP, schedule as a real job | Mailpit default plus SMTP settings | No real credentials. Required artifact is a generated `.eml`/HTML file; localhost catcher is optional and default. *Send now* is the demo path; the schedule is secondary. |
| DOI / RIS import | In scope as real | Stretch | GPT. PDF + local path is enough for R1; DOI would add network egress. Mention EndNote export as future work. |
| Demo length | Under three minutes | About seven | Target a complete loop in five to seven minutes, with a tighter path if the presenter skips shelf peeking. |
| Python / port | 3.12; port unspecified | 3.11+; UI on 5173 | Python 3.11+; agent serves the UI on `127.0.0.1:8787`. |

## 8. Acceptance checklist (maps to Doubao's rubric)

First-pass bar, from the rubric: **no Fail on R1–R6**, at most two Partials among R1–R6, and **no Fail on G2 or G3/G4**. This spec aims for Pass on all of them.

- **R1.** Dropping Paper A (a short digital scholarly PDF) yields three clearly labelled points — methodology, explanation, overall novelty — as the immediate result, with only a brief progress state. Each point is short, professional, and specific to this paper. No wizard.
- **R2.** All three layers are reachable from Paper A's card. Each layer shows exactly three options with distinct bodies. Against a library seeded with B–D, Layer 2 names at least one real library item by title or `SRC-` id. Layer 3 is framed as outside the pack. An unrelated Paper E does not receive a confident, specific tie to B–D.
- **R3.** Pointer-drag left and right on the card (trackpad or mouse) classifies two papers into Library vs Casual reading. Buttons and arrow keys work as fallbacks. Both states are visibly distinct, written to the pack, and still present after quit/relaunch. Casual is kept, not deleted.
- **R4.** With at least one library item, *Send now* produces an openable `.eml` (and HTML) whose body is a short daily-refresh quote from that library, not a generic headline. If Mailpit is up, the same message appears there. Preview alone is not enough. Empty library does not send a misleading generic quote.
- **R5.** Papers, summaries, and swipe decisions live in the documented pack folder. After quitting the UI and clearing the browser's site data, relaunch still restores the library. No cloud account is required for ingest-and-summarize.
- **R6.** Core ingest-and-summarize plus Layer 1 and swipe complete in a free / flag-off state with no payment step. Layers 2–3 and the daily refresh are visibly marked paid, remain exercisable in the demo via the local unlock flag, and no real card or store is required.
- **G1.** Clear `demo/` layout and a README that matches the tree. No hardcoded secrets, API keys, or mail passwords.
- **G2.** A clean PC checkout can start the UI by following `demo/README.md` alone. Tools and versions, Ollama, and the mail path (`.eml` and optional Mailpit) are documented, including what happens if the model is down.
- **G3.** The pack path is documented and accurate. The reviewer can copy or delete that folder and see the library appear or disappear accordingly. Summaries and shelf tags are visible in ordinary files.
- **G4.** README states what may leave the machine. Default ingest talks only to localhost (Ollama if used). No quiet PDF or library upload. Digest send uses only the written file and, if configured, the localhost catcher. Remote model is opt-in and labelled.
- **G5.** Unreadable file, unreachable model, and mail/catcher failure each show a clear message, do not crash, do not claim success, and leave existing library data intact. The user can still file a paper without AI text.

**Fixture note for the reviewer.** Use one primary digital PDF (Paper A), at least three same-topic library seed records (B–D), and one unrelated contrast paper (Paper E). Record filenames and titles in the review report.

## 9. Open questions

None that block this build. Defaults above should be followed. Stretch work (RIS/DOI import, draft claims, OS scheduling, a shipped OA PDF fixture) can wait until the six-requirement loop is reviewable.
