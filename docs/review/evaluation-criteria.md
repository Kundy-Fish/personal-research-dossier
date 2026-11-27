# Evaluation Criteria: Personal Research Dossier Demo

**Role of this document:** Reviewer rubric only. Another agent implements the demo; this file is used to judge whether a first-pass (and later second-pass) build meets the design brief. It is not a design proposal and does not prescribe architecture, stack, or implementation approach beyond what a reviewer must be able to observe.

**Source of truth:** [Demo Design Brief](../demo-brief.md) — *EndNote-Strengthened Personal Research Dossier*. The brief lists **six requirements**. Where later concept notes, outlines, or a proposal file differ from the brief, **the brief wins**. Do not fail the demo for omitting concept-only ideas (for example a “core vs interest” weight model, typed evidence-relation edges, or hypothesis nodes) unless those ideas are also required by the brief.

**Core concept to keep in mind while scoring:** a personal research dossier tool that *strengthens* a reference manager like EndNote — it should feel like a complement to ingesting and organizing papers, not a generic chatbot.

**Compiled:** 2026-11-27

---

## How to use this rubric

1. Set up and run the demo from a clean PC checkout, following the project’s own README or run instructions (see §G2). Record whether that worked.
2. Score each of the six brief requirements (R1–R6) as **Pass**, **Partial**, or **Fail**, using the signals below. Then score the general quality section (G1–G5) the same way.
3. Collect the evidence listed under each item (screenshots, short notes, file paths, mail artifacts, logs). Judgements without evidence should be marked inconclusive and re-tested, not guessed.
4. Fill in the [scoring summary table](#scoring-summary). Recommended bar for “acceptable first-pass demo”: **no Fail on R1–R6**, at most two Partials among R1–R6, and **no Fail on G2 or G3/G4** (setup and local-first / data-leaving checks).

**Score values (for the table only):** Pass = 2, Partial = 1, Fail = 0, Not testable = “NT” (use only if a blocking environment issue is outside the demo, and say why). Maximum: 12 (requirements) + 10 (general) = 22.

**Sample inputs for all paper-ingest tests (use the same pack throughout):**

- **Paper A (primary):** a short, real scholarly PDF with a recognizable methods section (about 4–15 pages). Prefer a fixture shipped with the repo. If none is shipped, use a locally saved open-access PDF whose title, venue, and method are obvious to a reviewer who skims the first pages. Do not use a scanned image-only PDF unless the demo claims OCR support.
- **Papers B–D (library seed):** at least three other papers in the *same or adjacent topic* as Paper A, already in the user’s local library *before* the R2 “connections” and “new viewpoints” tests. If the demo cannot pre-load a library, ingest B–D first and mark them as library items (R3), then ingest A.
- **Paper E (contrast):** a paper on a clearly unrelated topic, used to check that “connections to the existing knowledge base” do not invent a tight relationship.
- If the demo also accepts DOI, URL, or title: retry R1 once with that alternative input, in addition to PDF drop.

Record the exact filenames, titles, and DOIs (if any) you used.

---

## R1. Instant three-point summary

### Restatement

When the user drops in any paper, the demo must *promptly* produce a **very concise three-point summary** covering exactly these heads: **methodology**, **explanation**, and **overall novelty**. The wording should be refined but not oversimplified, and should have a clear professional direction (specific to the paper, not generic filler).

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | Dropping (or equivalent ingest of) Paper A yields a summary with three clearly labelled points: methodology, explanation, and overall novelty. The summary appears as the immediate result of ingest, without a long questionnaire or a multi-page wizard. Each point is short, professionally worded, and specific to *this* paper (a reviewer who opened the PDF can recognize the method and the claimed contribution). A brief loading/progress state is acceptable. |
| **Partial** | A usable summary appears, but one of the three heads is missing, mislabelled, or collapsed into a single blob; or the text is a long essay rather than three concise points; or the user must complete extra non-essential steps before any summary is shown; or the content is vaguely related but generic (could apply to many papers). |
| **Fail** | No summary is produced; ingest does not work; the output is a chatbot transcript without the three required heads; or the three points are clearly wrong about the paper in a way that a skim of the PDF would catch (wrong method, invented experiments, or novelty that the paper does not claim), with no caveat. |

### Test steps

1. Start the demo with a library that may be empty or already seeded (record which). Open the ingest / “add paper” entry point.
2. Drop or select **Paper A** (PDF). Do not fill optional metadata unless the UI requires it to proceed. Start a timer when the file is submitted.
3. Observe what appears first. Note time-to-first-summary (seconds) and whether a progress state is shown.
4. Read the three points against the PDF’s abstract and methods. Check the three heads by name (or unambiguous synonyms, e.g. “Methods” for methodology, “Novelty” for overall novelty). “Explanation” should clarify what the paper is saying or how the method works, not repeat the title.
5. If an alternative input path exists (DOI / URL / title), repeat once with that path and record whether the same three-point shape appears.
6. Optional negative check: submit a clearly non-paper file (e.g. an empty text file or a photo of a cat, if the UI allows). See G5 for error handling; do not fail R1 solely because rejected input is handled, but do fail R1 if *valid* Paper A never yields the three points.

**Expected result:** A three-point summary (methodology / explanation / overall novelty) is the immediate, visible outcome of ingesting Paper A.

### Evidence to collect

- Screenshot of the ingest control (drop zone or equivalent) and of the resulting three-point summary, including labels.
- Filename / title / DOI of Paper A; time-to-summary; whether a progress state appeared.
- One-sentence reviewer judgement on specificity (specific vs generic) and on any factual red flags vs the PDF.
- If an alternative input was tried: a second screenshot and note.

---

## R2. Three drill-down layers, exactly three options each

### Restatement

After (or from) the summary, the user can drill down through **three layers**:

1. **Single-paper view**
2. **Connections between this paper and the user’s existing knowledge base**
3. **New viewpoints outside the knowledge base**

Each layer presents **exactly three options**. Those options may be fixed or partly random.

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | All three layers exist and are reachable from Paper A’s flow. At each layer the user is offered **exactly three** options (not two, not four). Choosing an option reveals a result that matches the layer: (1) deeper content about *this* paper; (2) relations to items already in the user’s library / knowledge base; (3) viewpoints or leads that are presented as *outside* the current knowledge base. If options are partly random, a refresh or a second ingest still shows three options, and randomness is visible or documented. Layer 2, when the library is seeded with B–D, refers to at least one real library item (by title or equivalent). |
| **Partial** | The three *themes* exist but option counts are wrong (e.g. a long ungrouped list, or only two choices); or one layer is missing or merged so that “connections” and “new viewpoints” cannot be told apart; or Layer 2 never names a concrete library item even when B–D are present; or options are dummy labels that do not lead to distinct content. |
| **Fail** | No drill-down beyond the summary; only a single chat box; fewer than two of the three layers can be found; or Layer 2 “connections” are clearly fabricated against the seeded library (e.g. tight links from Paper A to unrelated Paper E only, with no way to see they are unsupported). |

### Test steps

1. Seed the local library with **Papers B–D** (same or adjacent topic as A) and confirm they are treated as library items (see R3 if that step is required). Then ingest or open **Paper A**.
2. From the summary screen, enter drill-down. Identify the three layers by label or by equivalent wording. Record the navigation path (what was clicked).
3. At **Layer 1 (single-paper view)**, count the options (must be three). Click each option. Note what is returned (e.g. a deeper look at methods, claims, figures — the brief does not fix the option names).
4. At **Layer 2 (connections to the existing knowledge base)**, count the options (must be three). Click each. Check that at least one result refers to a seeded library paper (B, C, or D) in a way a reviewer can verify (title, author, or local ID).
5. At **Layer 3 (new viewpoints outside the knowledge base)**, count the options (must be three). Click each. Check that the content is framed as going *beyond* what is already in the library (new angle, gap, or external viewpoint) — not merely a repeat of Layer 2.
6. Repeat Layer 2 once with **Paper E** (unrelated) ingested against the same B–D library, *or* open E if already ingested. Connections should be absent, weak, or explicitly cautious — not a confident, specific tie to B–D that the topics cannot support.
7. If the project claims partly random options: reload or re-open the layer once and note whether the set of three options changed.

**Expected result:** Three distinct layers; exactly three options on each; Layer 2 is grounded in the local library; Layer 3 is visibly “outside” that library.

### Evidence to collect

- Screenshots of each layer showing the option count and labels, plus one result screen per layer.
- List of the nine option labels as displayed.
- Which seeded library items (B–D) were cited in Layer 2, and the outcome of the Paper E contrast check.
- Note on fixed vs partly random options, if observable.

---

## R3. Swipe left/right: library vs casual reading

### Restatement

The user can **swipe left or right** to decide whether a paper is **added to the personal library** or **kept as casual reading**. Those must be two different outcomes, and the choice must stick.

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | A left/right swipe (or an equally direct swipe gesture on the paper/summary card) is the way to make this decision. One direction adds the paper to the personal library; the other keeps it as casual reading. After reload or a new session, the two papers appear in the corresponding places (library vs casual). The two collections are visibly distinct. Keyboard or button fallbacks may exist for accessibility, but swipe itself works on the demo’s supported pointing device (trackpad or mouse-drag is acceptable on a PC if documented or obvious). |
| **Partial** | The two outcomes exist and persist, but the control is only buttons/menus with no swipe; or swipe works only in one direction; or the labels do not match the brief (e.g. “like / dismiss” that *deletes* instead of keeping casual reading); or the choice does not survive a reload. |
| **Fail** | No way to distinguish “in my library” from “casual reading”; swipe/decision is non-functional; or both directions do the same thing; or the paper disappears entirely when not added to the library, with no casual-reading state. |

### Test steps

1. Ingest two fresh papers (or reuse A and E if not already classified). Stay on the card or screen where a decision is expected.
2. Swipe **one direction** on the first paper. Record which direction and the on-screen confirmation (if any).
3. Swipe the **other direction** on the second paper. Record the same.
4. Open the personal library list/view and the casual-reading list/view (whatever the UI calls them). Confirm each paper is in the expected place and not in the other.
5. Quit and relaunch the demo (or hard-refresh only if the README says the web page is stateless and the local store is the source of truth). Check that both classifications remain.
6. If only a mouse is available and swipe is unclear, try click-drag horizontally on the card, then check any documented fallback. Record what worked.

**Expected result:** Opposite swipes produce library vs casual reading; both states are distinct and persist locally.

### Evidence to collect

- Screenshots: swipe (or mid-gesture / confirmation), library view, casual-reading view.
- Mapping of swipe direction → outcome, as implemented (left vs right is not specified by the brief; either mapping is fine if consistent and clear).
- Note that the classification survived relaunch, and where it is visible on disk if you also inspect files for G3.

---

## R4. Daily refresh, delivered by email in the demo

### Restatement

After papers have been ingested, the demo periodically pushes **“daily refresh” summaries** — like a daily quote, but drawn **from the user’s own library** — and in this demo they are **delivered by email**.

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | With at least one paper in the personal library, the reviewer can trigger or wait for a daily refresh and **open an actual email message** (real inbox, or a local mail-catcher such as a project-provided MailHog/smtp4dev/ethereal-style inbox that shows a delivered message). The body is a short, digest-like summary and is clearly about an item (or items) **from that library**, not a generic quote or an unrelated web headline. Triggering may be a “send now / preview digest” control for demo purposes; a documented scheduled job is also fine if it can be run once on demand. |
| **Partial** | The digest content exists and is library-sourced, but is only shown in the UI (no email); or an email is sent but the content is generic / not from the library; or email sending is documented but cannot be demonstrated in the review environment without undocumented secrets; or the digest uses papers marked only as casual reading when the brief says “from the user’s own library,” with no library item included. |
| **Fail** | No daily refresh / digest feature; or no content tied to ingested library papers; or “email” is only a mocked screenshot or a disabled button. |

### Test steps

1. Ensure the personal library contains at least one classified library item (R3). Note its title.
2. Configure whatever the demo requires for mail (recipient address, local catcher). Use a throwaway or local catcher address. Follow only project documentation — do not invent a production mail setup.
3. Trigger the daily refresh (on-demand control or by running the documented one-shot job). Do not wait overnight if a trigger exists; if *only* a 24-hour schedule exists and cannot be fired early, record that as a test limitation and score Partial unless a message already arrives.
4. Open the delivered email. Check sender/recipient/subject/body. Confirm the body refers to the user’s library paper(s).
5. If possible, repeat with an empty library (or a profile with no library items) and note whether the product sends nothing, a clear “library empty” notice, or a misleading generic email (the last is a quality issue under G5 / Partial on content).

**Expected result:** A real demo email arrives, and its substance comes from the user’s library, in a short “daily refresh” style.

### Evidence to collect

- Screenshot or export of the received email (headers + body).
- Title(s) of library items that should have appeared, and whether they did.
- How the send was triggered (UI button, command, schedule) and any mail-catcher URL or mailbox used.
- Note if only an in-app preview exists (Partial).

---

## R5. Local-first: data on the laptop; web page is only an entry point

### Restatement

**All data stays on the user’s laptop.** The web page is **only an entry point**, not the system of record. Closing the browser, clearing site storage, or opening a different browser must not be what the library lives or dies on.

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | Ingested papers, three-point summaries, library vs casual decisions, and drill-down artifacts that are meant to persist are stored on the local machine (a folder, local database, or equivalent under the user’s control). The project documents the location. After quitting the UI and relaunching, data is still there. If a web page is used, wiping that browser’s cookies/localStorage (or opening a second browser) still leaves the library intact, because the source of truth is on disk via a local process. No cloud account is required for the core ingest-and-summarize path. |
| **Partial** | Data is mostly local, but some durable state exists only in the browser, or the data location is undocumented and hard to find; or a cloud login is optional but the demo defaults to remote storage without a clear local mode; or PDFs are kept locally but decisions/summaries are not (or the reverse). |
| **Fail** | The only copy of the library is in a remote service or in browser storage that disappears when the site data is cleared; or there is no way to point to files on the laptop that constitute the dossier; or the web page *is* the database. |

### Test steps

1. From the project docs, note the claimed data directory (or discover it during ingest by watching a new folder appear). Record the path.
2. Ingest Paper A (if not already), complete a swipe decision, and wait until the summary is stored.
3. Quit the UI and stop the local process only as the README says is safe (e.g. stop the dev server *after* data is written). Confirm the files or database still exist on disk and mention the paper or decision.
4. Relaunch. Confirm the paper, summary, and library/casual state are back.
5. If there is a web UI: in the browser, clear site data for that origin (or open a different browser) *without* deleting the on-disk folder. Reload the entry page. The library should still load from the laptop.
6. Confirm that core ingest-and-summarize did not require creating an account on a third-party SaaS. (A local login with no remote backend is fine.)

**Expected result:** The laptop holds the system of record; the web UI is only a window onto it.

### Evidence to collect

- Documented and actual data path; listing or screenshot of local files created after ingest (filenames, not necessarily PDF binary contents).
- Screenshot of the library after relaunch, and after browser site-data clear (if applicable).
- Note: account required? yes/no; browser-only storage? yes/no.

---

## R6. Business model: free core vs paid advanced features

### Restatement

**Free:** the core **ingest-and-summarize** flow. **Paid / subscription:** **periodic push digests**, **deeper cross-library analysis**, and other advanced features. The demo should make this split visible so a reviewer can tell what is core-free and what is paid.

### Rubric

| Result | Signals |
| --- | --- |
| **Pass** | The core path (drop a paper → three-point summary, and the basic decision to keep it) is available without a paywall. Periodic push digests (R4) and deeper cross-library analysis (Layer 2 connections and/or a clearly “deeper” library-wide analysis) are labelled or gated as paid/subscription (a visible “Pro,” “Paid,” or subscription state is enough in a demo — a real payment provider is *not* required). The reviewer can still *demonstrate* the paid features (e.g. a documented demo unlock or a clearly marked preview) in order to score R2/R4; they must not be silently indistinguishable from free features. |
| **Partial** | The features exist, but the free/paid split is not shown; or only one of the two named paid areas (digests vs deeper cross-library analysis) is identified as paid; or the *core* summary is behind a paywall while a digest is free (inverted model). |
| **Fail** | No recognition of a free vs paid split at all, and no deeper cross-library analysis or digest to attach to a plan; or the core ingest-and-summarize flow is unusable unless a paid plan is “purchased,” with no free path. |

### Test steps

1. Start from a default / free state (new profile or documented free mode). Run the core ingest-and-summarize flow on Paper A. Confirm it completes without a payment step.
2. Find how the product presents plans or feature tiers (settings, banner, README, in-UI labels). Record the wording for free vs paid.
3. Check **periodic push digests** (R4): is this marked paid/subscription?
4. Check **deeper cross-library analysis**: locate the feature (Layer 2 connections against the seeded library, and/or a separate “analyze my library” action). Is it marked paid? Trigger it under the documented demo unlock if required, and confirm it does more than restating a single paper’s summary (it should use more than one library item, or clearly attempt to).
5. Confirm there is no requirement to complete a real payment, enter a real card, or call a live store, just to *review* the demo. A fake “Upgrade” toggle is acceptable.

**Expected result:** Ingest-and-summarize works in a free state; digests and deeper cross-library analysis exist and are presented as paid; the reviewer can still exercise them for the demo.

### Evidence to collect

- Screenshot of the free core flow completing.
- Screenshot or README excerpt of the free vs paid (or Pro) distinction, including how digests and cross-library analysis are labelled.
- Screenshot of deeper cross-library analysis output, noting how many library items it used.
- Note whether a real payment rail was required (should not be).

---

## General evaluation (not a seventh brief requirement, but required to accept the demo)

These checks apply to the demo as a whole. They do not replace R1–R6. A Fail on G2 or on G3/G4 should block an “acceptable first-pass” rating even if the UI looks complete.

### G1. Code quality (reviewer’s reading, not a rewrite)

**Restatement.** The first-pass code should be readable enough to review, run, and later suggest modifications. This is not a style contest.

| Result | Signals |
| --- | --- |
| **Pass** | The repo has a clear layout and a README that matches what is in the tree. Core flows (ingest, summary, swipe, library, digest, settings) can be found without hunting through unrelated dumps. Secrets are not hardcoded (no API keys, mail passwords, or tokens in source). Obvious dead or generated clutter is not committed in a way that blocks review. |
| **Partial** | README is incomplete or stale, structure is messy but the main path can still be found, or a few development leftovers remain; no leaked secrets. |
| **Fail** | Cannot tell how to run or where the features live; or secrets / personal data are committed; or the tree is so broken that review of behavior is unreliable. |

**Test steps:** Skim README and top-level folders; search for likely secrets (`api_key`, `sk-`, passwords, `.env` committed with values); try to map each of R1–R6 to a visible module or page. Do not refactor.

**Evidence:** Notes on layout, README accuracy, and any secret or mapping problems (file paths and line references, not the secret values themselves).

### G2. Run-from-scratch setup on a PC

**Restatement.** A reviewer should be able to clone or copy the project onto a PC and reach the demo UI by following written instructions.

| Result | Signals |
| --- | --- |
| **Pass** | Following the documented steps on a clean machine (or a clean working directory) starts the local demo. Required tools and versions are listed. Any model or mail configuration is documented, including what happens if no cloud model key is provided (see G4 and G5). Sample or fixture papers, if required for the happy path, are included or clearly linked. |
| **Partial** | The demo eventually runs, but the reviewer had to guess a step, a port, or an environment variable that was not documented; or setup works only on one OS with no note of that limit. |
| **Fail** | Documented steps fail; there are no run instructions; or the demo cannot be started on a PC as a local app/entry point. |

**Test steps:** On a PC, follow the README from a fresh checkout (new virtual environment or equivalent if the docs say so). Do not use unpublished tribal knowledge. Record OS, commands, and the first successful URL or window.

**Evidence:** Commands run, success/failure, deviations from the README, and a screenshot of the first screen after a fresh start.

### G3. Local-first and data-ownership checks

**Restatement.** The user should be able to find, copy, and (in principle) remove their dossier data as ordinary files or a clearly owned local store — consistent with R5.

| Result | Signals |
| --- | --- |
| **Pass** | Data location is documented and accurate. The reviewer can copy the data folder to another path or machine *as described* and still recognize papers and decisions (or the docs honestly state the exact move procedure). Deleting or ignoring that folder (in a throwaway copy of the project, not the reviewer’s only copy) removes the library from the app after restart. No proprietary lock-in that prevents the user from seeing their papers and summaries on disk. |
| **Partial** | Data is local but opaque (undocumented binary store with no export and no folder explanation); or export exists but is incomplete (e.g. PDFs without the swipe decision). |
| **Fail** | User cannot locate or take a copy of their library as data they own; or ownership is only via a vendor account. |

**Test steps:** Locate the store (G3 + R5). Copy it if documented; or at least list it and confirm it contains identifiable paper/summary/decision data. In a *copy* of the environment, remove the store and confirm the app does not silently resurrect the library from a remote source.

**Evidence:** Path, copy/delete outcome, and whether summaries and swipe decisions are visible in the owned data (not only PDFs).

### G4. No data leaving the machine unless configured

**Restatement.** Network use is allowed only when the user (or the documented demo config) has chosen it — e.g. an optional model API or the email send for R4. The default or documented local mode must not quietly upload the library or PDFs.

| Result | Signals |
| --- | --- |
| **Pass** | Docs state what leaves the machine (model API, SMTP, nothing, etc.) and under which settings. With model/mail unset or explicitly “offline,” ingesting a paper does not upload the library to an unexpected host. When a model API is configured, only the expected provider is contacted. Email send is limited to the configured mail path. No hidden analytics or third-party upload of the PDF or library is observed in a basic traffic check. |
| **Partial** | Docs are vague, but a traffic check during ingest (with keys unset, or with only the documented API enabled) shows only the expected hosts — or shows unexpected hosts that appear to be tooling (fonts, telemetry) and are disclosed after the fact in a comment but not in the README. |
| **Fail** | PDFs or the library are sent to a remote service with no documentation and no user-facing configuration; or a cloud account is mandatory for core ingest; or keys in the environment cause calls to undocumented endpoints that receive full documents. |

**Test steps:**

1. Read the README for network, model, and mail behaviour.
2. Start the demo in the most local configuration the docs allow (no API key, or offline flag). Ingest Paper A. Watch outbound connections with a simple, ordinary method available on the PC (e.g. the app’s own request log, a system connection list, or a local proxy if already documented). Do not require a full security audit.
3. Enable only the documented model API if needed for R1, repeat a short ingest, and compare destinations to the docs.
4. Trigger the digest email and confirm it uses the configured mail route only.

**Evidence:** README excerpts on network behaviour; list of destinations observed vs documented; whether a PDF or full-library upload was apparent; configuration used (do not paste secret keys).

### G5. Error handling

**Restatement.** Failure should be visible and recoverable. The demo must not fail silently, crash the whole app unrecoverably, or pretend success when ingest, model, or mail failed.

| Result | Signals |
| --- | --- |
| **Pass** | At least these cases are handled with a clear message and no crash: (a) invalid or unreadable file; (b) model/API unavailable or unconfigured when a model is needed; (c) mail send failure (wrong SMTP or catcher down). Previously saved library data remains intact after the failure. Success is not shown when the action failed. |
| **Partial** | Some failures are caught, others crash or show a raw stack trace only; or messages exist but are misleading (“saved” when not saved). |
| **Fail** | Typical bad input or a missing key crashes the process; or errors are silent and the UI looks as if a summary, swipe, or email succeeded when it did not. |

**Test steps:**

1. Submit a non-PDF or corrupt file (if the UI allows). Record the message.
2. Remove or misconfigure the model key (if R1 needs one) and ingest Paper A again. Record the message. Confirm old library items are still present.
3. Point mail at an invalid host (or stop the catcher) and trigger a digest. Record the message. Confirm the UI does not claim the email was delivered.
4. Return to a valid configuration and confirm the happy path still works.

**Evidence:** Screenshots of error states; notes on data integrity after failures.

---

## Scoring summary

| ID | Requirement | Score (Pass / Partial / Fail / NT) | Points (2 / 1 / 0) | Notes (one line) |
| --- | --- | --- | --- | --- |
| R1 | Instant 3-point summary (methodology, explanation, overall novelty) |  |  |  |
| R2 | Three drill-down layers, exactly three options each |  |  |  |
| R3 | Swipe left/right: library vs casual reading |  |  |  |
| R4 | Daily refresh summaries, emailed, from the user’s library |  |  |  |
| R5 | Local-first; web page is only an entry point |  |  |  |
| R6 | Free ingest-and-summarize vs paid digests and deeper cross-library analysis |  |  |  |
| **R subtotal** |  |  | **/ 12** |  |
| G1 | Code quality / reviewability |  |  |  |
| G2 | Run-from-scratch setup on a PC |  |  |  |
| G3 | Local-first / data-ownership checks |  |  |  |
| G4 | No data leaving the machine unless configured |  |  |  |
| G5 | Error handling |  |  |  |
| **G subtotal** |  |  | **/ 10** |  |
| **Total** |  |  | **/ 22** |  |

**First-pass recommendation (circle one after scoring):**

- **Acceptable first pass** — no Fail on R1–R6; at most two Partials among R1–R6; no Fail on G2; no Fail on G3 or G4.
- **Needs revision** — otherwise. List the Fail/Partial IDs to fix before a second-pass review.

**Modification suggestions (to be filled in during review, not now):** brief, testable requests only (what is wrong vs this rubric, and what result would change the score). Relay those later; do not implement them here.

---

## Out of scope for this rubric

- Full EndNote (or Zotero) two-way sync, unless the submitted demo claims it; the brief’s core concept is to *strengthen* a reference manager, but the six numbered requirements do not require a live EndNote integration to pass.
- Payment-provider integration, account systems, or production SMTP.
- Concept-only features not in the six brief requirements (evidence-relation graphs, hypothesis nodes, “core vs interest” weighting, onion-peeling labels from earlier notes, OCR, review-table export). If they appear, they must not break R1–R6; they are neither required nor by themselves sufficient for a Pass.
- Security certification, performance SLOs, or mobile/native apps, unless the demo can *only* be run that way (in which case G2 should record the limitation).
