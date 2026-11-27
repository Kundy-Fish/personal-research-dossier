# Round 1 report (GPT first-pass implementation)

> **Erratum (round 2, Gemini):** the daily scheduler *does* fire — at `digest_time` local time, only while `prd-demo serve` is running (not an OS login item); Doubao's review observed it. Statements below that it was "not observed firing" are superseded. See `ROUND2-REPORT.md`.

Status: main flow works end to end on the box. pytest 27/27, vitest 5/5, TS build clean, smoke script and headless-Chrome walkthrough passed, clean-copy install per README passed. Real Ollama path NOT tested (no Ollama on box); all summaries seen came from the offline fallback. Nothing outside demo/ written; no commits.

## 1. Implemented vs stubbed
Implemented:
- Setup: create/open pack, load seed (4 library papers, Markdown only); footer shows pack path with Reveal and Reload.
- Ingest: PDF upload or absolute local path; hashing, duplicate detection, progress strip; no SRC- id allocated until swipe; text-less PDF offers paste title/abstract.
- Summary: Methodology / Explanation / Overall novelty with page locators and generator note.
- Layer 1 (free): three fixed options with locators and "ungrounded" marks.
- Layer 2: names real SRC- records, quoted citing sentence, strips unknown ids, read-only peek, honest empty states (unrelated paper / empty library).
- Layer 3: every item labelled "Hypothesis, not evidence"; citations labelled "not in this pack, unverified".
- Swipe: drag L/R, arrow keys, buttons, confirm for short drags, Undo toast.
- Pack writes: SRC- Markdown, PDF copy, one evidence excerpt, relations index, changelog, generated indexes.
- Shelves: Library and Casual lists, record view, "Move to library".
- Daily refresh: preview and Send now write .eml + .html into pack, optional hand-off to local Mailpit; 08:00 schedule runs while agent is open.
- Premium flag `demo_unlock_premium` controls badges/locked states; free flow works with it off.
- Settings in ~/.config/prd-demo/config.yaml (outside pack).

Stubbed / not built: remote OpenAI-compatible model (setting exists but refused); EndNote/Zotero sync, DOI/RIS import, OCR, web search, claims/questions authoring, graph view, payments, accounts, OS-level scheduling, streaming.

## 2. Run steps
```
cd demo
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cd web && npm ci && npm run build && cd ..
prd-demo serve        # http://127.0.0.1:8787, then "Load the demo seed pack"
```
Optional: `ollama serve` + `ollama pull qwen2.5:14b`; `mailpit` (inbox http://127.0.0.1:8025).
Tests: `python -m pytest -q`; `cd web && npm test`.
Scripted: `bash scripts/smoke.sh` (needs running agent); `scripts/e2e_browser.py` (Playwright + Chrome).
Fixtures in fixtures/pdfs/ (synthetic, CC0): Paper A on-topic citing seed papers, Paper E unrelated, three bad inputs. README also names real OA Paper A (arXiv:2405.00332), has 5-7 min demo script, implemented-vs-stubbed table and deviations section.

## 3. Deviations from design
1. Model setting `auto` (default): Ollama if running, else deterministic offline extractive summarizer (labelled). Strict `ollama` setting keeps design behaviour: outage shows diagnostic + Retry; paper can be filed without AI text.
2. Layer 2 matching deterministic first (word-overlap + citation detection against reference list); Tension only when paper cites a library item with contrast wording; model may only choose among agent-supplied ids.
3. Layer 3 offline uses fixed templates + small curated list of real starting citations, chosen consistently per paper.
4. Digest rotation skips items featured in last min(7, library size - 1) sends, not last 7 calendar days.
5. Undo keeps id counter (undone ids never reused); 8 s window is UI-only.
6. Additions: llm.py, textutil.py, fixtures.py, `prd-demo make-fixtures`, scripts/, shipped fixture PDFs.
7. Mail and model hosts must be localhost (enforced); pack path changeable only from Setup.
8. web/dist gitignored; Node needed once to build UI.

## 4. Known issues / suggestions for round 2
- Test Ollama path with real qwen2.5:14b on a PC; check latency.
- Offline summarizer weaker on real two-column PDFs (GSM1k: novelty point picked up a layout fragment, only one author detected, awkward Layer 3 phrases).
- Citation matching can confuse same first author + same year (Hendrycks 2021 MATH vs MMLU).
- Ingest jobs in memory: unfiled card lost on agent restart.
- 08:00 schedule never observed firing.
- Real OS drag-and-drop, end-to-end keyboard swiping, Windows/macOS untested; Reveal needs desktop file manager.
- Arrow glyphs in <kbd> rendered as boxes, hints removed; httpx deprecation warning from FastAPI test client.
