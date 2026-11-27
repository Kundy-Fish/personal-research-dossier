from pathlib import Path

import pytest

from prd_demo import connect
from prd_demo.config import Settings
from prd_demo.ingest import IngestError, extract_pdf
from prd_demo.pack import Pack
from prd_demo.summarize import layer1, summarize

OFF = Settings(model_provider="offline")


def _doc(pdfs, name):
    return extract_pdf((pdfs / name).read_bytes(), name)


def test_paper_a_metadata_and_sections(pdfs):
    d = _doc(pdfs, "paper-a-paraphrase-contamination.pdf")
    assert d.title.startswith("Paraphrase-Robust Contamination Audits")
    assert d.authors == ["Lin Okafor", "Mara Velasquez"]
    assert d.year == 2025 and d.n_pages >= 4
    assert d.identifiers["arxiv"] is None  # ids in the reference list are not this paper's
    assert {"abstract", "method", "results", "limitations"} <= {s.section for s in d.sentences}
    assert d.content_hash.startswith("sha256:")


@pytest.mark.parametrize("name,code", [("negative-scanned-no-text.pdf", "no_extractable_text"),
                                       ("negative-corrupt.pdf", "unreadable_pdf"),
                                       ("negative-not-a-pdf.txt", "not_pdf")])
def test_bad_inputs_have_clear_errors(pdfs, name, code):
    with pytest.raises(IngestError) as e:
        _doc(pdfs, name)
    assert e.value.code == code and e.value.message


def test_offline_three_point_summary_is_specific_and_concise(pdfs):
    d = _doc(pdfs, "paper-a-paraphrase-contamination.pdf")
    r = summarize(d, OFF)
    s = r["summary"]
    assert list(s) == ["methodology", "explanation", "novelty"]
    for head, pt in s.items():
        n = len(pt["text"].split())
        assert 25 <= n <= 95, (head, n)
        assert pt["locator"]
    assert "paraphrase" in s["methodology"]["text"].lower()
    assert "held-out" in s["explanation"]["text"].lower()
    assert "first" in s["novelty"]["text"].lower()
    assert r["provenance"]["generator"] == "offline-extractive"
    assert summarize(d, OFF)["summary"] == s  # deterministic


def test_layer1_three_slots(pdfs):
    d = _doc(pdfs, "paper-a-paraphrase-contamination.pdf")
    slots = layer1(d, OFF)["slots"]
    assert [x["title"] for x in slots] == ["Methods and setup", "How the argument works",
                                            "Novelty, assumptions, and limits"]
    assert all(x["items"] for x in slots)


def test_layer2_names_real_library_items_for_paper_a(pdfs, seed_pack):
    lib = Pack(seed_pack).shelf("library")
    l2 = connect.layer2_offline(_doc(pdfs, "paper-a-paraphrase-contamination.pdf"), lib)
    slots = {s["key"]: s for s in l2["slots"]}
    assert len(l2["slots"]) == 3
    assert slots["continues"]["items"][0]["src_id"] == "SRC-0003"  # "builds on ... Oren et al. (2023)"
    assert slots["tension"]["items"][0]["src_id"] == "SRC-0004"    # "In contrast to Golchin and Surdeanu"
    ids = {i["src_id"] for s in l2["slots"] for i in s["items"]}
    assert ids <= {r.id for r in lib}


def test_layer2_is_honest_for_unrelated_paper_e(pdfs, seed_pack):
    lib = Pack(seed_pack).shelf("library")
    l2 = connect.layer2_offline(_doc(pdfs, "paper-e-soil-moisture-tomato.pdf"), lib)
    assert all(not s["items"] and s["empty"] for s in l2["slots"])
    assert l2["best_similarity"] < connect.MATCH_THRESHOLD


def test_layer2_empty_library(pdfs):
    l2 = connect.layer2_offline(_doc(pdfs, "paper-a-paraphrase-contamination.pdf"), [])
    assert all("library is empty" in s["empty"] for s in l2["slots"])


def test_layer3_is_labelled_outside_the_pack(pdfs, seed_pack):
    lib = Pack(seed_pack).shelf("library")
    d = _doc(pdfs, "paper-a-paraphrase-contamination.pdf")
    l3 = connect.layer3_offline(d, lib)
    assert [s["key"] for s in l3["slots"]] == ["gap", "follow_up", "adjacent"]
    assert all(s["label"] == "Hypothesis, not evidence" for s in l3["slots"])
    adj = l3["slots"][2]
    assert adj["citations"] and adj["citation_label"] == "not in this pack, unverified"
    assert connect.layer3_offline(d, lib) == l3  # deterministic per content_hash
