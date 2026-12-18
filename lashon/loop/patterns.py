# SPDX-License-Identifier: MIT
"""How the fixed source tree shows in one language: for every link of the tree (subject, object, receiver, circumstance and
predicate to their verb; owner to what it owns; describing word to its noun), on which side of its head the dependent stands
and which words stand between them (also words the kit has given to a source word). A link whose two ends are both found in the text is seen; the others are gaps.

The kit's rows say which words of the text stand for which source word: `match` finds them in a verse. Nothing here knows the
language: the same counting runs on every language and on invented ones.
"""
from __future__ import annotations

import collections
import math

from . import model as M

ROLE_OF_CAT = {"S": "subject", "O": "object", "I": "receiver", "A": "circumstance", "N": "predicate"}
NEAR = 2            # words between two ends that count as "between" them


def links(src) -> list:
    """[(dependent, head, kind)] of one verse's source words, by their places in the verse."""
    out = []
    verb = {}
    for i, w in enumerate(src):
        if w[M.CAT] in ("V", "W") and w[M.CLAUSE] not in verb:
            verb[w[M.CLAUSE]] = i
    first = {}
    for i, w in enumerate(src):
        if w[M.CAT] in ROLE_OF_CAT and (w[M.CLAUSE], w[M.PART]) not in first:
            first[w[M.CLAUSE], w[M.PART]] = i
    for (clause, _), i in first.items():
        if clause in verb:
            out.append((i, verb[clause], ROLE_OF_CAT[src[i][M.CAT]]))
    for i, w in enumerate(src):
        if w[M.OWNED] >= 0:
            out.append((i, w[M.OWNED], "owner"))
        if w[M.CAT] == "J":         # a describing word goes with the nearest noun before it in its part
            j = next((k for k in range(i - 1, -1, -1) if src[k][M.PART] == w[M.PART] and src[k][M.CELL].startswith("n:")), None)
            if j is not None:
                out.append((i, j, "describing"))
    return out


def match(src, tgt, rows) -> dict:
    """{source place: text place}: each source word takes the first free text word that its row knows, in order."""
    out, used = {}, set()
    for i, w in enumerate(src):
        forms = rows.get(w[M.X])
        if not forms:
            continue
        k = next((k for k, t in enumerate(tgt) if k not in used and t in forms), None)
        if k is not None:
            out[i] = k
            used.add(k)
    return out


def count(verses, rows, places_of=None) -> dict:
    """`places_of`: for each verse {source place: text place}, from a reading with the kit (it knows stems); else whole forms are looked up.
    {kind: {"links", "seen", "before", "after", "next to", "between": Counter}} and the gaps of the whole text."""
    t = collections.defaultdict(lambda: {"links": 0, "seen": 0, "before": 0, "after": 0, "next to": 0, "between": collections.Counter()})
    words = found = places = taken = 0
    for n, v in enumerate(verses):
        src, tgt = v["src"], v["tgt"]
        at = places_of[n] if places_of is not None else match(src, tgt, rows)
        words += len(src)
        found += len(at)
        places += len(tgt)
        taken += len(set(at.values()))
        free = set(range(len(tgt))) - set(at.values())
        for d, h, kind in links(src):
            c = t[kind]
            c["links"] += 1
            if d not in at or h not in at:
                continue
            c["seen"] += 1
            a, b = at[d], at[h]
            c["before" if a < b else "after"] += 1
            lo, hi = min(a, b), max(a, b)
            c["next to"] += hi - lo == 1
            mid = [tgt[k] for k in range(lo + 1, hi)]          # whoever claims them: a kit may give an "of" word to a source word
            if 0 < len(mid) <= NEAR:
                c["between"][" ".join(mid)] += 1
    return {"kinds": dict(t), "source words found": round(found / max(words, 1), 4), "text words explained": round(taken / max(places, 1), 4)}


def owner_words(verses, rows) -> tuple:
    """(Counter of the one word standing right between an owner and what it owns, {word: Counter of source words whose rows
    hold it}): the words a link may explain that the kit now gives to a source word."""
    words, claims = collections.Counter(), collections.defaultdict(collections.Counter)
    holders = collections.defaultdict(set)
    for x, forms in rows.items():
        for f in forms:
            holders[f].add(x)
    for v in verses:
        src, tgt = v["src"], v["tgt"]
        at = match(src, tgt, rows)
        for d, h, kind in links(src):
            if kind == "owner" and d in at and h in at and abs(at[d] - at[h]) == 2:
                w = tgt[(at[d] + at[h]) // 2]
                words[w] += 1
                for x in holders.get(w, ()):
                    claims[w][x] += 1
    return words, dict(claims)


def pattern(c: dict) -> dict:
    """The side the dependent takes, how sure it is (bits a link to tell the side), and the commonest word between."""
    n = c["before"] + c["after"]
    side = "before" if c["before"] >= c["after"] else "after"
    p = c[side] / n if n else 0
    bits = -sum(q * math.log2(q) for q in (p, 1 - p) if q) if n else 1.0
    top = c["between"].most_common(3)
    words = [w for w, k in top if k >= .05 * max(n, 1)]
    return {"side": side, "share": round(p, 3), "bits": round(bits, 3), "seen": c["seen"], "gaps": c["links"] - c["seen"],
            "between": words[0] if words and sum(c["between"][w] for w in words) >= .2 * max(n, 1) else None,
            "words between": {w: round(k / max(n, 1), 3) for w, k in top if w in words}}
