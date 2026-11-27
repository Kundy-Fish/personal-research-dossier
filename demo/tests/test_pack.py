from pathlib import Path

import pytest
import yaml

from prd_demo.pack import Pack, PackError, SourceRecord, init_pack, parse_source, render_source


def test_seed_pack_layout(seed_pack: Path):
    for rel in ["dossier.yaml", "README.md", "tags/vocabulary.yaml", "logs/changelog.md",
                "indexes/relations.jsonl", "indexes/sources.jsonl", "exports/digests", "sources/files"]:
        assert (seed_pack / rel).exists(), rel
    p = Pack(seed_pack)
    assert [r.id for r in p.shelf("library")] == ["SRC-0001", "SRC-0002", "SRC-0003", "SRC-0004"]
    assert p.shelf("casual") == []
    man = yaml.safe_load((seed_pack / "dossier.yaml").read_text())
    assert man["pack_id"] != man["derived_from"]  # a copy mints a new pack id


def test_ids_come_from_counters_and_are_not_reused(seed_pack: Path):
    p = Pack(seed_pack)
    assert p.allocate("source") == "SRC-0005"
    assert p.allocate("source") == "SRC-0006"
    assert p.allocate("evidence") == "EV-0001"


def test_render_parse_roundtrip():
    rec = SourceRecord(id="SRC-0009", title="T", year=2024, authors=["A B"], tags=["shelf/library"],
                       summary={"methodology": {"text": "M text.", "locator": "p. 2"},
                                "explanation": {"text": "E text.", "locator": None},
                                "novelty": {"text": "N text.", "locator": "pp. 1\u20133"}},
                       layer1=[{"key": "methods_setup", "title": "Methods and setup",
                                "items": [{"text": "x", "locator": "p. 1", "grounded": True},
                                          {"text": "y", "locator": None, "grounded": False}]}],
                       annotation="Why it is here.")
    back = parse_source(render_source(rec), "sources/SRC-0009.md")
    assert back.summary == rec.summary
    assert back.layer1[0]["items"] == rec.layer1[0]["items"]
    assert back.shelf == "library" and back.annotation == "Why it is here."


def test_external_edit_visible_after_reload_and_broken_file_is_a_warning(seed_pack: Path):
    p = Pack(seed_pack)
    f = seed_pack / "sources" / "SRC-0002.md"
    f.write_text(f.read_text().replace("shelf/library", "shelf/casual"))
    (seed_pack / "sources" / "SRC-0099.md").write_text("no front matter")
    p.reload()
    assert [r.id for r in p.shelf("casual")] == ["SRC-0002"]
    assert any("SRC-0099" in w for w in p.warnings)
    assert len(p.shelf("library")) == 3


def test_init_refuses_non_empty_folder(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "file.txt").write_text("hi")
    with pytest.raises(PackError):
        init_pack(tmp_path / "x")
