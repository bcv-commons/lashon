"""A clause closed only because all its source words are silent does not count as closed with a word (the false-find measure on mixed-up text)."""
from lashon.loop import account as A


def test_closed_with_a_word_needs_a_linked_word(monkeypatch):
    src = [("grc:1", "", "", 0, "", ""), ("grc:2", "", "", 1, "", "")]
    v = {"id": "X 1:1", "src": src, "tgt": ["aa"]}
    monkeypatch.setattr(A, "reading", lambda v, s, p, b, beam=6: [["aa", 0, 0, {"stem": 2}]])
    monkeypatch.setattr(A, "used_up", lambda r: {0})
    monkeypatch.setattr(A.M, "Prices", lambda s, seen=None: None)
    monkeypatch.setattr(A.M, "CLAUSE", 3); monkeypatch.setattr(A.M, "X", 0); monkeypatch.setattr(A.M, "CAT", 1); monkeypatch.setattr(A.M, "CELL", 2)
    monkeypatch.setattr(A.persons, "silent", lambda x: False)
    got = A.account([v], {}, None, {}, quiet={"grc:2"})
    assert got["clauses closed"] == 2 and got["clauses closed with a word"] == 1
