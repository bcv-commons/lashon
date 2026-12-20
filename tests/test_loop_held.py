"""A word for a tense does not take the place of its own verb ("is" is the verb "to be", and the tense only beside another verb)."""
import pytest

from lashon.loop import fast, invented, model as M, persons, run as R
from test_loop_chain import true_state


def verse(*verbs, tgt, held=True):
    """Verbs of one clause, each with its tense as a form word."""
    src = [(x, "V", "3s", "c", f"c {i}", (), -1, ()) for i, x in enumerate(verbs)]
    v = {"id": "A 1:1", "src": src, "tgt": tgt}
    return persons.with_silent([v], ("tense",), {"A 1:1": [("tense", "present", i) for i in range(len(verbs))]}, held)[0]


def test_is_goes_to_the_verb_to_be_and_to_the_tense_only_beside_another_verb():
    state = M.empty() | {"rows": {"x:be": {"hai": 20}, "x:go": {"ja": 20}, "@t:present": {"hai": 200}}, "events": {}, "hows": {}}
    base = M.Base([{"tgt": ["hai", "ja"] * 50 + ["so"] * 900}])
    read = lambda v: [k and v["src"][k[0]][M.X] for k in M.encode(v, M.Prices(state, seen={"x:be": 60, "x:go": 25, "@t:present": 220}), base)[1]]
    assert read(verse("x:be", tgt=["hai"], held=False)) == ["@t:present"] and read(verse("x:be", tgt=["hai"])) == ["x:be"]
    for tgt in (["ja", "hai"], ["hai", "ja"]):       # before or after its verb: the same
        assert sorted(read(verse("x:go", tgt=tgt))) == ["@t:present", "x:go"]
    assert read(verse("x:unknown", tgt=["hai"])) == ["@t:present"]          # a verb the kit cannot say holds nothing back


@pytest.mark.skipif(not fast.program(), reason="the Rust reader is not built")
def test_both_readers_agree_on_held_words():
    verses, truth = invented.make(741, verses=120, verbs=40, person="front", order="SVO", inside=.5, tenses=5, told=True)
    marks = {v["id"]: [("tense", v["forms"][i]["tense"], i) for i in v.get("forms", {})] for v in verses}
    said = [{**v, "tgt": [w for w in v["tgt"]] + ["ma" + f["tense"] for f in v.get("forms", {}).values()]} for v in persons.with_silent(verses, ("tense",), marks, True)]
    assert any(len(w) > M.TOLD and w[M.TOLD].startswith(M.HELD) for v in said for w in v["src"]) and not R.reader_told(said)
    slow, quick = (R.Reader(said, {**R.SETTINGS, "workers": 1, "engine": e}) for e in ("python", "rust"))
    state = true_state(verses, truth)
    for x in {w[M.X] for v in said for w in v["src"] if persons.silent(w[0])}:
        state["rows"][x] = {"ma" + x.split(":")[1]: 9}
    for soft in (.3, .1, "rows", 0, 0):
        a, b = slow.trial(state, soft), quick.trial(state, soft)
        assert a == b
        state = a
    a, b = slow.read(state), quick.read(state)
    slow.close(), quick.close()
    assert any(x.startswith("@t") for x in state["rows"]) and a["length"] == b["length"] and a["counts"]["rows"] == b["counts"]["rows"] and a["counts"]["saved"].keys() == b["counts"]["saved"].keys()
