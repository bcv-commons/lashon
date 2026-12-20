"""One turn of the wheel: the kit's cuts, and which of the aligner's pairs are offered."""
from lashon.loop import wheel

BARE = [{"id": "x 1:1", "src": [("grc:1", "S", "n:s:", "c", "c 1", (), -1), ("grc:2", "V", "3s", "c", "c 2", (), -1)], "tgt": ["bantu", "walisema"]}]


def test_only_pairs_the_kit_has_no_row_for_are_offered():
    cut = {"bantu": "ntu", "walisema": "sema"}
    found = {(0, 0): 0, (0, 1): 1}
    assert wheel.offers(found, BARE, cut, {"rows": {}}) == [("row", "grc:1", "ntu", 1), ("row", "grc:2", "sema", 1)]
    assert wheel.offers(found, BARE, cut, {"rows": {"grc:2": {"sem": 4}}}) == [("row", "grc:1", "ntu", 1)]


def test_the_cut_is_one_for_each_form(monkeypatch):
    verses = [{**BARE[0], "tgt": ["walisema"]}] * 3
    reads = [[(1, "sema", "front", "", "wali")], [(1, "sema", "front", "", "wali")], [(1, "isema", "front", "", "wal")]]
    monkeypatch.setattr(wheel.L, "readings", lambda *a: reads)
    assert wheel.cuts(verses, {})["walisema"] == "sema"
