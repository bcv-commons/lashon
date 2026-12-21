"""One source word said by several words: further words after its own, and words that open the phrase."""
import random

import pytest

from lashon.loop import fast, invented, links as L, model as M, run as R
from test_loop import ONE, true_state

SET = {**R.SETTINGS, **ONE, "company": True, "phrase": True, "workers": 1}


def phrased(seed=61, after="tolu", before="simbe"):
    """One noun is always followed by a word of no source, another one always has one before it."""
    verses, truth = invented.make(seed, order="SVO", verses=500, noise=0, dropped=0)
    seen = M.occurrences(verses)
    one, two = [x for x in sorted((x for x in truth["rows"] if x.startswith("n")), key=lambda x: -seen.get(x, 0))[:2]]
    a, b = truth["rows"][one], truth["rows"][two]
    out = [{**v, "tgt": [w for t in v["tgt"] for w in ([t, after] if t == a else [before, t] if t == b else [t])]} for v in verses]
    return out, truth, one, two


def learned(engine):
    verses, truth, one, two = phrased()
    reader = R.Reader(verses, {**SET, "engine": engine})
    now = reader.settle(true_state(verses, truth))
    batch = R.propose_phrase(reader, now)
    new = reader.settle(R.changed(now["state"], batch), hot=False)
    reader.close()
    return verses, one, two, now, batch, new


def test_a_phrase_is_found_and_pays():
    verses, one, two, now, batch, new = learned("python")
    assert {(M.FURTHER + one, "tolu"), (M.OPENER + two, "simbe")} <= {b[1:3] for b in batch}
    assert new["length"]["total"] < now["length"]["total"]
    company = new["state"]["company"]
    assert "tolu" in company[M.FURTHER + one]
    assert "simbe" in company.get(M.OPENER + two, {}) or "simbe" in new["state"]["rows"][two]      # which of two words is "its own" cannot be told from the text
    for v, links in zip(verses, L.readings(verses, new["state"], M.Base(verses), M.occurrences(verses))):
        said = M.phrase_words(links)
        for j, w in enumerate(v["tgt"]):
            if j in said:
                assert v["src"][said[j]][0] in (one, two)


def test_a_verse_may_always_be_read_after_an_opener():
    verses, one, two, _, _, new = learned("python")
    v = next(v for v in verses if "simbe" in v["tgt"])
    prices = M.Prices(new["state"], seen=M.occurrences(verses))
    for tgt in (["simbe"], ["simbe", "qqq"], ["simbe", "simbe", "qqq", "qqq"]):
        assert len(M.encode({**v, "tgt": tgt}, prices, M.Base(verses), 1)[1]) == len(tgt)


@pytest.mark.skipif(not fast.program(), reason="the Rust reader is not built")
def test_both_programs_agree_on_phrases():
    (*_, a, x, p), (*_, b, y, q) = learned("python"), learned("rust")
    assert x == y and p["state"] == q["state"] and abs(p["length"]["total"] - q["length"]["total"]) < 1e-6


def test_the_alignment_tells_the_words_of_a_phrase():
    src = [("a", "S", "n:s:", 0, "0S", (), -1), ("b", "V", "3s", 0, "0V", (), -1)]
    links, answer, _ = L.verse(src, ["x", "y", "z"], {(0, 0)}, [(0, "x", "bare", "", ""), "W", 1], [])
    assert links == {(0, 0): (L.SURE, "both"), (0, 1): (L.GUESS, "phrase"), (1, 2): (L.GUESS, "phrase")} and answer == ["l", "l", "l"]


def test_the_wrong_main_word_changes_places_with_the_right_one():
    """The word that never changes is held as the verb's own word; one step puts it before the one that carries the endings."""
    verses, truth = invented.make(63, order="SOV", verses=500, noise=0, dropped=0, person="end")
    seen = M.occurrences(verses)
    x = max((x for x in truth["rows"] if x.startswith("v")), key=lambda x: (seen.get(x, 0), x))
    stem = truth["rows"][x]
    phrased_ = [{**v, "tgt": [w for t in v["tgt"] for w in (["zuzu", t] if stem in t else [t])]} for v in verses]
    state = true_state(phrased_, truth)
    state["rows"][x] = {"zuzu": seen[x]}
    reader = R.Reader(phrased_, {**SET, "engine": "python"})
    now = reader.settle(state, hot=False)
    batch = [b for b in R.propose_turn(reader, now, random.Random(1)) if b[1] == x]
    assert batch and batch[0][2][:3] == (M.FURTHER, "zuzu", stem)
    new = reader.settle(R.changed(now["state"], batch), hot=False)
    assert new["length"]["total"] < now["length"]["total"] and stem in new["state"]["rows"][x] and "zuzu" in new["state"]["company"][M.OPENER + x]
