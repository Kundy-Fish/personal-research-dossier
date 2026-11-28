"""Durable unfiled cards (round 2).

An ingested paper that has not been swiped yet is *not* a pack record (no ``SRC-`` id is burned
before the decision, by design). Until round 1 its card lived only in agent memory and was lost on
restart. Now each unfiled job with a card is also written to the machine-local cache:

    <cache_dir>/jobs/<pack_id>/<job_id>.json   # metadata, extracted document, summary, layers
    <cache_dir>/jobs/<pack_id>/<job_id>.bin    # the uploaded PDF bytes (needed to file it later)

The cache stays outside the pack and is safe to delete (you only lose unfiled cards). Files are
removed when the card is filed or cancelled, and re-written if a filing is undone. Jobs older
than ``TTL_DAYS`` are dropped on load.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import TYPE_CHECKING

from .config import cache_dir
from .ingest import Document

if TYPE_CHECKING:  # pragma: no cover
    from .api import Job
    from .pack import Pack

TTL_DAYS = 30
VERSION = 1


def pack_key(pack: "Pack") -> str:
    try:
        pid = str(pack.manifest().get("pack_id") or "")
    except Exception:
        pid = ""
    safe = "".join(c for c in pid if c.isalnum() or c in "-_")
    return safe or "path-" + hashlib.sha256(str(pack.root.resolve()).encode()).hexdigest()[:16]


def jobs_dir(pack: "Pack") -> Path:
    return cache_dir() / "jobs" / pack_key(pack)


def _paths(pack: "Pack", job_id: str) -> tuple[Path, Path]:
    d = jobs_dir(pack)
    return d / f"{job_id}.json", d / f"{job_id}.bin"


def save(pack: "Pack | None", j: "Job") -> bool:
    """Persist an unfiled job that has a card. Returns True if written."""
    if pack is None or not j.id.startswith("job-") or j.decided or j.doc is None:
        return False
    if j.status not in ("ready", "error"):
        return False
    meta = {
        "version": VERSION, "id": j.id, "filename": j.filename, "status": j.status, "stage": j.stage,
        "error": j.error, "doc": j.doc.to_json(), "summary": j.summary, "provenance": j.provenance,
        "layers": {str(k): v for k, v in j.layers.items()}, "created": j.created, "timings": j.timings,
        "has_data": j.data is not None, "saved_at": time.time(),
    }
    try:
        text = json.dumps(meta, ensure_ascii=False)
    except (TypeError, ValueError):
        meta["layers"] = {}
        text = json.dumps(meta, ensure_ascii=False)
    jp, bp = _paths(pack, j.id)
    jp.parent.mkdir(parents=True, exist_ok=True)
    if j.data is not None:
        tmpb = bp.with_suffix(".bin.tmp")
        tmpb.write_bytes(j.data)
        tmpb.replace(bp)
    elif bp.exists():
        bp.unlink()
    tmp = jp.with_suffix(".json.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(jp)
    return True


def delete(pack: "Pack | None", job_id: str) -> None:
    if pack is None or not job_id.startswith("job-"):
        return
    for p in _paths(pack, job_id):
        try:
            p.unlink()
        except FileNotFoundError:
            pass


def load_all(pack: "Pack | None") -> list["Job"]:
    """Restore unfiled jobs for this pack, oldest first. Drops expired, broken or already-filed ones."""
    from .api import Job

    if pack is None:
        return []
    d = jobs_dir(pack)
    if not d.is_dir():
        return []
    out: list[Job] = []
    cutoff = time.time() - TTL_DAYS * 86400
    for jp in sorted(d.glob("job-*.json")):
        job_id = jp.stem
        try:
            meta = json.loads(jp.read_text(encoding="utf-8"))
            doc = Document.from_json(meta["doc"])
        except Exception:
            delete(pack, job_id)
            continue
        if meta.get("created", 0) < cutoff or pack.find_by_hash(doc.content_hash):
            delete(pack, job_id)  # expired, or the same PDF has since been filed
            continue
        bp = jp.with_suffix(".bin")
        data = bp.read_bytes() if meta.get("has_data") and bp.exists() else None
        layers = {}
        for k, v in (meta.get("layers") or {}).items():
            try:
                layers[int(k)] = v
            except ValueError:
                pass
        out.append(Job(
            id=job_id, filename=meta.get("filename") or "upload.pdf", data=data,
            status=meta.get("status", "ready"), stage=meta.get("stage", 0), error=meta.get("error"),
            doc=doc, summary=meta.get("summary"), provenance=meta.get("provenance"), layers=layers,
            created=meta.get("created", time.time()), timings=meta.get("timings") or {},
        ))
    out.sort(key=lambda j: j.created)
    return out
