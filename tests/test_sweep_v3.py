"""Sweep version 3 on made-up data: the mark (neighbours, beginnings and endings, true markers) and the rules for source values."""
import collections
import random

import pytest

from lashon.sweep import conditions as C
from lashon.sweep import v3
from lashon.sweep import verse as V

KEYS = [f"MAT {c}:{v}" for c in range(1, 301) for v in range(1, 31)]                 # 9,000 verses
BLOCK = {v: v.split(":")[0] for v in KEYS}
PART = {v: "AB"[int(b.split()[1]) % 2] for v, b in BLOCK.items()}


def world(seed, neighbours, share_with_true, extra=()):
    """One true word (its rendering `kamili`) in 8 % of the verses; neighbours that do nothing, most of whose verses hold the true word."""
    rng = random.Random(seed)
    true = {v for v in KEYS if rng.random() < .08}
    W = {"lexeme=true": true}
    for i in range(neighbours):
        W[f"lexeme=near{i}"] = {v for v in true if rng.random() < .5}
        want = round(len(W[f"lexeme=near{i}"]) * (1 - share_with_true) / share_with_true)
        W[f"lexeme=near{i}"] |= set(rng.sample(sorted(set(KEYS) - true), want))
    text = {v: {"na", f"x{rng.randrange(400)}"} | ({"kamili"} if (v in true and rng.random() < .8) or rng.random() < .01 else set()) for v in KEYS}
    G = {}
    for name, verses, form, share in extra(rng, true) if extra else ():
        G[name] = verses
        for v in verses:
            if form and rng.random() < share:
                text[v].add(form + rng.choice("abcdefghij") + rng.choice("klmnopqrst") + "x")
    return text, {"W": W, "G": G}


def marks(text, conditions):
    got = v3.sweep(text, conditions, PART, BLOCK)
    return {(c["condition"], c["template"], c["form"]): c for f in "WG" for c in got[f]["candidates"] if c["confirmed"]}


@pytest.mark.parametrize("share, expected", [(.8, "follows"), (.9, "follows"), (1.0, "not separable")])
def test_neighbours_are_marked_and_the_true_word_stands(share, expected):
    for seed in (1, 2):
        got = marks(*world(seed, 6, share))
        near = [c for (name, _, form), c in got.items() if name.startswith("lexeme=near") and form == "kamili"]
        assert len(near) == 6 and {c["mark"] for c in near} == {expected} and {c["mark_against"] for c in near} == {"lexeme=true"}
        assert got["lexeme=true", "word", "kamili"]["mark"] == "own"


def test_a_grammar_fact_on_beginnings_and_endings_can_follow_a_word():
    def extra(rng, true):                                            # a verb value that merely goes with the true word
        return [("verb.person=2", {v for v in true if rng.random() < .6} | {v for v in KEYS if rng.random() < .02}, None, 0)]
    for seed in (1, 2, 3):
        got = marks(*world(seed, 0, 1.0, extra))
        false = {k: c["mark"] for k, c in got.items() if k[0] == "verb.person=2" and k[1] != "word"}
        assert len(false) == 6 and set(false.values()) == {"follows"}, false
        assert not any(k[0].startswith("lexeme=") and k[1] != "word" for k in got)            # the comparison's pairs are no facts


def test_a_true_marker_spread_over_many_words_stands():
    def extra(rng, true):
        first = {v for v in KEYS if rng.random() < .12}
        plural = {v for v in KEYS if rng.random() < .2} | {v for v in first if rng.random() < .4}
        return [("verb.person+number=1p", first & plural, "tu", .8), ("verb.person=1", first, None, 0), ("verb.number=p", plural, None, 0)]
    got = marks(*world(1, 2, .8, extra))
    assert got["verb.person+number=1p", "prefix", "tu"]["mark"] == "own"
    assert got["verb.person=1", "prefix", "tu"]["mark"] == "follows" and got["verb.number=p", "prefix", "tu"]["mark"] == "follows"


def person_world(seed, true, third, background):
    """Verbs of three persons and two numbers, each in verses of its own; the prefix `tu` in 80 % of the places of the condition `true`."""
    rng = random.Random(seed)
    cells = {p + n: {v for v in KEYS if rng.random() < (third if p == "3" else .05)} for p in "123" for n in "sp"}
    G = {f"verb.person+number={c}": vs for c, vs in cells.items()}
    G |= {f"verb.person={p}": cells[p + "s"] | cells[p + "p"] for p in "123"}
    G |= {f"verb.number={n}": set().union(*(cells[p + n] for p in "123")) for n in "sp"}
    text = {v: {"na", f"x{rng.randrange(400)}"} | ({"tu" + rng.choice("abcdefghij") + rng.choice("klmnopqrst") + "x"} if (v in G[true] and rng.random() < .8) or rng.random() < background else set()) for v in KEYS}
    return text, {"W": {}, "G": G}


@pytest.mark.parametrize("background", [0, .02])                    # 0: the form never stands outside its condition
@pytest.mark.parametrize("true, third, own, follows", [
    ("verb.person=1", .12, ["verb.person=1"], ["verb.person+number=1s", "verb.person+number=1p"]),
    ("verb.number=p", .12, ["verb.number=p"], ["verb.person+number=1p", "verb.person+number=3p"]),
    ("verb.person+number=1p", .05, ["verb.person+number=1p"], ["verb.person=1", "verb.number=p"]),
    ("verb.person+number=3p", .4, ["verb.person+number=3p"], [])])
def test_a_condition_of_two_values_is_compared_with_its_parts(true, third, own, follows, background):
    for seed in range(1, 6):
        got = {k[0]: c["mark"] for k, c in marks(*person_world(seed, true, third, background)).items() if k[1:] == ("prefix", "tu")}
        assert {n: got.get(n) for n in own + follows} == {n: "own" for n in own} | {n: "follows" for n in follows}, seed


@pytest.mark.parametrize("strays", [.0003, .001])
def test_a_few_stray_words_do_not_decide_the_mark(strays):
    """Expected numbers far under 8: the shares decide, not whether a stray word fell into this chapter or that."""
    for seed in range(1, 9):
        got = {k[0]: c["mark"] for k, c in marks(*person_world(seed, "verb.person=1", .12, strays)).items() if k[1:] == ("prefix", "tu")}
        assert {"verb.person=1", "verb.person+number=1s", "verb.person+number=1p"} <= set(got) and {n for n, m in got.items() if m != "follows"} == {"verb.person=1"}, seed


def test_a_strong_marker_beside_a_weak_one_stands_among_strays():
    for seed in range(1, 13):                                      # `tu` in 80 % of first person plural, in 30 % of first person singular
        text, conditions = person_world(seed, "verb.person+number=1p", .05, .0003)
        rng = random.Random(100 + seed)
        for v in conditions["G"]["verb.person+number=1s"]:
            if rng.random() < .3:
                text[v].add("tu" + rng.choice("abcdefghij") + rng.choice("klmnopqrst") + "x")
        assert marks(text, conditions)["verb.person+number=1p", "prefix", "tu"]["mark"] == "own", seed


@pytest.mark.parametrize("background", [0, .02])
@pytest.mark.parametrize("by_preposition", [False, True])
def test_a_preposition_is_compared_with_its_lexeme(by_preposition, background):
    for seed in (1, 2, 3):
        rng = random.Random(seed)
        prep = {v for v in KEYS if rng.random() < .1}
        lexeme = prep | {v for v in KEYS if rng.random() < .1}
        true = prep if by_preposition else lexeme
        text = {v: {"na", f"x{rng.randrange(400)}"} | ({"kamili"} if (v in true and rng.random() < .8) or rng.random() < background else set()) for v in KEYS}
        got = {k[0]: c["mark"] for k, c in marks(text, {"W": {"constituent.prep=hbo:0413": prep, "lexeme=hbo:0413": lexeme}, "G": {}}).items()}
        assert got == ({"constituent.prep=hbo:0413": "own", "lexeme=hbo:0413": "follows"} if by_preposition else
                       {"constituent.prep=hbo:0413": "follows", "lexeme=hbo:0413": "own"}), seed


def test_what_a_condition_contains():
    assert v3.components("verb.person+number=1p") == {"verb.person=1", "verb.number=p"}
    assert v3.components("constituent.role+class=s+noun") == {"constituent.role=s", "constituent.class=noun"}
    assert v3.components("constituent.prep=hbo:0413") == {"lexeme=hbo:0413"} and v3.components("verb.person=1") == set()


def test_families_and_settings():
    text, conditions = world(1, 1, .8)
    got = v3.sweep(text, conditions, PART, BLOCK, mark=False)
    assert all(c["template"] == "word" for c in got["W"]["candidates"]) and got["G"]["candidates"] == []
    assert {k: v for k, v in got["G"]["settings"].items()} == V.SETTINGS and got["W"]["settings"] == {**V.SETTINGS, "AFFIX": 0}
    shuffled = {f: V.shuffled(conditions[f], BLOCK, 1) for f in "WG"}
    assert v3.sweep(text, shuffled, PART, BLOCK)["W"]["confirmed"] == 0


def test_the_stop_rule():
    assert v3.stopped(100, [0, 5, 2, 0, 1]) == "passes" and v3.stopped(100, [0, 6, 0, 0, 0]) == "STOP"
    assert v3.stopped(10, [2, 0, 0, 0, 0]) == "too small to judge" and v3.stopped(10, [3, 0, 0, 0, 0]) == "STOP" and v3.stopped(0, [0] * 5) == "too small to judge"


def test_source_values():
    assert C.value("unknown: x") == "" == C.value(None) == C.value("-") and C.value("second") == "2" and C.value("hiphil") == "hiphil"
    many = collections.Counter
    assert C.certain(many({"1": 980, "3": 20})) == "1" and C.certain(many({"1": 97, "3": 3})) == "" == C.certain(many())
    assert C._from_codes(["Vqw3mp"], "3", "wayyiqtol") == ("p", "m") and C._from_codes([], "1", "qatal") == ("", "")
    assert C._from_codes(["Vqi3ms", "Vqi3mp"], "3", "yiqtol") == ("p", "m") and C._from_codes(["Vqp1cs"], "3", "qatal") == ("", "")
    assert C._from_codes([], "3", "qatal") == ("s", "m") == C._from_codes([], "2", "imperative")             # the plain forms
    assert C._from_codes([], "3", "yiqtol") == ("", "") == C._from_codes([], "2", "qatal")                   # the piece is there, its code is not
    table = {"hbo:1": {"function": "personal_pronoun", "class": "pron"}, "hbo:2": {"function": "", "class": "noun"}, "hbo:3": {"function": "negation", "class": "adv"},
             "hbo:4": {"function": "interrogative", "class": "pron"}}
    assert [C.word_class(l, table) for l in ("hbo:1", "hbo:2", "hbo:3", "hbo:4", "hbo:5", "grc:1473")] == ["pronoun", "content", "function", "function", "", "pronoun"]
    out = C._Collector()
    out.add("verb.person", "", "v1", counts=False), out.add("verb.person", "1", "v2"), out.bundle("verb", "1", "", "v2")
    assert out.can["verb.person"] == 1 == out.has["verb.person"] and out.held["verb.person", "1"] == {"v2"} and out.has["verb.person+number"] == 0


def test_the_id_of_a_preposition_holds_no_written_word():
    assert C.prep_id("lex:hbo:x:0871a", "tanakh") == "hbo:0871a" and C.prep_id("lex:grc:x:1519", "grc") == "grc:1519"


def test_facts_point_at_places_in_the_whole_list():
    """An unconfirmed candidate stands before the confirmed ones: the fact names places 1 and 3, not 0 and 1."""
    candidate = lambda form, sure: {"condition": "verb.person=1", "template": "prefix", "form": form, "confirmed": sure}
    everyone = [candidate("ka", False), candidate("tu", True), candidate("ki", False), candidate("tun", True)]
    for c in everyone:
        c["direction"] = "more"
    assert [sorted(g) for g in V.facts(everyone, {"verb.person=1": {"MAT 1:1"}})] == [[1, 3]]
