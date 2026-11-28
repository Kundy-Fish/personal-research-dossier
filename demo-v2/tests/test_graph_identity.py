from prd_demo_v2.graph import citation_graph
from prd_demo_v2.identity import identity_line
from prd_demo_v2.pack import Pack, SourceRecord, init_pack, now_iso


def test_citation_graph_from_seed(seed_pack):
    g = citation_graph(Pack(seed_pack))
    ids = {n["id"] for n in g["nodes"]}
    assert ids == {"SRC-0001", "SRC-0002", "SRC-0003", "SRC-0004"}
    assert g["counts"]["edges"] >= 4
    for n in g["nodes"]:
        assert {"x", "y", "z"} <= set(n)
    # Deterministic layout
    g2 = citation_graph(Pack(seed_pack))
    assert [(n["id"], n["x"], n["y"], n["z"]) for n in g["nodes"]] == [
        (n["id"], n["x"], n["y"], n["z"]) for n in g2["nodes"]
    ]


def test_identity_line_updates_when_library_changes(seed_pack, tmp_path):
    p = Pack(seed_pack)
    ident = identity_line(p)
    assert ident["text"].startswith("You are an expert in")
    assert "LLM evaluation" in ident["text"]
    assert ident["library"] == 4

    empty = Pack(init_pack(tmp_path / "empty", seed=False))
    blank = identity_line(empty)
    assert "will take shape" in blank["text"]

    rec = SourceRecord(
        id="SRC-0001", title="Soil moisture in raised tomato beds", year=2024,
        authors=["A"], tags=["source-type/paper", "shelf/library", "topic/soil-moisture", "topic/horticulture"],
        created_at=now_iso(),
        summary={"methodology": {"text": "Measured roots.", "locator": None},
                 "explanation": {"text": "Elongation peaked.", "locator": None},
                 "novelty": {"text": "A threshold rule.", "locator": None}},
    )
    empty.write_source(rec)
    later = identity_line(empty)
    assert "soil moisture" in later["text"].lower() or "horticulture" in later["text"].lower()
    assert later["text"] != blank["text"]


def test_identity_prefers_specific_tags_over_alphabetic_ties(seed_pack):
    from prd_demo_v2.identity import identity_line
    from prd_demo_v2.pack import Pack

    ident = identity_line(Pack(seed_pack))
    # llm-eval (4) is expert_in; benchmark and benchmark-leakage are tied at 2,
    # so the more specific tag should win over alphabetic "benchmarks".
    assert ident["expert_in"] == "LLM evaluation"
    assert ident["focused_on"] == "benchmark leakage"
    assert "benchmark leakage" in ident["text"]
    assert "focused on benchmarks." not in ident["text"]


def test_derive_topic_slugs_from_title_and_abstract():
    from prd_demo_v2.identity import derive_topic_slugs

    slugs = derive_topic_slugs(
        "Soil Moisture Thresholds for Root Elongation in Raised-Bed Tomato Cultivation",
        "Holding raised-bed soil near 27 percent volumetric moisture maximised root elongation.",
    )
    assert "soil-moisture" in slugs
    assert "horticulture" in slugs
    # A contamination paper should mint the specific leakage tag, not only "benchmark".
    leak = derive_topic_slugs(
        "Paraphrase-Robust Contamination Audits for Multiple-Choice LLM Benchmarks",
        "We introduce a paraphrase-robust contamination audit.",
    )
    assert "benchmark-leakage" in leak
    assert "benchmark" not in leak
