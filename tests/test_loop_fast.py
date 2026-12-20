"""The Rust reader gives exactly what the Python reader gives: counts, bits and proposals, to the last digit."""
import os
import random
import subprocess
import sys

import pytest

from lashon.loop import fast, invented, model as M, run as R

pytestmark = pytest.mark.skipif(not fast.program(), reason="the Rust reader is not built (see lashon/loop/fast.py)")


@pytest.mark.parametrize("choice", [{"order": "SOV"}, {"of": "on_owner"}, {"of": "on_owned", "person": "end", "order": "VSO"}, {"tails": ("a", "eni", "wa")}])
def test_both_readers_are_the_same(choice):
    verses, _ = invented.make(321, verses=250, **choice)
    slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e}) for e in ("python", "rust"))
    state = slow.trial(M.empty(), 0)
    try:
        for n, kind in enumerate([*R.KINDS, *R.KINDS]):
            a, b = slow.read(state), quick.read(state)
            assert a == b
            assert {k: slow.worth(state)[k] for k in ('rows', 'saved')} == {k: quick.worth(state)[k] for k in ('rows', 'saved')}
            batches = [R.propose(kind, r, now, random.Random(n)) for r, now in ((slow, a), (quick, b))]
            assert batches[0] == batches[1]
            state = R.changed(state, batches[0])
            for mode in (.9, .3, "rows", 0, 0):
                one, two = slow.trial(state, mode), quick.trial(state, mode)
                assert one == two
                state = one
            assert slow.settle(state, hot=n < 2) == quick.settle(state, hot=n < 2)
        assert len(state["rows"]) > 20
    finally:
        slow.close()
        quick.close()


@pytest.mark.parametrize("choice", [{"order": "SOV"}, {"of": "on_owner"}, {"tails": ("a", "eni", "wa")}])
def test_the_links_of_every_verse_are_the_same(choice):
    """The fast engine as the aligner: also for verses the kit was not learned from."""
    verses, _ = invented.make(77, verses=300, **choice)
    own, others = verses[:200], verses[200:]
    reader = R.Reader(own, {**R.SETTINGS, "workers": 1, "engine": "python"})
    state, n = reader.trial(M.empty(), 0), 0
    for kind in R.KINDS:
        state = reader.trial(R.changed(state, R.propose(kind, reader, reader.read(state), random.Random(1))), .3)
    base, seen = M.Base(own), M.occurrences(own)
    prices = M.Prices(state, seen=seen)
    for part in (own, others):
        run = fast.Process([{**v, "groups": M.groups(v["src"])} for v in part], base, 6, 2)
        got = run.links(state, seen)
        run.close()
        assert got == [M.encode(v, prices, base)[1] for v in part]
        n += sum(isinstance(k, tuple) for links in got for k in links)
    assert n > 100


def test_the_loop_is_the_same_in_every_process(tmp_path):
    """Python orders sets differently at each start; nothing may hang on that."""
    code = "import sys, hashlib, json\nfrom lashon.loop import invented, run as R\nv, _ = invented.make(322, verses=150)\nr = R.loop(v, sys.argv[1], {'workers': 1, 'engine': sys.argv[2], 'shakes': 1})\nprint(hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest())"
    ends = {subprocess.run([sys.executable, "-c", code, str(tmp_path / f"{n}"), engine], env={**os.environ, "PYTHONHASHSEED": str(n), "PYTHONPATH": os.pathsep.join(p for p in sys.path if p)}, capture_output=True, text=True, check=True).stdout
            for n, engine in ((1, "python"), (2, "python"), (3, "rust"))}
    assert len(ends) == 1


def test_settling_tells_no_more_than_is_asked_for():
    verses, _ = invented.make(323, verses=250)
    reader = R.Reader(verses, {**R.SETTINGS, "workers": 2, "engine": "rust"})
    try:
        state = R.changed(M.empty(), R.propose("rows", reader, reader.read(reader.trial(M.empty(), 0)), random.Random(1)))
        whole = reader.settle(state, hot=False)
        total = whole["length"]["total"]
        some = reader.settle(state, hot=False, want="state")
        assert some["state"] == whole["state"] and some["length"] == whole["length"] and not some["left"]
        assert reader.settle(state, hot=False, below=total)["length"] == whole["length"]             # not under it: nothing else is told
        assert not reader.settle(state, hot=False, below=total)["state"]["rows"]
        assert reader.settle(state, hot=False, below=total + 1) == whole
    finally:
        reader.close()


def test_what_is_remembered_of_stems_does_not_change_a_reading():
    """The reader remembers where stems stand from reading to reading: after many other states it reads the first one as a fresh reader does."""
    verses, _ = invented.make(324, verses=250, tails=("a", "eni", "wa"))
    used, fresh = (R.Reader(verses, {**R.SETTINGS, "workers": 2, "engine": "rust"}) for _ in range(2))
    words, rng = sorted({w for v in verses for w in v["tgt"]}), random.Random(5)
    try:
        first = used.settle(R.changed(M.empty(), R.propose("rows", used, used.read(used.trial(M.empty(), 0)), rng)))["state"]
        for _ in range(12):
            other = R.changed(first, [("row", x, w[k:] or w, 2) for x in first["rows"] for w, k in [(rng.choice(words), rng.randrange(3))]])
            used.read(other)
        assert used.read(first) == fresh.read(first)
    finally:
        used.close()
        fresh.close()
