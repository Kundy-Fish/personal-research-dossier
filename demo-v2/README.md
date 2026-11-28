# Personal Research Dossier — PC-side demo V2

A visual and interaction revision of the V1 demo. The pack folder on disk is
still the only source of truth; the web page is only an entry point. Summaries
run offline by default (deterministic extractive fallback; optional local
Ollama). There is no email, no daily push, and no API key.

V1 stays untouched in `../demo/`. This folder is self-contained.

## Prerequisites

- Python 3.11+ (3.13 is fine)
- Node.js 20+ (for the web UI)
- Optional: [Ollama](https://ollama.com) on `127.0.0.1:11434` with a pulled model
  (default name `qwen2.5:14b`). If it is not running, the demo uses the offline
  summarizer automatically (`--offline` forces that path).

## Install

From this directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cd web && npm ci && npm run build && cd ..
```

If `npm ci` is blocked by an install-script policy, `cd web && npm install && npm run build` is equivalent after a lockfile is present.

The agent serves the built UI from `web/dist/` on the same loopback URL as the API.

## Run

```bash
.venv/bin/prd-demo-v2 init ~/prd-v2-pack --seed
.venv/bin/prd-demo-v2 serve --pack ~/prd-v2-pack --offline
```

Open **http://127.0.0.1:8788** (loopback only).

- `--seed` copies the shipped four-paper library (LLM evaluation & benchmark leakage).
- `--offline` skips Ollama for this run only (not written to config).
- `--port` overrides the default 8788. Machine-local config lives in
  `~/.config/prd-demo-v2/` (override with `PRD_DEMO_V2_CONFIG_DIR`). It is
  separate from the V1 config so both demos can run on the same machine.

### Walking through the demo

1. On first launch without a remembered pack, create one from the demo seed (absolute folder path).
2. The left side shows two panels: the literature list and an interactive 3D citation network (idle motion continues when you are not touching it). Click a node or a list row to open a paper.
3. The right side shows the three-point summary as a roadmap (Methodology → Explanation → Overall novelty), a provenance / traceability graph, clickable page locators, extracted figures when the PDF has them, and golden quotes kept on the page. A short note states that daily push is deferred until a later mobile app.
4. Drop a PDF onto the page (or the literature-list drop zone), or paste an absolute path. Paper A (`fixtures/pdfs/paper-a-paraphrase-contamination.pdf`) is the on-topic fixture and includes synthetic figures. Paper E is an off-topic contrast.
5. File the unfiled card with **Add to library** / **Keep as casual**, or swipe right/left (arrow keys work too). Undo is available immediately after filing. The bottom identity line updates when the library changes.

Everything durable is written into the pack folder. The browser stores nothing.

## Tests

```bash
.venv/bin/pytest -q
cd web && npm test && cd ..
bash scripts/smoke.sh          # starts a throwaway pack + server on port 8799, then stops it
```

Optional browser walk-through (needs a working headless Chrome):

```bash
# in another shell: prd-demo-v2 serve --pack ~/prd-v2-pack --offline
.venv/bin/python scripts/e2e_browser.py --url http://127.0.0.1:8788 --shots /tmp/prd-v2-shots
```

Regenerate the fixture PDFs (including the synthetic CC0 figures):

```bash
.venv/bin/prd-demo-v2 make-fixtures
```

## Implemented vs stubbed

**Implemented**

- Local pack storage (same v0.1 Markdown/YAML layout as V1) and a loopback agent + built UI.
- Drag-and-drop PDF ingest, path ingest, scanned-PDF manual title/abstract path, file to library/casual, undo, promote casual → library.
- Offline extractive three-point summary (and optional localhost Ollama); no API keys.
- Left: literature list + interactive 3D citation/reference network with clock-based idle animation (orbit / zoom / pan, click a node to select).
- Right: cooler, darker palette; three-point **roadmap**; **provenance / traceability graph**; clickable source traces; expanded figure or page images when a PDF is present (honest placeholder when it is not).
- Golden quotes visible on the page; UI note that daily push / email is deferred to a later mobile app (no SMTP, no Mailpit).
- Bottom identity line, e.g. “You are an expert in X, focused on Y.”, recomputed from library tags.
- Figure extraction from local PDFs (caption crops + embedded rasters) and full-page renders.

**Stubbed / out of scope (intentional)**

- Daily push, email send, and any “send now” path (deferred; stated in the UI).
- OCR for image-only PDFs (same as V1: paste title + abstract instead).
- Remote/cloud model endpoints (rejected if set).
- EndNote sync, web search, payments, mobile app.

## Deviations from the brief

- Casual-shelf papers are a quiet subsection of the single literature list, not a third left-hand panel (the brief allows at most two left panels).
- The V2 seed pack copy includes extra `cites` / `complements` relations, and the V2 fixture PDFs include synthetic CC0 figures, so the 3D network and figure extraction have something real to show. V1 fixtures and seed are unchanged.
- Layer 2 / Layer 3 APIs from V1 still exist and still write relation edges when a paper is filed, but they are de-emphasized in the V2 UI (the brief allows this).
- Agent URL and config directory are isolated from V1 (`prd-demo-v2`, port 8788).

See `ROUND1-REPORT.md` for verification results and notes for a later reviser.
