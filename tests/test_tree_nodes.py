"""The reader of the source's fuller tree, on small made-up files."""
import pytest

from lashon.trees import greek_nodes as G

W = '<Node xml:id="n{0}" Cat="{1}" Case="Dative"/>'


def made(tmp_path, inner):
    f = tmp_path / "01-x.xml"
    f.write_text(f'<Sentences><Sentence><Trees><Tree>{inner}</Tree></Trees></Sentence></Sentences>', encoding="utf-8")
    return G.sentences(tmp_path)


def test_heads_are_read_and_single_steps_folded(tmp_path):
    (s,) = made(tmp_path, f'<Node Cat="CL" Rule="ADV-V" Head="1" ClType="Minor"><Node Cat="ADV" Rule="pp2ADV" Head="0"><Node Cat="pp" Rule="PrepNp" Head="1" nodeId="5">{W.format(1, "prep")}'
                f'<Node Cat="np" Rule="DetNP" Head="1" HasDet="True">{W.format(2, "det")}<Node Cat="np" Rule="N2NP" Head="0">{W.format(3, "noun")}</Node></Node></Node></Node>{W.format(4, "verb")}</Node>')
    assert s.words == (1, 2, 3, 4) and s.top == 4 and s.clause == "Minor"
    clause, pp, np = G.groups(s)
    assert pp.cats == ["ADV", "pp"] and pp.rule == "PrepNp" and pp.top == 3 and np.article and not pp.article
    assert [w.cats for w in G.leaves(s)] == [["prep"], ["det"], ["np", "noun"], ["verb"]]


def test_a_head_outside_its_group_stops(tmp_path):
    with pytest.raises(ValueError, match="77"):
        made(tmp_path, f'<Node Cat="np" Head="2" nodeId="77">{W.format(1, "det")}{W.format(2, "noun")}</Node>')


def numbered(tmp_path, head_of_clause):
    """Ours for: clause(not, group(article, noun)), as a folder of tables."""
    from lashon.trees import against, greek
    d = tmp_path / "ours"
    d.mkdir()
    table = lambda name, cols, rows: (d / name).write_text("\n".join("\t".join(str(r.get(c, 0)) for c in cols) for r in [{c: c for c in cols}, *rows]) + "\n", encoding="utf-8")
    dative = against.N.number(against.N.CASE, "dative")
    table("words.tsv", greek.WORD_COLUMNS, [{"id": i, "parent": p, "case": dative} for i, p in ((1, 10), (2, 11), (3, 11))])
    table("groups.tsv", greek.NODE_COLUMNS, [{"id": 10, "head": head_of_clause}, {"id": 11, "parent": 10, "head": 3}])
    (d / "rules.tsv").write_text("number\tsource rule\n", encoding="utf-8")
    return against.Ours(d)


@pytest.mark.parametrize("ours, state", [(3, "same head"), (1, "other head")])
def test_the_part_that_is_head_is_compared(tmp_path, ours, state):
    from lashon.trees import against
    theirs = made(tmp_path, f'<Node Cat="np" Rule="AdvpNp" Head="1">{W.format(1, "adv")}<Node Cat="np" Rule="DetNP" Head="1">{W.format(2, "det")}{W.format(3, "noun")}</Node></Node>')
    o = numbered(tmp_path, ours)
    found = {r["rule"]: r["state"] for r in against.groups(o, theirs)}
    assert found == {"AdvpNp": state, "DetNP": "same head"}          # one wrong head is counted once, not in every group above
    n, differ = against.words(o, theirs)
    assert n["in both"] == 3 and not n["only ours"] and not n["only theirs"] and not differ
