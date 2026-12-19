# SPDX-License-Identifier: MIT
"""Kinds of nouns, and the rules found from them, where the truth is known: invented languages with the links given by the truth."""
import random

from lashon.loop import forms as F, grammar as Q, invented, page, rules as R, sights as G


def links(verses, truth):
    for v in verses:
        out, free = [None] * len(v["tgt"]), set(range(len(v["src"])))
        for n, word in enumerate(v["tgt"]):
            fits = [(len(s), -i) for i in free for s in [truth["rows"].get(v["src"][i][0], "")] if word == s or len(s) >= 4 and s in word]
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
        if path[-1].isdigit():          # begins / ends: rules.py looks at the whole form
            path, v = path.rstrip("0123456789"), f[path.rstrip("0123456789")[:-len("begins") if "begins" in path else -len("ends")] + "form"]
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
    for h, place, what, x, near in there:
        if place not in F.PLACES:
            continue
        f = found.features(place, h, None, x, near=near)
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
                dealt[i] = (*here[i][:2], w, *here[i][3:])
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


def test_marks_at_the_end_of_describing_words_and_verbs():
    found, _, there, truth = learned(801, groups=4, adjs=20, plural=.3, ends=("adj", "verb"), agree=("adj", "verb"))
    by = {}
    for h, k in found.kinds.of.items():
        by.setdefault((k, h[-1]), []).append(truth["group"][h])
    assert found.kinds.place.endswith("end") and len(by) == 8 and sum(max(map(t.count, set(t))) for t in by.values()) >= .9 * sum(map(len, by.values()))
    right = [found.together(p, h, None, x, near) == F.said(p, w) for h, p, w, x, near in there if p in ("adj end", "verb end")]
    assert len(right) > 100 and sum(right) >= .9 * len(right)


def test_the_person_of_a_verb_is_found():
    found, _, there, truth = learned(3)
    for cell, mark in truth["person"].items():
        assert Q.decide(found.rules["verb front"], {"person": cell[0], "subject.number": cell[1]})[1] == mark[0]
    right = [found.together(p, h, None, x, n) == F.said(p, w) for h, p, w, x, n in there if p == "verb front"]
    assert len(right) > 100 and sum(right) >= .95 * len(right)


def test_the_tense_in_a_verb_is_found():
    """Person and tense stand before the stem (a-li-, a-na-): told the tense, the rules write the whole beginning; not told, they cannot."""
    found, here, there, _ = learned(735, until=1500, verses=1800, person="front", told=True)
    judged = F.judge(Q.Kit(here, found.kernels), there)["verb beginning"]
    assert judged["rules"] >= .9 * judged["places"] and judged["rules"] > 1.5 * judged["this word"]
    blind = [(h, p, w, x, (*near[:2], {})) for h, p, w, x, near in there]
    assert F.judge(Q.Kit([(h, p, w, x, (*near[:2], {})) for h, p, w, x, near in here], found.kernels), blind)["verb beginning"]["rules"] < .6 * judged["places"]
    text = "\n".join(R.say(r) for r in Q.lines(found.rules))
    assert "its tense is past" in text and "the verb has at its beginning" in text


def test_without_the_tenses_nothing_changes():
    _, here, _, _ = learned(735, person="front")
    assert not {p for _, p, *_ in here} & set(F.WHOLE)


def test_the_object_inside_a_verb_is_found():
    """a-li-m-: he did it to somebody who is named only inside the verb."""
    found, here, there, _ = learned(736, until=2500, verses=2900, person="front", told=True, inside=.5)
    judged = F.judge(Q.Kit(here, found.kernels), there)["verb beginning"]
    less = lambda xs: [(h, p, w, x, (*near[:2], {k: v for k, v in (near[2] if len(near) > 2 else {}).items() if k != "object"})) for h, p, w, x, near in xs]
    blind = F.judge(Q.Kit(less(here), found.kernels), less(there))["verb beginning"]
    assert judged["rules"] >= .75 * judged["places"] and judged["rules"] > 1.3 * blind["rules"]
    assert "its object is 1s" in "\n".join(R.say(r) for r in Q.lines(found.rules))
