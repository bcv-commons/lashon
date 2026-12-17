# SPDX-License-Identifier: MIT
"""Answers read from a finished state: "of" between two nouns, order, person on the verb. NOT YET is an answer."""
from __future__ import annotations

import collections

from . import model as M

ENOUGH = 20      # places an answer needs
LEAD = .67       # share from which one option is called the answer
NOT_YET = "NOT YET"


def sure(state, uses=5, lead=LEAD) -> dict:
    """{source word: stem} where one stem has most of the uses. In the mixed-up twin there should be hardly any."""
    out = {}
    for x, t in state["rows"].items():
        stem = max(t, key=lambda s: (t[s], s))
        if t[stem] >= lead * sum(t.values()) and sum(t.values()) >= uses:
            out[x] = stem
    return out


def links_of(verses, state, base):
    prices = M.Prices(state, seen=M.occurrences(verses))
    for v in verses:
        yield v, M.encode(v, prices, base)[1]


def _lead(t, enough=ENOUGH, lead=LEAD) -> str:
    n = sum(t.values())
    if n < enough:
        return NOT_YET
    best, k = max(t.items(), key=lambda kv: (kv[1], kv[0]))
    return best if k >= lead * n else "no lead"


def answers(verses, state, base) -> dict:
    pairs, sides, between, order = 0, collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    beside = collections.defaultdict(collections.Counter)      # letters written onto a noun, by owner / owned / plain
    kinds = collections.Counter()
    for v, links in links_of(verses, state, base):
        src, at = v["src"], {k[0]: n for n, k in enumerate(links) if isinstance(k, tuple)}
        for i, n in at.items():
            w = src[i]
            if w[M.CELL].startswith("n:"):
                kind = "owner" if w[M.OWNED] >= 0 else "owned" if w[M.OWNERS] else "plain"
                kinds[kind] += 1
                for side, edge, mid in M.sides(links[n]):
                    beside[kind][side, M.said(side, edge, mid)] += 1
            for j in w[M.OWNERS]:
                if j in at and src[j][M.CAT] == "G":
                    pairs += 1
                    a, b = sorted((n, at[j]))
                    sides["owner first" if at[j] < n else "owned first"] += 1
                    gap = links[a + 1:b]
                    between["nothing" if not gap else f"word: {v['tgt'][a + 1]}" if gap == ["K"] else "something else"] += 1
        for i, n in at.items():
            for j, m in at.items():
                if src[i][M.CLAUSE] == src[j][M.CLAUSE] and src[i][M.CAT] in "SO" and src[j][M.CAT] == "V":
                    order[src[i][M.CAT]]["before the verb" if n < m else "after the verb"] += 1
    out = {"of": _of(pairs, between, beside, kinds, sides)}
    for k, name in (("S", "subject"), ("O", "object")):
        out[f"order: {name}"] = {"answer": _lead(order[k]), "counts": dict(order[k])}
    person = {}
    for key, t in sorted(state["edges"].items()):
        side, cell = key.split("|")
        t = {e: n for e, n in t.items() if e}
        if cell[:1] in "123" and len(cell) == 2 and t:
            e = max(t, key=lambda e: (t[e], e))
            person.setdefault(cell, {})[side] = [e, t[e], sum(state["edges"][key].values())]
    out["person on the verb"] = {"answer": {c: max(((side, *r) for side, r in d.items()), key=lambda r: r[2])[:2] for c, d in person.items()} or NOT_YET, "counts": person}
    return out


def _of(pairs, between, beside, kinds, sides) -> dict:
    marks = []
    for kind in ("owner", "owned"):
        n, m = kinds[kind], kinds["plain"]
        if min(n, m) >= ENOUGH:
            for (how, s), k in beside[kind].items():
                if s and k / n - beside["plain"][how, s] / m >= .3:
                    marks.append((f"{'beginning' if how == 'front' else 'ending'} on the {kind}: {s}", round(k / n, 2), round(beside["plain"][how, s] / m, 2)))
    words = sum(n for k, n in between.items() if k.startswith("word"))
    if pairs < ENOUGH:
        answer = NOT_YET
    else:
        found = (["word between"] if words >= .3 * pairs else []) + sorted({m[0].split(":")[0] for m in marks})
        answer = " + ".join(found) if found else "order alone" if between["nothing"] >= .5 * pairs and max(sides.values()) >= LEAD * pairs else "no lead"
    return {"answer": answer, "pairs": pairs, "side": _lead(sides), "between": dict(between.most_common(12)), "marks (share, share on other nouns)": marks}
