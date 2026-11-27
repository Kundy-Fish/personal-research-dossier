# Recent AI Research Trends Relevant to the Personal Research Dossier

The [Personal Research Dossier](https://github.com/Kundy-Fish/personal-research-dossier) is a personal, portable, continuously growing research evidence package with an open-source core, a lightweight web UI, and a local agent. This brief surveys 2024–2026 work that bears on that design.

## AI research assistants

[OpenAI launched Deep Research in ChatGPT on 2 February 2025](https://openai.com/index/introducing-deep-research/) as a multi-step browsing agent that synthesizes cited reports. A 10 February 2026 update added connections to any Model Context Protocol (MCP) server or app and the option to restrict searches to trusted sites. [Google pioneered the category in Gemini in December 2024](https://gemini.google/overview/deep-research/); Gemini Deep Research can browse up to hundreds of websites and, if the user opts in, Gmail, Drive, and Chat. [NotebookLM added its own Deep Research mode on 13 November 2025](https://blog.google/innovation-and-ai/models-and-research/google-labs/notebooklm-deep-research-file-types/), with a distinctive loop: the report *and* its sources can be imported into a notebook so research compounds.

Elicit specialized this pattern for scientific evidence. In February 2025 it shipped [Systematic Review](https://elicit.com/blog/systematic-review), covering search, screening, and extraction with supporting quotes. In August 2026 it introduced [Research Agent](https://elicit.com/blog/introducing-elicit-research-agent), which gathers evidence across literature, trials, patents, the web, and uploaded data, and emphasizes sentence-level citations. A personal dossier should support both open-web discovery and source-grounded synthesis, then keep the resulting sources and claims locally.

## Personal knowledge graphs

Personal knowledge graphs (PKGs) model a person’s knowledge as entities and relations rather than a flat document pile. [PROM (IC3K 2025)](https://doi.org/10.5220/0013830900004000) constructs triples from conversations, preserves source context for provenance, and fuses conflicting information. [TOBUGraph](https://arxiv.org/abs/2412.05447) found that a dynamically built memory graph, queried by traversal, outperformed several RAG implementations in a production personal-memory app because it captured relationships that chunk-similarity search missed. A growing evidence pack can use the same idea to link claims, sources, notes, and contradictions.

## Agent memory and context portability

[Anthropic open-sourced MCP on 25 November 2024](https://www.anthropic.com/news/model-context-protocol) as a universal way to connect assistants to data and tools. [By its first anniversary](https://blog.modelcontextprotocol.io/posts/2025-11-25-first-mcp-anniversary/), it had become a de facto integration standard, with thousands of servers and a public registry. MCP does not standardize long-term memory, but it is now the common socket through which memory layers attach.

[Mem0](https://arxiv.org/abs/2504.19413) (April 2025) extracts, consolidates, and retrieves salient facts from conversations, with a graph-memory variant; on the LOCOMO benchmark the authors report stronger results than several baselines and much lower latency and token cost than a full-context approach. [Letta’s Context Repositories (12 February 2026)](https://www.letta.com/blog/context-repositories/) take a more portable path: git-backed Markdown memory files that humans and agents can inspect, version, and sync across machines. A local dossier agent should treat memory as user-owned artifacts and expose the library through MCP.

## RAG over personal libraries

[Microsoft Research’s GraphRAG](https://www.microsoft.com/en-us/research/blog/graphrag-unlocking-llm-discovery-on-narrative-private-data/) (February 2024; paper [arXiv:2404.16130](https://arxiv.org/abs/2404.16130)) extracts an entity graph and community summaries from a private corpus, with substantial gains over vector RAG on global, corpus-level questions. [Official documentation](https://microsoft.github.io/graphrag/index/default_dataflow/) is explicit about provenance: documents are sliced into TextUnits that extracted entities, relations, and optional claims reference. [The project](https://microsoft.github.io/graphrag/) also documents local, global, DRIFT, and baseline search modes. Local stacks such as [PrivateGPT](https://docs.privategpt.dev/introduction) show citation-backed retrieval can run on a self-hosted model server. The dossier should answer both local questions (“what does this paper say?”) and global ones (“what themes recur across my library?”).

## Provenance tracking

[W3C PROV](https://www.w3.org/TR/prov-overview/) remains the foundational model: provenance is information about entities, activities, and agents involved in producing a piece of data, used to assess quality and trustworthiness. [PROV-AGENT (IEEE e-Science 2025)](https://arxiv.org/abs/2508.02866) extends PROV for agentic workflows, relating prompts, responses, and decisions to workflow context, and uses MCP plus observability to capture traces.

C2PA Content Credentials provide tamper-evident, cryptographically signed manifests. A [2026 C2PA guide](https://c2pa.org/a-new-implementation-guide-for-content-credentials/) describes machine-readable AI disclosure, localization of AI-modified regions, and recording of prompts and other ingredients. [TRACE](https://www.countermetrics.org/trace-project/), announced around the October 2026 STM Frankfurt conference, aims to keep provenance and attribution intact as AI systems retrieve and synthesize literature. [NISO is piloting a minimum metadata model](https://www.niso.org/niso-io/2026/11/can-standards-move-pace-ai) for AI provenance; the output will be a candidate for production testing, not yet a formal standard. Citation-grounded products already expect inspectable claims; provenance standards require that those links remain verifiable as evidence is copied or transformed.

## Implications for the Personal Research Dossier

These threads suggest a coherent architecture:

1. **Be the durable store that cloud research agents usually are not.** Import reports and sources so evidence compounds, in the same spirit as NotebookLM’s “report plus sources” loop.
2. **Represent the library as a provenance-aware personal knowledge graph**—claims, sources, relations, and conflicts—not only as embeddings.
3. **Keep agent memory portable and local-first** (files, git, MCP), consistent with an open-source core and a local agent.
4. **Combine vector RAG with graph and community methods** for pinpoint, citation-grounded answers and corpus-level synthesis.
5. **Record PROV-style traces** and, where relevant, C2PA- or TRACE-compatible attribution metadata, so answers stay auditable as the package grows and moves between machines and tools.

The opportunity is not to out-research Gemini or Elicit on the open web. It is to be the personal, portable evidence layer those tools currently lack: a growing, citable, user-owned record of what was found, where it came from, and how an agent used it.

## References

- Anthropic. “Introducing the Model Context Protocol.” 25 November 2024. https://www.anthropic.com/news/model-context-protocol
- C2PA. “A New Implementation Guide for Content Credentials.” 2026. https://c2pa.org/a-new-implementation-guide-for-content-credentials/
- Carpenter, Todd. “Can Standards Move at the Pace of AI?” NISO, November 2026. https://www.niso.org/niso-io/2026/11/can-standards-move-pace-ai
- Chhikara, Prateek, et al. “Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory.” arXiv:2504.19413, 28 April 2025. https://arxiv.org/abs/2504.19413
- COUNTER Metrics. “Introducing TRACE.” 6 October 2026. https://www.countermetrics.org/trace-project/
- Edge, Darren, et al. “From Local to Global: A GraphRAG Approach to Query-Focused Summarization.” arXiv:2404.16130, 2024 (rev. 19 February 2025). https://arxiv.org/abs/2404.16130
- Elicit. “Introducing Elicit Research Agent.” 4 August 2026. https://elicit.com/blog/introducing-elicit-research-agent
- Elicit. “Introducing Elicit Systematic Review.” 20 February 2025. https://elicit.com/blog/systematic-review
- Google. “Gemini Deep Research — your personal research assistant.” https://gemini.google/overview/deep-research/
- Google. “NotebookLM adds Deep Research, Docx, Sheets and more.” 13 November 2025. https://blog.google/innovation-and-ai/models-and-research/google-labs/notebooklm-deep-research-file-types/
- Kashmira, Savini, et al. “TOBUGraph: Knowledge Graph-Based Retrieval for Enhanced LLM Performance Beyond RAG.” arXiv:2412.05447. https://arxiv.org/abs/2412.05447
- Letta. “Introducing Context Repositories: Git-based Memory for Coding Agents.” 12 February 2026. https://www.letta.com/blog/context-repositories/
- Maoliniyazi, Aishan, et al. “PROM: Personal Knowledge Graph Construction with Large Language Models.” IC3K 2025. https://doi.org/10.5220/0013830900004000
- Microsoft. “Welcome to GraphRAG.” https://microsoft.github.io/graphrag/
- Microsoft. “GraphRAG Indexing Dataflow.” https://microsoft.github.io/graphrag/index/default_dataflow/
- Microsoft Research. “GraphRAG: Unlocking LLM discovery on narrative private data.” 13 February 2024. https://www.microsoft.com/en-us/research/blog/graphrag-unlocking-llm-discovery-on-narrative-private-data/
- Model Context Protocol. “One Year of MCP: November 2025 Spec Release.” 25 November 2025. https://blog.modelcontextprotocol.io/posts/2025-11-25-first-mcp-anniversary/
- OpenAI. “Introducing deep research.” 2 February 2025 (updated 10 February 2026). https://openai.com/index/introducing-deep-research/
- PrivateGPT. “Introduction.” https://docs.privategpt.dev/introduction
- Souza, Renan, et al. “PROV-AGENT: Unified Provenance for Tracking AI Agent Interactions in Agentic Workflows.” IEEE e-Science 2025. https://arxiv.org/abs/2508.02866
- W3C. “PROV-Overview.” 30 April 2013. https://www.w3.org/TR/prov-overview/
