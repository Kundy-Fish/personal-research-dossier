"""Local HTTP API (FastAPI) + static UI on http://127.0.0.1:8787.

The agent is the only writer of pack files. The browser stores nothing durable.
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
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, connect, digest, jobstore, llm, mailer, summarize
from .config import WEB_DIST_DIR, Settings, cache_dir, config_path, load_settings, save_settings
from .ingest import Document, IngestError, cache_get, cache_put, extract_pdf, manual_document
from .pack import Pack, PackError, SourceRecord, init_pack, is_pack, now_iso

MAX_UPLOAD = 60 * 1024 * 1024
STAGES = [("extract", "Extracting text"), ("hash", "Hashing"),
          ("summarize", "Writing the three-point summary"), ("match", "Matching your library for Layer 2")]
LAYERS = [
    {"n": 1, "key": "paper", "title": "This paper", "premium": False,
     "slots": [t for _, t in summarize.L1_SLOTS]},
    {"n": 2, "key": "library", "title": "In my library", "premium": True,
     "slots": [t for _, t in connect.L2_SLOTS]},
    {"n": 3, "key": "viewpoints", "title": "New viewpoints", "premium": True,
     "slots": [t for _, t in connect.L3_SLOTS]},
]
LOCKED_MSG = "Premium \u2014 locked. Turn on demo_unlock_premium in Settings to try it (no payment in this demo)."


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


class State:
    def __init__(self, settings: Settings | None = None, persist: bool = True):
        self.settings = settings or load_settings()
        self.persist = persist
        self.pack: Pack | None = None
        self.pack_error: str | None = None
        self.jobs: dict[str, Job] = {}
        self.lock = threading.RLock()
        self.scheduler = None
        if self.settings.pack_path:
            try:
                self.pack = Pack(Path(self.settings.pack_path))
            except Exception as e:
                self.pack_error = f"Could not open the pack at {self.settings.pack_path}: {e}"
        self.restore_jobs()

    # -- durable unfiled cards (cache dir, outside the pack; see jobstore.py)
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
        except Exception:  # a full/readonly cache must never break ingest or filing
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


# ---- helpers --------------------------------------------------------------------------------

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
    # Seed / text-only record: build a small document from the record's own Markdown.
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


def card_from_job(st: State, j: Job) -> dict:
    d = j.doc
    return {
        "id": j.id, "kind": "job", "status": j.status, "read_only": bool(j.decided),
        "title": d.title if d else j.filename, "authors": d.authors if d else [],
        "year": d.year if d else None, "identifiers": d.identifiers if d else {},
        "filename": j.filename, "n_pages": d.n_pages if d else 0, "content_hash": d.content_hash if d else None,
        "summary": j.summary, "provenance": j.provenance,
        "summary_error": j.error if (j.error and j.error.get("code") == "model_unavailable") else None,
        "shelf": (j.decided or {}).get("shelf"), "src_id": (j.decided or {}).get("src_id"),
        "layers": LAYERS, "premium_unlocked": st.settings.demo_unlock_premium,
    }


def card_from_record(st: State, r: SourceRecord) -> dict:
    return {
        "id": r.id, "kind": "record", "status": "filed", "read_only": True, "title": r.title,
        "authors": r.authors, "year": r.year, "identifiers": r.identifiers, "filename": r.file,
        "content_hash": r.content_hash, "summary": r.summary, "provenance": r.generation,
        "summary_error": None, "shelf": r.shelf, "src_id": r.id, "path": r.path, "annotation": r.annotation,
        "tags": r.tags, "layers": LAYERS, "premium_unlocked": st.settings.demo_unlock_premium,
    }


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
        j.timings["extract_s"] = round(time.time() - t0, 2)
        j.stage = 2
        res = summarize.summarize(j.doc, st.settings)
        j.summary, j.provenance = res["summary"], res["provenance"]
        cache_put(j.doc.content_hash, "summary.json", res)
        j.timings["summary_s"] = round(time.time() - t0, 2)
        j.stage = 3
        if st.settings.demo_unlock_premium and st.pack:
            try:  # Layer 2 failure must never block Layer 1 or the swipe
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
    except Exception as e:  # never crash the agent
        traceback.print_exc()
        j.status, j.error = "error", {"code": "internal", "message": f"Unexpected error: {type(e).__name__}: {e}"}
    if j.status in ("ready", "error") and j.doc is not None:
        st.persist_job(j)  # survive an agent restart before the swipe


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
        ann = (f"Added to library on {today} (right swipe) from {j.filename}."
               if shelf == "library" else
               f"Kept as casual reading on {today} (left swipe) from {j.filename}. Not used for Layer 2 "
               "connections or the daily refresh until moved to the library.")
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
        pack.changelog(f"{src} filed to {shelf} ({'right' if shelf == 'library' else 'left'} swipe): {rec.title}")
        pack.rebuild_indexes()
    j.decided = {"src_id": src, "shelf": shelf, "path": str(path), "evidence_id": ev_id}
    st.forget_job(j.id)  # now a pack record; the unfiled copy in the cache is no longer needed
    for k in [k for k in st.jobs if k.startswith("rec:")]:  # record layer caches are now stale
        st.jobs.pop(k, None)
    return {"ok": True, "src_id": src, "shelf": shelf, "path": str(path), "file": file_rel,
            "evidence_id": ev_id, "relations": len(rels),
            "message": f"{src} saved to {'Library' if shelf == 'library' else 'Casual reading'} \u2192 {path}"}


# ---- app --------------------------------------------------------------------------------------

def create_app(settings: Settings | None = None, persist: bool = True, scheduler: bool = True) -> FastAPI:
    st = State(settings, persist)
    hooks: dict = {}

    @asynccontextmanager
    async def lifespan(_app):
        hooks["restart_scheduler"]()
        yield
        if st.scheduler:
            st.scheduler.shutdown(wait=False)

    app = FastAPI(title="prd-demo", version=__version__, lifespan=lifespan)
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

    # -- health / settings
    @app.get("/api/health")
    def health():
        return {"ok": True, "version": __version__, "model": llm.ollama_health(st.settings),
                "pack": pack_info(), "premium_unlocked": st.settings.demo_unlock_premium,
                "schedule": {"enabled": st.settings.schedule_enabled, "digest_time": st.settings.digest_time,
                             "next_run": hooks["next_refresh"]() if "next_refresh" in hooks else None,
                             "note": "Fires at digest_time local time only while the agent is running."},
                "egress": "Default: localhost only (Ollama if used, Mailpit if running). No uploads.",
                "config_path": str(config_path()), "cache_dir": str(cache_dir())}

    @app.get("/api/settings")
    def get_settings():
        return st.settings.model_dump()

    @app.put("/api/settings")
    def put_settings(body: dict):
        body = {k: v for k, v in body.items() if k not in ("pack_path", "port")}
        if body.get("remote_endpoint"):
            _err(400, "remote_stub", "Remote model endpoints are not available in this round-1 demo (stub).")
        try:
            st.settings = Settings(**{**st.settings.model_dump(), **body})
        except Exception as e:
            _err(400, "bad_settings", str(e))
        st.save()
        restart_scheduler()
        return st.settings.model_dump()

    # -- pack
    def pack_info():
        p = st.pack
        if p and not is_pack(p.root):  # folder deleted/moved outside the app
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
        st.restore_jobs()  # unfiled cards saved earlier for this pack come back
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

    # -- ingest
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
        """Unfiled cards (including ones restored after an agent restart), oldest first."""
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

    # -- cards / layers / decision
    def resolve(card_id: str):
        if card_id.startswith("job-"):
            j = get_job(card_id)
            if not j.doc:
                _err(409, "not_ready", "The paper is still being read.")
            return j.doc, j.layers, None, j.summary
        p = st.require_pack()
        rec = p.records.get(card_id)
        if not rec:
            _err(404, "no_record", f"No record {card_id} in the pack (it may have been deleted on disk).")
        cache = st.jobs.setdefault("rec:" + card_id, Job(id="rec:" + card_id, filename="", data=None)).layers
        return doc_for_record(rec, p), cache, rec, rec.summary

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
        doc, cache, rec, summary = resolve(card_id)
        try:
            before = set(cache)
            out = _layer(st, doc, n, cache, rec, summary)
            if card_id.startswith("job-") and set(cache) != before:
                st.persist_job(get_job(card_id))  # keep computed layers with the unfiled card
            return out
        except llm.ModelUnavailable as e:
            return {"error": {"code": "model_unavailable", "message": f"Local model unavailable: {e}"}}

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
        st.persist_job(j)  # unfiled again: keep it across restarts
        return {"ok": True, "message": f"Undone: {src} removed from the pack.", "card_id": j.id}

    # -- shelves / records
    @app.get("/api/shelves/{name}")
    def shelf(name: str):
        if name not in ("library", "casual"):
            _err(404, "no_shelf", "Shelves are library and casual.")
        p = st.require_pack()
        return {"shelf": name, "items": [{"id": r.id, "title": r.title, "year": r.year,
                                          "has_summary": bool(r.summary), "path": r.path}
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

    # -- digest
    @app.get("/api/digest/preview")
    def digest_preview():
        if not st.settings.demo_unlock_premium:
            return {"locked": True, "message": LOCKED_MSG}
        d = digest.build(st.require_pack(), st.settings)
        return {k: v for k, v in d.items()}

    @app.post("/api/digest/send")
    def digest_send():
        if not st.settings.demo_unlock_premium:
            return {"locked": True, "ok": False, "message": LOCKED_MSG}
        p = st.require_pack()
        d = digest.build(p, st.settings)
        if d.get("empty"):
            return {"ok": False, "written": False, "empty": True, "message": d["message"]}
        try:
            return mailer.send(p, st.settings, d)
        except OSError as e:
            return {"ok": False, "written": False, "message": f"Could not write the digest into the pack: {e}"}

    # -- scheduler ("runs while the agent is open")
    def scheduled_send():
        try:
            if st.pack and st.settings.demo_unlock_premium:
                d = digest.build(st.pack, st.settings)
                if not d.get("empty"):
                    mailer.send(st.pack, st.settings, d)
        except Exception:
            traceback.print_exc()

    def restart_scheduler():
        if not scheduler:
            return
        try:
            from apscheduler.schedulers.background import BackgroundScheduler
        except ImportError:
            return
        if st.scheduler:
            st.scheduler.shutdown(wait=False)
            st.scheduler = None
        if st.settings.schedule_enabled:
            h, m = st.settings.digest_time.split(":")
            sch = BackgroundScheduler(daemon=True)
            sch.add_job(scheduled_send, "cron", hour=int(h), minute=int(m), id="daily-refresh")
            sch.start()
            st.scheduler = sch
            nxt = next_refresh()
            print(f"prd-demo: next daily refresh at {nxt} (local time; fires only while "
                  "`prd-demo serve` is running — not an OS login item).", flush=True)
        else:
            print("prd-demo: daily refresh schedule is off (Settings → schedule_enabled).", flush=True)

    def next_refresh() -> str | None:
        try:
            job = st.scheduler.get_job("daily-refresh") if st.scheduler else None
            t = getattr(job, "next_run_time", None) if job else None
            return t.isoformat(timespec="minutes") if t else None
        except Exception:
            return None

    hooks["next_refresh"] = next_refresh

    hooks["restart_scheduler"] = restart_scheduler

    # -- static UI
    dist = Path(WEB_DIST_DIR)
    if (dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
    else:
        @app.get("/", response_class=HTMLResponse)
        def no_ui():
            return ("<h1>prd-demo agent is running</h1><p>The web UI is not built yet. Run "
                    "<code>cd demo/web &amp;&amp; npm ci &amp;&amp; npm run build</code>, then restart "
                    "<code>prd-demo serve</code>. The API is at <code>/api/health</code>.</p>")
    return app
