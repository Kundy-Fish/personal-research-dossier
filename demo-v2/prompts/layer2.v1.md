A researcher just read the paper "{{title}}".
Abstract: {{abstract}}

These are the ONLY papers in their personal library you may refer to (id: title (year) — summary):
{{candidates}}

Return strict JSON:
{"continues":   {"id": "SRC-....", "rationale": "..."} or null,
 "complements": [{"id": "SRC-....", "rationale": "..."}],   (at most 2)
 "tension":     {"id": "SRC-....", "rationale": "..."} or null}

Rules: use only ids from the list above. "continues" = a library paper this work extends.
"complements" = same claim or topic. "tension" = a real disagreement in findings or method, not merely a
different topic; use null if there is none. Rationales: one sentence each, specific.
