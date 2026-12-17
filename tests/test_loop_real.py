# SPDX-License-Identifier: MIT
from lashon.loop import real


def test_small_words_are_parted_and_an_apostrophe_inside_a_word_is_not():
    nouns = [a + b for a in ("aba", "omu", "eki") for b in ("kazi", "ntu", "tabo", "lala", "zizi")]
    texts = [[n, "n'" + n, "olw'" + n] for n in nouns] + [["n'olw'" + nouns[0]]] + [["ng'" + w] for w in ("ombe", "aa", "oa", "amba", "ari", "ondo", "ambo", "oka", "ata", "ee", "oro")]
    small = real.joined(texts)
    assert small == {"n'", "olw'"}
    assert real.parted(["n'olw'abakazi", "ng'ombe", "omuntu"], small) == ["n'", "olw'", "abakazi", "ng'ombe", "omuntu"]


def test_the_letter_that_drops_is_found():
    texts = [["wa", "kazi"], ["ya", "kazi"], ["na", "ntu"], ["no", "abo"], ["no", "kazi"], ["w'", "omu"], ["y'", "aba"], ["n'", "eki"]] * 5
    whole, letter, before, stays = real.whole_forms(texts, {"w'", "y'", "n'"})
    assert whole == {"w'": "wa", "y'": "ya", "n'": "na"} and (letter, before, stays) == ("a", {"a", "e", "o"}, 0)
    assert real.whole_forms([["w'", "omu"], ["wa", "omu"]] * 20, {"w'"})[0] == {}
