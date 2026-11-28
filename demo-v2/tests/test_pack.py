from prd_demo_v2.pack import Pack, init_pack


def test_seed_pack_has_four_library_papers_and_relations(seed_pack):
    p = Pack(seed_pack)
    lib = p.shelf("library")
    assert len(lib) == 4
    assert {r.id for r in lib} == {"SRC-0001", "SRC-0002", "SRC-0003", "SRC-0004"}
    rels = p.relations()
    assert len(rels) >= 4
    assert any(r["rel"] == "cites" for r in rels)


def test_empty_pack_then_write(tmp_path):
    root = init_pack(tmp_path / "empty", seed=False, title="Scratch dossier")
    p = Pack(root)
    assert p.shelf("library") == []
    assert (root / "dossier.yaml").is_file()
