"""The kit engine on a small invented text (its pieces are modelled on pieces that real languages have)."""
import os
from pathlib import Path
from lashon.kitengine import engine, sexp
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kitengine_toy")

def rows():
    t = engine.Text(T + "/tree"); r = engine.Run(t, engine.Kit(T + "/kit")).run()
    return {(t.units[i][0], sp, vals): r.weight(s) for i, d in r.rows.items() for (sp, vals), s in d.items()}

def test_parse_keeps_the_comment():
    (x, note), = sexp.parse("; a note\n(rule 1 (if (form ?a 2)) (then (row ?a (8 10))))")
    assert note == "a note" and x[0] == "rule" and x[2] == ["if", ["form", "?a", 2]]

def test_word_rule_and_combination():
    R = rows()
    assert R[("1000", (1, 2), (("118", "2"),))] == 910            # 'sa' is the imperfective marker, on every use
    assert R[("1700", (1, 2), (("118", "2"),))] == 910
    assert ("1000", (1, 2), (("15", "3"),)) in R                  # followed by an irrealis verb (a link says so): future
    assert ("1700", (1, 2), (("15", "3"),)) not in R              # followed by another word: no future

def test_piece_with_context_and_negation():
    assert ("1300", (1, 2), (("17", "500"),)) in rows()            # after 'sc', tq- is realis

def test_joined_and_sound_environment():
    R = rows()
    assert ("1500", (1, 5), (("14", "500"),)) in R                 # the hyphen-joined piece
    assert ("1600", (5, 7), (("14", "502"), ("97", "1"))) in R     # -rlu after a vowel on a stem that is a written word

def test_same_result_twice():
    assert rows() == rows()

def test_shapes_declare_the_tables():
    names = [x[1] for x, _ in engine.SHAPES]
    assert names == ["lexicon", "links", "stemlinks", "tied"]

def test_steps_parse_and_name_a_judge():
    steps = [x for x, _ in sexp.parse(open(engine.DATA / "steps.lisp", encoding="utf-8").read()) if x[0] == "step"]
    assert len(steps) >= 10
    for x in steps:
        d = {y[0]: y[1:] for y in x[2:]}
        assert d["judge"][0] in engine.SET["judge"] and "evidence" in d and "propose" in d and "holes" in d

def test_no_private_path_in_the_settings():
    assert engine.json.load(open(engine.DATA / "settings.json"))["paths"] == {"source_tree": "", "numbers": ""}


def test_intake_decides_and_says_why(tmp_path):
    """The aligner's pairs and one witness's votes in, a tree out: the steady, confirmed pair is sure, the weak pair voted against is set aside,
    a verb's link leaves its place open, and the side file gives the chance without the witness."""
    from lashon.kitengine import intake
    from pathlib import Path
    TOY = Path(__file__).parent / "kitengine_toy"
    out = tmp_path / "tree"; intake.main(TOY / "intake", out)
    rows = [l.rstrip("\n").split("\t") for l in open(out / "words.tsv", encoding="utf-8")]; ix = {h: i for i, h in enumerate(rows[0])}
    links = [r for r in rows[1:] if r[ix["60"]] != "0"]
    ba = [r for r in links if r[ix["81"]] == "1"]; ko = [r for r in links if r[ix["81"]] == "2"]; mi = [r for r in links if r[ix["81"]] == "3"]
    assert len(ba) == len(ko) == len(mi) == 6
    assert all(int(r[ix["64"]]) > int(q[ix["64"]]) for r, q in zip(ba, ko)) and all(r[ix["64"]] == "0" for r in ko)
    assert all(r[ix["97"]] == "1" for r in ba) and all(r[ix["97"]] == "4" for r in mi)
    why = [l.rstrip("\n").split("\t") for l in open(out / "sureness.tsv", encoding="utf-8")]
    assert why[0][5:9] == ["a-witness: vote", "a-witness: chance without it", "b-witness: vote", "b-witness: chance without it"] and len(why) == 19
    out2 = tmp_path / "tree2"; intake.main(TOY / "intake", out2, without=("b-witness",))
    assert open(out2 / "sureness.tsv").readline().rstrip("\n").split("\t")[5:] == ["a-witness: vote", "a-witness: chance without it", "chance", "sureness"]

def test_also_and_an_inherited_kit_brings_its_patterns(tmp_path):
    """(also ?s F): the stem is also written with another ending; a kit that inherits another takes its forms AND patterns, renumbered."""
    import json
    from lashon.kitengine import engine
    TOY = Path(__file__).parent / "kitengine_toy"
    given = tmp_path / "given"; given.mkdir()
    (given / "forms.tsv").write_text("form\tletters\n1\trlu\n2\t\n3\tzz\n", encoding="utf-8")
    (given / "patterns.tsv").write_text("pattern\tletters\n1\t[a-z]*o\n", encoding="utf-8")
    (given / "rules.lisp").write_text('; a doer ending on a stem in o that is also written bare\n(rule G1 (block 1) (if (ends ?a 1 ?s) (match ?s 1) (also ?s 2) (not (also ?s 3))) '
                                      '(then (row ?a (14 502) (97 1) (at piece))) (weight 900) (sure 1) (origin 3))\n', encoding="utf-8")
    top = tmp_path / "top"; top.mkdir(); (top / "forms.tsv").write_text("form\tletters\n1\tsa\n", encoding="utf-8")
    (top / "patterns.tsv").write_text("pattern\tletters\n1\tzzz\n", encoding="utf-8")       # its own pattern 1 must not be mistaken for the given kit's
    (top / "kit.json").write_text(json.dumps({"inherits": ["../given"]}), encoding="utf-8")
    t = engine.Text(TOY / "tree"); run = engine.Run(t, engine.Kit(top), None).run()
    got = {(t.units[i][1], sp) for i, d in run.rows.items() for (sp, vals), sups in d.items() if ("14", "502") in vals}
    assert got == {("watorlu", (5, 7))}

def test_weigh_counts_every_line(tmp_path):
    from lashon.kitengine import engine, weigh
    TOY = Path(__file__).parent / "kitengine_toy"
    class NoSource:
        w = {}; byverse = {}
    old = engine.Source; engine.Source = lambda p: NoSource()
    try: rep = weigh.main(TOY / "kit", TOY / "tree", tmp_path / "w.tsv")
    finally: engine.Source = old
    lines = (tmp_path / "w.tsv").read_text(encoding="utf-8").strip().split("\n")
    assert rep["lines"] == len(lines) - 1 and lines[0].startswith("line\tfires")
    assert any(int(l.split("\t")[1]) > 0 for l in lines[1:])

def test_intake_carries_the_joined_mark(tmp_path):
    from lashon.kitengine import intake
    TOY = Path(__file__).parent / "kitengine_toy"; src = tmp_path / "in"; src.mkdir()
    for f in ("pairs.tsv", "witnesses.json"): (src / f).write_text((TOY / "intake" / f).read_text(encoding="utf-8"), encoding="utf-8")
    L = (TOY / "intake" / "words.tsv").read_text(encoding="utf-8").strip().split("\n")
    (src / "words.tsv").write_text("\n".join([L[0] + "\tjoined"] + [l + ("\t1" if k == 1 else "\t0") for k, l in enumerate(L[1:])]) + "\n", encoding="utf-8")
    intake.main(src, tmp_path / "tree"); R = [l.split("\t") for l in (tmp_path / "tree" / "words.tsv").read_text(encoding="utf-8").strip().split("\n")]
    ix = {h: i for i, h in enumerate(R[0])}; words = [r for r in R[1:] if r[ix["1"]] == r[ix["98"]]]
    assert [r[ix["110"]] for r in words][:3] == ["0", "1", "0"]
