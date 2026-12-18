"""How the source tree shows in a language: order and the word between, found on invented languages where both are known."""
from lashon.loop import invented as I, patterns as P


def found(seed, **choice):
    verses, truth = I.make(seed, **choice)
    rows = {x: {t for v in verses for t in v["tgt"] if w in t} for x, w in truth["rows"].items()}
    r = P.count(verses, rows)
    return {k: P.pattern(c) for k, c in r["kinds"].items()}, truth, r


def test_word_order_and_the_word_for_of_are_found():
    for seed, order, owner_first in ((1, "SVO", False), (2, "SOV", True), (5, "VOS", False)):
        p, truth, _ = found(seed, order=order, owner_first=owner_first)
        v = order.index("V")
        assert p["subject"]["side"] == ("before" if order.index("S") < v else "after")
        assert p["object"]["side"] == ("before" if order.index("O") < v else "after")
        assert p["owner"]["side"] == ("before" if owner_first else "after")
        assert p["owner"]["between"] == truth["between"]


def test_no_word_between_when_of_is_an_ending_and_gaps_are_counted():
    p, _, r = found(3, order="VSO", of="on_owner")
    assert p["owner"]["between"] is None
    assert all(k["gaps"] > 0 for k in p.values()) and 0.9 < r["source words found"] < 1


def test_mixed_up_text_shows_no_clear_order():
    verses, truth = I.make(1, order="SVO")
    rows = {x: {t for v in verses for t in v["tgt"] if w in t} for x, w in truth["rows"].items()}
    mixed = I.mixed(verses, 1)
    p = {k: P.pattern(c) for k, c in P.count(mixed, rows)["kinds"].items()}
    assert all(k["bits"] > .9 for k in p.values())


def test_a_word_for_of_held_by_a_source_word_is_offered_to_the_owner_link():
    from lashon.loop import run as R
    verses, truth = I.make(1, order="SVO")
    rows = {x: {t for v in verses for t in v["tgt"] if w in t} for x, w in truth["rows"].items()}
    rows["c0"] = rows["c0"] | {truth["between"]}                 # the kit gave the word for "of" to a small source word
    words, claims = P.owner_words(verses, rows)
    w, n = words.most_common(1)[0]
    assert w == truth["between"] and n > 100 and "c0" in claims[w]
    state = {"rows": {x: {f: 1 for f in t} for x, t in rows.items()}, "linkers": {}, "events": {"V|x": {"T": 3}}, "edges": {}, "mids": {}, "hows": {}, "given": {}}
    s = R.changed(state, [("linker over", w, ("c0",), n)])
    assert s["linkers"] == {w: n} and w not in s["rows"]["c0"] and s["events"]["V|x"]["K"] == n
