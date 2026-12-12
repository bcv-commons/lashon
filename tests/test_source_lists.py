"""The central lists of small source words (lashon.base.source_lists) and the reader of the class table (source_classes)."""
import hashlib

import pytest

from lashon.base import source_classes as SC
from lashon.base import source_lists as SL
from lashon.repairs import small_word_reattach as S
from lashon.repairs import trust_score as T


def _sum(ids) -> str:
    return hashlib.sha256(" ".join(sorted(ids)).encode()).hexdigest()[:12]


# hand-1 is the membership the modules carried until 2026-12-12: these sums were taken from the committed lists (70ea772)
FROZEN = {
    ('trust_score', 'ART'): (2, 'a38dd8f42307'),
    ('trust_score', 'PREP'): (35, '1c1cb27a3e4b'),
    ('trust_score', 'CONJ'): (29, 'e79e6b0bd7db'),
    ('trust_score', 'PRON'): (29, '38871542b115'),
    ('small_word_reattach', 'ART'): (2, 'a38dd8f42307'),
    ('small_word_reattach', 'PRON'): (8, '05dfc3db51c6'),
    ('split_gen', 'NEG_GRC'): (13, 'df2c030096b9'),
    ('split_gen', 'PRON_GRC'): (6, 'c34395c19166'),
}


def test_hand_1_never_changes():
    got = {(c, n): (len(ids), _sum(ids)) for c in ("trust_score", "small_word_reattach", "split_gen") for n, ids in SL.lists(c, "hand-1").items()}
    assert got == FROZEN


def test_the_modules_read_hand_1_by_default():
    assert SL.DEFAULT == "hand-1"
    assert (T.ART, T.PREP, T.CONJ, T.PRON) == tuple(SL.lists("trust_score")[n] for n in ("ART", "PREP", "CONJ", "PRON"))
    assert (S.ART, S.PRON) == tuple(SL.lists("small_word_reattach")[n] for n in ("ART", "PRON"))


def test_hand_2_is_hand_1_with_the_confirmed_faults_corrected():
    a, b = SL.lists("trust_score", "hand-1"), SL.lists("trust_score", "hand-2")
    assert b["ART"] == a["ART"]
    assert (a["CONJ"] - b["CONJ"], b["CONJ"] - a["CONJ"]) == ({"hbo:2050a"}, {"hbo:2050d"})
    assert (a["PRON"] - b["PRON"], b["PRON"] - a["PRON"]) == ({"hbo:3509a", "grc:2249", "grc:5210"}, set())
    assert b["PREP"] == a["PREP"] and b["PREP_LATE"] == {"hbo:3509a"} and "PREP_LATE" not in a      # tested after the conjunctions
    assert SL.versions("small_word_reattach") == ["hand-1"]
    with pytest.raises(KeyError):
        SL.lists("small_word_reattach", "hand-2")


def test_a_table_that_is_not_the_pinned_file_is_refused(tmp_path, monkeypatch):
    d = tmp_path / SC.PINS["0.2"][0]
    d.mkdir()
    (d / "classes.tsv").write_text("lexeme\toccurrences\tclass\tclass_share\tfunction\tfunction_share\tbasis\ngrc:1\t1\tnoun\t1.0\t\t\t\n", encoding="utf-8")
    monkeypatch.setenv("LASHON_SOURCE_CLASSES_DIR", str(tmp_path))
    SC.load.cache_clear()
    with pytest.raises(ValueError, match="pin"):
        SC.load("0.2")
    SC.load.cache_clear()


def test_function_sets_of_the_pinned_table():
    if not SC.table_path().exists():
        pytest.skip("the source project's class table is not on this machine")
    neg = SC.function_set({"negation"})
    assert {"hbo:3808", "grc:3756", "grc:3762"} <= neg and "grc:2532" not in neg
    assert SC.function_set({"negation"}, side="grc") == {l for l in neg if l.startswith("grc:")}
    assert SC.function_set({"article"}, version="0.3") == SC.function_set({"article"})       # first functions: the same in 0.2 and 0.3


def test_table_version_equals_the_step_c1_candidate():
    from lashon.base import source_classes
    try:
        source_classes.load("0.2")
    except (FileNotFoundError, OSError):
        import pytest; pytest.skip("the class table is not on this machine")
    t = SL.lists("trust_score", "table-0.2")
    assert {k: len(v) for k, v in t.items()} == {"ART": 6, "PREP": 84, "CONJ": 82, "PRON": 109, "PREP_LATE": 1}
    assert "table-0.2" in SL.versions("trust_score") and "table-0.2" not in SL.versions("split_gen")
    import pytest
    with pytest.raises(KeyError):
        SL.lists("small_word_reattach", "table-0.2")
