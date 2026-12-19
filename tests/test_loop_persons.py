"""The person inside a verb said as a word of its own."""
import pytest

from lashon.loop import account as A, invented, model as M, persons, run as R
from test_loop import ONE, true_state


def learned(verses, truth, engine="auto"):
    """From a kit that knows everything but the persons: what the round for rows finds, in one go."""
    import random
    reader = R.Reader(verses, {**R.SETTINGS, **ONE, "engine": engine})
    now = reader.settle(true_state(verses, truth))
    new = reader.settle(R.changed(now["state"], R.propose("rows", reader, now, random.Random(1))), hot=False)
    reader.close()
    return now, new, reader


@pytest.fixture(scope="module")
def spoken():
    return invented.make(421, order="SOV", person="none", verses=700, pronoun=.9)


def own(state):
    return {x: t for x, t in state["rows"].items() if x.startswith("@")}


def test_the_words_stand_last_and_only_where_no_subject_is():
    src = [("v1", "V", "1s", "a", "aV", (), -1), ("n1", "S", "n:s:", "b", "bS", (), -1), ("v2", "V", "3s", "b", "bV", (), -1), ("v3", "W", "participle", "c", "cV", (), -1), ("v4", "V", "2p!", "d", "dV", (), -1, ((0, "7<"),))]
    new = persons.with_persons([{"id": "1", "src": src, "tgt": ["x"]}])[0]["src"]
    assert new[:5] == src
    assert [(w[M.X], w[M.PART]) for w in new[5:]] == [("@1s", "aV"), ("@2p!", "dV")]
    assert len(new[6]) == 8 and len(new[5]) == 7


def test_the_loop_finds_the_word_of_each_person(spoken):
    verses, truth = spoken
    _, without, _ = learned(verses, truth)
    _, new, reader = learned(persons.with_persons(verses), truth)
    assert {x: max(t, key=t.get) for x, t in own(new["state"]).items()} == {"@" + c: w for c, w in truth["pronouns"].items()}
    assert new["length"]["total"] < .97 * without["length"]["total"]
    with_ = persons.with_persons(verses)
    a, b = (A.account(v, s["state"], M.Base(v), M.occurrences(v)) for v, s in ((with_, new), (verses, without)))
    assert a["clauses closed"] > 1.2 * b["clauses closed"]
    assert sum(a["source words"].values()) == sum(b["source words"].values())        # what the source has not is not counted


def test_a_language_without_them_gets_none():
    for choice in ({"person": "front"}, {"person": "none"}):
        verses, truth = invented.make(422, order="SOV", verses=700, **choice)
        _, without, _ = learned(verses, truth)
        _, new, _ = learned(persons.with_persons(verses), truth)
        assert not own(new["state"])
        assert new["length"]["total"] < 1.002 * without["length"]["total"]


def test_mixed_up_nothing_is_found(spoken):
    verses, truth = spoken
    _, new, _ = learned(invented.mixed(persons.with_persons(verses)), truth)
    assert not own(new["state"])


def test_both_programs_give_the_same(spoken):
    verses, truth = spoken
    verses = persons.with_persons(verses[:250])
    one, two = (learned(verses, truth, e)[1] for e in ("python", "rust"))
    assert one["state"] == two["state"] and one["length"] == two["length"]


def test_tense_and_case_said_as_words_are_found():
    verses, truth = invented.make(424, order="SOV", verses=700, auxiliary=.9, casing=.9)
    marks = {v["id"]: v["marks"] for v in verses if "marks" in v}
    with_ = persons.with_silent(verses, ("tense", "case"), marks)
    _, without, _ = learned(verses, truth)
    _, new, _ = learned(with_, truth)
    best = {x[3:]: max(t, key=t.get) for x, t in own(new["state"]).items()}
    assert best == {**truth["tense words"], **truth["case words"]}
    assert new["length"]["total"] < .97 * without["length"]["total"]
    only = persons.with_silent(verses, ("case",), marks)
    assert {w[M.X][:3] for v in only for w in v["src"] if persons.silent(w[M.X])} == {"@k:"}


def test_marks_that_the_language_does_not_say_stay_silent():
    verses, truth = invented.make(424, order="SOV", verses=700, auxiliary=1e-9, casing=1e-9)
    marks = {v["id"]: v["marks"] for v in verses if "marks" in v}
    _, new, _ = learned(persons.with_silent(verses, persons.KINDS, marks), truth)
    assert not own(new["state"])
