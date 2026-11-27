# Evidence Pack Outline and Structure

Design draft for Personal Research Dossier (formerly *research-evidence-pack*): a personal, portable, continuously growing research evidence package of plain Markdown, YAML, and JSON/JSONL files. Intended repo path: `docs/dossier-outline.md`. Schema version: **0.1.0**.

## 1. Design principles

1. **Local and owned.** A pack is a folder of ordinary files. No proprietary database is required to read or move it.
2. **Provenance first.** Every claim points at evidence; every evidence item points at sources. IDs are stable and never reused.
3. **Human-editable, machine-readable.** Markdown dossiers are the authoring format. Generated JSONL indexes and export bundles are derived views, not a second source of truth.
4. **Portable across agents.** A compact export bundle can be used in another tool or session without the web UI or local agent.
5. **Grow in place.** New readings, experiments, and conversations append records. Corrections are new evidence or changelog entries, not silent rewrites.

## 2. Evidence pack folder layout

An *evidence pack* is one root folder that may contain many *dossiers* (topic-level documents). Shared sources, evidence, tags, and generated indexes live at pack level so records can be linked across dossiers.

```text
<pack-root>/
├── dossier.yaml                 # pack manifest (required): schema version, pack ID, timestamps, counters
├── README.md                    # human overview of scope, owner, and how to use the pack
├── dossiers/
│   └── <dossier-slug>/
│       ├── dossier.md           # topic dossier: summary, claims, evidence, sources, questions, decisions
│       └── attachments/         # optional figures, tables, and other dossier-local files
├── sources/
│   ├── SRC-0001.md              # canonical bibliographic / provenance record
│   └── files/
│       └── SRC-0001/            # optional originals (PDF, HTML, images); not required for a valid pack
├── evidence/
│   └── EV-0001.md               # evidence notes (clips, logs, quotes, experiment results)
├── tags/
│   └── vocabulary.yaml          # controlled tag vocabulary and suggested free tags
├── logs/
│   └── changelog.md             # pack-level decisions, schema migrations, notable edits
├── schemas/
│   └── pack-0.1.0.yaml          # optional vendored copy of the schema this pack was written against
├── indexes/                     # generated; do not hand-edit (JSONL + graph views for UI, search, export)
│   ├── claims.jsonl
│   ├── evidence.jsonl
│   ├── sources.jsonl
│   ├── questions.jsonl
│   └── graph.json
└── exports/                     # generated agent bundles (see §5); safe to delete and regenerate
```

Claims and open questions are authored inside `dossier.md` (dossier-scoped). Evidence and sources may be shared across dossiers, so they have first-class files under `evidence/` and `sources/`. A dossier may embed short stubs; the validator promotes or links them to pack-level records. `indexes/` and `exports/` are derived and may be gitignored.

### 2.1 Pack manifest (`dossier.yaml`)

```yaml
schema_version: "0.1.0"
pack_id: "prd_01JBEXAMPLE000000000000000"   # ULID or UUID, immutable
title: "LLM evaluation bias notes"
description: "Personal pack on construct validity and benchmark leakage."
created_at: "2026-03-12T09:04:00-07:00"
updated_at: "2026-11-27T10:40:00-08:00"
created_by: "jiankun"
default_locale: "en"
license: "UNLICENSED"          # content license; core software is separate
id_prefix: ""                  # optional vault prefix, e.g. "NLP-"
id_counters: { dossier: 3, claim: 18, evidence: 42, source: 27, question: 11, decision: 6 }
dossiers:
  - id: DOS-0001
    slug: llm-eval-bias
    path: dossiers/llm-eval-bias/dossier.md
    title: "Construct validity in LLM benchmarks"
    updated_at: "2026-11-27T10:40:00-08:00"
indexes:
  generated_at: "2026-11-27T10:40:00-08:00"
  files:
    [indexes/claims.jsonl, indexes/evidence.jsonl, indexes/sources.jsonl,
     indexes/questions.jsonl, indexes/graph.json]
```

Rules: `schema_version` is SemVer (a newer major version may be unreadable by older core libraries). `pack_id` never changes when the folder is renamed or copied; a copy that will diverge should mint a new `pack_id` and record `derived_from`. Timestamps are ISO-8601 with an explicit offset; `updated_at` changes on any committed edit. IDs are issued from `id_counters` and are pack-global; deleting a record does not free its ID.

## 3. Dossier template

Each dossier is Markdown with YAML front matter, then fixed sections in a stable order. Tools may add views; authors and agents should preserve this section set.

### 3.1 Front matter and body

```markdown
---
id: DOS-0001
slug: llm-eval-bias
title: "Construct validity in LLM benchmarks"
schema_version: "0.1.0"
status: active                  # draft | active | settled | archived
created_at: "2026-03-12T09:04:00-07:00"
updated_at: "2026-11-27T10:40:00-08:00"
authors: ["jiankun"]
locale: en
tags: [topic/llm-eval, topic/construct-validity, status/active, confidence/medium]
summary: >
  Benchmark scores are often treated as measures of general capability,
  but several results suggest leakage and construct undercoverage.
---

# Summary

One or two short paragraphs. This is the human abstract and the first
text copied into agent context files. Do not state unsourced claims
here that are missing from the Claims section.

# Claims

## [CLM-0001] Benchmark accuracy is a weak proxy for general capability
status: active
confidence: medium
tags: [topic/llm-eval, type/claim]
supports: [EV-0001, EV-0003]
contradicted_by: []
related_questions: [Q-0001]
notes: >
  Confidence is medium because the supporting studies cover a narrow
  set of popular benchmarks.

Optional prose. Refer to records by ID only: [EV-0001], [SRC-0004].

# Evidence

Pack-level items live in `evidence/EV-XXXX.md`. List links and the
relationship here; do not duplicate long excerpts.

- [EV-0001] supports [CLM-0001] — contamination analysis on held-out items
- [EV-0003] supports [CLM-0001] — annotator disagreement on "capability" labels

# Sources

Canonical records live in `sources/SRC-XXXX.md`. List sources this dossier uses.

- [SRC-0002] — example paper on benchmark leakage
- [SRC-0004] — dataset card for the evaluation suite

# Open Questions

## [Q-0001] How much of the observed gain remains after decontamination?
status: open
priority: high
related_claims: [CLM-0001]
related_evidence: [EV-0001]
related_sources: [SRC-0002]

# Decisions / Changelog

## [DEC-0001] 2026-11-01 — Treat leakage as a first-class claim
decision: Adopt CLM-0001 as a working claim rather than a footnote.
rationale: EV-0001 and EV-0003 independently point the same way.
supersedes: []
```

Standalone evidence file, `evidence/EV-0001.md`:

```markdown
---
id: EV-0001
title: "Held-out item overlap in Benchmark X"
schema_version: "0.1.0"
created_at: "2026-04-02T14:10:00-07:00"
updated_at: "2026-04-02T14:10:00-07:00"
type: analysis                  # excerpt | observation | experiment | analysis | computation
strength: high                  # high | medium | low | anecdotal
confidence: high                # accuracy of capture and attribution
tags: [type/evidence, source-type/paper, topic/llm-eval]
sources:
  - id: SRC-0002
    locator: "pp. 4-6, Table 2"
supports_claims: [CLM-0001]
---

Quoted or paraphrased finding, then a one-line interpretation.
Keep interpretation separate from the recorded finding.
```

Standalone source file, `sources/SRC-0002.md`:

```markdown
---
id: SRC-0002
title: "Example paper title"
schema_version: "0.1.0"
source_type: paper              # see source-type/ tags
year: 2024
authors: ["Ada Example", "Wei Example"]
container: "Proceedings of Example"
identifiers: { doi: "10.0000/example", arxiv: null }
url: "https://example.org/paper"
retrieved_at: "2026-04-01T11:00:00-07:00"
content_hash: "sha256:..."      # hash of the stored file, if present
file: sources/files/SRC-0002/paper.pdf
tags: [source-type/paper, topic/llm-eval]
---

Short annotation: why this source is in the pack and how it was obtained.
```

### 3.2 Stable IDs

| Prefix | Record | Example |
| --- | --- | --- |
| `DOS-` | Dossier | `DOS-0001` |
| `CLM-` | Claim | `CLM-0001` |
| `EV-` | Evidence | `EV-0001` |
| `SRC-` | Source | `SRC-0001` |
| `Q-` | Open question | `Q-0001` |
| `DEC-` | Decision | `DEC-0001` |

IDs are an uppercase prefix, a hyphen, and a zero-padded decimal (four digits until `9999`, then expand). They are pack-global, opaque, and never reused. Optional `id_prefix` in the manifest namespaces IDs when several packs sit in one vault (`NLP-CLM-0001`).

### 3.3 Cross-linking rules

1. **Claim → evidence, not claim → source.** A claim lists `supports` and `contradicted_by` evidence IDs only. Sources appear on the evidence record: `sources: [{id, locator}]`.
2. **Evidence → sources.** Every evidence item must cite at least one `SRC-` ID, or declare `source_type: first-hand` (experiment log, direct observation) and name the method in the body.
3. **Prose links** use the bare ID in brackets: `[CLM-0001]`, `[EV-0001]`, `[SRC-0002]`, `[Q-0001]`. Page or figure locators belong on the evidence record (`locator: "p. 12"`), not in the prose link.
4. **No dangling IDs.** Validators reject links to unknown IDs. To retire a record, set `status: deprecated` and leave a pointer; do not delete or reuse the ID.
5. **Many-to-many is allowed.** One evidence item may support several claims; one source may underpin many evidence items.
6. **Questions and decisions** may point at claims, evidence, and sources, but they do not replace the claim–evidence–source chain.
7. **Do not invent IDs** in exports or agent output. New records get IDs only from the pack’s counter.

### 3.4 Strength and confidence

Two separate fields. Evidence requires both; claims use `confidence` only.

| Field | Applies to | Meaning | Values |
| --- | --- | --- | --- |
| `strength` | Evidence | How strongly this item, taken at face value, bears on the claim. | `high`, `medium`, `low`, `anecdotal` |
| `confidence` | Evidence | How sure we are that the item is accurately captured and attributed. | `high`, `medium`, `low`, `contested` |
| `confidence` | Claim | Current belief in the claim, given linked evidence. | `high`, `medium`, `low`, `contested` |

A carefully quoted table from a peer-reviewed paper may be `strength: high` and `confidence: high`. A remembered remark from a talk with no transcript may be `strength: medium` and `confidence: low`. Conflicting high-strength evidence should push the claim to `confidence: contested` rather than silently averaging. Numeric scores (for example 0–1) are out of scope for v0.1 core.

## 4. Tag scheme

Tags are lowercase strings of the form `namespace/value`. They appear in front matter, `tags/vocabulary.yaml`, indexes, and export records.

### 4.1 Naming rules

- ASCII kebab-case after the slash: `topic/construct-validity`, not `topic/Construct Validity`.
- Exactly one namespace segment. `topic/ml/eval` is invalid; use `topic/ml-eval`.
- Allowed characters in `value`: `a-z`, `0-9`, and hyphen. No spaces, underscores, or leading/trailing hyphens.
- Maximum length: 40 characters for the value, 64 for the full tag.
- A record may have many tags, but at most one `status/*` and at most one `confidence/*`.
- Tags are identifiers. Human labels and synonyms belong in `tags/vocabulary.yaml`.

### 4.2 Controlled vs free tags

| Namespace | Policy | Purpose |
| --- | --- | --- |
| `type/` | Controlled | Record kind. |
| `status/` | Controlled | Workflow state. |
| `confidence/` | Controlled | Same vocabulary as the `confidence` field; used for filtering. |
| `source-type/` | Controlled | Kind of source or evidence origin. |
| `topic/` | Free, suggested | Subject matter. New values are allowed; vocabulary may recommend canonical forms. |
| `method/` | Free, suggested | Method or approach (`method/ablation`, `method/rct`). |
| `project/` | Free | Optional personal project or grant label. |

Unknown namespaces are preserved. v0.1 validators warn but do not fail, so packs can experiment without breaking.

```yaml
# tags/vocabulary.yaml (excerpt)
schema_version: "0.1.0"
namespaces:
  type:
    policy: controlled
    values: [claim, evidence, source, question, decision, experiment, note, dossier]
  status:
    policy: controlled
    values: [draft, active, settled, contested, deprecated, open, blocked, archived]
  confidence:
    policy: controlled
    values: [high, medium, low, contested]
  source-type:
    policy: controlled
    values: [paper, preprint, book, dataset, web, code, experiment, conversation, note, first-hand]
  topic:   { policy: free, suggested: [llm-eval, construct-validity, benchmark-leakage] }
  method:  { policy: free, suggested: [ablation, contamination-check] }
  project: { policy: free, suggested: [] }
```

Examples: `topic/llm-eval`, `type/claim`, `status/active`, `confidence/medium`, `source-type/preprint`, `method/contamination-check`, `project/thesis`. A claim about decontamination might carry `[topic/llm-eval, type/claim, status/active, confidence/medium]`; supporting evidence might add `source-type/preprint` and `method/contamination-check`.

## 5. Export bundle format for AI agents

The export is a single portable directory, optionally zipped as `*.prd-bundle.zip`. It is a snapshot, not a working pack: agents should read it, not issue new IDs into it. Suggested name: `<pack_id>-v<pack_version>-<utc-timestamp>.prd-bundle`.

```text
<bundle>/
├── manifest.json
├── README.md
├── llms.txt                     # or a short index when context/ is used
├── provenance.json
├── checksums.sha256
├── records/
│   ├── claims.jsonl
│   ├── evidence.jsonl
│   ├── sources.jsonl
│   └── questions.jsonl
├── dossiers/                    # optional Markdown copies
│   └── llm-eval-bias.md
└── context/                     # present only when llms.txt is split
    ├── 00-overview.md
    └── 01-dos-0001.md
```

### 5.1 Manifest, versioning, hashes, and provenance

`manifest.json` identifies the snapshot and lists every included file with a SHA-256 hash.

```json
{
  "schema_version": "0.1.0",
  "bundle_version": "1",
  "pack_id": "prd_01JBEXAMPLE000000000000000",
  "pack_title": "LLM evaluation bias notes",
  "pack_updated_at": "2026-11-27T18:40:00Z",
  "generated_at": "2026-11-27T18:45:00Z",
  "generator": { "name": "prd-export", "version": "0.1.0" },
  "locale": "en",
  "profile": "slim",
  "files": [
    { "path": "llms.txt", "sha256": "…" },
    { "path": "records/claims.jsonl", "sha256": "…", "records": 18 }
  ]
}
```

- `schema_version` is the record schema. `bundle_version` is the container format. Both are independent of the software release.
- `checksums.sha256` repeats file hashes as `HASH  path` so `sha256sum -c` works without parsing JSON.
- Each JSONL record also carries `content_hash`: SHA-256 of the record’s canonical JSON (sorted keys, UTF-8, no insignificant whitespace) so agents can detect silent edits.
- `provenance.json` records origin: `pack_id`, source folder or git commit if known, generator, whether AI assistance was used, and a note on omitted binaries. Do not put secrets or API keys here.

### 5.2 `llms.txt`-style context file

`llms.txt` is a plain-text, agent-oriented briefing, not a second database:

1. Pack title, `pack_id`, schema version, and generation time.
2. A short “how to cite records” block (use `[CLM-0001]`; do not invent IDs).
3. Pack summary, then one subsection per dossier: summary, claims with confidence, key evidence, open questions.
4. A compact source list (ID, title, year, identifier).

Keep the file self-contained. Pointers to `records/*.jsonl` may appear at the end, but the briefing should be usable on its own in a paste window.

### 5.3 Size limits and chunking

| Limit | Guidance |
| --- | --- |
| Slim bundle (default) | Target ≤ 2 MB uncompressed, suitable for paste or attachment. Text records + `llms.txt` only; no PDFs. |
| Soft cap | 16 MB uncompressed. Above this, split or omit optional Markdown copies. |
| `llms.txt` | Aim for 8k–32k tokens. If larger, split into `context/00-overview.md` plus one file per dossier or per ~200 records, and leave a short `llms.txt` index. |
| JSONL | The complete machine-readable set. If a file exceeds ~50 MB or ~100k records, shard as `claims-000.jsonl` and list shards in the manifest. |
| Binaries | Default *exclude*. Keep `content_hash` and the relative path on the source record so the agent can request the file from the local pack. A `full` profile may attach binaries under `files/` only with an explicit export flag. Respect copyright and license of included sources: a slim, citation-only bundle is the safe default; redistributing PDFs is a user choice, not a core default. |

### 5.4 JSONL record examples

One object per line in the real files; pretty-printed here. Decisions may be included as optional `records/decisions.jsonl` with the same ID, timestamp, and hash conventions.

Claim:

```json
{
  "id": "CLM-0001",
  "dossier_id": "DOS-0001",
  "title": "Benchmark accuracy is a weak proxy for general capability",
  "status": "active",
  "confidence": "medium",
  "tags": ["topic/llm-eval", "type/claim", "status/active", "confidence/medium"],
  "supports": ["EV-0001", "EV-0003"],
  "contradicted_by": [],
  "related_questions": ["Q-0001"],
  "created_at": "2026-03-12T16:04:00Z",
  "updated_at": "2026-11-01T20:00:00Z",
  "content_hash": "sha256:…"
}
```

Evidence:

```json
{
  "id": "EV-0001",
  "title": "Held-out item overlap in Benchmark X",
  "type": "analysis",
  "strength": "high",
  "confidence": "high",
  "tags": ["type/evidence", "source-type/paper", "topic/llm-eval"],
  "sources": [{ "id": "SRC-0002", "locator": "pp. 4-6, Table 2" }],
  "supports_claims": ["CLM-0001"],
  "text": "The authors report substantial n-gram overlap between training data and held-out test items.",
  "created_at": "2026-04-02T21:10:00Z",
  "updated_at": "2026-04-02T21:10:00Z",
  "content_hash": "sha256:…"
}
```

Source:

```json
{
  "id": "SRC-0002",
  "title": "Example paper title",
  "source_type": "paper",
  "year": 2024,
  "authors": ["Ada Example", "Wei Example"],
  "identifiers": { "doi": "10.0000/example" },
  "url": "https://example.org/paper",
  "retrieved_at": "2026-04-01T18:00:00Z",
  "file": null,
  "content_hash": "sha256:…",
  "tags": ["source-type/paper", "topic/llm-eval"]
}
```

Question:

```json
{
  "id": "Q-0001",
  "dossier_id": "DOS-0001",
  "title": "How much of the observed gain remains after decontamination?",
  "status": "open",
  "priority": "high",
  "related_claims": ["CLM-0001"],
  "related_evidence": ["EV-0001"],
  "related_sources": ["SRC-0002"],
  "created_at": "2026-04-03T17:00:00Z",
  "updated_at": "2026-04-03T17:00:00Z",
  "content_hash": "sha256:…"
}
```

## 6. Open-source core vs premium features

Aligned with the project README: the **core, the file format, and a basic web UI** are free and open source. Paid features must not be required to read, write, validate, or export a pack.

**Open-source core (proposed):** this schema, pack layout, dossier template, and tag vocabulary; local create / edit / validate tooling and ID allocation; linking, full-text search, and a basic research graph; generation of `indexes/` and the slim AI-agent export bundle; a basic web UI for browsing and editing local packs; and a local agent that ingests local files (Markdown, BibTeX, PDFs already on disk) without sending pack contents to a hosted service by default. Core tooling should validate `dossier.yaml` and all IDs before writing indexes, refuse to export a bundle with dangling links or missing required fields, keep `indexes/` and `exports/` regeneratable from Markdown plus the manifest, and treat unknown JSON/YAML keys as opaque (preserve them). Formal JSON Schema can follow under `schemas/`.

**Possible premium features:** hosted sync, backups, and multi-device conflict resolution; team sharing, roles, and access control; advanced AI analysis (automatic claim extraction, conflict detection, suggested tags, quality scoring); integrations with reference managers, notebooks, and hosted chat tools; cloud OCR / PDF pipelines and large attachment storage; numeric confidence models, citation-graph enrichment, and hosted analytics. Premium features may add fields or sidecar services. They must not be required to interpret a v0.1 pack, and they should not write records that a core validator cannot round-trip.

## 7. Open design questions

1. **Source of truth for claims.** v0.1 treats `dossier.md` as canonical for claims and questions, with JSONL as a compiled index. Would first-class `claims/CLM-XXXX.md` files scale better once a pack has hundreds of claims?
2. **Distributed ID allocation.** Counters in `dossier.yaml` are enough for a single writer. Multi-device or team use will need ULIDs, reserved ranges, or a sync protocol so two offline writers do not collide.
3. **Binary sources in bundles.** The default slim export omits PDFs. Is an explicit “include attachments I own” flag enough, or should the format support excerpt-only stores more formally?
4. **Graph file.** `indexes/graph.json` is mentioned but not specified. Candidates: a simple edge list (`from`, `to`, `rel`) or a standard such as GraphJSON. Deferred to a follow-up note.
5. **Pack composition.** Should a vault be one pack or many packs with cross-pack links? Cross-pack references would need `pack_id:ID` syntax that v0.1 does not define.
6. **Content license vs software license.** The core software will use an OSI-approved license; pack content licenses are per-manifest and often unlicensed. The README should warn people not to publish sources they cannot redistribute.
7. **Numeric confidence and evidence aggregation.** Useful later, easy to overfit now. Left to premium or a v0.2 extension.
8. **Conversation ingest.** Chat transcripts are a first-class `source-type/conversation`, but redaction and consent rules for exporting those transcripts are not specified here.
