"""Evidence-pack I/O: the v0.1 subset of docs/dossier-outline.md.

The pack folder (chosen by the user) is the system of record. The agent is the
only writer. Everything under ``indexes/`` can be rebuilt from Markdown + the
manifest. IDs come from ``dossier.yaml`` counters; models never invent ids, and
deleting (or undoing) a record does not free its id.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
import shutil
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

from .config import SEED_PACK_DIR

SCHEMA = "0.1.0"
SHELVES = ("library", "casual")
PREFIX = {"source": "SRC", "evidence": "EV"}
SUMMARY_LABELS = {"methodology": "Methodology", "explanation": "Explanation", "novelty": "Overall novelty"}
LABEL_TO_HEAD = {v.lower(): k for k, v in SUMMARY_LABELS.items()}
L1_TITLES = {"methods_setup": "Methods and setup", "argument": "How the argument works",
             "novelty_limits": "Novelty, assumptions, and limits"}
L1_KEYS = {v.lower(): k for k, v in L1_TITLES.items()}


class PackError(Exception):
    pass


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def new_pack_id() -> str:
    return "prd_" + secrets.token_hex(13).upper()


def _atomic_write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    fm = yaml.safe_load(m.group(1)) or {}
    return (fm if isinstance(fm, dict) else {}), m.group(2)


@dataclass
class SourceRecord:
    id: str
    title: str
    year: int | None = None
    authors: list[str] = field(default_factory=list)
    container: str | None = None
    identifiers: dict = field(default_factory=dict)
    url: str | None = None
    content_hash: str | None = None
    file: str | None = None
    tags: list[str] = field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None
    generation: dict | None = None
    summary: dict | None = None       # head -> {text, locator}
    layer1: list[dict] | None = None  # [{key,title,items:[{text,locator,grounded}]}]
    annotation: str = ""
    path: str = ""                    # pack-relative path of the .md

    @property
    def shelf(self) -> str | None:
        for t in self.tags:
            if t.startswith("shelf/"):
                return t.split("/", 1)[1]
        return None

    def to_api(self) -> dict:
        d = asdict(self)
        d["shelf"] = self.shelf
        d["has_summary"] = bool(self.summary)
        return d


# ---- Markdown render / parse ---------------------------------------------------------------

def render_source(rec: SourceRecord) -> str:
    fm = {
        "id": rec.id, "title": rec.title, "schema_version": SCHEMA, "source_type": "paper",
        "year": rec.year, "authors": rec.authors, "container": rec.container,
        "identifiers": rec.identifiers or {"doi": None, "arxiv": None}, "url": rec.url,
        "created_at": rec.created_at, "updated_at": rec.updated_at,
        "content_hash": rec.content_hash, "file": rec.file, "tags": rec.tags,
    }
    if rec.generation:
        fm["generation"] = rec.generation
    out = ["---", yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).rstrip(), "---", ""]
    out += ["# Annotation", "", rec.annotation.strip() or "_No annotation._", ""]
    out += ["# Three-point summary", ""]
    if rec.summary:
        for head, label in SUMMARY_LABELS.items():
            pt = rec.summary.get(head) or {}
            out += [f"## {label}", "", (pt.get("text") or "").strip(), ""]
            if pt.get("locator"):
                out += [f"_Locator: {pt['locator']}_", ""]
    else:
        out += ["_No AI summary yet (filed without AI text). Edit this file or re-run later._", ""]
    if rec.layer1:
        out += ["# Layer 1 notes", ""]
        for slot in rec.layer1:
            out += [f"## {slot.get('title') or L1_TITLES.get(slot.get('key'), slot.get('key'))}", ""]
            for it in slot.get("items", []):
                line = f"- {it.get('text', '').strip()}"
                if it.get("locator"):
                    line += f" _({it['locator']})_"
                if not it.get("grounded", True):
                    line += " **ungrounded**"
                out.append(line)
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def _sections(body: str, level: str) -> list[tuple[str, str]]:
    pat = re.compile(rf"^{re.escape(level)} (.+?)\s*$", re.M)
    ms = list(pat.finditer(body))
    out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(body)
        out.append((m.group(1).strip(), body[m.end():end].strip()))
    return out


def parse_source(text: str, rel_path: str) -> SourceRecord:
    fm, body = split_front_matter(text)
    if not fm.get("id") or not fm.get("title"):
        raise PackError(f"{rel_path}: front matter needs id and title")
    rec = SourceRecord(
        id=str(fm["id"]), title=str(fm["title"]), year=fm.get("year"),
        authors=list(fm.get("authors") or []), container=fm.get("container"),
        identifiers=dict(fm.get("identifiers") or {}), url=fm.get("url"),
        content_hash=fm.get("content_hash"), file=fm.get("file"),
        tags=[str(t) for t in (fm.get("tags") or [])], created_at=str(fm.get("created_at") or "") or None,
        updated_at=str(fm.get("updated_at") or "") or None, generation=fm.get("generation"), path=rel_path,
    )
    for title, content in _sections(body, "#"):
        t = title.lower()
        if t == "annotation":
            rec.annotation = "" if content == "_No annotation._" else content
        elif t == "three-point summary":
            summ = {}
            for sub, sc in _sections("\n" + content, "##"):
                head = LABEL_TO_HEAD.get(sub.lower())
                if not head:
                    continue
                loc = None
                m = re.search(r"^_Locator: (.+)_\s*$", sc, re.M)
                if m:
                    loc = m.group(1).strip()
                    sc = sc[: m.start()].strip()
                summ[head] = {"text": sc.strip(), "locator": loc}
            rec.summary = summ or None
        elif t == "layer 1 notes":
            slots = []
            for sub, sc in _sections("\n" + content, "##"):
                items = []
                for line in sc.splitlines():
                    if not line.startswith("- "):
                        continue
                    line = line[2:].strip()
                    grounded = not line.endswith("**ungrounded**")
                    line = line.replace("**ungrounded**", "").strip()
                    loc = None
                    m = re.search(r"_\(([^)]+)\)_$", line)
                    if m:
                        loc = m.group(1)
                        line = line[: m.start()].strip()
                    items.append({"text": line, "locator": loc, "grounded": grounded})
                slots.append({"key": L1_KEYS.get(sub.lower(), sub.lower()), "title": sub, "items": items})
            rec.layer1 = slots or None
    return rec


# ---- Pack -----------------------------------------------------------------------------------

def is_pack(root: Path) -> bool:
    return (root / "dossier.yaml").is_file()


SKELETON_DIRS = ["dossiers", "sources/files", "evidence", "tags", "logs", "indexes", "exports/digests"]


def init_pack(root: Path, seed: bool = False, title: str = "My research dossier") -> Path:
    root = root.expanduser().resolve()
    if is_pack(root):
        raise PackError(f"A pack already exists at {root}. Open it instead.")
    if root.exists() and any(root.iterdir()):
        raise PackError(f"{root} is not empty. Choose an empty or new folder.")
    root.mkdir(parents=True, exist_ok=True)
    if seed:
        shutil.copytree(SEED_PACK_DIR, root, dirs_exist_ok=True)
        man = yaml.safe_load((root / "dossier.yaml").read_text(encoding="utf-8"))
        man["derived_from"] = man.get("pack_id")
        man["pack_id"] = new_pack_id()
        man["created_at"] = man["updated_at"] = now_iso()
    else:
        man = {
            "schema_version": SCHEMA, "pack_id": new_pack_id(), "title": title,
            "description": "Personal evidence pack created by prd-demo.",
            "created_at": now_iso(), "updated_at": now_iso(), "created_by": os.environ.get("USER", "me"),
            "default_locale": "en", "license": "UNLICENSED", "id_prefix": "",
            "id_counters": {"dossier": 0, "claim": 0, "evidence": 0, "source": 0, "question": 0, "decision": 0},
            "dossiers": [],
        }
        (root / "README.md").write_text(
            f"# {title}\n\nThis folder is a Personal Research Dossier evidence pack (schema {SCHEMA}).\n"
            "Everything is plain Markdown/YAML. The web page is only an entry point.\n", encoding="utf-8")
        _atomic_write(root / "tags" / "vocabulary.yaml", (SEED_PACK_DIR / "tags" / "vocabulary.yaml").read_text())
        (root / "logs").mkdir(parents=True, exist_ok=True)
        (root / "logs" / "changelog.md").write_text("# Changelog\n\n", encoding="utf-8")
    for d in SKELETON_DIRS:
        (root / d).mkdir(parents=True, exist_ok=True)
    _atomic_write(root / "dossier.yaml", yaml.safe_dump(man, sort_keys=False, allow_unicode=True))
    p = Pack(root)
    p.changelog(f"Pack created{' from the demo seed' if seed else ''}.")
    p.rebuild_indexes()
    return root


class Pack:
    def __init__(self, root: Path):
        self.root = Path(root).expanduser().resolve()
        if not is_pack(self.root):
            raise PackError(f"No dossier.yaml at {self.root}")
        self.lock = threading.RLock()
        self.records: dict[str, SourceRecord] = {}
        self.warnings: list[str] = []
        self.reload()

    # -- manifest
    @property
    def manifest_path(self) -> Path:
        return self.root / "dossier.yaml"

    def manifest(self) -> dict:
        return yaml.safe_load(self.manifest_path.read_text(encoding="utf-8")) or {}

    def _save_manifest(self, man: dict) -> None:
        man["updated_at"] = now_iso()
        _atomic_write(self.manifest_path, yaml.safe_dump(man, sort_keys=False, allow_unicode=True))

    def allocate(self, kind: str) -> str:
        with self.lock:
            man = self.manifest()
            counters = man.setdefault("id_counters", {})
            n = int(counters.get(kind, 0)) + 1
            # never collide with an existing file even if counters were hand-edited
            while (kind == "source" and (self.root / "sources" / f"SRC-{n:04d}.md").exists()) or (
                    kind == "evidence" and (self.root / "evidence" / f"EV-{n:04d}.md").exists()):
                n += 1
            counters[kind] = n
            self._save_manifest(man)
            return f"{man.get('id_prefix') or ''}{PREFIX[kind]}-{n:04d}"

    # -- records
    def reload(self) -> None:
        with self.lock:
            recs, warns = {}, []
            for p in sorted((self.root / "sources").glob("*.md")):
                rel = p.relative_to(self.root).as_posix()
                try:
                    r = parse_source(p.read_text(encoding="utf-8"), rel)
                    recs[r.id] = r
                except Exception as e:  # keep going; a broken hand edit must not hide the rest
                    warns.append(f"{rel}: {e}")
            self.records, self.warnings = recs, warns

    def shelf(self, name: str) -> list[SourceRecord]:
        rs = [r for r in self.records.values() if r.shelf == name]
        return sorted(rs, key=lambda r: r.id)

    def find_by_hash(self, content_hash: str) -> SourceRecord | None:
        for r in self.records.values():
            if r.content_hash and r.content_hash == content_hash:
                return r
        return None

    def write_source(self, rec: SourceRecord) -> Path:
        with self.lock:
            rec.path = f"sources/{rec.id}.md"
            rec.updated_at = now_iso()
            rec.created_at = rec.created_at or rec.updated_at
            p = self.root / rec.path
            _atomic_write(p, render_source(rec))
            self.records[rec.id] = rec
            return p

    def remove_source(self, src_id: str) -> None:
        with self.lock:
            rec = self.records.pop(src_id, None)
            (self.root / "sources" / f"{src_id}.md").unlink(missing_ok=True)
            shutil.rmtree(self.root / "sources" / "files" / src_id, ignore_errors=True)
            for ev in (self.root / "evidence").glob("EV-*.md"):
                fm, _ = split_front_matter(ev.read_text(encoding="utf-8"))
                if any((s or {}).get("id") == src_id for s in fm.get("sources") or []):
                    ev.unlink()
            self.remove_relations(src_id)
            return rec

    def copy_file(self, src_id: str, data: bytes, filename: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name) or "paper.pdf"
        if not safe.lower().endswith(".pdf"):
            safe += ".pdf"
        d = self.root / "sources" / "files" / src_id
        d.mkdir(parents=True, exist_ok=True)
        (d / safe).write_bytes(data)
        return f"sources/files/{src_id}/{safe}"

    def write_evidence(self, src_id: str, text: str, locator: str | None, title: str) -> str:
        ev_id = self.allocate("evidence")
        fm = {"id": ev_id, "title": title, "schema_version": SCHEMA, "created_at": now_iso(),
              "updated_at": now_iso(), "type": "excerpt", "strength": "medium", "confidence": "medium",
              "tags": ["type/evidence", "source-type/paper"],
              "sources": [{"id": src_id, "locator": locator}]}
        body = ("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).rstrip() + "\n---\n\n"
                + text.strip() + "\n\n_Grounded excerpt kept at filing time (paraphrased by the agent)._\n")
        _atomic_write(self.root / "evidence" / f"{ev_id}.md", body)
        return ev_id

    # -- relations (derived, rebuildable)
    @property
    def relations_path(self) -> Path:
        return self.root / "indexes" / "relations.jsonl"

    def relations(self) -> list[dict]:
        p = self.relations_path
        if not p.exists():
            return []
        out = []
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return out

    def add_relations(self, rels: list[dict]) -> None:
        if not rels:
            return
        with self.lock:
            self.relations_path.parent.mkdir(parents=True, exist_ok=True)
            with self.relations_path.open("a", encoding="utf-8") as f:
                for r in rels:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def remove_relations(self, src_id: str) -> None:
        with self.lock:
            keep = [r for r in self.relations() if r.get("from") != src_id]
            _atomic_write(self.relations_path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep))

    # -- digests log
    @property
    def digests_path(self) -> Path:
        return self.root / "indexes" / "digests.jsonl"

    def digests(self) -> list[dict]:
        p = self.digests_path
        if not p.exists():
            return []
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    def log_digest(self, entry: dict) -> None:
        """Kept for pack-format compatibility. V2 does not write daily-refresh email."""
        with self.lock:
            self.digests_path.parent.mkdir(parents=True, exist_ok=True)
            with self.digests_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # -- changelog + indexes
    def changelog(self, msg: str) -> None:
        with self.lock:
            p = self.root / "logs" / "changelog.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_text("# Changelog\n\n", encoding="utf-8")
            with p.open("a", encoding="utf-8") as f:
                f.write(f"- {now_iso()} — {msg}\n")

    def rebuild_indexes(self) -> None:
        with self.lock:
            self.reload()
            lines = []
            for r in sorted(self.records.values(), key=lambda r: r.id):
                lines.append(json.dumps({"id": r.id, "title": r.title, "year": r.year, "shelf": r.shelf,
                                         "tags": r.tags, "path": r.path, "has_summary": bool(r.summary)},
                                        ensure_ascii=False))
            _atomic_write(self.root / "indexes" / "sources.jsonl", "\n".join(lines) + ("\n" if lines else ""))
