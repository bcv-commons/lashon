"""The account of a reading: letters, source words and closed clauses, on an invented language with its true kit."""
import pytest

from lashon.loop import account as A, invented, model as M, run as R
from test_loop import ONE, true_state


@pytest.fixture(scope="module")
def known():
    verses, truth = invented.make(301, order="SOV", verses=400, noise=0, dropped=0)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    state = reader.settle(true_state(verses, truth))["state"]
    out = verses, truth, state, reader.base, reader.seen
    reader.close()
    return out


def test_the_true_kit_closes_most_clauses_and_names_every_letter(known):
    verses, truth, state, base, seen = known
    a = A.account(verses, state, base, seen)
    assert sum(a["letters"].values()) == sum(len(w) for v in verses for w in v["tgt"])
    assert sum(a["source words"].values()) == sum(len(v["src"]) for v in verses)
    assert a["letters, shares"]["stem"] > .6 and a["letters, shares"].get("link", 0) > .02 and a["letters, shares"].get("open", 0) < .1
    assert a["clauses closed, share"] > .7 and a["source words, shares"]["linked"] > .9


def test_a_kit_without_a_row_leaves_its_word_open_on_both_sides(known):
    verses, truth, state, base, seen = known
    x = max(state["rows"], key=lambda x: (x.startswith("n"), seen[x]))          # the commonest noun
    less = {**state, "rows": {k: v for k, v in state["rows"].items() if k != x}}
    a, b = A.account(verses, state, base, seen, quiet=set()), A.account(verses, less, base, seen, quiet=set())
    assert b["clauses closed"] < a["clauses closed"] and b["letters"].get("open", 0) > a["letters"].get("open", 0)
    before, after = dict(a["gaps by lexeme, commonest"]), dict(b["gaps by lexeme, commonest"])
    assert after[x] >= seen[x] * .9 and before.get(x, 0) < .1 * after[x]
    assert any(truth["rows"][x] in w for w, _ in b["open words, commonest"][:5])


def test_mixed_up_text_closes_next_to_nothing(known):
    verses, truth, state, base, seen = known
    a = A.account(invented.mixed(verses, 1), state, base, seen)
    assert a["clauses closed, share"] < .1


def test_a_word_often_seen_and_never_linked_is_silent():
    v = {"src": [("the", "c", "", 0, "0c", (), -1), ("n1", "S", "n:s:", 0, "0S", (), -1)], "tgt": ["bado"]}
    readings = [[["bado", 0, 1, {"stem": 4}]]] * 25
    assert A.silent([v] * 25, readings) == {"the"}
