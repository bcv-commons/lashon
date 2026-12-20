"""Books of the Tanakh beside the New Testament: which chapters may be read, and their words for what is said inside."""
import json

from lashon.loop import real

WORD = ["grc:1", "S", "n:s:", "cl1", "cl1 -", [], -1, [[1, "1"]]]


def config(tmp_path, **more):
    (tmp_path / "usj").mkdir()
    for book in ("GEN", "RUT"):
        (tmp_path / "usj" / f"01-{book}.json").write_text("{}")
    table = {"verses": {"GEN 1:1": [WORD], "GEN 2:1": [WORD], "RUT 1:1": [WORD], "JOB 1:1": [WORD]}, "keys": {}, "marks": {"GEN 1:1": [["tense", "past", 0]]}}
    (tmp_path / "table.json").write_text(json.dumps(table))
    (tmp_path / "left.tsv").write_text("book\tchapter\nRUT\t1\n")
    (tmp_path / "split.tsv").write_text("key\tdeal_D\nGEN.1\tA\nGEN.2\treserve1\nRUT.1\tB\nJOB.1\tA\nMAT.1\tA\n")
    return {"text": str(tmp_path / "usj"), "split": str(tmp_path / "split.tsv"), "tanakh": {"table": str(tmp_path / "table.json"), "left": str(tmp_path / "left.tsv"), "tag": "t", **more}}


def test_only_chapters_the_language_has_and_may_read(tmp_path):
    c = config(tmp_path)
    assert real.tanakh_chapters(c) == ["GEN.1"]                                  # GEN.2 reserved, RUT.1 kept for the exam, no JOB in this language
    assert real.tanakh_chapters({**c, "tanakh": {**c["tanakh"], "books": ["RUT"]}}) == []


def test_source_words_come_back_as_the_loop_wants_them(tmp_path):
    got = real._tanakh(config(tmp_path)["tanakh"]["table"])
    assert got["verses"]["GEN 1:1"] == [("grc:1", "S", "n:s:", "cl1", "cl1 -", (), -1, ((1, "1"),))]
    assert got["marks"]["GEN 1:1"] == [("tense", "past", 0)]
