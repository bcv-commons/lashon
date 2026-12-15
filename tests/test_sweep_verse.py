"""The verse-level sweep (lashon.sweep.verse) on a made-up text: a planted rule is found and confirmed, chance is not."""
import random

import pytest

pytest.importorskip("numpy")
pytest.importorskip("scipy")
from lashon.sweep import verse as V  # noqa: E402


def world(seed=1, n=1200):
    rng = random.Random(seed)
    filler = [f"w{i}" for i in range(60)]
    verses, parts, strata, neg = {}, {}, {}, set()
    for i in range(n):
        v = f"BK {i // 30 + 1}:{i % 30 + 1}"
        words = set(rng.sample(filler, 8))
        if rng.random() < 0.25:                         # the condition, and the planted rule: a prefix on some word
            neg.add(v)
            if rng.random() < 0.8:
                words.add("zq" + rng.choice(filler))
        verses[v], parts[v], strata[v] = words, "AB"[(i // 30) % 2], "s1"
    return verses, {"clause.polarity=neg": neg, "clause.noise": set(rng.sample(sorted(verses), 300))}, parts, strata


def test_a_planted_rule_is_found_both_ways_and_confirmed():
    verses, conditions, parts, _ = world()
    got = V.sweep(verses, conditions, parts)
    confirmed = {(c["condition"], c["template"], c["form"]) for c in got["candidates"] if c["confirmed"]}
    assert ("clause.polarity=neg", "prefix", "zq") in confirmed
    assert all(condition == "clause.polarity=neg" for condition, _, _ in confirmed)
    planted = next(c for c in got["candidates"] if (c["template"], c["form"]) == ("prefix", "zq"))
    assert planted["directions"] == 2 and planted["rate"] > 0.6 and set(planted["ways"]) == {"A", "B"}


def test_shuffled_conditions_confirm_nothing_and_keep_their_sizes():
    verses, conditions, parts, strata = world()
    null = V.shuffled(conditions, strata, seed=5)
    assert {k: len(v) for k, v in null.items()} == {k: len(v) for k, v in conditions.items()}
    assert null == V.shuffled(conditions, strata, seed=5) and null != conditions
    assert V.sweep(verses, null, parts)["confirmed"] == 0


def test_verses_outside_the_two_halves_are_not_read():
    verses, conditions, parts, _ = world()
    held = {v: ("reserve1" if i % 10 == 0 else p) for i, (v, p) in enumerate(parts.items())}
    assert V.sweep(verses, conditions, held)["verses"] == sum(p in ("A", "B") for p in held.values())


def test_candidates_that_say_one_thing_are_one_fact():
    cands = [{"condition": "c1", "template": "prefix", "form": "ha", "confirmed": True},
             {"condition": "c1", "template": "prefix", "form": "hat", "confirmed": True},
             {"condition": "c1twin", "template": "prefix", "form": "ha", "confirmed": True},
             {"condition": "c1", "template": "suffix", "form": "ha", "confirmed": True},
             {"condition": "c2", "template": "prefix", "form": "ha", "confirmed": True},
             {"condition": "c1", "template": "prefix", "form": "ham", "confirmed": False}]
    conditions = {"c1": set(range(100)), "c1twin": set(range(10, 95)), "c2": set(range(90, 300))}
    assert V.facts(cands, conditions) == [[0, 1, 2], [3], [4]]


def test_blocks_remove_what_only_shares_a_chapter():
    rng = random.Random(3)
    verses, parts, blocks, speech = {}, {}, {}, set()
    for i in range(2400):
        v, chapter = f"BK {i // 30 + 1}:{i % 30 + 1}", i // 30
        words = set(rng.sample([f"w{k}" for k in range(60)], 8))
        if chapter % 4 == 0:                             # a "speech" chapter: the condition and a word both live there,
            if rng.random() < 0.6:                       # but independently of each other verse by verse
                speech.add(v)
            if rng.random() < 0.6:
                words.add("you")
        verses[v], parts[v], blocks[v] = words, "AB"[(chapter // 4) % 2], chapter
    conditions = {"clause.force=imperative": speech}
    plain = V.sweep(verses, conditions, parts)
    assert any(c["form"] == "you" and c["confirmed"] for c in plain["candidates"])
    assert V.sweep(verses, conditions, parts, blocks=blocks)["confirmed"] == 0
    verses2, conditions2, parts2, _ = world()
    blocks2 = {v: v.split(":")[0] for v in verses2}
    got = V.sweep(verses2, conditions2, parts2, blocks=blocks2)
    assert any((c["template"], c["form"], c["confirmed"]) == ("prefix", "zq", True) for c in got["candidates"])


def test_candidates_are_confirmed_on_text_never_read():
    verses, conditions, parts, _ = world()
    found = V.sweep(verses, conditions, parts)
    cands = [c for c in found["candidates"] if c["confirmed"]] + [
        {"condition": "clause.noise", "template": "prefix", "form": "zq"},
        {"condition": "clause.polarity=neg", "template": "word", "form": "w1"},
        {"condition": "clause.rare", "template": "prefix", "form": "zq"}]
    new, cond, _, _ = world(seed=9, n=600)                  # other verses, same planted rule
    new = {"N" + v: w for v, w in new.items()}
    cond = {k: {"N" + v for v in vs} for k, vs in cond.items()}
    cond["clause.rare"] = set(sorted(new)[:3])
    got = V.confirm_on(new, cond, {v: v.split(":")[0] for v in new}, cands)
    by = {(c["condition"], c["template"], c["form"]): e for c, e in zip(cands, got["entries"])}
    assert by[("clause.polarity=neg", "prefix", "zq")]["held"]
    assert not by[("clause.noise", "prefix", "zq")]["held"] and not by[("clause.polarity=neg", "word", "w1")]["held"]
    assert by[("clause.rare", "prefix", "zq")] == {"sites": 3, "testable": False, "held": False}
    assert got["testable"] == len(cands) - 1
