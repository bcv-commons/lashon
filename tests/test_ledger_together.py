# SPDX-License-Identifier: MIT
"""Several programs writing to one log at the same moment."""
import multiprocessing

from lashon.ledger import chain


def _write(job):
    path, k = job
    for n in range(10):
        chain.append(path, {"who": k, "n": n})


def test_programs_writing_at_once_keep_the_chain(tmp_path):
    path = tmp_path / "events.jsonl"
    with multiprocessing.get_context("spawn").Pool(6) as pool:
        pool.map(_write, [(path, k) for k in range(6)])
    assert len(chain.read(path)) == 60
