import time

from fastapi.testclient import TestClient

from prd_demo_v2.api import create_app
from prd_demo_v2.config import Settings


def _wait(client, job_id, timeout=20):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200
        body = r.json()
        if body["status"] in ("ready", "error", "duplicate"):
            return body
        time.sleep(0.05)
    raise AssertionError(f"job {job_id} did not finish: {body}")


def test_health_and_no_digest_routes(tmp_path):
    app = create_app(Settings(model_provider="offline", pack_path=None), persist=False)
    c = TestClient(app)
    h = c.get("/api/health").json()
    assert h["ok"] is True
    assert h["push"]["enabled"] is False
    assert "mobile" in h["push"]["note"].lower()
    assert c.get("/api/digest/preview").status_code == 404
    assert c.post("/api/digest/send").status_code == 404


def test_seed_open_graph_identity_card(seed_pack):
    app = create_app(Settings(model_provider="offline", pack_path=str(seed_pack)), persist=False)
    c = TestClient(app)
    pack = c.get("/api/pack").json()
    assert pack["open"] is True
    assert pack["counts"]["library"] == 4
    ident = c.get("/api/identity").json()
    assert "expert in" in ident["text"]
    g = c.get("/api/graph").json()
    assert len(g["nodes"]) == 4
    assert g["edges"]
    card = c.get("/api/cards/SRC-0001").json()
    assert card["summary"]["methodology"]["text"]
    assert card["quotes"]
    assert card["push_note"]
    assert card["provenance_graph"]["nodes"]
    assert any(n["kind"] == "point" for n in card["provenance_graph"]["nodes"])
    # Seed records have no PDF: honest placeholder, no invented figures
    assert card["has_pdf"] is False
    assert card["figures"] == []


def test_ingest_file_summary_figures_file_and_identity(seed_pack, pdfs, tmp_path, monkeypatch):
    # Use a copy of the seed so filing mutates only the test pack
    app = create_app(Settings(model_provider="offline", pack_path=str(seed_pack)), persist=False)
    c = TestClient(app)
    before = c.get("/api/identity").json()["text"]
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    r = c.post("/api/ingest", files={"file": ("paper-a.pdf", data, "application/pdf")})
    assert r.status_code == 200, r.text
    job = _wait(c, r.json()["job_id"])
    assert job["status"] == "ready", job
    card = job["card"]
    assert card["summary"]["methodology"]["text"]
    assert card["provenance"]["generator"] == "offline-extractive"
    assert card["quotes"]
    # Figures extracted and wired into traces / provenance
    assert any(f["label"].startswith("Figure") for f in card["figures"])
    g = card["provenance_graph"]
    assert any(n["kind"] == "figure" for n in g["nodes"]) or any(
        pt.get("figures") for pt in card["summary"].values()
    )
    # Page render works
    page = c.get(f"/api/cards/{card['id']}/pages/1")
    assert page.status_code == 200
    assert page.content[:8] == b"\x89PNG\r\n\x1a\n"
    # File to library (equivalent of a right swipe)
    dec = c.post(f"/api/cards/{card['id']}/decision", json={"shelf": "library"})
    assert dec.status_code == 200, dec.text
    src = dec.json()["src_id"]
    lib = c.get("/api/shelves/library").json()["items"]
    assert any(i["id"] == src for i in lib)
    # Graph and identity refresh from the pack on disk
    g2 = c.get("/api/graph").json()
    assert any(n["id"] == src for n in g2["nodes"])
    ident = c.get("/api/identity").json()
    assert ident["library"] == 5
    # Undo restores the unfiled card and removes the record
    und = c.post(f"/api/cards/{card['id']}/undo")
    assert und.status_code == 200
    assert c.get(f"/api/records/{src}").status_code == 404
    assert c.get("/api/identity").json()["library"] == 4


def test_open_seed_via_api(tmp_path):
    app = create_app(Settings(model_provider="offline"), persist=True)
    c = TestClient(app)
    dest = tmp_path / "from-api"
    r = c.post("/api/pack/open", json={"path": str(dest), "mode": "seed"})
    assert r.status_code == 200, r.text
    assert r.json()["open"] is True
    assert r.json()["counts"]["library"] == 4


def test_seed_card_provenance_is_record_not_summary_sentences(seed_pack):
    """Live card path used to synthesise a Document from the filed summary."""
    from prd_demo_v2.api import create_app
    from prd_demo_v2.config import Settings
    from fastapi.testclient import TestClient

    app = create_app(Settings(model_provider="offline", pack_path=str(seed_pack)), persist=False)
    c = TestClient(app)
    card = c.get("/api/cards/SRC-0001").json()
    assert card["has_pdf"] is False
    kinds = {n["kind"] for n in card["provenance_graph"]["nodes"]}
    assert "record" in kinds
    assert "sentence" not in kinds
    assert "page" not in kinds
    # Every point still has an outgoing evidence edge (to the pack record).
    point_ids = [n["id"] for n in card["provenance_graph"]["nodes"] if n["kind"] == "point"]
    edges = card["provenance_graph"]["edges"]
    for pid in point_ids:
        assert any(e["from"] == pid and e["rel"] == "stored_as" for e in edges)


def test_promote_retags_offtopic_paper_and_moves_identity(seed_pack, pdfs):
    from prd_demo_v2.api import create_app
    from prd_demo_v2.config import Settings
    from fastapi.testclient import TestClient

    app = create_app(Settings(model_provider="offline", pack_path=str(seed_pack)), persist=True)
    c = TestClient(app)
    before = c.get("/api/identity").json()["text"]
    data = (pdfs / "paper-e-soil-moisture-tomato.pdf").read_bytes()
    r = c.post("/api/ingest", files={"file": ("paper-e.pdf", data, "application/pdf")})
    assert r.status_code == 200, r.text
    job = _wait(c, r.json()["job_id"])
    assert job["status"] == "ready", job
    dec = c.post(f"/api/cards/{job['card']['id']}/decision", json={"shelf": "casual"})
    assert dec.status_code == 200, dec.text
    src = dec.json()["src_id"]
    rec = c.get(f"/api/records/{src}").json()
    assert rec["shelf"] == "casual"
    assert not any(t.startswith("topic/") for t in rec.get("tags") or [])
    # Identity is unchanged while the paper stays casual.
    assert c.get("/api/identity").json()["library"] == 4
    assert c.get("/api/identity").json()["text"] == before

    promo = c.post(f"/api/records/{src}/promote")
    assert promo.status_code == 200, promo.text
    rec2 = c.get(f"/api/records/{src}").json()
    tags = rec2.get("tags") or []
    assert "shelf/library" in tags
    assert "topic/soil-moisture" in tags or "topic/horticulture" in tags, tags
    ident = c.get("/api/identity").json()
    assert ident["library"] == 5
    # A new direction must move the spoken line (also exploring …).
    assert ident["text"] != before
    assert "soil moisture" in ident["text"].lower() or "horticulture" in ident["text"].lower()
