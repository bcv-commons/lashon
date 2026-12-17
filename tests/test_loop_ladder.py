"""The ladder: steps as data, closed words stay closed, a stop changes nothing, a witness counts rightly."""
from lashon.loop import anchors, invented, ladder, model as M, run as R

ONE = {"workers": 1, "anchors": False, "shakes": 0}


def test_the_steps_only_open_earlier_ones():
    steps = ladder.plan()
    assert [s["id"] for s in steps][:4] == ["names", "nouns", "verb stems", "person and tense"]
    assert all(s["may"] and s["cards"] for s in steps)


def test_closed_words_are_not_proposed():
    verses, _ = invented.make(311, verses=300)
    kinds = ladder.invented_kinds(verses)
    reader = R.Reader(verses, {**ladder.SETTINGS, **ONE})
    now = reader.read(reader.trial(M.empty(), 0))
    import random
    for kind in ("rows", "common", "rows again"):
        got = ladder.propose(kind, reader, now, random.Random(0), {"name"}, set(), kinds, {})
        assert all(kinds[b[1]] == "name" for b in got)
    assert ladder.propose("rows", reader, now, random.Random(0), {"name"}, set(), kinds, {})


def test_a_stopped_ladder_ends_as_one_that_ran_through(tmp_path):
    verses, _ = invented.make(312, verses=200)
    kinds = ladder.invented_kinds(verses)
    whole = ladder.climb(verses, kinds, tmp_path / "whole", ONE)
    parts = ladder.climb(verses, kinds, tmp_path / "parts", ONE, stop_after=5)
    while not parts["done"]:
        parts = ladder.climb(verses, kinds, tmp_path / "parts", ONE, stop_after=17)
    assert parts == whole
    assert whole["length"]["total"] < .75 * whole["bare"]


def test_the_witness_counts_stems_as_the_same():
    table = {"a": {"walisema": 9, "bali": 1}, "b": {"mungu": 6}, "c": {"ya": 3}, "d": {"nyumba": 8}}
    state = {"rows": {"a": {"sema": 5}, "b": {"bwana": 4}}}
    got = anchors.witness(table, state, {"a": "verb", "b": "noun", "c": "other", "d": "noun"})
    assert got["verb"] == {"steady": 1, "with a row": 1, "same": 1}
    assert got["noun"] == {"steady": 2, "with a row": 1, "same": 0}
    assert got["other"]["steady"] == 0
