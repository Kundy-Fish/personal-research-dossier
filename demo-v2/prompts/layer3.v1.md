A researcher read the paper "{{title}}".
Abstract: {{abstract}}
Their library already contains:
{{library}}

Suggest new viewpoints OUTSIDE their library. Return strict JSON:
{"gap":       {"text": "one gap this paper leaves open (1–2 sentences)"},
 "follow_up": {"text": "one concrete follow-up measurement, ablation or replication (1–2 sentences)"},
 "adjacent":  {"text": "one adjacent research thread not in the library (1–2 sentences)",
               "citations": ["at most two well-known starting citations, Author et al., Year, Title"]}}

These are hypotheses, not evidence. Do not claim anything is established. If unsure of a citation, omit it.
