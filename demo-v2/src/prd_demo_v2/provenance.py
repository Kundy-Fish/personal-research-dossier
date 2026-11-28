"""Provenance / traceability graph for the three-point summary.

Each summary point is linked back to the evidence it was drawn from: source
sentences, page locators, extracted figures or tables, and (when present)
related library papers already in the pack. The layout is a layered 2D graph
the UI can render as an interactive trace, alongside clickable locators and
expanded figure images.
"""
from __future__ import annotations

from .figures import Figure, match_figures_for_point, parse_locator_pages
from .ingest import Document
from .pack import SourceRecord
from .textutil import page_locator, tokens


HEADS = ("methodology", "explanation", "novelty")
HEAD_LABELS = {"methodology": "Methodology", "explanation": "Explanation", "novelty": "Overall novelty"}


def _overlap(a: str, b: str) -> float:
    ta, tb = set(tokens(a)), set(tokens(b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / min(len(ta), len(tb))


def _is_page_evidence_doc(doc: Document | None) -> bool:
    """A Document built from a filed summary is not page evidence."""
    if doc is None:
        return False
    if getattr(doc, "source", None) == "record":
        return False
    if (getattr(doc, "n_pages", 0) or 0) <= 0:
        return False
    return True


def _sentences_for_point(doc: Document | None, text: str, locator: str | None, limit: int = 3) -> list[dict]:
    if not _is_page_evidence_doc(doc) or not text:
        return []
    pages = set(parse_locator_pages(locator))
    scored = []
    for i, s in enumerate(doc.sentences):
        ov = _overlap(text, s.text)
        if pages and s.page in pages:
            ov += 0.15
        if ov < 0.35:
            continue
        scored.append((ov, i, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for ov, i, s in scored[:limit]:
        out.append({
            "id": f"sent-{s.page}-{i}",
            "kind": "sentence",
            "label": f"p. {s.page}" if s.page else "Source sentence",
            "text": s.text,
            "page": s.page or None,
            "locator": page_locator([s.page]) if s.page else None,
            "section": s.section,
            "score": round(ov, 3),
        })
    return out


def provenance_graph(
    summary: dict | None,
    doc: Document | None = None,
    figures: list[Figure] | None = None,
    record: SourceRecord | None = None,
    related: list[dict] | None = None,
) -> dict:
    """Return ``{nodes, edges}`` with a layered layout (x in [0, 1], y in [0, 1])."""
    figures = figures or []
    related = related or []
    nodes: list[dict] = []
    edges: list[dict] = []

    def add(node: dict) -> str:
        if not any(n["id"] == node["id"] for n in nodes):
            nodes.append(node)
        return node["id"]

    paper_id = record.id if record else (doc.content_hash if doc else "paper")
    paper_title = (record.title if record else None) or (doc.title if doc else "This paper")
    add({
        "id": f"paper:{paper_id}", "kind": "paper", "label": paper_title,
        "text": paper_title, "page": None, "locator": None,
    })

    points = []
    for head in HEADS:
        pt = (summary or {}).get(head) or {}
        text = (pt.get("text") or "").strip()
        if not text and not pt:
            continue
        pid = f"point:{head}"
        add({
            "id": pid, "kind": "point", "head": head,
            "label": HEAD_LABELS[head], "text": text or "Not stated clearly in the extracted text.",
            "page": None, "locator": pt.get("locator"),
        })
        edges.append({"from": pid, "to": f"paper:{paper_id}", "rel": "summarises"})
        points.append((head, pid, pt, text))

    # Evidence layer: sentences, figures, pages, related pack sources
    for head, pid, pt, text in points:
        loc = pt.get("locator")
        sents = _sentences_for_point(doc, text, loc)
        figs = match_figures_for_point(text, loc, figures, head)
        pages = parse_locator_pages(loc)
        for fig in figs:
            fid = f"fig:{fig.id}"
            add({
                "id": fid, "kind": "figure", "label": fig.label, "text": fig.caption or fig.label,
                "page": fig.page, "locator": f"p. {fig.page}", "figure_id": fig.id,
                "url": f"/api/figures/{fig.id}",
                "thin": bool(getattr(fig, "thin", False)),
            })
            edges.append({"from": pid, "to": fid, "rel": "shown_in"})
            pgid = f"page:{fig.page}"
            add({
                "id": pgid, "kind": "page", "label": f"p. {fig.page}",
                "text": f"Page {fig.page} of the paper", "page": fig.page,
                "locator": f"p. {fig.page}",
            })
            edges.append({"from": fid, "to": pgid, "rel": "located_on"})
            if fig.page not in pages:
                pages.append(fig.page)
        for sent in sents:
            add(sent)
            edges.append({"from": pid, "to": sent["id"], "rel": "derived_from"})
            if sent.get("page"):
                pgid = f"page:{sent['page']}"
                add({
                    "id": pgid, "kind": "page", "label": f"p. {sent['page']}",
                    "text": f"Page {sent['page']} of the paper", "page": sent["page"],
                    "locator": sent.get("locator"),
                })
                edges.append({"from": sent["id"], "to": pgid, "rel": "located_on"})
                if sent["page"] not in pages:
                    pages.append(sent["page"])
        for pno in pages:
            pgid = f"page:{pno}"
            add({
                "id": pgid, "kind": "page", "label": f"p. {pno}",
                "text": f"Page {pno} of the paper", "page": pno, "locator": f"p. {pno}",
            })
            # A direct point→page edge if no sentence/figure already locates it
            if not any(e["from"] == pid and e["to"] == pgid for e in edges):
                if not any(e["to"] == pgid for e in edges):
                    edges.append({"from": pid, "to": pgid, "rel": "located_on"})

        if record and not sents and not figs and not pages:
            # Seed record with no PDF: the filed Markdown itself is the evidence.
            sid = f"record:{record.id}"
            add({
                "id": sid, "kind": "record", "label": record.id,
                "text": f"Filed summary stored in the pack as {record.path or record.id}. "
                        "No source PDF is stored for this record, so pages and figures cannot be opened.",
                "page": None, "locator": None, "src_id": record.id,
            })
            edges.append({"from": pid, "to": sid, "rel": "stored_as"})

    for rel in related:
        src_id = rel.get("src_id") or rel.get("to") or rel.get("id")
        if not src_id:
            continue
        nid = f"source:{src_id}"
        add({
            "id": nid, "kind": "source", "label": rel.get("title") or src_id,
            "text": rel.get("rationale") or rel.get("title") or src_id,
            "page": None, "locator": None, "src_id": src_id, "rel": rel.get("rel"),
        })
        # Attach to the point that best mentions it, else to every point weakly
        # via the paper node — prefer a single edge from the paper or novelty.
        target = "point:novelty" if any(n["id"] == "point:novelty" for n in nodes) else f"paper:{paper_id}"
        for head, pid, pt, text in points:
            blob = (text + " " + (pt.get("locator") or "")).lower()
            if src_id.lower() in blob or (rel.get("title") or "").lower()[:18] in blob:
                target = pid
                break
        edges.append({"from": target, "to": nid, "rel": rel.get("rel") or "related_to"})

    _layout(nodes)
    return {"nodes": nodes, "edges": edges}


def _layout(nodes: list[dict]) -> None:
    """Assign 2D positions in a top-down provenance stack."""
    order = {"paper": 0, "point": 1, "sentence": 2, "figure": 2, "record": 2, "source": 2, "page": 3}
    layers: dict[int, list[dict]] = {}
    for n in nodes:
        layers.setdefault(order.get(n["kind"], 2), []).append(n)
    # Points stay in methodology → explanation → novelty order
    if 1 in layers:
        rank = {h: i for i, h in enumerate(HEADS)}
        layers[1].sort(key=lambda n: rank.get(n.get("head") or "", 9))
    ys = {0: 0.08, 1: 0.30, 2: 0.58, 3: 0.88}
    for layer, items in layers.items():
        k = len(items)
        for i, n in enumerate(items):
            n["x"] = 0.5 if k == 1 else (i + 0.5) / k
            # Stagger a crowded evidence row so neighbouring labels collide less.
            bump = 0.0
            if k >= 6 and layer >= 2:
                bump = 0.07 if i % 2 else 0.0
            n["y"] = min(0.96, ys.get(layer, 0.6) + bump)
