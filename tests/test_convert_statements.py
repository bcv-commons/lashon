"""The converter (lashon.convert.statements): decoded rules into statements, on made-up tables; counts only come out."""
import json

from lashon.convert import statements as S

LINE = lambda **kw: {"node": "word", **kw}
TABLES = {
    "Rules_Transfer": [
        {"id": 1, "active": True, "structures": [
            {"n": 1, "output": [LINE(op="insert", target_words=[{"id": 7, "root": "aa"}]), LINE(op="delete")]},
            {"n": 2, "output": [LINE(new=True, target_text="bb")]}]},
        {"id": 2, "active": True, "structures": [{"n": 1, "output": [LINE(op="delete"), LINE(op="insert")]}]},
        {"id": 3, "active": False, "structures": [{"n": 1, "output": [LINE(op="insert", target_words=[{"id": 1, "root": "zz"}])]}]},
        {"id": 4, "active": True, "structures": [{"n": 1, "output": [LINE(target_words=[{"id": 2, "root": "cc"}])]}]}],
    "Rules_Spellout": [
        {"id": 1, "active": True, "rule_type": "simple", "modification": "suffix", "morpheme": {"text": "dd"}},
        {"id": 2, "active": True, "rule_type": "table", "modification": "prefix",
         "body": {"layers": [{"cells": [["ee", ""], ["ff"]]}]}},
        {"id": 3, "active": True, "rule_type": "morphophonemic", "modification": "prefix", "body": {"affix": "x"}},
        {"id": 4, "active": True, "rule_type": "form selection", "modification": "prefix"},
        {"id": 5, "active": True, "rule_type": "simple", "modification": "something new", "morpheme": {"text": "q"}},
        {"id": 6, "active": True, "rule_type": "simple", "modification": "add word", "morpheme": {"text": "gg"}}],
    "Rules_TenseAspectMood": [{"id": 1, "active": True, "when": {}, "then": {"set": []}}],
    "Rules_FindReplace": [{"id": 1, "active": True, "find": "a", "replace": "b"}],
    "Rules_PhraseStructure": [{"id": 1, "active": True}],
    "Rules_Groups": [{"id": 1}],
    "Rules_SomethingNew": [{"id": 1, "active": True}],
}


def test_statements_and_classes():
    made, counts = S.convert(TABLES, "xxx")
    got = {(s["rule_key"], s["structure"], s["template"], tuple(s["forms"]), s.get("side")) for s in made}
    assert got == {
        ("tbta:xxx/Transfer/1", 1, "word", ("aa",), None), ("tbta:xxx/Transfer/1", 2, "word", ("bb",), None),
        ("tbta:xxx/Transfer/4", 1, "choice", ("cc",), None),
        ("tbta:xxx/Spellout/1", None, "affix", ("dd",), "suffix"),
        ("tbta:xxx/Spellout/2", None, "affix", ("ee",), "prefix"), ("tbta:xxx/Spellout/2", None, "affix", ("ff",), "prefix"),
        ("tbta:xxx/Spellout/6", None, "word", ("gg",), None)}
    assert {k: counts[k] for k in S.UNREAD} == {"inactive": 1, "no_surface_form": 1, "form_by_table": 1, "sound_rule": 2,
                                                "order": 1, "feature_only": 1, "bookkeeping": 1, "shape_not_read": 2}
    assert counts["rules_with_a_statement"] == 5


def test_only_counts_are_shown(tmp_path, capsys):
    source = tmp_path / "rules.json"
    source.write_text(json.dumps({"tables": TABLES}), encoding="utf-8")
    assert S.main([str(source), "xxx", "--out", str(tmp_path / "out")]) == 0
    seen = capsys.readouterr()
    assert seen.out == "" and seen.err == ""
    table = json.loads((tmp_path / "out" / "table.json").read_text())
    assert list(table) == list(S.ROWS) and table["rules"] == {"count": 15} and table["statements_affix"] == {"count": 3}
    lines = [json.loads(line) for line in (tmp_path / "out" / "statements.jsonl").read_text().splitlines()]
    assert len(lines) == 7 and all(line["origin"] == "tbta" and line["converter"] == S.VERSION for line in lines)
