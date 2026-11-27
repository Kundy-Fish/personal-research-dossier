"""End-to-end API flow through FastAPI's TestClient (no browser, no network)."""
import time
from email import policy
from email.parser import BytesParser

import pytest
from fastapi.testclient import TestClient

from prd_demo.api import create_app
from prd_demo.config import Settings


def client(**kw) -> TestClient:
    s = Settings(**{"model_provider": "offline", "smtp_port": 1, **kw})
    return TestClient(create_app(s, persist=False, scheduler=False))


def ingest(c, pdfs, name):
    with open(pdfs / name, "rb") as f:
        r = c.post("/api/ingest", files={"file": (name, f, "application/pdf")})
    assert r.status_code == 200, r.text
    jid = r.json()["job_id"]
    for _ in range(400):
        v = c.get(f"/api/jobs/{jid}").json()
        if v["status"] not in ("queued", "running"):
            return jid, v
        time.sleep(0.02)
    raise AssertionError("ingest timed out")


@pytest.fixture
def c(seed_pack):
    cl = client()
    assert cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"}).json()["open"]
    return cl


def test_full_loop_persists_on_disk(c, pdfs, seed_pack):
    jid, v = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["status"] == "ready" and all(s["state"] == "done" for s in v["stages"])
    card = v["card"]
    assert set(card["summary"]) == {"methodology", "explanation", "novelty"}
    assert card["src_id"] is None  # no id is burned before the swipe
    assert not list((seed_pack / "sources").glob("SRC-0005*"))
    for n in (1, 2, 3):
        layer = c.get(f"/api/cards/{jid}/layers/{n}").json()
        assert len(layer["slots"]) == 3
    r = c.post(f"/api/cards/{jid}/decision", json={"shelf": "library"}).json()
    assert r["src_id"] == "SRC-0005" and r["shelf"] == "library"
    md = (seed_pack / "sources" / "SRC-0005.md").read_text()
    assert "shelf/library" in md and "## Methodology" in md and "## Overall novelty" in md
    assert (seed_pack / "sources/files/SRC-0005/paper-a-paraphrase-contamination.pdf").exists()
    rels = (seed_pack / "indexes/relations.jsonl").read_text()
    assert '"from": "SRC-0005"' in rels and "ai-candidate" in rels

    jid_e, _ = ingest(c, pdfs, "paper-e-soil-moisture-tomato.pdf")
    assert c.post(f"/api/cards/{jid_e}/decision", json={"shelf": "casual"}).json()["src_id"] == "SRC-0006"
    assert "shelf/casual" in (seed_pack / "sources" / "SRC-0006.md").read_text()

    # "Relaunch": a brand-new app (no browser state at all) restores both shelves from disk.
    c2 = client()
    c2.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    lib = [i["id"] for i in c2.get("/api/shelves/library").json()["items"]]
    cas = [i["id"] for i in c2.get("/api/shelves/casual").json()["items"]]
    assert "SRC-0005" in lib and cas == ["SRC-0006"]
    assert c2.get("/api/records/SRC-0005").json()["summary"]["methodology"]["text"]


def test_undo_reverts_the_shelf_write(c, pdfs, seed_pack):
    jid, _ = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    c.post(f"/api/cards/{jid}/decision", json={"shelf": "library"})
    assert c.post(f"/api/cards/{jid}/undo").json()["ok"]
    assert not (seed_pack / "sources" / "SRC-0005.md").exists()
    assert not (seed_pack / "sources/files/SRC-0005").exists()
    assert '"from": "SRC-0005"' not in (seed_pack / "indexes/relations.jsonl").read_text()
    # the card can be filed again; the undone id is not reused
    assert c.post(f"/api/cards/{jid}/decision", json={"shelf": "casual"}).json()["src_id"] == "SRC-0006"


def test_duplicate_and_bad_files(c, pdfs):
    jid, _ = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    c.post(f"/api/cards/{jid}/decision", json={"shelf": "library"})
    _, v = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["status"] == "duplicate" and v["duplicate_of"] == "SRC-0005"
    for name, code in [("negative-scanned-no-text.pdf", "no_extractable_text"),
                       ("negative-corrupt.pdf", "unreadable_pdf"), ("negative-not-a-pdf.txt", "not_pdf")]:
        _, v = ingest(c, pdfs, name)
        assert v["status"] == "error" and v["error"]["code"] == code
    assert len(c.get("/api/shelves/library").json()["items"]) == 5  # library intact


def test_manual_paste_path_for_scanned_pdf(c, pdfs):
    jid, v = ingest(c, pdfs, "negative-scanned-no-text.pdf")
    assert v["error"]["code"] == "no_extractable_text"
    c.post(f"/api/jobs/{jid}/manual", json={"title": "A pasted paper", "abstract": (
        "We propose a new benchmark audit. We evaluate nine models on a held-out set and find that "
        "accuracy drops on paraphrased items, which suggests contamination. This is the first such audit.")})
    for _ in range(200):
        v = c.get(f"/api/jobs/{jid}").json()
        if v["status"] == "ready":
            break
        time.sleep(0.02)
    assert v["status"] == "ready" and v["card"]["summary"]


def test_digest_written_but_not_claimed_delivered_when_catcher_down(c, pdfs, seed_pack):
    p = c.get("/api/digest/preview").json()
    assert not p["empty"] and p["src_id"].startswith("SRC-") and p["hook"]
    r = c.post("/api/digest/send").json()
    assert r["written"] and r["smtp"]["attempted"] and not r["smtp"]["delivered"]
    assert "NOT delivered" in r["message"]
    eml = seed_pack / "exports" / "digests" / f"{p['date']}-{p['src_id']}.eml"
    msg = BytesParser(policy=policy.default).parse(eml.open("rb"))
    assert msg["Subject"].startswith("Daily refresh")
    assert p["hook"][:40] in msg.get_body(("plain",)).get_content()
    assert (eml.with_suffix(".html")).exists()
    # rotation: the next send features a different library item
    assert c.post("/api/digest/send").json()["src_id"] != p["src_id"]


def test_digest_delivered_to_local_catcher(seed_pack):
    from aiosmtpd.controller import Controller

    got = []

    class H:
        async def handle_DATA(self, server, session, envelope):
            got.append(envelope.content)
            return "250 OK"

    import socket
    with socket.socket() as sk:
        sk.bind(("127.0.0.1", 0))
        port = sk.getsockname()[1]
    ctl = Controller(H(), hostname="127.0.0.1", port=port)
    ctl.start()
    try:
        cl = client(smtp_port=port)
        cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
        r = cl.post("/api/digest/send").json()
        assert r["smtp"]["delivered"] and got and b"Daily refresh" in got[0]
    finally:
        ctl.stop()


def test_empty_library_digest_is_not_generic(tmp_path):
    cl = client()
    cl.post("/api/pack/open", json={"path": str(tmp_path / "empty"), "mode": "create"})
    assert cl.get("/api/digest/preview").json()["empty"]
    r = cl.post("/api/digest/send").json()
    assert r["ok"] is False and "Library empty" in r["message"]


def test_premium_flag_off_keeps_core_flow(seed_pack, pdfs):
    cl = client(demo_unlock_premium=False)
    cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    jid, v = ingest(cl, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["card"]["summary"] and not v["card"]["premium_unlocked"]
    assert len(cl.get(f"/api/cards/{jid}/layers/1").json()["slots"]) == 3
    assert cl.get(f"/api/cards/{jid}/layers/2").json()["locked"]
    assert cl.get(f"/api/cards/{jid}/layers/3").json()["locked"]
    assert cl.post("/api/digest/send").json()["locked"]
    assert cl.post(f"/api/cards/{jid}/decision", json={"shelf": "library"}).json()["ok"]


def test_model_outage_is_a_diagnostic_and_paper_can_be_filed_without_ai_text(seed_pack, pdfs):
    cl = client(model_provider="ollama", ollama_url="http://127.0.0.1:9", model_timeout_s=1)
    cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    jid, v = ingest(cl, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["status"] == "error" and v["error"]["code"] == "model_unavailable"
    assert v["card"] and v["card"]["summary"] is None and v["card"]["summary_error"]
    r = cl.post(f"/api/cards/{jid}/decision", json={"shelf": "casual"}).json()
    assert r["ok"]
    md = (seed_pack / "sources" / f"{r['src_id']}.md").read_text()
    assert "Filed without AI text" in md
    assert len(cl.get("/api/shelves/library").json()["items"]) == 4  # existing data intact


def test_model_path_validates_json_and_strips_unknown_ids(seed_pack, pdfs, fake_ollama):
    srv, handler = fake_ollama
    text = ("The paper rewrites each multiple-choice item into five validated paraphrases and measures "
            "the accuracy gap between canonical and reworded forms across nine open-weight models.")
    handler.responses = {
        "summary": {"methodology": {"text": text, "locator": "pp. 2-3"},
                    "explanation": {"text": text, "locator": None},
                    "novelty": {"text": text, "locator": None}},
        "layer1": {"methods_setup": [{"text": "Five paraphrases per item are generated.", "locator": "p. 2"}],
                   "argument": [{"text": "Stable accuracy implies knowledge.", "locator": None}],
                   "novelty_limits": [{"text": "Completely invented claim about quantum gravity.", "locator": None}]},
        "layer2": {"continues": {"id": "SRC-0003", "rationale": "Extends the exchangeability test."},
                   "complements": [{"id": "SRC-9999", "rationale": "Invented id"}],
                   "tension": {"id": "SRC-0004", "rationale": "Verbatim probes miss paraphrases."}},
        "layer3": {"gap": {"text": "Whether the gap transfers to open-ended generation tasks remains untested."},
                   "follow_up": {"text": "Re-run the audit on a benchmark released after every model's cut-off."},
                   "adjacent": {"text": "Membership inference work offers complementary tools for auditing.",
                                "citations": ["Shokri et al., 2017, Membership Inference Attacks"]}},
    }
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    cl = client(model_provider="ollama", ollama_url=url, model_name="fake:1b")
    cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    jid, v = ingest(cl, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["status"] == "ready" and v["card"]["provenance"]["generator"] == "ollama:fake:1b"
    l1 = cl.get(f"/api/cards/{jid}/layers/1").json()["slots"]
    assert l1[2]["items"][0]["grounded"] is False  # not supported by the paper text -> marked
    l2 = cl.get(f"/api/cards/{jid}/layers/2").json()
    ids = [i["src_id"] for s in l2["slots"] for i in s["items"]]
    assert "SRC-9999" not in ids and "SRC-0003" in ids and "SRC-0004" in ids
    l3 = cl.get(f"/api/cards/{jid}/layers/3").json()
    assert l3["slots"][2]["citation_label"] == "not in this pack, unverified"


def test_settings_reject_non_localhost_mail_and_model():
    cl = client()
    assert cl.put("/api/settings", json={"smtp_host": "smtp.gmail.com"}).status_code == 400
    assert cl.put("/api/settings", json={"ollama_url": "https://api.example.com"}).status_code == 400
    assert cl.put("/api/settings", json={"remote_endpoint": "https://x"}).status_code == 400
    assert cl.put("/api/settings", json={"digest_time": "07:30"}).json()["digest_time"] == "07:30"


def test_deleting_the_pack_folder_makes_the_library_disappear(seed_pack):
    import shutil
    cl = client()
    cl.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    assert cl.get("/api/pack").json()["counts"]["library"] == 4
    shutil.rmtree(seed_pack)
    info = cl.get("/api/pack").json()
    assert info["open"] is False and "gone" in info["error"]
