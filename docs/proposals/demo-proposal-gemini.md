# Demo Proposal: An EndNote-Strengthened Personal Research Dossier (PC-Side)

This proposal answers the design brief for a working PC-side demo of the Personal Research Dossier: a personal, local-first evidence layer that sharpens a reference manager such as EndNote, rather than a cloud research agent. It follows the brief’s six constraints, uses a subset of the v0.1 pack schema in `docs/dossier-outline.md`, and stays consistent with the project’s local-agent plus lightweight web-UI architecture. The demo must prove one loop in under three minutes: drop a paper, read a professional three-point summary, drill through three tight layers of three options each, swipe the paper into a local library or a casual-reading shelf, and trigger a daily-refresh email drawn from that library.

## Demo scenario and seed pack

The scripted persona is a researcher building a pack on construct validity and benchmark leakage in LLM evaluation—the same topic used in the v0.1 outline. Before the demo starts, a seed pack already lives in a folder on the laptop: ten bibliographic source records, human-written three-point summaries, and a small graph of typed edges (continues, complements, contradicts), some marked `human-confirmed` and some `ai-candidate`. The live drop is an eleventh public PDF (or its DOI/arXiv id) chosen so that the seed graph already contains at least one plausible edge of each type. The presenter can still run summarization live; pre-authored edges are a reliability net so Layer 2 is never empty on stage.

The UI copy should say, once, that EndNote or Zotero remains the bibliography of record. This folder is the evidence layer: summaries, shelves, and relations the reference manager does not keep.

## A. Step-by-step demo UI flow

All screens are served at `http://127.0.0.1` by a local agent. There is no account, no hosted backend, and the pack path is always visible in the footer.

### 1. First launch — choose a local folder

On first run the window is a single setup screen: “This dossier lives in a folder on this computer.” The user picks an existing pack directory or creates one, or clicks **Load the demo seed pack**, which copies the ten-paper pack to a chosen path. The screen states that the web page is only an entry point and that records are ordinary Markdown and YAML files. **Open dossier** starts the agent and goes to Home.

### 2. Home — inbox, shelves, and import

Home has three regions.

- **Inbox / drop zone (center).** A large target: “Drop a PDF, or paste a DOI or arXiv id.” A quieter control, **Import RIS / EndNote XML**, opens a file picker. This is the “strengthens EndNote” moment: a bibliography export becomes source records in the pack, without replacing the reference manager.
- **Shelves (left).** Two lists: **Library** (core) and **Casual reading**, with counts. Seed papers are already on Library. Clicking a shelf item opens that paper’s summary card (the same card used after a new drop).
- **Daily refresh (top right).** Status such as “Tonight’s digest: 20:00, local time” and two actions: **Preview today’s refresh** and **Send now**. A small “Paid in production — unlocked for this demo” label sits beside them.

Keyboard focus lands on the drop zone so the presenter can start immediately.

### 3. Ingest — progress, not a spinner void

Dropping a PDF or submitting a DOI opens an ingest strip on the same page, not a dead wait:

1. Extracting text (or resolving the DOI/arXiv record).
2. Writing a draft `sources/SRC-XXXX.md` into the pack folder.
3. Generating the three-point summary.
4. Matching the draft against the local library for Layer 2.

Bibliographic fields (title, authors, year, identifier) appear as soon as they exist. If PDF text is weak or the DOI cannot be resolved, the UI says so and still offers a manual title paste; it does not invent a paper. The draft source is already on disk, so a crash does not lose the file. The card appears only when the three-point summary is ready, typically a few seconds with a local model.

### 4. Summary card — three points, then three layers

The card is the demo’s home screen for a paper. The header is bibliographic: title, authors, year, DOI or arXiv id, and the local `SRC-` id. Beneath it is a **very concise three-point summary**, labeled exactly as in the brief:

1. **Methodology** — design, data, and comparison, in one or two sentences.
2. **Explanation** — what the paper actually argues or shows, and how the result is supposed to follow.
3. **Overall novelty** — what is new relative to common practice, stated professionally, without hype or oversimplification.

No long report is shown by default (convergence-first). Under the three points are three layer tabs, only one active at a time:

- **This paper** (Layer 1, default)
- **In your library** (Layer 2)
- **Beyond your library** (Layer 3)

Each tab reveals **exactly three options**. Options are compact buttons or rows, not essays. Choosing one expands a panel under the card; **Collapse** returns to the three options. The three-point summary stays visible. Swipe controls remain pinned under the card the whole time: **Casual reading** on the left, **Add to library** on the right, with arrow-key hints.

### 5. Layer 1 — single-paper view (three fixed options)

Layer 1 options are fixed and map onto the three summary points:

1. **Methods and setup** — datasets, baselines, procedure, and what was actually measured.
2. **How the argument works** — key results and the chain from method to claim, with page or figure locators when extraction found them.
3. **Novelty, assumptions, and limits** — what is new, what is assumed, and what the paper does not establish.

The expanded panel is a short professional brief (about a half page of screen, not a recap of the PDF). Quoted or closely paraphrased lines, when used, show a locator (`p. 6`, `Table 2`). If a locator cannot be grounded in the extracted text, the line is visually marked **ungrounded** rather than dressed up as a citation.

### 6. Layer 2 — connections to the existing knowledge base (three typed options)

Layer 2 always has three slots, typed to the dossier’s relation vocabulary:

1. **Continues / builds on** — a library paper this work extends or depends on.
2. **Complements / supports** — a library paper that bears on the same claim from another angle.
3. **Tensions / contradicts** — a library paper that sits in real disagreement, not merely a different topic.

Each option shows the related paper’s short title, year, and `SRC-` id. The expanded panel states the proposed relation in a few sentences and labels it **AI-candidate** or **human-confirmed**. If the live matcher finds several candidates for one slot, the demo picks among the top matches (partly random among the top three, as the brief allows) so a second drop of the same paper can surface a different neighbor. If a slot has no honest match, the option stays visible and reads **No strong contradiction in your library yet** (or equivalent). The system must not invent a library paper or a conflict.

This is also the natural place to glance at a shelf: a click on the related `SRC-` id opens that paper’s card in a stacked view, and **Back** returns to the new paper. No force-directed graph is required for the demo; a three-row relation list is the product, not a visualization.

### 7. Layer 3 — new viewpoints outside the knowledge base (three options)

Layer 3 is explicitly outside the pack. Its three slots are fixed; the content is generated and **labeled as hypothesis, not evidence**:

1. **A gap this paper leaves open** — a precise question the work does not close.
2. **A follow-up test** — one concrete measurement, ablation, or replication the user could run or look up.
3. **An adjacent thread not in your library** — a neighboring literature direction, with at most one or two suggested starting citations from model knowledge, each marked **not in this pack, unverified**.

The presenter should say these aloud as suggestions. Nothing in Layer 3 is written into the pack until the user swipes, and even then it is stored as a candidate note, never as a claim. Deep expansion stops here: there is no fourth layer and no open-ended chat in the demo.

### 8. Swipe — library or casual reading

When the user has seen enough, they decide. On a PC this must work three ways, all equivalent: drag the card left or right, press `←` / `→`, or click the two buttons.

- **Right — Add to library (core).** The draft becomes a first-class source on the Library shelf. The three-point summary and Layer 1 notes are written onto `sources/SRC-XXXX.md`. One evidence record may be created for a grounded excerpt. Layer 2 edges are appended to `indexes/graph.json` as `ai-candidate` unless they were already confirmed. A short toast: “Added to your library as SRC-00XX. Two candidate links pending review.” An optional one-click **Confirm** / **Dismiss** on those edges is enough; a full review inbox is out of scope.
- **Left — Casual reading.** The source is kept on the Casual shelf with its three-point summary, tagged so it is not treated as core evidence. Layer 2 edges are not committed (or are stored as hidden weak links and excluded from digests and default Layer 2). Casual items can later be promoted with **Move to library**.

An **Undo** toast (about eight seconds) reverts the shelf write. After a decision, Home updates the counts and the drop zone is ready again. The just-saved paper is highlighted on its shelf so the add is visible in the file tree and in the UI.

### 9. Daily refresh — in-app preview and email

From Home, **Preview today’s refresh** opens a card that looks like a daily quote, but the quote is from the user’s own library, not the open web. A typical card contains:

- A one-line hook taken from a core paper’s **Overall novelty** point, or from a short claim stub if one exists.
- The paper title, year, and `SRC-` id.
- One sentence of pack context: a confirmed or candidate connection to another library paper.
- A local deep link (`http://127.0.0.1:.../src/SRC-00XX`) that opens the same summary card.

The item is chosen from **Library** only, not Casual, and should rotate so the paper just dropped is not always the one emailed. **Send now** delivers that card to an address configured in a simple local settings pane (recipient, send time, SMTP host, and credentials stored only on the machine). In the live demo the presenter sends the mail and opens the inbox on the same PC. If SMTP is not configured, the UI still shows the preview and explains that nothing left the machine. A local scheduler (“every day at 20:00”) is the same job as **Send now**, so the periodic path is real, not a mock clock.

### 10. Failure states the demo should show, or at least survive

- Unreadable PDF or paywalled DOI: clear error, keep the draft source, offer a manual abstract paste.
- Local model not running: a single diagnostic (“Ollama is not reachable at …”) and a retry, not a generic failure.
- Empty library on Layer 2: all three slots use the honest empty state; Layer 3 still works.
- SMTP failure: preview remains, send error is explicit.

## B. Minimal build for a working PC-side demo

### Architecture

The demo is two local processes and one user-owned folder:

```text
Laptop
├── <pack-root>/          # v0.1 evidence pack (source of truth)
├── prd-agent             # local agent: ingest, LLM, pack I/O, digest mail
└── prd-ui                # localhost web UI; no long-term storage of its own
```

The UI talks only to the agent on localhost. The agent is the only writer of pack files. Closing the browser does not delete data; stopping the agent only stops new ingest and mail.

### Tech stack

- **Agent:** Python 3.12, FastAPI, Uvicorn. PDF text with PyMuPDF; DOI/arXiv metadata with Crossref or OpenAlex (metadata only). RIS and EndNote XML import with a small parser (real, narrow). YAML/Markdown I/O with PyYAML and a front-matter helper, writing the v0.1 file shapes.
- **Model:** Ollama on the same laptop as the default (a mid-size instruct model such as Qwen2.5 or Llama 3.1). Prompt templates live in the repo. An optional OpenAI-compatible endpoint may be filled in by the user, off by default, behind an explicit “paper text will leave this machine” toggle. There is no project-hosted model and no pack upload.
- **Matching:** For Layer 2, start with bibliographic overlap (shared authors, cited identifiers when present, title/abstract lexical overlap) plus one LLM rerank against the ten seed summaries. Do not build GraphRAG, a vector database, or community detection for this demo. A rebuildable embedding cache may be added later; it is not required to ship the loop.
- **UI:** Vite, React, and TypeScript, served by the agent or a local static server. No component library is required. Swipe should work with pointer drag, buttons, and arrow keys.
- **Mail and schedule:** A CLI/job `prd digest --preview|--send`, the same code as the UI buttons, plus a local daily schedule (APScheduler in the agent, or a documented system cron calling the CLI). Outbound mail via user SMTP (`aiosmtplib`). No third-party email SaaS.

A single `prd demo` command should create a virtualenv if needed, start the agent, and open the browser on the localhost URL.

### Data model (v0.1 subset)

Use the pack layout, not a side SQLite source of truth.

- `dossier.yaml` — pack id, timestamps, ID counters, dossier list.
- One topic dossier, e.g. `dossiers/llm-eval-bias/dossier.md`, as the human overview.
- `sources/SRC-XXXX.md` — bibliographic front matter, `shelf: core | casual`, the three-point summary, optional Layer 1 notes, and generation provenance (model name, prompt id, time). Optional `file:` pointer into `sources/files/SRC-XXXX/`.
- `evidence/EV-XXXX.md` — only when a grounded excerpt is kept on a core swipe (type `excerpt`, with `sources: [{id, locator}]`).
- `indexes/graph.json` — a simple edge list: `from`, `to`, `rel` (`continues` | `complements` | `contradicts`), `status` (`ai-candidate` | `human-confirmed`), optional `weight`, and a short rationale. This is a derived file the agent regenerates or patches; it must be rebuildable from source annotations if deleted.
- `logs/changelog.md` — append ingest, swipe, and digest events.
- `tags/vocabulary.yaml` — reuse the controlled namespaces already specified (`source-type/`, `status/`, `topic/`).

Claims and open questions may be omitted from the first demo, with one hook: a core swipe may append a single draft claim stub to the dossier if time allows. Do not invent IDs in the UI; only the agent allocates `SRC-` / `EV-` counters.

### Local agent surface

A small API is enough:

- `POST /ingest` (multipart PDF, or `{doi|arxiv|ris}`) → job id
- `GET /jobs/{id}` — progress and resulting `SRC-` id
- `GET /library` — shelves and counts
- `GET /papers/{src_id}` — card payload (summary and the 3×3 option titles)
- `GET /papers/{src_id}/layers/{layer}/options/{n}` — expanded panel body
- `POST /papers/{src_id}/swipe` — `{ direction: "core" | "casual" }` and `POST .../undo`
- `POST /edges/{id}/review` — confirm or dismiss a candidate edge
- `GET /digest/preview` and `POST /digest/send`
- `GET /pack` — path, schema version, model status

Prompts should ask for the three labeled points and for Layer 1/3 panels in a strict JSON schema, then be validated before anything is written. Store the raw model output in a sidecar or log so a bad parse can be retried without re-reading the PDF.

### What to build versus stub

**Build for real (the demo does not work without these):** pack read/write and ID allocation; PDF and DOI/arXiv ingest; RIS/EndNote XML import of bibliographic records; local (or user-endpoint) three-point summarization and Layer 1 panels; Layer 2 matching against the on-disk library, including honest empty slots; Layer 3 hypothesis panels with unverified labels; swipe persistence to the two shelves; the localhost UI flow above; digest preview plus one real SMTP send and a daily schedule; provenance fields on generated text; the seed pack and a one-page demo script.

**Stub or defer (visible, but not implemented):** two-way EndNote or Zotero sync (the import path is the only live connector; a “Sync with EndNote” control may explain that it is a later paid convenience); accounts, cloud sync, and payments (replace with the unlocked-for-demo label); MCP server exposure of the pack; OCR / image ingest; open-web retrieval for Layer 3 (use the local model, labeled as hypothesis); full claim–evidence authoring UI; GraphRAG or a graph canvas; multi-device ID allocation; team sharing.

### Build order and effort

Estimates are for one developer who already has Ollama running, in working days:

1. Pack subset, seed library of ten sources, and pre-authored Layer 2 edges for the scripted drop — 0.5 day.
2. Agent skeleton, pack I/O, and `prd demo` launch — 0.5 day.
3. PDF / DOI ingest and RIS/EndNote XML import — 1 day.
4. Summary prompts, ingest progress, and the summary card — 1 day.
5. Layer tabs, three-options-and-expand/collapse, Layer 1 panels — 1 day.
6. Layer 2 matcher and empty states; Layer 3 prompts and labels — 1 day.
7. Swipe, shelves, undo, candidate-edge confirm/dismiss — 0.5–1 day.
8. Digest preview, SMTP send, and daily schedule — 0.5–1 day.
9. Failure copy, keyboard swipe, demo rehearsal, and a short README for running locally — 0.5 day.

A complete loop is about **7–9 days**. A thinner stage path (5 days) still builds ingest, the card, all three layers, swipe, and **Send now**, but can freeze Layer 2 on pre-authored edges for the scripted PDF and treat live matching as a best-effort extra. Rehearse once with the model cold and once with SMTP actually delivering mail.

## Business model, as shown in the demo

The brief’s split should be visible without building billing. **Free / core:** drop or import, three-point summary, Layer 1, swipe into a local pack. **Paid / subscription (unlocked in the demo):** daily-refresh email, Layer 2 cross-library analysis, and Layer 3 viewpoints. The UI can mark Layers 2–3 and the digest with a “Paid in production” chip so the business model is part of the story, while the working demo still shows the full loop.

## What would make the demo succeed

The demo succeeds if a viewer can see, without a slide deck, that this is not another Deep Research report and not a replacement for EndNote: a paper becomes a professional three-point card, three short layers of three options, a binary shelf decision, and a later email that quotes the user’s own library—all written as ordinary files in a folder on the laptop. If that loop is reliable on a single PC, with honest empty states and grounded locators, the demo has done its job.
