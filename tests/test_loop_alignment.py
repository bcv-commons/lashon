"""The full alignment file: joining the paths, the marks, and places in the text."""
from lashon.loop import links as L


def test_places_by_letters():
    assert L.across(["n'omu", "ntu"], ["n", "omu", "ntu"]) == {0: [0, 1], 1: [2]}
    assert L.across(["a"], ["b"]) is None
    assert L.span({3, 4, 5}) == "3-5" and L.span({5, 1}) == "1,5" and L.span({2}) == "2"


def test_both_paths_make_a_link_sure_and_a_dropped_one_stays():
    got = L.join(first={(0, 0), (1, 1)}, kit={(0, 0), (2, 2)}, inside=set(), carried=set())
    assert got == {(0, 0): (L.SURE, "both"), (1, 1): (L.LIKELY, "first"), (2, 2): (L.LIKELY, "kit")}


def test_where_they_differ_the_first_guess_stands():
    got = L.join(first={(0, 0), (1, 1)}, kit={(0, 1), (0, 3)}, inside={(1, 4)}, carried={(2, 1)})
    assert (0, 1) not in got          # both have another partner
    assert got[0, 3] == (L.GUESS, "kit") and got[1, 4] == (L.GUESS, "inside") and got[2, 1] == (L.LIKELY, "kit")


def test_every_word_has_an_answer():
    src = [("grc:1", "S", "n:s:", "c", "c 1", (), -1, ()), ("grc:2", "V", "3s", "c", "c 2", (), -1, ()), ("@t:future", "T", "tense:", "c", "c 2", (), -1, ())]
    links, answer, inside = L.verse(src, ["a", "b", "c", "d"], {(0, 0)}, [None, (1, "b", "whole", "", ""), "K", (2, "d", "whole", "", "")], [1])
    assert answer == [L.LINKED, L.LINKED, L.GRAMMAR, L.LINKED]
    assert links[0, 0] == (L.LIKELY, "first") and links[1, 3] == (L.GUESS, "inside")
