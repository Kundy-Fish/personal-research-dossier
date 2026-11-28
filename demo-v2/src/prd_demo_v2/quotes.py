"""Golden / standout sentences, kept visible on the V2 page.

Quotes are selected deterministically from the paper (or, for seed records
without a PDF, from the filed three-point summary). No email or push path.
"""
from __future__ import annotations

import re

from .ingest import Document, Sentence
from .textutil import page_locator, third_person, word_count

SECTION_WEIGHT = {
    "abstract": 2.2, "conclusion": 2.0, "results": 2.0, "discussion": 1.6,
    "introduction": 1.2, "method": 1.0, "limitations": 0.8,
}

CLAIM_RE = re.compile(
    r"\b(show|shows|shown|find|found|demonstrate|report|results?|gap|first|novel|"
    r"unlike|rather than|significant|accuracy|points?|suggests?|implies?|"
    r"contribution|we introduce|the authors)\b",
    re.I,
)


def _score(s: Sentence) -> float:
    n = word_count(s.text)
    if n < 12 or n > 45:
        return -1.0
    t = s.text.strip()
    if not t[:1].isupper() or t[-1:] not in ".!?\"”":
        return -1.0
    if re.match(r"^(Figure|Fig\.|Table|Tab\.)\b", t):
        return -1.0
    sc = SECTION_WEIGHT.get(s.section, 0.6)
    sc += 0.6 * min(len(CLAIM_RE.findall(t)), 3)
    if re.search(r"\d", t):
        sc += 0.8
    if re.search(r"\b(we|our|the authors)\b", t, re.I):
        sc += 0.4
    if t.count(",") > 3 or t.count("(") > 2:
        sc -= 0.5
    return sc


def _near_dup(a: str, b: str) -> bool:
    ta, tb = set(re.findall(r"[a-z]{4,}", a.lower())), set(re.findall(r"[a-z]{4,}", b.lower()))
    if not ta or not tb:
        return False
    return len(ta & tb) / min(len(ta), len(tb)) >= 0.65


def golden_quotes(doc: Document | None, summary: dict | None = None, limit: int = 3) -> list[dict]:
    """Return up to ``limit`` standout sentences with page locators."""
    scored: list[tuple[float, Sentence]] = []
    if doc is not None:
        for s in doc.sentences:
            sc = _score(s)
            if sc > 0:
                scored.append((sc, s))
    scored.sort(key=lambda x: (-x[0], x[1].page, x[1].text))
    picked: list[Sentence] = []
    for _, s in scored:
        if any(_near_dup(s.text, p.text) for p in picked):
            continue
        picked.append(s)
        if len(picked) >= limit:
            break
    if picked:
        return [{
            "text": third_person(s.text),
            "locator": page_locator([s.page]),
            "page": s.page or None,
            "section": s.section,
        } for s in picked]
    # Seed / text-only records: lift a sentence from each filed summary point.
    out = []
    if summary:
        for head in ("methodology", "explanation", "novelty"):
            pt = (summary or {}).get(head) or {}
            text = (pt.get("text") or "").strip()
            if not text:
                continue
            sent = re.split(r"(?<=[.!?])\s+", text)[0].strip()
            if len(sent.split()) >= 8:
                out.append({
                    "text": sent if sent.endswith((".", "!", "?")) else sent + ".",
                    "locator": pt.get("locator"),
                    "page": None,
                    "section": head,
                    "from_summary": True,
                })
            if len(out) >= limit:
                break
    return out
