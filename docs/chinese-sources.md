# Chinese-Language Sources on Personal Research Knowledge Management and AI Research Assistants

**Compiled:** 2026-11-27  
**For:** Personal Research Dossier (个人科研芯片 / 个人研究卷宗), an open-source, personal, portable, continuously growing research evidence package (open-source core, lightweight web UI, local agent). Formerly *research-evidence-pack*.  
**Origin:** The project concept was first summarized in Jiankun’s Doubao 主对话 (“个人科研芯片 概念汇总”). This document does not quote or link that private conversation; relevance notes and takeaways below are written against that concept (structured literature nodes and evidence-relation edges, hypothesis tracking, a convergence-first “onion-peeling” UI, local-first data ownership, and optional Zotero sync).

## Purpose and method

This is a landscape scan of **real, verifiable Simplified-Chinese sources** on (1) personal research knowledge management (科研知识管理, 个人知识库, 文献管理), (2) AI research assistants and “deep research” / paper-reading products (AI科研助手, AI读论文, 深度研究), and (3) adjacent Chinese tools. It is intended as background for product differentiation, not as an endorsement.

**Method.** Queries were run in Chinese. Each URL below was opened or HTTP-checked on 2026-11-27. Pages that returned 404, empty bodies, WAF/captcha interstitials, or 403 blocks were dropped (notably several 知乎 threads and a 链滴/ld246 tutorial). The official CNKI AI web app at `ai.cnki.net` could not be retrieved from this environment; features are taken from a university library notice that cites that URL. Titles, dates, and points are taken only from the pages (or official notices) listed. No titles, links, dates, or quotations were invented.

**Language note for every entry:** Original language: Chinese (Simplified), unless a bilingual abstract is also present on the same page.

---

## 1. Products and tools

### 1.1 秘塔AI搜索 (Metaso AI Search)

- **Link:** [https://metaso.cn/](https://metaso.cn/)
- **Source / platform:** Official product site, Shanghai Metaso Network Technology. Homepage retrieved 2026-11-27 (title and tagline confirmed). Feature detail below also draws on the independently fetched ScienceNet review in §2.1 (18 July 2025), which describes Academic mode and Deep Research as used at that date.
- **Date:** Product ongoing; site tagline confirmed 2026-11-27.
- **Original language:** Chinese (Simplified)

**Key points**

- Official positioning is “no ads, go straight to the result” (没有广告，直达结果). The public homepage exposes entries for learning topics, file upload, slides, video generation, an API, and custom skills.
- ScienceNet’s 2025 review describes a personal knowledge base that can be used as the retrieval corpus, plus a “Deep Research” mode that shows a visible reasoning / evidence chain and can attach a large set of journal references with links back to article pages.
- The same review highlights an “Academic” search scope, intended to reduce fabricated or mis-cited references compared with unconstrained chatbot answers.
- The tool is a cloud search-and-synthesis product: answers and reports are generated in Metaso’s service, not as a researcher-owned, offline package.

**Relevance to Personal Research Dossier.** Metaso shows strong demand in China for *cited* academic search and deep-research reports, and for a personal knowledge-base mode. It does not give the researcher a portable, schema-based evidence pack (literature-node table, human-confirmed vs AI-candidate relation edges, hypothesis nodes). The Dossier can treat Metaso-style reports as *inputs*, then persist structured slices and relations locally.

---

### 1.2 CNKI AI（中国知网智能学术研究助手）

- **Link:** [关于开通CNKI AI智能学术研究助手试用的通知（桂林医科大学图书馆）](https://www.glmu.edu.cn/info/1085/64124.htm)
- **Source / platform:** Guilin Medical University Library notice describing CNKI AI (`ai.cnki.net`). Official product URL is cited in the notice; the app itself was not retrievable from this environment.
- **Date:** Published 2026-10-15. Trial described as running through 2026-12-31, on campus IP, with a CNKI personal account.
- **Original language:** Chinese (Simplified)

**Key points**

- CNKI AI is presented as CNKI’s one-stop “intelligent academic research assistant,” combining AI-enhanced retrieval and knowledge services for reading, topic selection, literature reviews, and presentations.
- Six headline functions: unified Q&A over literature *and* data (with one-click source tracing, formatted references, and table export); “Deep Research” Q&A; intelligent topic selection; assistance with proposals and research frameworks; one-click literature reviews; and generation of academic presentation slides.
- Deep Research is described in two modes (“学术新锐” / more accessible, and “研究专家” / more formal). It supports tracing claims back to full text **and a viewpoint network graph that visualizes supporting, opposing, and neutral positions** in the literature.
- Access in this notice is institution-gated (campus IP + personal login). That is typical of CNKI rollouts and unlike a personal, portable package.

**Relevance to Personal Research Dossier.** The “viewpoint network” (support / oppose / neutral) is the closest widely deployed Chinese analogue to the Dossier’s evidence-relation graph (continuation, complementary support, contradiction). The gap: CNKI’s graph lives inside an institutional cloud product; the Dossier wants those edges in a local, model-independent package, with a clear split between AI-candidate and human-confirmed links, plus hypothesis nodes that are re-scored when new papers arrive.

---

### 1.3 知网研学 AI (CNKI Yanxue)

- **Link:** [科研处关于开通知网研学AI试用的通知（首都经济贸易大学）](https://kyc.cueb.edu.cn/ggl/fb102e14d8f44caabaa0328bf0f73abe.htm)
- **Source / platform:** Capital University of Economics and Business Research Office notice. Official site cited as [https://x.cnki.net/](https://x.cnki.net/).
- **Date:** Published 2026-03-23.
- **Original language:** Chinese (Simplified)

**Key points**

- 知网研学 AI is described as a one-stop personal learning and research platform, now combined with DeepSeek “deep thinking” and CNKI’s traceable collection. Use requires a CNKI personal account **and** institutional affiliation binding.
- Three core scenes: resource aggregation (full-collection Q&A, academic briefs, intelligent document and *paragraph* retrieval); Chinese/English close reading (guided reading, long-text summary, **multi-paper matrix analysis**, paragraph and full-text translation); and writing support (topic and submission analysis, AI literature review, writing and polishing, layout/format checks, and pre-submission review).
- The product is aimed at the full study-to-writing pipeline, not only search.
- Like CNKI AI, it is account- and institution-bound rather than a file the researcher can take away.

**Relevance to Personal Research Dossier.** Multi-paper matrix analysis and structured review/writing assistance map onto the Dossier’s structured slices (question, method, key results, validation, limits) and review-table export. The Dossier’s differentiator is to keep that matrix as a lasting, locally owned node/edge store—and to add contradiction and hypothesis tracking that survive beyond a single CNKI session.

---

### 1.4 Kimi 深度研究 (Kimi Deep Research)

- **Link:** [Kimi 深度研究是什么？产品介绍与使用方法](https://www.kimi.com/help/deep-research/deep-research-overview)
- **Source / platform:** Official Kimi Help Center, Moonshot AI.
- **Date:** Page retrieved 2026-11-27 (no explicit publication date on the page). A companion official use-case page, [AI 文献综述](https://www.kimi.com/use-cases/ai-literature-review), describes literature-review workflows on the same product.
- **Original language:** Chinese (Simplified)

**Key points**

- Deep Research is described as one of Kimi’s earliest agent products, driven by the in-house Kimi-Researcher model (end-to-end agentic RL). It is meant to run a full research loop—not just answer a question.
- The documented pipeline: intent clarification (the model asks follow-up questions); multi-step reasoning; active search with many planned queries and aggressive source filtering; optional tool use (browser, code); then a structured report with inline, clickable citations that highlight the original passage.
- Default deliverables are a long Markdown report (the page says typical length is over 10,000 Chinese characters, with on the order of two dozen traceable sources) plus a shareable interactive/visual report. Export to PDF and Word is supported. A run is said to take about 10–25 minutes and to consume a noticeable share of the monthly quota.
- Official advice is to constrain time, region, and source type, and to use the clarification step to exclude unwanted directions. The literature-review use-case page still tells users to verify every citation against the original publication.

**Relevance to Personal Research Dossier.** Kimi is a clear example of the “deep-expansion dump” the Dossier is designed *not* to make the default: long generated reports, delivered in a vendor cloud. The Dossier’s convergence-first UI (layer 1: a three-sentence summary plus three tight next steps; deep expansion opt-in and labelled as hypothesis) is a direct alternative. Kimi’s intent-clarification step and passage-level citation highlighting are worth learning from; the Dossier should persist those sources in the local node table rather than leaving them inside one chat.

---

### 1.5 AMiner（新一代 AI 科研助手升级）

- **Link:** [“搜、读、写”一站搞定，AMiner全面升级，无时差陪伴科研全流程](https://www.aminer.cn/aboutus/zh-CN/articles/68d0e8cf0bdaf175736bca8e)
- **Source / platform:** Official AMiner article (product born in Tsinghua University’s Department of Computer Science; site [https://www.aminer.cn/](https://www.aminer.cn/)).
- **Date:** Article describes a major upgrade in September 2025 (2025年9月).
- **Original language:** Chinese (Simplified)

**Key points**

- The 2025 upgrade positions AMiner as a full-process AI research assistant: academic search, a research agent, a large bibliographic database, and a personal “academic space,” with Zhipu’s GLM-4.5 models.
- Scale claimed on the page: on the order of tens of millions of scholars, hundreds of millions of papers and patents, and a large dynamic knowledge graph of citation, collaboration, affiliation, and venue relationships—bibliographic and scientometric structure, not a personal claim-level evidence graph.
- “Intelligent search” uses multi-agent query rewriting and ranking and emphasizes traceable results, with the goal of avoiding fabricated papers. “AMiner 沉思” (rumination / deep research) plans, iteratively searches, and writes reviews, proposals, or industry reports, with export to Word, Markdown, PDF, LaTeX, and PPT.
- AI reading supports upload or in-platform PDFs, rapid summaries and translation, highlight-based translation/explanation/notes, **batch comparison of papers**, and (VIP) multimodal parsing of tables, figures, and formulas. “My knowledge base / notes / follows” in Academic Space is the in-product place to park papers and notes.

**Relevance to Personal Research Dossier.** AMiner is the most complete Chinese “search–read–write” stack, including a platform knowledge graph and multi-paper comparison. What it still is not: a researcher-owned, platform-independent zip with a literature-node schema, human-confirmed contradiction edges, and hypothesis nodes that update when the local corpus grows. The Dossier can interoperate (DOI/title/PDF in; optional export) without locking data in AMiner’s academic space.

---

### 1.6 通义智文 (Tongyi Zhiwen)

- **Link:** [解密！通义智文-你的AI阅读助手！](https://developer.aliyun.com/article/1369402)
- **Source / platform:** Alibaba Cloud Developer Community (official product introduction). Experience URL given in the article: `https://tongyi.aliyun.com/zhiwen` (that URL redirected and returned an error when rechecked on 2026-11-27; the article itself was retrieved successfully).
- **Date:** 2023-11-07. Product launch stated as 2023-10-31 at Yunqi Conference, then in public beta.
- **Original language:** Chinese (Simplified)

**Key points**

- Tongyi Zhiwen is an AI reading assistant on top of Tongyi models and Alibaba’s document-intelligence stack. Modes: web pages, papers, books, and general long documents.
- Features documented in 2023: structured guides (full-text overview and section-level skimming); document Q&A with **jump-back to the source paragraph**; multi-format upload (PDF, Word, images, HTML) or URL ingest; notes that can be inserted from guides/chats and exported to PDF, Word, or Markdown; and a “document space” that stores uploads separately from reading history.
- The stated aim is both faster reading and “沉淀专属知识资产” (depositing a personal knowledge asset)—but that asset lives in the Tongyi document space.
- This source is a reading product, not a multi-step “deep research” agent (Tongyi later published a separate DeepResearch line; this entry is limited to the fetched Zhiwen article).

**Relevance to Personal Research Dossier.** Paragraph-level tracing, structured paper guides, and Markdown/PDF export are close to the Dossier’s “structured slices + loader doc any model can read.” The Dossier should keep those slices in a local, rebuildable package (optional vector cache included) so the user is not tied to Tongyi’s document space, and should add relation/hypothesis layers that a single-document reader does not provide.

---

### 1.7 思源笔记 (SiYuan Notes)

- **Link:** [思源笔记官网](https://b3log.org/siyuan)
- **Source / platform:** Official site for the open-source, local-first personal knowledge management app (also [siyuan-note/siyuan](https://github.com/siyuan-note/siyuan/) on GitHub).
- **Date:** Product ongoing; official site retrieved 2026-11-27.
- **Original language:** Chinese (Simplified)

**Key points**

- SiYuan is explicitly **open-source, local-first, and privacy-first**. Data is stored on the user’s device; the product can be used without a network. Multi-device sync is end-to-end encrypted; self-hosting via Docker is supported.
- The core unit is the *block*: block-level bidirectional links, backlink mentions that can be promoted to hard links, and both global and focused relationship graphs.
- Other built-in pieces: 20+ block types, databases with relations/rollups/templates, outline/fold workflows, large-document editing, spaced-repetition flashcards, and optional OpenAI-style assistance (continue writing, translate, summarize, brainstorm).
- It is a general PKM tool, not a literature manager: there is no first-party DOI/PDF research schema, citation graph, or hypothesis tracker on the official page.

**Relevance to Personal Research Dossier.** SiYuan is the clearest mainstream Chinese proof that researchers already want **local-first, open-source, non-lock-in knowledge stores** with a link graph. The Dossier should stay in that camp (local folder, open schema, optional paid sync) but specialize: literature nodes with fixed slices, typed evidence edges (including contradiction), hypothesis nodes, and a research-oriented, convergence-first viewer—rather than another general block-note app.

---

### 1.8 腾讯 ima（ima.copilot / 腾讯AI知识管家）

- **Link:** [ima - 腾讯AI知识管家](https://ima.qq.com/)
- **Source / platform:** Official product site (tagline confirmed on retrieve). Usage detail also from the ScienceNet review in §2.1 (18 July 2025).
- **Date:** Official site retrieved 2026-11-27; ScienceNet description dated 2025-07-18.
- **Original language:** Chinese (Simplified)

**Key points**

- Official positioning: a knowledge-base-centric “AI knowledge steward” offering a one-stop “search–read–write” (搜-读-写) experience. The public site includes knowledge bases, a discovery square, Q&A history, and desktop/mobile clients.
- ScienceNet describes ima as a place to dump documents, official-account posts, notes, and images into a personal knowledge base, then ask questions against that corpus; it can auto-summarize long documents and papers for first-pass screening, and turn a chat answer into a mind map.
- The same review notes that a personal library can be shared with permissions, and that public shared libraries exist (the example given is a collection of roughly a decade of *Nature* papers).
- ima is a Tencent cloud product; the official site emphasizes client download and signed-in use, not an open, portable export package.

**Relevance to Personal Research Dossier.** ima is a popular Chinese answer to “I collected papers and WeChat posts and can no longer find them,” plus team-shared libraries. The Dossier should ingest the same messy inputs (PDF, URL, later OCR) but store them as structured literature nodes the user owns, with swipe weighting (core vs interest), tags, and evidence edges—not only chat-over-a-cloud-folder.

---

### 1.9 FlowUs 息流

- **Link:** [FlowUs 息流官网 · 产品页](https://www.flowus.cn/product)
- **Source / platform:** Official product page. Additional, earlier product-feature description: [息流FlowUs评测（少数派, 2022-05-27）](https://sspai.com/post/73465).
- **Date:** Official page retrieved 2026-11-27; sspai review dated 2022-05-27 (the live review page also lists later AI features).
- **Original language:** Chinese (Simplified)

**Key points**

- Official positioning: a cloud-notes / docs / knowledge-base / folder suite for personal and team information management, with an embedded “FlowUs AI” assistant. Import from CSV, Markdown, and other local files is advertised.
- The 2022 sspai review (still online) describes a Notion-like block editor, multi-dimensional databases with multiple views, bidirectional links, web and WeChat clipping, PDF annotation and export of highlights, folder pages for file preview, and PC offline editing of already-synced content (not a fully offline-only app).
- That review also lists AI reading (upload a PDF, ask questions, trace citations), AI writing, and AI assistance inside databases.
- FlowUs remains a cloud collaboration and PKM workspace, not a specialist literature-evidence system.

**Relevance to Personal Research Dossier.** FlowUs (and similar Chinese Notion-likes) cover notes, databases, and light PDF Q&A, which can *look* like a literature matrix. The Dossier should not compete as a general workspace; it should remain a specialized, portable evidence package that a FlowUs or SiYuan vault might *link to*, with typed relations and hypothesis tracking those databases do not standardize.

---

## 2. Articles

### 2.1 借助AI，我找到了三百篇参考论文

- **Link:** [科学网博客（理文编辑）](https://blog.sciencenet.cn/blog-288924-1494195.html)
- **Source / platform:** ScienceNet (科学网) blog; category “科研笔记.”
- **Date:** 2025-07-18.
- **Original language:** Chinese (Simplified)

**Key points**

- The opening problem is one the Dossier also targets: literature arrives faster than it can be read; even a local PDF pile is hard to search; and summarizing a field’s trajectory by hand is overwhelming.
- Two tools are walked through: Tencent ima (personal/shared knowledge bases, retrieval Q&A, auto-summaries, mind maps) and Metaso (personal knowledge base, Academic mode, Deep Research with a visible evidence chain). In the Metaso example, a report is said to have listed 350+ journal references with click-throughs.
- The author insists that AI is only an assistant: the researcher remains the “commander” of how content is combined and is responsible for the result. Peer discussion is still treated as essential.
- The piece is also a soft promotion for a language-editing service; tool claims should be read as a user-facing demo, not a formal evaluation.

**Relevance to Personal Research Dossier.** Useful as a 2025 snapshot of how Chinese researchers actually pair a *personal library* (ima) with *cited deep research* (Metaso). The Dossier should absorb both jobs into one local package, and should hard-wire the article’s caution: AI-proposed edges and summaries stay labelled as candidates until a human confirms them.

---

### 2.2 研究生如何用 AI 辅助完成一篇综述：我的科研写作工具与实践经验

- **Link:** [少数派 / Matrix](https://sspai.com/post/118153)
- **Source / platform:** sspai (少数派), Matrix featured community post, first-person workflow of a graduate student in food science.
- **Date:** 2026-11-13.
- **Original language:** Chinese (Simplified)

**Key points**

- The author describes a review article, later accepted by the journal 《食品科学》, completed with a staged toolchain: Gemini for topic exploration and framing; **Zotero** for collection and management, with AI help on abstracts; Qwen for organizing already-curated notes and wording; ChatGPT plus Keynote/PowerPoint for figures; and a **local agent (WorkBuddy)** for citation numbering, DOI fill-in, and format checks that edit only the specified parts of a local document.
- The methodological stance is explicit: AI should cut repetitive labour, not replace scientific judgement. Topic value, reliability of results, contradictions among papers, and final wording stay with the author. Literature is functionally graded, not filtered by year alone.
- Relative to browser chatbots, the local agent is praised for “定点无损修改” (targeted, non-destructive edits) and for not forcing repeated re-uploads.
- The piece is domain-specific (an engineering-style review) and presented as one tested workflow, not a universal prescription.

**Relevance to Personal Research Dossier.** This is recent, practice-level confirmation that **Zotero remains the literature backbone** in Chinese graduate writing, that contradictions among papers are still a *human* checkpoint, and that a **local agent** that reads and writes local files is already valued. That aligns with the Dossier’s architecture (local agent + optional paid Zotero two-way sync + review-table export) and with keeping “deep” AI output off the default path.

---

### 2.3 5000字保姆级测评手册：搭建个人AI知识库，它是我最佳的第二大脑

- **Link:** [少数派](https://sspai.com/post/99603)
- **Source / platform:** sspai (少数派), product comparison by 河林.
- **Date:** 2025-05-26.
- **Original language:** Chinese (Simplified)

**Key points**

- The author starts from a familiar failure mode: files and reports are collected and never found again. An earlier Feishu wiki helped with structure and search; the new question is which *AI* knowledge-base product to use.
- Stated requirements: strong retrieval and reasoned answers over *my* materials; many source types (not only PDFs, including WeChat official accounts); desktop and mobile; sharing; low cost and friction.
- Products mentioned in the comparison set include Feishu Q&A, 纳米AI, Metaso’s knowledge base, Tencent ima, and Dedao’s Get Notes. After uploading the same ~40 curated files and asking the same questions, the author keeps **Get Notes** and **Metaso’s knowledge base** as daily drivers, and is especially positive about Metaso’s answer quality (having previously been ready to drop it).
- Practical advice: keep a library thematically tight; put only high-quality and mixed-media sources in, including notes in one’s own words; use the library for output, not for the sake of building it; avoid juggling too many tools.

**Relevance to Personal Research Dossier.** The article shows the Chinese “second brain” market clustering around **cloud AI libraries**, and it already warns that a too-broad dump makes a library fail. The Dossier can adopt the “tight theme + user-written notes + use it to write” discipline, while offering what these products do not: a research-specific schema, typed evidence relations, and a package that is not trapped in Metaso, ima, or Feishu.

---

### 2.4 Zotero 和它的朋友们: 一个文献阅读生态

- **Link:** [少数派](https://sspai.com/post/57943)
- **Source / platform:** sspai (少数派), 赵喧典.
- **Date:** 2019-12-18.
- **Original language:** Chinese (Simplified)

**Key points**

- A pre-LLM but still widely cited Chinese guide to a **Zotero-centred literature ecology**: Zotero Connector for clipping papers *and* related web/code/video material; Zotero for items, collections, tags, notes, and “Related” links; ZotFile for watch folders, tablet send/return, and naming; Nutstore (坚果云) WebDAV for storage; a third-party PDF reader; and a sync-folder + todo-list reading queue.
- The author argues for item-level (not file-level) management, early filing, tags as filters (including an “unread” tag), and using Related links for paper–code–blog–video or citing/cited-style associations.
- Sync advice reflects Chinese infrastructure: Zotero’s free storage is small; 坚果云 WebDAV is recommended as an unlimited-storage, traffic-capped workaround.
- PDF highlighting at the time lived *outside* Zotero; notes were written after highlighting. The stack is powerful but hand-assembled.

**Relevance to Personal Research Dossier.** Still the canonical Chinese description of Zotero as the metadata and PDF hub, including a primitive “relation” habit (Related links) and WebDAV-based local/cloud control. Paid two-way Zotero sync is a natural convenience feature for the Dossier; the Dossier should also go beyond Zotero Related items by typing edges (continuation, support, contradiction), hiding weak AI links, and attaching structured slices rather than only free-text notes.

---

### 2.5 科研版AI搜索来了！知乎直答接入正版论文库，一手实测在此

- **Link:** [量子位](https://www.qbitai.com/2024/11/214459.html)
- **Source / platform:** 量子位 (QbitAI), reporter 鱼羊.
- **Date:** 2024-11-01 (describes a 2024-10-31 launch).
- **Original language:** Chinese (Simplified)

**Key points**

- Zhihu’s AI search product 知乎直答 (`https://zhida.ai/`) launched a “专业搜索” (professional search) mode, described here as an early domestic combination of AI search with a licensed paper library.
- The library is reported as 50 million+ Chinese and English items from Weipu (维普), Zhihu Featured, and related sources. Users can restrict a query to the Chinese paper library, the English paper library, or Zhihu Featured; answers come with references and, for Weipu Chinese papers, in-place preview.
- Users can “park” sources and continue Q&A against that subset, or upload local files and use the product purely as a paper reader—without leaving Zhihu.
- On hallucination, the piece describes a hybrid sparse+dense retrieval stack, quality signals from Zhihu (author expertise, answer completeness), multi-agent tool use, and reranking. The product still sits inside a commercial AI-search competition (the article compares the market to Perplexity and others).

**Relevance to Personal Research Dossier.** Licensed, traceable Chinese full text (维普) is a capability a personal OSS pack cannot replace; the Dossier should ingest DOI/URL/PDF and leave database access to CNKI/Weipu/Zhihu. Zhihu’s “park sources, then ask” pattern is close to building a temporary evidence set; the Dossier’s job is to make that set **durable, local, and relational**, not a side-effect of one search session.

---

### 2.6 豆包是懂PDF论文阅读的

- **Link:** [腾讯新闻转载 / LangGPT](https://news.qq.com/rain/a/20250429A01LXQ00)
- **Source / platform:** LangGPT, published on Tencent News. The walkthrough uses the official Doubao site (`doubao.com`).
- **Date:** 2025-04-29.
- **Original language:** Chinese (Simplified)

**Key points**

- First-person comparison of PDF paper reading across DeepSeek, ChatGPT, Claude, Gemini, and Doubao, using an ICLR 2025 paper as the example.
- Doubao’s praised UX: PDF original on one side, AI chat on the other; one-click full-paper translation in a format-preserving bilingual layout, with spatial alignment and collapse of overflow text; downloadable translated PDF; in-place explanation of hard passages and lookup of unfamiliar terms.
- The author argues that side-by-side alignment reduces anxiety about translation hallucinations, because every rendered sentence can be checked against the source.
- This is a UX review, not a formal accuracy study, and it does not describe a personal knowledge base or multi-paper evidence graph.

**Relevance to Personal Research Dossier.** Doubao illustrates the “read this PDF now” layer—bilingual alignment, passage explanation—that users will compare against the Dossier’s viewer. The Dossier should stay complementary: a three-sentence summary and structured slices first (convergence-first), with deep dive into a slice or into evidence relations as an explicit next step, while leaving long-term storage out of the lightweight web UI.

---

## 3. Papers

### 3.1 基于Zotero的个人知识管理最佳实践

- **Link:** [《知识管理论坛》页面（DOI: 10.13266/j.issn.2095-5472.2024.041）](https://www.kmf.ac.cn/CN/10.13266/j.issn.2095-5472.2024.041)
- **Source / platform:** *Knowledge Management Forum* (知识管理论坛), 2024, 9(6): 563–578. Authors: 朱志赟, 谢子晴 (COMAC Shanghai Aircraft Design & Research Institute).
- **Date:** Received 2024-08-27; published 2024-12-27.
- **Original language:** Chinese (Simplified), with an English abstract on the same page.

**Key points**

- The paper frames personal knowledge management as four processes—acquire, organize, absorb, apply—and argues that Zotero is a moderately hard, full-featured, and relatively safe tool that can cover the whole loop (including web capture and building a knowledge network).
- It also discusses auxiliary translation and the use of AI *inside* the Zotero workflow.
- Practice cautions: obey confidentiality rules, keep metadata complete, and review/organize the library on a schedule.
- Conclusion: Zotero meets end-to-end PKM needs and is worth wider adoption. This is an industry-research-institute case, not a system paper about a new evidence format.

**Relevance to Personal Research Dossier.** A formal Chinese-language endorsement of Zotero as the PKM/literature substrate, including AI as an add-on and a warning about confidentiality—the same reason the Dossier is local-first and “data never locked.” Two-way Zotero sync and respect for metadata integrity should be first-class; the Dossier then adds a research evidence schema that Zotero alone does not define.

---

### 3.2 大模型赋能下学术文献服务中的智能化应用研究

- **Link:** [《情报工程》摘要页](https://journals.istic.ac.cn/qbgc/ch/reader/view_abstract.aspx?file_no=202501001&flag=1)
- **Source / platform:** *Information Engineering* (情报工程), 2025, 11(1): 3–17. Authors: 孟旭阳, 白海燕, 吕世炅, 宋梦鹏 (Institute of Scientific and Technical Information of China). Funded by NSFC/NSSFC youth project 24CTQ008.
- **Date:** 2025, issue 1 (volume year 2025).
- **Original language:** Chinese (Simplified), with an English abstract on the same page.

**Key points**

- The paper surveys typical Chinese and international AI literature-discovery tools (by web review, literature review, and hands-on use), compares them with traditional academic search, and maps functions onto stages of the research process.
- It finds that natural-language retrieval plus intelligent Q&A, and finer-grained knowledge services, are already widespread, with early gains in input, matching, presentation, interaction, and personalization—but that LLM applications are still in an early deployment phase.
- Forward-looking recommendations: more precise service across multi-turn dialogue and deeper “human–machine–intelligence” interaction; a unified multimodal knowledge service over text, tables, figures, and multi-dimensional bases; and deeper personalized, high-value knowledge-*innovation* services—not only retrieval.
- This is a service-system paper (libraries / literature platforms), not a personal-tool design.

**Relevance to Personal Research Dossier.** The “fine-grained, multimodal, multi-dimensional knowledge base” and “multi-turn precision” agenda is close to the Dossier’s structured slices (including a figure-paradigm field), incremental field overview, and loader document for any model. The Dossier implements that agenda at *personal* scale, with ownership and contradiction/hypothesis layers that institutional literature services have not standardized for an individual researcher.

---

### 3.3 面向AI for Science的图书馆科研知识服务范式转型研究

- **Link:** [《图书馆杂志》页面](https://www.libraryjournal.com.cn/CN/Y2026/V45/I8/23)
- **Source / platform:** *Library Journal* (图书馆杂志), 2026, 45(8): 23–32. Authors: 刘若奇, 吕鲲, 刘柏嵩 (Ningbo University Library / Business School).
- **Date:** Online 2026-08-15; posted 2026-08-19.
- **Original language:** Chinese (Simplified), with an English abstract on the same page.

**Key points**

- The paper argues that LLMs are now embedded across scientific work and are pushing a shift to AI for Science (AI4S), which in turn forces libraries to move beyond resource organization and access.
- It proposes a lifecycle-wide library research knowledge-service paradigm and a four-layer model: data foundation, knowledge computing, intelligent agent, and collaborative ecosystem, plus an evolution path for libraries.
- Claimed effects are better knowledge organization and use, deeper library involvement in the research innovation process, and a redefined role in the academic ecosystem.
- The unit of analysis is the **library / academic ecosystem**, not a personal evidence package.

**Relevance to Personal Research Dossier.** Useful as a 2026 conceptual map (data layer, knowledge computing, agents, collaboration) that the Dossier also has, but inverted: the primary datastore is the researcher’s local folder, the “agent layer” is a local agent, and collaboration/cloud sync is optional and paid. Institutional AI4S services and a personal dossier can coexist; they should not be confused.

---

## 4. Discussions

### 4.1 做了一个 AI 原生的文献管理工具 Zoro，主打母语阅读体验，开源了

- **Link:** [V2EX thread](https://www.v2ex.com/t/1199179)
- **Source / platform:** V2EX, author Jonb. Project link given in-thread: [https://github.com/ruihanglix/zoro](https://github.com/ruihanglix/zoro).
- **Date:** 18 March 2026 (thread date “Mar 18”; an in-thread log line is timestamped `03/18/26`).
- **Original language:** Chinese (Simplified)

**Key points**

- The author argues that Zotero/Mendeley still treat “reading in one’s native language” as an afterthought. Zoro is built as an open-source, **local-first** literature manager with bilingual/translated reading as a first-class mode (original / bilingual / translated; side-by-side PDFs; arXiv HTML translation; bilingual feeds; translations cached locally).
- The second design claim is being **AI-agent-native**: in-app Q&A over the current paper; a built-in MCP server (~35 tools) for external agents; and a file-system layout (per-paper directories, `metadata.json`, writable `attachments/`) so agents can add summaries and translations without a proprietary API.
- Other features listed: Zotero import, WebDAV sync, a full PDF annotator, a browser extension, BibTeX/RIS, and offline SQLite storage on macOS, Windows, and Linux.
- Replies are generally supportive of the idea and of full open source, but early users report practical issues (translation jobs consuming large API quotas; agents not always seeing PDF text; path quirks on Windows; agent-session errors). The author discusses using domestic model APIs for translation.

**Relevance to Personal Research Dossier.** Zoro is the closest *open-source, local-first, agent-readable* Chinese-adjacent literature tool in this set, including Zotero import and a filesystem-as-API idea that matches the Dossier’s “human- and machine-readable local folder.” The Dossier should not try to out-build a bilingual PDF reader; it should stay specialized in schema, evidence edges, hypothesis tracking, and a convergence-first UI, and it can coexist with tools like Zoro or Zotero as input/output peers.

---

### 4.2 一个科研狗开发的文献管理软件 Paperlib

- **Link:** [V2EX thread](https://www.v2ex.com/t/861794)
- **Source / platform:** V2EX, author SorryChen (a computer-vision researcher). Paperlib is described as fully open source.
- **Date:** 2022-06-24.
- **Original language:** Chinese (Simplified)

**Key points**

- The post is a practitioner critique of Papers, Mendeley, ReadCube, and Zotero: weak matching of **conference** (not only journal) metadata in CS/CV/NLP, cluttered or expensive products, and dated UI.
- Paperlib’s design goals are narrow and concrete: accurate conference metadata (ICLR, ICML, NeurIPS, ECCV, etc., including papers that lack a DOI); simple tags/folders/stars/notes; full-text and advanced search; automatic discovery of code repositories; one-key BibTeX copy; a modern UI; macOS/Windows; optional cloud sync.
- The author openly lists limits: the tool follows one person’s workflow, may lack deep Zotero features, and is essentially single-maintainer. Commenters ask about a web version (the author worries about where PDFs would live) and iPad note-taking (declined as out of scope).
- This is pre-“deep research agent,” but it is a durable statement of what some Chinese CS researchers actually need from a *manager*.

**Relevance to Personal Research Dossier.** Paperlib shows that “just wrap Zotero” is not enough for every field (conference metadata, code links, fast BibTeX). The Dossier’s literature-node table should keep venue/year/DOI but not promise to replace specialized metadata scrapers. The thread also supports the architecture choice of a **lightweight web UI that does not become the long-term store** for PDFs—the same concern the Paperlib author raised about a web edition.

---

## 5. Cross-cutting takeaways

1. **Cited generation is now table stakes; a durable personal graph is not.** Metaso, Kimi, AMiner, CNKI AI, and Zhihu 直答 all sell traceable answers or 10,000-character “deep research” reports. Almost none persist a researcher-owned literature-node table (DOI, three-sentence summary, fixed slices: question / method / key results / validation / figure paradigm / limits, user weight, notes, tags) that still makes sense when the chat is gone.

2. **The closest existing “relation” features are not yet a personal evidence-relation graph.** CNKI AI’s viewpoint network (support / oppose / neutral) and AMiner’s bibliographic knowledge graph (citation, co-authorship, affiliation) are the nearest public analogues. The Dossier’s edge types (continuation, complementary support, contradiction), hidden weak links, and **human-confirmed vs AI-candidate** distinction are still a gap—especially contradiction detection that is re-run when new papers arrive.

3. **Hypothesis tracking is largely missing.** Tools help with topic selection, reviews, and Q&A, but they do not treat idea/hypothesis nodes as first-class objects linked to supporting and conflicting papers and re-evaluated incrementally. That, plus an incremental field overview (consensus, controversies, gaps, pitfalls), is a concrete differentiator.

4. **Convergence-first UI would cut against the market default.** The default in Kimi, Metaso Deep Research, AMiner 沉思, and CNKI review generation is a long, impressive artifact. Chinese practice pieces (sspai 2026; ScienceNet 2025) already warn that the author must still judge contradictions and remain responsible. The Dossier’s onion-peeling default (layer 1 = three-sentence summary + three options: deep-dive a slice, show strong evidence relations only, or 1–2 research suggestions; deep expansion opt-in and labelled as hypothesis with sources; one-click collapse) addresses a real fatigue and safety problem.

5. **Local-first ownership is the other clear gap—and there is already demand for it.** SiYuan, Zoro, Paperlib, Zotero+坚果云, and the sspai 2026 local formatting agent all point to researchers who do not want data locked in CNKI, ima, Metaso, FlowUs, or Doubao. Institution-gated CNKI tools make the contrast sharper. The Dossier’s self-contained, model-independent zip/folder, view-only web UI, local agent, rebuildable vector cache, and “data never locked” rule sit in this minority camp and should stay there.

6. **Zotero is still the literature backbone in Chinese workflows; two-way sync is a product feature, not a nice-to-have.** The 2024 *Knowledge Management Forum* paper, the 2019 sspai ecology piece, and the 2026 sspai review workflow all keep Zotero at the centre for metadata, PDFs, and citing. Paid convenience (batch import, two-way Zotero sync, review-table export, OCR) matches how people already work, instead of asking them to abandon Zotero.

7. **Verification culture is consistent and should be schema-enforced.** Across official Kimi docs, ScienceNet, sspai, and Zhihu/QbitAI, the refrain is: check citations and numbers against the full text; AI is not the author of record. The Dossier should keep AI-proposed summaries and edges visually secondary until confirmed, and should make source passages easy to reopen (DOI / URL / PDF / later image OCR as inputs).

8. **Do not compete as a generic Chinese wiki or as a bilingual PDF reader.** FlowUs, Yuque, Feishu, and ima already cover cloud notes, team wikis, and “chat with my files.” Doubao and Zoro are investing heavily in bilingual PDF UX. The Dossier’s wedge is a specialized, portable research evidence pack: structured nodes, typed relations, hypothesis tracking, incremental overviews, and a loader document any model can use—open-source core, local agent, optional paid convenience.

---

## Appendix: collection limits and dropped leads

- **知乎 Q&A pages** (including a 2026 thread on choosing research AI tools) returned HTTP 403 and were not used.
- A **链滴 (ld246) SiYuan + Zotero tutorial** returned only a WAF/captcha page and was dropped.
- The **CNKI AI official app** (`ai.cnki.net`) did not respond from this environment; the Guilin Medical University notice was used instead. `x.cnki.net` is cited as in the CUEB notice.
- **小红书** was not reliably reachable as citable full-text discussions.
- **机器之心** and **36氪** did not yield a fetched, on-topic flagship article in this pass (量子位 did).
- **心流 (iflow.cn) / ReadPaper:** official pages exist, but the retrieved marketing text was too thin or ambiguous to support a fair product entry without guesswork, so they were omitted rather than over-described.
- Chinese **library and information-science papers** on institutional AI knowledge services are easier to find than CS papers on a *personal* research-evidence format; that academic gap is itself a reason the Dossier’s schema may be worth documenting in the open.
