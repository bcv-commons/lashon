"""The Hebrew translation as a source: parts of words stand for themselves, with owner, links, forms and names."""
from lashon.loop import glass, model as M

HEAD = "id verse lexeme class person number gender state stem form clause head rel name other".split()
ROWS = [  # and-he-said Joshua to son-his
    (1, "MAT 1:1", "hbo:and", 51, 0, 0, 0, 0, 0, "", 7, 2, "cjpCLx:0", 0, ""),
    (2, "MAT 1:1", "hbo:say", 20, 3, 1, 1, 0, 1, "wayyiqtol", 7, 0, "root", 0, "3004:a"),
    (3, "MAT 1:1", "hbo:joshua", 10, 0, 1, 1, 0, 0, "", 7, 2, "s", 1, "2424:b"),
    (4, "MAT 1:1", "hbo:to", 50, 0, 0, 0, 0, 0, "", 7, 5, "PrepNp:0", 0, ""),
    (5, "MAT 1:1", "hbo:son", 10, 0, 1, 1, 0, 0, "", 7, 2, "pp", 0, "5207:c"),
    (6, "MAT 1:1", "hbo:he", 12, 3, 1, 1, 0, 0, "", 7, 5, "NPofNP:1", 0, "846:d"),
]


def config(folder):
    table = folder / "one.tsv"
    table.write_text("\n".join("\t".join(map(str, r)) for r in [HEAD, *ROWS]) + "\n", encoding="utf-8")
    return {"glass": {"table": str(table)}}


def test_parts_of_words_stand_for_themselves(tmp_path):
    c = config(tmp_path)
    (verse, src), = glass.source(c).items()
    assert verse == "MAT 1:1" and [w[M.X] for w in src] == ["hbo:and", "hbo:say", "hbo:joshua", "hbo:to", "hbo:son", "hbo:p3s"]
    assert [w[M.CAT] for w in src] == ["c", "V", "S", "c", "A", "P"]
    assert src[1][M.CELL] == "3s" and src[4][5] == (5,) and src[5][6] == 4          # the joined pronoun is the owner of the son
    assert (4, "6<") in src[3][7] and (3, "6>") in src[4][7]          # the preposition hangs on its noun
    assert src[3][4] == src[4][4]          # and stands in the same group


def test_form_of_the_verb_kinds_and_names(tmp_path):
    c = config(tmp_path)
    assert glass.marks_of(c, {"MAT 1:1"}) == {"MAT 1:1": [("tense", "wayyiqtol", 1)]}
    assert glass.kinds(c) == {"hbo:and": "other", "hbo:say": "verb", "hbo:joshua": "name", "hbo:to": "other", "hbo:son": "noun", "hbo:p3s": "other"}
    assert glass.names(c, {"2424": "Iesous"}) == {"hbo:joshua": "Iesous"}


def test_proposals_are_what_all_glasses_have_and_the_first_kit_lacks(tmp_path):
    rows = [(i, f"MAT 1:{i}", "hbo:say", 20, 3, 1, 1, 0, 1, "qatal", 7, 0, "root", 0, "3004:a") for i in range(1, 6)]
    for name in ("one.tsv", "two.tsv"):
        (tmp_path / name).write_text("\n".join("\t".join(map(str, r)) for r in [HEAD, *rows]) + "\n", encoding="utf-8")
    one, two = str(tmp_path / "one.tsv"), str(tmp_path / "two.tsv")
    kits = {one: {"rows": {"hbo:say": {"sem": 4, "amb": 3, "x": 1}}}, two: {"rows": {"hbo:say": {"sem": 2, "amb": 2}}}}
    assert glass.proposals({"rows": {"grc:3004": {"sem": 9}}}, kits) == [("row", "grc:3004", "amb", glass.TOLD)]
