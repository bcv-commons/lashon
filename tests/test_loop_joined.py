"""Pieces of a word that are another source word: an article before a noun's stem, a pronoun after it."""
import random

import pytest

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


def test_both_programs_give_the_same():
    verses, truth = invented.make(433, order="VSO", of="order", verses=200, carried=.5)
    state, got = true_state(verses, truth), {}
    for engine in ("python", "rust"):
        reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True, "engine": engine})
        now = reader.settle(state)
        batch = R.propose_joined(reader, now)
        new = reader.settle(R.changed(now["state"], batch), hot=False)
        got[engine] = now["held"], batch, new["state"], new["counts"]["joined"], new["left"], dict(new["length"])
        reader.close()
    for a, b in zip(got["python"][:5], got["rust"][:5]):
        assert a == b
    assert got["python"][2]["joined"] and got["python"][5] == pytest.approx(got["rust"][5], abs=1e-6)


def test_the_first_word_of_a_clause_carries_its_joining_word():
    verses, truth = invented.make(441, order="OVS", of="order", verses=300, fronted=True)
    state, got = true_state(verses, truth), {}
    small = {x: f"front:{w}" for x, w in truth["rows"].items() if x.startswith("c")}
    for x in small:
        del state["rows"][x]
    for engine in ("python", "rust"):
        reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True, "engine": engine})
        now = first = reader.settle(state)
        for _ in range(2):
            now = reader.settle(R.changed(now["state"], R.propose_joined(reader, now)), hot=False)
        reader.close()
        got[engine] = now["state"], dict(now["length"])
        assert now["length"]["total"] < .97 * first["length"]["total"]
        found = {x: p for x, t in now["state"]["joined"].items() for p in t if p}
        assert found and all(small[x] == p for x, p in found.items()) and found.keys() >= {"c0", "c1"}
    assert got["python"][0] == got["rust"][0] and got["python"][1] == pytest.approx(got["rust"][1], abs=1e-6)


def with_article(seed, first=False, fixed=0.0, verses=300):
    """An invented language where half the nouns have an article "a1" joined to them by a named link, said as "el-": on the noun, or (`first`)
    on the first noun of its phrase. `fixed`: the share of nouns that always have "el-" and never the article."""
    verses, truth = invented.make(seed, order="VSO", of="order", verses=verses, owners=.8, adjs=0)
    rng, nouns = random.Random(seed), {x: w for x, w in truth["rows"].items() if x.startswith("n")}
    always = {x for x in sorted(nouns) if rng.random() < fixed}
    for v in verses:
        src, tgt = [list(w) for w in v["src"]], list(v["tgt"])
        here = [i for i, w in enumerate(src) if w[0] in nouns and nouns[w[0]] in tgt and sum(u[0] == w[0] for u in src) == 1]
        said = {i: tgt.index(nouns[src[i][0]]) for i in here}
        for i in here:
            with_it, w = rng.random() < .5 and src[i][0] not in always, src[i]
            if with_it:
                src[i] = [*w, ((len(src), "3>"),)]
                src.append(["a1", "c", "", w[3], w[4], (), -1, ((i, "3<"),)])
            at = min(said[j] for j in here if src[j][4] == w[4]) if first else said[i]
            if (with_it or w[0] in always) and not tgt[at].startswith("el"):
                tgt[at] = "el" + tgt[at]
        v["src"], v["tgt"] = [tuple(w) for w in src], tgt
    return verses, truth, always


@pytest.mark.parametrize("first, piece", [(False, "front:el"), (True, "front*:el")])
def test_who_may_carry_the_piece_is_found(first, piece):
    verses, truth, _ = with_article(451, first)
    state, got = true_state(verses, truth), {}
    for engine in ("python", "rust"):
        reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True, "engine": engine})
        before = reader.settle(state)
        batch = R.propose_joined(reader, before)
        now = reader.settle(R.changed(before["state"], batch), hot=False)
        reader.close()
        assert [p for _, x, p, _ in batch if p and x == "a1"] == [piece]
        assert not [p for _, x, p, _ in R.propose_joined(reader, now) if x == "a1" and p == piece]
        assert piece in now["state"]["joined"]["a1"] and now["length"]["total"] < before["length"]["total"]
        got[engine] = before["held"], now["state"], dict(now["length"])
    assert got["python"][:2] == got["rust"][:2] and got["python"][2] == pytest.approx(got["rust"][2], abs=1e-6)


def test_stems_are_cut_word_by_word():
    """The kit holds every noun with "el-" in its stem, and beside it without: the piece is cut from the nouns that come both ways, not from those that always have it."""
    verses, truth, always = with_article(452, fixed=.3, verses=500)
    state = true_state(verses, truth)
    for x, t in state["rows"].items():
        if x.startswith("n"):
            t.update({"el" + s: n for s, n in t.items()})
            if x in always:
                t.pop(truth["rows"][x], None)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True})
    before = reader.settle(state)
    batch = R.propose_cuts(reader, before)
    now = reader.settle(R.changed(before["state"], batch), hot=False)
    reader.close()
    assert "front:el" in now["state"]["joined"]["a1"] and now["length"]["total"] < before["length"]["total"]
    both = lambda s: {x for x, t in s["rows"].items() if x.startswith("n") and any("el" + stem in t for stem in t)}
    assert len(both(now["state"])) < .2 * len(both(before["state"]))
    often = {x for x in always if sum(w[0] == x for v in verses for w in v["src"]) >= 8}
    whole = {x for x in often if any(s.startswith("el") for s in now["state"]["rows"].get(x, {}))}
    assert len(whole) >= .8 * len(often)


def test_the_reasons_are_named():
    from lashon.loop import why
    verses, truth, _ = with_article(451)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE, "joined": True})
    before = reader.settle(true_state(verses, truth))
    (row,) = [r for r in why.pieces(reader, before["state"]) if r["lexeme"] == "a1"]
    assert row["reasons"] == [why.OPEN] and row["beside"] > .9 > row["elsewhere"]
    now = reader.settle(R.changed(before["state"], R.propose_joined(reader, before)), hot=False)
    (row,) = [r for r in why.pieces(reader, now["state"]) if r["lexeme"] == "a1"]
    reader.close()
    assert row["reasons"] == [why.KEPT] and row["alone"] > 100
    measured = {"in the kit": False, "words": 400, "alone": 60.0, "cut": 5.0, "bar": 1.0}
    assert why.reasons({**measured, "beside": .9, "in stems": .8}) == [why.STEMS]
    assert why.reasons({**measured, "beside": .4, "in stems": .1}) == [why.DIFFER]
    assert why.reasons({**measured, "beside": .4, "in stems": .8}) == [why.STEMS, why.DIFFER]
    assert why.reasons({**measured, "words": 6, "beside": .9, "in stems": .1}) == [why.SELDOM]
    assert why.reasons({**measured, "beside": .9, "in stems": .1}) == [why.LITTLE]
