---
id: DOS-0001
title: "Benchmark leakage in LLM evaluation"
schema_version: "0.1.0"
status: active
tags: [type/dossier, topic/llm-eval, topic/benchmark-leakage]
sources: [SRC-0001, SRC-0002, SRC-0003, SRC-0004]
---

# Summary

Headline benchmark scores (MMLU, HELM scenarios) are read as capability measurements. Detection
methods for test-set contamination (SRC-0003, SRC-0004) suggest that reading needs a contamination
check alongside the score.

# Sources

- [SRC-0001] Measuring Massive Multitask Language Understanding (2021)
- [SRC-0002] Holistic Evaluation of Language Models (2022)
- [SRC-0003] Proving Test Set Contamination in Black Box Language Models (2023)
- [SRC-0004] Time Travel in LLMs: Tracing Data Contamination in Large Language Models (2023)

# Open Questions

## [Q-0001] How much of the observed benchmark gain remains after decontamination?

status: open
