"""The kit engine on a small invented text (its pieces are modelled on pieces that real languages have)."""
import os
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
