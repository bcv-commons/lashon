# SPDX-License-Identifier: MIT
"""The rounds: propose a batch of changes, read the text again, keep the batch only if the number falls.

Every round writes one line to `rounds.jsonl` and the whole state to `state.json`; a stopped loop goes on from these files and
ends as it would have without the stop, because every random choice comes from the seed and the round's number.
"""
from __future__ import annotations

import collections
import hashlib
import json
import math
import multiprocessing as mp
import os
import random
from pathlib import Path

from . import patterns as P
from . import chains as C, fast, model as M, sounds, split

SETTINGS = {"seed": 0, "beam": 6, "batch": 3000, "max_rounds": 200, "least_gain": 1e-4, "workers": max(1, (os.cpu_count() or 2) - 1), "least_seen": 4, "shake": .15, "shakes": 2, "climb": 16, "engine": "auto", "company": False, "phrase": False, "joined": False, "chain": False, "listed": False}
CUTS = 4            # so many pieces are tried with their stems cut in one round
KINDS = ("rows", "common", "rows again", "edges", "longer edges", "regroup", "linkers", "drop")
VERSION = hashlib.sha256(b"".join((Path(__file__).parent / n).read_bytes() for n in ("model.py", "run.py", "fast.py", "sounds.py", "split.py", "rust/src/main.rs"))).hexdigest()[:12]
LINK = 2.5       # bits a link costs beside its form, as an estimate for proposals only
RIVALS = 3
_w: dict = {}


def _start(verses, base, beam, lexemes, seen):
    _w.update(verses=verses, base=base, beam=beam, lexemes=lexemes, seen=seen)


def _prices(state, mode, base, lexemes, seen) -> M.Prices:
    if mode == "true":
        return M.Prices(state, seen=seen)
    strict = mode in (0, "rows")
    return M.Prices(state, 0 if strict else mode, (base, lexemes, mode == "rows") if strict else None, seen)


def _pass(job):
    """One share of the text read with the given state: its counts, its price, and what stood unexplained."""
    part, parts, state, mode = job         # mode: "true" = the number's own prices and all details; else the softness of a trial reading (0: strict; "rows": strict, rows carry their cost too)
    detail = mode == "true"
    prices = _prices(state, mode, _w["base"], _w["lexemes"], _w["seen"])
    c, bits, left = M.fresh(), collections.Counter(), []
    between, forms, beside, after, held = (collections.Counter() for _ in range(5))
    for n in range(part, len(_w["verses"]), parts):
        v = _w["verses"][n]
        links = M.encode(v, prices, _w["base"], _w["beam"])[1]
        M.count(v, links, _w["base"], c, prices)
        if detail:
            bits.update(M.price_of(v, links, prices, _w["base"]))
            before = of = None
            said, last, taken = 0, None, {i for k in links if isinstance(k, tuple) for i in (k[0], *(j for j, _ in (k[5] if len(k) > 5 else ())))}
            for word, k in zip(v["tgt"], links):
                if k is None:
                    if last is not None:
                        after[last, word] += 1
                        after[M.FURTHER + of, word] += 1
                    last, before = None, word
                    continue
                if not isinstance(k, str) and before is not None:
                    after[M.OPENER + v["src"][k if isinstance(k, int) else k[0]][M.X], before] += 1
                before = None
                if isinstance(k, int):
                    last = None
                if isinstance(k, tuple):
                    last, of = M.place(v["src"][k[0]]), v["src"][k[0]][M.X]
                    if "carried" in v:
                        fam = M.family(v["src"][k[0]][M.CELL])
                        bare = word
                        for _, piece in (k[5] if len(k) > 5 else ()):
                            side_, letters = M.piece_of(piece)
                            bare = bare[len(letters):] if side_ == "front" else bare[:-len(letters)]
                        ends = ["", *(f"front:{bare[:a]}" for a in range(1, min(3, len(bare) - 2) + 1)), *(f"end:{bare[-a:]}" for a in range(1, min(3, len(bare) - 2) + 1))]
                        held.update((f"~{fam}", "", e) for e in ends)
                        for mark, wide in (("", lambda j: prices.wide(v["src"][j][M.X])), ("*", lambda j: True)):     # "*x": where any word near by may carry x
                            for x in {v["src"][j][M.X] for j in M.may_carry(v["carried"][k[0]], said, wide) if j not in taken}:
                                held.update((mark + x, fam, e) for e in ends)
                    said |= sum(1 << i for i in {k[0], *(j for j, _ in (k[5] if len(k) > 5 else ()))})
                    forms[v["src"][k[0]][M.X], word, v["src"][k[0]][M.CELL]] += 1
                    for side, e, m in M.sides(k):
                        beside[side, v["src"][k[0]][M.CELL], M.said(side, e, m)] += 1
            left.append((n, [i for i, k in enumerate(links) if k is None], sorted(taken)))
            whose = [v["src"][k[0]][M.X] if isinstance(k, tuple) else None for k in links]
            own = [x is not None and not x.startswith("@") for x in whose]
            loose = [k is None or k in ("C", "W") or whose[a] is not None and not own[a] for a, k in enumerate(links)]
            for x in range(len(links)):         # beside the word of a source word stand up to three that no other source word of the text explains
                for step, way in ((1, M.FURTHER), (-1, M.OPENER)) if own[x] else ():
                    for y in range(x + step, x + 4 * step, step):
                        if not 0 <= y < len(links) or not loose[y]:
                            break
                        after[f"{way}~{whose[x]}", v["tgt"][y]] += 1
            for a in range(1, len(links) - 1):
                x, y = links[a - 1], links[a + 1]
                if links[a] is None and isinstance(x, tuple) and isinstance(y, tuple) and (y[0] in v["src"][x[0]][M.OWNERS] or v["src"][x[0]][M.OWNED] == y[0]):
                    between[v["tgt"][a]] += 1
    return c, bits, left, between, forms, beside, after, held


def frequent_first(alike, seen) -> dict:
    """{source word: the more frequent ones of like meaning, the nearest first}: a stem is taken over in this direction only, so never in a circle."""
    return {x: near for x, t in sorted((alike or {}).items()) if x in seen
            for near in [[y for _, y in sorted((d, y) for y, d in t.items()) if y in seen and (seen[y], y) > (seen[x], x)]] if near}


class Reader:
    """The text, and the workers that read it."""

    def __init__(self, verses, settings, lemmas=None, sister=None, habits=None, alike=None):
        self.verses = [{**v, "groups": M.groups(v["src"]), **({"carried": M.carried(v["src"])} if settings.get("joined") else {})} for v in verses]
        self.seen = M.occurrences(verses)
        self.base, self.set = M.Base(verses, sounds.known(verses, lemmas, sister), habits, frequent_first(alike, self.seen), bool(settings.get("listed"))), settings
        self.names = {**sounds.names(sounds.with_stems(verses), sister, .7), **sounds.names(verses, lemmas)}
        self.lexemes = len(self.seen)
        self.parts, self.fast = settings["workers"], None
        engine = settings.get("engine", "auto")       # rust | python | auto (rust where it is built); both give the same
        if engine == "rust" and not fast.program():
            raise SystemExit("the Rust reader is not built: see lashon/loop/fast.py")
        if engine != "python" and fast.program():
            self.fast, self.pool = fast.Process(self.verses, self.base, settings["beam"], self.parts, settings.get("joined")), None
        elif self.parts > 1:
            self.pool = mp.get_context("spawn").Pool(self.parts, _start, (self.verses, self.base, settings["beam"], self.lexemes, self.seen))
        else:
            self.pool = None

    def _all(self, state, mode) -> list:
        jobs = [(k, self.parts, state, mode) for k in range(self.parts)]
        if self.pool:
            return self.pool.map(_pass, jobs)
        _start(self.verses, self.base, self.set["beam"], self.lexemes, self.seen)
        return [_pass(j) for j in jobs]

    def trial(self, state, soft) -> dict:
        """The state that one reading with trial prices leads to."""
        if self.fast:
            return self.fast.trial(state, soft)
        c = M.fresh()
        for got in self._all(state, soft):
            M.add(c, got[0])
        new = M.with_given(M.state_of(c), state["given"], self.base.habits)
        if soft == 0:
            before = {x: dict(t) for x, t in new["rows"].items()}
            for x, t in list(new["rows"].items()):
                uses = sum(t.values())
                for stem in [s for s in t if c["saved"][x, s] < M.row_cost(x, s, self.base, uses, before)]:
                    del t[stem]
                if not t:
                    del new["rows"][x]
            for k, t in list(new["company"].items()):
                uses = sum(t.values())
                for w in [w for w in t if w and c["saved"]["@" + k, w] < M.company_cost(self.base, uses)]:
                    del t[w]
                if not any(t) or k.startswith(M.OPENER) and sum(c["saved"]["@" + k, w] for w in sorted(t)) < 0:
                    del new["company"][k]
            for x, t in list(new["joined"].items()):
                for piece in [k for k, n in t.items() if k and c["saved"]["+" + x, k] < M.joined_cost(k, n)]:
                    del t[piece]
                if not any(t) or sum(c["saved"]["+" + x, k] for k in t) < 0:
                    del new["joined"][x]
        return new

    def read(self, state) -> dict:
        """The number of a state, and what its reading leaves open."""
        if self.fast:
            return self.fast.read(state)
        c, bits, between, forms, beside, after, held, left = M.fresh(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), []
        for one, b, rest, bt, f, r, af, hd in self._all(state, "true"):
            M.add(c, one)
            for sum_, part in ((bits, b), (between, bt), (forms, f), (beside, r), (after, af), (held, hd)):
                sum_.update(part)
            left += rest
        for k in [k for k, n in after.items() if n < 3 and k[0][:1] in (M.FURTHER, M.OPENER)]:
            del after[k]
        return {"counts": c, "state": state, "length": M.with_total({**M.kit_bits(state, self.base, self.lexemes), **bits}), "left": sorted(left), "between": between, "forms": forms, "beside": beside, "after": after, **({"held": held} if self.set.get("joined") else {})}

    def settle(self, state, hot=True, want="all", below=None) -> dict:
        """A changed state read with flat prices, then cooler ones, then strictly, where a row that saves less than it costs goes; the best of the last ones.
        What is not needed need not be told: `want` "state" (state and length do), `below` (a total that is not under it: its length does)."""
        if self.fast:
            return self.fast.settle(state, hot, want, below)
        for soft in (.9, .6, .3, .1, "rows", 0) if hot else (.3, .1, 0):
            state = self.trial(state, soft)
        best = self.read(state)
        for _ in range(3):
            state = self.trial(state, 0)
            new = self.read(state)
            if new["length"]["total"] >= best["length"]["total"]:
                break
            best = new
        return best

    def worth(self, state) -> dict:
        """What each row is used for and what it saves in this state: those two counts of `read`."""
        return self.fast.worth(state) if self.fast else self.read(state)["counts"]

    def close(self):
        if self.fast:
            self.fast.close()
            self.fast = None
        if self.pool:
            self.pool.terminate()
            self.pool.join()
            self.pool = None


def meet(reader, least: int, left) -> dict:
    """{(source word, piece): (verses in which they meet, letters left over, bits of the words, verses of the source word, verses of the piece)} among the open words, where they meet more often than chance."""
    base, cache = reader.base, {}
    seen_x, pair, rest_bits, price, piece_verses = (collections.Counter() for _ in range(5))
    for v, (_, open_words, used) in zip(reader.verses, left):
        xs = {w[M.X] for i, w in enumerate(v["src"]) if i not in used}
        seen_x.update(xs)
        here: dict = {}
        for w in (v["tgt"][i] for i in open_words):
            if w not in cache:
                cache[w] = [(p, 5.0 * r, base.price(w)) for p, r in M.pieces(w)]
            for p, r, b in cache[w]:
                if p not in here or r < here[p][0]:
                    here[p] = (r, b)
        for p, (r, b) in here.items():
            piece_verses[p] += 1
            for x in xs:
                pair[x, p] += 1
                rest_bits[x, p] += r
                price[x, p] += b
    out = {}
    for (x, p), n in pair.items():
        chance = seen_x[x] * piece_verses[p] / len(reader.verses)
        if n >= least and n - chance >= 2 * math.sqrt(chance):
            out[x, p] = (n, rest_bits[x, p], price[x, p], seen_x[x], piece_verses[p])
    return out


def luck(salt: int, x: str, p: str) -> float:
    """The random factor of a proposal, between .8 and 1.2: from the round's salt and the pair alone, so that no order matters. The same in main.rs."""
    h, whole = 0xcbf29ce484222325, (1 << 64) - 1
    for b in f"{salt}\t{x}\t{p}".encode():
        h = (h ^ b) * 0x100000001b3 & whole
    h = (h ^ h >> 32) * 0xd6e8feb86659fd93 & whole
    return .8 + .4 * ((h ^ h >> 32) / (1 << 64))


def propose_rows(reader, state, left, again: bool, rng) -> list:
    """Source word and piece that meet more often than they should: the estimated saving of a new row, best first, each source word and each piece a few times."""
    if again:
        left = [(n, range(len(v["tgt"])), []) for n, v in enumerate(reader.verses)]
    salt, found = rng.getrandbits(64), []
    if reader.fast:
        return reader.fast.rows(state, left, reader.set["least_seen"], salt)
    for (x, p), (n, rest, price, seen, with_piece) in meet(reader, reader.set["least_seen"], left).items():
        if p in state["rows"].get(x, {}):
            continue
        true = n - seen * with_piece / len(reader.verses)
        gain = true / n * (price - rest) - true * (LINK + math.log2(seen / n)) - (M.NAME + M.spell(p, reader.base, x) + 5)
        if gain > 0:
            found.append((gain * luck(salt, x, p), x, p, n))
    found.sort(key=lambda r: (-r[0], r[1], r[2]))
    out, xs, ps = [], collections.Counter(), collections.Counter()
    for gain, x, p, n in found:
        if xs[x] < RIVALS and ps[p] < RIVALS:       # rivals go in together; the reading decides between them
            xs[x] += 1
            ps[p] += 1
            out.append(("row", x, p, max(1, n // 2)))
    return out


def propose_edges(state, counts) -> list:
    """Beginnings of what stands before a stem (or ends of what stands after it) that one cell has far more than the others."""
    by, whole = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for (how, cell, rest), n in counts.items():
        for k in range(1, min(3, len(rest)) + 1):
            e = rest[:k] if how == "front" else rest[-k:]
            by[how, cell][e] += n
            whole[how][e] += n
        by[how, cell][None] += n
        whole[how][None] += n
    out = []
    for (how, cell), t in by.items():
        for e, n in t.items():
            if e is None or e in state["edges"].get(f"{how}|{cell}", {}) or n < 4:
                continue
            gain = n * math.log2((n / t[None]) / (whole[how][e] / whole[how][None])) - (len(e) + 1) * M.LETTER - 10
            if gain > 0:
                out.append((gain, "edge", f"{how}|{cell}", e, n))
    remainder = _remainders(counts)
    out.sort(key=lambda r: (-r[0], r[2], r[3]))
    best, cells = [], collections.Counter()
    for r in out:
        cells[r[2]] += 1
        if cells[r[2]] <= 2:
            best.append((*r[1:4], [r[4], remainder(r[2], r[3])]))
    return best


def _remainders(counts):
    """For an edge of a cell: the middles that stay when it is taken off, with their uses. A new edge needs them, or its forms would be spelt twice."""
    def of(key, e):
        side, cell = key.split("|")
        out = collections.Counter()
        for (how, c, rest), n in counts.items():
            if (how, c) == (side, cell) and (rest.startswith(e) if how == "front" else rest.endswith(e)):
                out[rest[len(e):] if how == "front" else rest[:-len(e)]] += n
        return dict(out)
    return of


def propose_longer(state, counts) -> list:
    """An edge cut too short gets its letters back: the longest beginning (or end) that at least nine tenths of a cell's forms with this edge share."""
    by, out, remainder = collections.defaultdict(collections.Counter), [], _remainders(counts)
    for (how, cell, rest), n in counts.items():
        by[how, cell][rest] += n
    for (how, cell), t in sorted(by.items()):
        for e in [e for e in state["edges"].get(f"{how}|{cell}", {}) if e]:
            mine = {r: n for r, n in t.items() if (r.startswith(e) if how == "front" else r.endswith(e))}
            total, longer = sum(mine.values()), collections.Counter()
            for r, n in mine.items():
                for k in range(len(e) + 1, min(4, len(r)) + 1):
                    longer[r[:k] if how == "front" else r[-k:]] += n
            good = [x for x, n in longer.items() if n >= .9 * total and n >= 4]
            if good:
                x = max(good, key=lambda x: (len(x), longer[x], x))
                out.append(("in place", f"{how}|{cell}", [e, x], [longer[x], remainder(f"{how}|{cell}", x)]))
    return out


def propose_common(reader, state, left) -> list:
    """Source words found in so many verses that meeting says nothing: for each, the words whose number rises and falls with its own."""
    places = {n: (u, set(used)) for n, u, used in left}
    xs, ws = [], []
    for n, v in enumerate(reader.verses):
        words, used = places[n]
        xs.append(collections.Counter(w[M.X] for i, w in enumerate(v["src"]) if i not in used))
        ws.append(collections.Counter(v["tgt"][i] for i in words))
    of_x, of_w, total = sum_up(xs), sum_up(ws), len(reader.verses)
    many = lambda sums: [k for k, n in sorted(sums.items(), key=lambda t: (-t[1], t[0]))[:25] if n >= 20]
    top_x, top_w, out = many(of_x), many(of_w), []
    squares_x, squares_w = ({k: sum(r[k] ** 2 for r in rows if k in r) for k in top} for rows, top in ((xs, top_x), (ws, top_w)))
    both = collections.Counter()
    for a, b in zip(xs, ws):
        for x in top_x:
            if x in a:
                for w in top_w:
                    if w in b:
                        both[x, w] += a[x] * b[w]
    for x in top_x:
        scored = []
        for w in top_w:         # whole numbers as long as possible, so that the result hangs on no order
            spread = math.sqrt((total * squares_x[x] - of_x[x] ** 2) * (total * squares_w[w] - of_w[w] ** 2)) or 1
            close = (total * both[x, w] - of_x[x] * of_w[w]) / spread
            if close * math.sqrt(total) > 3 and w not in state["rows"].get(x, {}):
                scored.append((-close, w))
        out += [("row", x, w, 10) for _, w in sorted(scored)[:RIVALS]]
    return out


def sum_up(rows) -> collections.Counter:
    total = collections.Counter()
    for r in rows:
        total.update(r)
    return total


def propose_regroup(state, forms) -> list:
    """One stem in place of a source word's rows: the longest piece (the word, or what is left without letters at its ends) shared by at least four fifths of its forms.
    A source word with a single form loses a middle that the regrouped words show, if at least three of them do."""
    by, cell_of, out = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), []
    for (x, form, cell), n in forms.items():
        by[x][form] += n
        cell_of[x][cell] += n
    shown = collections.defaultdict(set)
    for x, t in sorted(by.items()):
        total, shared = sum(t.values()), collections.Counter()
        for form, n in t.items():
            for p in {p for p, _ in M.pieces(form)}:
                shared[p] += n
        good = [p for p, n in shared.items() if n >= .8 * total]
        if good:
            stem = max(good, key=lambda p: (len(p), shared[p], p))
            out.append((x, stem, shared[stem]))
            if len(t) > 1:
                fam = M.family(max(cell_of[x], key=lambda c: (cell_of[x][c], c)))
                for form in t:
                    for side, rest in (M.around(form, stem) or {}).items():
                        shown[side, fam, rest].add(x)
    known = sorted((k for k, xs in shown.items() if len(xs) >= 3), key=lambda k: (-len(k[2]), k))
    batch = []
    for x, stem, uses in out:
        cell = max(cell_of[x], key=lambda c: (cell_of[x][c], c))
        if len(by[x]) == 1:
            for side, fam, m in known:
                if fam == M.family(cell) and len(stem) - len(m) >= 3 and (stem.startswith(m) if side == "front" else stem.endswith(m)):
                    stem = stem[len(m):] if side == "front" else stem[:-len(m)]
                    break
        if list(state["rows"].get(x, {})) == [stem]:
            continue
        mids = {}
        for form, n in by[x].items():       # the middles its forms leave come along, or they would be spelt out first
            for side, rest in (M.around(form, stem) or {}).items():
                mids.setdefault(f"{side}|{cell}", collections.Counter())[rest] += n
        batch.append(("only row", x, stem, [uses, {k: dict(m) for k, m in mids.items()}]))
    return batch


def _middles(state, key, uses) -> None:
    """`key`: side|cell of an edge."""
    side, cell = key.split("|")
    t = state["mids"].setdefault(f"{side}|{M.family(cell)}", {})
    for m, n in uses.items():
        t[m] = t.get(m, 0) + n


def changed(state: dict, batch) -> dict:
    s = json.loads(json.dumps(state))
    for kind, a, b, n in batch:
        if kind == "as read":           # a whole state a step has already found
            s = json.loads(json.dumps(b))
        elif kind == "row":
            s["rows"].setdefault(a, {})[b] = n
        elif kind == "edge":
            s["edges"].setdefault(a, {})[b] = n[0]
            _middles(s, a, n[1])
        elif kind == "linker":
            s["linkers"][a] = n
            for ctx in list(s["events"]):
                if ctx.split("|")[1:2] not in ([""], []) and not ctx.endswith("linker"):
                    s["events"][ctx]["K"] = s["events"][ctx].get("K", 0) + n
        elif kind == "in place":
            s["edges"][a].pop(b[0], None)
            s["edges"][a][b[1]] = n[0]
            _middles(s, a, n[1])
        elif kind == "only row":
            s["rows"][a] = {b: n[0]}
            for side, uses in n[1].items():
                _middles(s, side, uses)
        elif kind == "habit":          # n: (own counts, the related language's table)
            s["given"].pop(a, None)
            if b:
                s["given"][a] = b
            name, where = a.split("|", 1)
            s[name][where] = M.blended(n[0], n[1], b)
        elif kind == "told":            # the middles of this side and family by what the source says of the word; the readings fill the tables
            s.setdefault("told", {}).update({f"{a}|{value}": {} for value in n})
        elif kind == "chain":
            s["mids"][a], s["mids"][a + M.CHAIN] = dict(b), dict(n)
        elif kind == "company":
            s.setdefault("company", {}).setdefault(a, {})[b] = n
            for ctx in list(s["events"]):       # the kind of step opens in every context it can follow; the readings settle how often it is taken
                if ctx != "start":
                    s["events"][ctx]["C"] = max(s["events"][ctx].get("C", 0), s["events"][ctx].get("U", 0) // 4)
        elif kind == "turn":
            way, held, stem, more = b
            rows, company, whole = s["rows"].setdefault(a, {}), s.setdefault("company", {}), max(n[1], n[0])
            if held is None:
                return changed(s, [("phrase", way + a, stem, (n[0], 0)), *batch[batch.index((kind, a, b, n)) + 1:]])
            rows.pop(held, None)
            rows[stem] = rows.get(stem, 0) + n[0]
            for w in [w for w in company.get(way + a, {}) if stem in w]:
                del company[way + a][w]
            if not any(company.get(way + a, {"": 0})):
                company.pop(way + a, None)
            if way == M.FURTHER:            # what stood as its own word opens the phrase now
                company.setdefault(M.OPENER + a, {}).update({**dict.fromkeys(more, n[0]), held: n[0], "": whole})
            else:
                company.setdefault(M.FURTHER + a, {}).update(dict.fromkeys((held, *more), n[0]))
                for ctx in s["events"]:
                    if ctx != "start":
                        s["events"][ctx]["W"] = max(s["events"][ctx].get("W", 0), s["events"][ctx].get("U", 0) // 4)
        elif kind == "phrase":
            t = s.setdefault("company", {}).setdefault(a, {})
            t[b] = n[0]
            if a.startswith(M.OPENER):
                t.setdefault("", n[0] + n[1])            # its own word comes every time, opened or not
            else:
                for ctx in s["events"]:
                    if ctx != "start":
                        s["events"][ctx]["W"] = max(s["events"][ctx].get("W", 0), s["events"][ctx].get("U", 0) // 4)
        elif kind == "joined":
            s.setdefault("joined", {}).setdefault(a, {})[b] = n
            side, letters = M.piece_of(b)
            for key, t in s["edges"].items():       # the same letters as a plain edge would go on explaining them; a form that needs it finds it again
                if letters and key.startswith(side + "|") and letters in t:
                    t[""] = t.get("", 0) + t.pop(letters)
        elif kind == "linker over":      # a word the owner link explains, taken from the rows that held it (b: those source words)
            s["linkers"][a] = n
            for x in b:
                s["rows"].get(x, {}).pop(a, None)
                if not s["rows"].get(x, True):
                    del s["rows"][x]
            for ctx in list(s["events"]):
                if ctx.split("|")[1:2] not in ([""], []) and not ctx.endswith("linker"):
                    s["events"][ctx]["K"] = s["events"][ctx].get("K", 0) + n
        elif kind == "no row":
            s["rows"].get(a, {}).pop(b, None)
            if not s["rows"].get(a, True):
                del s["rows"][a]
    return s


def sure(both, a, b, n) -> float:
    """The likelihood ratio (2 ln) of meeting in `both` of `n` places, where one stands in `a` and the other in `b`; 0 if they meet less than by chance."""
    if both * n <= a * b:
        return 0.0
    out = 0.0
    for k, e in ((both, a * b / n), (a - both, a * (n - b) / n), (b - both, (n - a) * b / n), (n - a - b + both, (n - a) * (n - b) / n)):
        if k > 0 and e > 0:
            out += k * math.log(k / e)
    return 2 * out


def propose_phrase(reader, now) -> list:
    """Open words that stand right after, or right before, the word of ONE source word far more often than by chance: one source word said by several words."""
    uses, have, out, types = collections.Counter(), now["state"].get("company") or {}, [], math.log2(len(reader.base.count))      # "=~x": see propose_turn
    for (x, _), n in now["counts"]["rows"].items():
        uses[x] += n
    words, pairs = sum(reader.base.count.values()), {k: n for k, n in now["after"].items() if k[0][:1] in (M.FURTHER, M.OPENER) and k[0][1:2] != "~"}
    bar = 2 * math.log(max(1, len(pairs)) / .01)
    for (k, w), n in pairs.items():
        of = max(uses[k[1:]], n)
        if n >= 3 and w not in have.get(k, {}) and sure(n, of, reader.base.count[w], words) >= bar:
            rest = of if k[0] == M.OPENER else of - n          # how often the other way is taken: after an opening word comes the own word all the same
            gain = n * reader.base.price(w) - n * math.log2((n + rest + 1) / n) - rest * math.log2((n + rest + 1) / (rest + 1)) - M.NAME - types - .5 * math.log2(n + 1)
            if gain > 0:
                out.append((-gain, k, w, (n, of - n)))
    return [("phrase", k, w, n) for _, k, w, n in sorted(out)]


def propose_turn(reader, now, rng, few: int = 6) -> list:
    """Of a phrase the kit may have taken the wrong word for the source word's own: the one that never changes, while its neighbour carries the endings. One proposal for each such source word:
    the two change places. Each is tried by itself; the few with most uses and as many others by lot."""
    rows, beside, out = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), []
    for (x, s), n in now["counts"]["rows"].items():
        rows[x][s] += n
    for (k, w), n in now["after"].items():
        if k[1:2] == "~":
            beside[k[0], k[2:]][w] += n
    for (way, x), t in sorted(beside.items()):
        whole, (held, most) = sum(rows[x].values()), max(sorted(rows[x].items()), key=lambda e: e[1])
        stems = collections.Counter()
        for w, n in t.items():
            for s in {w, *(w[:k] for k in range(M.LEAST_STEM, len(w))), *(w[k:] for k in range(1, len(w) - M.LEAST_STEM + 1))}:
                stems[s] += n
        good = [(n * len(s), s, n) for s, n in stems.items() if n >= max(4, .4 * whole) and len(s) > 2 and s != held and sum(s in w for w in t) > 1]
        if most >= .4 * whole and good:
            _, s, n = max(good)
            out.append((-n, x, (way, held, s, tuple(sorted(w for w, k in t.items() if k >= .4 * whole and s not in w))), (n, whole)))
        elif way == M.FURTHER:          # one word that never changes, held by the kit as company of a kind of word or as a person: rather this source word's
            w, n = max(sorted(t.items()), key=lambda e: e[1])
            if n >= max(4, .4 * whole) and w not in ((now["state"].get("company") or {}).get(way + x) or {}) and 2 * n >= reader.base.count[w]:
                out.append((-n, x, (way, None, w, ()), (n, whole)))
    out.sort()
    out = out[:few] + rng.sample(out[few:], min(few, len(out[few:])))
    return [("turn", x, what, n) for _, x, what, n in out]


def propose_company(reader, now) -> list:
    """Open words that stand right after one kind of linked word clearly more than after the other kinds, by the bits that would save."""
    beside, whole, have, out = collections.defaultdict(collections.Counter), collections.Counter(), now["state"].get("company") or {}, []
    of_word = collections.Counter()
    for (place, w), n in now["after"].items():
        if place[:1] in (M.FURTHER, M.OPENER):
            continue
        beside[place][w] += n
        whole[place] += n
        of_word[w] += n
    for (place, w), n in now["counts"]["company"].items():
        if place[:1] in (M.FURTHER, M.OPENER):
            continue
        whole[place] += n
        of_word[w] += n
    bar = 2 * math.log(max(1, sum(map(len, beside.values()))) / .01)     # one false word in a hundred texts
    for place, t in beside.items():
        for w, n in t.items():
            if n >= 5 and sure(n, whole[place], of_word[w], sum(whole.values())) >= bar and w not in have.get(place, {}):
                gain = n * (reader.base.price(w) + math.log2(n / whole[place])) - M.company_cost(reader.base, n)
                if gain > 0:
                    out.append((-gain, place, w, n))
    return [("company", place, w, n) for _, place, w, n in sorted(out)]


def reader_told(verses) -> dict:
    """{family: what the source says of its words beside their cell (as the tense)}."""
    out: dict = {}
    for v in verses:
        for w in v["src"]:
            if M.told(w):
                out.setdefault(M.family(w[M.CELL]), set()).add(M.told(w))
    return out


def propose_told(reader, now) -> list:
    """That a side of a family of words depends on what the source says of the word: its middles get a table of uses for each tense, leaning on the common one."""
    values, have = reader_told(reader.verses), {key.rpartition("|")[0] for key in now["state"].get("told") or {}}
    return [("told", side, "", sorted(values[side.split("|")[1]])) for side in sorted(now["state"]["mids"]) if side not in have and side.split("|")[1] in values]


def one_by_one(reader, now, batch, limit) -> tuple:
    """Those of a few proposals that pay, each tried by itself on top of the ones taken before it, and the state with them; ([], None) where none does."""
    taken, best = [], None
    for b in batch:
        new = reader.settle(changed((best or now)["state"], [b]), hot=False)
        if new["length"]["total"] < (best["length"]["total"] if best else limit):
            taken, best = [*taken, b], new
    return taken, best


def with_pieces(reader, state, batch) -> tuple:
    """The chain proposals under which pieces are in use once the text has settled, and the state with only those: ([], None) where there is none.
    A table of next pieces that has run empty says nothing, it only turns the course of the loop."""
    while batch:
        new = reader.settle(changed(state, batch), hot=False)
        living = [b for b in batch if any(new["state"]["mids"].get(b[1] + M.CHAIN, ()))]
        if len(living) == len(batch):
            return batch, new
        batch = living
    return [], None


def propose_chain(reader, now) -> list:
    """For each kind of word with middles: the pieces these are made of (chains.py), from the middles in use and from those of open words that hold a known
    stem of a free source word and were too dear so far. One whole proposal each, the kind with most to win first."""
    state = now["state"]
    uses = {side: collections.Counter(t) for side, t in state["mids"].items() if not side.endswith(("|-", M.CHAIN)) and side + M.CHAIN not in state["mids"]}
    prices, more = M.Prices(state, seen=reader.seen), collections.Counter()
    for n, unexplained, used in now["left"]:
        v, used = reader.verses[n], set(used)
        for k in unexplained:
            word, found = v["tgt"][k], None
            for i, w in enumerate(v["src"]):
                for stem in state["rows"].get(w[M.X], ()) if i not in used and w[M.CELL] else ():          # a small word says nothing of how words are built
                    if M.LEAST_STEM <= len(stem) < len(word) and stem in word and (found is None or len(stem) > len(found[1])):
                        found = (w, stem)
            if found:
                for side, rest in (M.around(word, found[1]) or {}).items():
                    key = f"{side}|{M.family(found[0][M.CELL])}"
                    if rest and key + M.CHAIN not in state["mids"]:
                        uses.setdefault(key, collections.Counter())[M.pieces_of(prices.rest(side, found[0][M.CELL], rest)[2])[0]] += 1
                        more[key] += 1
    out = []
    for side, t in sorted(uses.items(), key=lambda kv: (-more[kv[0]], kv[0])):
        got = C.sift(t)
        if got:
            out.append(("chain", side, got[0], got[1]))
    return out


def propose_joined(reader, now) -> list:
    """Letters at one end of linked words that stand there clearly more where a small source word near by is free: the surest one per side and source word.
    Who may carry it: the word it belongs to, or any word near by where that is the surer."""
    held, have = now.get("held") or {}, now["state"].get("joined") or {}
    tried = [k for k in held if k[2] and not k[0].startswith("~")]
    bar, best = 2 * math.log(max(1, len(tried)) / .01), {}
    star = lambda x, piece: piece.replace(":", "*:", 1) if x.startswith("*") else piece
    for x, fam, piece in tried:
        name, side = x.lstrip("*"), piece.split(":")[0]
        n, own = held[x, fam, piece], have.get(name, {})
        if n >= 5 and star(x, piece) not in own and (not any(own) or x.startswith("*") == any("*:" in p for p in own)):
            s = sure(n, held[x, fam, ""], held[f"~{fam}", "", piece], held[f"~{fam}", "", ""])
            mine = [q.replace("*:", ":") for q in own if q and q.startswith(side)]
            if any(len(q) > len(piece) and held.get((x, fam, q), 0) >= .9 * n for q in mine):      # a part of one the kit has
                continue
            if s >= bar and (s, piece, name == x) > best.get((x, side), (0, "", False, 0))[:3]:
                best[x, side] = (s, piece, name == x, n)
    top, free = {}, collections.Counter()
    for (x, side), (s, piece, _, n) in best.items():       # the surer side only; the other may come in a later round
        fuller = [(len(q), held[y, f, q], q) for y, f, q in tried if y == x and q.startswith(side) and len(q) > len(piece) and held[y, f, q] >= .9 * n
                  and (q.startswith(piece) if side == "front" else q.endswith(piece.partition(":")[2]))]
        if fuller:                  # cut too short: the longest one that nearly all of its words show
            _, n, piece = max(fuller)
        name = x.lstrip("*")
        if star(x, piece) in have.get(name, {}):        # the kit has it: what was found is a part of it
            continue
        if (s, piece, name == x) > top.get(name, (0, "", False))[:3]:
            top[name] = (s, piece, name == x, n, x)
    for x, _, piece in held:
        if piece == "" and x.lstrip("*") in top and top[x.lstrip("*")][4] == x:
            free[x.lstrip("*")] += held[x, _, piece]
    out = []
    for x, (s, piece, _, n, key) in sorted(top.items(), key=lambda t: (-t[1][0], t[0])):
        out.append(("joined", x, star(key, piece), n))
        if "" not in have.get(x, {}):
            out.append(("joined", x, "", max(1, free[x] - n)))
    return out


def cuttable(state, x: str, piece: str) -> list:
    """[(source word, stem, the stem without the piece)] for the stems that have the letters of a small word's piece in them."""
    side, letters = M.piece_of(piece)
    ends = str.startswith if side == "front" else str.endswith
    return [(y, s, s[len(letters):] if side == "front" else s[:-len(letters)]) for y, t in sorted(state["rows"].items()) if y != x
            for s in sorted(t) if ends(s, letters) and len(s) - len(letters) >= M.LEAST_STEM]


def cut_stems(reader, now, adding, x: str, piece: str) -> dict:
    """A piece tried with the stems that have its letters in them. The kit may hold them whole, and then the piece has nothing left to say; cut everywhere,
    it loses the words of which it is a fixed part. So every stem is read whole and cut, and each word keeps its better way.
    {"whole", "all", "each": total bits, "cut": stems cut, "of": stems that could be, "stays": whether the piece is in that best state, "batch": what makes the best of it}."""
    whole = reader.settle(changed(now["state"], adding), hot=False, want="state") if adding else now
    stems = cuttable(now["state"], x, piece)
    steps = lambda some: [op for y, s, rest in some for op in (("row", y, rest, now["state"]["rows"][y][s] + now["state"]["rows"][y].get(rest, 0)), ("no row", y, s, 0))]
    out = {"whole": whole["length"]["total"], "all": None, "each": None, "cut": 0, "of": len(stems), "stays": piece in whole["state"].get("joined", {}).get(x, {}), "batch": adding}
    if not stems:
        return out
    again = [("joined", x, p, n) for p, n in now["state"].get("joined", {}).get(x, {}).items()] or adding
    al = reader.settle(changed(now["state"], [*again, *steps(stems)]), hot=False, want="state")
    out["all"] = al["length"]["total"]
    best = whole if out["whole"] <= out["all"] else al
    for start in (al, best):            # both stems side by side, so that they are weighed at the same prices; then once more from the best
        best = side_by_side(reader, start, stems, best)
    if best is not whole and best is not al:
        out["each"] = best["length"]["total"]
    out["stays"] = piece in best["state"].get("joined", {}).get(x, {})
    if best is not whole:
        rows = best["state"]["rows"]
        out["cut"] = sum(s not in rows.get(y, {}) and rest in rows.get(y, {}) for y, s, rest in stems)
        out["batch"] = [("as read", "", best["state"], 0)]
    return out


def side_by_side(reader, start, stems, best) -> dict:
    """The better of `best` and what comes of `start` when each word has its stem whole and cut, at equal uses, and then the dearer one of the two goes."""
    rows = start["state"]["rows"]
    uses = {(y, s): max(1, (rows.get(y, {}).get(s, 0) + rows.get(y, {}).get(rest, 0)) // 2) for y, s, rest in stems if s in rows.get(y, {}) or rest in rows.get(y, {})}
    both = changed(start["state"], [op for y, s, rest in stems if (y, s) in uses for op in (("row", y, s, uses[y, s]), ("row", y, rest, uses[y, s]))])
    counts = reader.worth(both)
    saved, used = counts["saved"], counts["rows"]
    gain = lambda y, s: saved[y, s] - M.row_cost(y, s, reader.base, used[y, s], both["rows"])
    drop = []
    for y, s, rest in stems:
        if (y, s) in uses:
            a, b = gain(y, s), gain(y, rest)
            if a <= 0 or b <= 0:        # where both pay for themselves, both stay
                drop.append(("no row", y, s if a <= b else rest, 0))
    new = reader.settle(changed(both, drop), hot=False, want="state")
    return new if new["length"]["total"] < best["length"]["total"] else best


def propose_cuts(reader, now) -> list:
    """The small word whose piece gains most when stems that hold its letters are cut, one word at a time (`cut_stems`): pieces of the kit, and the surest ones not in it."""
    state, new = now["state"], propose_joined(reader, now)
    pieces = [(sum(state["rows"][y][s] for y, s, _ in cuttable(state, x, p)), x, p, [op for op in new if op[1] == x and op[2] in (p, "")] if p not in state.get("joined", {}).get(x, {}) else [])
              for x, p in dict.fromkeys([*((x, p) for x, t in sorted(state.get("joined", {}).items()) for p in t if p), *((x, p) for _, x, p, _ in new if p)])]
    best = (now["length"]["total"], [])
    for uses, x, p, adding in sorted(pieces, key=lambda t: (-t[0], t[1:3]))[:CUTS]:
        if uses >= 5:
            got = cut_stems(reader, now, adding, x, p)
            total = min(t for t in (got["whole"], got["all"], got["each"]) if t is not None)
            if got["batch"] and total < best[0]:
                best = (total, got["batch"])
    return best[1]


def propose_habits(reader, now) -> list:
    """How much each table of the related language should count for, where another weight looks shorter."""
    own, out = M.state_of(now["counts"]), []
    for name, tables in reader.base.habits.items():
        for where, given in tables.items():
            t, key, bits = own[name].get(where, {}), f"{name}|{where}", {}
            for w in M.WEIGHTS:
                mix = M.blended(t, given, w)
                n = sum(mix.values()) + 1
                bits[w] = M.table_bits(mix, w) - sum(now["counts"][name][where, e] * math.log2((mix.get(e, 0) + .5) / n) for e in t)
            best, at = min(M.WEIGHTS, key=lambda w: (bits[w], w)), now["state"]["given"].get(key, 0)
            if bits[at] - bits[best] > 1:
                out.append((bits[best] - bits[at], key, best, t))
    return [("habit", key, w, (t, reader.base.habits[key.split("|", 1)[0]][key.split("|", 1)[1]])) for _, key, w, t in sorted(out, key=lambda r: r[:2])]


def propose_alike(reader, now) -> list:
    """For source words left untranslated: the stem of one of like meaning, where an unexplained word of at least a third of the verses holds it."""
    words, rows = collections.defaultdict(list), now["state"]["rows"]
    for n, unexplained, used in now["left"]:
        v, taken = reader.verses[n], set(used)
        here = [v["tgt"][k] for k in unexplained]
        for x in {w[M.X] for i, w in enumerate(v["src"]) if i not in taken and w[M.X] in reader.base.alike}:
            words[x].append(here)
    out = []
    for x, verses in sorted(words.items()):
        stems = list(dict.fromkeys(s for y in reader.base.alike[x] for s in sorted(rows.get(y, ())) if len(s) >= 3 and s not in rows.get(x, {})))
        hits = [(sum(any(s in w for w in here) for here in verses), -k, s) for k, s in enumerate(stems)]
        if hits and 3 * max(hits)[0] >= len(verses):
            out.append(("row", x, max(hits)[2], max(hits)[0]))
    return out


def propose(kind, reader, now, rng) -> list:
    state = now["state"]
    if kind in ("rows", "rows again"):
        return propose_rows(reader, state, now["left"], kind == "rows again", rng)
    if kind == "edges":
        return propose_edges(state, now["beside"])
    if kind == "longer edges":
        return propose_longer(state, now["beside"])
    if kind == "common":
        return propose_common(reader, state, now["left"])
    if kind == "regroup":
        return propose_regroup(state, now["forms"])
    if kind == "names":
        return [("row", x, w, n) for x, t in sorted(reader.names.items()) for w, n in t.items() if w not in state["rows"].get(x, {})]
    if kind == "joined":
        return propose_joined(reader, now)
    if kind == "told":
        return propose_told(reader, now)
    if kind == "chain":         # that beginnings (or ends) may be rows of known pieces: one whole proposal for each kind of word, the one with most pieces first
        return propose_chain(reader, now)
    if kind == "cuts":
        return propose_cuts(reader, now)
    if kind == "phrase":
        return propose_phrase(reader, now)
    if kind == "turn":
        return propose_turn(reader, now, rng)
    if kind == "company":
        return propose_company(reader, now)
    if kind == "alike":
        return propose_alike(reader, now)
    if kind == "habits":
        return propose_habits(reader, now)
    if kind == "linkers":
        whole = sum(now["between"].values())
        out = [("linker", w, "", n) for w, n in sorted(now["between"].items(), key=lambda t: (-t[1], t[0])) if n >= 5 and w not in state["linkers"]
               and n * (reader.base.price(w) + math.log2(n / whole)) > 20][:10]
        # words right between an owner and what it owns that a source word's row now holds (an "of" given to an article)
        words, claims = P.owner_words(reader.verses, {x: set(t) for x, t in state["rows"].items()})
        out += [("linker over", w, tuple(sorted(claims[w])), n) for w, n in words.most_common(10)
                if n >= 20 and w not in state["linkers"] and w in claims]
        return out
    c, out = now["counts"], []
    for x, t in state["rows"].items():
        for stem in t:
            worth = c["saved"][x, stem] - M.row_cost(x, stem, reader.base, sum(t.values()), state["rows"])
            if worth < 0:
                out.append((worth, x, stem))
    return [("no row", x, stem, 0) for _, x, stem in sorted(out)]


def save(path: Path, data) -> None:
    new = path.with_suffix(".new")
    new.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    os.replace(new, path)


def loop(verses, folder, settings=None, *, first=None, lemmas=None, sister=None, habits=None, alike=None, stop_after=None, say=lambda line: None) -> dict:
    """Runs until nothing helps any more. Returns the best state with its number. `first`: a state to start from (first.py) in place of nothing. `lemmas`: {source name: its dictionary form}, to look for words that sound alike. `sister`: {source word: its stem in a related language}, for the same. `habits`: its tables (events, hows), to start with. `alike`: {source word: {one of like meaning: distance}}. `stop_after`: rounds after which to stop early (for tests of the going on)."""
    opts = {**SETTINGS, **(settings or {})}
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    text = hashlib.sha256(json.dumps([[v["id"], v["src"], v["tgt"]] for v in verses], ensure_ascii=False).encode()).hexdigest()[:12]
    kept = {k: v for k, v in opts.items() if k not in ("workers", "max_rounds", "engine")}
    if not opts.get("company"):
        kept.pop("company", None)
    if not opts.get("phrase"):
        kept.pop("phrase", None)
    if not opts.get("joined"):
        kept.pop("joined", None)
    kinds = (*(["names"] if lemmas or sister else []), *KINDS, *(["habits"] if habits else []), *(["alike"] if alike else []), *(["told"] if reader_told(verses) else []), *(["company"] if opts.get("company") else []), *(["phrase", "turn"] if opts.get("phrase") else []), *(["joined", "cuts"] if opts.get("joined") else []), *(["chain"] if opts.get("chain") else []))
    if alike:
        kept["alike"] = hashlib.sha256(json.dumps(alike, sort_keys=True).encode()).hexdigest()[:12]
    if habits:
        kept["habits"] = hashlib.sha256(json.dumps(habits, sort_keys=True).encode()).hexdigest()[:12]
    if sister:
        kept["sister"] = hashlib.sha256(json.dumps(sister, sort_keys=True).encode()).hexdigest()[:12]
    if lemmas:
        kept["names"] = hashlib.sha256(json.dumps(lemmas, sort_keys=True).encode()).hexdigest()[:12]
    if first:
        kept["first"] = hashlib.sha256(json.dumps(first, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    where = folder / "state.json"
    if where.exists():
        at = json.loads(where.read_text(encoding="utf-8"))
        if (at["version"], at["text"], at["settings"]) != (VERSION, text, kept):
            raise SystemExit(f"{folder} was made by another program version, text or setting: take a new folder")
    else:
        at = {"version": VERSION, "text": text, "settings": kept, "round": 0, "turn": 0, "idle": 0, "size": {k: opts["batch"] for k in kinds}, "shaken": 0, "state": M.empty(), "best": None, "done": False, "bare": None}
    reader, done = Reader(verses, opts, lemmas, sister, habits, alike), 0
    try:
        at["bare"] = reader.trial(M.empty(), 0)
        if habits and not at["round"]:
            first = M.with_given(json.loads(json.dumps({**(first or M.empty()), "given": {}})), {f"{n}|{c}": 100 for n, t in habits.items() for c in t}, habits)
        if first and not at["round"]:
            at["state"] = reader.settle({**first, "events": {c: dict(t) for c, t in (first["events"] or at["bare"]["events"]).items()}}, hot=not first["events"])["state"]
        now = reader.read(at["state"] if at["round"] or first else at["bare"])
        bare = sum(reader.base.price(w) for v in verses for w in v["tgt"])
        while not at["done"] and at["round"] < opts["max_rounds"] and (stop_after is None or done < stop_after):
            rng = random.Random(f"{opts['seed']} {at['round']}")
            climbing = at["round"] < opts["climb"]      # the free climb out of the empty state: the first rows cost more than they save
            kind, before = kinds[at["turn"] % len(kinds)], now["length"]["total"]
            batch = propose(kind, reader, now, rng)[:at["size"][kind]]
            keep = False
            if batch:
                free, limit = climbing and kind not in ("regroup", "chain", "told", "turn"), before - opts["least_gain"] * before
                if kind == "chain":
                    batch, new = with_pieces(reader, now["state"], batch)
                elif kind in ("told", "turn"):
                    batch, new = one_by_one(reader, now, batch, limit)
                else:
                    new = reader.settle(changed(now["state"], batch), hot=climbing, below=None if free else limit)
                keep = bool(batch) and (free or new["length"]["total"] < limit)
            line = {"round": at["round"], "kind": kind, "tried": len(batch), "kept": keep, "before": round(before, 1), "after": round(new["length"]["total"], 1) if batch else None, "version": VERSION}
            if keep:
                at["state"] = new["state"]
                now = new
                at["idle"], at["size"][kind] = 0, min(opts["batch"], at["size"][kind] * 2)
            elif len(batch) > 8:
                at["size"][kind] = len(batch) // 4
                at["turn"] -= 1
            else:
                at["idle"] += 1
                at["size"][kind] = opts["batch"]
            at["turn"] += 1
            if climbing:
                at["idle"], at["size"] = 0, {k: opts["batch"] for k in kinds}
                if at["round"] == opts["climb"] - 1 and now["length"]["total"] >= bare:
                    at["best"] = {**{k: v for k, v in reader.read(at["bare"]).items() if k in ("state", "length")}, "round": 0}   # what has to be beaten
            if at["idle"] >= len(kinds):
                total = now["length"]["total"]
                if at["best"] is None or total < at["best"]["length"]["total"]:
                    at["best"] = {"state": now["state"], "length": now["length"], "round": at["round"]}
                if at["shaken"] >= opts["shakes"]:
                    at["done"] = True
                else:   # out of a corner: some rows go, and the loop climbs again from the best state
                    at["shaken"] += 1
                    s = at["best"]["state"]
                    lost = [("no row", x, t, 0) for x, r in sorted(s["rows"].items()) for t in r if rng.random() < opts["shake"]]
                    now, at["idle"], line["shake"] = reader.settle(changed(s, lost)), 0, len(lost)
                    at["state"] = now["state"]
            at["round"] += 1
            done += 1
            save(where, at)
            with open(folder / "rounds.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
            say(json.dumps(line))
        total = now["length"]["total"]
        best = at["best"] if at["best"] and at["best"]["length"]["total"] <= total else {"state": now["state"], "length": now["length"], "round": at["round"]}
        return {**best, "rounds": at["round"], "done": at["done"], "bare": bare}
    finally:
        reader.close()


def widen(reader, state, kit) -> dict:
    """The finished state with the rows of another kit that did not pay, read a few times but not trimmed: what is new in it is a guess, outside the number."""
    batch = [("row", x, s, n) for x, t in kit["rows"].items() for s, n in t.items() if s not in state["rows"].get(x, {})]
    wide = changed(state, batch)
    for soft in (.1, .05, .02):
        wide = reader.trial(wide, soft)
    return wide


def fit(verses, state, base, seen, beam=6) -> dict:
    """Verses the loop has not read, priced with a finished state (`seen`: how often each source word stood in the text it did read): bits with the kit against bits of the bare word list."""
    prices, base = M.Prices(state, seen=seen), base.plain()
    got = [M.encode(v, prices, base, beam)[0] for v in verses]
    words = [w for v in verses for w in v["tgt"]]
    bare = sum(map(base.price, words))
    return {"words": len(words), "bits a word, kit": sum(got) / len(words), "bits a word, bare": bare / len(words), "saved": 1 - sum(got) / bare}
