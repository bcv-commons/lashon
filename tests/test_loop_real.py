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


def test_signs_above_below_and_beside_a_letter_stay_with_their_word():
    words = ["\u0915\u093f\u0924\u093e\u092c", "\u0915\u0940", "\u0643\u0650\u062a\u064e\u0627\u0628\u064f", "n'abakazi", "ng'ombe"]
    assert real.WORD.findall("\u0964 ".join(words) + " 12, _") == words


def test_vowel_points_can_be_left_out():
    voweled = "\u0648\u064e\u0627\u0644\u0652\u0643\u0650\u062a\u064e\u0627\u0628\u064f"
    assert real.words(voweled, "drop") == ["\u0648\u0627\u0644\u0643\u062a\u0627\u0628"] and real.words(voweled) == [voweled]
    assert real.words("Caf\u00e9 x") == ["caf\u00e9", "x"] and real.words("Caf\u00e9", "drop") == ["cafe"]


def test_small_words_written_onto_the_front_are_found_and_parted():
    stems = [f"{a}{b}{c}" for a in "kdt" for b in "iou" for c in "mns"] + [f"{a}{b}{c}" for a in "prz" for b in "ae" for c in "lx"]
    texts = [[s] for s in stems] + [["w" + s] for s in stems] + [["al" + s] for s in stems] + [["wal" + s] for s in stems[:20]]
    pieces = real.fronts(texts, least=20)
    assert pieces == {"w", "al"}
    alone = {w for t in texts for w in t}
    assert real.parted_front(["walkim", "wkim", "kim", "wzzz"], pieces, alone) == ["w", "al", "kim", "w", "kim", "kim", "wzzz"]
