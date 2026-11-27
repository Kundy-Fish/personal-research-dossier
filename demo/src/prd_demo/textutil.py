"""Small, dependency-free text helpers used by the offline (no-model) path.

Everything here is deterministic so the same PDF + pack gives the same card.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass

STOPWORDS = set(
    """a about above after again against all also am an and any are as at be because been before
being below between both but by can could did do does doing down during each few for from further
had has have having he her here hers herself him himself his how i if in into is it its itself
just me more most my myself no nor not now of off on once only or other our ours ourselves out over
own same she should so some such than that the their theirs them themselves then there these they
this those through to too under until up very was we were what when where which while who whom why
will with would you your yours yourself yourselves et al fig figure table section paper papers work
show shows shown use used using via however thus therefore one two three may might must new based
approach results result propose proposed method methods study data model models e g i e etc we us
within across without per can't cannot whether many much well first second also""".split()
)

_WORD = re.compile(r"[a-z][a-z0-9-]{2,}")


def normalize_ws(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # de-hyphenate line breaks
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    return re.sub(r"\s{2,}", " ", text).strip()


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\[])")
_ABBREV_END = re.compile(r"\b(?:e\.g|i\.e|et al|Fig|Eq|vs|cf|No|pp|p)\.$")


def split_sentences(text: str) -> list[str]:
    parts = _SENT_SPLIT.split(text)
    out: list[str] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if out and _ABBREV_END.search(out[-1]):
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out


def stem(w: str) -> str:
    for suf in ("ies", "ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokens(text: str) -> list[str]:
    return [stem(w) for w in _WORD.findall(text.lower()) if w not in STOPWORDS]


def word_count(text: str) -> int:
    return len(text.split())


def third_person(s: str) -> str:
    """Light rewrite so extractive sentences read as a summary, not a quote."""
    reps = [
        (r"\bWe\b", "The authors"),
        (r"\bwe\b", "the authors"),
        (r"\bOur\b", "Their"),
        (r"\bour\b", "their"),
        (r"\bIn this paper,?\s*", ""),
        (r"\bThis paper\b", "The paper"),
    ]
    for pat, rep in reps:
        s = re.sub(pat, rep, s)
    s = s.strip()
    return s[:1].upper() + s[1:] if s else s


def seeded_index(seed: str, n: int) -> int:
    if n <= 0:
        return 0
    return int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % n


@dataclass
class TfIdf:
    idf: dict[str, float]

    @classmethod
    def fit(cls, docs: list[list[str]]) -> "TfIdf":
        df: Counter[str] = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        return cls({t: math.log((1 + n) / (1 + c)) + 1.0 for t, c in df.items()})

    def vec(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        v = {t: (1 + math.log(c)) * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def shared_terms(a: dict[str, float], b: dict[str, float], k: int = 5) -> list[str]:
    common = sorted(((a[t] * b[t], t) for t in a.keys() & b.keys()), reverse=True)
    return [t for _, t in common[:k]]


def top_terms(vec: dict[str, float], k: int = 8) -> list[str]:
    return [t for t, _ in sorted(vec.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]


def page_locator(pages: list[int]) -> str | None:
    ps = sorted(set(p for p in pages if p))
    if not ps:
        return None
    if len(ps) == 1:
        return f"p. {ps[0]}"
    return f"pp. {ps[0]}\u2013{ps[-1]}"
