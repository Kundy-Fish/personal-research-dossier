"""Daily refresh: a short, quote-like hook from one *Library* item (never Casual).

Rotation: skip items featured in the last ``min(7, library_size - 1)`` sends, then pick
deterministically (seeded by the date) so Preview and Send now agree.
"""
from __future__ import annotations

import datetime as dt
import html

from .config import Settings
from .pack import Pack, SourceRecord
from .textutil import seeded_index, split_sentences


def _first_sentence(text: str, max_words: int = 34) -> str:
    sents = split_sentences(text or "")
    s = sents[0] if sents else (text or "")
    words = s.split()
    return s if len(words) <= max_words else " ".join(words[:max_words]).rstrip(",;:") + "\u2026"


def pick(pack: Pack, today: dt.date) -> SourceRecord | None:
    lib = [r for r in pack.shelf("library") if r.summary]
    if not lib:
        return None
    window = min(7, len(lib) - 1)
    recent = [d.get("src") for d in pack.digests()][-window:] if window > 0 else []
    eligible = [r for r in lib if r.id not in recent] or lib
    return eligible[seeded_index(today.isoformat(), len(eligible))]


def build(pack: Pack, s: Settings, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    rec = pick(pack, today)
    if rec is None:
        return {"empty": True, "message": "Library empty: add a paper with a right swipe (Add to library) "
                "before a daily refresh can be built. No generic quote is sent."}
    summ = rec.summary or {}
    hook = _first_sentence((summ.get("novelty") or summ.get("explanation") or {}).get("text", ""))
    bullets = []
    if summ.get("methodology"):
        bullets.append("Method: " + _first_sentence(summ["methodology"]["text"], 30))
    if summ.get("explanation"):
        bullets.append("Why it matters: " + _first_sentence(summ["explanation"]["text"], 30))
    rels = [r for r in pack.relations() if rec.id in (r.get("from"), r.get("to"))]
    for r in rels[:1]:
        other = r["to"] if r.get("from") == rec.id else r["from"]
        o = pack.records.get(other)
        if o and o.shelf == "library":
            bullets.append(f"In your pack: {r.get('rel')} \u2192 {o.id} \u201c{o.title}\u201d ({o.year}).")
    link = f"http://127.0.0.1:{s.port}/#/record/{rec.id}"
    short = rec.title if len(rec.title) <= 70 else rec.title[:70].rsplit(" ", 1)[0] + "\u2026"
    subject = f"Daily refresh \u00b7 {today.strftime('%a %d %b')} \u00b7 {short} ({rec.id})"
    byline = f"{rec.title} ({rec.year or 'n.d.'}) \u00b7 {rec.id}"
    text = "\n".join([
        f"\u201c{hook}\u201d", "", f"\u2014 {byline}", "", *[f"\u2022 {b}" for b in bullets], "",
        f"Open the card: {link}", "",
        "From your own library (shelf/library) in your local evidence pack.",
        "Only this short digest leaves the agent; the PDF and the pack never do.",
    ])
    e = html.escape
    html_body = f"""<!doctype html><html><body style="font-family:Georgia,serif;max-width:560px;margin:24px auto;color:#1d2230">
<p style="font:12px system-ui;color:#6b7280;letter-spacing:.06em;text-transform:uppercase">Daily refresh \u00b7 {e(today.isoformat())} \u00b7 from your library</p>
<blockquote style="font-size:21px;line-height:1.45;margin:0 0 12px;border-left:3px solid #3355cc;padding-left:14px">\u201c{e(hook)}\u201d</blockquote>
<p style="font:14px system-ui;color:#374151">\u2014 {e(byline)}</p>
<ul style="font:14px/1.5 system-ui;color:#374151">{''.join(f'<li>{e(b)}</li>' for b in bullets)}</ul>
<p style="font:14px system-ui"><a href="{e(link)}">Open the card in your dossier</a></p>
<p style="font:11px system-ui;color:#9ca3af">Built from shelf/library in your local evidence pack. Only this short digest leaves the agent; the PDF and the pack never do.</p>
</body></html>"""
    return {"empty": False, "date": today.isoformat(), "src_id": rec.id, "title": rec.title, "year": rec.year,
            "hook": hook, "bullets": bullets, "link": link, "subject": subject, "text": text,
            "html": html_body, "to": s.digest_to, "from": s.digest_from}
