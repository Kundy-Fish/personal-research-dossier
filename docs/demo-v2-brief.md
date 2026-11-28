# Personal Research Dossier — Demo V2 brief

This brief captures redesign feedback from the owner (28 Nov 2026, Hong Kong time). V2 is a visual and interaction revision of the accepted V1 PC-side demo. V1 stays untouched in `demo/`. All V2 code lives in `demo-v2/`.

Implementation: GPT does the first-pass build; Gemini does the second-pass revision. Claude Code is not involved in V2 (later review rounds are planned for V3–V5).

## Inherited constraints (do not regress)

- Local-first: the pack folder on disk is the only source of truth. The web page is only an entry point. Nothing durable is stored in the browser.
- Offline simple summarization is the default (deterministic extractive summarizer when no local model is running). No API keys, no cloud model calls, no credentials.
- Reuse V1’s agent, pack format, ingest, and fixtures where they still fit. Change the UI and the interactions below; do not rewrite the storage model without a clear reason.
- Everything committed to the repo is in English.

## Layout

### Left (one or two panels only)

Replace the V1 left shelf stack with a tighter layout of **at most two** refined panels:

1. A literature list (library papers in the pack).
2. An interactive **3D citation / reference network**.

The 3D network belongs on the **left**, not the right. Nodes must have a continuous idle animation — smooth and silky — and must not freeze when the pointer is elsewhere. Interactions (hover, select, gentle rotate/zoom) stay on this left side, alongside the literature list. Do not add extra left-hand sections.

### Right (open redesign)

The right side is free to redesign. The owner judged the V1 palette not premium enough. Use a more advanced, cooler color scheme (deeper contrast, restrained accents, no toy-like brights). Aesthetic judgment is allowed, as long as the left-side rules and the features below remain clear.

Suggested right-side content, not a mandatory widget list: the selected paper’s three-point summary (see below), golden quotes visible on the page, and source-trace previews. Daily-refresh *push* is out of scope (see next section).

### Bottom bar

A single updating line that titles the personal research dossier as a whole, in the voice of a short identity statement, for example: “You are an expert in X, focused on Y.” It must change as papers are added or filed, and stay to one line.

## Feature changes

### 1. Golden quotes stay on the page; no daily push

Keep golden quotes / standout sentences visible in the web UI.

Do **not** implement daily push notifications, email sending, or a “send now” push path in V2. Push is deferred: it would need a later mobile app for smoother interaction. State this decision plainly in the UI (a short note is enough), so a reviewer can see that quotes are on-page by design and that push is intentionally postponed.

On-page preview of quotes is fine. Do not require Mailpit or SMTP.

### 2. Three summary points as a roadmap, plus a provenance / traceability graph

Keep the three high-focus points per paper (methodology, explanation, novelty — or the V1 equivalents). Present them as a **roadmap / flow**, not a flat list: a visible sequence or path the reader can follow.

Also show a **provenance / traceability graph** that links each point back to its evidence in the paper (pages, figures, tables, or results). Where a point traces back to a specific figure or result, show a supporting expanded image and make the source **clickable**. The reader should be able to jump from the point to the evidence.

If a fixture PDF has no extractable figures, use an honest empty or placeholder state rather than inventing artwork. Prefer real extracted page renders or figure crops from the local PDF when available.

### 3. 3D citation network

Build the graph from pack records and citation / reference links already in the dossier (seed pack plus newly ingested papers). Visual quality bar: idle motion, smooth transitions, no janky start-stop. Selecting a node should sync with the literature list (and the right-side paper view when a paper is selected).

## Out of scope for V2

- Mobile app, OS notifications, and any production email or push service.
- Cloud accounts, payments, or a new premium-gating redesign (the V1 paid-badge model may stay or be quietly de-emphasized; do not add a live payment flow).
- Claude Code review, and any V3–V5 work.

## Run and delivery

- Serve locally (loopback), same spirit as V1 (`prd-demo` or a V2 equivalent). Document exact run steps in `demo-v2/README.md`.
- Add a short `demo-v2/ROUND1-REPORT.md` (GPT) or `ROUND2-REPORT.md` (Gemini) when a pass is done: what landed, what was stubbed, deviations, how to run it.
- Write only under `demo-v2/` and this brief. Do not edit `demo/` or other docs unless asked.

## Acceptance snapshot

V2 is ready for review when all of the following are true:

- Left side shows at most two panels, including a 3D citation network with idle animation.
- The palette reads more premium and cooler than V1.
- Golden quotes are visible on the page, and the UI notes that daily push is deferred.
- The three points use a roadmap/flow layout, with clickable source traces and images when a figure or result is available.
- The bottom line states a short, updating dossier identity.
- Data stays on disk; summaries still work offline.
