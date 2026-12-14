"""The deal of chapters into halves (lashon.split.deal): the rule fixed in the plan of 2026-12-14, section 5."""
import hashlib

import pytest

from lashon.split import deal as D

REV = [("REV", c) for c in range(1, 23)]
NT_SMALL = [("MAT", c) for c in range(1, 29)] + [("ROM", c) for c in range(1, 17)] + REV


def test_key_and_hash_are_the_stated_ones():
    assert D.key("mat", 5) == "MAT.5"
    assert D.key("PSA", 119) == "PSA.119"
    expected = int.from_bytes(hashlib.sha256(b"lashon-split-1|MAT.5").digest()[:8], "big")
    assert D.chapter_hash("MAT.5") == expected
    assert D.SEED == "lashon-split-1"
    for bad in (0, -1, 1.0, "5", True):
        with pytest.raises(ValueError):
            D.key("MAT", bad)
    with pytest.raises(ValueError):
        D.key("XXX", 1)


def test_rounding_is_half_up_never_half_to_even():
    half, s45 = D.Fraction(1, 2), D.Fraction(45, 100)
    assert D._cut(s45, 10) == 5          # 4.5 -> 5 (Python's round() gives 4)
    assert D._cut(half, 5) == 3          # 2.5 -> 3 (round() gives 2)
    assert D._cut(half, 1) == 1 and D._cut(half, 0) == 0
    assert D._cut(D.Fraction(95, 100), 22) == 21 and D._cut(D.Fraction(90, 100), 22) == 20


def test_strata_cover_the_66_books_once():
    seen = [n for _, first, last in D.STRATA for n in range(first, last + 1)]
    assert seen == list(range(1, 67))
    assert D.stratum("GEN") == "law" and D.stratum("EST") == "history" and D.stratum("SNG") == "poetry"
    assert D.stratum("MAL") == "prophets" and D.stratum("ACT") == "gospels_acts"
    assert D.stratum("JUD") == "letters" and D.stratum("REV") == "revelation"


def test_revelation_gives_the_stated_counts():
    assert D.counts(D.deal(REV, "D"))["revelation"] == {"A": 10, "B": 10, "reserve1": 1, "reserve2": 1}
    assert D.counts(D.deal(REV, "N"))["revelation"] == {"A": 11, "B": 11}


def test_every_open_chapter_gets_exactly_one_part():
    for kind in ("D", "N"):
        parts = D.deal(NT_SMALL, kind)
        assert set(parts) == {D.key(b, c) for b, c in NT_SMALL}
        per = D.counts(parts)
        assert sum(per["gospels_acts"].values()) == 28 and sum(per["letters"].values()) == 16


def test_closed_chapters_are_removed_before_the_deal():
    closed = [("REV", 1), ("REV", 2)]
    parts = D.deal(REV, "N", closed=closed)
    assert "REV.1" not in parts and "REV.2" not in parts
    assert D.counts(parts)["revelation"] == {"A": 10, "B": 10}


def test_deal_d_half_a_lies_inside_deal_n_half_a():
    d, n = D.deal(NT_SMALL, "D"), D.deal(NT_SMALL, "N")
    assert {k for k, p in d.items() if p == "A"} <= {k for k, p in n.items() if p == "A"}


def test_the_deal_does_not_depend_on_input_order_or_repeats():
    assert D.deal(NT_SMALL, "D") == D.deal(list(reversed(NT_SMALL)) + NT_SMALL[:5], "D")


def test_another_seed_gives_another_deal():
    assert D.deal(NT_SMALL, "N") != D.deal(NT_SMALL, "N", seed="another")


def test_unknown_deal_is_refused():
    with pytest.raises(ValueError):
        D.deal(REV, "X")
