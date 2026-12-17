# SPDX-License-Identifier: MIT
"""Kinds of nouns, and the rules found from them, where the truth is known: invented languages with the links given by the truth."""
import random

from lashon.loop import forms as F, grammar as Q, invented, page, rules as R, sights as G


def links(verses, truth):
    for v in verses:
        out, free = [None] * len(v["tgt"]), set(range(len(v["src"])))
        for n, word in enumerate(v["tgt"]):
            fits = [(len(s), -i) for i in free for s in [truth["rows"][v["src"][i][0]]] if word == s or len(s) >= 4 and word.endswith(s)]
            if fits:
                i = -max(fits)[1]
                free.discard(i)
                out[n] = (i, truth["rows"][v["src"][i][0]], "whole", "", "")
        yield v, out


def learned(seed, until=800, **choice):
    verses, truth = invented.make(seed, **choice)
    pairs = list(links(verses, truth))
    kernels = G.kernels_of(pairs[:until])
    take = lambda some: [s for v, k in some for s in G.in_verse(v, k, kernels)]
    here = take(pairs[:until])
    return Q.Found(here, kernels), here, take(pairs[until:]), truth


def nested(place, f) -> dict:
    """The features as rules.py wants a word."""
    out = {}
    for path, v in f.items():
        if path[-1].isdigit():
            continue
        at = out
        *way, last = path.split(".")
        for step in way:
            at = at.setdefault(step, {})
        at[last] = v
    return out


def test_kinds_and_rules_are_found_and_the_lines_say_the_same():
    found, here, there, truth = learned(731, groups=4, adjs=20, plural=.3)
    by = {}
    for h, k in found.kinds.of.items():
        if h in truth["group"]:
            by.setdefault((k, h[-1]), []).append(truth["group"][h])
    assert len(by) == 8 and sum(max(map(t.count, set(t))) for t in by.values()) >= .95 * sum(map(len, by.values()))
    text = "\n".join(R.write(r) for r in Q.lines(found.rules))
    _, read = R.read(text)
    right = total = 0
    for h, place, what, x in there:
        if place not in F.PLACES:
            continue
        f = found.features(place, h, None, x)
        mine = Q.decide(found.rules[place], f)[1]
        kind, where = Q.KIND[place]
        theirs = R.decide([r for r in read if (r["kind"], r["place"]) == (kind, where)], nested(place, f))[1]
        assert theirs.strip("-") == mine
        right += mine == F.said(place, what)
        total += 1
    assert total > 100 and right >= .85 * total


def test_forms_dealt_out_anew_leave_hardly_a_rule():
    found, here, _, _ = learned(732, groups=4, adjs=20, plural=.3)
    few = 0
    for seed in range(3):
        rng, dealt = random.Random(seed), list(here)
        for p in F.PLACES:
            at = [i for i, s in enumerate(here) if s[1] == p]
            forms = [here[i][2] for i in at]
            rng.shuffle(forms)
            for i, w in zip(at, forms):
                dealt[i] = (*here[i][:2], w, here[i][3])
        none = Q.Found(dealt, found.kernels)
        few += sum(len(t) - 1 for t in none.rules.values())
        assert not any(none.kinds.names.values())
    assert few <= 4 and sum(len(t) - 1 for t in found.rules.values()) >= 10


def test_no_kinds_where_there_are_none():
    found, *_ = learned(733, adjs=20, plural=.3)
    assert all(len(v) <= 1 for v in found.kinds.names.values())
    assert not [t for t, *_ in found.rules["link"] if t]


def test_languages_without_groups_stay_as_they_were():
    import hashlib, json
    assert hashlib.sha256(json.dumps(invented.make(3)[0]).encode()).hexdigest()[:12] == "4f8ef80ffd97"


def test_the_page_tells_rules_kinds_and_the_yardstick():
    found, here, there, _ = learned(731, groups=4, adjs=20, plural=.3)
    judged, again = page.yardstick({str(k): here[k::5] for k in range(5)}, {"x": there}, found.kernels)
    said = page.text(again, judged)
    assert "If the kind of the word is " in said and "left out" in said and "xyz:" not in said
    assert judged["left out"]["link"]["with record"] > 2 * judged["left out"]["link"]["commonest"]


def test_kinds_are_found_where_only_verbs_and_describing_words_show_them():
    found, *_ = learned(801, groups=4, adjs=20, plural=.3, agree=("adj", "verb"))
    assert found.kinds.place != "link" and sum(map(len, found.kinds.names.values())) == 8
