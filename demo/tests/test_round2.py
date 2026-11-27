"""Round-2 regression tests: one block per review item (see ROUND2-REPORT.md)."""
import json
import time

import pytest
from fastapi.testclient import TestClient

from prd_demo import connect, jobstore
from prd_demo.api import create_app
from prd_demo.config import Settings
from prd_demo.fixtures import TWO_COL, two_column_pdf_bytes
from prd_demo.ingest import Document, Sentence, extract_pdf
from prd_demo.pack import Pack, SourceRecord
from prd_demo.summarize import offline_layer1, offline_summary, smooth_join, smooth_sentence, summarize

OFF = Settings(model_provider="offline")


def client() -> TestClient:
    return TestClient(create_app(Settings(model_provider="offline", smtp_port=1), persist=False, scheduler=False))


def opened(seed_pack) -> TestClient:
    c = client()
    assert c.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"}).json()["open"]
    return c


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


# ---- 1. POST /api/ingest with an empty / invalid body is a 400, not a 500 -------------------

@pytest.mark.parametrize("body,ctype,code", [
    ("", "application/json", "empty_body"),
    ("   ", "application/json", "empty_body"),
    ("{not json", "application/json", "bad_json"),
    ("[1, 2]", "application/json", "no_path"),
    ("{}", "application/json", "no_path"),
    ('{"path": ""}', "application/json", "no_path"),
    ("", "text/plain", "empty_body"),
    ("\xff\xfe", "application/json", "bad_json"),
])
def test_ingest_bad_bodies_are_400(seed_pack, body, ctype, code):
    c = opened(seed_pack)
    r = c.post("/api/ingest", content=body.encode("latin-1"), headers={"Content-Type": ctype})
    assert r.status_code == 400, r.text
    d = r.json()["detail"]
    assert d["code"] == code and "path" in d["message"]
    assert c.get("/api/shelves/library").json()["items"]  # library untouched


def test_ingest_relative_or_missing_path_is_400(seed_pack, tmp_path):
    c = opened(seed_pack)
    assert c.post("/api/ingest", json={"path": "relative/paper.pdf"}).json()["detail"]["code"] == "bad_path"
    assert c.post("/api/ingest", json={"path": str(tmp_path / "nope.pdf")}).status_code == 400


def test_ingest_malformed_multipart_is_400(seed_pack):
    c = opened(seed_pack)
    r = c.post("/api/ingest", content=b"--x\r\nbroken", headers={"Content-Type": "multipart/form-data"})
    assert r.status_code == 400, r.text


def test_ingest_by_json_path_still_works(seed_pack, pdfs):
    c = opened(seed_pack)
    r = c.post("/api/ingest", json={"path": str(pdfs / "paper-a-paraphrase-contamination.pdf")})
    assert r.status_code == 200 and r.json()["job_id"].startswith("job-")


# ---- 2. Unfiled cards persist across an agent restart --------------------------------------

def test_unfiled_card_survives_restart_and_can_be_filed(seed_pack, pdfs):
    c1 = opened(seed_pack)
    jid, v = ingest(c1, pdfs, "paper-a-paraphrase-contamination.pdf")
    assert v["status"] == "ready"
    card1 = c1.get(f"/api/cards/{jid}").json()
    l2_before = c1.get(f"/api/cards/{jid}/layers/2").json()
    assert not list((seed_pack / "sources").glob("SRC-0005*"))  # still no id burned
    # It lives in the machine-local cache, not in the pack.
    pack = Pack(seed_pack)
    saved = jobstore.jobs_dir(pack) / f"{jid}.json"
    assert saved.is_file() and (jobstore.jobs_dir(pack) / f"{jid}.bin").is_file()
    assert not any(seed_pack.rglob(f"{jid}*"))
    meta = json.loads(saved.read_text())
    assert "2" in meta["layers"]  # computed Layer 2 is kept with the card
    c1.close()
    del c1

    # "Restart": a brand-new app process state on the same pack and cache.
    c2 = client()
    assert c2.get("/api/pack").json()["open"] is False  # persist=False: nothing remembered
    c2.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    listed = c2.get("/api/jobs").json()["items"]
    assert [i["id"] for i in listed] == [jid]
    assert listed[0]["title"].startswith("Paraphrase-Robust")
    card2 = c2.get(f"/api/cards/{jid}").json()
    assert card2["summary"] == card1["summary"] and card2["provenance"] == card1["provenance"]
    assert c2.get(f"/api/jobs/{jid}").json()["status"] == "ready"
    assert c2.get(f"/api/cards/{jid}/layers/2").json() == l2_before
    assert len(c2.get(f"/api/cards/{jid}/layers/1").json()["slots"]) == 3

    r = c2.post(f"/api/cards/{jid}/decision", json={"shelf": "library"}).json()
    assert r["src_id"] == "SRC-0005"
    assert (seed_pack / "sources/files/SRC-0005/paper-a-paraphrase-contamination.pdf").exists()
    assert not saved.exists()  # filed: the cached unfiled copy is gone

    c3 = opened(seed_pack)
    assert c3.get("/api/jobs").json()["items"] == []


def test_restarted_app_with_remembered_pack_restores_jobs(seed_pack, pdfs):
    s = Settings(model_provider="offline", smtp_port=1, pack_path=str(seed_pack))
    c1 = TestClient(create_app(s, persist=False, scheduler=False))
    jid, _ = ingest(c1, pdfs, "paper-e-soil-moisture-tomato.pdf")
    c2 = TestClient(create_app(Settings(**s.model_dump()), persist=False, scheduler=False))
    assert [i["id"] for i in c2.get("/api/jobs").json()["items"]] == [jid]
    assert c2.post(f"/api/cards/{jid}/decision", json={"shelf": "casual"}).json()["shelf"] == "casual"


def test_cancel_and_undo_update_the_saved_card(seed_pack, pdfs):
    c = opened(seed_pack)
    jid, _ = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    saved = jobstore.jobs_dir(Pack(seed_pack)) / f"{jid}.json"
    c.post(f"/api/cards/{jid}/decision", json={"shelf": "library"})
    assert not saved.exists()
    c.post(f"/api/cards/{jid}/undo")
    assert saved.exists()  # unfiled again -> durable again
    c.delete(f"/api/jobs/{jid}")
    assert not saved.exists()
    assert opened(seed_pack).get("/api/jobs").json()["items"] == []


def test_saved_job_is_dropped_if_the_pdf_was_filed_meanwhile(seed_pack, pdfs):
    c = opened(seed_pack)
    j1, _ = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")
    j2, _ = ingest(c, pdfs, "paper-a-paraphrase-contamination.pdf")  # same PDF, two unfiled cards
    c.post(f"/api/cards/{j1}/decision", json={"shelf": "library"})
    assert [i["id"] for i in opened(seed_pack).get("/api/jobs").json()["items"]] == []
    assert not (jobstore.jobs_dir(Pack(seed_pack)) / f"{j2}.json").exists()


def test_broken_or_expired_saved_jobs_are_ignored(seed_pack, pdfs):
    c = opened(seed_pack)
    jid, _ = ingest(c, pdfs, "paper-e-soil-moisture-tomato.pdf")
    d = jobstore.jobs_dir(Pack(seed_pack))
    (d / "job-broken.json").write_text("{not json")
    meta = json.loads((d / f"{jid}.json").read_text())
    meta["created"] = time.time() - (jobstore.TTL_DAYS + 1) * 86400
    (d / f"{jid}.json").write_text(json.dumps(meta))
    assert opened(seed_pack).get("/api/jobs").json()["items"] == []
    assert not (d / "job-broken.json").exists()


def test_unfiled_jobs_are_scoped_to_their_pack(seed_pack, pdfs, tmp_path):
    c = opened(seed_pack)
    ingest(c, pdfs, "paper-e-soil-moisture-tomato.pdf")
    c.post("/api/pack/open", json={"path": str(tmp_path / "other"), "mode": "seed"})
    assert c.get("/api/jobs").json()["items"] == []
    c.post("/api/pack/open", json={"path": str(seed_pack), "mode": "open"})
    assert len(c.get("/api/jobs").json()["items"]) == 1


# ---- 3. Smoother offline summary wording ----------------------------------------------------

def test_no_dangling_list_markers_in_offline_summary(pdfs):
    d = extract_pdf((pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes(), "a.pdf")
    s = summarize(d, OFF)["summary"]
    import re
    for head, pt in s.items():
        for sent in re.split(r"(?<=[.!?])\s+", pt["text"]):
            assert not re.match(r"^(First|Second|Third|Finally|Moreover|Furthermore)\b,", sent), (head, sent)
        assert not pt["text"].startswith("Their ")
    assert "release a paraphrase generation" in s["novelty"]["text"]  # content kept, seam removed
    for slot in offline_layer1(d):
        for it in slot["items"]:
            assert not re.match(r"^(First|Second|Third),", it["text"])


def test_smooth_helpers():
    assert smooth_sentence("First, we release a pipeline for items.") == "The authors release a pipeline for items."
    assert smooth_sentence("Our contribution is the first audit of its kind.").startswith("The authors\u2019 contribution")
    assert smooth_sentence("Second, ok.") == "Second, ok."  # too short to strip safely
    assert smooth_sentence("(ii) we define the paraphrase gap per item.") == "The authors define the paraphrase gap per item."
    assert smooth_join(["We measure X in 40 plots.", "We introduce a rule for growers."]) == \
        "The authors measure X in 40 plots. They introduce a rule for growers."


def test_offline_provenance_note_reads_cleanly(pdfs):
    d = extract_pdf((pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes(), "a.pdf")
    note = summarize(d, OFF)["provenance"]["note"]
    assert note.startswith("Offline summary:") and "No model was called." in note
    auto = summarize(d, Settings(model_provider="auto", ollama_url="http://127.0.0.1:9"))["provenance"]["note"]
    assert auto.startswith("Ollama isn\u2019t running") and "No model was called." in auto


# ---- 4. Two-column layout regression (summarizer hardening) ---------------------------------

def test_two_column_pdf_reads_columns_in_order():
    d = extract_pdf(two_column_pdf_bytes(), "two-col.pdf")
    assert d.title == TWO_COL["title"]
    assert d.authors == ["Ada Nwosu", "Felix Marchetti"]  # missed authors fail here
    assert d.year == 2024
    texts = [s.text for s in d.sentences]
    # The sentence that wraps from the bottom of the left column to the top of the right one.
    assert any(t.startswith("For every cited passage") and t.endswith("had been cited instead.") for t in texts)
    assert "Disagreements are resolved by discussion, and agreement before discussion is reported as Cohen's kappa." in texts
    # A body line starting with "discussion," must not be mistaken for a Discussion heading.
    assert "discussion" not in {s.section for s in d.sentences}
    assert {"abstract", "introduction", "method", "results", "limitations"} <= {s.section for s in d.sentences}


def test_two_column_summary_has_no_layout_fragments():
    d = extract_pdf(two_column_pdf_bytes(), "two-col.pdf")
    s = offline_summary(d)
    source = " ".join(s_.text for s_ in d.sentences)
    import re
    for head, pt in s.items():
        assert pt["text"] and pt["locator"], head
        for sent in re.split(r"(?<=[.!?])\s+", pt["text"]):
            assert sent[:1].isupper() and sent[-1] in ".!?\u2026", (head, sent)
            core = re.sub(r"^(The authors\u2019?|They)\s+", "", sent)[:40]
            assert core.lower().split()[0] in source.lower(), (head, sent)
    assert "stale" in s["explanation"]["text"].lower()
    # Abstract restates a result: the pair must not both appear in one point.
    assert s["explanation"]["text"].count("account for 18 percent") == 1


# ---- 5. Layer 2 citation disambiguation (same first author + year) --------------------------

def _rec(i, title, year=2021, author="Dan Hendrycks"):
    return SourceRecord(id=f"SRC-{i:04d}", title=title, year=year, authors=[author, "Collin Burns"],
                        tags=["shelf/library"], annotation=title)


MMLU = _rec(1, "Measuring Massive Multitask Language Understanding")
MATH = _rec(2, "Measuring Mathematical Problem Solving With the MATH Dataset")


def _doc(sentences, refs=""):
    return Document("sha256:" + "0" * 64, "x.pdf", "Contamination audits for benchmarks", ["A B"], 2025,
                    {}, 3, [Sentence(t, 2, "related") for t in sentences], "", "pdf", refs)


def test_colliding_citation_resolved_by_reference_list():
    refs = ("Hendrycks, D., Burns, C., et al. Measuring massive multitask language understanding. ICLR 2021. "
            "Liang, P. et al. Holistic evaluation of language models. 2022.")
    d = _doc(["The MMLU benchmark of Hendrycks et al. (2021) is a frequent target."], refs)
    assert connect.find_citation(d, MMLU, [MATH])
    assert connect.find_citation(d, MATH, [MMLU]) is None
    ms = {m["rec"].id: m for m in connect.match_library(d, [MMLU, MATH])}
    assert ms["SRC-0001"]["citation"] and ms["SRC-0002"]["citation"] is None


def test_colliding_citation_without_reference_list_needs_a_title_cue():
    bare = _doc(["Prior audits rely on Hendrycks et al. (2021) for their test items."])
    assert connect.find_citation(bare, MMLU, [MATH]) is None  # ambiguous: claim neither
    assert connect.find_citation(bare, MATH, [MMLU]) is None
    cue = _doc(["Prior audits use the multitask benchmark of Hendrycks et al. (2021)."])
    assert connect.find_citation(cue, MMLU, [MATH])
    assert connect.find_citation(cue, MATH, [MMLU]) is None
    math = _doc(["Hendrycks et al. (2021) released competition mathematics problems."])
    assert connect.find_citation(math, MATH, [MMLU]) and connect.find_citation(math, MMLU, [MATH]) is None


def test_no_collision_keeps_round1_behaviour():
    bare = _doc(["Prior audits rely on Hendrycks et al. (2021) for their test items."])
    assert connect.find_citation(bare, MMLU, [])  # single record: surname + year is enough
    other = _rec(3, "Measuring Something Else Entirely", year=2020)
    ms = {m["rec"].id: m for m in connect.match_library(bare, [MMLU, other])}
    assert ms["SRC-0001"]["citation"]


# ---- 6. Scheduler is visible ---------------------------------------------------------------

def test_health_reports_next_daily_refresh(seed_pack):
    s = Settings(model_provider="offline", smtp_port=1, digest_time="07:45")
    with TestClient(create_app(s, persist=False, scheduler=True)) as c:
        sch = c.get("/api/health").json()["schedule"]
        assert sch["enabled"] and sch["digest_time"] == "07:45"
        assert sch["next_run"] and "T07:45" in sch["next_run"]
