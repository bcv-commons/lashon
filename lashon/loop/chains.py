# SPDX-License-Identifier: MIT
"""The pieces that the middles of a language's words are made of: from {middle: uses} (lime 12, liwa 40, tawa 9) the set of pieces
(li, ta, me, wa) with which the table and its uses are written most shortly: a table of first pieces and one of the pieces after them.

The table is small, so it is sifted whole: from several starts all middles are cut in the cheapest way, the pieces are counted
anew, those that do not pay die out, and so on until nothing changes. The result is one proposal for the loop; the reading of the text decides."""
from __future__ import annotations

import collections
import math

from . import model as M

Counter = collections.Counter
TURNS = 40
LONGEST = (2, 3, 4)         # the longest pieces each start allows beside the whole middles; 0: no whole middles


def bits(*tables) -> float:
    """What tables cost with their uses: their letters, their counts, and each use by its share."""
    out = 0.0
    for t in tables:
        size, shares = .5 * math.log2(sum(t.values()) + 1), M.shares({"": 0, **t})
        out += sum((len(m) + 1) * M.LETTER + size for m in t if m) + sum(k * shares[m] for m, k in t.items())
    return out


def _price(t: dict) -> dict:
    """Each piece with its share of its own cost."""
    size = .5 * math.log2(sum(t.values()) + 1)
    return {p: b + (((len(p) + 1) * M.LETTER + size) / max(1, t.get(p, 0)) if p else 0.0) for p, b in M.shares({"": 0, **t}).items()}


def cut(uses: dict, first: dict, then: dict) -> tuple:
    """The two tables that come out when every middle is said in the cheapest way with these."""
    a, b = _price(first), _price(then)
    out = Counter(), Counter()
    for m, n in sorted(uses.items()):
        chain = M.chained(m, a, b)
        head, more = M.pieces_of(chain[1] if chain else m + M.CHAIN if m else "")
        out[0][head] += n
        for p in more:
            out[1][p] += n
    return dict(out[0]), dict(out[1])


def sift(uses: dict) -> tuple | None:
    """(first pieces, next pieces, bits saved against the middles as wholes), or None where nothing is made of pieces. `uses`: the middles with their uses."""
    uses = {m: n for m, n in uses.items() if n > 0}
    if sum(1 for m in uses if m) < 4:
        return None
    best = None
    for longest in LONGEST:
        for wholes in (True, False):
            first, then = Counter(uses if wholes else {"": uses.get("", 0)}), Counter()
            for m, n in uses.items():
                then[""] += n if m else 0
                for i in range(len(m)):
                    for j in range(i + 1, min(len(m), i + longest) + 1):
                        (then if i else first)[m[i:j]] += n
            tables = dict(first), dict(then)
            for _ in range(TURNS):
                new = cut(uses, *tables)
                if new == tables:
                    break
                tables = new
            if any(tables[1]):
                cost = bits(*tables)
                if best is None or cost < best[0]:
                    best = (cost, tables)
    return None if best is None else (dict(sorted(best[1][0].items())), dict(sorted(best[1][1].items())), bits(uses) - best[0])
