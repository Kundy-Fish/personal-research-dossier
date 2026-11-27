"""Digest delivery: always write a real .eml + sibling .html into the pack, then
optionally hand the same message to a credential-less localhost SMTP catcher
(Mailpit at 127.0.0.1:1025 by default). No production SMTP, no passwords.
"""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from .config import LOOPBACK_HOSTS, Settings
from .pack import Pack, now_iso


def build_message(d: dict) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = d["subject"]
    msg["From"] = d["from"]
    msg["To"] = d["to"]
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="prd-demo.localhost")
    msg["X-PRD-Source"] = d["src_id"]
    msg.set_content(d["text"])
    msg.add_alternative(d["html"], subtype="html")
    return msg


def send(pack: Pack, s: Settings, d: dict) -> dict:
    if d.get("empty"):
        return {"ok": False, "written": False, "message": d["message"]}
    msg = build_message(d)
    out_dir = pack.root / "exports" / "digests"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{d['date']}-{d['src_id']}"
    eml = out_dir / f"{stem}.eml"
    htm = out_dir / f"{stem}.html"
    eml.write_bytes(bytes(msg))
    htm.write_text(d["html"], encoding="utf-8")
    smtp = {"attempted": False, "delivered": False, "host": s.smtp_host, "port": s.smtp_port, "error": None}
    if s.smtp_enabled:
        smtp["attempted"] = True
        if s.smtp_host not in LOOPBACK_HOSTS:  # defence in depth; Settings validates too
            smtp["error"] = "Refusing non-localhost SMTP host."
        else:
            try:
                with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=4) as c:
                    c.send_message(msg)
                smtp["delivered"] = True
            except Exception as e:
                smtp["error"] = f"{type(e).__name__}: {e}"
    pack.log_digest({"date": d["date"], "src": d["src_id"], "sent_at": now_iso(),
                     "eml": eml.relative_to(pack.root).as_posix(), "smtp_delivered": smtp["delivered"]})
    pack.changelog(f"Daily refresh written for {d['src_id']} ({eml.name}); "
                   f"local catcher: {'delivered' if smtp['delivered'] else 'not delivered'}.")
    if smtp["delivered"]:
        message = (f"Written {eml.name} (+ .html) and delivered to the local catcher at "
                   f"{s.smtp_host}:{s.smtp_port}.")
    elif smtp["attempted"]:
        message = (f"Written {eml.name} (+ .html). NOT delivered by SMTP: local catcher at "
                   f"{s.smtp_host}:{s.smtp_port} failed ({smtp['error']}). Open the .eml file instead, "
                   "or start Mailpit and send again.")
    else:
        message = f"Written {eml.name} (+ .html). SMTP hand-off is off in Settings."
    return {"ok": True, "written": True, "eml_path": str(eml), "html_path": str(htm), "smtp": smtp,
            "message": message, "src_id": d["src_id"], "subject": d["subject"]}
