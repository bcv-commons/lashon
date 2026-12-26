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

def test_judge_sorts_rows_by_an_outside_table(tmp_path):
    from lashon.kitengine import judge
    def tree(name, rows):
        d = tmp_path / name; d.mkdir()
        (d / "forms.tsv").write_text("form\tletters\n1\taba\n2\tabi\n", encoding="utf-8")
        (d / "words.tsv").write_text("1\t98\t67\t64\t11\t12\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8")
        return d
    a = tree("a", [(100, 100, 1, 1, 1, 0), (200, 200, 2, 1, 3, 0)])      # aba: first person; abi: third person
    b = tree("b", [(100, 100, 1, 1, 2, 0), (200, 200, 2, 1, 0, 0)])      # aba: second person; abi: nothing
    (tmp_path / "t.tsv").write_text("aba\t11\t1\nabi\t11\t2\n", encoding="utf-8")
    alone = judge.main(a, tmp_path / "t.tsv")
    assert alone["field 11"]["the tree"] == {"right": 1, "wrong": 1}
    both = judge.main(a, tmp_path / "t.tsv", b)
    assert both["field 11"]["they differ"] == {"the first right": 1} and both["field 11"]["only the first"] == {"wrong": 1}

def test_source_layers_add_fields_to_source_words(tmp_path, monkeypatch):
    from lashon.kitengine import engine
    class Con:
        description = [("1",), ("8",)]
        def execute(self, q): return self
        def fetchall(self): return [(240001001001, 20), (240001001002, 10)]
    import duckdb
    monkeypatch.setattr(duckdb, "connect", lambda: Con())
    lay = tmp_path / "layer.tsv"; lay.write_text("1\t119\t520\n240001001001\t1\t77\n999\t2\t5\n", encoding="utf-8")
    monkeypatch.setitem(engine.SET["paths"], "source_layers", [str(lay)])
    S = engine.Source("x.parquet")
    assert S.w["240001001001"]["119"] == "1" and S.w["240001001001"]["520"] == "77" and "119" not in S.w["240001001002"]

def test_a_feature_of_the_language_decides_whether_lines_are_written(tmp_path, monkeypatch):
    import json
    from lashon.kitengine import engine, learner
    TOY = Path(__file__).parent / "kitengine_toy"
    class NoSource:
        w = {}; byverse = {}
    monkeypatch.setattr(engine, "Source", lambda p: NoSource())
    monkeypatch.setitem(learner.J, "any", {"min": 1, "hold": 0.0})
    step = '(step %s (judge any)%s (holes (?P (ending 1 1))) (count ?s) (evidence (word ?a) (ends ?a ?P ?s)) (propose (piece (block 1) (end ?P) (values (8 92)))))'
    steps = tmp_path / "steps.lisp"
    steps.write_text("(feature shown (needs (free 1)))\n(feature hidden (needs (free 1) (kept 9999)))\n" + step % ("free", "") + "\n" + step % ("kept", " (feature shown)") + "\n" + step % ("gone", " (feature hidden)") + "\n", encoding="utf-8")
    learner.main(TOY / "tree", tmp_path / "kit", stepfile=steps)
    k = json.load(open(tmp_path / "kit" / "kit.json")); text = (tmp_path / "kit" / "rules.lisp").read_text(encoding="utf-8")
    assert k["lines per step"]["gone"] > 0 and k["features of the language"]["shown"]["yes"] and not k["features of the language"]["hidden"]["yes"]
    assert "(piece kept-1" in text and "(piece free-1" in text and "(piece gone-" not in text

def test_catalog_names_what_it_asks_and_what_it_fills():
    from lashon.kitengine import engine, layers
    cat = layers.catalog(engine.DATA / "catalog.lisp"); decl = [x for x, _ in sexp.parse(open(engine.DATA / "steps.lisp", encoding="utf-8").read())]
    steps = {x[1] for x in decl if x[0] == "step"}; feats = {x[1] for x in decl if x[0] == "feature"}
    fields = {(l[1], f[1]) for l in cat if l[0] == "layer" for f in l[2:] if f[0] == "field"}
    for l in cat:
        if l[0] == "layer":
            for f in [y for y in l[2:] if y[0] == "field"]:
                assert isinstance(f[1], int) and isinstance(f[2], str) and f[3][0] in ("own", "of", "linked", "agree", "search")
        else:
            d = {y[0]: y[1:] for y in l[2:]}
            assert set(d["steps"]) <= steps and d["feature"][0] in feats and all(tuple(a) in fields for a in d.get("asks", [])) and d["fills"]

def test_layer_answers_agree_on_the_number():
    from lashon.kitengine import layers
    class Fe:
        def __init__(s, d): s.d = d
        def v(s, n): return s.d.get(n)
    class Ed:
        def __init__(s, d): s.d = d
        def f(s, n): return s.d.get(n, ())
    class Api: pass
    api = Api(); api.F = Api(); api.E = Api(); api.L = None
    api.F.stem = Fe({10: "hiphil", 20: "hophal", 30: "qal"}); api.E.a = Ed({1: (10,), 2: (10,)}); api.E.b = Ed({1: (20,), 2: (30,)})
    A = layers.Asker(api); m = {"hiphil": 1, "hophal": 1, "qal": 4}; q = ["agree", ["linked", "a", "stem"], ["linked", "b", "stem"]]
    assert A.ask(1, q, m) == ("#", 1) and A.ask(2, q, m) is None

def test_the_specific_wins_over_a_piece(tmp_path):
    """What a line says of the WHOLE word (person, number) holds against a piece of the same word that says another value: the piece row is written with sureness 0."""
    import csv
    TOY = Path(__file__).parent / "kitengine_toy"
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n1\twatorlu\n2\trlu\n", encoding="utf-8")
    (kit / "rules.lisp").write_text('; the word as a whole is a first person\n(rule A (block 1) (if (form ?a 1)) (then (row ?a (11 1) (97 1) (at whole))) (weight 900) (sure 1) (origin 1))\n'
                                    '; the ending alone looks like a third person\n(rule B (block 1) (if (ends ?a 2 ?s)) (then (row ?a (11 3) (97 1) (at piece))) (weight 900) (sure 1) (origin 1))\n', encoding="utf-8")
    t = engine.Text(TOY / "tree"); out = engine.Run(t, engine.Kit(kit), None).run().write(tmp_path / "out")
    got = {(r["11"], r["64"]) for r in csv.DictReader(open(out / "words.tsv", encoding="utf-8"), delimiter="\t", quoting=3) if r["65"] == "3" and r["11"] != "0"}
    assert got == {("1", "1"), ("3", "0")}

def test_view_cuts_by_the_tree_and_inward():
    from lashon.kitengine import view
    # a span is (sureness, weight, from, to, part of word, what it says); the whole word is never a piece
    assert view.cut("evlerde", [(1, 0, 6, 7, "3", ()), (1, 0, 3, 5, "3", (("12", "2"),)), (1, 0, 1, 7, "3", ())]) == [(1, 2, "0"), (3, 5, "3"), (6, 7, "3")]
    assert view.cut("ev", []) == [(1, 2, "0")]

def test_part_witness_votes_on_the_pairs_of_the_word_runs(tmp_path):
    import json
    from lashon.kitengine import partwitness, intake
    TOY = Path(__file__).parent / "kitengine_toy"; src = TOY / "intake"
    W = [l.split("\t") for l in (src / "words.tsv").read_text(encoding="utf-8").strip().split("\n")[1:]]
    P = [l.split("\t") for l in (src / "pairs.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]]
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(engine.DATA / "books.tsv"))[1:]}
    def uid(n, j):
        w = next(x for x in W if x[0] == n and x[3] == j); b, cv = w[1].split(" "); ch, vs = cv.split(":")
        return str((((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000 + int(j) + 1) * 100)
    p0 = P[0]; v = tmp_path / "view"; v.mkdir()      # the part runs tie the stem of the first pair's word to its source word, in all three runs
    (v / "parts.tsv").write_text("word\tfrom\tto\tpart\tsource\tkind\truns\tone\n" + f"{uid(p0[0], p0[1])}\t1\t2\t0\t{p0[3]}\tword\t3\t3\n", encoding="utf-8")
    (v / "t.ids").write_text(f"{uid(p0[0], p0[1])}:1:2:0\n", encoding="utf-8")
    rep = partwitness.main(src, v, tmp_path / "in2")
    assert rep["pairs confirmed"] == 1
    meta = json.load(open(tmp_path / "in2" / "witnesses.json")); name = engine.SET["view"]["witness"]["name"]
    assert meta["witnesses"][-1] == name and name in meta["dependent"]
    rows = [l.rstrip("\n").split("\t") for l in open(tmp_path / "in2" / "pairs.tsv", encoding="utf-8")]
    assert rows[0][-1] == name and rows[1][-1] == "1"
    assert all(r[-1] in ("", "-1") for r in rows[2:])      # the other pairs of that word or source word: against; the rest: silent
    intake.main(tmp_path / "in2", tmp_path / "tree")       # the intake takes the folder as any other
    assert name in (tmp_path / "tree" / "sureness.tsv").read_text(encoding="utf-8").split("\n")[0]

def test_part_ties_are_read_by_kind(tmp_path):
    TOY = Path(__file__).parent / "kitengine_toy"; t0 = engine.Text(TOY / "tree"); u, let = next((x[0], x[1]) for x in t0.units if len(x[1]) >= 4)
    p = tmp_path / "parts.tsv"; p.write_text("word\tfrom\tto\tpart\tsource\tkind\truns\tone\n" + f"{u}\t{len(let)}\t{len(let)}\t3\t9\twho\t0\t3\n{u}\t1\t{len(let) - 1}\t0\t8\tword\t3\t3\n", encoding="utf-8")
    t = engine.Text(TOY / "tree", parts=str(p)); run = engine.Run(t, engine.Kit(TOY / "kit"), None)
    got = list(run.solve([["part", "?a", "?P", "?g", "mark"]], {}))
    assert len(got) == 1 and got[0]["?P"] == let[-1] and got[0]["?g"] == "9"      # a piece the source token chooses in every run counts, as a mark
    assert [e["?F"] for e in run.solve([["stem-part", "?a", "?F", "?g"]], {})] == [let[:-1]]


def test_run_is_the_whole_path_in_order(tmp_path, monkeypatch):
    """One command for a language: six steps, each a process of its own, in a new folder; a failing step stops it."""
    import pytest, json
    from lashon.kitengine import run
    seen = []
    class Done:
        def __init__(self, code): self.returncode = code
    monkeypatch.setattr(run.subprocess, "run", lambda cmd, **k: (seen.append(cmd[3:]), Done(1 if cmd[3] == "view" and len(seen) > 6 else 0))[1])
    rep = run.main("IN", tmp_path / "a", options=["--without=x"])
    assert [s["step"] for s in rep["steps"]] == ["intake", "kit-1", "tree-1", "view", "kit", "tree"] and all(s["ok"] for s in rep["steps"])
    assert seen[0] == ["intake", "IN", str(tmp_path / "a" / "intake"), "--without=x"] and seen[4][-1] == f"--parts={tmp_path / 'a'}/view/parts.tsv"
    assert seen[5] == ["build", str(tmp_path / "a" / "kit"), str(tmp_path / "a" / "intake"), str(tmp_path / "a" / "tree")]
    with pytest.raises(SystemExit): run.main("IN", tmp_path / "a")                       # an existing folder is refused
    with pytest.raises(SystemExit): run.main("IN", tmp_path / "b")                       # the view fails: the run stops there
    assert [s["step"] for s in json.load(open(tmp_path / "b" / "run.json"))["steps"]] == ["intake", "kit-1", "tree-1", "view"]
    seen.clear(); rep = run.main("IN", tmp_path / "c", options=["--view=/old/view"])     # an earlier view: no aligner, the same part ties
    assert [s["step"] for s in rep["steps"]] == ["intake", "kit-1", "tree-1", "kit", "tree"] and seen[3][-1] == "--parts=/old/view/parts.tsv"
