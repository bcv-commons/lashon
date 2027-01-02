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

def test_what_is_known_of_a_form_holds_against_its_ending_even_without_a_place(tmp_path):
    """The form is known as third person, place in the word not known; its ending says first person of the subject (set aside) and second person of the owner (another thing: stays)."""
    import csv
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n1\twatorlu\n2\trlu\n", encoding="utf-8")
    line = lambda n, cond, vals, at: f"; a line\n(rule {n} (block 1) (if {cond}) (then (row ?a {vals} (97 1){at})) (weight 900) (sure 1) (origin 1))\n"
    (kit / "rules.lisp").write_text(line("A", "(form ?a 1)", "(11 3) (63 1)", "") + line("B", "(ends ?a 2 ?s)", "(11 1) (63 1)", " (at piece)") + line("C", "(ends ?a 2 ?s)", "(11 2) (63 2)", " (at piece)"), encoding="utf-8")
    out = engine.Run(engine.Text(Path(__file__).parent / "kitengine_toy" / "tree"), engine.Kit(kit), None).run().write(tmp_path / "out")
    got = {(r["11"], r["63"], r["64"]) for r in csv.DictReader(open(out / "words.tsv", encoding="utf-8"), delimiter="\t", quoting=3) if r["65"] == "3" and r["11"] != "0"}
    assert got == {("3", "1", "1"), ("1", "1", "0"), ("2", "2", "1")}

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


def test_the_clause_frame_matches_pieces_with_clauses_and_no_tie_speaks_for_itself():
    from lashon.kitengine import framewitness as F
    # two pieces of 4 and 3 words; two clauses of 4 and 3 source words (ids 7 and 9): in order by length alone
    piece = [0, 0, 0, 0, 1, 1, 1]; clause = [7, 7, 7, 7, 9, 9, 9]; f = F.Frame(piece, clause, {})
    assert [f.vote(0, 0), f.vote(5, 0), f.vote(5, 6), f.vote(1, 6)] == ["1", "0", "1", "0"]
    # three clauses, three pieces, said in another order: the lengths say one thing, sure ties of other words pull the first piece to the first two clauses
    g = F.Frame([0, 0, 0, 1, 1, 1, 2, 2, 2], [1, 1, 1, 2, 2, 2, 3, 3, 3], {}); assert g.vote(8, 0) == "-1" and g.vote(3, 0) == "0"
    h = F.Frame([0, 0, 0, 1, 1, 1, 2, 2, 2], [1, 1, 1, 2, 2, 2, 3, 3, 3], {1: [3], 2: [4]}); assert h.vote(5, 0) == "1"
    # a word is asked about without its own tie: the one tie that would pull its piece does not count for itself
    k = F.Frame([0, 0, 0, 1, 1, 1, 2, 2, 2], [1, 1, 1, 2, 2, 2, 3, 3, 3], {0: [8]}); assert k.vote(8, 0) == "-1"
    assert F.Frame([0, 0], [1, 2], {}).vote(0, 0) == "" and F.Frame([0, 1], [1, 1], {}).vote(0, 0) == ""      # one piece or one clause: nothing to say


def test_a_source_word_held_by_the_word_beside_counts_for_the_pair_and_held_far_off_against_it():
    from lashon.kitengine import wholetext as T
    v = {"wid": [1, 2, 3, 4, 5, 6], "ids": [10, 20], "src": [("a", 20), ("b", 20)], "words": [("x", "", 0)] + [("y", "", None)] * 5, "held": False}
    got = {w: [0, .3, 0] for w in v["wid"]}; p = {w: x[0] for w, x in T.weigh([v], {(w, 10): 300 for w in v["wid"]}, {1: [10]}, got, {}).items()}
    assert set(p) == {2, 3, 4, 5, 6} and p[2] > p[3] > p[4] == p[6]
    free = T.weigh([v], {(6, 10): 300}, {1: [20]}, got, {})[6]; assert free[1] == 10 and free[0] > p[6]


def test_a_free_text_is_seen_from_its_verse_lengths():
    from lashon.kitengine import onboard
    near = [{"src": ["x"] * n, "tgt": ["abcd"] * n} for n in range(8, 40)]; free = [{"src": ["x"] * n, "tgt": ["abcd"] * (n * (1 + n % 3))} for n in range(8, 40)]
    assert onboard.freeness(near) == 0 and onboard.freeness(free) > .3 and onboard.freeness([{"src": ["x"], "tgt": ["a"]}]) is None


def test_words_that_share_a_beginning_are_one_word_in_several_forms():
    """The beginning is learned from the verses alone, only from the read part; a dictionary word without steady company gets none."""
    from lashon.kitengine import beginwitness
    ends = ["a", "ek", "isto", "um", "ora", "ip", "ul", "en", "ast", "ov"]; words, source = {}, {}
    for v in range(60):
        words[str(v)] = [f"w{v}q", f"z{v}t"] + (["tamb" + ends[v // 6]] if v % 6 == 0 else []); source[str(v)] = [("lemma-1", "20")] * (v % 6 == 0) + [("lemma-2", "50")] * (v % 6 == 0) + [("lemma-3", "10")] * (v % 7 == 0)
    got = beginwitness.learn(words, source, list(words)); assert list(got) == ["lemma-1"] and "tamb".startswith(got["lemma-1"][0][:4])      # a word of grammar (class 50) is not asked for
    assert beginwitness.learn(words, source, [str(v) for v in range(20)]) == {}          # too few verses of the read part: no answer


def test_run_is_the_whole_path_in_order(tmp_path, monkeypatch):
    """One command for a language: nine steps, the database, the whole text's ties, the small words, the second words and the marks of the facts, each a process of its own, in a new folder; a failing step stops it."""
    import pytest, json
    from lashon.kitengine import run
    seen = []
    class Done:
        def __init__(self, code): self.returncode = code
    monkeypatch.setattr(run.subprocess, "run", lambda cmd, **k: (seen.append(cmd[3:]), Done(1 if cmd[3] == "view" and len(seen) > 6 else 0))[1])
    monkeypatch.setitem(run.engine.SET, "paths", {k: v for k, v in run.engine.SET["paths"].items() if k != "database"})      # a machine without the source sets: no database, and the run says so
    rep = run.main("IN", tmp_path / "a", options=["--without=x"])
    assert [s["step"] for s in rep["steps"]] == ["intake", "kit-1", "tree-1", "view", "witness", "beginnings", "intake-2", "kit", "tree", "database", "whole", "small", "second", "facts", "articles"] and all(s["ok"] for s in rep["steps"][:9]) and all("skipped" in s for s in rep["steps"][9:])
    assert seen[0] == ["intake", "IN", str(tmp_path / "a" / "intake"), "--without=x"] and seen[7][-1] == f"--parts={tmp_path / 'a'}/view/parts.tsv" and seen[4] == ["partwitness", "IN", str(tmp_path / "a" / "view"), str(tmp_path / "a" / "in-2")]
    assert seen[5] == ["beginwitness", str(tmp_path / "a" / "in-2"), str(tmp_path / "a" / "in-3")] and seen[6][1] == str(tmp_path / "a" / "in-3")
    assert seen[8] == ["build", str(tmp_path / "a" / "kit"), str(tmp_path / "a" / "intake-2"), str(tmp_path / "a" / "tree")] and seen[6][:1] + seen[6][-1:] == ["intake", "--without=x"]
    with pytest.raises(SystemExit): run.main("IN", tmp_path / "a")                       # an existing folder is refused
    with pytest.raises(SystemExit): run.main("IN", tmp_path / "b")                       # the view fails: the run stops there
    assert [s["step"] for s in json.load(open(tmp_path / "b" / "run.json"))["steps"]] == ["intake", "kit-1", "tree-1", "view"]
    seen.clear(); rep = run.main("IN", tmp_path / "c", options=["--view=/old/view"])     # an earlier view: no aligner, the same part ties
    assert [s["step"] for s in rep["steps"]] == ["intake", "kit-1", "tree-1", "witness", "beginnings", "intake-2", "kit", "tree", "database", "whole", "small", "second", "facts", "articles"] and seen[6][-1] == "--parts=/old/view/parts.tsv" and seen[3][2] == "/old/view"
    monkeypatch.setitem(run.engine.SET, "paths", dict(run.engine.SET["paths"], database={"trees": {}}))                          # with the source sets named: the database is made
    seen.clear(); rep = run.main("IN", tmp_path / "d", options=["--view=/old/view"])
    assert seen[-6] == ["database", str(tmp_path / "d")] and rep["steps"][-6] == {"step": "database", "seconds": 0, "ok": True}
    assert seen[-5] == ["wholetext", str(tmp_path / "d"), str(tmp_path / "d" / "whole"), "--into-database"] and rep["steps"][-5]["ok"]      # ... and after it more ties from the whole text
    assert seen[-4] == ["headpiece", str(tmp_path / "d"), str(tmp_path / "d" / "small"), "--into-database"] and rep["steps"][-4]["ok"]      # ... and the small words inside other words
    assert seen[-3] == ["secondword", str(tmp_path / "d"), str(tmp_path / "d" / "second"), "--into-database"] and rep["steps"][-3]["ok"]      # ... and the words that share a neighbour's tie
    assert seen[-2] == ["factmarks", str(tmp_path / "d"), str(tmp_path / "d" / "facts"), "--into-database"] and rep["steps"][-2]["ok"]      # ... and how the language shows the facts of a clause
    assert seen[-1] == ["articles", str(tmp_path / "d"), str(tmp_path / "d" / "articles"), "--into-database"] and rep["steps"][-1]["ok"]      # ... and last the ties to the article


def _tiny_tree(folder, words, rows=()):
    """An invented tree: one verse, the words in order; rows = (word number, class, part of word, from, to, kit line)."""
    h = ["1", "98", "67", "78", "79", "80", "81", "8", "40", "64", "65", "60", "100", "101", "502", "518"]; folder.mkdir()
    forms = sorted(set(words))
    with open(folder / "forms.tsv", "w", encoding="utf-8") as f: f.write("form\tletters\n" + "".join(f"{i + 1}\t{w}\n" for i, w in enumerate(forms)))
    with open(folder / "words.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(h) + "\n")
        for i, w in enumerate(words):
            u = 4000100100000 + (i + 1) * 100; f.write("\t".join(map(str, (u, u, forms.index(w) + 1, 40, 1, 1, i + 1, 0, 0, 0, 0, 0, 0, 0, 0, 0))) + "\n")
            for k, (n, cl, part, a, b, line) in enumerate((r for r in rows if r[0] == i), 1): f.write("\t".join(map(str, (u + k, u, 0, 40, 1, 1, i + 1, cl, part, 1, 3, 0, a, b, 500, line))) + "\n")
    return [str(4000100100000 + (i + 1) * 100) for i in range(len(words))]


def test_the_cutter_cuts_by_the_kit_alone(tmp_path):
    """Every cut is a row that a named line of the kit made; a word the kit says nothing about stays whole; where the kit says the
    letters belong to the stem, a cut that says nothing gives way."""
    from lashon.kitengine import view
    words = ["evde", "ev", "evlerde", "evler", "yolda", "yol", "kalem"]
    ids = _tiny_tree(tmp_path / "tree", words, [(0, 92, 3, 3, 4, "cut-ending-1"), (2, 92, 3, 6, 7, "cut-ending-1"), (2, 92, 3, 3, 5, "universal:U8"),
                                                 (3, 92, 3, 3, 5, "cut-ending-2"), (3, 92, 1, 3, 5, "ending-is-stem-1")])
    why = {}; byv = view.tokens(tmp_path / "tree", why=why); segs = {u: s for ws in byv.values() for u, let, s in ws}
    assert segs[ids[0]] == [(1, 2, "0"), (3, 4, "3")] and segs[ids[2]] == [(1, 2, "0"), (3, 5, "3"), (6, 7, "3")]
    assert segs[ids[3]] == [(1, 5, "0")]                           # 'ler' belongs to the stem here, the kit says
    assert segs[ids[4]] == [(1, 5, "0")] and segs[ids[6]] == [(1, 5, "0")]      # 'yolda' ends as 'evde' does, but no line of the kit cut it: nothing is guessed
    assert why == {(ids[0], 3): "cut-ending-1", (ids[2], 6): "cut-ending-1", (ids[2], 3): "universal:U8"}


def test_an_ending_is_cut_again_before_another_ending(tmp_path):
    """Stacked endings: the kit's own lines cut 'de' and 'ler' at the end of words; the general line of the universal kit cuts 'ler' again
    in what is left of 'evlerde', because what is before it is a written word. The rows are in the tree, with the line's name."""
    import json
    words = ["ev", "evde", "evler", "evlerde", "yol", "yollar", "kalemlerde"]; _tiny_tree(tmp_path / "tree", words)
    kit = tmp_path / "kit"; kit.mkdir(); uni = os.path.relpath(engine.DATA / "universal", kit)
    (kit / "forms.tsv").write_text("form\tletters\n1\tde\n2\tler\n", encoding="utf-8"); json.dump({"inherits": [uni]}, open(kit / "kit.json", "w"))
    (kit / "rules.lisp").write_text("\n".join(f"(piece cut-ending-{k} (block 1) (end {k}) (env (written ?s 1)) (values (8 92) (40 3)))" for k in (1, 2)) + "\n", encoding="utf-8")
    t = engine.Text(tmp_path / "tree"); r = engine.Run(t, engine.Kit(kit)).run()
    got = {(t.units[i][1], sp): sorted(str(s[0]) for s in sups) for i, d in r.rows.items() for (sp, vals), sups in d.items() if dict(vals).get("8") == "92"}
    assert got[("evde", (3, 4))] == ["cut-ending-1"] and got[("evler", (3, 5))] == ["cut-ending-2"] and got[("evlerde", (6, 7))] == ["cut-ending-1"]
    assert got[("evlerde", (3, 5))] and all(":U" in x for x in got[("evlerde", (3, 5))])            # cut again, by the universal line (and the lines that repeat it further inward)
    assert ("kalemlerde", (6, 8)) not in got and ("kalemlerde", (9, 10)) not in got                 # 'kalemler' and 'kalem' are not written: no line cuts


def test_endings_on_many_stems_become_lines_of_the_kit(tmp_path, monkeypatch):
    """What the cutter needs is learned as kit lines by a step: an ending written on enough stems that are words themselves."""
    from lashon.kitengine import engine, learner
    class NoSource:
        w = {}; byverse = {}
    monkeypatch.setattr(engine, "Source", lambda p: NoSource()); monkeypatch.setitem(learner.J, "cut-stems", {"min": 3, "hold": 0.0})
    stems = ["ev", "yol", "kalem", "deniz"]; _tiny_tree(tmp_path / "tree", stems + [s + "de" for s in stems] + ["sade", "evx"])
    step = next(x for x in open(engine.DATA / "steps.lisp", encoding="utf-8").read().split("\n\n") if "(step cut-ending " in x)
    (tmp_path / "steps.lisp").write_text(step + "\n", encoding="utf-8")
    learner.main(tmp_path / "tree", tmp_path / "kit", stepfile=tmp_path / "steps.lisp")
    text = (tmp_path / "kit" / "rules.lisp").read_text(encoding="utf-8"); forms = dict(l.split("\t") for l in (tmp_path / "kit" / "forms.tsv").read_text(encoding="utf-8").split("\n")[1:] if l)
    assert text.count("(piece cut-ending-") == 1 and "'de'" in text and "(env (written ?s 1))" in text and "(4 of 5, holds 80%)" in text and "de" in forms.values()


def _toy_onboarding(monkeypatch):
    """A text of two verses, a third text to go through, and an aligner that ties word to word in every run."""
    from lashon.kitengine import onboard as ob
    V = [{"n": n, "id": f"MAT 1:{n + 1}", "part": "read" if n == 0 else "held", "tgt": ["ab", "cd"], "src": ["grc:1", "grc:2"], "pairs": {}} for n in range(2)]
    class Run:
        def __init__(self, folder, k):
            n = len((folder / "s").read_text().split("\n")) - 1
            for side in ("forward", "reverse"): (folder / f"{k}.{side}").write_text("0-0 1-1\n" * n)
        def wait(self): return 0
    monkeypatch.setattr(ob, "local", lambda: {"closed": ["zzz"], "through": [{"name": "third-text", "parts": "-", "bridge": "-"}]})
    monkeypatch.setattr(ob, "load", lambda edition: (ob.refuse(edition), (V, {(0, 1): 1}))[1])
    monkeypatch.setattr(ob, "third", lambda parts: ({v["id"]: ["x", "y"] for v in V}, {v["id"]: [1, 2] for v in V}))
    monkeypatch.setattr(ob, "bridge_of", lambda path, places: {(0, v["id"]): {0} for v in V})      # every source word is said to be the third text's first word
    monkeypatch.setattr(ob, "names_witness", lambda bridges: ob.Names({}, {}))
    monkeypatch.setattr(ob, "greek_ids", lambda: {})
    monkeypatch.setattr(ob, "tanakh_verses", lambda edition, nt, twin=False: (None, "none"))
    monkeypatch.setattr(ob, "one_run", Run)
    return ob


def test_onboarding_writes_the_plain_files(tmp_path, monkeypatch):
    """From the verses to words.tsv, pairs.tsv, source.tsv and witnesses.json: every pair with its passes and each witness's vote."""
    import pytest, json
    ob = _toy_onboarding(monkeypatch); runs = ob.O()["runs"]
    rep = ob.main("abc_x", tmp_path / "in")
    assert rep["witnesses"] == ["third-text", "spelling-of-names"] and rep["flat"] == ["spelling-of-names"] and rep["counts"] == {"words": 4, "pairs": 4} and rep["aligner runs"] == runs
    words = [l.rstrip("\n").split("\t") for l in open(tmp_path / "in" / "words.tsv")]
    assert words[0] == ["n", "verse", "part", "j", "word", "letters", "joined"] and words[2] == ["0", "MAT 1:1", "read", "1", "cd", "2", "1"] and words[3][2] == "held"
    pairs = [l.rstrip("\n").split("\t") for l in open(tmp_path / "in" / "pairs.tsv")]
    assert pairs[0][-2:] == ["third-text", "spelling-of-names"]
    assert pairs[1] == ["0", "0", "0", "0", "0", "grc:1", "1" * (2 * runs), "3", "1", ""]          # tied in every pass and at both short lengths; confirmed through the third text; no name
    assert pairs[2][:3] == ["0", "1", "1"] and pairs[2][-2] == "-1"                                # the third text's word is steadily tied to another word: against
    assert sorted(p.name for p in (tmp_path / "in" / "aligner").iterdir()) == ["short-4", "short-6", "text", "third-text"]
    with pytest.raises(SystemExit): ob.main("abc_x", tmp_path / "in")                               # an existing folder is refused
    with pytest.raises(SystemExit): ob.main("zzz_x", tmp_path / "other")                            # a closed language is refused
    assert not (tmp_path / "other").exists()
    monkeypatch.undo(); monkeypatch.setitem(engine.SET["paths"], "onboard", {"loader": {}})
    with pytest.raises(SystemExit): ob.local()                                                      # without the list of closed languages nothing is onboarded


def test_onboarding_feeds_the_intake(tmp_path, monkeypatch):
    """The plain files are what the intake reads."""
    import csv
    from lashon.kitengine import intake
    ob = _toy_onboarding(monkeypatch); ob.main("abc_x", tmp_path / "in"); intake.main(tmp_path / "in", tmp_path / "tree")
    rows = list(csv.DictReader(open(tmp_path / "tree" / "words.tsv", encoding="utf-8"), delimiter="\t", quoting=3))
    assert sum(r["1"] == r["98"] for r in rows) == 4 and any(r["110"] == "1" for r in rows if r["1"] == r["98"])


def test_witnesses_without_the_aligner():
    """Names by their spelling, the second source's books, a related language: each answers 1, -1, 0 or nothing."""
    from lashon.kitengine import onboard as ob
    v = {"n": 0, "id": "MAT 1:1", "tgt": ["petero", "ana", "ab"]}; name = ob.O()["name_class"]
    assert ob.skeleton("Petros", source=True) == ob.skeleton("petero") == "PTr" and ob.like("PTr", "PT") == 2 / 3 and ob.letters("a\u0301b") == 2
    N = ob.Names({5: (7, name), 6: (8, 20)}, {7: ob.skeleton("Petros", source=True)})
    assert [N.vote(v, 5, j) for j in range(3)] == [1, -1, -1] and N.vote(v, 6, 0) is None
    T = ob.Tanakh({"ab": {"grc:9": 2, "grc:4": 1}, "ana": {"grc:1": 1}}, {5: 9, 6: 3})
    assert T.vote(v, 5, 2) == 1 and T.vote(v, 6, 2) == 0 and T.vote(v, 5, 1) is None
    F = ob.Family({5: "peteru"})
    assert [F.vote(v, 5, j) for j in range(3)] == [1, -1, -1] and F.vote(v, 6, 0) is None
    W = ob.Through({0: {0: {0: 3}}}, {(5, "MAT 1:1"): {0}}, 9)                                       # tied in 3 of 9 runs: enough to confirm, not enough to speak against another
    assert [W.vote(v, 5, j) for j in range(2)] == [1, 0] and W.vote(v, 6, 0) == 0


def test_database_keeps_the_word_its_rows_and_its_parts(tmp_path, monkeypatch):
    """One local database per run: the word (root), its rows (the mini tree) and its parts (one cut) are three levels; a row with a stretch
    is linked to the parts it touches, a row of the whole word or without a place belongs to the word; a part is in order and names its kit line."""
    import pytest, shutil
    duckdb = pytest.importorskip("duckdb")
    from lashon.kitengine import database, engine
    run = tmp_path / "run"; (run / "tree").mkdir(parents=True); (run / "intake").mkdir(); (run / "kit").mkdir()
    h = ["1", "98", "67", "78", "79", "80", "81", "8", "40", "60", "64", "65", "100", "101", "502", "518"]; words = ["evlerde", "ev"]
    with open(run / "tree" / "forms.tsv", "w", encoding="utf-8") as f: f.write("form\tletters\n1\tevlerde\n2\tev\n")
    rows = [(4000100100100, 4000100100100, 1, 40, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (4000100100101, 4000100100100, 0, 40, 1, 1, 1, 92, 3, 0, 1, 3, 6, 7, 500, "case-ending-1"),          # 'de', a stretch
            (4000100100102, 4000100100100, 0, 40, 1, 1, 1, 92, 3, 0, 1, 3, 3, 5, 500, "plural-ending-1"),        # 'ler', a stretch
            (4000100100103, 4000100100100, 0, 40, 1, 1, 1, 10, 0, 240001001001, 3, 1, 0, 0, 900, 0),             # a tie without a place
            (4000100100104, 4000100100100, 0, 40, 1, 1, 1, 10, 0, 0, 1, 3, 1, 7, 300, "form-class-1"),           # of the whole word
            (4000100100200, 4000100100200, 2, 40, 1, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0)]
    with open(run / "tree" / "words.tsv", "w", encoding="utf-8") as f: f.write("\t".join(h) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    with open(run / "intake" / "sureness.tsv", "w", encoding="utf-8") as f:
        f.write("row\tword\tsource\tkind\tshare of the kind\twitness-a: vote\twitness-a: chance without it\tchance\tsureness\n4000100100103\t4000100100100\t240001001001\t3,1\t900\t1\t800\t950\t3\n")
    with open(run / "kit" / "rules.lisp", "w", encoding="utf-8") as f: f.write("; case ending 'de'\n(piece case-ending-1 (block 1) (end 1) (values (14 3)) (weight 500) (seen 40))\n")
    monkeypatch.setitem(engine.SET, "paths", {k: v for k, v in engine.SET["paths"].items() if k not in ("numbers", "source_layers", "context_fabric_nodes")} | {"database": {"trees": {}}})
    database.build(run)
    con = duckdb.connect(str(run / "language.duckdb"), read_only=True); q = lambda s: con.execute(s).fetchall()
    assert q("select letters, parts, rows, live_rows_without_a_place from word order by word_id") == [("evlerde", 3, 4, 1), ("ev", 1, 0, 0)]
    assert q("select k, letters, kind, cut_by, cut_line from part where word_id = 4000100100100 order by k") == [(1, "ev", "stem", "what is left", None), (2, "ler", "after the stem", "a line of the kit", "plural-ending-1"), (3, "de", "after the stem", "a line of the kit", "case-ending-1")]
    assert q("select p.letters, pr.stands from part_row pr join part p on p.part_id = pr.part_id order by 1") == [("de", "exactly this part"), ("ler", "exactly this part")]
    assert sorted(q("select level, stands from tie")) == [("word", "no place in the word")] and q("select place, count(*) from row_place group by 1 order by 1") == [("a stretch of the word", 2), ("no place in the word", 1), ("the whole word", 1)]
    assert [r[2] for r in q("select * from tree(4000100100100)")] == ["word", "part", "part", "row", "part", "row", "row", "row"]
    assert q("select name, rows_made from line_use") == [("case-ending-1", 1)] and q("select count(*) from cf_node") == [(0,)]
    with pytest.raises(SystemExit): database.build(run)                                  # an existing file is refused


def test_an_ending_for_in_is_not_taken_for_a_case(tmp_path, monkeypatch):
    """'-do' says what the source says with a preposition and a dative noun, '-ki' is the accusative; where the preposition is a word of its own ('vo'), the ending before it says no 'in'."""
    from lashon.kitengine import engine, learner
    stems = ["".join(x) for x in zip("bdfglmnprs", "aeiouaeiou", "tskrnmlgfd")]
    def learn(name, own_word):
        class Toy: w, byverse = {}, {}; join = lambda self, units: self; verse = lambda self, g: ("40", "1", str(int(g[6:9])))
        h = ["1", "98", "67", "78", "79", "80", "81", "8", "14", "40", "64", "65", "60", "100", "101", "502", "518"]; lines, forms = [], []
        for v in range(1, 161):
            st = stems[v % 10]; a, b = v // 10 % 2, v // 20 % 2; ws = [(st + ("do", "ta")[a], 0)] + ([(("vo", "iz")[a], 1)] if own_word else []) + [(stems[v % 7] + ("ki", "mu")[b], 2), (st, None)]
            g = [str((200000000 + 40001000 + v) * 1000 + n) for n in (1, 2, 3)]; Toy.byverse["40", "1", str(v)] = g
            Toy.w.update({g[0]: {"6": str(500 + v % 10), "8": "10", "14": ("3", "2")[a]}, g[1]: {"6": ("1722", "1537")[a], "8": "50", "76": g[0]}, g[2]: {"6": str(600 + v % 7), "8": "10", "14": ("4", "2")[b]}})
            for j, (l, k) in enumerate(ws, 1):
                if l not in forms: forms.append(l)
                u = (40001000 + v) * 100000 + 100 * j; lines.append((u, u, forms.index(l) + 1, 40, 1, v, j) + (0,) * 10)
                if k is not None: lines.append((u + 1, u, 0, 40, 1, v, j, 0, 0, 0, 2, 1, g[k], 0, 0, 0, 0))
        d = tmp_path / name; d.mkdir(); (d / "forms.tsv").write_text("form\tletters\n" + "".join(f"{i}\t{l}\n" for i, l in enumerate(forms, 1)), encoding="utf-8")
        (d / "words.tsv").write_text("\t".join(h) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in lines), encoding="utf-8")
        monkeypatch.setattr(engine, "Source", lambda p: Toy())
        steps = [x for x in open(engine.DATA / "steps.lisp", encoding="utf-8").read().split("\n\n") if "(step case-ending " in x or "(step place-ending " in x]; (tmp_path / f"{name}.lisp").write_text("\n\n".join(steps) + "\n", encoding="utf-8")
        learner.main(d, tmp_path / f"{name}-kit", stepfile=tmp_path / f"{name}.lisp"); return (tmp_path / f"{name}-kit" / "rules.lisp").read_text(encoding="utf-8")
    one, two = learn("one", False), learn("two", True)
    assert "o': lexeme = 1722" in one and "a': lexeme = 1537" in one                       # 'in' and 'out of'
    assert "i': case = accusative" in one and "u': case = genitive" in one and "case = dative" not in one and "a': case" not in one
    assert "lexeme = " not in two and "i': case = accusative" in two


def test_learning_again_takes_what_does_not_read_the_part_ties(tmp_path):
    """Learn once: a learning that names an earlier kit of the same text takes the lines of every step that does not read the part ties,
    and gives the same kit, byte for byte, as learning everything again; an earlier kit of another text is refused."""
    import pytest, shutil
    from lashon.kitengine import learner
    from pathlib import Path
    TOY = Path(__file__).parent / "kitengine_toy"
    learner.main(TOY / "tree", tmp_path / "k1")
    learner.main(TOY / "tree", tmp_path / "full"); learner.main(TOY / "tree", tmp_path / "again", after=tmp_path / "k1")
    for f in ("rules.lisp", "forms.tsv"): assert (tmp_path / "again" / f).read_bytes() == (tmp_path / "full" / f).read_bytes() == (tmp_path / "k1" / f).read_bytes()
    assert learner.reads_parts(["step", "x", ["evidence", ["front-part", "?a", "?P", "?g", "closed"]]]) and not learner.reads_parts(["step", "x", ["evidence", ["tie", "?a", "?g"]]])
    shutil.copytree(TOY / "tree", tmp_path / "other")
    with pytest.raises(AssertionError): learner.main(tmp_path / "other", tmp_path / "no", after=tmp_path / "k1")


def test_translation_families_give_the_root_and_what_stands_before_it():
    """The forms surely tied to one dictionary word of the source share a root; the root is the string most specific to that family,
    and what stands before it in a form is a candidate for a piece before the stem. Words of a closed class make no family."""
    from types import SimpleNamespace as NS
    from lashon.kitengine import engine
    forms = ["nipenda", "upenda", "apenda", "tupenda", "nisoma", "usoma", "asoma", "tusoma", "nilala", "ulala", "alala", "tulala", "nina", "una", "ana", "tuna"]
    src = {str(100 + k): {"6": 7 + k // 4, "8": "20" if k < 12 else "51"} for k in range(16)}
    me = NS(_family=None, tsure={(k, str(100 + k)): 3 for k in range(16)}, s=NS(w=src), t=NS(units=[(k, f, 0, 1) for k, f in enumerate(forms)]))
    at, roots = engine.Run.family(me)
    assert roots == {"penda", "soma", "lala"}                                  # the fourth family is of a conjunction: none
    assert at["nipenda"] == [(2, "penda")] and at["apenda"] == [(1, "penda")] and at["tusoma"] == [(2, "soma")] and "nina" not in at
    assert sorted({f[:k] for f, ps in at.items() for k, _ in ps}) == ["a", "ni", "tu", "u"]


def test_a_beginning_is_cut_again_before_another_beginning(tmp_path):
    """Stacked beginnings: the kit places 'ni' + 'soma' and 'na' + 'lala' in two forms (given cuts). The general lines of the universal kit
    then cut 'ni' and, inward, 'na' off 'ninasoma', because what follows is a stem the kit places; the longest known beginning only; a
    word whose rest is no known stem stays whole, and a word whose stem the kit already places is left alone."""
    import json
    words = ["nisoma", "nalala", "ninasoma", "nibado", "nanilala", "soma"]; _tiny_tree(tmp_path / "tree", words)
    kit = tmp_path / "kit"; kit.mkdir(); uni = os.path.relpath(engine.DATA / "universal", kit)
    (kit / "forms.tsv").write_text("form\tletters\n1\tnisoma\n2\tnalala\n", encoding="utf-8"); json.dump({"inherits": [uni]}, open(kit / "kit.json", "w"))
    (kit / "rules.lisp").write_text("".join(f"(rule g{k}a (block 1) (if (form ?a {k})) (then (row ?a (8 92) (40 2) (at span 1 2))) (weight 800) (origin 4))\n"
                                            f"(rule g{k}b (block 1) (if (form ?a {k})) (then (row ?a (40 1) (at span 3 6))) (weight 800) (origin 4))\n" for k in (1, 2)), encoding="utf-8")
    t = engine.Text(tmp_path / "tree"); r = engine.Run(t, engine.Kit(kit)).run()
    got = {(t.units[i][1], sp): sorted(str(s[0]) for s in sups) for i, d in r.rows.items() for (sp, vals), sups in d.items() if dict(vals).get("40") == "2"}
    assert got[("nisoma", (1, 2))] == ["g1a"] and set(k for k in got if k[0] == "nisoma") == {("nisoma", (1, 2))}      # given, and not cut again
    assert all(":U" in x for x in got[("ninasoma", (1, 2))]) and all(":U" in x for x in got[("ninasoma", (3, 4))])  # ni, then na, before the stem 'soma'
    assert all(":U" in x for x in got[("nanilala", (1, 2))]) and ("nanilala", (3, 4)) in got
    assert not [k for k in got if k[0] in ("nibado", "soma")]                                                      # 'bado' is no stem the kit knows


def test_cuts_given_per_form_become_a_kit_of_their_own(tmp_path):
    """A table of cut forms becomes a kit of given lines (origin 4, the role of each piece in field 540); a part of the forms is kept back
    as the judge; a kit that takes the given kit in cuts the given forms as the table says, and stands without it."""
    import json, zlib
    from lashon.kitengine import given
    forms = {"nisoma": "ni=1 som=4 a=6", "analala": "a=1 na=2 lal=4 a=6", "kitabu": "ki=7 tabu=4", "wrong": "wr=1 on=4", "na": "na=11"}
    (tmp_path / "cuts.tsv").write_text("form\tpieces\n" + "".join(f"{w}\t{p}\n" for w, p in forms.items()), encoding="utf-8")
    rep = given.main(tmp_path / "cuts.tsv", tmp_path / "g", source="an invented table")
    assert rep["forms given"] == 3 and rep["forms left out (pieces do not spell the form)"] == 1 and rep["lines"]["rules"] == 9 and rep["from"] == "an invented table"
    back = given.main(tmp_path / "cuts.tsv", tmp_path / "g2", back=2)
    assert back["forms given"] + back["forms kept back as the judge"] == 3 and back["forms kept back as the judge"] == sum(zlib.crc32(w.encode()) % 2 == 0 for w in ("nisoma", "analala", "kitabu"))
    _tiny_tree(tmp_path / "tree", ["nisoma", "analala", "kitabu", "na"])
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n", encoding="utf-8"); (kit / "rules.lisp").write_text("", encoding="utf-8")
    json.dump({"inherits": ["../g"]}, open(kit / "kit.json", "w"))
    t = engine.Text(tmp_path / "tree"); r = engine.Run(t, engine.Kit(kit)).run()
    got = {(t.units[i][1], sp): dict(vals) for i, d in r.rows.items() for (sp, vals) in d if "540" in dict(vals)}
    assert got[("analala", (1, 1))] == {"8": "92", "40": "2", "540": "1"} and got[("analala", (4, 6))] == {"40": "1", "540": "4"} and got[("analala", (7, 7))]["40"] == "3"
    assert got[("kitabu", (1, 2))]["540"] == "7" and len(got) == 9
    json.dump({"inherits": []}, open(kit / "kit.json", "w")); assert not engine.Run(t, engine.Kit(kit)).run().rows


def test_the_word_template_is_learned_from_rows_with_a_role(tmp_path):
    """Given cuts name the role of each piece. From them the engine takes the pieces per role, their order and the stems, and which roles stand
    in words tied to which class of the source. A word surely tied to a verb is then split by the verb's pieces; a word tied to a noun is not
    split by them; a word with no sure tie stays whole; a given form is not split again."""
    import json
    from lashon.kitengine import given
    verbs = {f"{a}{b}{r}a": f"{a}=1 {b}=2 {r}=4 a=6" for a in ("ni", "tu", "wa") for b in ("na", "li") for r in ("som", "lal")}
    del verbs["tulisoma"], verbs["walilala"]
    (tmp_path / "cuts.tsv").write_text("".join(f"{w}\t{p}\n" for w, p in verbs.items()), encoding="utf-8"); given.main(tmp_path / "cuts.tsv", tmp_path / "g")
    words = list(verbs) + ["tulisoma", "walilala", "tunapika", "nilisoma"]; _tiny_tree(tmp_path / "tree", words)      # the last four: tied to a verb, to a noun, to a verb, to nothing
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n", encoding="utf-8"); (kit / "rules.lisp").write_text("", encoding="utf-8")
    json.dump({"inherits": ["../g", os.path.relpath(engine.DATA / "universal", kit)]}, open(kit / "kit.json", "w"))
    t = engine.Text(tmp_path / "tree"); r = engine.Run(t, engine.Kit(kit)); n = len(verbs)
    r.word_classes = lambda i: {"20"} if i < n or i in (n, n + 2) else {"10"} if i == n + 1 else set()      # the classes of the source words a word is surely tied to
    r.run()
    got = {(t.units[i][1], sp): (dict(v).get("40"), dict(v)["540"]) for i, d in r.rows.items() for (sp, v), sups in d.items() if "540" in dict(v) and any(":U1" in str(x[0]) for x in sups)}
    assert {k[1]: v for k, v in got.items() if k[0] == "tulisoma"} == {(1, 2): ("2", "1"), (3, 4): ("2", "2"), (5, 7): ("1", "4"), (8, 8): ("3", "6")}
    assert {k[1]: v for k, v in got.items() if k[0] == "tunapika"} == {(1, 2): ("2", "1"), (3, 4): ("2", "2"), (5, 7): ("1", "4"), (8, 8): ("3", "6")}      # an unseen stem after seen pieces
    assert not [k for k in got if k[0] in ("walilala", "nilisoma")] and len({k[0] for k in got}) == 2


def test_the_rust_solver_gives_the_same_kit_as_the_python_one(tmp_path, monkeypatch):
    """The Rust program is for speed only: the kit learned with it is the same, byte for byte, as with the Python solver, and each body it
    knows gets the same bindings in the same order. Left out where the program is not built."""
    import pytest
    from lashon.kitengine import fast, sexp, build, learner
    TOY = Path(__file__).parent / "kitengine_toy"
    if not fast.program(): pytest.skip("the solver program is not built (cargo build --release --manifest-path lashon/kitengine/rust/Cargo.toml)")
    learner.main(TOY / "tree", tmp_path / "rust")
    monkeypatch.setitem(engine.SET, "solver", "python"); learner.main(TOY / "tree", tmp_path / "python"); monkeypatch.setitem(engine.SET, "solver", "rust")
    for f in ("rules.lisp", "forms.tsv"): assert (tmp_path / "rust" / f).read_bytes() == (tmp_path / "python" / f).read_bytes()
    t = engine.Text(TOY / "tree"); src = engine.Source(build.SRC); run = engine.Run(t, learner.Scratch(), src); f = fast.Fast(t, src, run); known = 0
    for x, _ in sexp.parse(open(engine.DATA / "steps.lisp", encoding="utf-8").read()):
        if x[0] != "step": continue
        d = {y[0]: y[1:] for y in x[2:]}
        run.hole_len = {h[0]: (h[1][1], h[1][2]) for h in d["holes"] if isinstance(h[1], list) and h[1][0] in ("ending", "beginning", "inside")}
        bs = [b for k in ("evidence", "against") if k in d for b in ([[list(a) for a in d[k]]] if not any(a[0] == "or" for a in d[k]) else [])]
        for b, got in zip(bs, f.solve(bs)):
            if got is None: continue
            known += 1; py = list(run.solve(b, {})); assert [{k: e[k] for k in g} for g, e in zip(got, py)] == got and len(got) == len(py), x[1]
    f.close(); assert known >= 30



def test_answers_are_judged_on_the_held_part_and_written_as_the_languages_own_tree(tmp_path):
    """The second command: the questions asked of a language's database. The order of the pieces gives slots; a piece that goes with one value
    of the source answers a question; an answer that does not hold on the held chapters is taken back; the words tied under one group of the
    source that stand together are a group of the language; and no tree file holds a source id or a letter (forms.tsv alone has letters)."""
    import pytest, json
    duckdb = pytest.importorskip("duckdb")
    from lashon.kitengine import answer
    run = tmp_path / "x" / "run"; run.mkdir(parents=True); (tmp_path / "x" / "in").mkdir()
    con = duckdb.connect(str(run / "language.duckdb"))
    con.execute('create table word (word_id bigint, book int, chapter int, verse int, n int, letters varchar)'); con.execute('create table part (part_id bigint, word_id bigint, k int, "of" int, "from" int, "to" int, letters varchar, kind varchar)')
    con.execute('create table tie (word_id bigint, source_id bigint, level varchar, sure int)'); con.execute('create table s_word (ed varchar, f1 bigint, f3 bigint, f8 bigint, f12 bigint, f6 bigint)'); con.execute('create table s_group (ed varchar, f1 bigint, f3 bigint, f8 bigint)')
    con.execute('create table s_layer (layer varchar, id bigint, field varchar, value varchar)')
    con.execute("insert into s_group values ('grc_nt', 900, 0, 200)"); n = 0
    def word(verse, pieces, number, group=0):
        nonlocal n
        if pieces == ["ka"]: n += 1; con.execute("insert into word values (?,40,1,?,?,'na')", (4000100000000 + n * 100, verse, n))  # a free word without a tie before every 'ka' word
        n += 1; w = 4000100000000 + n * 100; s = 240001001000 + n; con.execute("insert into word values (?,40,1,?,?,?)", (w, verse, n, f"s{n}" + "".join(pieces)))
        at = 1
        for k, (l, kind) in enumerate([(f"s{n}", "stem")] + [(p, "after the stem") for p in pieces], 1):
            con.execute("insert into part values (?,?,?,?,?,?,?,?)", (w + k, w, k, len(pieces) + 1, at, at + len(l) - 1, l, kind)); at += len(l)
        con.execute("insert into tie values (?,?,'word',3)", (w, s)); con.execute("insert into s_word values ('grc_nt',?,?,10,?,?)", (s, group, number, n))
        if pieces == ["ka"]: con.execute("insert into s_layer values ('a-layer',?,'532','1')", (s,))                              # a layer says of these source words: carries its owner
    for i in range(15): word(1, ["la"], 1, 900 if i < 2 else 0)       # learned: 'la' on words the source calls singular; the first two under one clause
    for i in range(15): word(1, ["ka"], 2)                             #          'ka' on plural ones
    for i in range(5): word(1, ["la", "ka"], 2)                        #          and 'la' before 'ka'
    for i in range(13): word(2, ["la"], 2)                             # held: 'la' does not keep to the singular
    for i in range(13): word(2, ["ka"], 2)                             #       'ka' keeps to the plural
    con.close(); (tmp_path / "x" / "in" / "words.tsv").write_text("".join(f"w\tMAT 1:{v}\t{'held' if v == 2 else 'learned'}\t-\n" for v in (1, 2)), encoding="utf-8")
    q = tmp_path / "q.lisp"; q.write_text('''; the order of the pieces after the stem
(entry order-after (asks database) (looks after) (min 2) (ratio 90) (writes slot) (judge held-admitted))
; the order before the stem
(entry order-before (asks database) (looks before) (min 2) (ratio 90) (writes slot) (judge held-admitted))
; a piece written alike in two places
(entry split-outermost (asks database) (looks after before) (candidates 2) (min 50) (gain 20) (writes piece-in-place))
; which word forms are free words?
(entry free-words (asks database) (min 10) (share 70) (writes free-word))
; does a piece, or a free word beside the word, go with one number?
(entry number (asks source 12) (looks after before word-before word-after) (min 5) (share 60) (lift 10) (writes (category 12)))
; does a piece go with a field of a source layer?
(entry owner (asks layer 532) (looks after before) (min 5) (share 60) (lift 10) (writes (category 532)))
; a question whose query is not in the cache
(entry negative-verb (asks context-fabric "clause cx_polarity=negative" "word role=v") (looks after) (min 5) (share 40) (lift 30) (writes (category 113 2)))
; phrases and clauses
(entry groups (asks source-groups 200) (min-words 2) (tie-sure 2) (writes group) (judge together-against-chance))
''', encoding="utf-8")
    rep = answer.main(run, tmp_path / "out", cat=q, cache=tmp_path / "no-cache"); E = rep["entries"]; out = tmp_path / "out"
    rows = [l.split("\t") for l in (out / "pieces.tsv").read_text(encoding="utf-8").strip().split("\n")]
    assert [(r[0], r[1], r[3]) for r in rows[1:]] == [("after", "la", "1"), ("after", "ka", "2"), ("word-before", "na", "0"), ("word-after", "na", "0")] and E["order-after"]["slots"] == 2                    # 'la' stands before 'ka'
    assert E["number"]["pieces that answer"] == 3 and E["number"]["taken back"] == 1 and E["free-words"]["forms"] == 1
    fr = [l.split("\t") for l in open(out / "free.tsv", encoding="utf-8").read().splitlines()]       # the free word as rows that hang on the word beside it
    assert fr[0][:6] == ["1", "78", "79", "80", "76", "67"] and E["free-words"]["rows written"] == len(fr) - 1 > 0 and all(r[fr[0].index("12")] == "2" for r in fr[1:])                                              # 'la' = singular does not hold on the held part
    ans = {(a[1], a[8]) for a in (l.split("\t") for l in (out / "answers.tsv").read_text(encoding="utf-8").strip().split("\n")[1:]) if a[2] == "number"}; assert ans == {("la", "0"), ("ka", "1"), ("na", "1")}       # the free word 'na' stands before plural words, also on the held part
    head, *rows = [l.split("\t") for l in (out / "answers.tsv").read_text(encoding="utf-8").strip().split("\n")]
    assert head[-1] == "sureness" and all(r[-1] == ("2" if int(r[4]) >= 70 else "1") for r in rows)      # an answer's sureness comes from its share
    assert E["owner"]["pieces that answer"] == 1 and ("ka", "owner") in {(a[1], a[2]) for a in (l.split("\t") for l in (out / "answers.tsv").read_text(encoding="utf-8").split("\n")[1:-1])}
    assert "not asked" in E["negative-verb"]                                                                                      # no cache: the question is not asked, and says so
    g = (out / "groups.tsv").read_text(encoding="utf-8").strip().split("\n"); assert len(g) == 2 and g[1].split("\t")[:3] == ["1", "0", "200"] and E["groups"]["groups written"] == 1
    tree = (out / "tree.tsv").read_text(encoding="utf-8"); assert tree.split("\n")[0].split("\t")[:10] == ["1", "98", "78", "79", "80", "100", "101", "40", "67", "541"]
    for f in ("tree.tsv", "groups.tsv"): assert "24000100" not in (out / f).read_text(encoding="utf-8") and "la" not in (out / f).read_text(encoding="utf-8").replace("slack", "")
    assert "900" in (out / "group_ties.tsv").read_text(encoding="utf-8") and "\tla\n" in (out / "forms.tsv").read_text(encoding="utf-8")   # the tie to the source is a layer of its own
    with pytest.raises(FileExistsError): answer.main(run, tmp_path / "out", cat=q)                                               # an existing folder is refused


def test_the_answers_vote_on_pairs_as_two_more_witnesses(tmp_path):
    """answerwitness: the word's class against the source word's, and the pairs left over in a clause; a sure word is asked as if its tie were not there."""
    import duckdb, json
    from lashon.kitengine import answerwitness
    run = tmp_path / "run"; run.mkdir(); con = duckdb.connect(str(run / "language.duckdb")); w = [4000100100100, 4000100100200, 4000100100300]
    con.execute("create table word (word_id bigint, book int, chapter int, verse int, n int)"); con.executemany("insert into word values (?,40,1,1,?)", [(x, k + 1) for k, x in enumerate(w)])
    con.execute("create table tie (word_id bigint, source_id bigint, sure int)"); con.execute("insert into tie values (?, 100, 3)", (w[0],))
    con.execute("create table s_word (ed varchar, f1 bigint, f3 bigint, f8 bigint)"); con.executemany("insert into s_word values ('grc_nt', ?, 900, ?)", [(100, 10), (101, 20), (102, 10), (103, 40)])
    con.execute("create table s_group (ed varchar, f1 bigint, f3 bigint)"); con.execute("insert into s_group values ('grc_nt', 900, 0)"); con.close()
    a = tmp_path / "answers"; a.mkdir()
    (a / "words.tsv").write_text("1\t78\t79\t80\t81\t546\t64\t518\n" + "".join(f"{x}\t40\t1\t1\t{k + 1}\t{c}\t1\t\n" for k, (x, c) in enumerate(zip(w, (0, 2, 1)))), encoding="utf-8")
    (a / "groups.tsv").write_text(f"1\t3\t8\t78\t79\t80\t23\t24\t544\t545\t64\t518\n1\t0\t200\t40\t1\t1\t{w[0]}\t{w[2]}\t3\t1\t2\tgroups\n", encoding="utf-8")
    (a / "group_ties.tsv").write_text("group\tsource group\n1\t900\n", encoding="utf-8")
    i = tmp_path / "in"; i.mkdir(); (i / "words.tsv").write_text("n\tverse\tpart\tj\tword\tletters\n" + "".join(f"0\tMAT 1:1\tread\t{j}\tw{j}\t2\n" for j in range(3)), encoding="utf-8")
    pairs = [(0, 100, 10), (1, 101, 20), (1, 102, 10), (1, 100, 10), (2, 103, 40)]
    (i / "pairs.tsv").write_text("n\tj\ti\tsource\tclass\tword6\tpasses\tshort\tx\n" + "".join(f"0\t{j}\t0\t{s}\t{c}\tgrc:1\t111\t0\t1\n" for j, s, c in pairs), encoding="utf-8")
    (i / "witnesses.json").write_text(json.dumps({"witnesses": ["x"]}), encoding="utf-8")
    rep = answerwitness.main(i, a, run, tmp_path / "out"); rows = [l.rstrip("\n").split("\t") for l in open(tmp_path / "out" / "pairs.tsv", encoding="utf-8")]
    assert rows[0][-2:] == ["class-fits", "left-over-in-clause"]
    got = {(int(r[1]), int(r[3])): (r[-2], r[-1]) for r in rows[1:]}
    assert got[1, 101] == ("1", "1") and got[1, 102] == ("-1", "1")       # a word of verbs: for the verb, against the noun; both source words are left over in its clause
    assert got[1, 100] == ("-1", "-1")                                     # the noun another word is surely tied to: not among the left-overs
    assert got[0, 100] == ("", "1")                                        # the sure word, asked as if its own tie were not there
    assert got[2, 103] == ("", "-1")                                       # an article is no content word: never a left-over
    meta = json.load(open(tmp_path / "out" / "witnesses.json")); assert meta["witnesses"] == ["x", "class-fits", "left-over-in-clause"] and "class-fits" in meta["dependent"]
    assert rep["words with left-overs in their clause"] == 3


def test_the_whole_text_finds_more_ties_and_none_in_a_mixed_up_text():
    """Sure ties are fixed, the rest is sought by one number: on an invented language what is said at 90 % is right; with every verse beside the wrong source, almost nothing is said."""
    import random
    from lashon.kitengine import wholetext
    rng = random.Random(5); lex = {x: f"s{x}" for x in range(60)}; said = {}
    for lab in ("true", "twin"):
        r = random.Random(7); srcs = [[min(int(r.paretovariate(.7)) - 1, 59) for _ in range(5)] for _ in range(400)]; other = list(range(400)); r.shuffle(other); runs = []
        for seed in range(4):
            V = []
            for k, xs in enumerate(srcs):
                words = [(lex[x], "", j if lab == "true" and x % 3 == 0 else None) for j, x in enumerate(xs)]
                V.append({"src": [(x, 10) for x in (xs if lab == "true" else srcs[other[k]])], "words": words, "held": k % 10 == 0})
            T = wholetext.Text(V, seed); at = {id(v): n for n, v in enumerate(V)}; runs.append({(at[id(v)], i): p for v, i, p in T.run(6, 8)})
            assert all(v["at"][i] == w[2] for v in V for i, w in enumerate(v["words"]) if w[2] is not None)      # a sure tie is never moved
        n = ok = 0
        for (k, i), p0 in runs[0].items():
            p = [sum(g[k, i][j] for g in runs) / 4 for j in range(len(p0))]; b = max(range(len(p)), key=p.__getitem__)
            if b and p[b] >= .9: n += 1; ok += lab == "true" and srcs[k][b - 1] == srcs[k][i]
        said[lab] = (n, ok, len(runs[0]))
    assert said["true"][0] >= .5 * said["true"][2] and said["true"][1] >= .98 * said["true"][0] and said["twin"][0] <= .02 * said["twin"][2], said


def test_the_whole_texts_ties_are_written_for_open_words_only(tmp_path, monkeypatch):
    """A word with a sure tie gets no row; the rows stand in ties.tsv and, if asked, in the run's own database."""
    import duckdb
    from lashon.kitengine import wholetext
    run = tmp_path / "run"; (run / "intake-2").mkdir(parents=True); con = duckdb.connect(str(run / "language.duckdb")); ed = wholetext.SET["answers"]["source_edition"]
    con.execute("create table s_word (ed varchar, f1 bigint, f6 bigint, f8 bigint, f78 int, f79 int, f80 int, f81 int)"); con.execute("create table word (word_id bigint, letters varchar, book int, chapter int, verse int, n int)")
    con.execute("create table part (word_id bigint, k int, letters varchar, kind varchar)"); sure = ["row\tword\tsource\tchance\tsureness"]
    for v in range(1, 41):
        for i in (1, 2): con.execute("insert into s_word values (?, ?, ?, 10, 40, 1, ?, ?)", (ed, 1000 * v + i, i if i == 1 else 2 + v % 2, v, i)); con.execute("insert into word values (?, ?, 40, 1, ?, ?)", (100 * v + i, "aa" if i == 1 else "bb" if v % 2 else "cc", v, i))
        sure += [f"1\t{100 * v + 1}\t{1000 * v + 1}\t950\t3", f"1\t{100 * v + 2}\t{1000 * v + 2}\t600\t1"]
    con.close(); (run / "intake-2" / "sureness.tsv").write_text("\n".join(sure) + "\n"); monkeypatch.setitem(wholetext.W, "chains", 2)
    rep = wholetext.main(run, tmp_path / "out", into=True); rows = [l.split("\t") for l in (tmp_path / "out" / "ties.tsv").read_text().strip().split("\n")[1:]]
    assert rep["words"] == 80 and rep["with a sure tie before"] == 40 and rows and all(int(r[0]) % 100 == 2 and int(r[1]) == 10 * int(r[0]) - 18 for r in rows)
    assert duckdb.connect(str(run / "language.duckdb"), read_only=True).execute("select count(*) from tie_whole").fetchone()[0] == len(rows)


def test_the_questions_are_asked_with_the_added_ties_too():
    """The second command reads the tree's ties, and those of the whole text where the run has them."""
    import duckdb
    from lashon.kitengine import answer
    con = duckdb.connect(); con.execute("create table tie (word_id bigint, source_id bigint, via varchar, sure integer)"); con.execute("insert into tie values (1, 11, 'x', 3)")
    ask = lambda: con.execute(f"select word_id, source_id from {answer.ties(con)} where sure >= 2 order by 1").fetchall()
    assert ask() == [(1, 11)]
    con.execute("create table tie_whole (word_id bigint, source_id bigint, intake integer, whole integer, chance integer, sure integer, held integer)"); con.execute("insert into tie_whole values (2, 12, 1, 1, 900, 2, 0), (3, 13, 1, 1, 600, 1, 0)")
    assert ask() == [(1, 11), (2, 12)]


def test_a_real_ending_saves_bits_and_the_last_letters_of_stems_do_not():
    """pieceworth: an ending that leaves a stem its dictionary word has elsewhere is worth cutting; letters that belong to the stem are not; held words are not looked at."""
    import duckdb
    from lashon.kitengine import pieceworth
    con = duckdb.connect(); con.execute("create table part (word_id bigint, k int, letters varchar, kind varchar)"); con.execute("create table tie (word_id bigint, source_id bigint, sure int)"); con.execute("create table s_word (f1 bigint, f6 bigint, f8 bigint)"); n = 0
    def word(lex, stem, end=None):
        nonlocal n
        n += 1; con.execute("insert into part values (?, 1, ?, 'stem')", (n, stem)); con.execute("insert into tie values (?, ?, 3)", (n, n)); con.execute("insert into s_word values (?, ?, 10)", (n, lex))
        if end: con.execute("insert into part values (?, 2, ?, 'after the stem')", (n, end))
    for x in range(30):
        stem = "".join("bdfgklmnprstvz"[(x * k + k) % 14] + "aeiou"[(x + k) % 5] for k in (1, 3, 5))
        word(x, stem); word(x, stem); word(x, stem, "ler")                                    # the bare stem and the stem with a real ending
        if x < 6: word(100 + x, stem[::-1], "t"); word(100 + x, stem[::-1], "t")              # always written with its last letter: 't' is no ending
    got = pieceworth.worth(con, [10]); assert got["after", "ler"][0] == 30 and got["after", "ler"][1] > 3 and got["after", "t"][0] == 12 and got["after", "t"][1] < 0
    assert ("after", "t") not in pieceworth.worth(con, [10], held=lambda w: w in {r[0] for r in con.execute("select word_id from part where letters = 't'").fetchall()})


def test_a_small_source_word_is_found_joined_behind_its_heads_word():
    """'to' (8) hangs on nouns (10) and is written '-kur' behind the word; '-ju' stands behind any word."""
    from lashon.kitengine import headpiece as P
    source, tied, word, joined = {}, {}, {}, {}
    for n in range(120):
        v = 1000 * (n + 1); w = 100000 * (n + 1); lx = 100 + n // 2 % 10; source[v] = (lx, 10, 0); word[w] = "bdfgklmnpr"[lx - 100] + "alo"; tied[v] = {w}; tail = ["ju"] if n % 3 == 0 else []
        if n % 2: source[v + 1] = (8, 50, v); tail = ["kur"] + tail
        for k, l in enumerate(tail): word[w + 100 * (k + 1)] = l; joined.setdefault(w, []).append(w + 100 * (k + 1))
    T, kept = P.ties(source, tied, word, joined=joined); assert set(kept) == {8} and [p for p in kept[8]] == [("after", "kur")]
    assert len(T) == 60 and all(word[w] == "kur" and w - 100 in tied[source[i][2]] and g == 2 for i, w, _, _, g in T)       # the tie goes to the joined word itself
    assert P.ties(source, tied, word) == ([], {})                                                          # without hyphens nothing is found, and nothing changes
    tied[1] = {T[0][1]}; assert len(P.ties(source, tied, word, joined=joined)[0]) == 59                     # a joined word with a sure tie of its own keeps to it


def test_a_word_that_keeps_to_one_tie_beside_it_is_its_second_word():
    """'ma' stands beside the word tied to verb 100 and nowhere else; 'ti' stands beside every verb."""
    from lashon.kitengine import secondword as P
    verses, source, tied, likely, n = {}, {}, {}, {}, 0
    def verse(lx, *letters):       # the first word is surely tied to a verb of its own
        nonlocal n
        n += 1; v = 40001000 + n; ws = [(v * 100000 + 100 * (j + 1), l) for j, l in enumerate(letters)]; verses[v] = ws; source[n] = (lx, 20); tied[ws[0][0]] = {n}; return v, ws, n
    for x in range(12): verse(100, "kar", "ma", "ti")
    for x in range(60): verse(200 + x % 5, f"b{x % 5}", "ti")
    here = lambda T: {w: (s, g) for w, s, *_, g in T}
    T = here(P.ties(verses, source, tied, likely)); first = [ws for ws in verses.values() if ws[1][1] == "ma"]
    assert all(T[ws[1][0]] == (tied[ws[0][0]].copy().pop(), 1) for ws in first) and len(T) == 12               # beside, no tie of its own: likely; 'ti' none
    likely[first[0][1][0]] = {1}; likely[first[1][1][0]] = {99}; T = here(P.ties(verses, source, tied, likely))
    assert T[first[0][1][0]] == (1, 2) and first[1][1][0] not in T                                             # its likely tie says the same: sure; says another: none
    v, ws, s = verse(100, "kar", "xo", "ma"); assert ws[2][0] not in here(P.ties(verses, source, tied, likely))   # two places off and no tie of its own: none
    likely[ws[2][0]] = {s}; assert here(P.ties(verses, source, tied, likely))[ws[2][0]] == (s, 2)
    assert P.ties(verses, source, tied, likely, held=set(verses)) == []                                        # nothing is learned from held-back verses
    T = here(P.ties(verses, source, tied, likely, held={v})); assert T[ws[2][0]] == (s, 2)                     # but they get ties
    few = {v: ws for v, ws in verses.items() if v < 40001005}; assert P.ties(few, source, tied, {}) == []      # four places, the place itself left out: too few


def test_a_helper_word_goes_with_the_class_beside_it():
    """'da' stands before verbs of every kind and is never tied; 'og' stands anywhere; 'ti' is tied elsewhere."""
    from lashon.kitengine import secondword as P
    verses, source, tied, piece, n = {}, {}, {}, {}, 0
    def verse(*ws):                 # (letters, class of the source word it is tied to, or 0)
        nonlocal n
        v = 40001000 + len(verses) + 1; verses[v] = [(v * 100000 + 100 * (j + 1), l) for j, (l, _) in enumerate(ws)]
        for (w, l), (_, c) in zip(verses[v], ws):
            piece[w] = 0
            if c: n += 1; source[n] = (n % 50 + 1000 * c, c); tied[w] = {n}
        return [w for w, _ in verses[v]]
    A = [verse(("da", 0), (f"v{x % 9}", 20), ("og", 0), (f"n{x % 7}", 10), (f"x{x}", 0), (f"y{x}", 0), ("ti", 20 if x % 2 else 0)) for x in range(60)]
    T = P.helpers(verses, piece, source, tied, {}); got = {w: s for w, s, *_ in T}
    assert all(got[a[0]] == min(tied[a[1]]) for a in A) and not any(a[6] in got for a in A)                    # with its verb, whatever verb; a form that is tied elsewhere: none
    assert A[0][0] not in {w for w, *_ in P.helpers(verses, piece, source, tied, {A[0][0]: {999}})}            # its own likely tie names another source word: none
    piece[A[1][1]] = 1; assert A[1][0] not in {w for w, *_ in P.helpers(verses, piece, source, tied, {})}      # not across a mark
    assert P.helpers(verses, piece, source, tied, {}, held=set(verses)) == []


def test_a_left_over_word_for_be_goes_to_the_left_over_be():
    """'zi' is the text's word for the dictionary word 1510; beside a tied verb it is a helper verb."""
    from lashon.kitengine import secondword as P
    verses, source, tied = {}, {}, {}
    def verse(ws, bes, ties=()):    # the words; how many 'be' the source has; (place in the verse, dictionary word, class) tied
        v = 40001000 + len(verses) + 1; verses[v] = [(v * 100000 + 100 * (j + 1), l) for j, l in enumerate(ws)]; k = (200000000 + v) * 1000; n = 0
        for j, lex, cl in ties: n += 1; source[k + n] = (lex, cl); tied[verses[v][j][0]] = {k + n}
        B = [k + n + 1 + x for x in range(bes)]; source.update({b: (1510, 20) for b in B}); return [w for w, _ in verses[v]], B
    for x in range(6): verse(("ka", "zi", f"n{x}"), 0, [(1, 1510, 20)])
    a, A = verse(("ka", "zi", "mo"), 1); b, B = verse(("zi", "mo", "ka", "zi"), 2); c, _ = verse(("ka", "zi", "va"), 1, [(2, 77, 20)]); d, _ = verse(("ka", "mo"), 1)
    at = {s: (s // 1000 - 200000000, s % 1000) for s in source}
    got = {w: (s, g) for w, s, _, _, _, g in P.left_over(verses, source, tied, {}, at)}
    assert got == {a[1]: (A[0], 1), b[0]: (B[0], 1), b[3]: (B[1], 1)}                 # one to one; two to two in order; not beside a verb; none where the word is missing
    assert P.left_over(verses, source, tied, {}, at, held=set(verses)) == []


def test_an_open_preposition_goes_to_the_preposition_word_beside_its_noun():
    """'ta' stands before its noun; it is tied to a preposition in six verses and open in the others."""
    from lashon.kitengine import secondword as P
    verses, source, tied, hangs = {}, {}, {}, {}; R = P.H["beside_head"]["preposition"]
    def verse(ws, noun, prep_at=None):         # noun: place of the noun's word; prep_at: place of the word tied to its preposition
        v = 40001000 + len(verses) + 1; verses[v] = [(v * 100000 + 100 * (j + 1), l) for j, l in enumerate(ws)]; p, n = (200000000 + v) * 1000 + 1, (200000000 + v) * 1000 + 2
        source[p] = (1722, 50); source[n] = (900 + v % 7, 10); hangs[p] = n; tied[verses[v][noun][0]] = {n}
        if prep_at is not None: tied[verses[v][prep_at][0]] = {p}
        return [w for w, _ in verses[v]], p
    for x in range(6): verse(("ta", f"n{x}", "mo"), 1, 0)
    a, pa = verse(("mo", "ta", "n1"), 2); b, pb = verse(("ta", "mo", "n2"), 2); c, _ = verse(("n3", "ta", "mo"), 0); d, _ = verse(("mo", "n4"), 1); e, _ = verse(("ta", "n5", "ta"), 1)
    got = {w: (s, g) for w, s, _, _, _, g in P.beside_head(verses, source, hangs, tied, {}, R)}
    assert got == {a[1]: (pa, 2), b[0]: (pb, 1)}                                         # beside: sure; two places off: likely; on the other side, a word that is no preposition, two candidates: none
    assert P.beside_head(verses, source, hangs, tied, {}, R, taken={pa, pb}) == [] and P.beside_head(verses, source, hangs, tied, {}, R, held=set(verses)) == []


def test_the_alignment_file_answers_for_every_word():
    """Three words, a number and a word the format cuts in two; one source word is surely tied, one only likely, one to nobody."""
    from lashon.kitengine import alignment as A
    index = {"MRK": {"MRK 1:1": {"tokens": [["1", "10", 1, 0], ["2", "20", 1, 2], ["3", "30", 0, 3]], "unit_token": [0, 0, 1, 2]}}}
    at = {1: ("MRK 1:1", 0, 0), 2: ("MRK 1:1", 2, 1), 3: ("MRK 1:1", 3, 2)}
    words = {"MRK 1:1": [(11, "l'aba"), (12, "ko"), (13, "ru")], "MRK 1:2": [(21, "xx")]}; tokens = {"MRK 1:1": ["l", "aba", "7", "ko", "ru"], "MRK 1:2": ["yy"]}
    strings, answers, n = A.build(words, tokens, {11: {1: (3, "t")}, 12: {2: (2, "w")}}, index, at)
    assert strings == {"MRK 1:1": "0:0-1"}                                               # only the sure link, with both halves of the word
    assert answers["MRK 1:1"] == {"links": [[0, "0-1", 3, "t"], [2, "3", 2, "w"]], "words": "ll-mo", "source open": [2]}
    assert (n["words sure"], n["words likely"], n["words open"], n["numbers and signs"], n["verses that do not fit the text"], n["source words open"]) == (2, 1, 1, 1, 1, 1)
    assert A.over({11: {1: (3, "t"), 2: (3, "t")}, 12: {2: (2, "w"), 3: (3, "t")}}, {1: ["x"], 2: ["x", "y"]}, {(11, 1), (12, 2)}) == {11: {"x": (3, "b"), "y": (2, "b")}, 12: {"x": (1, "b"), "y": (1, "b")}}      # over the source word: sure only when found directly too
    w = lambda s, lx, c, *ps: (s, str(s), lx, 1, [[k, t, f"{s}{i + 1}"] for i, (k, t) in enumerate(ps)], c)
    I, U, at = A.number({("MRK", 1, 1): [w(1, "5", 1, ("preverb", "a"), ("fused", "b")), w(2, "7", 0, ("stem", "c"), ("ending", "d")), w(3, "7", 0, ("stem", "e"))]})
    assert I["MRK"]["MRK 1:1"] == {"tokens": [["1", "5", 1, 1], ["2+3", "7", 1, 2]], "unit_token": [0, 0, 1, 1]} and at[3] == ("MRK 1:1", 2, 1)
    assert U["MRK"]["MRK 1:1"] == [["preverb", "a"], ["fused", "b"], ["stem", "c e", "21+31"], ["ending", "d", "22"]]
    ends = A.endings(I, U, at); assert ends == {2: 3, 3: 3}                              # the ending has a unit of its own
    _, answers, n = A.build({"MRK 1:1": [(11, "we"), (12, "go")]}, {"MRK 1:1": ["we", "go"]}, {11: {2: (3, "e")}, 12: {2: (3, "t")}}, I, at, ends)
    assert answers["MRK 1:1"] == {"links": [[2, "1", 3, "t"], [3, "0", 3, "e"]], "words": "ll", "source open": [0]} and A.over({11: {2: (3, "e")}}, {2: ["x"]}, set()) == {}
    assert A.across(["\u02bcab", "c"], ["a", "bc"]) == {0: [0, 1], 1: [1]} and A.span([4, 5, 6]) == "4-6" and A.span([1, 4]) == "1,4"


def test_an_open_pronoun_goes_to_its_own_word_beside_its_head():
    """'mi' is the word for one pronoun, 'tu' for another; sure only when the word's own likely tie says the same."""
    from lashon.kitengine import secondword as P
    verses, source, tied, hangs, R = {}, {}, {}, {}, P.H["beside_head"]["pronoun"]
    def verse(form, lex, known):
        v = 40001000 + len(verses) + 1; verses[v] = [(v * 100000 + 100 * (j + 1), l) for j, l in enumerate((f"n{v}", form))]; p, n = (200000000 + v) * 1000 + 1, (200000000 + v) * 1000 + 2
        source[p] = (lex, 12); source[n] = (900, 10); hangs[p] = n; tied[verses[v][0][0]] = {n}
        if known: tied[verses[v][1][0]] = {p}
        return verses[v][1][0], p
    for _ in range(6): verse("mi", 846, True); verse("tu", 4771, True)
    (a, pa), (b, pb), (c, pc), (d, pd) = verse("mi", 846, False), verse("mi", 846, False), verse("tu", 846, False), verse("mi", 846, False)
    got = {w: (s, g) for w, s, _, _, _, g in P.beside_head(verses, source, hangs, tied, {a: {pa}, d: {999}}, R)}
    assert got == {a: (pa, 2), b: (pb, 1)}                                               # the same likely tie: sure; no tie yet: likely; the word of another pronoun, a likely tie to something else: none


def test_a_pronoun_word_goes_to_the_ending_of_its_verb():
    """'si' is the word for "we"; where the source has only a verb in the first person plural beside it, it answers that ending."""
    from lashon.kitengine import secondword as P
    verses, marks, tied = {}, {}, {}
    def verse(ws, verb, person=(1, 2), pron=None, free=False):      # verb, pron: places of the words tied to them; free: the verse has a pronoun nobody is tied to
        v = 40001000 + len(verses) + 1; verses[v] = [(v * 100000 + 100 * (j + 1), l) for j, l in enumerate(ws)]; b, p = (200000000 + v) * 1000 + 1, (200000000 + v) * 1000 + 2
        marks[b] = (20, *person); tied[verses[v][verb][0]] = {b}
        if pron is not None or free: marks[p] = (12, 1, 2)
        if pron is not None: tied[verses[v][pron][0]] = {p}
        return [w for w, _ in verses[v]], b
    for x in range(6): verse(("si", f"v{x}", "mo"), 1, pron=0)
    (a, va), (b, _), (c, _), (d, vd), (e, ve) = verse(("si", "v1"), 1), verse(("si", "v1"), 1, person=(3, 1)), verse(("si", "v1"), 1, free=True), verse(("si", "mo", "mo", "v2"), 3), verse(("v3", "si"), 0)
    for x in range(3): verse(("si", f"v{x}"), 1)
    got = {w: (s, g) for w, s, _, _, _, g in P.subject(verses, marks, tied, lambda w: w not in tied, set().union(*tied.values()), {s: (s // 1000 - 200000000, s % 1000) for s in marks})}
    assert got[a[0]] == (va, 2) and got[d[0]] == (vd, 1) and got[e[1]] == (ve, 1) and b[0] not in got and c[0] not in got      # beside: sure; three off, or on the other side: likely; another person, a free pronoun: none
    R = {**P.H["subject"], "persons": [], "persons_likely": P.H["subject"]["persons"]}      # the same persons, now of the less certain sort: the nearest as likely, the others not at all
    low = {w: g for w, _, _, _, _, g in P.subject(verses, marks, tied, lambda w: w not in tied, set().union(*tied.values()), {s: (s // 1000 - 200000000, s % 1000) for s in marks}, R=R)}
    assert low[a[0]] == 1 and d[0] not in low and e[1] not in low

def test_the_second_source_is_laid_over_the_first():
    """Blocks go into blocks, a value takes the place of a value; the first source's settings stay where the second says nothing."""
    from lashon.kitengine import engine
    a = {"x": {"p": 1, "q": 2}, "y": [1, 2], "z": 5}; b = {"x": {"q": 3}, "y": [7]}
    assert engine.over(a, b) == {"x": {"p": 1, "q": 3}, "y": [7], "z": 5} and b == {"x": {"q": 3}, "y": [7]}
    for k in engine.SET["sources"].values(): assert k["answers"]["source_edition"] and set(k["intake"]["witness_fields"].values()) <= set(k["local_fields"])

def test_the_old_translation_stands_under_the_verses_of_the_text():
    """Its words go where the source words they are tied to stand; one without a tie goes with the word before it."""
    from lashon.kitengine import secondsource as S
    at = {11: (1, 1, 1), 12: (1, 1, 1), 21: (1, 1, 2)}; old = [(1, "x:5"), (2, "x:6"), (3, "x:7"), (4, "x:8")]
    lines, bridge, says = S.old_verses(old, {1: [11], 2: [], 3: [12, 11], 4: [21]}, at)
    assert lines == {(1, 1, 1): ["x:5", "x:6", "x:7"], (1, 1, 2): ["x:8"]} and bridge == {(11, (1, 1, 1)): {0, 2}, (12, (1, 1, 1)): {2}, (21, (1, 1, 2)): {0}}
    assert says == {11: "x:5", 12: "x:7", 21: "x:8"}
    assert S.key("PSA 3:1") == (19, 3, 1) and S.V_id((19, 3, 1)) == "PSA 3:1"

def test_a_tree_may_say_its_verses_itself(tmp_path):
    """Fields 78 to 80 hold against the number inside the id, and are no values of the word."""
    import json, duckdb, pyarrow as pa, pyarrow.parquet as pq
    from lashon.kitengine import engine, secondsource as S
    (tmp_path / "tree").mkdir(); ids = [1190030010011, 1190030020011, 1190030020012]
    pq.write_table(pa.table({"1": ids, "6": [5, 6, 7], "8": [10, 20, 12]}), tmp_path / "tree" / "words.parquet")
    (tmp_path / "n").mkdir(); (tmp_path / "n" / "eng.json").write_text(json.dumps({"map": {"PSA 3:1": "PSA 3:title", "PSA 3:2": "PSA 3:1"}, "words": {}}))
    assert S.modern_verses(tmp_path / "tree", tmp_path / "n", tmp_path / "out") == {"words": 3, "verses": 2}
    new, old = engine.Source(tmp_path / "out" / "words.parquet"), engine.Source(tmp_path / "tree" / "words.parquet")
    assert new.byverse["19", "3", "1"] == ["1190030020011", "1190030020012"] and new.verse("1190030010011") == ("19", "3", "0") and new.w["1190030020011"] == old.w["1190030020011"]
    assert old.verse("1190030020011") == ("19", "3", "2")

def test_the_numbering_of_a_book_is_measured():
    """The verse lengths say whose numbers a text follows; without a clear gain the first numbering holds; a verse the text lacks is taken with the one before it."""
    from lashon.kitengine import secondsource as S
    size = [4, 30, 10, 22, 7, 40]; source = {(19, 3, v + 1): n for v, n in enumerate(size)}; maps = {"org": {}, "eng": {"PSA 3:1": "PSA 3:title", **{f"PSA 3:{v}": f"PSA 3:{v - 1}" for v in range(2, 7)}}}
    eng = {(19, 3, v): 2 * n for v, n in enumerate(size) if v}; org = {k: 2 * n for k, n in source.items()}; joined = {k: n for k, n in org.items() if k[2] < 6}; joined[19, 3, 5] += org[19, 3, 6]
    assert S.numbering(eng, source, maps) == {} and S.numbering(org, source, maps) == S.numbering(joined, source, maps) == {"PSA": "org"}
    assert S.numbered((19, 3, 1), maps["eng"]) == (19, 3, 0) and S.numbered((19, 3, 1), {}) == (19, 3, 1)

def test_the_alignment_file_where_the_text_numbers_verses_otherwise():
    """The index keeps the source's numbers; the places count in the text's verse, a title has none, and a link into another verse says so."""
    from lashon.kitengine import alignment as A
    unit = lambda s: (s, str(s), str(s), 1, [["stem", "x", f"{s}1"]], 0)
    I, U, at = A.number({("PSA", 3, 1): [unit(1)], ("PSA", 3, 2): [unit(2), unit(3)], ("PSA", 3, 3): [unit(4)]})
    of = {1: "PSA 3:title", 2: "PSA 3:1", 3: "PSA 3:1", 4: "PSA 3:2"}; moved = A.homes(at, of)
    assert moved == {"PSA 3:1": "PSA 3:title", "PSA 3:2": "PSA 3:1", "PSA 3:3": "PSA 3:2"}
    words = {"PSA 3:1": [(10, "aa"), (20, "bb"), (30, "cc")], "PSA 3:2": [(40, "dd")]}; tokens = {v: [x for _, x in ws] for v, ws in words.items()}
    L = {10: {3: (3, "t")}, 20: {2: (2, "w")}, 30: {4: (3, "t")}}
    strings, answers, n = A.build(words, tokens, L, I, at, {}, moved)
    assert strings["PSA 3:2"] == "1:0" and strings["PSA 3:3"] == "" and "PSA 3:1" not in strings
    assert answers["PSA 3:2"]["words"] == "lml" and answers["PSA 3:2"]["verse"] == "PSA 3:1" and answers["PSA 3:2"]["links"] == [[0, "1", 2, "w"], [1, "0", 3, "t"]]
    assert answers["PSA 3:3"]["links"] == [[0, "2", 3, "t", "PSA 3:1"]] and answers["PSA 3:3"]["words"] == "o"
    assert n["words sure"] == 2 and n["words likely"] == 1 and n["words open"] == 1

def test_psalm_titles_inside_the_first_verse(monkeypatch):
    """Decided once for an edition: joined where most first verses are long enough for the title too, never for a few of them."""
    from lashon.kitengine import engine
    monkeypatch.setitem(engine.SET, "merged_verses", 1)
    source = {(19, c, v): 10 for c in range(1, 6) for v in range(4)}; plain = {(19, c, v): 10 for c in range(1, 6) for v in range(1, 4)}
    inside = {k: 20 if k[2] == 1 and k[1] < 5 else n for k, n in plain.items()}; few = {k: 20 if k[1:] == (2, 1) else n for k, n in plain.items()}
    assert engine.titles_inside(inside, source) == {(19, c, 0) for c in range(1, 6)} and engine.titles_inside(plain, source) == engine.titles_inside(few, source) == set()
    assert engine.merged(inside, source) == {(19, c, 1): [(19, c, 0)] for c in range(1, 6)} and engine.merged(few, source) == {}

def test_numbers_printed_in_digits_find_their_source_words():
    """By the exact value: a run of number words is read with its hundreds and thousands, each word is used once, and an unmatched number stays unmatched."""
    from lashon.kitengine import numerals as N
    assert 130 in N.readings([30, 100]) and 105 in N.readings([5, 100]) and 500 in N.readings([5, 100]) and 46500 in N.readings([6, 40, 1000, 5, 100]) and 54400 in N.readings([4, 50, 1000, 4, 100])
    ws = [(0, 5, "a"), (1, 100, "b"), (20, 7, "c")]
    assert N.answered([105, 7], ws) == [(105, ["a", "b"]), (7, ["c"])] and N.answered([12], ws) == [] and N.answered([7, 7], ws) == [(7, ["c"])]
    assert N.answered([12], [(0, 5, "a"), (9, 7, "b")]) == []       # too far apart for one number
    text = "ab 46,500 cd (Xyz. 1:10, Q. 11:3) ef 3:16 12"; cut = lambda s: [w for w in __import__("re").findall(r"[A-Za-z]+", s)]
    assert N.printed(text) == [46500, 12] and [cut(text)[p] for p in sorted(N.notes(text, cut))] == ["Xyz", "Q"]
    for s in ("grc", "hbo"): assert 7 in N.values(s).values()

def test_the_alignment_file_sets_references_and_digits_aside():
    """A word of a printed reference is marked and answers nothing; an open source word answered by digits is open no more, one with a tie keeps it."""
    from lashon.kitengine import alignment as A
    unit = lambda s: (s, str(s), str(s), 1, [["stem", "x", f"{s}1"]], 0); v = "MAT 1:1"
    I, U, at = A.number({("MAT", 1, 1): [unit(1), unit(2), unit(3)]}); words = {v: [(10, "aa"), (20, "bb")]}; tokens = {v: ["aa", "bb"]}
    strings, answers, n = A.build(words, tokens, {10: {1: (3, "t")}, 20: {2: (3, "t")}}, I, at, {}, {}, {v: {1}}, {v: [[12, [1]], [5, [0]]]})
    assert answers[v]["words"] == "lr" and answers[v]["digits"] == [[12, [1]]] and answers[v]["source open"] == [2] and strings[v] == "0:0"
    assert n["links from a printed reference, left out"] == n["words of a printed reference"] == n["source words in digits"] == 1

def test_a_changed_form_finds_the_word_its_family_is_tied_to():
    """Forms of one beginning tied to 7; another form of it: sure where it agrees with its likely tie, likely where it has none; left alone against another tie, beside a taken word, between two of the same."""
    from lashon.kitengine import secondword as P
    R = {"classes": [20], "letters": 4, "min_ties": 4, "sure": .9, "likely": .4}
    verses = {v: [(v * 100, l)] for v, l in enumerate(("walked", "walked", "walker", "walker", "walking", "walkst", "walkt", "walken", "walkin", "talk"), 1)}
    source = {v * 10: (7, 20) for v in verses}; source[91] = (7, 20); places = {s: (s // 10, 1) for s in source}
    sure = {v * 100: {v * 10} for v in (1, 2, 3, 4)}; likely = {500: {50}, 700: {99}}
    got = {w: (s, g) for w, s, _, _, _, g in P.forms(verses, source, sure, likely, places, R=R)}
    assert got == {500: (50, 2), 600: (60, 1), 800: (80, 1)}
    assert 600 not in {x[0] for x in P.forms(verses, source, {**sure, 601: {60}}, likely, places, R=R)}      # somebody answers it
    assert P.forms(verses, source, sure, likely, places, R={**R, "min_ties": 5}) == []

def test_a_word_that_never_stands_alone_shares_its_neighbours_tie():
    """A name of three words, only the last one tied: the run fills up from there; a word that also stands elsewhere, or has a likely tie, is left."""
    from lashon.kitengine import secondword as P
    R = {"min_places": 4, "share": .8, "rounds": 4}
    verses = {v: [(v * 100 + j, l) for j, l in enumerate(("free", "G", "H", "V") if v < 6 else ("free", "x"))] for v in range(1, 12)}
    sure = {v * 100 + 3: {v * 10} for v in range(1, 6)}; got = {w: (s, g) for w, s, _, _, _, g in P.runs(verses, sure, {201: {99}}, R=R)}
    assert got == {v * 100 + j: (v * 10, 1) for v in range(1, 6) for j in (1, 2) if (v, j) != (2, 1)}
    assert P.runs(verses, sure, {}, R={**R, "min_places": 6}) == []

def test_a_joining_word_is_found_by_its_place():
    """The source word stands in every verse; the open word goes to the one right before the source place of its right neighbour, never to a taken one."""
    from lashon.kitengine import secondword as P
    R = {"words": ["9"], "class": 51, "min_ties": 3, "share": .8, "fill": .5, "right": 2, "left": 3, "gap": 8}
    verses, source, places, sure = {}, {}, {}, {}
    for v in range(1, 7):                 # source: 9 a 9 b ; text: ve A ve B, both tied to a and b
        for k, (lx, cl) in enumerate(((9, 51), (100, 10), (9, 51), (101, 10)), 1): source[v * 10 + k] = (lx, cl); places[v * 10 + k] = (v, k)
        verses[v] = [(v * 100 + j, l) for j, l in enumerate(("ve", "A", "ve", "B"))]; sure[v * 100 + 1] = {v * 10 + 2}; sure[v * 100 + 3] = {v * 10 + 4}
    for v in (1, 2): sure[v * 100] = {v * 10 + 1}; sure[v * 100 + 2] = {v * 10 + 3}      # tied by the search in two verses
    got = {w: s for w, s, *_, g in P.joiners(verses, source, sure, {}, places, R=R) if g == 2}
    assert got == {x: y for v in (3, 4, 5, 6) for x, y in ((v * 100, v * 10 + 1), (v * 100 + 2, v * 10 + 3))}
    sure[301] = {34}; sure[303] = {32}; crossed = {w: s for w, s, *_ in P.joiners(verses, source, sure, {}, places, R=R)}; assert 302 not in crossed      # its left neighbour stands behind that place
    assert P.joiners(verses, source, sure, {}, places, R={**R, "min_ties": 5}) == []
    odd = {v: [(v * 100, "ve"), (v * 100 + 1, "x")] for v in range(20, 40)}; assert P.joiners({**verses, **odd}, source, sure, {}, places, R=R) == []      # most open places find nothing: the form is no such word there

def test_ties_to_the_article_are_lowered_where_the_language_has_none():
    from lashon.kitengine import articles as P
    arts = set(range(100, 110)); few = {(1, 100): 3, (2, 101): 2, (3, 7): 3}
    letters = {1: "wa", 2: "ya", 3: "ba", 4: "za", 5: "la"}
    assert P.lowered(few, arts, letters) == (.2, .1, [(1, 100, 3), (2, 101, 2)])             # two of ten articles tied, each by another form: guesses; the tie to another word stays
    assert P.lowered({**few, (4, 102): 3, (5, 103): 2}, arts, letters) == (.4, .1, [])       # many articles tied: a language with an article of its own
    assert P.lowered(few, arts, {**letters, 2: "wa"}) == (.2, .2, [])                        # one form answers them: an article word too
    many = {**few, (4, 102): 3, (5, 103): 2}; assert P.lowered(many, arts, letters, none=True)[2] == [(1, 100, 3), (2, 101, 2), (4, 102, 3), (5, 103, 2)]      # known from elsewhere to have none
    assert P.lowered({**many, (3, 104): 1, (1, 8): 1}, arts, letters) == (.4, .1, [(3, 104, 1)])      # a likely tie to an article is a guess everywhere, and counts for nothing in the shares

def test_the_marks_of_a_fact_are_found_at_all_its_places():
    """An invented language says "not" with the word 'zu' and a question with the ending '-ko'; learned on odd chapters, looked at again on even ones."""
    import random
    from lashon.kitengine import factmarks as P
    rnd = random.Random(3); no, ask, never = (113, 2), (114, 2), (115, 12); units = []
    for x in range(1200):
        ws = [rnd.choice(("bala", "tumi", "reso", "kadu", "neli", "sopa")) for _ in range(5)]; fs = set()
        if x % 6 == 0: fs.add(no); ws[1:1] = ["zu"]
        if x % 7 == 0: fs.add(ask); ws[-1] += "ko"
        units.append((x // 7 % 10 + 1, ws, fs))
    M = P.marks(units, [no, ask, never]); has = lambda f: {k[:2] for k in M[f][1]}
    assert ("word", "zu") in has(no) and M[no][2:] == (1.0, 0.0) and ("ends", "ko") in has(ask) and ("word", "zu") not in has(ask)
    assert all(k[1].endswith("o") for k in M[ask][1] if k[0] != "begins") and never not in M                                    # a fact that never stands has no line
    dealt = [fs for *_, fs in units]; rnd.shuffle(dealt); Z = P.marks([(c, ws, f) for (c, ws, _), f in zip(units, dealt)], [no, ask]); assert not Z[no][1] and not Z[ask][1]      # facts dealt out anew: nothing
    once = [(c, ["qa"] + ws if c % 2 and no in fs else ws, fs) for c, ws, fs in units]; assert ("word", "qa") not in {k[:2] for k in P.marks(once, [no])[no][1]}      # only in one half: not kept


def test_a_small_source_word_is_found_as_a_piece_of_its_heads_word():
    """'not' (7) hangs on verbs (20) and is written 'ha' in front of the word; the language's word for one verb begins with 'zu' by itself."""
    from lashon.kitengine import headpiece as P
    source, tied, word = {}, {}, {}; n = 0
    def verb(lx, letters, neg, sure=True):
        nonlocal n
        n += 1; v = 1000 * n; source[v] = (lx, 20, 0); word[n] = letters
        if sure: tied[v] = {n}
        if neg: source[v + 1] = (7, 52, v)
        return v
    stems = ["".join("bdfgklmnprst"[(x * k + k) % 12] + "eiou"[(x + k) % 4] for k in (1, 5, 7)) for x in range(24)]
    for r in range(6):
        for x, s in enumerate(stems):
            verb(100 + x, s, False)
            if r < 3: verb(100 + x, "ha" + s if (x + r) % 3 else s, True)                      # in two of three places the piece is written
    for r in range(40): verb(900, "zukofa", True)                                              # one verb that is nearly always negated: its own beginning is no 'not'
    n0 = n; loose = verb(100, "ha" + stems[0], True, sure=False); done = verb(101, "ha" + stems[1], True); tied[done + 1] = {n}
    T, kept = P.ties(source, tied, word); by = {i: (w, p) for i, w, p, _, _ in T}
    assert ("begin", "ha") in kept[7] and not any(p[1].startswith("zu") for p in kept[7])      # one head holds nearly all of 'zu'
    assert all(word[w].startswith("ha") for w, _ in by.values()) and len(by) >= 40 and all(tied[source[i][2]] == {w} for i, (w, _) in by.items())
    assert loose + 1 not in by and done + 1 not in by                                          # a head without a sure tie gives nothing; a small word that has a tie keeps it
    held = {i for i in source if i // 1000 <= n0}; assert P.ties(source, tied, word, held)[0] == []   # nothing is learned from held-back verses
    assert all(len(p[1].replace("..", "")) <= 6 for p in P.pieces_of("abcdefgh")) and P.pieces_of("ab") == set()


def test_the_fast_search_of_the_whole_text_gives_the_same_shares_as_python():
    import random, copy, pytest
    from collections import Counter
    from lashon.kitengine import wholetext as T
    exe = T.program()
    if exe is None: pytest.skip("the Rust program is not built")
    r = random.Random(3); V = []
    for n in range(60):
        k = r.randint(2, 9); x = [r.randrange(25) for _ in range(k)]; ws = [(f"s{a}" if r.random() < .8 else f"q{r.randrange(9)}", r.choice(["", "+a", "+b"]), j if r.random() < .3 else None) for j, a in enumerate(x)]; r.shuffle(ws)
        V.append({"src": [(f"L{a}", 10 + a % 3) for a in x], "words": ws + [("u", "", None)], "more": Counter({0: n % 3}), "held": n % 10 == 0})
    got = T.fast(copy.deepcopy(V), exe, 3, 2); G = [[p for _, _, p in T.fixed_uses(T.Text(copy.deepcopy(V), c)).run(T.W["warm"], T.W["sweeps"])] for c in range(3)]
    assert len(got) == len(G[0]) == len(T.spots(V)) > 200
    assert [list(p) for p in got] == [[sum(g[k][j] for g in G) / 3 for j in range(len(G[0][k]))] for k in range(len(G[0]))]      # to the last bit


def test_a_merged_block_gets_the_source_of_all_its_verses(monkeypatch):
    from lashon.kitengine import engine
    words = {(1, 1, 1): 10, (1, 1, 2): 31, (1, 1, 5): 9, (1, 1, 6): 11, (1, 2, 1): 10}; source = {(1, 1, v): 10 for v in range(1, 8)} | {(1, 2, 1): 10, (2, 1, 1): 10}
    monkeypatch.setitem(engine.SET, "merged_verses", 0); assert engine.merged(words, source) == {}      # switched off: nothing is joined
    monkeypatch.setitem(engine.SET, "merged_verses", 1)
    assert engine.merged(words, source) == {(1, 1, 2): [(1, 1, 3), (1, 1, 4)]}   # verse 2 holds 3 and 4; verse 6 is no longer than its own source, so 7 is lacking; a book the text has not is left alone

# the alignment made from the kit, and the rest (fromkit.py)
from lashon.kitengine import fromkit as FK
FROMKIT = {"min_ties": 2, "rate": .5, "prune_rounds": 4, "links": 1, "hanging": {"min_ties": 2, "rate": .5}, "family": {"letters": 4, "min_ties": 3, "rate": .5}}
def fromkit_toy():
    # dictionary words: 7 = walk, 8 = and, 9 = house. Forms: 1 walked, 2 walker, 3 walking, 4 na, 5 house, 6 walkst
    L = {1: "walked", 2: "walker", 3: "walking", 4: "na", 5: "house", 6: "walkst"}; verses, source, links = {}, {}, {}
    def verse(v, forms, src, ties):
        verses[v] = [(v * 100 + j, f, L[f]) for j, f in enumerate(forms)]; source[v] = [(v * 10 + i, x) for i, x in enumerate(src)]
        for j, i, g, p in ties: links.setdefault(v * 100 + j, {})[v * 10 + i] = (g, p)
    verse(1, [1, 4, 5], [7, 8, 9], [(0, 0, 3, "t"), (2, 2, 3, "t")]); verse(2, [1, 4, 5], [7, 8, 9], [(0, 0, 3, "t"), (2, 2, 3, "t")])
    verse(3, [2, 4], [8, 7], [(0, 1, 3, "t")]); verse(4, [3, 4], [7, 8], [(0, 0, 2, "w")]); verse(5, [6, 4, 5], [8, 7, 7], [(2, 1, 3, "t")])
    verse(6, [5, 4, 5], [9, 8, 9], [(0, 0, 3, "t"), (2, 2, 3, "t")])
    return verses, source, links, L
def test_the_tie_table_holds_what_a_form_is_usually_tied_to():
    verses, source, links, L = fromkit_toy(); rows = FK.table(verses, source, links, FROMKIT)
    assert (1, 1, 0, 7, 2, 2, 3, "t") in rows and (1, 5, 0, 9, 4, 4, 3, "t") in rows      # walked -> walk, house -> house
    assert not [r for r in rows if r[1] == 4 and r[0] == 1]                               # 'na' stands in every verse and is never tied: no line
    assert [r for r in rows if r[0] == 2 and r[3] == 7 and r[2] == 4]                     # the family walk- (first 4 letters) -> walk
def test_the_kit_alone_makes_the_ties_and_leaves_open_what_it_does_not_know():
    verses, source, links, L = fromkit_toy(); rows = FK.pruned(verses, source, links, FK.table(verses, source, links, FROMKIT), L, FROMKIT); made = FK.make(verses, source, rows, L, FROMKIT)
    assert made[100] == [(10, 3, "t")] and made[300] == [(31, 3, "t")]                        # by the form, and by the family where the form has no line
    assert 101 not in made and 301 not in made                                           # 'na' stays open
    assert made[600][0][0] == 60 and made[602][0][0] == 62                                      # two equal source words: each takes the nearest in place
    assert 500 in made                                                                    # the family speaks for a form never tied ...
def test_kit_and_rest_give_the_alignment_again_exactly():
    verses, source, links, L = fromkit_toy(); rows = FK.table(verses, source, links, FROMKIT); made = FK.make(verses, source, rows, L, FROMKIT); X = FK.rest(links, made)
    full = {w: sorted((s, g, p) for s, (g, p) in d.items()) for w, d in links.items()}
    assert FK.unpack(made, X) == full
    assert X[500] == [] and X[400] == [(40, 2, "w")]                                      # ... which the run leaves open: an empty line; another mark and path: the run's answer
    assert 100 not in X and 600 not in X                                                  # what the kit gives exactly is not stored
    assert FK.unpack({}, FK.rest(links, {})) == full                                        # without a kit the rest is the whole alignment
def test_lines_that_never_speak_or_are_mostly_wrong_leave_the_table():
    verses, source, links, L = fromkit_toy(); rows = FK.table(verses, source, links, FROMKIT); kept = FK.pruned(verses, source, links, rows, L, FROMKIT)
    assert len(kept) < len(rows) and (1, 1, 0, 7, 2, 2, 3, "t") in kept
def test_a_word_takes_along_the_small_word_hanging_on_its_source_word():
    """Source: 5 = 'in' (class 50) hangs on 9 = house (class 10). In three of four verses the word for house is tied to both; so the kit gives both wherever nobody else has the small word."""
    L = {5: "housein", 4: "na"}; verses = {v: [(v * 100, 5, "housein"), (v * 100 + 1, 4, "na")] for v in (1, 2, 3, 4, 5)}; source = {v: [(v * 10, 5), (v * 10 + 1, 9)] for v in verses}
    tree = {s: (50 if x == 5 else 10, k * 10 + 1 if x == 5 else None) for k, v in source.items() for s, x in v}
    links = {v * 100: {v * 10 + 1: (3, "t"), **({v * 10: (2, "t")} if v < 4 else {})} for v in verses}; links[501] = {50: (3, "t")}      # in verse 5 another word has the 'in'
    rows = FK.table(verses, source, links, FROMKIT, tree=tree); assert (3, 0, 10, 5, 3, 4, 2, "t") in rows
    made = FK.make(verses, source, rows, L, FROMKIT, tree=tree)
    assert made[100] == [(10, 2, "t"), (11, 3, "t")] and made[400] == [(40, 2, "t"), (41, 3, "t")]      # verse 4: the kit says more than the run; the rest corrects it
    X = FK.rest(links, made); assert X[400] == [(41, 3, "t")] and 100 not in X
    assert FK.unpack(made, X) == {w: sorted((s, g, p) for s, (g, p) in d.items()) for w, d in links.items()}

def test_an_open_word_and_a_free_source_word_that_choose_each_other():
    """Sources 10 (verb), 11 (noun), 12 (article), 13 (verb, taken). Words 1, 2, 3 open, 4 tied."""
    from lashon.kitengine import secondword as P
    R = {"classes": [10, 20], "chance": 100}; source = {10: (7, 20), 11: (8, 10), 12: (9, 40), 13: (6, 20)}
    cands = [(1, 10, 400), (2, 10, 300), (2, 11, 90), (3, 12, 800), (1, 13, 900), (4, 11, 950), (3, 11, 50)]
    got = P.pairs(cands, {4}, {13}, source, R)
    assert [(w, s, g) for w, s, _, _, _, g in got] == [(1, 10, 1)]      # 1 and 10 choose each other; 2 prefers 10, which prefers 1; 3 and the article: not a class of the rule; 2 and 11 under the chance
    assert P.pairs(cands, {4}, {13}, source, {**R, "chance": 50}) == [(1, 10, .4, 1, 1, 1)]      # 11's best open word is 2 (90), but 2's best is 10
    assert [x[:2] for x in P.pairs(cands, {1, 4}, {13}, source, R)] == [(2, 10)]                 # with 1 tied elsewhere, 2 and 10 choose each other


def sparse_toy(tmp_path):
    """A small published edition: Greek-like index with stems and endings, a full file, its channel `parts`, words and a cut; invented."""
    import json
    X, U, W, F, P = {}, {}, {}, [], []
    names = [("ba", "2316"), ("ko", "3056"), ("mi", "444")]
    for v in range(1, 61):
        a, b = names[v % 3], names[(v + 1) % 3]; k = f"MRK 1:{v}"; key = lambda n: f"41001{v:03d}{n:03d}"
        X[k] = {"tokens": [[key(1), a[1], 1, 0], [key(2), "3588", 0, 2], [key(3), b[1], 1, 3]], "unit_token": [0, 0, 1, 2, 2]}
        U[k] = [["stem", "s" + a[0]], ["ending", "os"], ["particle", "tou"], ["stem", "s" + b[0]], ["ending", "ou"]]
        W[k] = [a[0] + "na", "ya", b[0] + "na"]; F.append("0:0 1:0 2:1 3:2 4:2"); P.append("0:0.0 1:0.1 3:2.0 4:2.1")
    F[4] = "0:0 1:0 3:2"; P[4] = "0:0.0 1:0.1 3:2.0"; F[7] = ""; P[7] = ""; F[9] = "0:0,2 3:1"; P[9] = "3:1"[:0]
    idx, ed = tmp_path / "_index", tmp_path / "xx_yy"; idx.mkdir(); ed.mkdir()
    (idx / "MRK.json").write_text(json.dumps(X)); (idx / "MRK_units.json").write_text(json.dumps(U)); (ed / "MRK_00000000.json").write_text(json.dumps(F)); (ed / "MRK_00000000.meta.json").write_text(json.dumps({"parts": P}))
    return idx, ed, (lambda b: W if b == "MRK" else None), {n + "na": ["root", "final"] for n, _ in names}, F, P


def test_sparse_file_is_the_same_format_and_comes_back(tmp_path):
    import json
    from lashon.kitengine import sparse as SP
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); rep = SP.pack_edition(idx, ed, words, tmp_path / "out", cut=cut)
    assert rep["exact"]; back = SP.unpack_edition(idx, tmp_path / "out", words, cut=cut); assert back["MRK"] == F and back["parts", "MRK"] == P
    small = json.loads((tmp_path / "out" / "MRK_00000000.sparse.json").read_text()); assert len(small) == len(F)
    assert small[0] == "" and "2:_" in small[4].split() and sum(map(len, small)) < sum(map(len, F)) / 4      # the kit gives the usual verse; a link it gives too many is taken back
    assert all(SP.ENTRY.fullmatch(t) for l in small for t in l.split())


def test_sparse_a_book_without_the_parts_channel_counts_as_empty(tmp_path):
    from lashon.kitengine import sparse as SP
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); (ed / "MRK_00000000.meta.json").write_text("{}")
    assert SP.pack_edition(idx, ed, words, tmp_path / "out", cut=cut)["exact"]
    back = SP.unpack_edition(idx, tmp_path / "out", words, cut=cut); assert back["MRK"] == F and back["parts", "MRK"] == [""] * len(F)


def test_sparse_entry_keeps_its_spelling_and_wins(tmp_path):
    from lashon.kitengine import sparse as SP
    import json
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); F[11] = "0:0,1-2 3:2"; (ed / "MRK_00000000.json").write_text(json.dumps(F)); SP.pack_edition(idx, ed, words, tmp_path / "out")
    assert SP.unpack_edition(idx, tmp_path / "out", words)["MRK"][11] == "0:0,1-2 3:2"
    assert SP.span({3}) == "3" and SP.span({3, 4}) == "3-4" and SP.span({2, 4, 5}) == "2,4,5"


def test_sparse_refuses_what_it_cannot_give_back(tmp_path):
    import json, pytest
    from lashon.kitengine import sparse as SP
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); F[3] = "0:0 1:_"; (ed / "MRK_00000000.json").write_text(json.dumps(F))
    with pytest.raises(SystemExit): SP.pack_edition(idx, ed, words, tmp_path / "out")
    F[3] = "0:0"; (ed / "MRK_00000000.json").write_text(json.dumps(F)); SP.pack_edition(idx, ed, words, tmp_path / "out2")
    with pytest.raises(SystemExit): SP.unpack_edition(idx, tmp_path / "out2", words, tree={"41001001001": (10, None)})


def test_split_words_takes_the_usual_cut():
    from lashon.kitengine import sparse as SP
    rows = [("bana", 1, 1, "ba", "before the stem"), ("bana", 1, 2, "na", "stem"), ("bana", 2, 1, "bana", "stem"), ("bana", 3, 2, "na", "stem"), ("bana", 3, 1, "ba", "before the stem"), ("ko", 4, 1, "kx", "stem"), ("mi", 5, 1, "mi", "stem")]
    assert SP.split_words(rows) == {"bana": [["ba", "prefix"], ["na", "stem"]], "ko": [["ko", "whole"]], "mi": [["mi", "whole"]]}


def test_sparse_keeps_greek_and_hebrew_dictionary_words_apart(tmp_path):
    """Two books, one Greek and one Hebrew, whose dictionary words have the same numbers but other renderings: each kit line speaks in its own language only."""
    import json
    from lashon.kitengine import sparse as SP
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); X = json.loads((idx / "MRK.json").read_text()); U = json.loads((idx / "MRK_units.json").read_text())
    k = lambda x: x.replace("MRK", "GEN"); XH = {k(a): {"tokens": [["0" + t[0], *t[1:]] for t in v["tokens"]], "unit_token": v["unit_token"]} for a, v in X.items()}
    (idx / "GEN.json").write_text(json.dumps(XH)); (idx / "GEN_units.json").write_text(json.dumps({k(a): v for a, v in U.items()}))
    (ed / "GEN_00000000.json").write_text(json.dumps(["0:2 1:2 2:1 3:0 4:0"] * len(X))); W = words("MRK"); WH = {k(a): [ws[2] + "h", "ya", ws[0] + "h"] for a, ws in W.items()}
    rep = SP.pack_edition(idx, ed, lambda b: WH if b == "GEN" else W if b == "MRK" else None, tmp_path / "out"); assert rep["exact"]
    x = {l.split("\t")[2] for l in (tmp_path / "out" / "ties.tsv").read_text().split("\n")[1:] if l}; assert {"2316", "H2316"} <= x
    assert sum(map(len, json.loads((tmp_path / "out" / "GEN_00000000.sparse.json").read_text()))) == 0


def test_cutting_instructions_are_data_and_carried_out(tmp_path):
    from lashon.kitengine import cutter as CT
    words = {"bantu": [["ba", "prefix"], ["ntu", "stem"]], "evler": [["ev", "stem"], ["ler", "suffix"]], "evde": [["ev", "stem"], ["de", "suffix"]], "okul": [["okul", "whole"]], "de": [["de", "whole"]]}
    CT.write_kit(words, tmp_path / "k", {"from": "toy"}); c = CT.Cutter(tmp_path / "k")
    assert c.cut("Bantu") == [["Ba", "prefix"], ["ntu", "stem"]] and c.cut("okul") == [["okul", "whole"]]
    assert c.cut("Okulda") == [["Okulda", "whole"]] and c.cut("okullerde") == [["okul", "stem"], ["ler", "suffix"], ["de", "suffix"]]      # a new form: known pieces, known stem
    assert c.cut("xyzde") == [["xyzde", "whole"]]      # no known stem is left: whole
    r = CT.rows_of("MRK", 1, 1, ["Evler", "de"], c); assert [(x["i"], x["part"], x["slot"], x["text"]) for x in r] == [(0, 0, "stem", "Ev"), (0, 1, "suffix", "ler"), (1, 0, "whole", "de")]


def test_the_web_unpacker_gives_the_same_as_the_python_one(tmp_path):
    import json, shutil, subprocess, pytest
    from pathlib import Path
    from lashon.kitengine import sparse as SP
    if not shutil.which("node"): pytest.skip("no node on this machine")
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); tree = {}
    for v in range(1, 1 + len(F)): k = f"41001{v:03d}"; tree.update({k + "001": (3, k + "003"), k + "002": (50, k + "003"), k + "003": (7, None)})
    out = tmp_path / "out"; assert SP.pack_edition(idx, ed, words, out, tree, cut=cut)["exact"] and SP.tree_files(idx, tree, tmp_path / "tree") == 1
    assert SP.unpack_edition(idx, out, words, tree=SP.tree_from_files(idx, tmp_path / "tree"), cut=cut)["MRK"] == F
    mod = Path(SP.__file__).parent / "web" / "unpack.mjs"; (tmp_path / "words.json").write_text(json.dumps(words("MRK"))); (tmp_path / "cut.json").write_text(json.dumps(cut))
    (tmp_path / "t.mjs").write_text(f"""import fs from "fs"; import {{ loadKit, unpackVerse }} from {json.dumps(mod.as_uri())};
const D = {json.dumps(str(tmp_path) + "/")}, R = (f) => fs.readFileSync(D + f, "utf8"), J = (f) => JSON.parse(R(f)), k = loadKit({{ sparse: J("out/sparse.json"), forms: R("out/forms.tsv"), ties: R("out/ties.tsv"), places: R("out/places.tsv"), parts: R("out/parts.tsv") }});
const X = J("_index/MRK.json"), U = J("_index/MRK_units.json"), T = J("tree/MRK_tree.json"), W = J("words.json"), C = J("cut.json"), S = J("out/MRK_00000000.sparse.json"), Q = J("out/MRK_00000000.parts.sparse.json");
console.log(JSON.stringify(Object.keys(X).map((v, i) => unpackVerse(k, X[v], U[v], T[v], W[v], S[i], Q[i], (w) => C[w]))));""")
    got = json.loads(subprocess.run(["node", str(tmp_path / "t.mjs")], capture_output=True, text=True, check=True).stdout)
    assert [g["full"] for g in got] == F and [g["parts"] for g in got] == P


def two_editions(tmp_path):
    """The toy edition, a second text of the same language (other word order, one other word, another file) with a cut of its own, and the kit from both."""
    import json
    from lashon.kitengine import sparse as SP
    idx, ed, words, cut, F, P = sparse_toy(tmp_path); W2 = {k: [w[2], w[0] if w[0] != "mina" else "mbu"] for k, w in words("MRK").items()}; F2 = ["0:1 1:1 3:0 4:0"] * len(F); P2 = ["" if w[1] == "mbu" else "0:1.0 1:1.1" for w in W2.values()]
    e2 = tmp_path / "xx_zz"; e2.mkdir(); (e2 / "MRK_11111111.json").write_text(json.dumps(F2)); (e2 / "MRK_11111111.meta.json").write_text(json.dumps({"parts": P2})); words2 = lambda b: W2 if b == "MRK" else None; cut2 = {"bana": ["root", "final"], "kona": ["root", "final"]}
    kit = SP.learn_kit("xxx", [SP.Edition(idx, ed, words, cut=cut), SP.Edition(idx, e2, words2, cut=cut2)], tmp_path / "kits"); return idx, kit, (ed, words, cut, F, P), (e2, words2, cut2, F2, P2)


def test_one_kit_for_two_editions_of_a_language(tmp_path):
    from lashon.kitengine import sparse as SP
    idx, kit, *E = two_editions(tmp_path); letters = (kit / "forms.tsv").read_text()
    assert "mina" in letters and "mbu" in letters and kit.name == f"xxx-{SP.read_kit(kit)[1][:12]}"
    for i, (ed, words, cut, F, P) in enumerate(E):
        out = tmp_path / f"o{i}"; rep = SP.pack_edition(idx, ed, words, out, cut=cut, kit=kit); assert rep["exact"] and rep["format"] == SP.WITH_KIT and not list(out.glob("*.tsv"))
        back = SP.unpack_edition(idx, out, words, cut=cut, kit=kit); assert back["MRK"] == F and back["parts", "MRK"] == P


def test_an_edition_is_never_read_with_another_kit(tmp_path):
    import pytest
    from lashon.kitengine import sparse as SP
    idx, kit, (ed, words, cut, F, P), (e2, words2, cut2, _, _) = two_editions(tmp_path); SP.pack_edition(idx, ed, words, tmp_path / "o", cut=cut, kit=kit)
    other = SP.learn_kit("xxx", [SP.Edition(idx, e2, words2, cut=cut2)], tmp_path / "kits"); assert other != kit
    with pytest.raises(SystemExit, match="another kit"): SP.unpack_edition(idx, tmp_path / "o", words, cut=cut, kit=other)
    with pytest.raises(SystemExit, match="give its folder"): SP.unpack_edition(idx, tmp_path / "o", words, cut=cut)
    with pytest.raises(SystemExit, match="exists"): SP.learn_kit("xxx", [SP.Edition(idx, e2, words2, cut=cut2)], tmp_path / "kits")
    (kit / "ties.tsv").write_text((kit / "ties.tsv").read_text() + "1\t0\t444\t9\t9\n")
    with pytest.raises(SystemExit, match="not the file"): SP.unpack_edition(idx, tmp_path / "o", words, cut=cut, kit=kit)


def test_the_web_reader_opens_a_language_kit_and_refuses_another(tmp_path):
    import json, shutil, subprocess, pytest
    from pathlib import Path
    from lashon.kitengine import sparse as SP
    if not shutil.which("node"): pytest.skip("no node on this machine")
    idx, kit, (ed, words, cut, F, P), (e2, words2, cut2, _, _) = two_editions(tmp_path); SP.pack_edition(idx, ed, words, tmp_path / "out", cut=cut, kit=kit); other = SP.learn_kit("xxx", [SP.Edition(idx, e2, words2, cut=cut2)], tmp_path / "kits")
    SP.tree_files(idx, {}, tmp_path / "tree"); mod = Path(SP.__file__).parent / "web" / "unpack.mjs"; (tmp_path / "words.json").write_text(json.dumps(words("MRK"))); (tmp_path / "cut.json").write_text(json.dumps(cut))
    (tmp_path / "t.mjs").write_text(f"""import fs from "fs"; import {{ loadLanguageKit, unpackVerse }} from {json.dumps(mod.as_uri())};
const D = {json.dumps(str(tmp_path) + "/")}, R = (f) => fs.readFileSync(D + f, "utf8"), J = (f) => JSON.parse(R(f)), load = (d) => loadLanguageKit({{ sparse: J("out/sparse.json"), kit: R(d + "/kit.json"), forms: R(d + "/forms.tsv"), ties: R(d + "/ties.tsv"), places: R(d + "/places.tsv"), parts: R(d + "/parts.tsv") }});
const k = await load("kits/{kit.name}"), no = await load("kits/{other.name}").then(() => "read", (e) => e.message);
const X = J("_index/MRK.json"), U = J("_index/MRK_units.json"), T = J("tree/MRK_tree.json"), W = J("words.json"), C = J("cut.json"), S = J("out/MRK_00000000.sparse.json"), Q = J("out/MRK_00000000.parts.sparse.json");
console.log(JSON.stringify([no, Object.keys(X).map((v, i) => unpackVerse(k, X[v], U[v], T[v], W[v], S[i], Q[i], (w) => C[w]))]));""")
    no, got = json.loads(subprocess.run(["node", str(tmp_path / "t.mjs")], capture_output=True, text=True, check=True).stdout)
    assert no.startswith("another kit") and [g["full"] for g in got] == F and [g["parts"] for g in got] == P


def test_a_link_goes_to_the_piece_that_renders_it(tmp_path):
    from lashon.kitengine import cutter as CT
    ev = [[["ev", "stem"], ["de", "suffix"]]]; n = CT.learn_renders([(ev, [(0, "1722", 50, 0, {1}), (0, "3624", 1, 1, {1})])] * 6); assert ("suffix", "de", "1722", 6, 6) in n and not any(x[2] == "3624" for x in n)
    CT.write_kit({"evde": ev[0]}, tmp_path / "k", {}); (tmp_path / "k" / "cut-renders.tsv").write_text("role\tletters\tsource\tn\tof\n" + "".join("\t".join(map(str, r)) + "\n" for r in n), encoding="utf-8")
    assert CT.parts_line("0:0 1:0 2:1", [("1722", 50, 0), ("3624", 1, 1), ("3588", 2, 0)], [ev[0], [["o", "whole"]]], CT.read_renders(tmp_path / "k")) == "0:0.1 1:0.0"


def test_the_same_stem_gets_the_same_cut_across_families():
    """'wasi' stands with 'ta' and 'man' in one family; 'wasipi' lies in another and was left whole: it is cut the same way. A word whose rest is no known piece stays whole."""
    from lashon.kitengine import cutlearn as CL
    words = {"wasipi": [["wasipi", "whole"]], "wasixyz": [["wasixyz", "whole"]]}; G = {"wasipi": "temple", "wasixyz": "temple"}
    for s in ("wasi", "runa", "llaqta", "simi", "sonqo"):
        for e in ("ta", "man", "pi"):
            if s + e != "wasipi": words[s + e] = [[s, "stem"], [e, "suffix"]]; G[s + e] = s
    words["wasi"] = [["wasi", "whole"]]; G["wasi"] = "wasi"; R = {"same stem": 3, "same stem letters": 3, "longest beginning": 7}
    words["orqopi"] = [["orqo", "stem"], ["pi", "suffix"]]; G["orqopi"] = "orqo"
    O = CL.same_stem(words, G, R)
    assert O["wasipi"] == [["wasi", "stem"], ["pi", "suffix"]] and O["wasixyz"] == [["wasixyz", "whole"]] and O["runata"] == [["runa", "stem"], ["ta", "suffix"]] and O["wasi"] == [["wasi", "whole"]]

def test_cutting_instructions_are_learned_from_the_text(tmp_path):
    """A made-up language: stem + (la = many) + (ko = in); forms of one source word are a family. A word that only looks as if it had the ending stays whole."""
    import json
    from pathlib import Path
    from lashon.kitengine import cutlearn as CL, cutter as CT
    R = {k: v for k, v in json.loads((Path(CL.__file__).parent / "data" / "settings.json").read_text())["cut"].items() if k != "about"}; R.update(margin=8, chains="square", square=1, repeat=2); R["square margin"] = 0
    stems = ["buru", "tine", "sago", "mepi", "rudo", "vine", "gapu", "dose", "fimu", "nebo", "zuri", "pame"]; V = []; one = "teko"
    for r in range(3):
        for i, st in enumerate(stems):
            for pl in (0, 1):
                for in_ in (0, 1): V.append(([("1722", 50, False)] * in_ + [(f"{100 + i}", 1, True)] + [("~ending:oi", 901, False)] * pl, [st + "la" * pl + "ko" * in_]))
        V.append(([("999", 1, True)], [one]))
    def align(rows):      # the outside aligner's place: a piece goes to the unit it renders, a whole word to all
        out = []
        for src, tgt in rows:
            say = {"1722": "ko", "~ending:oi": "la"}; out.append({(i, j) for i, s in enumerate(src) for j, t in enumerate(tgt) if len(tgt) == 1 or t == "+" + say.get(s, "") or (s not in say and t[0] != "+")})
        return out
    links = align([([u[0] for u in us], ws) for us, ws in V]); st = CL.learn([[(us, ws, a) for (us, ws), a in zip(V, links)]], R, tmp_path / "kit", {}, align=align); c = CT.Cutter(tmp_path / "kit"); assert st["forms cut"] == 36
    assert c.cut("Burulako") == [["Buru", "stem"], ["la", "suffix"], ["ko", "suffix"]] and c.cut("sagoko") == [["sago", "stem"], ["ko", "suffix"]] and c.cut(one) == [[one, "whole"]]
    ren = CT.read_renders(tmp_path / "kit"); assert ren["suffix", "ko", "1722"] == 1 and ren["suffix", "la", "~ending:oi"] == 1
    assert CT.parts_line("0:0 1:0 2:0", [("1722", 50, False), ("102", 1, True), ("~ending:oi", 901, False)], [c.cut("sagolako")], ren) == "0:0.2 1:0.0 2:0.1"


def test_a_kit_line_of_another_texts_form_speaks_by_its_beginning():
    """A kit from two texts holds forms this text has not. Their beginnings and endings speak all the same: the web reader sees one verse only and cannot know the text's words."""
    from types import SimpleNamespace as NS
    from lashon.kitengine import fromkit as K, sparse as SP
    fr = NS(num={"wasipi": 1}, letters={1: "wasipi"}, lex={}); rows = SP.rows_in(fr, ["wasita", "wasipi"], [(2, 1, 4, "3624", 9, 9), (1, 2, 0, "11", 5, 5)])
    x = SP.lexnum("3624", False); assert [r[1] for r in rows] == [2, 1] and fr.num == {"wasipi": 1} and fr.letters[2] == "wasita"
    got = K.make({0: [(0, 1, "wasipi")]}, {0: [(70, x)]}, rows, fr.letters); assert [s for s, _, _ in got[0]] == [70]


# ---- word breaks (invented words, in letters of the Tibetan and the Burmese writing and in Latin ones)

def _tib(*words): return "\u0f0b".join(words)

def test_units_and_their_breaks():
    from lashon.kitengine import wordbreaks as X
    assert [(u[0], u[1]) for u in X.units("ab cd\u200bef, g")] == [("ab", 2), ("cd", 2), ("ef", 1), ("g", 2)]
    assert [u[1] for u in X.units("\u1000\u102d\u1001\u102f\u200b\u1002")] == [2, 0, 1]          # two syllables written together, then a mark
    assert [u[1] for u in X.units("ab\u200c\u200dcd")] == [2, 0]                                  # a joiner is no break

def test_the_way_of_a_text():
    from lashon.kitengine import wordbreaks as X
    way = lambda s: X.way_of([X.units(s)] * 3)
    assert way("one two three, four") == "as-written"
    assert way(_tib("\u0f40", "\u0f41", "\u0f42", "\u0f44")) == "joined"
    assert way("\u1000\u102d\u1001\u102f\u200b\u1002\u102d\u1005\u102f\u200b\u1006") == "publisher"
    assert way("\u1000\u102d\u200b\u1001\u102f\u200b\u1002\u200b\u1005") == "joined"
    assert way("\u1000\u102d\u1001\u102f\u1002\u102d\u1005\u102f") == "unbroken"
    assert way("\u0e01\u0e32\u0e23\u200b\u0e07\u0e32\u0e19\u200b\u0e14\u0e35") == "as-written"      # Thai letters: the marks stand at words

def test_a_table_in_the_tokenizers_places_and_the_text_with_its_words():
    from lashon.kitengine import wordbreaks as X
    s = "\u1000\u102d\u200b\u1001\u102f\u200b\u1002 \u1005\u200b\u1006\u104b"; pairs = {("\u1000\u102d", "\u1001\u102f"): .9, ("\u1005", "\u1006"): .6, ("\u1002", "\u1005"): .9}
    U = X.units(s); J = X.join(U, pairs)
    assert J == [0.0, .9, 0.0, 0.0, .6]                      # never across a blank
    assert X.table(s, U, J) == [(0, 1, .9), (3, 4, .6)]
    t = X.rewrite(s, pairs); assert t == "\u1000\u102d\u1001\u102f\u200b\u1002 \u1005\u1006\u104b"
    from lashon.base.usj_source import tokenize
    assert tokenize(t) == tokenize(s)
    assert X.rewrite(t, pairs) == t
    assert X.rewrite_usj({"type": "para", "content": [s, {"type": "note", "content": [s]}]}, pairs) == {"type": "para", "content": [t, {"type": "note", "content": [t]}]}

def test_neighbours_with_one_source_word_are_joined():
    """An invented language of two-syllable names and one-syllable small words: the names are found, the small words stay alone."""
    import random
    from lashon.kitengine import wordbreaks as X
    R = random.Random(3); names = [(a + "a", b + "o") for a, b in zip("bdfgklmn", "prstvzhj")]; small = ["wi", "ye", "xu"]; T, S, L = [], [], []
    for _ in range(400):
        t, o, l = [], [], {}
        for _ in range(4):
            n = R.randrange(len(names)); l[len(t)] = l[len(t) + 1] = len(o); t += names[n]; o.append(f"N{n}")
            k = R.randrange(3); l[len(t)] = len(o); t.append(small[k]); o.append(f"S{k}")
        T.append((t, [2] + [1] * (len(t) - 1))); S.append(o); L.append(l)
    got = X.learn_pairs(T, S, [L]); joined = {p for p, (_, share, _) in got.items() if share > .5}
    assert joined == set(names)
    assert X.learn_pairs(T, S, [L]) == got

def test_a_computed_joining_needs_a_passed_check():
    from lashon.kitengine import wordbreaks as X
    assert X.in_use("publisher", None, False) and not X.in_use("as-written", None, True)
    assert not X.in_use("joined", None, False) and X.in_use("joined", None, True)
    assert X.in_use("joined", {"low": .02}, False) and not X.in_use("joined", {"low": -.004}, False)

def test_pairs_are_written_and_read(tmp_path):
    from lashon.kitengine import wordbreaks as X
    assert X.write_pairs(tmp_path / "words.tsv", {("a", "b"): [5, .9, .8], ("b", "c"): [9, .2, .3]}, .5) == 1
    assert X.read_pairs(tmp_path / "words.tsv") == {("a", "b"): .8}

def test_a_language_may_bring_its_own_joining_rules(tmp_path):
    import json, pytest
    from lashon.kitengine import wordbreaks as X
    T = [(["ba", "to", "wi"], [2, 1, 1])] * 30; S = [["N", "K"]] * 30; L = [{0: 0, 1: 0, 2: 1}] * 30; n = len(X.W()["weights"]); f = tmp_path / "rules.json"
    f.write_text(json.dumps({"weights": [0.0] * (n - 1) + [9.0], "cut": .5, "learned on": "invented verses", "else": 1})); own = X.rules_of(f)
    assert set(own) == {"weights", "cut", "learned on"}
    assert all(share == 1 for _, share, _ in X.learn_pairs(T, S, [L], own).values())        # weights that always join
    own["weights"][-1] = -9.0; assert not any(share for _, share, _ in X.learn_pairs(T, S, [L], own).values())
    f.write_text(json.dumps({"weights": [1], "cut": .5, "learned on": "x"}))
    with pytest.raises(SystemExit): X.rules_of(f)


def test_an_outside_word_divider_gives_the_joints_and_may_change_no_letter():
    import sys
    import pytest
    from lashon.kitengine import wordbreaks as X
    run = lambda code: {"name": "toy", "command": [sys.executable, "-c", "import sys\nfor l in sys.stdin: print(" + code + ")"]}
    s = "子孫の子"; U = X.units(s); assert [u[0] for u in U] == ["子", "孫", "の", "子"]
    said = X.ask_tool(run("l.strip().replace('子孫の','子孫\\u200bの\\u200b')"), [s, s]); assert said == {s: {0, 2, 3, 4}}
    J = X.join_by(U, said[s]); assert J == [0.0, 1.0, 0.0, 0.0] and X.table(s, U, J) == [(0, 1, 1.0)]
    assert X.rewrite_by('使いを、あなたの', {0, 2, 3, 4, 7}) == '使い\u200bを、あなた\u200bの' and X.rewrite_by(s, None) == s
    assert X.rewrite(s, lambda t: X.rewrite_by(t, said[t])) == "子孫\u200bの\u200b子"
    assert X.ask_tool(run("l.strip()[1:]"), [s]) == {s: None} and not any(X.join_by(U, None))
    with pytest.raises(SystemExit): X.ask_tool(run("'', end=''"), [s])


def test_a_tool_must_say_what_it_is(tmp_path):
    import pytest
    from lashon.kitengine import wordbreaks as X
    f = tmp_path / "t.json"; f.write_text('{"name": "x", "command": ["y"]}')
    with pytest.raises(SystemExit): X.tool_of(f)
    assert X.in_use("tool", None, True) and not X.in_use("tool", None, False)

def test_dictionary_tables_give_the_lines_back(tmp_path):
    from lashon.kitengine import dictionary, sexp
    line = lambda s: sexp.parse(s)[0][0]
    out = [("; form-link 'de': placed + a link (9 of 10, holds 90%)", line("(rule form-link-1 (block 0) (if (form ?a 1) (once ?a) (src ?g (6 1063) (8 ?c))) (then (row ?a (8 ?c) (97 1) (60 ?g) (at whole))) (weight 900) (seen 9) (sure 1) (origin 1))")),
           ("; case-ending 'ler': x (5 of 5, holds 100%)", line("(piece case-ending-1 (block 1) (end 2) (values (14 4)) (weight 1000) (seen 5) (sure 1) (origin 1))")),
           ("; form-class 'ler': x (5 of 5, holds 100%)", line("(rule form-class-1 (block 1) (if (form ?a 2)) (then (row ?a (8 51) (97 1) (at whole))) (weight 1000) (seen 5) (sure 1) (origin 1))")),
           ("; form-odd 'de': x (5 of 5, holds 100%)", line("(rule form-odd-1 (block 1) (if (form ?a 1)) (then (row ?a (8 51) (at whole))) (weight 1000) (seen 5) (sure 1) (origin 1))")),
           ("; form-odd 'ler': x (5 of 5, holds 100%)", line("(rule form-odd-2 (block 1) (if (form ?a 2) (once ?a)) (then (row ?a (8 51) (at whole))) (weight 1000) (seen 5) (sure 1) (origin 1))"))]
    (tmp_path / "forms.tsv").write_text("form\tletters\n1\tde\n2\tler\n", encoding="utf-8")
    rows = dictionary.write(tmp_path, out, {"is": ["form-class", "form-odd"], "renders": ["form-link"]})
    assert rows == {"renders": 1, "is": 1}                       # form-odd is not one sentence: its lines stay rules
    assert [l for l, _ in dictionary.lines(tmp_path)] == [l for _, l in out] and "form-link" not in (tmp_path / "rules.lisp").read_text(encoding="utf-8")
    assert dictionary.lines(tmp_path)[0][1].startswith("form-link 'de'") and "de" not in (tmp_path / "renders.tsv").read_text(encoding="utf-8")      # letters only in forms.tsv
    assert {r["id"] for r in engine.Kit(tmp_path).rules} == {"form-link-1", "case-ending-1", "form-class-1", "form-odd-1", "form-odd-2"}

def test_held_back_rule_v1():
    from lashon.kitengine import heldback
    assert [heldback.held(k) for k in ("GEN 1:1", "GEN 1:2", "RUT 1:16", "JON 2:1", "MRK 1:1", "JHN 3:16", "REV 22:21")] == [True, True, True, False, False, False, False]
    assert heldback.key_of(205015026001) == "DEU 15:26" and heldback.key("JHN", "003", "016") == "JHN 3:16"
    V = [{"n": 0, "id": "JHN 3:16"}, {"n": 1, "id": "GEN 1:3", "more": 1}, {"n": 2, "id": "MRK 1:1"}]
    got, J = heldback.without(V, {(1, 0): 1, (2, 4): 1}, lambda v: ["GEN 1:2"] if "more" in v else [])      # a merged verse goes when one of its source verses is held
    assert [(v["n"], v["id"]) for v in got] == [(0, "JHN 3:16"), (1, "MRK 1:1")] and J == {(1, 4): 1}

def test_the_letter_beside_the_number(tmp_path):
    from lashon.kitengine import dictionary as D, sexp
    held = D.code(7451, 2); line = lambda n: ["rule", "form-link-1", ["block", 0], ["if", ["form", "?a", 1], ["src", "?g", [6, n], [8, "?c"]]], ["then", ["row", "?a", [8, "?c"], [60, "?g"], ["at", "whole"]]], ["weight", 900], ["seen", 9], ["sure", 1], ["origin", 1]]
    for n, said in ((held, "(6 7451) (7 2) (8 ?c)"), (7451, "(6 7451) (8 ?c)")):
        w = D.parted(line(n)); assert said in sexp.dump(w) and D.joined(w) == line(n)
        k = tmp_path / str(n); k.mkdir(); (k / "forms.tsv").write_text("form\tletters\n1\tde\n", encoding="utf-8")
        assert D.write(k, [("; form-link 'de': placed + a link (9 of 10, holds 90%)", w)], {"renders": ["form-link"]}) == {"renders": 1}
        assert (k / "renders.tsv").read_text().split("\n")[1].split("\t")[3:5] == ["7451", "2" if n == held else "0"] and D.joined(D.lines(k)[0][0]) == line(n)
        assert ["src", "?g", [6, n], [8, "?c"]] in engine.Kit(k).rules[0]["body"]
    (one, _), = [(x, 0) for x in [D.parted(["piece", "p", ["values", [6, held], [8, 50]]])]]; assert one[2] == ["values", [6, 7451], [7, 2], [8, 50]]

def _carded_kit(tmp_path):
    from lashon.kitengine import dictionary as D, kitcard, sexp
    import json
    k = tmp_path / "kit"; k.mkdir(); (k / "forms.tsv").write_text("form\tletters\n1\tkafu\n2\tka\n", encoding="utf-8")
    D.write(k, [("; form-link 'kafu': a link (9 of 10, holds 90%)", sexp.parse("(rule form-link-1 (block 0) (if (form ?a 1) (src ?g (6 430) (8 ?c))) (then (row ?a (8 ?c) (60 ?g) (at whole))) (weight 900) (seen 9) (sure 1) (origin 1))")[0][0]),
                ("; begin 'ka': x (5 of 5, holds 100%)", sexp.parse("(piece begin-1 (block 1) (start 2) (values (14 4)) (weight 1000) (seen 5) (sure 1) (origin 1))")[0][0])], {"renders": ["form-link"]})
    json.dump({"format": 2}, open(k / "kit.json", "w")); (tmp_path / "in").mkdir(); (tmp_path / "in" / "words.tsv").write_text("n\tverse\tpart\tj\tword\tletters\tjoined\n0\tMRK 1:1\tread\t0\tkafu\t4\t0\n", encoding="utf-8")
    return k, kitcard.write(k, tmp_path / "in", "xxx_ed1")

def test_a_kit_says_what_it_is(tmp_path):
    from lashon.kitengine import kitcard
    k, card = _carded_kit(tmp_path)
    assert card["id"].startswith("xxx-") and card["files"]["renders.tsv"]["rows"] == 1 and card["learned from"][0]["verses"] == 1 and kitcard.check(k) == [] and "/" not in "".join(card["source numbers"])
    assert kitcard.write(k, tmp_path / "in", "xxx_ed1")["id"] == card["id"]
    with open(k / "renders.tsv", "a") as f: f.write("x\n")
    assert kitcard.check(k) == ["renders.tsv: changed"]

def test_feedback_is_a_witness_and_never_from_the_held_back_part(tmp_path, monkeypatch):
    import json, pytest
    from lashon.kitengine import feedback, onboard
    monkeypatch.setattr(onboard, "refuse", lambda e: None); k, card = _carded_kit(tmp_path); f = tmp_path / "x.kit-feedback.json"
    head = {"format": "kit-feedback/0.1", "edition": "xxx_ed1", "kit": {"id": card["id"]}, "judges": {"runs3": "x"}, "held_back": {"rule": "v1", "places_from_held_back": False, "counts_from_held_back": False}}
    rows = ["wrong\trenders:form-link-1\tkafu\thbo\t430\t0\truns3\t2\t17\tMRK 1:1.0\t", "wrong\trenders:form-link-1\tkafu\thbo\t431\t0\truns3\t2\t17\t\t", "wrong\trenders:form-link-9\tkafu\thbo\t430\t0\truns3\t2\t17\t\t",
            "missing\t\ttavira\thbo\t3068\t0\truns3\t41\t0\tJHN 3:16.7\t", "missing\t\ttavira\thbo\t3068\t0\tother\t41\t0\t\t", "unused\trules:begin-1\t\t\t\t\t\t0\t0\t\t"]
    def put(h, r): json.dump(h, open(f, "w")); f.with_suffix(".tsv").write_text("\t".join(feedback.COLS) + "\n" + "\n".join(r) + "\n", encoding="utf-8")
    put(head, rows); rep = feedback.main(k, f, tmp_path / "out")
    assert rep["taken"] == 3 and rep["not taken"] == {"the kit's row is about another source word": 1, "the kit has no such row": 1, "its judge is not named in the header": 1}
    held = rows[:1] + ["open\t\tna\t\t\t\truns3\t0\t38\tGEN 1:2.4\t"]      # GEN 1:2 is held back
    for h, r, m in ((head, held, None), (head, ["open\t\tna\t\t\t\truns3\t0\t38\tGEN 1:3.4\t"], {"GEN 1:2": "GEN 1:3"}), ({**head, "kit": {"id": "xxx-0"}}, rows, None), ({**head, "held_back": {}}, rows, None)):
        put(h, r)
        with pytest.raises(SystemExit): feedback.read(k, f, m)

def test_a_kit_laid_over_another_build_fills_only_open_words(tmp_path, monkeypatch):
    import json, pytest
    from lashon.kitengine import dictionary as D, kitcard, lay
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n1\tmbwa\n2\tpaka\n3\tna\n", encoding="utf-8"); line = lambda s: sexp.parse(s)[0][0]; end = "(weight {}) (seen 9) (sure 1) (origin 1))"
    link = lambda n, f, d, w: ("; form-link 'x': a link (9 of 10, holds 90%)", line(f"(rule form-link-{n} (block 0) (if (form ?a {f}) (once ?a) (not (tie ?a ?x)) (verse ?a ?g) (src ?g (6 {d}) (8 ?c)) (free ?g) (alone ?g)) (then (row ?a (8 ?c) (97 1) (60 ?g) (at whole))) " + end.format(w)))
    up = ("; form-raise 'x': a link (9 of 10, holds 90%)", line("(rule form-raise-1 (block 0) (if (form ?a 3) (dropped ?a ?g) (free ?g) (src ?g (6 30) (8 ?c))) (then (row ?a (8 ?c) (97 1) (60 ?g) (at whole))) " + end.format(700)))
    D.write(kit, [link(1, 1, 10, 900), link(2, 2, 10, 800), up], {"renders": ["form-link", "form-raise"]}); json.dump({"format": 2}, open(kit / "kit.json", "w"))
    (tmp_path / "in").mkdir(); (tmp_path / "in" / "words.tsv").write_text("n\tverse\tpart\tj\tword\tletters\tjoined\n0\tMRK 1:1\tread\t0\tmbwa\t4\t0\n", encoding="utf-8"); kitcard.write(kit, tmp_path / "in", "xxx_ed1")
    class Src(engine.Source):
        def __init__(self, *a): self.w = {f"24100100{v}00{n}": {"6": str(x), "8": "10"} for v in (1, 2) for n, x in ((1, 10), (2, 20), (3, 30))}
    monkeypatch.setattr(engine, "Source", Src)
    W, L = tmp_path / "words.tsv", tmp_path / "links.tsv"; src = lambda v, n: f"24100100{v}00{n}"
    W.write_text("\t".join(lay.WORDS) + "\nMRK 1:1\t0\t0\tMb\tMbwa\nMRK 1:1\t0\t1\twa\tMbwa\nMRK 1:1\t1\t0\tpaka\tpaka\nMRK 1:1\t2\t0\tna\tna\nMRK 1:2\t0\t0\tmbwa\tmbwa\nMRK 1:2\t1\t0\tpaka\tpaka\nGEN 1:1\t0\t0\tmbwa\tmbwa\n", encoding="utf-8")      # a book of the other source is passed over
    put = lambda r: L.write_text("\t".join(lay.LINKS) + "\n" + "".join("\t".join(map(str, x)) + "\n" for x in r), encoding="utf-8")
    put([("MRK 1:1", 2, 0, src(1, 3), "dropped", 1), ("MRK 1:2", 0, 0, src(2, 2), "held", 3)]); rep = lay.main(kit, W, L, tmp_path / "out")
    got = [l.split("\t") for l in (tmp_path / "out" / "kit-links.tsv").read_text().splitlines()[1:]]
    assert got == [["MRK 1:1", "0", src(1, 1), "renders:form-link-1", "900", "new"], ["MRK 1:1", "2", src(1, 3), "renders:form-raise-1", "700", "raised"], ["MRK 1:2", "1", src(2, 1), "renders:form-link-2", "800", "new"]]      # one source word for one token; the held link stays alone
    assert rep["counts"] == {"tokens": 5, "open before": 4, "given by the kit": 3, "still open": 1, "new": 2, "raised": 1} and rep["kit"]["id"].startswith("xxx-")
    W2 = tmp_path / "words2.tsv"; W2.write_text("\t".join(lay.WORDS) + "\nMRK 1:1\t0\t0\tMbwa\tMbwa\nMRK 1:1\t1\t0\tpaka\tpaka\nMRK 1:1\t2\t0\tsamaki\tsamaki\n", encoding="utf-8")
    put([("MRK 1:1", 0, 0, src(1, 1), "held", 1), ("MRK 1:1", 1, "", src(1, 2), "held", 2), ("MRK 1:1", 2, "", src(1, 3), "held", 1), ("MRK 1:1", 2, "", src(1, 1), "held", 3), ("MRK 1:1", 0, "", src(1, 2), "dropped", 1)])
    rep = lay.opinion(kit, W2, L, tmp_path / "op"); got = [l.split("\t") for l in (tmp_path / "op" / "kit-opinion.tsv").read_text().split("\n")[1:-1]]
    assert got == [["MRK 1:1", "0", "0", src(1, 1), "1", "renders:form-link-1", "supported"], ["MRK 1:1", "1", "", src(1, 2), "2", "renders:form-link-2", "doubted"], ["MRK 1:1", "2", "", src(1, 3), "1", "", "none"]]      # 3 runs and dropped links get no word
    assert rep["counts (runs, opinion)"] == {"1 none": 1, "1 supported": 1, "2 doubted": 1}
    put([("MRK 1:9", 0, 0, src(1, 1), "held", 3)])
    with pytest.raises(SystemExit): lay.main(kit, W, L, tmp_path / "out2")

def test_the_own_order_is_not_the_order_kept_from_the_source(tmp_path, monkeypatch):
    from lashon.kitengine import orders
    w = {}; rows = ["\t".join(["60", "64", "65", "78", "79", "80", "81"])]; add = lambda g, v, t: rows.append(f"{g}\t3\t1\t41\t1\t{v}\t{t}")
    for v in range(1, 61):      # the owner stands before in 40 verses of the source and after in 20; the translation puts it after, but keeps the source's order in 10 of the 40
        first = v <= 40; a, b = f"2410010{v:02d}001", f"2410010{v:02d}002"; own, head = (a, b) if first else (b, a); w[own] = {"8": "10", "76": head, "85": "1"}; w[head] = {"8": "10"}
        kept = v <= 10; add(own, v, 1 if kept else 2); add(head, v, 2 if kept else 1)
    (tmp_path / "tree").mkdir(); (tmp_path / "tree" / "words.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    class Src:
        def __init__(self, *a): self.w = w
    monkeypatch.setattr(engine, "Source", Src); kit = tmp_path / "kit"; kit.mkdir(); orders.main(tmp_path, kit)
    assert (kit / "orders.tsv").read_text().splitlines()[1:] == ["10\t10\t0\t1\t10\t40\t0\t20\t125\t2\t2"]
    assert orders.own([9, 9, 3, 9]) is None and orders.own([5, 10, 0, 3]) == (500, 1, 3)

def test_a_word_hangs_where_the_sources_trees_and_the_language_agree(tmp_path, monkeypatch):
    import pytest; pytest.importorskip("numpy")
    from lashon.kitengine import heads
    # two trees agree, a third names another; a split vote and a lone voice give nothing; no head named is silence in the other trees and the top in the first
    a, b, c, d = "a", "b", "c", "d"; at = {a: {(1, 1, 1, 1)}, b: {(1, 1, 1, 2)}, c: {(1, 1, 1, 3)}, d: {(1, 1, 2, 1)}}
    T = [{a: b, b: "0", c: a, d: a}, {a: b, b: None, c: b}, {a: c, b: None, c: None}]; V = heads.votes(at, T)
    assert V == {(1, 1, 1, 1): {0: (1, 1, 1, 2), 1: (1, 1, 1, 2), 2: (1, 1, 1, 3)}, (1, 1, 1, 2): {0: "top"}, (1, 1, 1, 3): {0: (1, 1, 1, 1), 1: (1, 1, 1, 2)}}      # d's head stands in another verse
    assert heads.agreed(V, 2) == {(1, 1, 1, 1): ((1, 1, 1, 2), 2)} and heads.agreed(V, 1)[1, 1, 1, 2] == ("top", 1)
    L, bad = heads.without_circles([(1, 2), (2, 3), (3, 1), (4, 1), (5, 5)]); assert (sorted(L), bad) == ([1, 2, 4], 2)
    # a small language: noun, its describing word after it, verb last; in every fifth verse the source's trees name the wrong word, and in some the describing word is not tied
    W = ["\t".join(["1", "98", "8", "60", "64", "65", "67", "78", "79", "80", "81"])]; src = {}; right = {}; wrong = set(); free = set()
    for v in range(1, 301):
        g = [f"24{v:03d}00100{i}" for i in (1, 2, 3)]; n, j, x = v % 7, v // 20 % 5, v % 6
        for i, (f, k) in enumerate(((10 + n, "10"), (30 + j, "30"), (50 + x, "20"))):
            i_ = f"40{v:03d}00100{i + 1}"; p = f"40\t{v}\t1\t{i + 1}"; loose = i == 1 and v % 10 == 3
            W.append(f"{i_}00\t{i_}00\t0\t0\t0\t0\t{f}\t{p}")
            if not loose: W.append(f"{i_}01\t{i_}00\t{k}\t{g[i]}\t3\t1\t0\t{p}")
            else: free.add(i_ + "00")
        src[g[0]] = {"76": g[2], "84": "3"}; src[g[1]] = {"76": g[2] if v % 20 == 5 else g[0]}; src[g[2]] = {}; (wrong.add(f"40{v:03d}00100200") if v % 20 == 5 else None)
    (tmp_path / "tree").mkdir(); (tmp_path / "tree" / "words.tsv").write_text("\n".join(W) + "\n", encoding="utf-8")
    class Src:
        def __init__(self, *a): self.w = src
    monkeypatch.setattr(engine, "Source", Src); monkeypatch.setitem(engine.SET["paths"], "source_heads", []); monkeypatch.delitem(engine.SET["paths"], "head_voices", raising=False); monkeypatch.setitem(heads.R, "alone", .7)
    n = heads.main(tmp_path, tmp_path / "out"); R = {l.split("\t")[0]: l.split("\t")[1:] for l in (tmp_path / "out" / "heads.tsv").read_text().split("\n")[1:-1]}
    assert all(R[f"40{v:03d}00100100"][:2] == [f"40{v:03d}00100300", "1"] for v in range(1, 301)) and R["4000100100300"][:2] == ["0", "1"] and R["4000100100100"][3] == "1"      # one tree only
    assert R["4000100100100"][4:] == ["3", "0"] and R["4000300100200"][4:] == ["0", "0"]      # the object, as the source says; nothing said where the source is silent
    assert not wrong & set(R) and n["projected, not the language's own"] == len(wrong) == 15      # the source's slip is not taken over
    assert len(free) == 30 and all(R[w][:2] == [w[:-3] + "100", "2"] and R[w][3] == "1" for w in free)      # nothing in the source says it; the language does
    first = (tmp_path / "out" / "heads.tsv").read_text(); heads.main(tmp_path, tmp_path / "again"); assert (tmp_path / "again" / "heads.tsv").read_text() == first
    c = heads.main(tmp_path, ".", check=True); assert c["projected"] > 40 and c["right"] / c["projected"] > .85
    with pytest.raises(SystemExit): heads.main(tmp_path, tmp_path / "out")

def test_a_joining_word_hangs_on_the_later_of_the_two_in_every_source():
    from lashon.kitengine import orders
    s = {"101": {"8": "20"}, "102": {"8": "51", "76": "101", "85": "7"}, "103": {"8": "20", "76": "101", "85": "4"}, "104": {"8": "20", "76": "101", "85": "4"},      # A and B, C
         "201": {"8": "51", "76": "202", "85": "7"}, "202": {"8": "20"},                                                                                       # and A: as it is
         "301": {"8": "20"}, "302": {"8": "51", "76": "301", "85": "7"}, "303": {"8": "10", "76": "301", "84": "3"}}                                           # a particle in second place: nothing joined
    h = orders.head_of(s); assert (h["102"], h["103"], h["201"], h["302"]) == ("103", "101", "202", "301") and "101" not in h


def test_the_parts_propose_links_of_their_own(tmp_path):
    """A pair the runs on whole words never saw comes in as a weak link; one they saw, and all part runs hold, is sure; a sure word is left alone."""
    import shutil
    from lashon.kitengine import partwitness, intake
    src = tmp_path / "in"; shutil.copytree(Path(__file__).parent / "kitengine_toy" / "intake", src)
    W = [l.split("\t") for l in (src / "words.tsv").read_text(encoding="utf-8").strip().split("\n")[1:]]; P = [l.split("\t") for l in (src / "pairs.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]]
    (src / "source.tsv").write_text("n\ti\tsource\tclass\tword6\n" + "".join("\t".join(x) + "\n" for x in sorted({(z[0], z[2], z[3], z[4], z[5]) for z in P})), encoding="utf-8")
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(engine.DATA / "books.tsv"))[1:]}
    def uid(n, j):
        b, cv = next(x for x in W if x[0] == n and x[3] == j)[1].split(" "); ch, vs = cv.split(":"); return str((((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000 + int(j) + 1) * 100)
    G = {(z[0], z[2]): z[3] for z in P}; v = tmp_path / "view"; v.mkdir()
    ties = [(uid("0", "1"), G["0", "1"], 3), (uid("1", "1"), G["1", "0"], 3), (uid("2", "1"), G["2", "1"], 1)]      # never seen; seen; one run only
    (v / "parts.tsv").write_text("word\tfrom\tto\tpart\tsource\tkind\truns\tone\n" + "".join(f"{u}\t1\t2\t0\t{g}\tword\t{r}\t3\n" for u, g, r in ties), encoding="utf-8"); (v / "t.ids").write_text("", encoding="utf-8")
    rep = partwitness.main(src, v, tmp_path / "in2"); assert rep["pairs only the part runs propose"] == 1
    assert len((tmp_path / "in2" / "partruns.tsv").read_text().split("\n")) == 4      # the head, two lines, the end: one run is not enough
    intake.main(tmp_path / "in2", tmp_path / "tree"); t = [l.rstrip("\n").split("\t") for l in open(tmp_path / "tree" / "words.tsv", encoding="utf-8")]; ix = {h: i for i, h in enumerate(t[0])}
    sure = {(r[ix["98"]], r[ix["60"]]): r[ix["64"]] for r in t[1:] if r[ix["60"]] != "0"}
    assert sure[ties[0][0], ties[0][1]] == "1" and int(sure[ties[1][0], ties[1][1]]) >= 2 and (ties[2][0], ties[2][1]) not in sure


def test_a_weak_link_set_aside_still_fills_an_open_slot(tmp_path):
    """The general line U0 sets weak links aside for the lines above it. In the tree the best one stays, weak, where the word has no other link; beside a sure link it goes to 0."""
    import json
    from lashon.kitengine import intake
    intake.main(Path(__file__).parent / "kitengine_toy" / "intake", tmp_path / "t"); f = tmp_path / "t" / "words.tsv"; L = [l.split("\t") for l in f.read_text(encoding="utf-8").rstrip("\n").split("\n")]; ix = {h: i for i, h in enumerate(L[0])}
    links = [r for r in L[1:] if r[ix["60"]] != "0"]; u1, u2 = links[0][ix["98"]], links[1][ix["98"]]; top = max(int(r[0]) for r in L[1:] if r[ix["98"]] == u1)
    def put(r, s, w): r[ix["64"]] = s; r[ix["502"]] = w; return r
    for r in links:
        if r[ix["98"]] in (u1, u2): put(r, "1", "600")
    a = put(list(links[0]), "1", "450"); a[0] = str(top + 1); a[ix["60"]] = links[-1][ix["60"]]; L.insert(L.index(links[0]) + 1, a)      # the first word: two weak links
    b = put(list(links[1]), "3", "990"); b[0] = str(int(links[1][0]) + 50); b[ix["60"]] = links[-1][ix["60"]]; L.insert(L.index(links[1]) + 1, b)      # the second: a sure one beside the weak one
    f.write_text("\n".join("\t".join(r) for r in L) + "\n", encoding="utf-8")
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n", encoding="utf-8"); (kit / "rules.lisp").write_text("", encoding="utf-8")
    (kit / "kit.json").write_text(json.dumps({"inherits": [os.path.relpath(engine.DATA / "universal", kit)]}), encoding="utf-8")
    class NoSource: w = {}; byverse = {}
    engine.Run(engine.Text(tmp_path / "t"), engine.Kit(kit), NoSource()).run().write(tmp_path / "out")
    got = {}
    for r in [l.rstrip("\n").split("\t") for l in open(tmp_path / "out" / "words.tsv", encoding="utf-8")][1:]:
        if r[ix["60"]] != "0": got.setdefault(r[ix["98"]], []).append((r[ix["64"]], r[ix["502"]]))
    assert sorted(got[u1]) == [("0", "450"), ("1", "600")] and sorted(got[u2]) == [("0", "600"), ("3", "990")]


def test_open_slots_are_filled_by_endings_not_by_stems(tmp_path):
    """An invented language: nouns are cut stem + 'ta', 'li' says more than one. The aligner ties the stems only. Round 2 finds that 'li' says 'more than one'; the piece
    'ru', which stands with one word only, is a stem's own and says nothing, though that word is always plural."""
    import json
    from lashon.kitengine import slots
    stems = ["ba", "de", "gi", "ko", "mu", "pa", "so", "zu"]; W = ["verse\tt\tp\tpart\ttoken"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", "1", str(int(g) // 10)))
    for i in range(1, 161):
        k = i % 8; plural = (i // 8) % 2 == 0 or k == 7; end = "ru" if k == 7 else "li" if plural else "ta"
        Source.w[str(i * 10 + 1)] = {"6": str(100 + k), "8": "10", "12": "2" if plural else "1"}; W += [f"MAT 1:{i}\t0\t0\t{stems[k]}\t{stems[k]}{end}", f"MAT 1:{i}\t0\t1\t{end}\t{stems[k]}{end}"]
    (tmp_path / "w.tsv").write_text("\n".join(W) + "\n", encoding="utf-8")
    rep = slots.main(tmp_path / "w.tsv", tmp_path / "o", source=Source, align=lambda rows: [({(0, 0)}, {(0, 0)}) for _ in rows])
    L = [l.split("\t") for l in (tmp_path / "o" / "links.tsv").read_text().rstrip("\n").split("\n")[1:]]; new = [x for x in L if x[6] == "2"]; n = sum(1 for i in range(1, 161) if i % 8 != 7 and (i // 8) % 2 == 0)
    assert len(new) == n and all(x[2] == "1" and x[4] == "many" for x in new) and rep["slots"]["many"] == {"all": n + 20, "filled in round 1": 0, "after round 2": n, "open": 20, "said by a piece here": round(n / (n + 20), 3)}
    assert [l.split("\t")[3] for l in (tmp_path / "o" / "signs.tsv").read_text().rstrip("\n").split("\n")[1:]] == ["li"]


def test_an_ending_holds_without_its_commonest_word_and_a_stem_is_no_ending(tmp_path):
    """'pa' says the genitive of eight nouns, though most of its cases come from one of them; 'ru', as the cut says a stem, is never a sign; the cut's own names of pieces stand in the signs."""
    from lashon.kitengine import slots
    stems = ["ba", "de", "gi", "ko", "mu", "pi", "so", "zu"]; W = ["verse\tt\tp\tpart\ttoken\tslot"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 1000), str(int(g) // 10 % 100)))
    for i in range(1, 301):
        k = 0 if i % 3 else i // 6 % 8; of = i % 2 == 0; end = "pa" if of else "ta"; n = f"MAT {1 + i // 100}:{i % 100}"
        Source.w[str(((1 + i // 100) * 100 + i % 100) * 10)] = {"6": str(100 + k), "8": "10", "14": "2" if of else "1"}
        W += [f"{n}\t0\t0\t{stems[k]}\t{stems[k]}{end}ru\tstem", f"{n}\t0\t1\t{end}\t{stems[k]}{end}ru\tsuffix"] + ([f"{n}\t0\t2\tru\t{stems[k]}{end}ru\tstem"] if of else [])
    (tmp_path / "w.tsv").write_text("\n".join(W) + "\n", encoding="utf-8")
    rep = slots.main(tmp_path / "w.tsv", tmp_path / "o", source=Source, align=lambda rows: [({(0, 0)}, {(0, 0)}) for _ in rows])
    S = [l.split("\t") for l in (tmp_path / "o" / "signs.tsv").read_text().rstrip("\n").split("\n")[1:]]
    assert [(x[0], x[1], x[3], x[4]) for x in S] == [("case", "2", "pa", "suffix+")] and rep["slots"]["case"]["open"] == 0      # + : another piece stands behind it


def test_what_a_piece_says_of_a_verb(tmp_path):
    """'ra' ends the future of eight verbs, 'ke' begins the command, 'na' begins the negated verb; 'zo' stands with one verb only, which is always future, and says nothing."""
    from lashon.kitengine import slots
    stems = ["ba", "de", "gi", "ko", "mu", "pi", "so", "zu"]; W = ["verse\tt\tp\tpart\ttoken\tslot"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 10000), str(int(g) // 100 % 100)))
    for i in range(1, 601):
        k = i % 8; kind = i // 8 % 10; fut = kind in (0, 1) or k == 7; com = kind == 2 and not fut; no = kind in (3, 4); c, v = 1 + i // 50, i % 50 + 1; g = c * 10000 + v * 100; n = f"MAT {c}:{v}"
        if no: Source.w[str(g + 1)] = {"6": "3756", "8": "51"}
        Source.w[str(g + 2)] = {"6": str(100 + k), "8": "20", "15": "3" if fut else "1", "17": "4" if com else "1"}
        ps = [("ke", "prefix")] * com + [("na", "prefix")] * no + [(stems[k], "stem")] + [("zo" if k == 7 else "ra", "suffix")] * fut; tok = "".join(x for x, _ in ps)
        W += [f"{n}\t0\t{j}\t{x}\t{tok}\t{r if len(ps) > 1 else 'whole'}" for j, (x, r) in enumerate(ps)]
    (tmp_path / "w.tsv").write_text("\n".join(W) + "\n", encoding="utf-8")
    def align(rows): return [(lambda z: (z, z))({(max(j for j, x in enumerate(s) if x not in ("g3756",) and x[0] == "g"), next(j for j, x in enumerate(t) if x.split("~")[0] in stems))}) for s, t in rows]
    rep = slots.main(tmp_path / "w.tsv", tmp_path / "o", source=Source, align=align)
    from lashon.kitengine import asker; q = tmp_path / "q.lisp"
    q.write_text('(entry future-verb (asks source 15) (of (8 20) (17 1)) (only 3) (writes (category 15)))\n(entry order-verb (asks source 17) (of (8 20) (17 1 4)) (only 4) (writes (category 17)))\n'
                 '(entry denied-verb (asks near-word 3 3756) (of (8 20)) (writes (category 6 3756)))\n(entry owned (asks layer 532) (of (8 20)) (else-none) (writes (category 532)))\n(entry inside (asks context-fabric "clause a=b" "word role=v") (writes (category 113 2)))\n(yes X1 (share 5) (from future-verb (says "15=3") (where "0 suffix")))\n(yes X2 (share 5) (from future-verb (where "0 prefix")))\n')
    c = tmp_path / "cache"; c.mkdir(); rep = asker.main(tmp_path / "w.tsv", tmp_path / "o", tmp_path / "a", questions=q, source=Source, cache=c)
    V = [l.split("\t") for l in (tmp_path / "a" / "asked.tsv").read_text().rstrip("\n").split("\n")[1:]]
    assert [(x[0], x[1], x[3], x[4], x[-1]) for x in V] == [("future-verb", "15=3", "ra", "suffix", "1"), ("order-verb", "17=4", "ke", "prefix", "1"), ("denied-verb", "6=3756", "na", "prefix", "1")]
    assert [l.split("\t")[0::2] for l in (tmp_path / "a" / "yes.tsv").read_text().split("\n")[1:-1]] == [["X1", "future-verb"]]
    assert rep["not in the cache"] == ["inside"] and rep["questions"]["owned"]["with the answer"] == 0 and rep["questions"]["denied-verb"]["right"] == 1.0


def test_two_source_trees_are_each_others_witness(tmp_path):
    """What both trees find is one row that names both and may be sure; what only one finds stays and is not sure. An entry without a partner is left alone."""
    from lashon.kitengine import asker, pieces
    E = {"a": {"with": ["b"]}, "b": {"with": ["a"]}, "c": {}}; both, one = ("530=1", 0, "sha", "suffix", 9.0, 1), ("530=1", 0, "zu", "suffix", 9.0, 1)
    kept = {"a": [both, one], "b": [both], "c": [one]}; assert [asker.witnessed(n, E, kept) for n in "abc"] == [{one[:4]}, set(), set()]
    assert asker.witnessed("a", E, {"a": [one]}) == {one[:4]}      # the partner was not asked: nobody confirms it
    (tmp_path / "s").mkdir(); (tmp_path / "s" / "signs.tsv").write_text("slot\tvalue\twhere\tletters\tplace\tratio\tseen\tof\n"); (tmp_path / "q").mkdir(); H = "question\twrites\twhere\tletters\tplace\todds\tseen\tof\thalves\theld\theld of\tsure\n"
    (tmp_path / "q" / "asked.tsv").write_text(H + "".join(f"{q}\t530=1\t0\t{x}\tsuffix\t9.0\t30\t40\t2\t30\t40\t{s}\n" for q, x, s in (("a", "sha", 1), ("a", "zu", 0), ("b", "sha", 1))))
    rows = pieces.sayings(tmp_path / "s", tmp_path / "q", lambda x: x); assert [(r[1], r[8], r[10]) for r in rows] == [("sha", 1, "a+b"), ("zu", 0, "a")]
    (tmp_path / "t").mkdir(); (tmp_path / "t" / "asked.tsv").write_text(H + "a\t530=1\t0\tzu\tsuffix\t9.0\t30\t40\t2\t30\t40\t1\n")
    rows = pieces.sayings(tmp_path / "s", tmp_path / "q", lambda x: x, also=[("hbo", tmp_path / "t")]); assert [(r[1], r[8], r[10]) for r in rows] == [("sha", 1, "a+b"), ("zu", 1, "a+a@hbo")]


def test_the_hebrew_tree_has_questions_of_its_own_and_an_answer_may_have_to_vary(monkeypatch):
    """With --source=hbo another file is asked. (varies 2): a verb that only stands in the causative says nothing of a causative ending, one that stands both ways does."""
    from lashon.kitengine import asker
    assert asker.file().name == "questions.lisp"; monkeypatch.setenv("LASHON_KITENGINE_SOURCE", "hbo"); assert asker.file().name == "questions-hbo.lisp"; E = asker.entries(); assert {"causative", "story-form", "owner"} <= set(E)
    src = {str(i): {"6": l, "8": "20", "20": s} for i, (l, s) in enumerate([("7", "1"), ("7", "1"), ("7", "5"), ("7", "5"), ("8", "5"), ("8", "5"), ("9", "1"), ("9", "1"), ("9", "5"), ("7", "2")])}
    A, _ = asker.answers({"causative": {**E["causative"], "varies": [2]}}, src, {"GEN 1:1": list(src)}); assert A["causative"] == {"0": "", "1": "", "2": "1", "3": "1"} and asker.says(E["causative"], "1") == "530=1" and asker.says(E["owner"], "3.2") == "11=3 12=2"


def test_a_subject_of_exactly_two_is_followed_through_the_chapter():
    """James and John (two single names joined) come: their later verbs in the chapter are of two, those of a crowd or of three names are not, nor those of the next chapter."""
    from lashon.kitengine import asker
    n, v = (lambda head, **k: {"8": "11", "12": "1", "14": "1", "76": head, **k}), (lambda who: {"8": "20", "12": "2", "525": who})
    src = {"241010035001": v("J"), "241010035002": n("241010035001", **{"84": "2"}), "241010035003": {"8": "51", "76": "241010035004"}, "241010035004": n("241010035002", **{"85": "4"}), "241010037001": v("J"), "241011001001": v("J"),
           "241010041001": v("P"), "241010041002": n("241010041001", **{"84": "2"}), "241010041003": {"8": "51", "76": "241010041004"}, "241010041004": n("241010041002", **{"85": "4"}), "241010041005": n("241010041002", **{"85": "4"}),
           "241012001001": v("B"), "241012001002": {"8": "10", "12": "2", "76": "241012001001", "84": "2"}, "241012001003": {"6": "1417", "76": "241012001002"}}
    assert asker.pairs(src, "4", {"1417"}) == {"241010035001": "1", "241010037001": "1", "241011001001": "", "241010041001": "", "241012001001": "1"}


def test_a_small_word_beside_is_looked_at_whole():
    """The cut takes 'ko' apart; beside a word it still counts as 'ko'. A longer word beside does not count."""
    from lashon.kitengine import asker, slots
    P = slots.Piece; W = {"MAT 1:1": {0: {0: P("ram", "whole")}, 1: {0: P("k", "stem"), 1: P("o", "suffix")}, 2: {0: P("dekhaiye", "whole")}}}
    assert slots.small(W["MAT 1:1"][1]) == "ko" and not slots.small(W["MAT 1:1"][2]) and not slots.small(None)
    X = asker.cases(W, {"1": {"6": "7", "8": "10"}, "2": {"6": "8", "8": "20"}}, [("MAT 1:1", 0, 0, "1", 3), ("MAT 1:1", 2, 0, "2", 3)]); S = {g: set(z) for g, _, z in X}
    assert (2, "ko", "whole") in S["1"] and (1, "ko", "whole") in S["2"] and len(S["1"]) == 2


def test_what_a_new_form_says_by_its_letters():
    """Thirty stems with 'ra' (I), 'ke' (you) or nothing: a new form in -ra says I, one without an ending says nothing. Where the answers fall by chance no rule is taken."""
    import random
    from lashon.kitengine import newforms as N
    rng = random.Random(4); stems = ["".join(rng.choice("bdgmnps") + rng.choice("aeiou") for _ in range(3)) + "t" for _ in range(60)]
    F = {s + e: (a, s) for s in stems for e, a in (("ra", "1.1"), ("ke", "2.1"), ("", ""))}; known = {("ra", "suffix"), ("ke", "suffix")}
    b = N.choose(F, known); assert b and b[3] > .95 and b[4] > .95
    D = N.learn(F, known); assert set(D) == known and N.speaks("lolotra", D, .8) == "1.1" and N.speaks("lolotke", D, .8) == "2.1" and N.speaks("lolot", D, .8) is None and N.speaks("ra", D, .8) is None
    K = N.read([{"question": "who", "form": str(i), "slot": "suffix", "share": q, "values": a, "row": f"new-{i}", "asks": "what"} for i, (q, a) in enumerate((("0.9000", "11=1"), ("0.9500", "")), 1)], {"1": "ra", "2": "tora"})
    assert N.tells("lolora", K) == [("11=1", "new-1", "who")] and N.tells("lotora", K) == []        # the stronger rule says: no such mark
    G = {**F, **{s + "ra" + "m": (None, s) for s in stems}, **{s + "m": (None, s) for s in stems}}      # nouns end in -m, and the question is not asked of them: -ra inside one says nothing
    g = N.choose(G, known); assert g and g[4] > .95 and N.split(G)[1][stems[0] + "m"][0] == ""
    V = {"1": "ra", "2": "ra", "3": "m"}; K = N.read([dict(zip(("question", "asks", "form", "slot", "share", "values", "row"), z)) for z in (("who", "what", "1", "suffix", ".9", "11=1", "a"), ("who", "whether", "2", "suffix", ".7", "yes", "b"), ("who", "whether", "3", "suffix", ".9", "", "c"))], V)
    assert N.tells("lolotra", K) == [("11=1", "a", "who")] and N.tells("lolotta", K) == []
    V["3"] = "ora"; K = N.read([dict(zip(("question", "asks", "form", "slot", "share", "values", "row"), z)) for z in (("who", "what", "1", "suffix", ".9", "11=1", "a"), ("who", "whether", "2", "suffix", ".7", "yes", "b"), ("who", "whether", "3", "suffix", ".9", "", "c"))], V)
    assert N.tells("lolora", K) == [] and N.tells("lolotra", K) == [("11=1", "a", "who")]                # not a verb, says the stronger rule
    assert N.choose({w: (rng.choice(["1.1", "2.1", ""]), l) for w, (_, l) in F.items()}, known) is None
    assert N.learn({f"{'xy'[i % 2]}{i}ra": ("1.1", "one word") for i in range(20)}, known) == {}


def test_the_septuagint_lays_its_marks_on_the_hebrew_words():
    """A verb gets tense, voice and mood of its one Greek verb, a noun the case. Nothing where two Greek words stand for one, or another class."""
    from lashon.kitengine import asker, septuagint
    D = septuagint.layer([(1, 20, 20, 3, 1, 1, 0), (2, 10, 10, 0, 0, 0, 4), (3, 20, 20, 3, 1, 1, 0), (3, 20, 20, 4, 1, 1, 0), (4, 20, 10, 0, 0, 0, 2), (5, 10, 10, 0, 0, 0, 0)])
    assert D == {"1": ("3", "1", "1", ""), "2": ("", "", "", "4")}
    src = {"1": {"8": "20", "560": "3"}, "2": {"8": "20", "560": "4"}, "3": {"8": "20"}, "4": {"8": "10", "563": "1"}, "5": {"8": "10", "563": "4"}}
    E = asker.entries(asker.engine.HERE / "data/questions-hbo.lisp"); A, _ = asker.answers({n: e for n, e in E.items() if n.startswith("septuagint")}, src, {})
    assert A == {"septuagint-tense": {"1": "3", "2": "4"}, "septuagint-future": {"1": "3", "2": ""}, "septuagint-case": {"4": "", "5": "4"}}      # a word without a tie is not asked


def test_what_holds_only_inside_the_choice_is_not_sure():
    """-e says future among plain statements; over all verbs it is mostly a wish. -ta says future everywhere."""
    from lashon.kitengine import asker
    E = {"f": {"asks": ["source", 15], "of": [[8, 20], [17, 1]], "only": [3]}, "g": {"asks": ["source", 15], "of": [[8, 20]]}, "h": {"asks": ["source", 20], "of": [[8, 20], [20, 1, 5]], "varies": [3]}}
    assert asker.widened(E) == {"f": {"asks": ["source", 15], "of": [[8, 20]], "only": [3]}}
    e = {"asks": ["source", 572], "of": [[8, 10], [572, 1, 2]], "only": [1], "right": [.85], "wide": [.5, [572, 1, 2, 3]]}      # the wider choice named by the entry, with a bar of its own
    got = asker.widened({"a": e})["a"]; assert got["of"] == [[8, 10], [572, 1, 2, 3]] and got["right"] == [.5] and e["right"] == [.85]
    e, ta = (0, "e", "suffix"), (0, "ta", "prefix"); rows = [("3", *e, 9, 40, 60, 2, .6, 60, 1), ("3", *ta, 9, 50, 60, 2, .8, 60, 1), ("3", 0, "x", "suffix", 5, 9, 30, 2, .3, 30, 0)]
    X = [(str(i), i % 2, (e,), "3" if i < 40 else "") for i in range(300)] + [(str(i), i % 2, (ta,), "3" if i % 10 else "") for i in range(100)]
    assert asker.holds(X, rows) == {(ta, "3")}


def test_two_lines_run_together_are_refused():
    """A queue that joins two lines must not make one language with the cut of another."""
    import pytest; from lashon.kitengine.__main__ import main
    for extra in (["swh-twin", "swh", "out2", "--cut=x"], ["--twin", "--twin"], ["--cut=a", "--cut=b"]):
        with pytest.raises(SystemExit, match="run together"): main(["kitengine", "language", "aey", "/nowhere/out", *extra])


def test_order_and_the_next_verb_are_facts():
    """In the language's own order: before or after the word it hangs on, last of the verse, and what the next verb says."""
    from lashon.kitengine import slots, when
    P = slots.Piece; w = lambda x: {0: P(x, "whole")}; W = {"MAT 1:1": {0: w("a"), 1: w("b"), 2: w("c")}}
    src = {"1": {"8": "20", "525": "7", "76": "9"}, "2": {"8": "20", "17": "4", "525": "7", "76": "1"}, "9": {"8": "10"}}
    L = [("MAT 1:1", 0, 0, "1", 3), ("MAT 1:1", 1, 0, "9", 3), ("MAT 1:1", 2, 0, "2", 3)]
    assert when.around({"order": [[]], "next": [[17]]}, W, src, L) == {"1": {"567=1", "569=1", ">17=4"}, "2": {"567=2", "568=1", "569=3"}}
    X = [(str(i), i % 2, ((0, "x", "suffix"), (2, "y", "whole")) if i % 4 < 2 else ()) for i in range(800)]; f = {str(i): {"568=1"} if i % 4 < 2 else {"12=1"} for i in range(800)}
    assert [z[0] for z in when.rules(X, {g: {k for k in v if k == "568=1"} for g, v in f.items()}, lambda g: str(int(g) % 40))[0]] == [(0, "x", "suffix")]      # never for the neighbour


def test_case_is_asked_with_the_word_that_hangs_on_the_noun(tmp_path):
    """in + dative, from + genitive, to + accusative are answers of their own; a noun with another preposition is not asked; a public list says whether 'to' is a case of its own; 'from' is no genitive."""
    from lashon.kitengine import asker, pieces
    n = lambda c, **k: {"8": "10", "6": "9", "14": c, **k}; p = lambda l, h: {"8": "50", "6": l, "76": h}
    src = {"1": n("3"), "2": p("1722", "1"), "3": n("2"), "4": p("575", "3"), "5": n("4"), "6": p("1519", "5"), "7": n("2"), "8": n("2"), "9": p("1223", "8"), "10": n("1")}; asker.mark(src)
    assert [src[g].get("570") for g in ("1", "3", "5", "7", "8", "10")] == ["503", "501", "500", "2", None, "1"] and src["5"]["571"] == "3"
    E = {k: e for k, e in asker.entries().items() if k in ("case-with-word", "case-to")}; A, _ = asker.answers(E, src, {})
    assert A["case-with-word"] == {"1": "503", "3": "501", "5": "500", "7": "", "10": ""} and A["case-to"] == {"1": "", "3": "", "5": "3", "7": "", "10": ""}
    def sheet(x): f = tmp_path / f"{x}.tsv"; f.write_text(f"question\tanswer\torigin\nWALS49A\t{x}\twals\n"); return f
    assert asker.chosen(None) == [] and asker.chosen(sheet(8)) == [("571=3", "WALS49A", "8", "wals")] and asker.chosen(sheet(6)) == [("570=500", "WALS49A", "6", "wals")] and asker.chosen(sheet(1)) == []
    for f in ("s", "q"): (tmp_path / f).mkdir()
    (tmp_path / "s" / "signs.tsv").write_text("slot\tvalue\twhere\tletters\tplace\tratio\tseen\tof\n"); H = "question\twrites\twhere\tletters\tplace\todds\tseen\tof\thalves\theld\theld of\tsure\n"
    (tmp_path / "q" / "asked.tsv").write_text(H + "".join(f"{q}\t{w}\t0\t{l}\tsuffix\t9\t30\t40\t2\t.8\t40\t1\n" for q, w, l in (("case", "14=2", "dan"), ("case-with-word", "570=501", "dan"), ("case", "14=3", "e"), ("case-with-word", "570=500", "e"), ("case-to", "571=3", "e"))))
    sure = lambda quiet: {(r[1], r[4]) for r in pieces.sayings(tmp_path / "s", tmp_path / "q", lambda x: x, quiet=quiet) if r[8]}
    assert sure({"570=500"}) == {("dan", "570=501"), ("e", "14=3"), ("e", "571=3")} and sure({"571=3"}) == {("dan", "570=501"), ("e", "570=500")}


def test_a_piece_inside_the_word_has_a_place_of_its_own():
    """si- in front and si- behind another beginning are two signs; of two endings the inner one is marked."""
    from lashon.kitengine import asker, slots
    P = slots.Piece; w = lambda *z: {i: P(x, a) for i, (x, a) in enumerate(z)}; spots = lambda x: [slots.spot(x, p) for p in sorted(x)]
    a, b = w(("si", "prefix"), ("juzi", "stem")), w(("m", "prefix"), ("si", "prefix"), ("juzi", "stem"), ("ni", "suffix"), ("ko", "suffix"))
    assert spots(a) == ["prefix", "stem"] and spots(b) == ["prefix", "prefix+", "stem", "suffix+", "suffix"] and slots.spot(w(("juzi", "whole")), 0) == "whole"
    src = {"1": {"8": "20"}, "2": {"8": "20"}}; X = asker.cases({"MAT 1:1": {0: a, 1: b}}, src, [("MAT 1:1", 0, 0, "1", 3), ("MAT 1:1", 1, 0, "2", 3)])
    assert [{z for z in s if z[1] == "si"} for _, _, s in X] == [{(0, "si", "prefix")}, {(0, "si", "prefix+")}]
    row = ("1", 0, "si", "prefix+", 9, 9, 9, 2, 1, 9, 1); assert asker.carried([("2", 0, X[1][2], "1")], [row]) == {"1": {"0 prefix": 1.0}}      # the yes lines ask for a beginning of any place


def test_a_word_for_a_small_word_is_not_cut_by_the_list():
    """'bain' stands for a preposition ten times and once, by chance, for the verb of 'bata' and 'bana': it is no form of that verb."""
    from lashon.kitengine import slots, steer
    P = slots.Piece; W, tie = {}, {}
    for i, (w, g) in enumerate([("bata", "7"), ("bana", "7"), ("bain", "7")] + [("bain", "")] * 10): W[f"MAT 1:{i + 1}"] = {0: {0: P(w, "whole")}}; tie[f"MAT 1:{i + 1}", 0] = {g} - {""}
    K = {("ta", "suffix"), ("na", "suffix"), ("in", "suffix")}
    assert steer.cuts(W, tie, K, lambda v: True) == {"bata": ("", "ba", "ta"), "bana": ("", "ba", "na")}


def test_another_text_is_cut_by_what_this_one_knows():
    """A form the text has is cut as it is there; a new form by the list where its stem is well known; any other new form stays whole."""
    from lashon.kitengine import slots, steer
    P = slots.Piece; W, tie = {}, {}
    for i, e in enumerate(("ta", "ra", "ke", "mu")): W[f"MAT 1:{i + 1}"] = {0: {0: P("bado", "stem"), 1: P(e, "suffix")}}; tie[f"MAT 1:{i + 1}", 0] = {"7"}
    W["MAT 1:9"] = {0: {0: P("si", "prefix"), 1: P("zolu", "stem")}}
    D = steer.fresh(W, tie, {("ta", "suffix"), ("ra", "suffix"), ("ke", "suffix"), ("mu", "suffix"), ("no", "suffix")}, {"badota", "badono", "sizolu", "gepino"})
    got = {w: [(str(x[p]), slots._place(x, p)) for p in sorted(x)] for w, x in D.items()}
    assert got == {"badota": [("bado", "stem"), ("ta", "suffix")], "badono": [("bado", "stem"), ("no", "suffix")], "sizolu": [("si", "prefix"), ("zolu", "stem")], "gepino": [("gepino", "whole")]}


def test_new_forms_from_the_text_to_the_kit(tmp_path):
    """The whole step: 120 stems with 'pa' (genitive) or 'ta'; each form stands in one verse, so every form of a verse held back is a new one. The rules reach the kit with their letters."""
    import json
    from lashon.kitengine import newforms, pieces, slots
    stems = [a + b + c for a in "bdgkmpsz" for b in "aeiou" for c in "lnr"]; W = ["verse\tt\tp\tpart\ttoken\tslot"]; L = ["verse\tt\tp\tsource\tkind\tgrade\truns"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 10000), str(int(g) // 100 % 100)))
    for i in range(480):
        st = stems[i // 2 % 120]; of = i % 2; st += "" if i < 240 else "o"; c, v = 1 + i // 50, i % 50 + 1; g = str(c * 10000 + v * 100 + 1); end = "pa" if of else "ta"; n = f"MAT {c}:{v}"
        Source.w[g] = {"6": str(100 + i // 2), "8": "10", "14": "2" if of else "1"}; W += [f"{n}\t0\t0\t{st}\t{st}{end}\tstem", f"{n}\t0\t1\t{end}\t{st}{end}\tsuffix"]; L.append(f"{n}\t0\t0\t{g}\tword\t3\t3")
    (tmp_path / "w.tsv").write_text("\n".join(W) + "\n", encoding="utf-8"); (tmp_path / "s").mkdir(); (tmp_path / "s" / "links.tsv").write_text("\n".join(L) + "\n", encoding="utf-8")
    r = newforms.main(tmp_path / "w.tsv", tmp_path / "s", tmp_path / "n", source=Source, keep_back=True)["questions"]
    assert r["case"]["right"] > .95 and r["case"]["forms never seen"]["said"] >= 15 and r["case"]["forms never seen"]["right"] == 1 and not any("against" in e or "varies" in e for q, e in newforms.asker.entries().items() if q in r)
    F = {}; rows = [l.split("\t") for l in pieces.new_rows(tmp_path / "n", lambda x: F.setdefault(x, len(F) + 1))]; name = {v: k for k, v in F.items()}
    assert rows[0][:4] == ["row", "form", "slot", "values"] and ("pa", "suffix", "14=2") in {(name[int(z[1])], z[2], z[3]) for z in rows[1:] if z[6] == "case"}


def test_when_a_piece_stands_there():
    """'ko' stands on objects that are persons (556=1) and, of the things, on those with an article (557=1); 'ta' falls by chance; 'xi' goes with one word only and is not asked."""
    import random
    from lashon.kitengine import when
    rng = random.Random(3); facts, X = {}, []
    for i in range(1200):
        g = str(i); person, article = i % 3 == 0, rng.random() < .5; facts[g] = {"556=1"} if person else {"556=2"}; facts[g] |= {"557=1"} if article else set(); facts[g].add(f"12={i % 2 + 1}")
        X.append((g, rng.random() < .5 and 1 or 0, [(0, "ko", "suffix")] * (person or article) + [(0, "ta", "suffix")] * (rng.random() < .3) + [(0, "xi", "suffix")] * (i % 40 < 8)))
    Z, asked, chance, n = when.rules(X, facts, lambda g: str(int(g) % 40)); assert (asked, chance, n) == (3, 0, 1200) or (asked, chance) == (2, 0)
    by = {y[1]: (e, T) for y, e, T in Z}; assert "ko" in by and "ta" not in by and by["ko"][0] > .8
    for way, (s, o) in by["ko"][1]: assert s in (0, o)
    E = when.entries(); assert {"object", "subject", "verb"} <= set(E)
    src = {"1": {"8": "10", "84": "3", "14": "4", "12": "1", "76": "9"}, "2": {"8": "40", "76": "1"}, "9": {"8": "20", "17": "4"}}; assert when.facts(E["object"], src, {"1": ["2"]}, "/none")["1"] == {"8=10", "12=1", "^17=4", "557=1"}


def test_noun_classes_are_found_in_the_language_alone():
    """120 nouns of two classes, five agreeing words: the forms go with the class. Dealt out without a class the same words have none, though each pair of words always has the same form."""
    import pytest; pytest.importorskip("numpy")
    import random
    from lashon.kitengine import nounclass
    def words(form): return [((str(d), "30", "1", "1", None, None), str(n), form(n, d), f"w{n}") for n in range(120) for d in range(5) if (n * 7 + d) % 5 < 3 for _ in range(2)]
    rng = random.Random(5); fixed = {(n, d): rng.randrange(2) for n in range(120) for d in range(5)}
    gain, own, _, _ = nounclass.model(nounclass.cells(words(lambda n, d: f"{'ki' if n % 2 else 'wa'}{d}"))); assert gain[2] > .5
    assert len({own[str(n)][0] for n in range(1, 120, 2)}) == 1 and len({k for k, _ in own.values()}) == max(2, len({k for k, _ in own.values()}))
    gain, *_ = nounclass.model(nounclass.cells(words(lambda n, d: f"{fixed[n, d]}{d}"))); assert max(gain[2], gain[3]) < nounclass.R["gain"]
    assert nounclass.agreeing({"8": "12", "70": "1", "11": "1"}) and not nounclass.agreeing({"8": "12", "70": "1", "11": "3"})


def test_a_list_of_pieces_steers_the_cut_where_the_text_bears_it_out(tmp_path):
    """Uncut words: eight verb stems with 'ra' (I) or 'ke' (you), a name that only looks as if it ended in 'ra', and a word with a listed ending but no partner. The list names ra, ke, and zu, which no word has."""
    from lashon.kitengine import slots, steer
    stems = ["bam", "ded", "gig", "kok", "mum", "pip", "sos", "tut"]; rows = ["verse\tt\tp\tpart\ttoken\tslot"]; links = ["verse\tt\tp\tsource\tslot\tgrade\tround"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 10000), str(int(g) // 100 % 100)))
    for i in range(1, 401):
        c, v = 1 + i // 50, i % 50 + 1; n = f"MAT {c}:{v}"; g = c * 10000 + v * 100
        for t, (w, x) in enumerate(((stems[i % 8] + ("ra" if i // 8 % 2 else "ke"), {"6": str(100 + i % 8), "8": "20", "11": "1" if i // 8 % 2 else "2", "12": "1"}), ("sara", {"6": "300", "8": "11"}))):
            Source.w[str(g + t)] = x; rows.append(f"{n}\t{t}\t0\t{w}\t{w}\twhole"); links.append(f"{n}\t{t}\t0\t{g + t}\tword\t3\t1")
    (tmp_path / "w.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8"); (tmp_path / "s").mkdir(); (tmp_path / "s" / "links.tsv").write_text("\n".join(links) + "\n", encoding="utf-8")
    (tmp_path / "l.tsv").write_text("letters\tslot\nra\tsuffix\nke\tsuffix\nzu\tsuffix\n", encoding="utf-8"); q = tmp_path / "q.lisp"; q.write_text("(entry person-and-number (asks source 11 12) (of (8 20)) (writes (category 11 12)))", encoding="utf-8")
    r = steer.main(tmp_path / "w.tsv", tmp_path / "s", tmp_path / "o", lists=[("relative", tmp_path / "l.tsv")], source=Source, questions=q, everything=True)
    assert r["taken"] == "given, suffix" and r["tried"]["as it was"]["reach"] == 0 and r["tried"][r["taken"]]["reach"] == 1
    W = slots.words(tmp_path / "o" / "words.tsv"); assert {tuple(x.values()) for T in W.values() for x in T.values() if "sara" in "".join(x.values())} == {("sara",)} and W["MAT 1:2"][0] == {0: "ded", 1: "ke"} and W["MAT 1:2"][0][1].at == "suffix"
    assert [l.split("\t") for l in (tmp_path / "o" / "tries.tsv").read_text().split("\n")[1:-1]] == [["ke", "suffix", "relative", "8"], ["ra", "suffix", "relative", "8"], ["zu", "suffix", "relative", "0"]]
    both = lambda t: [(lambda z: (z, z))({(next(j for j, x in enumerate(s) if x.startswith("g" + k) ), i) for i, x in enumerate(t_) for k in [""] if x.split("~")[0] in stems + ["sara"]}) for s, t_ in t]
    words, made, tries, said = steer.rounds(tmp_path / "w.tsv", tmp_path / "s", tmp_path / "r", align=both, lists=[("relative", tmp_path / "l.tsv")], source=Source, questions=q, everything=True)
    print(said); assert said[0] == "round 1: given, suffix" and (words.parent.name, made.name, tries.name) in (("steer-1", "slots-1", "tries.tsv"),)


def test_a_pronoun_is_one_word_of_the_source_in_all_its_places(tmp_path):
    """'we' is one dictionary word: kita goes with the one kind, kami with the other, in four books. A sign has to go with several words of the source, so neither comes out; with (one-word 12)
    the books stand for them. 'tofu' stands for the one kind too, but in one book only, and does not. The yes wants a sign for each kind."""
    from lashon.kitengine import asker
    src, X = {}, []
    for i in range(480):
        b = 40 + i // 2 % 4; g = f"{b}{i:04d}"; k = str(1 + i % 2); src[g] = {"6": "1", "8": "12"}; X.append((g, i // 8 % 2, frozenset({(0, "tofu" if b == 40 and k == "1" else ("kita", "kami")[i % 2], "whole")}), k))
    verse = lambda g: (g[:2], "1", "1"); sure = lambda e: {(z[2], z[0]) for z in asker.ask(X, asker.many(e, src, verse))[0] if z[-1]}
    assert sure({}) == set() and sure({"one-word": ["12"]}) == {("kita", "1"), ("kami", "2")}
    q = tmp_path / "q.lisp"; q.write_text('(yes Q1 (share 5) (from we (both) (where "0 whole")))\n(yes Q2 (share 5) (from we (where "0 whole")))', encoding="utf-8")
    said = lambda a, b: [z[:2] for z in asker.yes(q, {"questions": {"we": {"carried": {"109=1": a, "109=2": b}}}})]
    assert said({"0 whole": .7}, {"0 whole": .4}) == [("Q1", 400), ("Q2", 700)] and said({"0 whole": .7}, {"0 whole": .04}) == [("Q2", 700)] and said({"0 whole": .7}, {}) == [("Q2", 700)]


def test_doubled_words_are_found_by_the_text_itself():
    """tatangis beside tangis (weep), lakalaka (walk) and 'sulat sulat' are doubled; 'papa' is too short, 'kukura' stands beside 'kura' but means something else, and where the source says one word
    twice (MAT 1:2) the repetition is the source's."""
    from lashon.kitengine import itself, slots
    say = {"MAT 1:1": "tangis tatangis lakalaka laka papa kura kukura", "MAT 1:2": "amen amen tangis", "MAT 1:3": "sulat sulat"}; lem = {"tangis": "1", "tatangis": "1", "lakalaka": "2", "laka": "2", "papa": "3", "kura": "4", "kukura": "5", "amen": "6", "sulat": "7"}
    W, S, src, L = {}, {}, {}, []
    for v, l in say.items():
        W[v] = {t: {0: slots.Piece(x, "whole")} for t, x in enumerate(l.split())}; S[v] = []
        for t, x in enumerate(l.split()):
            g = f"{v}-{t}"
            if x == "sulat" and t: L.append((v, t, 0, f"{v}-0", 3)); continue
            src[g] = {"6": lem[x], "8": "10" if x in ("papa", "kura", "kukura", "amen") else "20"}; S[v].append(g); L.append((v, t, 0, g, 3))
    got, rows = itself.doubled(W, S, src, L, {**itself.D, "off": 0, "chance": 0}); assert {r[:4] for r in rows} == {("tatangis", "tangis", "20", "front"), ("lakalaka", "laka", "20", "whole"), ("sulat sulat", "sulat", "20", "two")}
    assert got["10"]["share"] == 0 and got["20"]["share"] == 600
    E = [["itself", "Q1", "doubled", ["of", 20], ["share", 12]], ["itself", "Q2", "doubled", ["of", 10], ["share", 21]]]; assert itself.yes(E, W, S, src, L)[0] == [("Q1", 400, "doubled", 1)]      # with the usual share taken off for chance


def test_this_changes_with_the_class_of_its_noun_or_does_not():
    """Twenty nouns in ten chapters: in one language half of them always take kiki and the others huyu, in the other the two words change without regard to the noun."""
    from lashon.kitengine import itself, slots
    def text(pick):
        W, S, src, L = {}, {}, {}, []
        for i in range(400):
            v = f"MAT {1 + i // 40}:{i % 40 + 1}"; y = i % 20; S[v] = [f"{i}a", f"{i}b"]; src[f"{i}a"] = {"6": "3778", "8": "12", "70": "2", "76": f"{i}b"}; src[f"{i}b"] = {"6": str(100 + y), "8": "10", "12": "1", "14": "1"}
            W[v] = {0: {0: slots.Piece(("kiki", "huyu")[pick(i, y)], "whole")}, 1: {0: slots.Piece(f"noun{y}", "whole")}}; L += [(v, 0, 0, f"{i}a", 3), (v, 1, 0, f"{i}b", 3)]
        return W, S, src, L
    E = [["itself", "Q", "classes", ["of", ["8", 12], ["70", 2]], ["share", 120], ["cases", 200]]]
    out, rep, _, forms = itself.yes(E, *text(lambda i, y: y % 2)); assert out == [("Q", rep["Q"]["classes"], "classes", 1)] and rep["Q"]["classes"] > 700 and forms == []
    assert itself.yes(E, *text(lambda i, y: (i * 7919 // 13) % 2))[0] == []


def test_this_changes_with_the_number_of_its_noun_or_does_not():
    """'this' hangs on twenty nouns, each ten times one and ten times many. One language says huyu and hawa, the other bu in both cases; a third word, tiny, is left out by name."""
    from lashon.kitengine import itself, slots
    def text(one, many):
        W, S, src, L = {}, {}, {}, []
        for i in range(400):
            v = f"MAT {1 + i // 40}:{i % 40 + 1}"; m = "12"[i // 20 % 2]; S[v] = [f"{i}a", f"{i}b"]; src[f"{i}a"] = {"6": "3778", "8": "12", "70": "2", "76": f"{i}b"}; src[f"{i}b"] = {"6": str(100 + i % 20), "8": "10", "12": m}
            W[v] = {0: {0: slots.Piece(one if m == "1" else many, "whole")}, 1: {0: slots.Piece(f"noun{i % 20}", "whole")}}; L += [(v, 0, 0, f"{i}a", 3), (v, 1, 0, f"{i}b", 3)]
        return W, S, src, L
    E = [["itself", "Q", "agrees", ["of", ["8", 12], ["70", 2]], ["share", 80], ["none", 40], ["cases", 200]]]
    out, rep, _, forms = itself.yes(E, *text("huyu", "hawa")); assert out == [("Q", rep["Q"]["share"], "agrees", 1)] and rep["Q"]["share"] > 800 and forms == [("hawa", "3778", "2", 200, 200), ("huyu", "3778", "1", 200, 200)]
    assert itself.yes(E, *text("bu", "bu"))[0] == [("Q", 0, "agrees", 0)] and itself.yes([[*E[0][:3], *E[0][3:], ["but", 3778]]], *text("huyu", "hawa"))[0] == []


def test_an_outside_list_is_cut_by_what_the_text_knows():
    """ka- carries four endings of the list, so a stem of two letters is good enough; 'sara' has no partner; only the proven endings are cut, the whole list is the evidence; a finer cut stays."""
    from lashon.kitengine import slots, steer
    L = {(x, "suffix") for x in ("rna", "npa", "lu", "ngu", "ra")} | {("ba", "prefix"), ("mo", "prefix")}; forms = {"karna", "kanpa", "kalu", "kangu", "sara", "wangka", "wangkarna", "wangkalu", "batana", "motana", "tana"}
    how = steer.peel(forms, L, {("rna", "suffix"), ("ba", "prefix")}); assert how == {"karna": ((), "ka", ("rna",)), "wangkarna": ((), "wangka", ("rna",)), "batana": (("ba",), "tana", ())}
    P = slots.Piece; W = {"MAT 1:1": {0: {0: P("karna", "whole")}, 1: {0: P("wang", "stem"), 1: P("ka", "suffix"), 2: P("rna", "suffix")}}}
    assert [list(x.values()) for x in steer.recut(W, how)["MAT 1:1"].values()] == [["ka", "rna"], ["wang", "ka", "rna"]]


def test_a_cut_that_says_more_but_is_right_less_often_is_not_better():
    from lashon.kitengine import steer
    z = lambda *y: [{"right": r, "said": n} for r, n in y]; new = z((.63, 2276), (.65, 2345))
    assert not steer.better(z((0, 0), (.95, 168)), new)      # a run that says nothing does not lower the bar
    assert not steer.better(z((0, 0), (0, 0)), new) and steer.better(z((0, 0), (0, 0)), z((.8, 300), (.75, 200)))
    assert steer.better(z((.69, 602), (.71, 666)), z((.79, 2211), (.79, 1858))) and not steer.better(z((.75, 31288), (.76, 30983)), z((.76, 30800), (.75, 31289)))


def test_an_outside_list_is_proven_piece_by_piece(tmp_path):
    """Uncut verbs: eight stems with ra (I), ke (you) or zu (he); every word is tied whole. The list names the three and 'no', which a name ends in. Cut, tied anew and asked, the three are proven
    on the even chapters and win on the odd ones; 'no' never comes out. With a list of other endings nothing is cut and the text stays as it was."""
    from lashon.kitengine import slots, steer
    stems = ["bam", "ded", "gig", "kok", "mum", "pip", "sos", "tut"]; rows = ["verse\tt\tp\tpart\ttoken\tslot"]; links = ["verse\tt\tp\tsource\tslot\tgrade\tround"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 10000), str(int(g) // 100 % 100)))
    for i in range(1, 801):
        c, v = 1 + i // 50, i % 50 + 1; n = f"MAT {c}:{v}"; g = c * 10000 + v * 100; e = i // 8 % 3
        for t, (w, x) in enumerate(((stems[i % 8] + ("ra", "ke", "zu")[e], {"6": str(100 + i % 8), "8": "20", "11": str(e + 1), "12": "1"}), ("milano", {"6": "300", "8": "11"}))):
            Source.w[str(g + t)] = x; rows.append(f"{n}\t{t}\t0\t{w}\t{w}\twhole"); links.append(f"{n}\t{t}\t0\t{g + t}\tword\t3\t1")
    (tmp_path / "w.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8"); (tmp_path / "s").mkdir(); (tmp_path / "s" / "links.tsv").write_text("\n".join(links) + "\n", encoding="utf-8")
    q = tmp_path / "q.lisp"; q.write_text("(entry person-and-number (asks source 11 12) (of (8 20)) (writes (category 11 12)))", encoding="utf-8")
    def tie(path, out, align=None, source=None):      # a stand-in for the aligner: word by word, every piece
        out.mkdir(parents=True); W = slots.words(path)
        (out / "links.tsv").write_text("verse\tt\tp\tsource\tslot\tgrade\tround\n" + "".join(f"{v}\t{t}\t{p}\t{int(v[4:].split(':')[0]) * 10000 + int(v.split(':')[1]) * 100 + t}\tword\t3\t1\n" for v, T in W.items() for t, x in T.items() for p in list(x)[:1]), encoding="utf-8")
    was, slots.main = slots.main, tie
    try:
        for name, L in (("good", "ra ke zu no"), ("other", "lar ler den")):
            (tmp_path / f"{name}.tsv").write_text("letters\tslot\n" + "".join(f"{x}\tsuffix\n" for x in L.split()), encoding="utf-8")
            r = steer.proven(tmp_path / "w.tsv", tmp_path / "s", tmp_path / name, lists=[("book", tmp_path / f"{name}.tsv")], source=Source, questions=q, everything=True); W = slots.words(tmp_path / name / "words.tsv")
            if name == "other": assert r["taken"] == "as it was" and not r["runs"] and W["MAT 1:2"][0] == {0: "dedra"}; continue
            assert r["taken"] == "proven" and r["list"]["proven"] == [["ke", "suffix"], ["ra", "suffix"], ["zu", "suffix"]] and (tmp_path / name / r["slots"] / "links.tsv").exists()
            assert W["MAT 1:2"][0] == {0: "ded", 1: "ra"} and W["MAT 1:2"][1] == {0: "milano"} and r["runs"]["was"][0]["said"] == 0 and r["runs"]["proven"][0]["right"] == 1
    finally: slots.main = was


def test_the_next_verb_is_asked_in_the_order_of_the_language():
    """The source has the verbs a b c; the language says b a c. a and c have one subject, b another: in the language's order b is followed by another subject, a by the same."""
    from lashon.kitengine import asker
    src = {g: {"8": "20", "525": s} for g, s in (("a", "7"), ("b", "9"), ("c", "7"))}; W = {"MAT 1:1": {0: {0: "be"}, 1: {0: "a"}, 2: {0: "ce"}}}; L = [("MAT 1:1", t, 0, g, 3) for g, t in (("a", 1), ("b", 0), ("c", 2))]
    assert asker.next_verb(W, src, L, "525", "same") == {"b": "", "a": "1"} and asker.next_verb(W, src, L, "525", "other") == {"b": "1", "a": ""}


def test_kit_format_3_says_what_pieces_say(tmp_path):
    """A small kit of format 2 gets the pieces of an invented language: 'pa' says the genitive, 'ba' as a stem renders word 100. The lines of the kit, and so its trees, stay; the kit lays its rows over a text."""
    import json
    from lashon.kitengine import dictionary, kitcard, pieces, slots
    stems = ["ba", "de", "gi", "ko", "mu", "pi", "so", "zu"]; W = ["verse\tt\tp\tpart\ttoken\tslot"]; L = ["verse\tt\tp\tsource\tstate\truns"]
    class Source: w = {}; verse = staticmethod(lambda g: ("40", str(int(g) // 10000), str(int(g) // 100 % 100)))
    for i in range(1, 401):
        k = i % 8; of = i // 8 % 2; c, v = 1 + i // 50, i % 50 + 1; g = str(c * 10000 + v * 100 + 1); end = "pa" if of else "ta"; n = f"MAT {c}:{v}"
        Source.w[g] = {"6": str(100 + k), "8": "10", "14": "2" if of else "1"}; W += [f"{n}\t0\t0\t{stems[k]}\t{stems[k]}{end}\tstem", f"{n}\t0\t1\t{end}\t{stems[k]}{end}\tsuffix"]; L.append(f"{n}\t0\t\t{g}\theld\t3")
    (tmp_path / "w.tsv").write_text("\n".join(W) + "\n", encoding="utf-8"); (tmp_path / "l.tsv").write_text("\n".join(L) + "\n", encoding="utf-8")
    slots.main(tmp_path / "w.tsv", tmp_path / "s", source=Source, align=lambda rows: [({(0, 0)}, {(0, 0)}) for _ in rows])
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n7\tbapa\n", encoding="utf-8"); (kit / "kit.json").write_text(json.dumps({"format": 2}), encoding="utf-8")
    line = ["rule", "form-link-1", ["block", "u"], ["if", ["form", "?a", 7], ["src", "?a", [6, 100]]], ["then", ["row", "?a", [60, "?a"]]], ["weight", 700], ["seen", 9], ["sure", 1], ["origin", 1]]
    dictionary.write(kit, [("form-link 'bapa': x (9 of 10, holds 90%)", line)], {"renders": ["form-link"]}); before = dictionary.text(kit); assert (kit / "renders.tsv").exists()
    n = pieces.add(kit, tmp_path / "s", tmp_path / "w.tsv", source=Source); assert dictionary.text(kit) == before and json.load(open(kit / "kit.json"))["format"] == 3
    T = lambda f: [l.split("\t") for l in (kit / f).read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]]; F = dict(T("forms.tsv"))
    assert [(F[r[2]], r[3], r[11]) for r in T("renders.tsv") if r[1] == "piece" and F[r[2]] in stems] == [(s, str(100 + k), "stem") for k, s in enumerate(stems)] and n["says"] == 1
    assert [(F[r[1]], r[2], r[4], r[8]) for r in T("says.tsv")] == [("pa", "suffix", "14=2", "1")]
    assert pieces.weaken(kit, {("14=2", True): (30, 40), ("12=2", True): (1, 50)})["rows"] == 0 and T("says.tsv")[0][8] == "1"
    assert pieces.weaken(kit, {("14=2", True): (10, 40)}) == {"rows": 1, "values": ["14=2 in the word"]} and T("says.tsv")[0][8] == "0"
    meta = json.load(open(kit / "kit.json")); meta["card"] = {"id": "x-1", "twin": False, "files": kitcard.files(kit)}; (kit / "kit.json").write_text(json.dumps(meta), encoding="utf-8")
    rep = pieces.lay(kit, tmp_path / "w.tsv", tmp_path / "l.tsv", tmp_path / "o", source=Source); assert rep["counts"] == {"said": 200, "as the source": 200}


def test_word_files_may_have_further_columns_and_a_missing_tree_is_named(tmp_path, monkeypatch, capsys):
    import pytest
    from lashon.kitengine import __main__ as m, engine, lay
    f = tmp_path / "w.tsv"; f.write_text("verse\tt\tp\tpart\ttoken\tslot\nMAT 1:1\t0\t0\tba\tbapa\tstem\n", encoding="utf-8"); assert list(lay.rows(f, lay.WORDS)) == [{"verse": "MAT 1:1", "t": "0", "p": "0", "part": "ba", "token": "bapa"}]
    f.write_text("verse\tp\tt\tpart\ttoken\n", encoding="utf-8")
    with pytest.raises(SystemExit): list(lay.rows(f, lay.WORDS))
    monkeypatch.setitem(engine.SET["paths"], "source_tree", ""); assert m.main(["x", "partsays", "k", "w", "l", "o"]) == 2 and "LASHON_KITENGINE_PATHS" in capsys.readouterr().err


def test_outside_facts_stand_in_one_file_and_go_out_again(tmp_path):
    """A list's answer, a book's pieces and a model's check go into outside.tsv of a kit, each with its origin and what the text says to it; taken out, the kit's tables are as before."""
    import json
    from lashon.kitengine import outside
    kit = tmp_path / "kit"; kit.mkdir(); (kit / "forms.tsv").write_text("form\tletters\n1\tpa\n2\tkotapa\n3\tmu\n", encoding="utf-8"); (kit / "kit.json").write_text('{"format": 3}', encoding="utf-8")
    (kit / "says.tsv").write_text("row\tform\tslot\twhere\tvalues\tratio\tseen\tof\tsure\torigin\nsays-1\t1\tsuffix\t0\t14=2\t9\t50\t60\t1\t1\n", encoding="utf-8")
    (tmp_path / "sheet.tsv").write_text("question\tanswer\torigin\tsteps\tfor\tof\texpected_right\nGB020\t1\tgrambank\t0\t1\t1\t\nGB021\t0\trelative:abcd1234\t1\t2\t3\t.8\n", encoding="utf-8")
    b = tmp_path / "book"; b.mkdir(); (b / "lot00.tsv").write_text("PIECE\t-pa\tsuffix\tnoun\tof\tcase=2\t7\nPIECE\tpa\tsuffix\tnoun\tto\tcase=3\t8\nPIECE\tko\tprefix\tverb\twe two\twho=1.3\t9\nPIECE\txyz\tword\tany\tnot\tneg\t9\nANSWER\tGB020\t1\t4\n", encoding="utf-8")
    (tmp_path / "checks.tsv").write_text("letters\tslot\tvalues\tanswer\torigin\npa\tsuffix\t14=2\tyes\tmodel\n", encoding="utf-8")
    n = outside.add(kit, tmp_path / "sheet.tsv", [("some-1999", b)], tmp_path / "checks.tsv"); assert n == {"book answer": 1, "book piece": 4, "grambank answer": 1, "model check": 1, "relative answer": 1}
    R = [l.split("\t") for l in (kit / "outside.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]]
    assert [(r[5], r[6], r[7], r[11]) for r in R if r[1] == "piece"] == [("suffix", "14=2", "", "2"), ("suffix", "14=3", "", "-1"), ("prefix", "", "who=1.3", "1"), ("whole", "6=3756", "", "0")]
    assert [r[2:4] for r in R if r[1] == "check"] == [["says:says-1", "yes"]] and "xyz" in (kit / "forms.tsv").read_text(encoding="utf-8")
    assert outside.take_out(kit, "relative") == {k: v for k, v in n.items() if k != "relative answer"} and outside.take_out(kit) == {} and not (kit / "outside.tsv").exists()


def test_case_learned_from_a_source_preposition():
    from lashon.kitengine import classes
    src = {"1": {"6": "70", "8": "10", "14": "3"}, "2": {"6": "1722", "8": "50", "76": "1"}, "3": {"6": "71", "8": "11", "14": "2"}, "4": {"6": "72", "8": "20"}}
    before = {"1": "1722"}; v = lambda g, ask: classes.value(src, before, g, ask)
    assert [v(g, "case") for g in "1234"] == ["6=1722 8=50", None, "14=2", None] and [v(g, "class") for g in "134"] == ["8=10", "8=10", "8=20"]

def test_a_class_for_a_form_the_text_never_showed():
    """Invented: verbs end in 'mek', nouns in 'lar', each shown by many words; 'zu-' stands on twelve forms of ONE verb and says nothing of other words that begin so."""
    from lashon.kitengine import classes
    v, n = ["ba", "de", "gi", "ko", "mu", "pa", "so", "ti", "ra", "ne", "lo", "fi"], ["ab", "ed", "ig", "ok", "um", "ap", "os", "it", "ar", "en", "ol", "if"]
    known = {x + "mek": ("20", "v" + x) for x in v} | {x + "lar": ("10", "n" + x) for x in n} | {"zu" + x: ("20", "one verb") for x in n}
    R = classes.learn(known)
    two = {"tarvon": ("20", "w"), "tarvat": ("20", "w")}; assert any(x[0] == "stem" for x in classes.learn(two, .3)) and not classes.learn(two, .3, stems=False)
    assert classes.say(R, "hatlar")[1] == "10" and classes.say(R, "hatmek")[1] == "20" and classes.say(R, "zurna") is None and classes.say(R, "hatis") is None


def test_the_order_of_words_answers_questions_about_the_language(tmp_path):
    """The table of orders, read by the lines of the questions file: a place of the verb says yes to one and no to the other two; too few cases say nothing."""
    from lashon.kitengine import orders, pieces
    q = tmp_path / "q.lisp"; q.write_text("(order X1 (class 30) (head 10) (relation 2) (says 1 before) (says 2 after) (says 3 either))\n(order X2 (class 50) (head 10) (least 300) (says 1 before))\n"
                                          "(verb-place V1 first (subject 2) (object 3))\n(verb-place V2 middle (subject 2) (object 3))\n(verb-place V3 last (subject 2) (object 3))\n", encoding="utf-8")
    def table(rows):
        p = tmp_path / "orders.tsv"; p.write_text("\n".join("\t".join(map(str, r)) for r in [orders.HEAD, *rows]) + "\n", encoding="utf-8"); return p
    rest = (0, 0, 0)
    last = table([(30, 10, 0, 2, 5, 100, 0, 100, *rest), (50, 10, 0, 9, 100, 100, 0, 0, *rest), (10, 20, 2, 0, 90, 100, 80, 100, *rest), (10, 20, 3, 0, 90, 100, 90, 100, *rest)])
    assert orders.points(last, q) == [("X1", 25, "order", 2), ("V1", 850, "verb-place", 0), ("V2", 850, "verb-place", 0), ("V3", 850, "verb-place", 1)]
    first = table([(10, 20, 2, 0, 10, 100, 0, 100, *rest), (11, 20, 3, 0, 0, 100, 0, 100, *rest)]); assert [z[3] for z in orders.points(first, q)] == [1, 0, 0]
    odd = table([(10, 20, 2, 0, 0, 100, 0, 100, *rest), (10, 20, 3, 0, 100, 100, 90, 100, *rest)]); assert [z[3] for z in orders.points(odd, q)] == [0, 0, 0]
    (tmp_path / "yes.tsv").write_text("question\tshare\tfrom\nX9\t70\tcase\n", encoding="utf-8"); table([(30, 10, 0, 2, 95, 100, 90, 100, *rest)]); got = pieces.answered(tmp_path, tmp_path)
    assert got[:2] == ["question\tshare\tfrom\tanswer", "X9\t70\tcase\t1"] and "GB193\t925\torder\t1" in got


def test_who_acts_on_another_is_read_from_the_verb(tmp_path):
    """The subject of a verb with an object, of a verb that never has one, and the object. Not asked: a passive verb's words, a word of another class, and who acts without an object at a verb that often has one (to say)."""
    from lashon.kitengine import asker
    q = tmp_path / "q.lisp"; q.write_text("(field 572 (from 84) (of 10 11 12) (verb 76) (not 17 3 4) (seldom 7) (acts 2) (acted-on 3))\n", encoding="utf-8"); n = lambda role, verb, kind="10": {"8": kind, "84": role, "76": verb}; v = lambda l, **k: {"8": "20", "6": l, **k}
    src = {**{f"say{i}": v("say") for i in range(5)}, **{f"go{i}": v("go") for i in range(5)}, "bad": v("say", **{"17": "3"}), "bad2": v("go", **{"17": "4"}), "rare": v("run"),
           "a": n("2", "say0"), "b": n("3", "say0"), "c": n("2", "say1"), "d": n("2", "go0"), "e": n("2", "bad"), "f": n("3", "say2", "20"), "g": n("5", "say0"), "h": n("2", "zz"), "i": n("2", "bad2"), "j": n("2", "rare")}
    got = asker.mark(src, q); assert {g: w["572"] for g, w in got.items() if "572" in w} == {"a": "1", "b": "3", "d": "2"}


def test_the_verb_is_told_who_is_acted_on(tmp_path):
    """The person and number of a pronoun as the object, or a noun; nothing at a passive verb, at one with two different objects, or with an object of another class."""
    from lashon.kitengine import asker
    q = tmp_path / "q.lisp"; q.write_text("(field 573 (from 84 3) (of 10 11) (verb-of 76) (not 17 3) (says (1 1 1) (5 2 2)) (else 7))\n", encoding="utf-8"); o = lambda verb, kind="12", **k: {"8": kind, "84": "3", "76": verb, **k}; me, you = {"11": "1", "12": "1"}, {"11": "2", "12": "2"}
    src = {**{f"v{i}": {"8": "20"} for i in range(6)}, "p": {"8": "20", "17": "3"}, "a": o("v0", **me), "b": o("v1", **you), "c": o("v2", "10"), "d": o("v3", **me), "e": o("v3", "11"), "f": o("p", **me), "g": o("v4", "30"), "h": {"8": "12", "84": "2", "76": "v5", **me}}
    got = asker.mark(src, q); assert {g: w["573"] for g, w in got.items() if "573" in w} == {"v0": "1", "v1": "5", "v2": "7"}


def test_silence_is_a_no_only_where_it_is_likely_enough(tmp_path):
    """Nothing found in a text of few different word forms: a no, with its chance. In one of many forms, or with something found, too few cases, or a yes: none. How the words are cut plays no part."""
    from lashon.kitengine import asker
    q = tmp_path / "q.lisp"; line = '(yes X1 (share 5) (from past (where "0 suffix")))\n'; q.write_text(line + '(silence (bar 80) (cases 100) (weights -4044 952 -581 -817) (world (X1 60)))\n', encoding="utf-8")
    rep = lambda found, variety, cases=500: {"variety": variety, "questions": {"past": {"with the answer": cases, "carried": {"15=2": {"0 suffix": found}}}}}
    got = asker.no(q, rep(0, .06)); assert [(z[0], z[2], z[3]) for z in got] == [("X1", "silence", 0)] and got[0][1] >= 800
    for other in (rep(.04, .3), rep(0, .45), rep(0, .06, cases=20), rep(.2, .06), rep(0, 0)): assert asker.no(q, other) == []
    assert asker.yes(q, rep(.2, .06)) == [("X1", 200, "past")]
    q.write_text(line, encoding="utf-8"); assert asker.no(q, rep(0, .06)) == []
    W = {"MAT 1:1": {0: {0: "ka", 1: "n"}, 1: {0: "kan"}, 2: {0: "7"}, 3: {0: "mo"}}, "GEN 1:1": {0: {0: "zu"}}}; assert asker.variety(W, {"MAT 1:1"}) == .6667 and asker.variety(W, set()) == 0


def test_the_new_testament_may_speak_against_a_sure_answer_of_the_tanakh(tmp_path):
    """Two endings that the Tanakh is sure of: the one the New Testament bears out stays sure, the one it contradicts stays as a row but is not sure; one it hardly has is left as it is."""
    from lashon.kitengine import pieces
    for d in ("made", "own", "other"): (tmp_path / d).mkdir()
    head = "question\twrites\twhere\tletters\tplace\todds\tseen\tof\thalves\theld\theld of\tsure\n"; (tmp_path / "own" / "asked.tsv").write_text(head, encoding="utf-8")
    (tmp_path / "other" / "asked.tsv").write_text(head + "".join(f"person\t11={v}\t0\t{x}\tsuffix\t9\t30\t40\t2\t.9\t30\t1\n" for x, v in (("ka", 1), ("mo", 2), ("zi", 1))), encoding="utf-8")
    text, links = [], []; src = {"1": {"8": "20", "11": "1"}, "2": {"8": "20", "11": "1"}}
    for i in range(1, 9):
        for t, (x, g) in enumerate((("ka", "1"), ("mo", "2"), *((("zi", "2"),) if i == 1 else ()))):
            text += [f"MAT 1:{i}\t{t}\t0\tstem{t}\tw\tstem", f"MAT 1:{i}\t{t}\t1\t{x}\tw\tsuffix"]; links.append(f"MAT 1:{i}\t{t}\t0\t{g}\tword\t3\t1")
    (tmp_path / "words.tsv").write_text("verse\tt\tp\tpart\ttoken\tslot\n" + "\n".join(text) + "\n", encoding="utf-8")
    (tmp_path / "made" / "links.tsv").write_text("verse\tt\tp\tsource\tslot\tgrade\tshare\n" + "\n".join(links) + "\n", encoding="utf-8"); (tmp_path / "made" / "signs.tsv").write_text("letters\tplace\twhere\tslot\tvalue\tratio\tseen\tof\n", encoding="utf-8")
    also = [("hbo", tmp_path / "other")]; no = pieces.contradicted(also, tmp_path / "made", tmp_path / "words.tsv", src); assert no == {("mo", "suffix", "0", "11=2")}
    rows = pieces.sayings(tmp_path / "made", tmp_path / "own", lambda x: x, also, (), no); assert {r[1]: r[8] for r in rows} == {"ka": 1, "mo": 0, "zi": 1}


def test_the_tanakh_of_the_same_text_is_asked_in_the_kits_own_cut(tmp_path, monkeypatch):
    """Both steps get the kit's own cut and the other source; a text without these books, or with too few verses of them, or no such source: nothing is asked."""
    from lashon.kitengine import asker, engine
    monkeypatch.delenv("LASHON_KITENGINE_SOURCE", raising=False); monkeypatch.setitem(engine.SET["paths"], "sources", {"hbo": {}}); calls = []
    def text(name, book, n):
        p = tmp_path / name; p.write_text("verse\tt\tp\tpart\ttoken\tslot\n" + "".join(f"{book} 1:{i}\t0\t0\tka\tka\twhole\n" for i in range(1, n + 1)), encoding="utf-8"); return p
    both = text("both.tsv", "GEN", 5); call = lambda c, **k: calls.append((c[3], c[4], c[-1]))
    assert asker.other_part(both, tmp_path / "o", least=5, call=call) == [("hbo", tmp_path / "o" / "asked")]
    assert calls == [("slots", str(both.resolve()), "--source=hbo"), ("ask", str(both.resolve()), "--source=hbo")]
    assert asker.other_part(both, tmp_path / "p", call=call) == [] and asker.other_part(text("new.tsv", "MAT", 9), tmp_path / "p", least=5, call=call) == [] and len(calls) == 2 and not (tmp_path / "p").exists()
    monkeypatch.setitem(engine.SET["paths"], "sources", {}); assert asker.other_part(both, tmp_path / "p", least=5, call=call) == []
