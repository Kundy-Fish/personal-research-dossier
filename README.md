# Personal Research Dossier

**A personal, portable, continuously growing research evidence package that you own.**

Personal Research Dossier (also called a *Research Core* or *research evidence pack*) turns your scattered reading, notes, experiments and AI conversations into one structured, portable package of research evidence. It is not a one-off AI summary and not just another reference library: it is a living record of what you know, why you believe it, and where the evidence came from, which you can carry between tools and AI agents.

## Why

- Research knowledge is fragmented across PDFs, reference managers, chat histories and lab notebooks.
- AI assistants forget context between sessions and tools, so you re-explain your work again and again.
- Existing tools lock your knowledge into one platform.

Personal Research Dossier gives you a single, user-owned source of truth that any agent or tool can read.

## Core concepts

- **Evidence pack**: a local folder of plain files (Markdown and JSON) that holds your research knowledge.
- **Dossiers**: topic-level files that collect claims, evidence, sources and open questions on one subject.
- **Knowledge tags**: a lightweight tagging system that links concepts, papers, experiments and dossiers into a research graph.
- **Portability**: the pack can be exported as a compact context bundle and pasted into, or connected to, any AI agent.
- **Continuous accumulation**: every reading, experiment or conversation can add evidence to the pack over time.

## Goals

1. Keep the data local, open and owned by the researcher.
2. Make research context reusable across AI agents and tools.
3. Track provenance: every claim points back to its source.
4. Stay simple: plain files first, no lock-in.

## Architecture

```
+---------------------------+
|   Lightweight Web UI      |  browse, tag, edit dossiers, view the graph
+-------------+-------------+
              |
+-------------v-------------+
|   Local Agent / Proxy     |  ingest sources, call AI models, export bundles
+-------------+-------------+
              |
+-------------v-------------+
|   Open-Source Core        |  schema, storage, tagging, graph, search
+-------------+-------------+
              |
     Local folder (Markdown + JSON evidence pack)
```

- **Open-source core**: data schema, local storage, tagging, linking and search.
- **Lightweight web UI**: a cloud or local web interface for browsing and editing the pack.
- **Local agent**: a small local service that ingests sources, talks to AI models, and keeps everything on your machine.

## Business model

- **Free and open source**: the core, the file format and the basic web UI.
- **Paid premium features** (planned): hosted sync, team sharing, advanced AI analysis, and integrations.

## Roadmap

- [ ] v0.1: define the evidence pack file format (Markdown + JSON schema)
- [ ] v0.2: core library for creating dossiers, tags and links
- [ ] v0.3: export a compact context bundle for AI agents
- [ ] v0.4: lightweight web UI to browse dossiers and the research graph
- [ ] v0.5: interactive demo with a sample evidence pack
- [ ] v1.0: local agent for ingesting papers, notes and chat histories

## Status

Early concept stage. Ideas, issues and contributions are welcome.

## License

To be decided (an OSI-approved open-source license is planned for the core).
