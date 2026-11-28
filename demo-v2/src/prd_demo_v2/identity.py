"""One-line dossier identity, e.g. “You are an expert in X, focused on Y.”

Recomputed from library papers (topic tags, then title terms) whenever the
pack changes. Casual-shelf papers do not shape the identity until promoted.
"""
from __future__ import annotations

from collections import Counter

from .pack import Pack
from .textutil import tokens

LABELS = {
    "llm-eval": "LLM evaluation",
    "benchmark": "benchmarks",
    "benchmark-leakage": "benchmark leakage",
    "contamination-check": "contamination checks",
    "soil-moisture": "soil moisture",
    "horticulture": "horticulture",
}

# Phrases used to mint topic/* slugs from a paper's own title/abstract when
# nothing already in the library is similar enough to copy tags from.
TOPIC_PHRASES: dict[str, tuple[str, ...]] = {
    "llm-eval": (
        "llm evaluation", "language model evaluation", "language models",
        "multitask language", "language understanding", "llm benchmark",
        " large language", " llm",
    ),
    "benchmark-leakage": (
        "benchmark leakage", "test set contamination", "data contamination",
        "contamination audit", "paraphrase-robust", "paraphrase robust",
        "contamination", "leakage",
    ),
    "benchmark": ("benchmark", "leaderboard"),
    "soil-moisture": (
        "soil moisture", "volumetric moisture", "volumetric soil", "soil water",
    ),
    "horticulture": (
        "tomato", "horticultur", "raised-bed", "raised bed",
        "root elongation", "cultivation", "fruit set",
    ),
}


def humanize(slug: str) -> str:
    if slug in LABELS:
        return LABELS[slug]
    return slug.replace("-", " ").replace("_", " ").strip() or slug


def _specificity(slug: str) -> int:
    """More specific tags (hyphenated refinements) outrank generic alphabetic ties."""
    return slug.count("-") * 100 + len(slug)


def _related_slug(a: str, b: str) -> bool:
    return a == b or a.startswith(b + "-") or b.startswith(a + "-")


def derive_topic_slugs(title: str, abstract: str = "") -> list[str]:
    """Mint topic slugs from a paper's own wording.

    More specific phrases are matched first so "benchmark-leakage" wins over
    a generic "benchmark" hit in the same title.
    """
    blob = f"{title or ''} {abstract or ''}".lower()
    # A leading/trailing space helps " llm" match " LLM Benchmarks".
    blob = f" {blob} "
    hits: list[str] = []
    for slug, phrases in sorted(TOPIC_PHRASES.items(), key=lambda kv: -_specificity(kv[0])):
        if not any(p in blob for p in phrases):
            continue
        if any(_related_slug(slug, h) and _specificity(h) > _specificity(slug) for h in hits):
            continue
        hits.append(slug)
    return hits


def _topic_slugs(pack: Pack) -> list[str]:
    counts: Counter[str] = Counter()
    for r in pack.shelf("library"):
        tags = [t.split("/", 1)[1] for t in r.tags if t.startswith("topic/") and "/" in t]
        if tags:
            counts.update(tags)
        else:
            # untitled / untagged library paper: weak signal from the title
            for tok in tokens(r.title)[:4]:
                counts[tok] += 0.25  # type: ignore[arg-type]
    # Rank by count, then specificity (not alphabetical), then name.
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -_specificity(kv[0]), kv[0]))
    return [k for k, _ in ranked]


def identity_line(pack: Pack | None) -> dict:
    empty = {
        "text": "Your research identity will take shape as you file papers into the library.",
        "expert_in": None, "focused_on": None,
        "library": 0, "casual": 0,
    }
    if pack is None:
        return empty
    lib, cas = pack.shelf("library"), pack.shelf("casual")
    empty["library"], empty["casual"] = len(lib), len(cas)
    if not lib:
        if cas:
            empty["text"] = (
                "You have casual reading on file; file a paper into the library to shape your research identity."
            )
        return empty
    slugs = _topic_slugs(pack)
    if not slugs:
        title = (pack.manifest().get("title") or "").strip()
        if title and "demo seed" not in title.lower():
            return {**empty, "text": f"You are building a dossier on {title}.", "expert_in": title}
        return {**empty, "text": f"You have {len(lib)} library paper{'s' if len(lib) != 1 else ''} on file."}
    x = humanize(slugs[0])
    y_slug = slugs[1] if len(slugs) > 1 else None
    y = humanize(y_slug) if y_slug else None
    if y and y.lower() == x.lower():
        y, y_slug = None, None
    text = f"You are an expert in {x}, focused on {y}." if y else f"You are an expert in {x}."
    # A distinct new direction (e.g. an off-topic library paper) should still
    # move the line, even when it is not one of the two most common slugs.
    for slug in slugs[1:]:
        if _related_slug(slug, slugs[0]):
            continue
        if y_slug and _related_slug(slug, y_slug):
            continue
        text = text.rstrip(".") + f", also exploring {humanize(slug)}."
        break
    return {**empty, "text": text, "expert_in": x, "focused_on": y}
