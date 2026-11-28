"""PDF ingest: validate, hash, extract text, metadata and sections (digital PDFs only).

No OCR (stubbed by design): scanned / image-only PDFs fail with
``no_extractable_text`` and the UI offers a paste-title/abstract path.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pymupdf

from .config import cache_dir
from .textutil import normalize_ws, split_sentences


class IngestError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Sentence:
    text: str
    page: int
    section: str


@dataclass
class Document:
    content_hash: str
    filename: str
    title: str
    authors: list[str]
    year: int | None
    identifiers: dict
    n_pages: int
    sentences: list[Sentence] = field(default_factory=list)
    abstract: str = ""
    source: str = "pdf"  # pdf | manual
    references: str = ""  # raw reference-list text, used only to verify Layer 2 citations

    @property
    def body_text(self) -> str:
        return " ".join(s.text for s in self.sentences)

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, d: dict) -> "Document":
        d = dict(d)
        d["sentences"] = [Sentence(**s) for s in d.get("sentences", [])]
        return cls(**d)


SECTION_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+|[IVX]+\.\s+)?"
    r"(abstract|introduction|background|related work|prior work|methods?|methodology|approach|"
    r"experimental setup|experiments?|setup|evaluation|results?|analysis|discussion|"
    r"limitations?|conclusions?|future work|references|bibliography|acknowledge?ments?)"
    r"\b[\s.:\-\u2014]*(.*)$",
    re.I,
)
CANON = {
    "abstract": "abstract", "introduction": "introduction", "background": "related",
    "related work": "related", "prior work": "related", "method": "method", "methods": "method",
    "methodology": "method", "approach": "method", "experimental setup": "method",
    "setup": "method", "experiment": "results", "experiments": "results",
    "evaluation": "results", "result": "results", "results": "results", "analysis": "results",
    "discussion": "discussion", "limitation": "limitations", "limitations": "limitations",
    "conclusion": "conclusion", "conclusions": "conclusion", "future work": "limitations",
    "references": "references", "bibliography": "references",
    "acknowledgment": "references", "acknowledgments": "references",
    "acknowledgement": "references", "acknowledgements": "references",
}
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+[^\s\"<>.,;)])")
ARXIV_RE = re.compile(r"arXiv:\s*(\d{4}\.\d{4,5})(v\d+)?", re.I)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _title_and_authors(page: pymupdf.Page) -> tuple[str, list[str]]:
    d = page.get_text("dict")
    lines = []
    for b in d.get("blocks", []):
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if not txt or abs(ln.get("dir", (1, 0))[1]) > 0.1:  # skip rotated margin stamps (arXiv id)
                continue
            if re.match(r"^arXiv:\S+", txt) or len(txt) < 3:
                continue
            size = max(s["size"] for s in ln["spans"])
            lines.append((ln["bbox"][1], size, txt))
    if not lines:
        return "", []
    lines.sort(key=lambda x: x[0])
    top = [l for l in lines if l[0] < page.rect.height * 0.5] or lines
    max_size = max(l[1] for l in top)
    # Title = the first run of consecutive max-size lines (stop at the first gap, e.g. an affiliation).
    title_lines = []
    for l in top:
        if abs(l[1] - max_size) < 0.6:
            if title_lines and l[0] - title_lines[-1][0] > max_size * 2.2:
                break
            title_lines.append(l)
        elif title_lines:
            break
    title = normalize_ws(" ".join(t for _, _, t in title_lines))
    last_y = max(l[0] for l in title_lines)
    authors: list[str] = []
    for y, size, txt in lines:
        if y <= last_y or size >= max_size - 0.6:
            continue
        if SECTION_RE.match(txt) or len(txt) > 160:
            break
        if "@" in txt or re.search(r"universit|institute|department|lab\b|school|inc\.|arxiv", txt, re.I):
            continue
        cand = [a.strip(" *\u2020\u2021,0-9") for a in re.split(r",|\band\b|;", txt)]
        cand = [a for a in cand if re.match(r"^[A-Z][\w.\-']+(?:\s+[A-Z][\w.\-']+){1,3}$", a)]
        if cand:
            authors.extend(cand)
            break
    return title[:300], authors[:12]


def _looks_like_heading(line: str, m: re.Match) -> bool:
    """Reject body-text lines that merely start with a section word.

    In narrow two-column layouts a wrapped line often begins with e.g. "discussion, and ..." or
    "results of the ...". A real heading starts with a capitalised keyword (or is numbered), is not
    followed by a comma, and does not continue as a lower-case sentence.
    """
    kw = m.group(1)
    if not kw[:1].isupper():
        return False
    after = line[m.end(1):]
    if after.lstrip().startswith((",", ";")):
        return False
    rest = m.group(2).strip()
    numbered = bool(re.match(r"^(?:\d+(?:\.\d+)*\.?|[IVX]+\.)\s", line))
    if rest and kw.lower() != "abstract" and not numbered and rest[:1].islower() and len(line.split()) > 4:
        return False
    return True


def reading_order(blocks: list, width: float) -> list:
    """Order PyMuPDF text blocks for reading, including two-column layouts.

    Sorting blocks by (y, x) interleaves the left and right columns of a two-column paper, which
    glues half-sentences from different columns together. Here, full-width blocks (title, abstract
    spanning both columns, figures) act as separators; between two separators the left column is
    read top to bottom, then the right column. Single-column pages fall back to (y, x).
    """
    mid, tol = width / 2, width * 0.04

    def col(b) -> int:
        if b[2] <= mid + tol:
            return 0
        if b[0] >= mid - tol:
            return 1
        return -1  # spans the gutter

    cols = [col(b) for b in blocks]
    if not (0 in cols and 1 in cols) or sum(c == 1 for c in cols) < 2:
        return sorted(blocks, key=lambda b: (b[1], b[0]))
    out, band = [], []
    for b in sorted(blocks, key=lambda b: (b[1], b[0])):
        if col(b) == -1:
            out += sorted(band, key=lambda x: (col(x), x[1], x[0]))
            band = []
            out.append(b)
        else:
            band.append(b)
    return out + sorted(band, key=lambda x: (col(x), x[1], x[0]))


def extract_pdf(data: bytes, filename: str) -> Document:
    if not data:
        raise IngestError("empty_file", "The file is empty.")
    if not data[:1024].lstrip().startswith(b"%PDF"):
        raise IngestError("not_pdf", "This file is not a PDF. Drop a digital PDF of a paper.")
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:  # corrupt
        raise IngestError("unreadable_pdf", f"The PDF could not be opened ({type(e).__name__}).")
    if pdf.page_count == 0:
        raise IngestError("unreadable_pdf", "The PDF could not be read (no pages; the file may be corrupt).")
    if pdf.needs_pass:
        raise IngestError("encrypted_pdf", "The PDF is password-protected.")
    content_hash = sha256_bytes(data)
    meta = pdf.metadata or {}
    try:
        title, authors = _title_and_authors(pdf[0]) if pdf.page_count else ("", [])
    except Exception:
        title, authors = "", []
    if (not title or len(title) < 8) and meta.get("title"):
        title = meta["title"].strip()
    if not authors and meta.get("author"):
        authors = [a.strip() for a in re.split(r",|;| and ", meta["author"]) if a.strip()]

    sentences: list[Sentence] = []
    section = "front"
    first_page_text = ""
    all_text = []
    refs: list[str] = []
    for pno, page in enumerate(pdf, start=1):
        # Skip running headers/footers (top 4% / bottom 5% of the page): page numbers, licence lines.
        h = page.rect.height
        blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[1] < h * 0.95 and b[3] > h * 0.04]
        raw = "\n".join(b[4] for b in reading_order(blocks, page.rect.width))
        all_text.append(raw)
        if pno == 1:
            first_page_text = raw
        buf: list[str] = []

        def flush():
            if buf:
                para = normalize_ws("\n".join(buf))
                for s in split_sentences(para):
                    s = re.sub(r"^\d{1,2}\s+(?=[A-Z])", "", s)  # leading footnote marker
                    if len(s.split()) >= 4:
                        sentences.append(Sentence(s, pno, section))
                buf.clear()

        for line in raw.splitlines():
            st = line.strip()
            if not st:
                continue
            m = SECTION_RE.match(st)
            if m and not _looks_like_heading(st, m):
                m = None
            if m and (len(st) < 60 or (m.group(1).lower() == "abstract")):
                head = m.group(1).lower()
                rest = m.group(2).strip()
                # avoid treating a body sentence starting with "Results show..." as a heading
                if rest and head != "abstract" and len(st.split()) > 6:
                    buf.append(line)
                    continue
                flush()
                section = CANON.get(head, section)
                if rest and head == "abstract":
                    buf.append(rest)
                continue
            if section == "references":
                refs.append(st)
                continue
            buf.append(line)
        flush()
    pdf.close()

    sentences = [s for s in sentences if s.section != "references"]
    total_chars = sum(len(s.text) for s in sentences)
    if total_chars < 300:
        raise IngestError(
            "no_extractable_text",
            "No extractable text: this looks like a scanned or image-only PDF (OCR is not part of "
            "this demo). Paste a title and abstract instead, or cancel.",
        )
    # Drop the title/author lines from the body so they don't pollute summaries.
    sentences = [s for s in sentences if not (s.section == "front" and title and s.text in title)]
    # Identifiers: first page only, so ids inside the reference list are not mistaken for this paper's.
    doi = DOI_RE.search(first_page_text)
    arx = ARXIV_RE.search(first_page_text)
    year = None
    ym = YEAR_RE.findall(first_page_text)
    if ym:
        year = max(int(y) for y in ym if int(y) <= dt.date.today().year) if any(
            int(y) <= dt.date.today().year for y in ym) else None
    if year is None and (meta.get("creationDate") or "").startswith("D:"):
        year = int(meta["creationDate"][2:6])
    abstract = " ".join(s.text for s in sentences if s.section == "abstract")
    if not abstract:
        abstract = " ".join(s.text for s in sentences[:5])
    return Document(
        content_hash=content_hash,
        filename=filename,
        title=title or Path(filename).stem,
        authors=authors,
        year=year,
        identifiers={"doi": doi.group(1) if doi else None, "arxiv": arx.group(1) if arx else None},
        n_pages=len(all_text),
        sentences=sentences,
        abstract=abstract[:2000],
        references=normalize_ws(" ".join(refs))[:60000],
    )


def manual_document(title: str, abstract: str, filename: str = "pasted") -> Document:
    """Used when a PDF has no extractable text: the user pastes title + abstract."""
    title = title.strip()
    abstract = normalize_ws(abstract)
    if not title or len(abstract.split()) < 15:
        raise IngestError("manual_too_short", "Paste a title and an abstract of at least ~15 words.")
    h = sha256_bytes(("manual\n" + title + "\n" + abstract).encode())
    sents = [Sentence(s, 0, "abstract") for s in split_sentences(abstract)]
    return Document(h, filename, title, [], None, {"doi": None, "arxiv": None}, 0, sents, abstract, "manual")


# ---- cache (deletable at any time) -------------------------------------------------------

def _cache_file(content_hash: str, name: str) -> Path:
    return cache_dir() / content_hash.replace("sha256:", "")[:32] / name


def cache_put(content_hash: str, name: str, obj) -> None:
    p = _cache_file(content_hash, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def cache_get(content_hash: str, name: str):
    p = _cache_file(content_hash, name)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None
