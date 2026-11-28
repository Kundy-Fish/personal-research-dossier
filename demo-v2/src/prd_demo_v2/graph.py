"""Citation / reference network for the left-hand 3D view.

Built only from pack records and ``indexes/relations.jsonl`` (seed links plus
relations written when a paper is filed). Positions are deterministic so the
same pack always opens on the same layout; the client adds idle motion.
"""
from __future__ import annotations

import hashlib
import math

from .pack import Pack, SourceRecord


def _unit_from_id(src_id: str, salt: str = "") -> tuple[float, float, float]:
    h = hashlib.sha256((salt + src_id).encode()).digest()
    # Fibonacci / golden-spiral direction, jittered by the id hash so close ids don't clump.
    u = (int.from_bytes(h[:8], "big") / 2**64)
    v = (int.from_bytes(h[8:16], "big") / 2**64)
    z = 1.0 - 2.0 * u
    r = math.sqrt(max(0.0, 1.0 - z * z))
    theta = 2.0 * math.pi * v
    return r * math.cos(theta), z * 0.85, r * math.sin(theta)


def _node(r: SourceRecord, i: int, n: int) -> dict:
    # Blend a sphere layout with a mild ring so a small library still has depth.
    sx, sy, sz = _unit_from_id(r.id)
    ring = 2.0 * math.pi * (i / max(n, 1)) + (int(r.id[-2:]) if r.id[-2:].isdigit() else i) * 0.17
    x = sx * 1.15 + 0.55 * math.cos(ring)
    y = sy * 1.05
    z = sz * 1.15 + 0.55 * math.sin(ring)
    return {
        "id": r.id, "title": r.title, "year": r.year, "authors": r.authors,
        "shelf": r.shelf, "in_pack": True, "has_summary": bool(r.summary),
        "x": round(x, 4), "y": round(y, 4), "z": round(z, 4),
    }


def citation_graph(pack: Pack) -> dict:
    records = sorted(pack.records.values(), key=lambda r: r.id)
    nodes = [_node(r, i, len(records)) for i, r in enumerate(records)]
    known = {n["id"] for n in nodes}
    edges = []
    for rel in pack.relations():
        a, b = rel.get("from"), rel.get("to")
        if not a or not b or a not in known or b not in known:
            continue
        edges.append({
            "from": a, "to": b,
            "rel": rel.get("rel") or "related",
            "status": rel.get("status"),
            "rationale": rel.get("rationale") or "",
        })
    return {
        "nodes": nodes,
        "edges": edges,
        "counts": {"nodes": len(nodes), "edges": len(edges),
                   "library": len(pack.shelf("library")), "casual": len(pack.shelf("casual"))},
    }
