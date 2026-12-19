"""A beginning made of several known pieces (ni-ta-wa-): found where a language has it, left alone where it has not, the same in both readers."""
import random

import pytest

from lashon.loop import chains as C, fast, invented, model as M, run as R
from test_loop import ONE, true_state

LONG = {"person": "front", "inside": .8, "insides": 34, "tenses": 9, "order": "SVO"}


def settled(verses, truth, **more):
    reader = R.Reader(verses, {**R.SETTINGS, **ONE, **more})
    now = reader.settle(true_state(verses, truth))
    return reader, now


def test_the_cheapest_row_of_known_pieces():
    first, then = {"": 1.0, "me": 2.0, "m": 5.0, "mewa": 9.0}, {"": .5, "wa": 2.0, "e": 5.0}
    assert M.chained("mewa", first, then) == (4.5, "me+wa+")
    assert M.chained("mewax", first, then) is None and M.chained("me", first, then) == (2.5, "me+") and M.chained("", first, then) is None
    assert M.pieces_of("me+wa+") == ("me", ["wa", ""]) and M.pieces_of("me") == ("me", []) and M.said("front", "ni", "me+wa+") == "nimewa"


def test_the_sifting_finds_the_pieces():
    uses = {a + b: 3 + (i * j) % 7 for i, a in enumerate(("li", "na", "ta")) for j, b in enumerate(("wa", "ku", "mu", "zi", "be", "ro", "go", "fe", ""))}
    first, then, saved = C.sift({**uses, "": 40})
    assert set(first) == {"", "li", "na", "ta"} and set(then) == {"", "wa", "ku", "mu", "zi", "be", "ro", "go", "fe"} and saved > 100
    assert C.sift({"li": 4, "na": 9}) is None


def test_chains_make_a_language_of_many_pieces_shorter():
    verses, truth = invented.make(741, verses=500, verbs=120, **LONG)
    reader, now = settled(verses, truth)
    batch = R.propose("chain", reader, now, random.Random(0))
    assert batch and all(b[0] == "chain" for b in batch)
    new = reader.settle(R.changed(now["state"], batch), hot=False)
    reader.close()
    assert new["length"]["total"] < now["length"]["total"]
    first, then = (new["state"]["mids"][side] for side in ("front|v", "front|v+"))
    assert {"li", "na", "ta"} <= set(first) and sum(m in then for m in truth["objects"].values()) > .6 * len(truth["objects"])


def test_a_language_without_them_gets_none():
    verses, truth = invented.make(742, verses=500, person="front", order="SVO")
    reader, now = settled(verses, truth)
    batch = R.propose("chain", reader, now, random.Random(0))
    new = reader.settle(R.changed(now["state"], batch), hot=False) if batch else None
    reader.close()
    assert not batch or new["length"]["total"] >= (1 - 1e-4) * now["length"]["total"]


@pytest.mark.skipif(not fast.program(), reason="the Rust reader is not built")
def test_both_readers_chain_alike():
    verses, truth = invented.make(741, verses=500, verbs=120, **LONG)
    slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e}) for e in ("python", "rust"))
    try:
        now = slow.settle(true_state(verses, truth))
        state = R.changed(now["state"], R.propose("chain", slow, now, random.Random(0)))
        for mode in (.3, "rows", 0):
            a, b = slow.trial(state, mode), quick.trial(state, mode)
            assert a == b
            state = a
        assert slow.read(state) == quick.read(state)
        assert "front|v+" in state["mids"]
        assert slow.settle(state, hot=True) == quick.settle(state, hot=True)
    finally:
        slow.close()
        quick.close()


def test_a_chain_without_living_pieces_is_not_taken():
    reader, now = settled(*invented.make(741, verses=500, verbs=120, **LONG))
    real_, dead = R.propose_chain(reader, now), ("chain", "end|v", {"zzz": 1}, {"": 1, "qq": 1})
    batch, new = R.with_pieces(reader, now["state"], [*real_, dead])
    none = R.with_pieces(reader, now["state"], [dead])
    reader.close()
    assert batch == [b for b in real_ if b in batch] and batch and "end|v+" not in new["state"]["mids"] and none == ([], None)
