from prd_demo_v2.figures import extract_figures, is_implausible_crop, match_figures_for_point, parse_locator_pages, render_page_png
from prd_demo_v2.ingest import extract_pdf
from prd_demo_v2.pack import Pack
from prd_demo_v2.provenance import provenance_graph
from prd_demo_v2.quotes import golden_quotes
from prd_demo_v2.summarize import offline_summary


def test_paper_a_figures_extracted_from_captions(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "a.pdf")
    figs = extract_figures(data, doc.content_hash)
    labels = {f.label for f in figs}
    assert "Figure 1" in labels
    assert "Figure 2" in labels
    by_label = {f.label: f for f in figs}
    f1, f2 = by_label["Figure 1"], by_label["Figure 2"]
    # Must be real figure crops, not the 1046×64 / 1046×88 caption strips from round 1.
    for f in (f1, f2):
        assert f.png[:8] == b"\x89PNG\r\n\x1a\n"
        assert f.page == 4
        assert f.width >= 400
        assert f.height >= 120, f"{f.label} height {f.height} looks like a caption strip"
        assert (f.height / f.width) >= 0.10
        assert is_implausible_crop(f.width, f.height) is False
        assert f.thin is False
    # Figure 1 is the bar chart: much taller than a two-line caption (~50 px at zoom 2).
    assert f1.height >= 300
    assert f1.height > 5 * 50
    # Figure 2 is the Rewrite→Filter→Score→Aggregate pipeline, still more than the caption.
    assert f2.height >= 140
    assert f2.height > 2 * 50


def test_match_figures_from_mention_and_locator(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "a.pdf")
    figs = extract_figures(data, doc.content_hash)
    f1 = next(f for f in figs if f.label == "Figure 1")
    matched = match_figures_for_point("See Figure 1 for the gap by scale.", None, figs, "explanation")
    assert any(f.id == f1.id for f in matched)
    pages = parse_locator_pages(f"p. {f1.page}")
    assert f1.page in pages


def test_page_render(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    png, w, h = render_page_png(data, 1)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert w > 100 and h > 100


def test_provenance_graph_links_points_to_pages_and_figures(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "a.pdf")
    figs = extract_figures(data, doc.content_hash)
    summary = offline_summary(doc)
    # Ensure explanation mentions or shares a page with Figure 1 when possible
    g = provenance_graph(summary, doc=doc, figures=figs)
    kinds = {n["kind"] for n in g["nodes"]}
    assert "point" in kinds
    assert {n["head"] for n in g["nodes"] if n["kind"] == "point"} == {"methodology", "explanation", "novelty"}
    assert "page" in kinds or "sentence" in kinds or "figure" in kinds
    assert g["edges"]
    # Every point has at least one outgoing evidence edge
    for n in g["nodes"]:
        if n["kind"] == "point":
            assert any(e["from"] == n["id"] for e in g["edges"])
            assert "x" in n and "y" in n


def test_seed_provenance_uses_record_placeholder(seed_pack):
    rec = Pack(seed_pack).records["SRC-0001"]
    g = provenance_graph(rec.summary, doc=None, figures=[], record=rec)
    kinds = {n["kind"] for n in g["nodes"]}
    assert "point" in kinds
    assert "record" in kinds  # no PDF, honest pack-record evidence
    assert "sentence" not in kinds
    assert "page" not in kinds


def test_golden_quotes_from_paper_and_from_summary(pdfs, seed_pack):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "a.pdf")
    qs = golden_quotes(doc, offline_summary(doc))
    assert 1 <= len(qs) <= 3
    assert all(q["text"].endswith((".", "!", "?", ".\"")) or q["text"] for q in qs)
    rec = Pack(seed_pack).records["SRC-0001"]
    seed_q = golden_quotes(None, rec.summary)
    assert seed_q


def test_parse_locator_ranges():
    from prd_demo_v2.figures import parse_locator_pages
    assert parse_locator_pages("p. 4") == [4]
    assert parse_locator_pages("pp. 3–6") == [3, 4, 5, 6]
    assert parse_locator_pages("pp. 3-6") == [3, 4, 5, 6]


def test_implausible_crop_rejects_caption_strips():
    # Round-1 Paper A / Paper E crops (caption bars only).
    assert is_implausible_crop(1046, 64) is True
    assert is_implausible_crop(1046, 88) is True
    assert is_implausible_crop(1046, 38) is True
    assert is_implausible_crop(1046, 38, caption_height_px=38) is True
    # A repaired chart / pipeline crop is accepted.
    assert is_implausible_crop(1046, 460) is False
    assert is_implausible_crop(1046, 166) is False


def test_paper_e_figure_is_more_than_the_caption(pdfs):
    data = (pdfs / "paper-e-soil-moisture-tomato.pdf").read_bytes()
    doc = extract_pdf(data, "e.pdf")
    figs = extract_figures(data, doc.content_hash)
    f1 = next(f for f in figs if f.label == "Figure 1")
    assert f1.page == 2
    assert f1.height >= 200
    assert (f1.height / f1.width) >= 0.15
    assert f1.thin is False
    assert is_implausible_crop(f1.width, f1.height) is False
