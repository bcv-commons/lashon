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


def test_the_loop_is_the_same_in_every_process(tmp_path):
    """Python orders sets differently at each start; nothing may hang on that."""
    code = "import sys, hashlib, json\nfrom lashon.loop import invented, run as R\nv, _ = invented.make(322, verses=150)\nr = R.loop(v, sys.argv[1], {'workers': 1, 'engine': sys.argv[2], 'shakes': 1})\nprint(hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest())"
    ends = {subprocess.run([sys.executable, "-c", code, str(tmp_path / f"{n}"), engine], env={**os.environ, "PYTHONHASHSEED": str(n), "PYTHONPATH": os.pathsep.join(p for p in sys.path if p)}, capture_output=True, text=True, check=True).stdout
            for n, engine in ((1, "python"), (2, "python"), (3, "rust"))}
    assert len(ends) == 1
