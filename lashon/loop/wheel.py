# SPDX-License-Identifier: MIT
"""One turn of the wheel: the kit says where words are to be cut, the aligner reads the text so cut, and what it links and the kit does not have is offered to the kit.

The cut is one for each word form, whatever verse it stands in: the stem the kit most often gives it, else the one of the first cutter (split.py). Were it
chosen verse by verse, the source words would show through it and the aligner would only find what the kit put there."""
from __future__ import annotations

import collections

from . import anchors, first, links as L, model as M, run as R, split


def cuts(verses, state) -> dict:
    """{word form: stem}"""
    out = {w: x[1] for w, x in split.split(verses)[1].items()}
    seen = collections.defaultdict(collections.Counter)
    for v, read in zip(verses, L.readings(verses, state, M.Base(verses), M.occurrences(verses))):
        for w, k in zip(v["tgt"], read):
            if isinstance(k, tuple) and k[1]:
                seen[w][k[1]] += 1
    return out | {w: max(t, key=lambda k: (t[k], k)) for w, t in seen.items()}


def offers(found, bare, cut, state) -> list:
    """The steady pairs for which the kit has no row: ("row", source word, stem, how often)."""
    n = collections.Counter((bare[k]["src"][i][M.X], cut[bare[k]["tgt"][j]]) for (k, i), j in found.items())
    return [("row", x, t, k) for (x, t), k in sorted(n.items()) if len(t) > 1 and not any(r in t for r in state["rows"].get(x, {}))]


def again(bare, state, folder) -> tuple:
    """The same with the first guess the loop began from (kept in `folder`), on the first cutter's stems: what the kit has dropped or never taken. No aligner is run."""
    cut = {w: x[1] for w, x in split.split(bare)[1].items()}
    more = offers(anchors.links(bare, None, folder), bare, cut, state)
    return R.changed(state, more), len(more)


def turn(verses, bare, state, aligner, folder) -> tuple:
    """(the state with the offers in it, how many). `verses`: as the kit reads them; `bare`: the same without the words for what the source says inside its words."""
    cut = cuts(verses, state)
    found = anchors.links([{**v, "tgt": [cut[w] for w in v["tgt"]]} for v in bare], aligner, folder, need=first.trust)
    more = offers(found, bare, cut, state)
    return R.changed(state, more), len(more)
