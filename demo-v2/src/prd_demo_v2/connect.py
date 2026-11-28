"""Layer 2 (In my library) and Layer 3 (New viewpoints).

Layer 2 is grounded only in pack records tagged ``shelf/library``. Matching is
deterministic: TF-IDF cosine between the paper and each library record, plus
explicit-citation detection (first-author surname + year, or title words, in a
paper sentence). *Tension* is only claimed when the paper itself cites a library
paper with contrast wording (or, with a model, when the model picks a supplied
candidate id) — otherwise the slot shows an honest empty state. Unknown ids
from a model are stripped. No library paper is ever invented.

Layer 3 is explicitly outside the pack: every item is labelled
"Hypothesis, not evidence"; adjacent-thread citations are from a small curated
list (or model knowledge) and marked "not in this pack, unverified". No web search.
"""
from __future__ import annotations

import re
from collections import Counter

from . import llm
from .config import Settings
from .ingest import Document
from .pack import SourceRecord
from .textutil import (STOPWORDS, TfIdf, cosine, page_locator, seeded_index, shared_terms,
                       third_person, tokens, word_count)

MATCH_THRESHOLD = 0.12   # cosine; below this a library paper is not offered as a connection
L2_SLOTS = [("continues", "Continues / builds on"), ("complements", "Complements / same thread"),
            ("tension", "Tension / complicates")]
L2_EMPTY = {
    "continues": "No clear predecessor in your library yet.",
    "complements": "No library paper on the same thread yet.",
    "tension": "No strong contradiction in your library yet.",
}
L2_REL = {"continues": "continues", "complements": "complements", "tension": "contradicts"}
L3_SLOTS = [("gap", "A gap this paper leaves open"), ("follow_up", "A follow-up test"),
            ("adjacent", "An adjacent thread not in your library")]

CONTRA_RE = re.compile(
    r"\b(in contrast|contrary|contradict|challenge|disagree|fails? to|failed to|unlike|"
    r"overestimat|underestimat|does not hold|do not hold|misses|missed|weaker than|cannot detect|"
    r"rather than|disputes?|at odds)", re.I)
CONT_RE = re.compile(
    r"\b(builds? on|building on|extends?|extending|follows?|following|adopts?|inspired by|"
    r"generali[sz]es|based on|we use the|as in|reuse)", re.I)

# Curated, real, well-known starting points for Layer 3 "adjacent thread" (offline path).
# Shown only as "not in this pack, unverified".
ADJACENT_THREADS = [
    ({"contamination", "leakage", "memorization", "memorisation", "membership", "training", "pretraining"},
     "Training-data memorization and membership inference",
     ["Carlini et al., 2021, \u201cExtracting Training Data from Large Language Models\u201d (USENIX Security)",
      "Shokri et al., 2017, \u201cMembership Inference Attacks Against Machine Learning Models\u201d (IEEE S&P)"]),
    ({"benchmark", "benchmarks", "leaderboard", "evaluation", "validity", "held-out", "replication"},
     "Benchmark construct validity and fresh-test-set replication",
     ["Recht et al., 2019, \u201cDo ImageNet Classifiers Generalize to ImageNet?\u201d (ICML)",
      "Raji et al., 2021, \u201cAI and the Everything in the Whole Wide World Benchmark\u201d (NeurIPS Datasets & Benchmarks)"]),
    ({"arithmetic", "math", "reasoning", "word", "grade", "verifier"},
     "Verifier-based evaluation of multi-step reasoning",
     ["Cobbe et al., 2021, \u201cTraining Verifiers to Solve Math Word Problems\u201d (arXiv:2110.14168)"]),
]


def record_text(r: SourceRecord) -> str:
    parts = [r.title, r.title, r.annotation]
    for v in (r.summary or {}).values():
        parts.append(v.get("text", ""))
    for slot in r.layer1 or []:
        parts += [it.get("text", "") for it in slot.get("items", [])]
    parts += [t.split("/", 1)[1].replace("-", " ") for t in r.tags if t.startswith(("topic/", "method/"))] * 2
    return " ".join(p for p in parts if p)


def paper_text(doc: Document) -> str:
    return " ".join([doc.title, doc.title, doc.abstract, doc.body_text])


def _surname(r: SourceRecord) -> str | None:
    if not r.authors:
        return None
    s = r.authors[0].split()[-1].strip(".,")
    return s if len(s) >= 3 else None


def _title_words(r: SourceRecord) -> list[str]:
    """Distinctive title words (lower-case, de-duplicated, order kept)."""
    seen: list[str] = []
    for w in re.findall(r"[A-Za-z]{4,}", r.title):
        lw = w.lower()
        if lw not in STOPWORDS and lw not in seen:
            seen.append(lw)
    return seen


def _ref_score(window: str, words: list[str]) -> int:
    return sum(1 for w in words if re.search(rf"\b{re.escape(w)}", window))


def _in_references(doc: Document, sur: str, title_words: list[str],
                   peers: list[list[str]] | None = None) -> bool:
    """If the paper has a reference list, require the cited entry to carry the record's title words.

    ``peers`` are the title words of other library records with the same first-author surname and
    year (e.g. Hendrycks 2021 MMLU vs Hendrycks 2021 MATH). The entry must then match *this*
    record's title better than every peer's, so one reference cannot be claimed by two records.
    """
    refs = doc.references or ""
    if not refs:
        return True  # cannot verify here; find_citation applies the in-text tie-break instead
    low = refs.lower()
    need = min(2, len(title_words))
    for m in re.finditer(rf"\b{re.escape(sur.lower())}\b", low):
        window = low[m.start(): m.start() + 300]
        mine = _ref_score(window, title_words)
        if mine < need:
            continue
        if peers and any(_ref_score(window, pw) >= mine for pw in peers):
            continue
        return True
    return False


def _peer_key(r: SourceRecord) -> tuple[str, int] | None:
    sur = _surname(r)
    return (sur.lower(), r.year) if sur and r.year else None


def find_citation(doc: Document, r: SourceRecord,
                  peers: list[SourceRecord] | None = None) -> tuple[str, int] | None:
    """Find a sentence in the paper that cites library record ``r``.

    ``peers``: other library records sharing r's first-author surname and year. When present, a
    bare "Surname et al. (Year)" is ambiguous, so the citation is only claimed if the reference
    list resolves it to ``r`` or, without a reference list, if the citing sentence (or the one
    after it) carries a title word unique to ``r`` among the colliding records.
    """
    sur = _surname(r)
    title_words = _title_words(r)
    peer_words = [_title_words(p) for p in (peers or [])]
    has_refs = bool(doc.references)
    if sur and not _in_references(doc, sur, title_words, peer_words):
        sur = None
    unique = [w for w in title_words if not any(w in pw for pw in peer_words)]
    sents = [s for s in doc.sentences if s.section != "front"]
    for k, s in enumerate(sents):
        if sur and re.search(rf"\b{re.escape(sur)}\b", s.text) and (
                (r.year and str(r.year) in s.text) or "et al" in s.text):
            if not peer_words or has_refs:
                return s.text, s.page
            ctx = (s.text + " " + (sents[k + 1].text if k + 1 < len(sents) else "")).lower()
            if any(re.search(rf"\b{re.escape(w)}", ctx) for w in unique):
                return s.text, s.page
            continue  # ambiguous between colliding records: do not claim a citation
        tw = title_words[:5]
        if len(tw) >= 3 and all(w in s.text.lower() for w in tw):
            return s.text, s.page
    return None


def match_library(doc: Document, library: list[SourceRecord]) -> list[dict]:
    """Score every library record against the paper. Deterministic."""
    if not library:
        return []
    ptoks = tokens(paper_text(doc))
    rtoks = [tokens(record_text(r)) for r in library]
    tf = TfIdf.fit([ptoks] + rtoks)
    pv = tf.vec(ptoks)
    out = []
    by_key: dict[tuple[str, int], list[SourceRecord]] = {}
    for r in library:
        if (k := _peer_key(r)):
            by_key.setdefault(k, []).append(r)
    for r, rt in zip(library, rtoks):
        rv = tf.vec(rt)
        sim = cosine(pv, rv)
        k = _peer_key(r)
        peers = [p for p in by_key.get(k, []) if p.id != r.id] if k else []
        cit = find_citation(doc, r, peers)
        out.append({"rec": r, "sim": round(sim, 4), "shared": shared_terms(pv, rv, 5), "citation": cit})
    out.sort(key=lambda m: (-(m["sim"] + (0.2 if m["citation"] else 0)), m["rec"].id))
    return out


def _item(m: dict, slot: str, why: str) -> dict:
    r = m["rec"]
    ev = None
    if m["citation"]:
        q, page = m["citation"]
        ev = {"quote": q if word_count(q) <= 60 else " ".join(q.split()[:55]) + "\u2026",
              "locator": page_locator([page])}
    return {"src_id": r.id, "title": r.title, "year": r.year, "rel": L2_REL[slot],
            "score": m["sim"], "rationale": why, "evidence": ev, "status": "ai-candidate"}


def layer2_offline(doc: Document, library: list[SourceRecord]) -> dict:
    matches = match_library(doc, library)
    eligible = [m for m in matches if m["citation"] or m["sim"] >= MATCH_THRESHOLD]
    used: set[str] = set()
    slots: dict[str, list[dict]] = {"continues": [], "complements": [], "tension": []}

    for m in eligible:  # tension: only on explicit contrast wording in a citing sentence
        if m["citation"] and CONTRA_RE.search(m["citation"][0]):
            slots["tension"].append(_item(m, "tension",
                "The paper cites this library item with contrast wording (quoted below)."))
            used.add(m["rec"].id)
            break
    cont = next((m for m in eligible if m["rec"].id not in used and m["citation"]
                 and CONT_RE.search(m["citation"][0])), None)
    if cont is None:
        cont = next((m for m in eligible if m["rec"].id not in used and m["rec"].year and doc.year
                     and m["rec"].year <= doc.year and (m["citation"] or m["sim"] >= MATCH_THRESHOLD * 1.5)), None)
    if cont:
        terms = ", ".join(cont["shared"][:4])
        if cont["citation"] and CONT_RE.search(cont["citation"][0]):
            why = "The paper says it builds on this library item (quoted below)."
        elif cont["citation"]:
            why = f"Earlier library paper that this paper cites (quoted below); shared terms: {terms}."
        else:
            why = f"Earlier library paper on the same problem; shared terms: {terms}."
        slots["continues"].append(_item(cont, "continues", why))
        used.add(cont["rec"].id)
    for m in eligible:
        if m["rec"].id in used or len(slots["complements"]) >= 2:
            continue
        slots["complements"].append(_item(m, "complements",
            f"Same thread; shared terms: {', '.join(m['shared'][:4])} (similarity {m['sim']:.2f})."))
        used.add(m["rec"].id)
    return _assemble(slots, library, matches, "offline-deterministic")


def _assemble(slots, library, matches, generator) -> dict:
    out = []
    for key, title in L2_SLOTS:
        items = slots.get(key) or []
        out.append({"key": key, "title": title, "items": items,
                    "empty": None if items else (
                        "Your library is empty \u2014 add papers with a right swipe." if not library
                        else L2_EMPTY[key])})
    best = matches[0]["sim"] if matches else 0.0
    return {"slots": out, "generator": generator, "library_size": len(library),
            "threshold": MATCH_THRESHOLD, "best_similarity": best,
            "note": ("Grounded only in records tagged shelf/library. Content is deterministic for this "
                     "paper and pack (no reshuffle on refresh).")}


def layer2(doc: Document, library: list[SourceRecord], s: Settings, use_model: bool) -> dict:
    base = layer2_offline(doc, library)
    if not use_model or not library:
        return base
    matches = match_library(doc, library)
    cands = [m for m in matches if m["citation"] or m["sim"] >= MATCH_THRESHOLD][:5]
    if not cands:
        return base
    try:
        _, tpl = llm.load_prompt("layer2.v1")
        listing = "\n".join(f"- {m['rec'].id}: {m['rec'].title} ({m['rec'].year}) — "
                            f"{(m['rec'].summary or {}).get('explanation', {}).get('text', '')[:300]}" for m in cands)
        data = llm.generate_json(s, llm.render(tpl, title=doc.title, abstract=doc.abstract[:1500],
                                                candidates=listing), seed=int(doc.content_hash[7:13], 16))
    except Exception:
        return base
    by_id = {m["rec"].id: m for m in cands}
    slots: dict[str, list[dict]] = {"continues": [], "complements": [], "tension": []}
    used: set[str] = set()
    for key in ("tension", "continues", "complements"):
        val = data.get(key)
        vals = val if isinstance(val, list) else [val]
        for v in vals:
            if not isinstance(v, dict):
                continue
            sid = str(v.get("id", "")).strip()
            if sid not in by_id or sid in used:  # strip unknown / duplicate ids
                continue
            slots[key].append(_item(by_id[sid], key, str(v.get("rationale", ""))[:400] or "Model-proposed."))
            used.add(sid)
            if key != "complements" or len(slots[key]) >= 2:
                break
    return _assemble(slots, library, matches, f"ollama:{s.model_name} (ids validated)")


# ---- Layer 3 -------------------------------------------------------------------------------

def key_phrases(doc: Document, k: int = 4) -> list[str]:
    keep = ("abstract", "introduction", "method", "conclusion")
    pool = [s for s in doc.sentences if s.section in keep] or [s for s in doc.sentences if s.section != "front"]
    words_by_sent = [re.findall(r"\b[a-z]{3,}(?:-[a-z]{3,})?\b", s.text.lower()) for s in pool]
    bi: Counter[str] = Counter()
    uni: Counter[str] = Counter()
    for ws in words_by_sent:
        for a, b in zip(ws, ws[1:]):
            if a not in STOPWORDS and b not in STOPWORDS and len(a) > 3 and len(b) >= 3:
                bi[f"{a} {b}"] += 1
        for w in ws:
            if w not in STOPWORDS and len(w) > 5:
                uni[w] += 1
    phrases = [p for p, c in sorted(bi.items(), key=lambda x: (-x[1], x[0])) if c >= 2][:k]
    for w, _ in sorted(uni.items(), key=lambda x: (-x[1], x[0])):
        if len(phrases) >= k:
            break
        if not any(w in p for p in phrases):
            phrases.append(w)
    return phrases or ["the main effect", "the evaluation setup"]


LIMIT_RE = re.compile(
    r"\b(limit|future work|(?:we|authors?) do not (?:establish|address|test|measure|study|know)|"
    r"does not (?:establish|address|cover)|not address|leaves? open|open question|remains? unclear|"
    r"only (?:covers?|on|for|with|in)\b|caveat|cannot (?:rule out|determine|establish|detect))", re.I)
STRONG_LIMIT_RE = re.compile(r"\b(limitation|limited to|only covers|future work|not establish|we do not|"
                             r"remains? unclear|open question)", re.I)
FOLLOW_UP_TEMPLATES = [
    "Replicate on fresh data: repeat the paper's headline measurement on a newly collected sample, gathered "
    "after the original data cut-off, with the protocol unchanged. If the effect on {a} holds at a similar "
    "size, the explanation gains support; if it shrinks, suspect artefacts of the original sample.",
    "Ablation: remove one ingredient of the method at a time (start with the step that drives {a}) and "
    "re-measure the headline result with confidence intervals over repeated runs, to see which step carries "
    "the effect.",
    "Dose\u2013response: vary the main manipulated factor in at least three steps and check that the outcome "
    "moves monotonically, as the paper's explanation predicts; a flat or non-monotonic curve would complicate "
    "the story around {a}.",
]


def layer3_offline(doc: Document, library: list[SourceRecord]) -> dict:
    seed = doc.content_hash
    phrases = key_phrases(doc)
    ok = [s for s in doc.sentences if LIMIT_RE.search(s.text) and 8 <= word_count(s.text) <= 60
          and s.text[:1].isupper()]
    rank = {"limitations": 0, "discussion": 1, "conclusion": 1}
    limits = sorted(ok, key=lambda s: (rank.get(s.section, 2), 0 if STRONG_LIMIT_RE.search(s.text) else 1))
    if limits:
        best = rank.get(limits[0].section, 2)
        pool = [x for x in limits if rank.get(x.section, 2) == best][:3]
        s0 = pool[seeded_index(seed + "gap", len(pool))]
        gap = (f"The paper flags its own limit: \u201c{third_person(s0.text)}\u201d ({page_locator([s0.page]) or 'text'}). "
               f"Open gap: whether the conclusion about {phrases[0]} still holds once that limit is lifted.")
    else:
        gap = (f"The paper does not state its limits explicitly. Open gap: whether the reported effect on "
               f"{phrases[0]} survives a change in {phrases[1] if len(phrases) > 1 else 'the setup'}.")
    tpl = FOLLOW_UP_TEMPLATES[seeded_index(seed + "follow", len(FOLLOW_UP_TEMPLATES))]
    follow = tpl.format(a=phrases[0], b=phrases[1] if len(phrases) > 1 else "the evaluation protocol")

    ptoks = set(re.findall(r"[a-z][a-z\-]+", paper_text(doc).lower()))
    lib_titles = {r.title.lower() for r in library}
    scored = []
    for i, (trig, name, cites) in enumerate(ADJACENT_THREADS):
        hits = len(trig & ptoks)
        cites = [c for c in cites if not any(t[:30] in c.lower() for t in lib_titles)]
        scored.append((hits, -i, name, cites))
    scored.sort(reverse=True)
    if scored and scored[0][0] >= 2:
        _, _, name, cites = scored[0]
        adj = {"text": f"{name}: a neighbouring line of work that bears on {phrases[0]} but is not in your library.",
               "citations": cites[:2]}
    else:
        adj = {"text": (f"Look outside this pack for work combining \u201c{phrases[0]}\u201d with "
                        f"\u201c{phrases[-1]}\u201d. No curated starting citation for this topic in the offline demo."),
               "citations": []}
    items = {
        "gap": {"text": gap, "citations": []},
        "follow_up": {"text": follow, "citations": []},
        "adjacent": adj,
    }
    return _assemble3(items, "offline-deterministic")


def _assemble3(items: dict, generator: str) -> dict:
    slots = []
    for key, title in L3_SLOTS:
        it = items[key]
        slots.append({"key": key, "title": title, "label": "Hypothesis, not evidence",
                      "text": it["text"], "citations": it.get("citations", []),
                      "citation_label": "not in this pack, unverified" if it.get("citations") else None})
    return {"slots": slots, "generator": generator,
            "note": "Outside your pack. No web search. Nothing here is written to the pack as a claim."}


def layer3(doc: Document, library: list[SourceRecord], s: Settings, use_model: bool) -> dict:
    base = layer3_offline(doc, library)
    if not use_model:
        return base
    try:
        _, tpl = llm.load_prompt("layer3.v1")
        data = llm.generate_json(s, llm.render(tpl, title=doc.title, abstract=doc.abstract[:2000],
                                                library="\n".join(f"- {r.title}" for r in library) or "(empty)"),
                                 seed=int(doc.content_hash[7:13], 16))
        items = {}
        for key, _ in L3_SLOTS:
            v = data.get(key) or {}
            text = (v.get("text") if isinstance(v, dict) else str(v)).strip()
            if word_count(text) < 8:
                return base
            cites = [str(c) for c in (v.get("citations") or [])][:2] if isinstance(v, dict) else []
            items[key] = {"text": text, "citations": cites if key == "adjacent" else []}
        return _assemble3(items, f"ollama:{s.model_name}")
    except Exception:
        return base
