"""Local HTTP API (FastAPI) + static UI on http://127.0.0.1:8788.

The agent is the only writer of pack files. The browser stores nothing durable.
Daily push / email is intentionally absent in V2.
"""
from __future__ import annotations

import datetime as dt
import json
import platform
import shutil
import subprocess
import threading
import time
import traceback
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, connect, figures as figmod, graph as graphmod, identity, jobstore, llm, provenance, quotes, summarize
from .config import WEB_DIST_DIR, Settings, cache_dir, config_path, load_settings, save_settings
from .ingest import Document, IngestError, cache_get, cache_put, extract_pdf, manual_document
from .pack import Pack, PackError, SourceRecord, init_pack, is_pack, now_iso

MAX_UPLOAD = 60 * 1024 * 1024
STAGES = [("extract", "Extracting text"), ("hash", "Hashing"),
          ("summarize", "Writing the three-point summary"), ("match", "Matching your library")]
LAYERS = [
    {"n": 1, "key": "paper", "title": "This paper", "premium": False,
     "slots": [t for _, t in summarize.L1_SLOTS]},
    {"n": 2, "key": "library", "title": "In my library", "premium": True,
     "slots": [t for _, t in connect.L2_SLOTS]},
    {"n": 3, "key": "viewpoints", "title": "New viewpoints", "premium": True,
     "slots": [t for _, t in connect.L3_SLOTS]},
]
LOCKED_MSG = "Premium — locked. Turn on demo_unlock_premium in Settings to try it (no payment in this demo)."
PUSH_NOTE = (
    "Golden quotes stay on this page by design. Daily push and email are deferred "
    "until a later mobile app."
)


@dataclass
class Job:
    id: str
    filename: str
    data: bytes | None
    status: str = "queued"          # queued|running|ready|error|duplicate|cancelled
    stage: int = 0
    error: dict | None = None
    doc: Document | None = None
    summary: dict | None = None
    provenance: dict | None = None
    layers: dict = field(default_factory=dict)
    duplicate_of: str | None = None
    decided: dict | None = None
    created: float = field(default_factory=time.time)
    timings: dict = field(default_factory=dict)
    figures: list = field(default_factory=list)


class State:
    def __init__(self, settings: Settings | None = None, persist: bool = True):
        self.settings = settings or load_settings()
        self.persist = persist
        self.pack: Pack | None = None
        self.pack_error: str | None = None
        self.jobs: dict[str, Job] = {}
        self.lock = threading.RLock()
        if self.settings.pack_path:
            try:
                self.pack = Pack(Path(self.settings.pack_path))
            except Exception as e:
                self.pack_error = f"Could not open the pack at {self.settings.pack_path}: {e}"
        self.restore_jobs()

    def restore_jobs(self) -> int:
        try:
            restored = jobstore.load_all(self.pack)
        except Exception:
            traceback.print_exc()
            return 0
        for j in restored:
            self.jobs.setdefault(j.id, j)
        return len(restored)

    def persist_job(self, j: "Job") -> None:
        try:
            jobstore.save(self.pack, j)
        except Exception:
            traceback.print_exc()

    def forget_job(self, job_id: str) -> None:
        try:
            jobstore.delete(self.pack, job_id)
        except Exception:
            traceback.print_exc()

    def save(self):
        if self.persist:
            save_settings(self.settings)

    def require_pack(self) -> Pack:
        if self.pack and not is_pack(self.pack.root):
            self.pack_error = f"The pack folder {self.pack.root} is gone (deleted or moved). Open or create a pack."
            self.pack = None
        if not self.pack:
            raise HTTPException(409, {"code": "no_pack", "message": "Open or create a pack first."})
        return self.pack

    def use_model(self) -> bool:
        s = self.settings
        if s.model_provider == "offline":
            return False
        if s.model_provider == "ollama":
            return True
        return llm.model_ready(s)


def _err(status: int, code: str, message: str):
    raise HTTPException(status, {"code": code, "message": message})


def doc_for_record(rec: SourceRecord, pack: Pack) -> Document:
    if rec.content_hash:
        cached = cache_get(rec.content_hash, "doc.json")
        if cached:
            try:
                return Document.from_json(cached)
            except Exception:
                pass
        if rec.file and (pack.root / rec.file).is_file():
            try:
                d = extract_pdf((pack.root / rec.file).read_bytes(), Path(rec.file).name)
                cache_put(d.content_hash, "doc.json", d.to_json())
                return d
            except IngestError:
                pass
    from .ingest import Sentence
    from .textutil import split_sentences
    sents = []
    for head, v in (rec.summary or {}).items():
        sec = {"methodology": "method", "explanation": "results", "novelty": "conclusion"}[head]
        sents += [Sentence(t, 0, sec) for t in split_sentences(v.get("text", ""))]
    for slot in rec.layer1 or []:
        sec = {"methods_setup": "method", "argument": "discussion", "novelty_limits": "limitations"}.get(slot["key"], "body")
        sents += [Sentence(it["text"], 0, sec) for it in slot.get("items", [])]
    if rec.annotation:
        sents += [Sentence(t, 0, "abstract") for t in split_sentences(rec.annotation)]
    abstract = " ".join(s.text for s in sents[:4])
    return Document(rec.content_hash or f"sha256:{rec.id}", rec.id, rec.title, rec.authors, rec.year,
                    rec.identifiers, 0, sents, abstract, "record")


def pdf_bytes(st: State, rec: SourceRecord | None = None, job: Job | None = None) -> bytes | None:
    if job and job.data and job.data[:1024].lstrip().startswith(b"%PDF"):
        return job.data
    if rec and st.pack and rec.file:
        p = st.pack.root / rec.file
        if p.is_file():
            return p.read_bytes()
    return None


def figures_for(st: State, doc: Document | None, rec: SourceRecord | None = None,
                job: Job | None = None) -> list:
    if job is not None and job.figures:
        return job.figures
    data = pdf_bytes(st, rec, job)
    if not data or not doc:
        return []
    try:
        figs = figmod.figures_for_pdf(data, doc.content_hash)
    except Exception:
        traceback.print_exc()
        return []
    if job is not None:
        job.figures = figs
    return figs


def enrich_summary(summary: dict | None, figs: list) -> dict | None:
    if not summary:
        return summary
    out = {}
    for head, pt in summary.items():
        pt = dict(pt or {})
        text, loc = pt.get("text") or "", pt.get("locator")
        matched = figmod.match_figures_for_point(text, loc, figs, head)
        pages = figmod.parse_locator_pages(loc)
        traces = [{"locator": f"p. {p}", "page": p} for p in pages]
        for f in matched:
            if not any(t.get("page") == f.page for t in traces):
                traces.append({"locator": f"p. {f.page}", "page": f.page, "figure": f.label})
        pt["figures"] = [f.meta() for f in matched]
        pt["traces"] = traces
        out[head] = pt
    return out


def related_sources(st: State, rec: SourceRecord | None, job: Job | None = None) -> list[dict]:
    pack = st.pack
    if not pack:
        return []
    items = []
    if rec:
        for rel in pack.relations():
            other = None
            if rel.get("from") == rec.id:
                other = rel.get("to")
            elif rel.get("to") == rec.id:
                other = rel.get("from")
            if not other or other == rec.id:
                continue
            o = pack.records.get(other)
            items.append({"src_id": other, "title": o.title if o else other,
                          "rel": rel.get("rel"), "rationale": rel.get("rationale") or ""})
    l2 = (job.layers.get(2) if job else None) or {}
    for slot in l2.get("slots") or []:
        for it in slot.get("items") or []:
            sid = it.get("src_id")
            if sid and not any(x["src_id"] == sid for x in items):
                r = pack.records.get(sid)
                items.append({"src_id": sid, "title": (r.title if r else it.get("title") or sid),
                              "rel": it.get("rel"), "rationale": it.get("rationale") or ""})
    return items


def enrich_card(st: State, card: dict, doc: Document | None, rec: SourceRecord | None,
                job: Job | None = None) -> dict:
    figs = figures_for(st, doc, rec, job)
    card["summary"] = enrich_summary(card.get("summary"), figs)
    card["quotes"] = quotes.golden_quotes(doc, card.get("summary"))
    card["figures"] = [f.meta() for f in figs]
    card["has_pdf"] = bool(pdf_bytes(st, rec, job))
    related = related_sources(st, rec, job)
    card["related"] = related
    # Seed / text-only records have a Document synthesised from the filed
    # summary. That must not be treated as page evidence in the provenance graph.
    has_pdf = card["has_pdf"]
    evidence_doc = doc if has_pdf and doc is not None and (doc.n_pages or 0) > 0 and getattr(doc, "source", None) != "record" else None
    card["provenance_graph"] = provenance.provenance_graph(
        card.get("summary"), doc=evidence_doc, figures=figs, record=rec, related=related,
    )
    card["push_note"] = PUSH_NOTE
    return card


def card_from_job(st: State, j: Job) -> dict:
    d = j.doc
    card = {
        "id": j.id, "kind": "job", "status": j.status, "read_only": bool(j.decided),
        "title": d.title if d else j.filename, "authors": d.authors if d else [],
        "year": d.year if d else None, "identifiers": d.identifiers if d else {},
        "filename": j.filename, "n_pages": d.n_pages if d else 0, "content_hash": d.content_hash if d else None,
        "summary": j.summary, "provenance": j.provenance,
        "summary_error": j.error if (j.error and j.error.get("code") == "model_unavailable") else None,
        "shelf": (j.decided or {}).get("shelf"), "src_id": (j.decided or {}).get("src_id"),
        "layers": LAYERS, "premium_unlocked": st.settings.demo_unlock_premium,
    }
    return enrich_card(st, card, d, None, j)


def card_from_record(st: State, r: SourceRecord) -> dict:
    card = {
        "id": r.id, "kind": "record", "status": "filed", "read_only": True, "title": r.title,
        "authors": r.authors, "year": r.year, "identifiers": r.identifiers, "filename": r.file,
        "content_hash": r.content_hash, "summary": r.summary, "provenance": r.generation,
        "summary_error": None, "shelf": r.shelf, "src_id": r.id, "path": r.path, "annotation": r.annotation,
        "tags": r.tags, "layers": LAYERS, "premium_unlocked": st.settings.demo_unlock_premium,
        "n_pages": 0,
    }
    doc = doc_for_record(r, st.require_pack()) if st.pack else None
    if doc:
        card["n_pages"] = doc.n_pages
    return enrich_card(st, card, doc, r, None)


def job_view(st: State, j: Job) -> dict:
    return {
        "id": j.id, "status": j.status, "filename": j.filename, "error": j.error,
        "duplicate_of": j.duplicate_of,
        "stages": [{"key": k, "label": lbl,
                    "state": ("done" if i < j.stage or j.status == "ready" else
                              "active" if i == j.stage and j.status == "running" else
                              "failed" if i == j.stage and j.status == "error" else "pending")}
                   for i, (k, lbl) in enumerate(STAGES)],
        "timings": j.timings,
        "meta": ({"title": j.doc.title, "authors": j.doc.authors, "year": j.doc.year,
                  "identifiers": j.doc.identifiers} if j.doc else None),
        "card": card_from_job(st, j) if j.doc and j.status in ("ready", "error") else None,
    }


def run_pipeline(st: State, j: Job, from_stage: int = 0) -> None:
    t0 = time.time()
    j.status, j.error = "running", None
    try:
        if from_stage <= 0:
            j.stage = 0
            j.doc = extract_pdf(j.data or b"", j.filename)
            j.stage = 1
            pack = st.pack
            dup = pack.find_by_hash(j.doc.content_hash) if pack else None
            if dup:
                j.status, j.duplicate_of = "duplicate", dup.id
                j.error = {"code": "duplicate", "message": f"This PDF is already in your pack as {dup.id} "
                           f"({dup.shelf}). Open the existing record instead."}
                return
            cache_put(j.doc.content_hash, "doc.json", j.doc.to_json())
            try:
                j.figures = figmod.figures_for_pdf(j.data or b"", j.doc.content_hash)
            except Exception:
                j.figures = []
        j.timings["extract_s"] = round(time.time() - t0, 2)
        j.stage = 2
        res = summarize.summarize(j.doc, st.settings)
        j.summary, j.provenance = res["summary"], res["provenance"]
        cache_put(j.doc.content_hash, "summary.json", res)
        j.timings["summary_s"] = round(time.time() - t0, 2)
        j.stage = 3
        if st.settings.demo_unlock_premium and st.pack:
            try:
                j.layers[2] = connect.layer2(j.doc, st.pack.shelf("library"), st.settings, st.use_model())
            except Exception:
                j.layers.pop(2, None)
        j.timings["total_s"] = round(time.time() - t0, 2)
        j.status = "ready"
    except IngestError as e:
        j.status, j.error = "error", {"code": e.code, "message": e.message}
    except llm.ModelUnavailable as e:
        j.status = "error"
        j.error = {"code": "model_unavailable", "message": (
            f"The local model is unavailable: {e}. Retry, switch the model provider to 'auto'/'offline' "
            "in Settings, or file the paper now without AI text.")}
    except Exception as e:
        traceback.print_exc()
        j.status, j.error = "error", {"code": "internal", "message": f"Unexpected error: {type(e).__name__}: {e}"}
    if j.status in ("ready", "error") and j.doc is not None:
        st.persist_job(j)


def _layer(st: State, doc: Document, n: int, cache: dict, rec: SourceRecord | None, summary) -> dict:
    if n == 1:
        if rec and rec.layer1:
            return {"slots": rec.layer1, "generator": "pack"}
        if 1 not in cache:
            cache[1] = summarize.layer1(doc, st.settings, summary)
        return cache[1]
    if not st.settings.demo_unlock_premium:
        return {"locked": True, "message": LOCKED_MSG}
    pack = st.require_pack()
    lib = [r for r in pack.shelf("library") if not rec or r.id != rec.id]
    if n == 2:
        if 2 not in cache:
            cache[2] = connect.layer2(doc, lib, st.settings, st.use_model())
        return cache[2]
    if n == 3:
        if 3 not in cache:
            cache[3] = connect.layer3(doc, lib, st.settings, st.use_model())
        return cache[3]
    _err(404, "no_layer", "Layers are 1, 2 and 3.")


def _topic_tags(doc: Document, pack: Pack) -> list[str]:
    lib = pack.shelf("library")
    ms = connect.match_library(doc, lib)
    tags = []
    for m in ms[:2]:
        if m["sim"] >= connect.MATCH_THRESHOLD * 1.5:
            tags += [t for t in m["rec"].tags if t.startswith("topic/") and t not in tags]
    if not tags:
        # New research direction: mint slugs from this paper's own wording.
        tags = [f"topic/{s}" for s in identity.derive_topic_slugs(doc.title, doc.abstract or "")]
    return tags[:3]


def file_decision(st: State, j: Job, shelf: str) -> dict:
    pack = st.require_pack()
    if shelf not in ("library", "casual"):
        _err(400, "bad_shelf", "shelf must be 'library' or 'casual'.")
    if j.decided:
        _err(409, "already_filed", f"Already filed as {j.decided['src_id']}.")
    if not j.doc:
        _err(409, "not_ready", "Nothing to file yet.")
    dup = pack.find_by_hash(j.doc.content_hash)
    if dup:
        _err(409, "duplicate", f"Already in your pack as {dup.id}.")
    with pack.lock:
        src = pack.allocate("source")
        file_rel = pack.copy_file(src, j.data, j.filename) if j.data else None
        layer1 = None
        if j.summary is not None:
            try:
                layer1 = _layer(st, j.doc, 1, j.layers, None, j.summary)["slots"] if (
                    shelf == "library" or 1 in j.layers) else None
            except Exception:
                layer1 = None
        today = dt.date.today().isoformat()
        tags = ["source-type/paper", f"shelf/{shelf}"]
        if shelf == "library":
            tags += _topic_tags(j.doc, pack)
        ann = (f"Added to library on {today} from {j.filename}."
               if shelf == "library" else
               f"Kept as casual reading on {today} from {j.filename}. Not used for library "
               "connections or the identity line until moved to the library.")
        if j.summary is None:
            ann += " Filed without AI text (model unavailable at ingest)."
        rec = SourceRecord(
            id=src, title=j.doc.title, year=j.doc.year, authors=j.doc.authors,
            identifiers=j.doc.identifiers, content_hash=j.doc.content_hash, file=file_rel, tags=tags,
            generation=j.provenance, summary=j.summary, layer1=layer1, annotation=ann,
            url=(f"https://doi.org/{j.doc.identifiers['doi']}" if j.doc.identifiers.get("doi") else
                 f"https://arxiv.org/abs/{j.doc.identifiers['arxiv']}" if j.doc.identifiers.get("arxiv") else None),
        )
        path = pack.write_source(rec)
        ev_id = None
        rels = []
        if shelf == "library":
            first = next((it for slot in (layer1 or []) for it in slot["items"] if it.get("grounded") and it.get("locator")), None)
            if first:
                ev_id = pack.write_evidence(src, first["text"], first["locator"], f"Methods excerpt: {rec.title[:80]}")
            l2 = j.layers.get(2)
            if l2 is None:
                try:
                    l2 = connect.layer2_offline(j.doc, [r for r in pack.shelf("library") if r.id != src])
                except Exception:
                    l2 = {"slots": []}
            for slot in l2.get("slots", []):
                for it in slot.get("items", []):
                    if it["src_id"] in pack.records and it["src_id"] != src:
                        rels.append({"from": src, "to": it["src_id"], "rel": it["rel"], "status": "ai-candidate",
                                     "rationale": it["rationale"], "created_at": now_iso()})
            pack.add_relations(rels)
        pack.changelog(f"{src} filed to {shelf}: {rec.title}")
        pack.rebuild_indexes()
    j.decided = {"src_id": src, "shelf": shelf, "path": str(path), "evidence_id": ev_id}
    st.forget_job(j.id)
    for k in [k for k in st.jobs if k.startswith("rec:")]:
        st.jobs.pop(k, None)
    return {"ok": True, "src_id": src, "shelf": shelf, "path": str(path), "file": file_rel,
            "evidence_id": ev_id, "relations": len(rels),
            "message": f"{src} saved to {'Library' if shelf == 'library' else 'Casual reading'} → {path}"}


def create_app(settings: Settings | None = None, persist: bool = True) -> FastAPI:
    st = State(settings, persist)

    app = FastAPI(title="prd-demo-v2", version=__version__)
    app.state.st = st
    port = st.settings.port
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[f"http://127.0.0.1:{port}", f"http://localhost:{port}",
                       "http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["*"], allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def _any(request: Request, exc: Exception):
        traceback.print_exc()
        return JSONResponse({"detail": {"code": "internal", "message": f"{type(exc).__name__}: {exc}"}}, 500)

    @app.get("/api/health")
    def health():
        return {"ok": True, "version": __version__, "model": llm.ollama_health(st.settings),
                "pack": pack_info(), "premium_unlocked": st.settings.demo_unlock_premium,
                "push": {"enabled": False, "note": PUSH_NOTE},
                "egress": "Default: localhost only (Ollama if used). No uploads, no email.",
                "config_path": str(config_path()), "cache_dir": str(cache_dir())}

    @app.get("/api/settings")
    def get_settings():
        return st.settings.model_dump()

    @app.put("/api/settings")
    def put_settings(body: dict):
        body = {k: v for k, v in body.items() if k not in ("pack_path", "port")}
        if body.get("remote_endpoint"):
            _err(400, "remote_stub", "Remote model endpoints are not available in this demo (stub).")
        try:
            st.settings = Settings(**{**st.settings.model_dump(), **body})
        except Exception as e:
            _err(400, "bad_settings", str(e))
        st.save()
        return st.settings.model_dump()

    def pack_info():
        p = st.pack
        if p and not is_pack(p.root):
            st.pack, st.pack_error = None, f"The pack folder {p.root} is gone (deleted or moved). Open or create a pack."
            st.jobs.clear()
            p = None
        if not p:
            return {"open": False, "path": st.settings.pack_path, "error": st.pack_error}
        man = p.manifest()
        return {"open": True, "path": str(p.root), "title": man.get("title"), "pack_id": man.get("pack_id"),
                "schema_version": man.get("schema_version"),
                "counts": {"library": len(p.shelf("library")), "casual": len(p.shelf("casual"))},
                "warnings": p.warnings}

    @app.get("/api/pack")
    def get_pack():
        return pack_info()

    @app.post("/api/pack/open")
    def open_pack(body: dict):
        path = (body.get("path") or "").strip()
        mode = body.get("mode", "open")
        if not path:
            _err(400, "no_path", "Give a folder path on this computer.")
        root = Path(path).expanduser()
        if not root.is_absolute():
            _err(400, "relative_path", "Use an absolute folder path (e.g. ~/Research/my-pack).")
        try:
            if mode in ("create", "seed"):
                init_pack(root, seed=(mode == "seed"), title=body.get("title") or "My research dossier")
            elif not is_pack(root):
                _err(404, "not_a_pack", f"No dossier.yaml in {root}. Create a pack or load the demo seed.")
            st.pack = Pack(root)
            st.pack_error = None
        except PackError as e:
            _err(400, "pack_error", str(e))
        st.settings.pack_path = str(st.pack.root)
        st.save()
        st.jobs.clear()
        st.restore_jobs()
        return pack_info()

    @app.post("/api/pack/reload")
    def reload_pack():
        p = st.require_pack()
        if not is_pack(p.root):
            st.pack = None
            st.pack_error = f"The pack folder {p.root} is gone (deleted or moved)."
            return pack_info()
        p.rebuild_indexes()
        return pack_info()

    @app.post("/api/pack/reveal")
    def reveal():
        p = st.require_pack()
        opener = {"Darwin": ["open"], "Windows": ["explorer"]}.get(platform.system(), ["xdg-open"])
        if not shutil.which(opener[0]):
            return {"ok": False, "path": str(p.root),
                    "message": f"No file manager available here. The pack is at {p.root}"}
        try:
            subprocess.Popen(opener + [str(p.root)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True, "path": str(p.root), "message": f"Opened {p.root}"}
        except Exception as e:
            return {"ok": False, "path": str(p.root), "message": f"Could not open a file manager ({e}). The pack is at {p.root}"}

    @app.get("/api/graph")
    def citation_graph():
        return graphmod.citation_graph(st.require_pack())

    @app.get("/api/identity")
    def get_identity():
        return identity.identity_line(st.pack)

    @app.post("/api/ingest")
    async def ingest(request: Request):
        st.require_pack()
        ctype = request.headers.get("content-type", "")
        if ctype.startswith("multipart/form-data"):
            try:
                form = await request.form()
            except Exception:
                _err(400, "bad_multipart", "The upload could not be read (malformed multipart body).")
            f = form.get("file")
            if f is None or not hasattr(f, "read"):
                _err(400, "no_file", "Attach a file field named 'file'.")
            data = await f.read()
            name = f.filename or "upload.pdf"
        else:
            raw = await request.body()
            hint = 'Send a PDF as multipart field "file", or JSON {"path": "/absolute/path/paper.pdf"}.'
            if not raw.strip():
                _err(400, "empty_body", f"Empty request. {hint}")
            try:
                body = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                _err(400, "bad_json", f"The request body is not valid JSON. {hint}")
            if not isinstance(body, dict) or not body.get("path"):
                _err(400, "no_path", f"No file given. {hint}")
            p = Path(str(body.get("path"))).expanduser()
            if not p.is_absolute() or not p.is_file():
                _err(400, "bad_path", f"Not a file on this computer: {p}")
            data, name = p.read_bytes(), p.name
        if len(data) > MAX_UPLOAD:
            _err(413, "too_large", "PDF larger than 60 MB.")
        j = Job(id="job-" + uuid.uuid4().hex[:10], filename=name, data=data)
        st.jobs[j.id] = j
        threading.Thread(target=run_pipeline, args=(st, j), daemon=True).start()
        return {"job_id": j.id}

    def get_job(job_id: str) -> Job:
        j = st.jobs.get(job_id)
        if not j:
            _err(404, "no_job", "Unknown ingest job (it was filed, cancelled, or expired). Drop the PDF again.")
        return j

    @app.get("/api/jobs")
    def list_jobs():
        st.require_pack()
        items = [{"id": j.id, "status": j.status, "filename": j.filename,
                  "title": j.doc.title if j.doc else j.filename, "year": j.doc.year if j.doc else None,
                  "created": j.created}
                 for j in sorted(st.jobs.values(), key=lambda x: x.created)
                 if j.id.startswith("job-") and not j.decided and j.doc is not None
                 and j.status in ("ready", "error")]
        return {"items": items}

    @app.get("/api/jobs/{job_id}")
    def job(job_id: str):
        return job_view(st, get_job(job_id))

    @app.post("/api/jobs/{job_id}/retry")
    def retry(job_id: str):
        j = get_job(job_id)
        if j.status == "running":
            return job_view(st, j)
        start = 2 if j.doc else 0
        threading.Thread(target=run_pipeline, args=(st, j, start), daemon=True).start()
        time.sleep(0.05)
        return job_view(st, j)

    @app.post("/api/jobs/{job_id}/manual")
    def manual(job_id: str, body: dict):
        j = get_job(job_id)
        try:
            j.doc = manual_document(body.get("title", ""), body.get("abstract", ""), j.filename)
        except IngestError as e:
            _err(400, e.code, e.message)
        j.data = j.data if j.data and j.data[:4] == b"%PDF" else None
        threading.Thread(target=run_pipeline, args=(st, j, 2), daemon=True).start()
        time.sleep(0.05)
        return job_view(st, j)

    @app.delete("/api/jobs/{job_id}")
    def cancel(job_id: str):
        j = get_job(job_id)
        if not j.decided:
            st.jobs.pop(job_id, None)
            st.forget_job(job_id)
        return {"ok": True}

    def resolve(card_id: str):
        if card_id.startswith("job-"):
            j = get_job(card_id)
            if not j.doc:
                _err(409, "not_ready", "The paper is still being read.")
            return j.doc, j.layers, None, j.summary, j
        p = st.require_pack()
        rec = p.records.get(card_id)
        if not rec:
            _err(404, "no_record", f"No record {card_id} in the pack (it may have been deleted on disk).")
        cache = st.jobs.setdefault("rec:" + card_id, Job(id="rec:" + card_id, filename="", data=None)).layers
        return doc_for_record(rec, p), cache, rec, rec.summary, None

    @app.get("/api/cards/{card_id}")
    def card(card_id: str):
        if card_id.startswith("job-"):
            return card_from_job(st, get_job(card_id))
        rec = st.require_pack().records.get(card_id)
        if not rec:
            _err(404, "no_record", f"No record {card_id}.")
        return card_from_record(st, rec)

    @app.get("/api/cards/{card_id}/layers/{n}")
    def layer(card_id: str, n: int):
        doc, cache, rec, summary, job = resolve(card_id)
        try:
            before = set(cache)
            out = _layer(st, doc, n, cache, rec, summary)
            if job is not None and set(cache) != before:
                st.persist_job(job)
            return out
        except llm.ModelUnavailable as e:
            return {"error": {"code": "model_unavailable", "message": f"Local model unavailable: {e}"}}

    @app.get("/api/cards/{card_id}/pages/{page}")
    def page_image(card_id: str, page: int):
        doc, _, rec, _, job = resolve(card_id)
        data = pdf_bytes(st, rec, job)
        if not data:
            _err(404, "no_pdf", "No source PDF is stored for this record, so the page cannot be opened.")
        try:
            png, w, h = figmod.render_page_png(data, page)
        except IngestError as e:
            _err(404, e.code, e.message)
        return Response(png, media_type="image/png", headers={"X-Page": str(page), "X-Width": str(w), "X-Height": str(h)})

    @app.get("/api/cards/{card_id}/figures/{fig_id}")
    def figure_image(card_id: str, fig_id: str):
        doc, _, rec, _, job = resolve(card_id)
        figs = figures_for(st, doc, rec, job)
        fig = next((f for f in figs if f.id == fig_id), None)
        if not fig or not fig.png:
            _err(404, "no_figure", f"No extracted figure {fig_id} for this paper.")
        return Response(fig.png, media_type="image/png",
                        headers={"X-Figure": fig.label, "X-Page": str(fig.page)})

    # Shorter aliases used in figure metadata URLs (resolved via content-hash cache).
    @app.get("/api/figures/{fig_id}")
    def figure_by_id(fig_id: str):
        # Search unfiled jobs first, then cached figure dirs, then pack records.
        for j in st.jobs.values():
            for f in (j.figures or []):
                if f.id == fig_id and f.png:
                    return Response(f.png, media_type="image/png",
                                    headers={"X-Figure": f.label, "X-Page": str(f.page)})
        if st.pack:
            for rec in st.pack.records.values():
                if not rec.content_hash:
                    continue
                cached = figmod.load_cached_figures(rec.content_hash) or []
                for f in cached:
                    if f.id == fig_id and f.png:
                        return Response(f.png, media_type="image/png",
                                        headers={"X-Figure": f.label, "X-Page": str(f.page)})
                data = pdf_bytes(st, rec, None)
                if not data:
                    continue
                try:
                    figs = figmod.figures_for_pdf(data, rec.content_hash)
                except Exception:
                    continue
                for f in figs:
                    if f.id == fig_id and f.png:
                        return Response(f.png, media_type="image/png",
                                        headers={"X-Figure": f.label, "X-Page": str(f.page)})
        _err(404, "no_figure", f"No extracted figure {fig_id}.")

    @app.post("/api/cards/{card_id}/decision")
    def decision(card_id: str, body: dict):
        return file_decision(st, get_job(card_id), body.get("shelf", ""))

    @app.post("/api/cards/{card_id}/undo")
    def undo(card_id: str):
        j = get_job(card_id)
        if not j.decided:
            _err(409, "nothing_to_undo", "This paper has not been filed.")
        p = st.require_pack()
        src = j.decided["src_id"]
        p.remove_source(src)
        p.changelog(f"Undo: {src} removed (shelf write reverted; id not reused).")
        p.rebuild_indexes()
        j.decided = None
        st.persist_job(j)
        return {"ok": True, "message": f"Undone: {src} removed from the pack.", "card_id": j.id}

    @app.get("/api/shelves/{name}")
    def shelf(name: str):
        if name not in ("library", "casual"):
            _err(404, "no_shelf", "Shelves are library and casual.")
        p = st.require_pack()
        return {"shelf": name, "items": [{"id": r.id, "title": r.title, "year": r.year,
                                          "authors": r.authors, "has_summary": bool(r.summary), "path": r.path,
                                          "tags": r.tags}
                                         for r in p.shelf(name)]}

    @app.get("/api/records/{rec_id}")
    def record(rec_id: str):
        return card(rec_id)

    @app.post("/api/records/{rec_id}/promote")
    def promote(rec_id: str):
        p = st.require_pack()
        rec = p.records.get(rec_id)
        if not rec:
            _err(404, "no_record", f"No record {rec_id}.")
        if rec.shelf != "casual":
            _err(409, "not_casual", f"{rec_id} is not on the Casual shelf.")
        doc = doc_for_record(rec, p)
        with p.lock:
            rec.tags = [t for t in rec.tags if not t.startswith("shelf/")] + ["shelf/library"]
            rec.tags += [t for t in _topic_tags(doc, p) if t not in rec.tags]
            rec.annotation += f"\n\nMoved to library on {dt.date.today().isoformat()}."
            if rec.summary and not rec.layer1:
                try:
                    rec.layer1 = summarize.layer1(doc, st.settings, rec.summary)["slots"]
                except Exception:
                    pass
            p.write_source(rec)
            l2 = connect.layer2_offline(doc, [r for r in p.shelf("library") if r.id != rec.id])
            p.add_relations([{"from": rec.id, "to": it["src_id"], "rel": it["rel"], "status": "ai-candidate",
                              "rationale": it["rationale"], "created_at": now_iso()}
                             for slot in l2["slots"] for it in slot["items"]])
            p.changelog(f"{rec.id} moved from casual to library.")
            p.rebuild_indexes()
        st.jobs.pop("rec:" + rec_id, None)
        return {"ok": True, "message": f"{rec.id} moved to Library.", "record": card_from_record(st, rec)}

    @app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def api_fallback(path: str):
        _err(404, "no_route", f"No such API route: /api/{path}")

    dist = Path(WEB_DIST_DIR)
    if (dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
    else:
        @app.get("/", response_class=HTMLResponse)
        def no_ui():
            return ("<h1>prd-demo-v2 agent is running</h1><p>The web UI is not built yet. Run "
                    "<code>cd demo-v2/web &amp;&amp; npm ci &amp;&amp; npm run build</code>, then restart "
                    "<code>prd-demo-v2 serve</code>. The API is at <code>/api/health</code>.</p>")
    return app
