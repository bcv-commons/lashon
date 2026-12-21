"""Marks set apart (the rule for tone): which marks are candidates, and what putting them back costs."""
import unicodedata as U

from lashon.loop import apart, real

ACUTE = "\u0301"


def test_a_mark_that_comes_and_goes_is_a_candidate_one_that_never_does_is_not():
    words = [U.normalize("NFC", w) for w in ("pe", "pé", "ka", "ká", "mo", "mó", "ti", "tí", "su", "sú", "año", "año")]
    assert apart.candidates(words) == [ACUTE]          # the tilde of ñ never comes and goes
    assert apart.candidates(words[:8]) == []           # four forms are too few


def test_the_price_is_small_where_a_word_keeps_its_spelling_and_larger_where_it_changes():
    steady = ["pé", "ka"] * 20
    changing = ["pé", "pe"] * 20
    assert apart.price(steady, {ACUTE}) < apart.price(changing, {ACUTE})
    assert apart.price(["ka"] * 40, {ACUTE}) < 5


def test_the_reader_leaves_out_only_the_marks_set_apart():
    assert real.words("Pé año", apart={ACUTE}) == ["pe", "año"]
    assert real.words("Pé año") == ["pé", "año"]
