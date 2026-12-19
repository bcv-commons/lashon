"""Named links: a step to the word that a relation names. They pay where two nouns and two describing words stand in one part."""
from lashon.loop import fast, invented, model as M, real as T, run as R
from test_loop import ONE, true_state


def settled(seed, named):
    verses, truth = invented.make(seed, order="SVO", verses=400, adjs=25, adjs_owned=.5, named=named)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    got = reader.settle(true_state(verses, truth))
    reader.close()
    return verses, got


def test_named_links_pay_where_they_tell_words_apart():
    (_, without), (_, with_) = settled(401, False), settled(401, True)
    assert with_["length"]["total"] < .985 * without["length"]["total"]
    assert any("2>" in t for t in with_["state"]["events"].values())


def test_both_programs_give_the_same_number_with_links():
    verses, got = settled(402, True)
    slow = R.Reader(verses, {**R.SETTINGS, **ONE, "engine": "python"})
    assert abs(slow.read(got["state"])["length"]["total"] - got["length"]["total"]) < 1e-6
    slow.close()


def test_links_of_a_numbered_tree_both_ways(tmp_path):
    (tmp_path / "words.tsv").write_text("id\tparent\trelation\n1\t9\t3\n2\t9\t0\n3\t9\t2\n")
    (tmp_path / "groups.tsv").write_text("id\tparent\trelation\thead\n9\t0\t0\t2\n")
    links = T.named_links(tmp_path)
    assert links == {2: {1: "3>", 3: "2>"}, 1: {2: "3<"}, 3: {2: "2<"}}
    row = [("a", "c", "", 0, 0, (), -1), ("n", "S", "", 0, 0, (), -1), ("j", "J", "", 0, 0, (), -1)]
    assert T.with_links({"v": row}, {"v": [1, 2, 3]}, links)["v"][1][M.NAMED] == ((0, "3>"), (2, "2>"))


def test_a_layer_is_laid_over_and_never_takes_a_name_away(tmp_path):
    (tmp_path / "clauses.tsv").write_text("word\tother\tkind\n1\t2\t1\n3\t2\t2\n")
    (tmp_path / "links.tsv").write_text("word\thead\tkind\n1\t3\t2\n")
    tree = lambda: T.collections.defaultdict(dict, {2: {1: "3>"}, 1: {2: "3<"}})
    assert T.laid_over(tree(), []) == tree()
    over = T.laid_over(tree(), [str(tmp_path)])
    assert over == {2: {1: "3>", 3: "c2>"}, 1: {2: "3<"}, 3: {2: "c2<"}}
    both = T.laid_over(tree(), [[str(tmp_path), "clauses", "links"]])
    assert both[3] == {2: "c2<", 1: "l2>"} and both[1] == {2: "3<", 3: "l2<"}
