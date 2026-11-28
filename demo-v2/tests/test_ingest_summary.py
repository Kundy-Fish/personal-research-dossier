from prd_demo_v2.config import Settings
from prd_demo_v2.ingest import IngestError, extract_pdf
from prd_demo_v2.summarize import offline_summary, summarize


def test_paper_a_extracts_and_offline_summary_has_three_heads(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "paper-a.pdf")
    assert "Paraphrase-Robust" in doc.title
    assert doc.n_pages >= 5  # text pages plus a figures page
    assert any("Figure 1" in s.text for s in doc.sentences)
    summary = offline_summary(doc)
    for head in ("methodology", "explanation", "novelty"):
        assert summary[head]["text"]
        assert summary[head]["text"] != "Not stated clearly in the extracted text."
    # Offline path is deterministic
    again = offline_summary(doc)
    assert again == summary


def test_summarize_offline_provider_never_needs_a_key(pdfs):
    data = (pdfs / "paper-a-paraphrase-contamination.pdf").read_bytes()
    doc = extract_pdf(data, "paper-a.pdf")
    res = summarize(doc, Settings(model_provider="offline"))
    assert res["provenance"]["generator"] == "offline-extractive"
    assert res["summary"]["methodology"]["text"]


def test_scanned_pdf_fails_without_ocr(pdfs):
    data = (pdfs / "negative-scanned-no-text.pdf").read_bytes()
    try:
        extract_pdf(data, "scan.pdf")
        raise AssertionError("should have failed")
    except IngestError as e:
        assert e.code == "no_extractable_text"


def test_non_pdf_rejected(pdfs):
    try:
        extract_pdf((pdfs / "negative-not-a-pdf.txt").read_bytes(), "note.txt")
        raise AssertionError("should have failed")
    except IngestError as e:
        assert e.code == "not_pdf"
