"""Extract figures / page renders from a local PDF.

Captions of the form ``Figure 1: ...`` / ``Fig. 2`` / ``Table 1`` are located
on the page and the region immediately above the caption is cropped and rendered
as PNG. Embedded raster images are also collected. Nothing is invented: if a
PDF has no extractable figure, the caller can fall back to a full-page render
or an honest placeholder.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

import pymupdf

from .config import cache_dir
from .ingest import IngestError

CAPTION_RE = re.compile(
    r"^(?:(Figure|Fig\.|Table|Tab\.)\s+(\d+[A-Za-z]?)(?:\s*[:.\u2013\u2014\-]\s*|\s+)(.*)|"
    r"(Figure|Fig\.|Table|Tab\.)\s+(\d+[A-Za-z]?)\s*)$",
    re.I | re.S,
)
LOCATOR_PAGE_RE = re.compile(r"p+\.?\s*(\d+)", re.I)
LOCATOR_RANGE_RE = re.compile(r"p+\.?\s*(\d+)\s*[\u2013\u2014\-]\s*(\d+)", re.I)
FIG_MENTION_RE = re.compile(r"\b(?:Figure|Fig\.|Table|Tab\.)\s+(\d+[A-Za-z]?)\b", re.I)


@dataclass
class Figure:
    id: str
    kind: str              # figure | table | image
    label: str             # e.g. "Figure 1"
    caption: str
    page: int
    png: bytes = field(repr=False, default=b"")
    width: int = 0
    height: int = 0
    thin: bool = False  # crop is caption-like; UI should prefer the page render

    def meta(self) -> dict:
        return {
            "id": self.id, "kind": self.kind, "label": self.label,
            "caption": self.caption, "page": self.page,
            "width": self.width, "height": self.height,
            "thin": self.thin,
            "prefer_page": self.thin,
            "url": f"/api/figures/{self.id}",
        }


def parse_locator_pages(locator: str | None) -> list[int]:
    if not locator:
        return []
    pages: set[int] = set()
    for a, b in LOCATOR_RANGE_RE.findall(locator):
        lo, hi = int(a), int(b)
        if lo > hi:
            lo, hi = hi, lo
        pages.update(range(lo, hi + 1))
    pages.update(int(n) for n in LOCATOR_PAGE_RE.findall(locator))
    return sorted(pages)


# At the default 2.0 zoom, caption-only strips for Paper A were 1046×64 and 1046×88.
MIN_CROP_HEIGHT_PX = 120
MIN_CROP_HEIGHT_OVER_WIDTH = 0.10


def is_implausible_crop(width: int, height: int, caption_height_px: int | None = None) -> bool:
    """True when a crop is essentially just the caption bar, not the figure."""
    if width <= 0 or height <= 0:
        return True
    if height < MIN_CROP_HEIGHT_PX:
        return True
    if (height / width) < MIN_CROP_HEIGHT_OVER_WIDTH:
        return True
    if caption_height_px and caption_height_px > 0 and height <= caption_height_px * 2.0:
        return True
    return False


def _figure_id(content_hash: str, page: int, label: str, kind: str) -> str:
    raw = f"{content_hash}|{page}|{label}|{kind}"
    return "fig-" + hashlib.sha256(raw.encode()).hexdigest()[:16]


def _parse_caption(text: str) -> tuple[str, str, str] | None:
    t = re.sub(r"\s+", " ", (text or "").strip())
    m = CAPTION_RE.match(t)
    if not m:
        return None
    kind_raw = (m.group(1) or m.group(4) or "").lower()
    num = m.group(2) or m.group(5) or ""
    rest = (m.group(3) or "").strip()
    kind = "table" if kind_raw.startswith("t") else "figure"
    word = "Table" if kind == "table" else "Figure"
    return kind, f"{word} {num}", rest


def _render_clip(page: pymupdf.Page, clip: pymupdf.Rect, zoom: float = 2.0) -> tuple[bytes, int, int]:
    clip = clip & page.rect
    if clip.width < 12 or clip.height < 12:
        return b"", 0, 0
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
    return pix.tobytes("png"), pix.width, pix.height


def render_page_png(data: bytes, page_no: int, zoom: float = 1.6) -> tuple[bytes, int, int]:
    """Render one 1-based page of a PDF to PNG. Raises IngestError on failure."""
    if not data or not data[:1024].lstrip().startswith(b"%PDF"):
        raise IngestError("not_pdf", "No PDF is available to render.")
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:
        raise IngestError("unreadable_pdf", f"The PDF could not be opened ({type(e).__name__}).")
    try:
        if page_no < 1 or page_no > pdf.page_count:
            raise IngestError("no_page", f"This PDF has no page {page_no}.")
        page = pdf[page_no - 1]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        return pix.tobytes("png"), pix.width, pix.height
    finally:
        pdf.close()


def extract_figures(data: bytes, content_hash: str) -> list[Figure]:
    """Return caption-cropped figures (and leftover embedded images) from a PDF."""
    if not data or not data[:1024].lstrip().startswith(b"%PDF"):
        return []
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        return []
    out: list[Figure] = []
    try:
        for pno, page in enumerate(pdf, start=1):
            blocks = [b for b in page.get_text("blocks") if b[6] == 0]
            captions: list[tuple[str, str, str, pymupdf.Rect]] = []
            for b in blocks:
                parsed = _parse_caption(b[4])
                if parsed:
                    captions.append((*parsed, pymupdf.Rect(b[:4])))
            used_imgs: set[int] = set()
            cap_rects = [c[3] for c in captions]
            for kind, label, rest, cap in captions:
                y0 = _figure_top(page, blocks, cap, cap_rects)
                clip = pymupdf.Rect(page.rect.x0 + 36, y0, page.rect.x1 - 36, cap.y1 + 2)
                png, w, h = _render_clip(page, clip)
                if not png:
                    continue
                caption_h_px = max(1, int(round((cap.y1 - cap.y0) * 2.0)))
                thin = is_implausible_crop(w, h, caption_h_px)
                fid = _figure_id(content_hash, pno, label, kind)
                out.append(Figure(fid, kind, label, rest or label, pno, png, w, h, thin=thin))
                # remember image xrefs that fall inside the crop so we don't double-count
                for info in page.get_images(full=True):
                    xref = info[0]
                    try:
                        rects = page.get_image_rects(xref)
                    except Exception:
                        rects = []
                    if any(r.intersects(clip) for r in rects):
                        used_imgs.add(xref)
            # Embedded rasters that were not part of a caption crop
            for info in page.get_images(full=True):
                xref = info[0]
                if xref in used_imgs:
                    continue
                try:
                    img = pdf.extract_image(xref)
                except Exception:
                    continue
                blob = img.get("image") or b""
                if len(blob) < 800:
                    continue
                ext = (img.get("ext") or "png").lower()
                png = _as_png(blob, ext)
                if not png:
                    continue
                label = f"Image on p. {pno}"
                fid = _figure_id(content_hash, pno, f"image-{xref}", "image")
                w, h = _png_size(png)
                out.append(Figure(fid, "image", label, label, pno, png, w, h))
    finally:
        pdf.close()
    return out


def _block_rect(b) -> pymupdf.Rect:
    return pymupdf.Rect(b[:4])


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _page_graphics(page: pymupdf.Page) -> list[pymupdf.Rect]:
    """Vector drawings and embedded image rects on the page."""
    rects: list[pymupdf.Rect] = []
    try:
        for d in page.get_drawings():
            r = d.get("rect")
            if r is None:
                continue
            r = pymupdf.Rect(r)
            if r.width >= 1 and r.height >= 1:
                rects.append(r)
    except Exception:
        pass
    try:
        for info in page.get_images(full=True):
            xref = info[0]
            try:
                for r in page.get_image_rects(xref):
                    if r.width >= 1 and r.height >= 1:
                        rects.append(pymupdf.Rect(r))
            except Exception:
                continue
    except Exception:
        pass
    return rects


def _near_graphic(rect: pymupdf.Rect, drawings: list[pymupdf.Rect], pad: float = 14) -> bool:
    hit = pymupdf.Rect(rect.x0 - pad, rect.y0 - pad, rect.x1 + pad, rect.y1 + pad)
    return any(hit.intersects(d) for d in drawings)


def _is_graphic_annotation(text: str, rect: pymupdf.Rect, drawings: list[pymupdf.Rect]) -> bool:
    """Tick labels, legends and in-figure words — not a reason to end the crop."""
    t = _plain(text)
    if not t:
        return True
    compact = t.replace(" ", "")
    if len(t) <= 28 and re.fullmatch(r"[\d.,/%+\-]+[A-Za-z]{0,3}", compact):
        return True
    # Short isolated headings ("Figures") are boundaries, not annotations.
    # Short words sitting on a drawing (tick labels, "pts", "Rewrite") are annotations.
    if len(t) <= 80 and _near_graphic(rect, drawings, pad=16):
        return True
    return False


def _is_boundary_block(text: str, rect: pymupdf.Rect, drawings: list[pymupdf.Rect]) -> bool:
    """A heading or body paragraph that should not be swallowed into the crop."""
    t = _plain(text)
    if not t or _is_graphic_annotation(text, rect, drawings):
        return False
    # Section headings ("Figures", "4 Limitations") sitting away from drawings.
    if len(t) <= 48 and re.match(r"^(\d+(?:\.\d+)*\.?\s+)?[A-Z]", t) and "." not in t[:-1]:
        if not _near_graphic(rect, drawings, pad=8):
            return True
    if len(t) >= 80 or (len(t) >= 40 and t.endswith(".")):
        return True
    return False


def _figure_top(page: pymupdf.Page, blocks: list, cap: pymupdf.Rect,
                captions: list[pymupdf.Rect] | None = None) -> float:
    """Top of the crop: above the graphics that belong to this caption.

    Nearby tick labels, legends and in-figure words must not pull the top
    down onto the caption band (that produced the 64–88 px Paper A strips).
    """
    drawings = _page_graphics(page)
    margin = page.rect.y0 + 28
    prev_caps = [r for r in (captions or []) if r.y1 <= cap.y0 - 2]
    upper = max((r.y1 for r in prev_caps), default=margin)

    for b in blocks:
        r = _block_rect(b)
        if r.y1 <= upper + 1 or r.y0 >= cap.y0 - 2:
            continue
        if _is_boundary_block(b[4], r, drawings):
            upper = max(upper, r.y1)

    graphic_top = None
    for d in drawings:
        if d.y1 > upper + 1 and d.y0 < cap.y0 - 2:
            graphic_top = d.y0 if graphic_top is None else min(graphic_top, d.y0)
    for b in blocks:
        r = _block_rect(b)
        if r.y1 <= upper + 1 or r.y0 >= cap.y0 - 1:
            continue
        if _is_graphic_annotation(b[4], r, drawings):
            graphic_top = r.y0 if graphic_top is None else min(graphic_top, r.y0)

    if graphic_top is not None:
        return max(upper + 3, graphic_top - 10)
    # No vector art: a generous band, but never cross the previous boundary.
    return max(upper + 3, cap.y0 - 360)


def _as_png(blob: bytes, ext: str) -> bytes:
    if ext in {"png"}:
        return blob
    try:
        pix = pymupdf.Pixmap(blob) if ext in {"jpg", "jpeg", "jpeg2000", "jpx"} else None
        if pix is None:
            return b""
        if pix.n > 4:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        return pix.tobytes("png")
    except Exception:
        return b""


def _png_size(png: bytes) -> tuple[int, int]:
    if len(png) >= 24 and png[:8] == b"\x89PNG\r\n\x1a\n":
        import struct
        w, h = struct.unpack(">II", png[16:24])
        return int(w), int(h)
    return 0, 0


def match_figures_for_point(text: str, locator: str | None, figures: list[Figure],
                            head: str | None = None) -> list[Figure]:
    """Pick figures that a summary point is talking about, or that share its page."""
    if not figures:
        return []
    mentioned = {n.upper() for n in FIG_MENTION_RE.findall(text or "")}
    picked: list[Figure] = []
    for fig in figures:
        num = re.search(r"(\d+[A-Za-z]?)$", fig.label)
        if num and num.group(1).upper() in mentioned:
            picked.append(fig)
    if picked:
        return _unique(picked)
    pages = set(parse_locator_pages(locator))
    page_hits = [f for f in figures if f.page in pages and f.kind in {"figure", "table"}]
    if page_hits:
        return _unique(page_hits)
    # Explanation / results points: if the text talks about a plotted result and there
    # is exactly one results-page figure set, attach figures on the locator pages only.
    # Do not guess figures on unrelated pages.
    return []


def _unique(figs: list[Figure]) -> list[Figure]:
    seen, out = set(), []
    for f in figs:
        if f.id not in seen:
            seen.add(f.id)
            out.append(f)
    return out


# ---- cache (deletable at any time) -------------------------------------------------------

def figures_cache_dir(content_hash: str):
    # v2: repaired crop geometry; do not reuse round-1 caption-strip caches.
    return cache_dir() / content_hash.replace("sha256:", "")[:32] / "figures-v2"


def cache_figures(content_hash: str, figs: list[Figure]) -> None:
    d = figures_cache_dir(content_hash)
    d.mkdir(parents=True, exist_ok=True)
    index = []
    for f in figs:
        (d / f"{f.id}.png").write_bytes(f.png)
        index.append({k: v for k, v in f.meta().items() if k != "url"} | {
            "width": f.width, "height": f.height, "thin": f.thin,
        })
    (d / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


def load_cached_figures(content_hash: str) -> list[Figure] | None:
    d = figures_cache_dir(content_hash)
    idx = d / "index.json"
    if not idx.is_file():
        return None
    try:
        items = json.loads(idx.read_text(encoding="utf-8"))
    except Exception:
        return None
    out: list[Figure] = []
    for it in items:
        png_path = d / f"{it['id']}.png"
        if not png_path.is_file():
            return None
        png = png_path.read_bytes()
        width, height = int(it.get("width") or 0), int(it.get("height") or 0)
        thin = bool(it["thin"]) if "thin" in it else is_implausible_crop(width, height)
        out.append(Figure(
            id=it["id"], kind=it.get("kind", "figure"), label=it.get("label", "Figure"),
            caption=it.get("caption", ""), page=int(it.get("page") or 0),
            png=png, width=width, height=height, thin=thin,
        ))
    return out


def figures_for_pdf(data: bytes, content_hash: str) -> list[Figure]:
    cached = load_cached_figures(content_hash)
    if cached is not None:
        return cached
    figs = extract_figures(data, content_hash)
    try:
        cache_figures(content_hash, figs)
    except Exception:
        pass
    return figs
