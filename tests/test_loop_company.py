"""Words that keep company with a kind of linked word: a helping verb that no source word stands for."""
import pytest

from lashon.loop import account as A, invented, model as M, run as R
from test_loop import ONE, true_state


@pytest.fixture(scope="module")
def helped():
    return invented.make(411, order="SOV", verses=500, helper=.8)


def test_the_round_finds_the_helping_words_and_nothing_else(helped):
    verses, truth = helped
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    now = reader.settle(true_state(verses, truth))
    batch = R.propose_company(reader, now)
    new = reader.settle(R.changed(now["state"], batch), hot=False)
    reader.close()
    found = {(k, w) for k, t in new["state"]["company"].items() for w in t}
    assert found == set(truth["helpers"].items())           # and no chance word rides along
    assert new["length"]["total"] < .97 * now["length"]["total"]
    a = A.account(verses, new["state"], reader.base, reader.seen)
    b = A.account(verses, now["state"], reader.base, reader.seen)
    assert a["clauses closed"] > b["clauses closed"] and a["letters"]["own"] > 0


def test_a_language_without_them_gets_none():
    verses, truth = invented.make(412, order="SOV", verses=500)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    now = reader.settle(true_state(verses, truth))
    new = reader.settle(R.changed(now["state"], R.propose_company(reader, now)), hot=False)
    reader.close()
    assert {w for t in new["state"]["company"].values() for w in t} <= {truth["between"]}      # the "of" of a noun that was left unsaid
    assert new["length"]["total"] > .995 * now["length"]["total"]


def test_both_programs_give_the_same(helped):
    verses, truth = helped
    state, got = true_state(verses, truth), {}
    for engine in ("python", "rust"):
        reader = R.Reader(verses, {**R.SETTINGS, **ONE, "engine": engine})
        now = reader.settle(state)
        new = reader.settle(R.changed(now["state"], R.propose_company(reader, now)), hot=False)
        got[engine] = new["state"], new["length"]["total"], now["after"], dict(new["length"])
        reader.close()
    assert got["python"][0] == got["rust"][0] and got["python"][2] == got["rust"][2]
    assert got["python"][3] == pytest.approx(got["rust"][3], abs=1e-6)
