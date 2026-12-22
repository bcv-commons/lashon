"""Numbers for tables and fields; names as a layer beside them, in any language."""
from lashon.trees import greek, hebrew, numbers, registry as R


def test_every_table_and_every_column_has_a_number():
    assert sorted(R.TABLE.values()) == sorted(numbers.TABLES)
    for cols in (greek.WORD_COLUMNS, greek.NODE_COLUMNS, hebrew.WORD_COLUMNS, hebrew.NODE_COLUMNS):
        assert all(c in R.BY_NAME for c in cols), [c for c in cols if c not in R.BY_NAME]
    assert len(R.BY_NAME) == len(R.FIELD)


def test_a_table_reads_the_same_in_another_language(tmp_path):
    src = tmp_path / "words.tsv"
    src.write_text("id\tclass\trole\tperson\n7\t10\t2\t0\n8\t20\t1\t3\n")
    R.numbered(src, tmp_path / "n.tsv")
    assert (tmp_path / "n.tsv").read_text().splitlines()[0] == "1\t8\t9\t11"
    assert R.view(tmp_path / "n.tsv").splitlines() == ["id\tclass\trole\tperson", "7\tnoun\tsubject\t-", "8\tverb\tverb\tthird"]
    R.write_names(tmp_path / "names.en.tsv")
    other = tmp_path / "names.xx.tsv"
    turned = {"noun": "nimi", "verb": "kitenzi", "subject": "kiima", "class": "aina", "third": "ya tatu"}
    lines = (tmp_path / "names.en.tsv").read_text().splitlines()
    other.write_text("\n".join([lines[0]] + [l.rsplit("\t", 1)[0] + "\t" + turned[l.rsplit("\t", 1)[1]] for l in lines[1:] if l.rsplit("\t", 1)[1] in turned]) + "\n")
    seen = R.view(tmp_path / "n.tsv", "xx", other).splitlines()
    assert seen[0] == "id [en]\taina\trole [en]\tperson [en]" and seen[1] == "7\tnimi\tkiima\t-" and seen[2].split("\t")[1] == "kitenzi"
    assert ("field", 0, 1) in R.missing(other) and ("value", 2, 10) not in R.missing(other)


def test_groups_take_their_class_from_the_group_table(tmp_path):
    src = tmp_path / "groups.tsv"
    src.write_text("id\tclass\n1\t200\n")
    assert R.view(src).splitlines()[1] == "1\tclause"
