# Demo V2 — Round 1 report (GPT)

First-pass implementation under `demo-v2/` only. V1 in `demo/` was not modified. No git commit.

## 1. What landed vs stubbed

**Landed**

- Left side has exactly two panels: a literature list (library papers, unfiled inbox, casual as a nested subsection) and an interactive 3D citation/reference network (Three.js). Idle motion is clock-based (`THREE.Clock` + `requestAnimationFrame`): a slow continuous yaw plus a gentle per-node bob, independent of pointer movement. Orbit / zoom / pan via OrbitControls with damping; clicking a node selects that paper.
- Right side is a new dark, cooler palette (deep navy, restrained teal/ice accents, gold only for quotes — not a V1 clone). The selected paper shows:
  - the three-point summary as a vertical **roadmap / flow** (numbered steps with rail connectors, not a flat list);
  - a **provenance / traceability graph** linking each point to source sentences, pages, figures, and related pack sources;
  - clickable locators and expanded figure crops (or a page render when a point maps to a result page); an honest placeholder when no PDF is stored (seed records);
  - golden quotes kept visible on the page;
  - a short note that daily push / email is deferred until a later mobile app.
- Bottom bar: one updating identity line, e.g. “You are an expert in LLM evaluation, focused on benchmarks.”
- Ingest + pack flow: drag-and-drop (page-wide and list drop zone), absolute-path ingest, offline summarization, file to library/casual (buttons, swipe, arrow keys), undo, promote. Pack folder on disk remains the system of record.
- Figure extraction for fixture PDFs that contain captioned drawings (Paper A has Figure 1 and Figure 2; Paper E has Figure 1).
- CLI `prd-demo-v2` on `http://127.0.0.1:8788`, config under `~/.config/prd-demo-v2` so it does not collide with V1.

**Stubbed / not built (by brief or inherited from V1)**

- Daily push, SMTP, Mailpit, digest preview/send — not implemented; `/api/digest/*` is a 404.
- OCR — scanned PDFs still fail with `no_extractable_text` and offer a paste-title/abstract path.
- Remote model endpoint — still a stub; setting it is rejected.
- Ollama path is wired (localhost only) but was not exercised against a real pulled model on this box.
- EndNote, web search, payments, mobile app — out of scope.

## 2. Exact run steps

```bash
cd demo-v2
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cd web && npm ci && npm run build && cd ..
.venv/bin/prd-demo-v2 init ~/prd-v2-pack --seed
.venv/bin/prd-demo-v2 serve --pack ~/prd-v2-pack --offline
# open http://127.0.0.1:8788
```

Drop `fixtures/pdfs/paper-a-paraphrase-contamination.pdf` to see figures, the provenance graph, and library filing.

Tests: `.venv/bin/pytest -q` · `cd web && npm test` · `bash scripts/smoke.sh`.

## 3. Deviations and why

- The brief’s addendum asks for a provenance/traceability graph in addition to the roadmap and clickable figure traces. Both are on the right-hand paper view; the left 3D graph remains the citation/reference network only (left side is still two panels).
- Casual papers live inside the literature list rather than as a third left panel, to stay within “at most two” left panels.
- V2 copies of the seed pack and fixture PDFs were enriched (extra citation relations; synthetic CC0 figures) so the new visuals have real data. V1 files were not changed.
- V1 Layer 2/3 drill-down tabs are de-emphasized in the UI; the APIs remain and still create pack relations used by the 3D graph when a paper is filed.
- Port 8788 and a separate config/cache directory avoid clobbering a running V1 demo.

## 4. Verification results

On this box (28 Nov 2026, Asia/Hong_Kong):

- Backend: **19 passed** (`pytest -q`).
- Frontend: **9 passed** in 3 files (`vitest run`) — roadmap + traces, visible quotes + push note, provenance graph markup, identity line, swipe logic, and clock-based idle yaw/bob (yaw increases linearly with elapsed time; not pointer-driven).
- Production UI build succeeded (`tsc -b && vite build`). The bundle contains `requestAnimationFrame` / `getElapsedTime` idle-animation code.
- `bash scripts/smoke.sh`: health (push disabled), seed identity + 4-node/6-edge graph, ingest Paper A (2 figures, 3 quotes, 25 provenance nodes), page PNG render, file to library as `SRC-0005`, identity library count 5, graph includes the new node. Server stopped afterwards. UI HTML is served on the same origin as the API.
- No digest/email routes. No dev server left running.

Headless Chrome is installed on this box but hangs on even `https://example.com` (dbus/UPower errors), so `scripts/e2e_browser.py` could not confirm a live `<canvas>` paint here. The canvas is created by the Three.js renderer in `CitationGraph.tsx`; idle animation is unit-tested and present in the built bundle.

## 5. Known issues / suggestions for a later reviser (Gemini)

- Confirm the 3D canvas in a real browser: silky idle yaw, no pause when the pointer leaves the panel, and selection sync with the list. If WebGL is unavailable, show a static fallback instead of a blank panel.
- The citation graph remounts the WebGL scene when `selectedId` changes (highlight is applied at construction). A later pass could update materials in place for smoother transitions.
- Seed records have no PDFs, so their provenance graph uses “stored as pack record” nodes and the figure area is an honest placeholder. Shipping optional public-domain PDFs, or rendering a typographic page image from the Markdown summary, would make the seed more visually even with ingested papers.
- Identity currently picks the two most common `topic/*` slugs; ties are alphabetical, so the seed says “focused on benchmarks” rather than “benchmark leakage”. A more specific-tag preference might read better.
- Explanation points match figures via expanded page-range locators (`pp. 3–6` includes the figures page). Mentions of “Figure N” in *source sentences* (not just the composed point text) could be pulled in more aggressively.
- Layer 2/3 are hidden in the V2 UI; if reviewers still want the V1 drill-down, a discreet disclosure on the right side would be enough.
- The production JS bundle is large (~743 kB) because Three.js is included eagerly; code-splitting the graph would help first paint.
- Ollama should be tried once on a machine that has a model pulled; the provider=`ollama` (no fallback) error path was not live-tested in this pass.
- `scripts/e2e_browser.py` should be switched to Playwright (`pip install -e '.[e2e]'`) if headless Chrome keeps hanging in the environment.

Code size (this pass, excluding venv / node_modules / dist): about 3,850 lines of Python package code, 355 lines of backend tests, 1,470 lines of web source, plus fixtures and prompts reused from V1.
