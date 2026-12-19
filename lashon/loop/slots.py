# SPDX-License-Identifier: MIT
"""The verb taken apart: what stands before (or after) its stem as a row of slots, each with its own small table: who does it, when, to
whom, and whether it is done to the subject. a-li-m- = he, past, him.

A whole beginning ("nitawa-") is rare; its pieces (ni-, -ta-, -wa-) are common. So the pieces are learned from all verbs together, and a
beginning never seen can still be written. The order of the slots is found, not given: every order is tried and the one that writes most
beginnings right for what its tables cost is kept."""
from __future__ import annotations

import collections
import itertools
import math

Counter = collections.Counter
SLOTS = ("who", "when", "whom", "voice")
LETTER = math.log2(27)
LEAST = 3               # a piece has to write so many verbs right


def told(f: dict) -> dict:
    """{slot: value} of the features of a verb (grammar.features)."""
    number = f.get("subject.number", "")
    who = f.get("subject.kind") or f.get("person", "3") + number
    return {"who": who, "when": f.get("tense", ""), "whom": f.get("object", ""), "voice": f.get("voice", "")}


def _join(order, tables, key) -> list:
    return [tables[s].get(key[s], "") for s in order]


def _score(cells, order, tables) -> float:
    """Verbs written right, less what the tables cost, in verbs: a piece pays for its letters."""
    right = sum(n for key, what, n in cells if "".join(_join(order, tables, key)) == what)
    return right - sum((len(p) + 1) * LETTER for t in tables.values() for p in t.values() if p) / 12


def _settle(cells, order, tables, turns: int = 12) -> tuple:
    """One table entry at a time to what writes most verbs right beside the other slots, until nothing changes."""
    by = {s: collections.defaultdict(list) for s in order}
    for c in cells:
        for s in order:
            by[s][c[0][s]].append(c)
    for _ in range(turns):
        changed = False
        for s in order:
            at = order.index(s)
            for value in sorted(by[s]):
                if not value:
                    continue
                votes = Counter()
                for key, what, n in by[s][value]:
                    parts = _join(order, tables, key)
                    before, after = "".join(parts[:at]), "".join(parts[at + 1:])
                    if len(what) >= len(before) + len(after) and what.startswith(before) and what.endswith(after):
                        votes[what[len(before):len(what) - len(after)]] += n
                now = tables[s].get(value, "")
                worth = lambda p: votes[p] - ((len(p) + 1) * LETTER / 12 if p else 0)
                best = max(sorted(votes), key=lambda p: (worth(p), -len(p)), default="")
                if best and votes[best] < LEAST:
                    best = ""
                if worth(best) > worth(now) + 1e-9 or now and votes[now] < LEAST:
                    tables[s] = {**tables[s], value: best}
                    changed = True
        if not changed:
            break
    return _score(cells, order, tables), tables


def _first(cells, order, slots) -> dict:
    """A start: slot by slot from the outside in, for each value the letters at that edge that speak for it more than for the others."""
    tables, rest = {s: {} for s in order}, [(key, what, n) for key, what, n in cells]
    for s in slots:
        front = order.index(s) < len(order) / 2
        edge = (lambda w, k: w[:k]) if front else (lambda w, k: w[-k:] if k else "")
        every, own = Counter(), collections.defaultdict(Counter)
        total, of = 0, Counter()
        for key, what, n in rest:
            total += n
            of[key[s]] += n
            for k in range(1, min(4, len(what)) + 1):
                every[edge(what, k)] += n
                own[key[s]][edge(what, k)] += n
        for value, t in sorted(own.items()):
            good = {p: n * math.log2((n / of[value]) / (every[p] / total)) for p, n in t.items() if n >= max(LEAST, .3 * of[value])}
            if value and good and max(good.values()) > 0:
                tables[s][value] = max(sorted(good), key=good.get)
        def strip(key, what):
            p = tables[s].get(key[s], "")
            return what if not p or edge(what, len(p)) != p else what[len(p):] if front else what[:-len(p)]
        rest = [(key, strip(key, what), n) for key, what, n in rest]
    return tables


def learn(rows) -> dict | None:
    """{"order": the slots from left to right, "tables": {slot: {value: piece}}, "right": share} from [(features, the whole beginning or ending)]."""
    seen = Counter((tuple(told(f).items()), what) for f, what in rows)
    cells = [(dict(key), what, n) for (key, what), n in sorted(seen.items())]
    if not cells:
        return None
    used = [s for s in SLOTS if len({key[s] for key, _, _ in cells if key[s]}) >= (1 if s in ("whom", "voice") else 2)]
    best = None
    for order in itertools.permutations(used):
        for first in {tuple(sorted(used, key=lambda s: (min(order.index(s), len(order) - 1 - order.index(s)), k * order.index(s)))) for k in (1, -1)}:
            got = _settle(cells, order, _first(cells, order, first))
            if best is None or got[0] > best[0] + 1e-9:
                best = (*got, order)
    if best is None:
        return None
    score, tables, order = best
    tables = {s: {v: p for v, p in sorted(tables[s].items()) if p} for s in order}
    order = [s for s in order if tables[s]]
    uses = {s: {v: sum(n for key, what, n in cells if key[s] == v and "".join(_join(order, tables, key)) == what) for v in tables[s]} for s in order}
    total = sum(n for *_, n in cells)
    return {"order": order, "tables": {s: tables[s] for s in order}, "uses": uses, "right": sum(n for key, what, n in cells if "".join(_join(order, tables, key)) == what) / total, "places": total}


def write(table: dict, f: dict) -> str:
    return "".join(_join(table["order"], table["tables"], told(f)))
