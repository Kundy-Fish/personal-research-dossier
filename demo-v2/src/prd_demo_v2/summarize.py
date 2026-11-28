"""Three-point summary (Methodology / Explanation / Overall novelty) and Layer 1.

Two generators, chosen by ``Settings.model_provider``:

* **Ollama** (local, ``prompts/summary.v1.md`` / ``layer1.v1.md``) — strict JSON, validated.
* **Offline extractive** (no model, deterministic) — scores the paper's own sentences
  with section- and cue-based heuristics, picks 1–3 per head (~40–80 words), rewrites
  first person to third person, and attaches page locators. Always grounded.

``auto`` tries Ollama and falls back to offline if it is not reachable; ``ollama``
raises :class:`ModelUnavailable` so the UI can show a diagnostic with Retry.
"""
from __future__ import annotations

import datetime as dt
import re

from . import llm
from .config import Settings
from .ingest import Document, Sentence
from .textutil import page_locator, third_person, tokens, word_count

HEADS = ("methodology", "explanation", "novelty")
HEAD_LABELS = {"methodology": "Methodology", "explanation": "Explanation", "novelty": "Overall novelty"}

CUES = {
    "methodology": (
        r"\b(we (propose|present|introduce|design|construct|build|train|fine-tune|evaluate|measure|"
        r"compare|collect|use|apply|run|audit|test|create|release)|our (method|approach|framework|"
        r"pipeline|protocol|audit|procedure)|dataset|benchmark|baseline|participants|sample|"
        r"trained|experiment|procedure|protocol|measured|survey|randomi[sz]ed|regression|ablation|"
        r"held-out|split|paraphras|rewrit|generat)",
        {"method": 3.0, "abstract": 2.0, "introduction": 1.0},
    ),
    "explanation": (
        r"\b(we (find|show|observe|demonstrate|report)|results? (show|indicate|suggest)|"
        r"(this|which) (suggests|indicates|means|implies)|because|due to|leads? to|explain|attribut|"
        r"correlat|accounts? for|drops?|fell|increase|decrease|improv|outperform|consistent with|"
        r"points)",
        {"results": 3.0, "discussion": 3.0, "abstract": 2.0, "conclusion": 2.0},
    ),
    "novelty": (
        r"\b(first|novel|new\b|contribution|contribute|unlike|in contrast to|prior work|previous(ly)?|"
        r"existing|we introduce|to our knowledge|state-of-the-art|rather than|instead of|"
        r"complement)",
        {"introduction": 2.0, "abstract": 2.0, "conclusion": 3.0, "discussion": 1.5},
    ),
}

L1_SLOTS = [
    ("methods_setup", "Methods and setup"),
    ("argument", "How the argument works"),
    ("novelty_limits", "Novelty, assumptions, and limits"),
]
L1_CUES = {
    "methods_setup": (
        r"(\d|dataset|benchmark|baseline|model|split|sample|measur|metric|accuracy|procedure|"
        r"protocol|setup|participants|items|we (use|run|evaluate|compare|construct|generate))",
        {"method": 3.0, "results": 1.0},
    ),
    "argument": (
        r"\b(therefore|thus|hence|because|if\b|implies|suggests|consistent with|indicat|so that|"
        r"which means|attribut|explain|we argue|evidence)",
        {"results": 2.5, "discussion": 3.0, "conclusion": 2.0, "introduction": 1.0},
    ),
    "novelty_limits": (
        r"\b(limit|assum|only|not (establish|address|cover|test)|future|caveat|threat|cannot|"
        r"does not|do not|first|novel|contribution|unlike)",
        {"limitations": 4.0, "discussion": 2.0, "conclusion": 2.0, "introduction": 1.0},
    ),
}


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _score(s: Sentence, cue: str, sect_bonus: dict[str, float]) -> float:
    n = word_count(s.text)
    if n < 7 or n > 70:
        return -1.0
    hits = len(re.findall(cue, s.text, re.I))
    if hits == 0 and sect_bonus.get(s.section, 0) < 2.5:
        return 0.0
    t = s.text
    if not (t[:1].isupper() or t[:1].isdigit()) or not t.rstrip()[-1:] in ".!?\"”)":
        return -1.0  # layout fragment, not a full sentence
    if re.match(r"^(Figure|Fig\.|Table|Tab\.|This (plot|figure|table))\b", t):
        return -1.0  # caption
    sc = 2.0 * min(hits, 3) + sect_bonus.get(s.section, 0.0)
    if re.search(r"\b(we|our)\b", t, re.I):
        sc += 1.0  # the authors' own actions/claims beat background statements
    if re.match(r"^(However|Currently|Recently|Nevertheless|Moreover),", t):
        sc -= 1.0
    if re.search(r"\d", s.text):
        sc += 0.5
    if s.text.count("[") > 2 or s.text.count("(") > 3:
        sc -= 1.0
    return sc


def _near_duplicate(a: str, b: str, thresh: float = 0.6) -> bool:
    ta, tb = set(tokens(a)), set(tokens(b))
    if not ta or not tb:
        return False
    return len(ta & tb) / min(len(ta), len(tb)) >= thresh


def _pick(sents: list[Sentence], cue: str, bonus: dict, used: set[int], min_w: int, max_w: int,
          max_n: int) -> list[int]:
    scored = sorted(
        ((sc, i) for i, s in enumerate(sents) if i not in used and (sc := _score(s, cue, bonus)) > 0),
        key=lambda x: (-x[0], x[1]),
    )
    chosen: list[int] = []
    total = 0
    for _, i in scored:
        w = word_count(sents[i].text)
        # Abstracts often restate a results sentence almost verbatim: keep one of the pair, the
        # more informative (longer) one, never both.
        if any(_near_duplicate(sents[i].text, sents[j].text) for j in used):
            continue
        dup = next((j for j in chosen if _near_duplicate(sents[i].text, sents[j].text)), None)
        if dup is not None:
            wd = word_count(sents[dup].text)
            if w > wd * 1.3 and total - wd + w <= max_w:
                chosen[chosen.index(dup)] = i
                total += w - wd
            continue
        if total + w > max_w and chosen:
            continue
        chosen.append(i)
        total += w
        if total >= min_w or len(chosen) >= max_n:
            break
    return sorted(chosen)


# Leading list/discourse markers that only make sense next to the sentence they followed in the
# paper ("This paper makes three contributions. First, ..."). Once a sentence is lifted out on its
# own they read as a seam, so they are dropped.
_LEAD_MARKER = re.compile(
    r"^(?:(?:First|Firstly|Second|Secondly|Third|Thirdly|Fourth|Finally|Lastly|Next|Then|"
    r"Moreover|Furthermore|Additionally|In addition|Also|Besides|Further|Importantly|"
    r"Specifically|In particular|To this end|To do so|As a result|Consequently|Hence|Thus|"
    r"Therefore|In summary|In conclusion|Overall)\s*,\s*|\(?(?:[ivx]{1,4}|[1-9]|[a-e])\)\s+)",
    re.I,
)


def smooth_sentence(text: str) -> str:
    """Third-person rewrite of one extracted sentence, without a dangling lead-in."""
    t = third_person(text)
    stripped = _LEAD_MARKER.sub("", t, count=1)
    if stripped != t and len(stripped.split()) >= 5:
        t = stripped[:1].upper() + stripped[1:]
    # "Their contribution ..." with no antecedent at the start of a point reads oddly.
    t = re.sub(r"^Their\b", "The authors\u2019", t)
    return t


def smooth_join(texts: list[str]) -> str:
    """Join extracted sentences into one point that reads as prose, not a list of quotes."""
    out: list[str] = []
    for i, raw in enumerate(texts):
        t = smooth_sentence(raw)
        if i > 0 and out and out[-1].startswith(("The authors ", "The authors\u2019 ", "They ")) and t.startswith("The authors "):
            t = "They " + t[len("The authors "):]  # avoid "The authors ... The authors ..."
        out.append(t)
    return " ".join(out)


def _compose(sents: list[Sentence], idx: list[int]) -> dict:
    if not idx:
        return {"text": "", "locator": None}
    text = smooth_join([sents[i].text for i in idx])
    words = text.split()
    if len(words) > 95:
        text = " ".join(words[:90]).rstrip(",;:") + "\u2026"
    return {"text": text, "locator": page_locator([sents[i].page for i in idx])}


def _summary_indices(doc: Document) -> dict[str, list[int]]:
    used: set[int] = set()
    out = {}
    for head in HEADS:
        cue, bonus = CUES[head]
        idx = _pick(doc.sentences, cue, bonus, used, 40, 85, 3)
        used.update(idx)
        out[head] = idx
    return out


def offline_summary(doc: Document) -> dict:
    out = {}
    for head, idx in _summary_indices(doc).items():
        out[head] = _compose(doc.sentences, idx)
        if not out[head]["text"]:
            out[head] = {"text": "Not stated clearly in the extracted text.", "locator": None}
    return out


def offline_layer1(doc: Document) -> list[dict]:
    sents = doc.sentences
    used = {i for idx in _summary_indices(doc).values() for i in idx}
    slots = []
    for key, title in L1_SLOTS:
        cue, bonus = L1_CUES[key]
        idx = _pick(sents, cue, bonus, used, 70, 120, 3)
        used.update(idx)
        items = [{"text": smooth_sentence(sents[i].text), "locator": page_locator([sents[i].page]),
                  "grounded": True} for i in idx]
        if not items:
            items = [{"text": "Nothing in the extracted text addresses this directly.",
                      "locator": None, "grounded": False}]
        slots.append({"key": key, "title": title, "items": items})
    return slots


# ---- model path ---------------------------------------------------------------------------

def _paper_context(doc: Document, limit_chars: int = 9000) -> str:
    pri = {"abstract": 0, "method": 1, "results": 2, "conclusion": 3, "discussion": 4,
           "limitations": 5, "introduction": 6}
    ordered = sorted(enumerate(doc.sentences), key=lambda x: (pri.get(x[1].section, 9), x[0]))
    out, n = [], 0
    for _, s in ordered:
        line = f"[p{s.page}|{s.section}] {s.text}"
        if n + len(line) > limit_chars:
            break
        out.append(line)
        n += len(line)
    return "\n".join(out)


def _grounding(doc: Document, text: str) -> tuple[bool, str | None]:
    t = set(tokens(text))
    if not t:
        return False, None
    best, page = 0.0, None
    for s in doc.sentences:
        st = set(tokens(s.text))
        if not st:
            continue
        ov = len(t & st) / len(t)
        if ov > best:
            best, page = ov, s.page
    return best >= 0.45, (f"p. {page}" if page else None)


def _model_summary(doc: Document, s: Settings) -> dict:
    pid, tpl = llm.load_prompt("summary.v1")
    seed = int(doc.content_hash[7:15], 16) % 100000
    data = llm.generate_json(s, llm.render(tpl, title=doc.title, context=_paper_context(doc)), seed=seed)
    out = {}
    for head in HEADS:
        v = data.get(head) or data.get(HEAD_LABELS[head]) or {}
        text = (v.get("text") if isinstance(v, dict) else str(v or "")).strip()
        loc = v.get("locator") if isinstance(v, dict) else None
        if word_count(text) < 15:
            raise llm.ModelBadOutput(f"Model output for {head} too short.")
        words = text.split()
        if len(words) > 100:
            text = " ".join(words[:95]) + "\u2026"
        out[head] = {"text": text, "locator": loc if isinstance(loc, str) and loc else None}
    return out, pid


def _model_layer1(doc: Document, s: Settings) -> list[dict]:
    _, tpl = llm.load_prompt("layer1.v1")
    seed = int(doc.content_hash[7:15], 16) % 100000
    data = llm.generate_json(s, llm.render(tpl, title=doc.title, context=_paper_context(doc)), seed=seed)
    slots = []
    for key, title in L1_SLOTS:
        raw = data.get(key) or []
        items = []
        for it in raw[:3]:
            text = (it.get("text") if isinstance(it, dict) else str(it)).strip()
            if not text:
                continue
            grounded, loc = _grounding(doc, text)
            items.append({"text": text, "locator": (it.get("locator") if isinstance(it, dict) else None) or loc,
                          "grounded": grounded})
        if not items:
            raise llm.ModelBadOutput(f"Model returned nothing for {key}.")
        slots.append({"key": key, "title": title, "items": items})
    return slots


def _use_model(s: Settings) -> bool:
    if s.model_provider == "offline":
        return False
    if s.model_provider == "ollama":
        return True
    return llm.model_ready(s)  # auto


def summarize(doc: Document, s: Settings) -> dict:
    """Return {"summary": {...}, "provenance": {...}}. May raise ModelUnavailable (provider=ollama)."""
    if _use_model(s):
        try:
            summary, pid = _model_summary(doc, s)
            return {"summary": summary, "provenance": {
                "generator": f"ollama:{s.model_name}", "prompt_id": pid, "generated_at": _now(),
                "note": "Local model on localhost; paper text did not leave this machine."}}
        except (llm.ModelUnavailable, llm.ModelBadOutput) as e:
            if s.model_provider == "ollama":
                raise llm.ModelUnavailable(str(e))
            fallback_note = f"The local model failed ({e}), so this is the offline summary:"
        else:  # pragma: no cover
            fallback_note = ""
    else:
        fallback_note = ("Offline summary:" if s.model_provider == "offline"
                         else "Ollama isn\u2019t running, so this is the offline summary:")
    return {"summary": offline_summary(doc), "provenance": {
        "generator": "offline-extractive", "prompt_id": "extractive.v1", "generated_at": _now(),
        "note": fallback_note + " sentences are taken from the paper itself and lightly reworded "
                "(third person, list markers removed). No model was called."}}


def layer1(doc: Document, s: Settings, summary: dict | None = None) -> dict:
    if _use_model(s):
        try:
            return {"slots": _model_layer1(doc, s), "generator": f"ollama:{s.model_name}"}
        except (llm.ModelUnavailable, llm.ModelBadOutput) as e:
            if s.model_provider == "ollama":
                raise llm.ModelUnavailable(str(e))
    return {"slots": offline_layer1(doc), "generator": "offline-extractive"}
