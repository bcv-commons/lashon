# SPDX-License-Identifier: MIT
"""The verb taken apart, for loaded verbs too: the slot learner of slots.py (every order tried, one table entry at a time set to what
writes most verbs right for what it costs) with what verbs that carry much need:

 - any slots, not four fixed ones; with many slots the order is built up (the slots most often said first, each further one put where it
   writes most right, then neighbours swapped while that helps);
 - a sound rule the language may have (a piece loses its first vowel after a vowel), kept only if the tables then write more right;
 - one piece for two slots ("we" and "later" said by one ending), kept wherever it writes more verbs right than it costs;
 - finer values ("1p·2": we two) get a table entry of their own only where it pays, else the plain value's piece.
 - the piece next to the stem may have another form for a sound of the stem there (its first letter for a beginning, its last for an ending), kept where it
   writes more verbs right than it costs; for a sound not met with the piece, the form most of the met sounds take. Away from the stem the plain form stays.

Rows: (key {slot: value or ""}, what, ctx). `what`: all that stands after the stem; a beginning is handed over from right to left.
`ctx`: "V" / "C", the stem's letter next to it. learn_side / write_side take the kit's verb rows (features, beginning or ending)."""
from __future__ import annotations

import collections, itertools, math
Counter = collections.Counter
LETTER = math.log2(27); LEAST = 3; V = set("aeiou"); FINE = "·"
cost = lambda p: (len(p) + 1) * LETTER / 12 if p else 0

def piece(tables, s, v):
    t = tables[s]
    return t.get(v) if v in t else t.get(v.split(FINE)[0], "") if FINE in v else ""

def parts_of(order, tables, pairs, key):
    out, gone = [], set()
    for (s, t), tab in pairs.items():
        if (key[s], key[t]) in tab: gone |= {s, t}
    for s in order:
        hit = next((tab[key[s], key[t]] for (s_, t), tab in pairs.items() if s_ == s and (key[s], key[t]) in tab), None)
        out.append(hit if hit is not None else "" if s in gone else piece(tables, s, key[s]))
    return out

def realise(parts, ctx, drop):
    out, vowel = "", ctx == "V"
    for p in parts:
        if not p: continue
        if drop and vowel and p[0] in V: p = p[1:]
        out += p
        if out: vowel = out[-1] in V
    return out

ANY = "*"               # ... and for a sound of the stem not met with this piece: the form most of the met sounds take, where that is not the plain one
ALT = "\0next"          # tables[ALT]: {(slot, value, ctx): form}: the form of the piece next to the stem where it hangs on the stem's sound there

def written(order, tables, pairs, key, ctx, drop):
    parts = parts_of(order, tables, pairs, key); alts = tables.get(ALT)
    if alts:
        i = next((i for i, p in enumerate(parts) if p), None)
        if i is not None and parts[i] == piece(tables, order[i], key[order[i]]):          # the piece next to the stem, and its own (not one for two slots)
            a = alts.get((order[i], key[order[i]], ctx), alts.get((order[i], key[order[i]], ANY)))
            if a is not None: parts[i] = a
    return realise(parts, ctx, drop)


def add_alts(cells, order, tables, pairs, drop, least=3):
    """For the piece that stands next to the stem: another form of it for a sound of the stem there (ctx), kept where it writes more verbs right than it costs."""
    tables = {**tables, ALT: dict(tables.get(ALT, {}))}; changed = True
    while changed:
        changed = False; cand = {}
        for c in cells:
            key, what, ctx, n = c
            parts = parts_of(order, tables, pairs, key); i = next((i for i, p in enumerate(parts) if p), None)
            if i is None or parts[i] != piece(tables, order[i], key[order[i]]) or written(order, tables, pairs, key, ctx, drop) == what: continue
            rest = realise(parts[i + 1:], "C" if parts[i][-1:] not in V else "V", drop)
            if what.endswith(rest) and len(what) > len(rest):
                cand.setdefault((order[i], key[order[i]], ctx), Counter())[what[:len(what) - len(rest)]] += n
        best = None
        for k, forms in cand.items():
            form, _ = forms.most_common(1)[0]
            t2 = {**tables, ALT: {**tables[ALT], k: form}}
            gain = right(cells, order, t2, pairs, drop) - right(cells, order, tables, pairs, drop) - cost(form) - 1
            if gain > 0 and gain >= least - cost(form) - 1 and (best is None or gain > best[0]): best = (gain, k, form)
        if best: tables[ALT][best[1]] = best[2]; changed = True
    plain, met = Counter(), {}                       # by piece: the sounds of the stem where the plain form is right next to it; the other forms by sound
    for key, what, ctx, n in cells:
        parts = parts_of(order, tables, pairs, key); i = next((i for i, p in enumerate(parts) if p), None)
        if i is None or parts[i] != piece(tables, order[i], key[order[i]]): continue
        k = (order[i], key[order[i]])
        if (k + (ctx,)) in tables[ALT]: met.setdefault(k, Counter())[tables[ALT][k + (ctx,)]] += 0
        elif written(order, tables, pairs, key, ctx, drop) == what: plain[k + (ctx,)] += n
    for (s, v, ctx), form in list(tables[ALT].items()): met.setdefault((s, v), Counter())[form] += 1
    for k, forms in met.items():
        form, letters = forms.most_common(1)[0]
        if letters >= 2 and letters > sum(1 for (s, v, c) in plain if (s, v) == k):
            for (s, v, c) in plain:
                if (s, v) == k: tables[ALT][s, v, c] = tables[s][v]         # the plain form stays where it was right
            tables[ALT][k + (ANY,)] = form
    return tables


def right(cells, order, tables, pairs, drop): return sum(n for key, what, ctx, n in cells if written(order, tables, pairs, key, ctx, drop) == what)

def score(cells, order, tables, pairs, drop):
    return right(cells, order, tables, pairs, drop) - sum(cost(p) for t in tables.values() for p in t.values()) - sum(cost(p) + 1 for tab in pairs.values() for p in tab.values())

def candidates(some, order, tables, pairs, at, drop):
    """What could stand at place `at` in these cells: the letters after what the slots before it write, as they stand and, under the sound rule, with a vowel before them."""
    votes = Counter()
    for key, what, ctx, n in some:
        parts = parts_of(order, tables, pairs, key); before = realise(parts[:at], ctx, drop)
        if not what.startswith(before): continue
        vowel = (before[-1] in V) if before else ctx == "V"; rest = what[len(before):]
        for k in range(0, min(4, len(rest)) + 1):
            r = rest[:k]; votes[r] += n
            if drop and vowel and (not r or r[0] not in V):
                for a in sorted(V): votes[a + r] += n / 5
    return [p for p, _ in votes.most_common(10)]

def settle(cells, order, tables, pairs, drop, turns=10):
    by = {s: collections.defaultdict(list) for s in order}
    for c in cells:
        for s in order: by[s][c[0][s]].append(c)
    for _ in range(turns):
        changed = False
        for s in order:
            at = order.index(s)
            for value in sorted(by[s]):
                if not value: continue
                some = by[s][value]; now = tables[s].get(value)
                def worth(p):
                    t2 = {**tables, s: ({**tables[s], value: p} if p is not None else {k: x for k, x in tables[s].items() if k != value})}
                    return right(some, order, t2, pairs, drop) - (cost(p) if p else 0)
                opts = [None] + [p for p in candidates(some, order, tables, pairs, at, drop) if p]
                if FINE in value: opts.append(None)
                best = max(opts, key=lambda p: (worth(p), p is None, -len(p or "")))
                if best is not None and worth(best) + cost(best) < LEAST: best = None
                if best != now and (worth(best) > worth(now) + 1e-9 or now is not None and worth(now) + cost(now) < LEAST):
                    tables[s] = {**tables[s], value: best} if best is not None else {k: x for k, x in tables[s].items() if k != value}; changed = True
        if not changed: break
    return tables

def first(cells, order):
    """A start, slot by slot from the outside in (the kit's own way): for each value the edge letters that speak for it more than for the others."""
    tables, rest = {s: {} for s in order}, [(key, what, n) for key, what, ctx, n in cells]
    for s in sorted(order, key=lambda s: -order.index(s)):          # endings: the last slot is the outermost
        every, own, total, of = Counter(), collections.defaultdict(Counter), 0, Counter()
        for key, what, n in rest:
            total += n; of[key[s]] += n
            for k in range(1, min(4, len(what)) + 1): every[what[-k:]] += n; own[key[s]][what[-k:]] += n
        for value, t in sorted(own.items()):
            good = {p: n * math.log2((n / of[value]) / (every[p] / total)) for p, n in t.items() if n >= max(LEAST, .3 * of[value])}
            if value and good and max(good.values()) > 0: tables[s][value] = max(sorted(good), key=good.get)
        rest = [(key, what[:-len(tables[s][key[s]])] if tables[s].get(key[s]) and what.endswith(tables[s][key[s]]) else what, n) for key, what, n in rest]
    return tables

def add_pairs(cells, order, tables, drop, only=None):
    """One piece for two slots: where the tables write a pair of values mostly wrong, the letters that stand there for both."""
    pairs = {}
    for s, t in ([only] if only else itertools.permutations(order, 2)):
        groups = collections.defaultdict(list)
        for c in cells:
            if c[0][s] and c[0][t]: groups[c[0][s], c[0][t]].append(c)
        tab = {}
        for vals, some in sorted(groups.items()):
            tot = sum(c[3] for c in some)
            if tot < LEAST or right(some, order, tables, pairs, drop) > .5 * tot: continue
            trial = {**pairs, (s, t): {**tab, vals: ""}}; at = order.index(s); best = (right(some, order, tables, pairs, drop), None)
            for p in candidates(some, order, tables, trial, at, drop):
                if not p: continue
                r = right(some, order, tables, {**pairs, (s, t): {**tab, vals: p}}, drop) - cost(p) - 1
                if r > best[0] + 1e-9: best = (r, p)
            if best[1] and best[0] + cost(best[1]) + 1 >= LEAST: tab[vals] = best[1]          # it pays for itself (the frame's one rule): writes more right than it costs, and at least LEAST verbs
        if tab: pairs[s, t] = tab
        if (s, t) in pairs and (t, s) in pairs: del pairs[t, s]
    return pairs

def order_evidence(cells, order, tables, pairs, drop) -> list:
    """For every two slots: how firmly the text says which comes first. Only verbs that have a piece of their own in BOTH slots can tell; of those, how many
    are written right in this order and how many with the two slots changed round. {"slots": [earlier, later], "both": verbs with both pieces,
    "this_way", "other_way", "mark": "sure" (20 more this way) / "likely" (5 more) / "open"}. An order that few verbs decide is told as open, not as known."""
    out = []
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            if not tables.get(a) or not tables.get(b):
                continue
            mine = []
            for c in cells:
                in_pair = {s for (s, t), tab in pairs.items() if (c[0][s], c[0][t]) in tab for s in (s, t)}
                if a not in in_pair and b not in in_pair and piece(tables, a, c[0][a]) and piece(tables, b, c[0][b]):
                    mine.append(c)
            other = list(order); ia, ib = other.index(a), other.index(b); other[ia], other[ib] = b, a
            this, that = right(mine, order, tables, pairs, drop), right(mine, other, tables, pairs, drop)
            out.append({"slots": [a, b], "both": sum(c[3] for c in mine), "this_way": this, "other_way": that,
                        "mark": "sure" if this - that >= 20 else "likely" if this - that >= 5 else "open"})
    return out


ALTS = True

def learn(rows, slots, max_orders=120, drops=(False, True)):
    seen = Counter((tuple((s, key.get(s) or "") for s in slots), what, ctx) for key, what, ctx in rows)
    cells = [(dict(key), what, ctx, n) for (key, what, ctx), n in sorted(seen.items())]
    used = [s for s in slots if len({c[0][s] for c in cells if c[0][s]}) >= 1]
    if not cells or not used: return None
    def fit(order):
        got = None
        for drop in drops:
            tables = settle(cells, order, first(cells, order), {}, drop); sc = score(cells, order, tables, {}, drop)
            if got is None or sc > got[0] + 1e-9: got = (sc, order, tables, drop)
        return got
    if len(used) <= 4:               # few slots: every order
        best = max((fit(list(o)) for o in itertools.permutations(used)), key=lambda g: g[0])
    else:                            # many: the slots most often said first, each new one put where it writes most right; then neighbours swapped while that helps
        weight = Counter(s for c in cells for s in used if c[0][s] for _ in range(c[3])); todo = sorted(used, key=lambda s: -weight[s])
        best = max((fit(list(o)) for o in itertools.permutations(todo[:3])), key=lambda g: g[0])
        for s in todo[3:]:
            best = max((fit(best[1][:k] + [s] + best[1][k:]) for k in range(len(best[1]) + 1)), key=lambda g: g[0])
        better = True
        while better:
            better = False
            for k in range(len(best[1]) - 1):
                o = list(best[1]); o[k], o[k + 1] = o[k + 1], o[k]; g = fit(o)
                if g[0] > best[0] + 1e-9: best, better = g, True
    sc, order, tables, drop = best
    pairs = add_pairs(cells, order, tables, drop)
    if pairs:
        t2 = settle(cells, order, {s: dict(t) for s, t in tables.items()}, pairs, drop)
        if score(cells, order, t2, pairs, drop) > sc + 1e-9: tables, sc = t2, score(cells, order, t2, pairs, drop)
        else: pairs = {} if score(cells, order, tables, pairs, drop) <= sc + 1e-9 else pairs
    if pairs:                        # a piece for two slots stands where its first slot stands; the order was chosen before such pieces were known,
        def with_pairs(o):           # so each such slot is tried at every other place (the plain pieces alone cannot say where it belongs)
            t0 = settle(cells, o, first(cells, o), {}, drop); p0 = add_pairs(cells, o, t0, drop)
            if not p0: return None
            t1 = settle(cells, o, {s: dict(t) for s, t in t0.items()}, p0, drop)
            return score(cells, o, t1, p0, drop), o, t1, p0
        for s in sorted({s for s, _ in pairs}):
            rest = [x for x in order if x != s]
            for k in range(len(rest) + 1):
                o = rest[:k] + [s] + rest[k:]
                if o == order: continue
                g = with_pairs(o)
                if g and g[0] > sc + 1e-9: sc, order, tables, pairs = g
    if pairs:                        # two slots that are fused throughout (one ending for each person and tense): neither has pieces of its own; then the
        for (a, b) in sorted(pairs, key=lambda k: -len(pairs[k])):       # half-true plain pieces and the pairs with a third slot only stand in the way
            if len(pairs[a, b]) < 4: continue
            for o in [order] + [[x for x in order if x != a][:k] + [a] + [x for x in order if x != a][k:] for k in range(len(order))]:
                t0 = {s_: ({} if s_ in (a, b) else dict(t)) for s_, t in tables.items()}
                p0 = add_pairs(cells, o, t0, drop, only=(a, b))
                if not p0: continue
                keep = settle(cells, o, t0, p0, drop)                 # the other slots' pieces anew beside the fused pieces
                p0 = add_pairs(cells, o, {s_: ({} if s_ in (a, b) else t) for s_, t in keep.items()}, drop, only=(a, b)) or p0
                g = score(cells, o, keep, p0, drop)
                if g > sc + 1e-9: sc, order, tables, pairs = g, o, keep, p0
            break
    if ALTS: tables = add_alts(cells, order, tables, pairs, drop)
    total = sum(c[3] for c in cells)
    return {"order": order, "tables": tables, "pairs": pairs, "drop": drop, "slots": list(slots), "right": right(cells, order, tables, pairs, drop) / total,
            "order_evidence": order_evidence(cells, order, tables, pairs, drop)}

def write(got, key, ctx): return written(got["order"], got["tables"], got["pairs"], {s: key.get(s) or "" for s in got["slots"]}, ctx, got["drop"])


def learn_side(rows, side: str) -> dict | None:
    """The kit's verb rows [(features, the whole beginning or ending)] -> {"order": slots from left to right, "tables": {slot: {value: piece}},
    "uses", "pairs": [{"slots", "values", "form", "uses"}], "right", "places", "order_evidence": order_evidence() with the slots from left to right,
    "by_stem_sound": [{"slot", "for", "stem": the stem's letter next to the piece ("" = any other), "form"}]: the piece's form next to such a stem};
    side: "beginning" or "ending"."""
    from . import slots as S
    rev = side == "beginning"
    turn = (lambda w: w[::-1]) if rev else (lambda w: w)
    near = (lambda f: "C" + (f.get("stem.begins1" if rev else "stem.ends1") or "")) if ALTS else (lambda f: "C")       # "C": as before for the sound rule; the letter for the forms by the stem's sound
    got = learn([(S.told(f), turn(w), near(f)) for f, w in rows], S.SLOTS, drops=(False,) if rev else (False, True))
    if got is None:
        return None
    seen = Counter((tuple(sorted(S.told(f).items())), turn(w), near(f)) for f, w in rows)
    uses, pair_uses = {s: Counter() for s in got["order"]}, Counter()
    for (key, what, ctx), n in seen.items():
        key = {s: dict(key).get(s) or "" for s in got["slots"]}
        if written(got["order"], got["tables"], got["pairs"], key, ctx, got["drop"]) != what:
            continue
        taken = set()
        for (s, t), tab in got["pairs"].items():
            if (key[s], key[t]) in tab:
                pair_uses[s, t, key[s], key[t]] += n
                taken |= {s, t}
        for s in got["order"]:
            if s not in taken and key[s] and piece(got["tables"], s, key[s]):
                uses[s][key[s]] += n
    order = [s for s in (got["order"][::-1] if rev else got["order"]) if got["tables"][s]]
    pairs = [{"slots": [s, t], "values": list(vals), "form": turn(p), "uses": pair_uses[s, t, vals[0], vals[1]]} for (s, t), tab in sorted(got["pairs"].items()) for vals, p in sorted(tab.items())]
    return {"order": order, "tables": {s: {v: turn(p) for v, p in sorted(got["tables"][s].items())} for s in order}, "uses": {s: dict(uses[s]) for s in order},
            "pairs": pairs, "sound_rule": got["drop"], "right": got["right"], "places": len(rows), "side": side, "learned": got,
            "order_evidence": [{**e, "slots": e["slots"][::-1] if rev else e["slots"]} for e in got["order_evidence"]],
            "by_stem_sound": [{"slot": s_, "for": v, "stem": c[1:] if c != ANY else "", "form": turn(a)} for (s_, v, c), a in sorted(got["tables"].get(ALT, {}).items())]}


def write_side(table: dict, f: dict) -> str:
    from . import slots as S
    w = write(table["learned"], S.told(f), "C" + (f.get("stem.begins1" if table["side"] == "beginning" else "stem.ends1") or "") if ALTS else "C")
    return w[::-1] if table["side"] == "beginning" else w
