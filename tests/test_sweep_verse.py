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
