"""Pieces of a word that are another source word: an article before a noun's stem, a pronoun after it."""
from lashon.loop import account as A, invented, run as R
from test_loop import ONE, true_state


def rounds(seed, share):
    verses, truth = invented.make(seed, order="VSO", of="order", verses=250, carried=share)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True})
    before = now = reader.settle(true_state(verses, truth))
    batch = R.propose_joined(reader, now)
    if batch:
        now = reader.settle(R.changed(now["state"], batch), hot=False)
    return verses, truth, reader, before, now


def test_the_pieces_are_found_whole_on_their_side():
    verses, truth, reader, before, now = rounds(431, .5)
    assert {x: p for x, t in now["state"]["joined"].items() for p in t if p} == truth["carried"]
    assert now["length"]["total"] < .95 * before["length"]["total"]
    a, b = (A.account(verses, s["state"], reader.base, reader.seen, quiet=set()) for s in (now, before))
    assert a["letters"]["other"] > 0 and a["clauses closed"] > 1.5 * b["clauses closed"]


def test_nothing_is_proposed_where_no_word_carries_another():
    verses, truth, reader, before, now = rounds(432, 0)
    assert now is before
