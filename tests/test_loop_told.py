"""What the source says of a word beside its cell (the tense of a verb) tells which middles it takes: one list of middles, the uses by tense."""
import math

import pytest

from lashon.loop import fast, invented, model as M, real, run as R
from test_loop_chain import ONE, settled

LONG = {"verses": 500, "verbs": 120, "person": "front", "order": "SVO", "inside": .5, "tenses": 5, "told": True}


def noted(verses, value=lambda v, i: v["forms"][i]["tense"]):
    return [real.with_told(v, {i: value(v, i) for i in v.get("forms", {})}) for v in verses]


def test_leaning_on_the_common_table():
    common = {"li": 60, "na": 30, "": 10}
    got = M.leaning({"li": 20}, common)
    assert math.isclose(sum(share for share, _, _ in got.values()), sum(q for *_, q in got.values()) * 10 / 30 + 20 / 30) and got["li"][0] > .85 and got["na"][0] < .15
    assert M.told_cost({}, common) == 1.0 and M.told_cost({"li": 20}, common) > 1
    plain = lambda own: -sum(n * math.log2(M.leaning({}, common)[m][0]) for m, n in own.items())
    told = lambda own: M.told_cost(own, common) - sum(n * math.log2(M.leaning(own, common)[m][0]) for m, n in own.items())
    assert told({"li": 60}) < plain({"li": 60}) and told({"li": 60, "na": 30, "": 10}) > plain({"li": 60, "na": 30, "": 10})


def test_tense_is_taken_up_where_the_language_marks_it_and_only_there():
    import random
    verses, truth = invented.make(741, **LONG)
    for value, taken in ((lambda v, i: v["forms"][i]["tense"], True), (lambda v, i: random.Random(f"{v['id']} {i}").choice("abcd"), False)):
        reader, now = settled(noted(verses, value), truth)
        batch, new = R.one_by_one(reader, now, R.propose_told(reader, now), .9999 * now["length"]["total"])
        reader.close()
        assert bool(batch) is taken
        if taken:
            assert new["length"]["total"] < now["length"]["total"] - 100 and len({max(t, key=t.get) for k, t in new["state"]["told"].items() if k.startswith("front|v|")}) >= 6


@pytest.mark.skipif(not fast.program(), reason="the Rust reader is not built")
def test_both_readers_agree_on_told_middles():
    verses, truth = invented.make(741, **{**LONG, "verses": 120, "verbs": 40})
    slow, quick = (R.Reader(noted(verses), {**R.SETTINGS, "workers": 1, "engine": e}) for e in ("python", "rust"))
    state = settled(noted(verses), truth)[1]["state"]
    state = R.changed(state, [("told", side, "", sorted(R.reader_told(noted(verses))["v"])) for side in state["mids"] if side.endswith("|v")])
    for soft in (.3, .1, "rows", 0, 0):
        a, b = slow.trial(state, soft), quick.trial(state, soft)
        assert a == b
        state = a
    a, b = slow.read(state), quick.read(state)
    slow.close(), quick.close()
    assert state["told"] and a["length"] == b["length"] and a["counts"]["told"] == b["counts"]["told"]
