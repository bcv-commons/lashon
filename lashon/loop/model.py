# SPDX-License-Identifier: MIT
"""The measuring number: how many bits describe a text, given the source's trees and a kit.

A verse is {"id", "src", "tgt"}. A source word is a tuple (lexeme, cat, cell, clause, part, owners, owned): cat = its place in
the order tables (verb, subject ...), cell = what a form may mark (person and number of a verb; number and owner / owned of a
noun), owners = places of the nouns that belong to it, owned = place of the noun it belongs to, or -1.

The target is read from left to right. Each word is one of
  unexplained   its price is that of the bare word list (`Base`), the same in every state of the loop;
  linked        one unused source word is chosen (by clause, part and cat, never by its place in the source's order), and the
                form is spelt as a stem of the kit, alone, with edge + middle before it, middle + edge after it, or both;
  a linker      a word of the kit standing between a noun and the noun that belongs to it.
Choosing a source word costs only what is open at that place: words with a row in the kit, not yet used.
Total = kit + these prices. Every row, edge, linker, middle and table entry costs bits, so a useless rule makes it longer.
"""
from __future__ import annotations

import collections
import math

LETTER = math.log2(27)
REST = 6          # longest edge + middle, in letters
LEAST_STEM = 2
WAYS = ("whole", "front", "end", "both")
X, CAT, CELL, CLAUSE, PART, OWNERS, OWNED = range(7)
Counter = collections.Counter


class Base:
    """The bare word list of the training text: seen words by their share, unseen ones by their letters."""

    def __init__(self, verses, near=None, habits=None, alike=None):
        self.alike = alike or {}     # {source word: [more frequent source words that mean much the same, the nearest first]}
        self.habits = habits or {"events": {}, "hows": {}}     # tables of a related language, which a kit may use at no cost
        self.near = near or {}      # {source name: {word of the list: bits}}: the cheap way to name a word that sounds like it (first.py)
        self.count = Counter(w for v in verses for w in v["tgt"])
        self.n = sum(self.count.values())
        self.two, self.one = Counter(), Counter()
        for w in self.count:
            for a, b in zip("^" + w, w + "$"):
                self.two[a + b] += 1
                self.one[a] += 1
        self.letters = len(self.one) + 1
        self.parts = {p for w in self.count for k in range(1, min(REST, len(w) - LEAST_STEM) + 1) for p in (w[k:], w[:-k])}
        self.inside = {p for w in self.count for p, sides in pieces(w) if sides == 2}

    def price(self, w: str) -> float:
        c = self.count.get(w, 0)
        if c:
            return -math.log2((c - .5) / self.n)
        spelt = -sum(math.log2((self.two[a + b] + .1) / (self.one[a] + .1 * self.letters)) for a, b in zip("^" + w, w + "$"))
        return spelt - math.log2(.5 * len(self.count) / self.n)


def pieces(word: str) -> list:
    """The word itself, and what is left of it without some letters at one end or at both: (piece, ends cut). At least three letters stay."""
    longest, out = min(REST, len(word) - 3), [(word, 0)]
    for a in range(1, longest + 1):
        out += [(word[a:], 1), (word[:-a], 1)]
    for a in range(1, longest + 1):
        out += [(word[a:-b], 2) for b in range(1, min(REST, len(word) - 3 - a) + 1)]
    return out


def around(word: str, stem: str) -> dict:
    """What stands beside a stem in a word: {"front": letters, "end": letters}, only the sides where there is something; None if the stem is not in it."""
    if word.endswith(stem):
        return {"front": word[:-len(stem)]} if word != stem else {}
    if word.startswith(stem):
        return {"end": word[len(stem):]}
    k = word.find(stem)
    return None if k < 0 else {"front": word[:k], "end": word[k + len(stem):]}


def sides(link) -> list:
    """The marked sides of a link: [(side, edge, middle)]. A form with both has pairs where the others have one edge and one middle."""
    _, _, how, edge, mid = link
    return [] if how == "whole" else [(how, edge, mid)] if how != "both" else [("front", edge[0], mid[0]), ("end", edge[1], mid[1])]


def said(side: str, edge: str, mid: str) -> str:
    return edge + mid if side == "front" else mid + edge


def empty() -> dict:
    """A state with nothing learned. rows {lexeme: {stem: uses}}, edges {side|cell: {edge: uses}}, linkers {form: uses}; given {table|context: weight}: started from a related language's; the rest are tables."""
    return {"rows": {}, "edges": {}, "linkers": {}, "mids": {}, "events": {}, "hows": {}, "given": {}}


def copied(s: str, base: Base, x: str, rows: dict) -> int:
    """The place of a stem among those of the source words that mean much the same as `x`; 0: not there."""
    k = 0
    for y in base.alike.get(x, ()):
        for stem in sorted(rows.get(y, ())):
            k += 1
            if stem == s:
                return k
    return 0


def spell(s: str, base: Base, x: str = "", rows=None) -> float:
    """Naming a stem: by its letters, as a word of the word list, or as such a word without some letters at one end or at both;
    for a source name `x` also as the word that sounds most like it, or second most, and so on."""
    ways = [(len(s) + 1) * LETTER]
    if s in base.count:
        ways.append(math.log2(len(base.count)))
    elif s in base.parts:
        ways.append(math.log2(len(base.count)) + 1 + math.log2(REST))
    elif s in base.inside:
        ways.append(math.log2(len(base.count)) + 2 + 2 * math.log2(REST))
    if s in base.near.get(x, ()):
        ways.append(base.near[x][s])
    k = copied(s, base, x, rows) if rows else 0      # a stem that a word of like meaning has already
    if k:
        ways.append(3.0 + 2 * (k.bit_length() - 1))
    return 1 + min(ways)


def shares(table: dict, prior=None, weight: float = 1.0) -> dict:
    n = sum(table.values()) + weight
    keys = set(table) | set(prior or ())
    return {k: -math.log2((table.get(k, 0) + weight * (prior or {}).get(k, 1 / (len(keys) + 1))) / n) for k in keys}


def family(cell: str) -> str:
    """Which forms share their middles: those of verbs, of nouns, of each other class. A frequent noun ending says nothing about verbs."""
    return cell.split(":")[0] if ":" in cell else "v" if cell else "-"


class Prices:
    """The state's counts turned into prices, once per pass. `soft`: the share given to every kind of next word alike, for trying
    out changes (else a loop that has linked nothing finds every link too dear); the number itself never uses it.
    `kit` = (base, number of source words, rows too?): each use of a middle or an edge (and of a row, if asked) also carries its
    share of the entry's cost in the kit, so that entries used once or twice die out. Never part of the number."""

    def __init__(self, state: dict, soft: float = 0.0, kit=None, seen=None):
        self.soft = soft
        # how often a source word is translated at all: its uses in the kit over its occurrences in the source the loop read
        self.rate = {x: min(1.0, (sum(t.values()) + .5) / ((seen or {}).get(x, 0) + 1)) if seen else 1.0 for x, t in state["rows"].items()}
        self.rows = {x: shares(t, weight=.5) for x, t in state["rows"].items()}
        self.edges = {k: shares({"": 0, **t}) for k, t in state["edges"].items()}
        self.mids = {side: (shares({"": 0, **t}), math.log2(sum(t.values()) + 2)) for side, t in state["mids"].items()}
        self.linkers = shares(state["linkers"], weight=.5) if state["linkers"] else {}
        if kit:
            base, lexemes, rows_too = kit
            for x, t in state["rows"].items() if rows_too else ():
                for s, n in t.items():
                    self.rows[x][s] += (NAME + spell(s, base, x, state["rows"])) / max(n, 1)
            for side, t in state["mids"].items():
                for m, n in t.items():
                    if m:
                        self.mids[side][0][m] += (len(m) + 1) * LETTER / max(n, 1)
            for k, t in state["edges"].items():
                for e, n in t.items():
                    if e:
                        self.edges[k][e] += (len(e) + 4) * LETTER / max(n, 1)
        whole = Counter()
        for t in state["events"].values():
            whole.update(t)
        n = sum(whole.values())
        self.floor = {e: (c + .5) / (n + 20) for e, c in whole.items()}
        self.least = .5 / (n + 20)
        self.events = {ctx: (t, sum(t.values())) for ctx, t in state["events"].items()}
        self.hows = {c: shares({**dict.fromkeys(WAYS, 0), **t}) for c, t in state["hows"].items()}
        self.memo: dict = {}

    def weight(self, ctx: str, e: str) -> float:
        got = self.memo.get((ctx, e))
        if got is None:
            t, n = self.events.get(ctx, ({}, 0))
            got = self.memo[ctx, e] = (1 - self.soft) * (t.get(e, 0) + 2 * self.floor.get(e, self.least)) / (n + 2) + self.soft / 4
        return got

    def steps(self, src, g, p: int, used: int, linker: bool, have: int) -> tuple:
        """What may come next here and its price: (bits of an unexplained word, bits of a linker or None, {source place: bits}).
        Only source words with a row in the kit count; within one kind of step they share by how often each is translated at all."""
        ctx = context(src, g, p, used, linker)
        free = have & ~used
        self.open = ["U"]
        u = all_ = self.weight(ctx, "U")
        k = self.weight(ctx, "K") if self.linkers and p >= 0 and not linker and (g[p].get("owner", 0) | g[p].get("owned", 0)) & ~used else 0.0
        all_ += k
        if k:
            self.open.append("K")
        open_ = []
        for e, mask in g[p].items():
            mask &= free
            if mask:
                w = self.weight(ctx, e)
                all_ += w
                self.open.append(e)
                here, total = [], 0.0
                while mask:
                    low = mask & -mask
                    i = low.bit_length() - 1
                    r = self.rate[src[i][X]]
                    here.append((i, r))
                    total += r
                    mask ^= low
                open_.append((w / total, here))
        self.all = all_
        return -math.log2(u / all_), -math.log2(k / all_) if k else None, {i: math.log2(all_ / (w * r)) for w, here in open_ for i, r in here}

    def how(self, cat: str, how: str) -> float:
        bits = self.hows[cat][how] if cat in self.hows else math.log2(len(WAYS))
        return min(bits, 2.0) if self.soft else bits

    def rest(self, side: str, cell: str, rest: str) -> tuple:
        """The cheapest way to say `rest` as edge and middle: (bits, edge, middle)."""
        key = (side, cell, rest)
        if key not in self.memo:
            edges, (mids, new) = self.edges.get(f"{side}|{cell}", {"": 0.0}), self.mids.get(f"{side}|{family(cell)}", ({}, 1.0))
            best = None
            for e, bits in edges.items():
                if rest.startswith(e) if side == "front" else rest.endswith(e):
                    m = rest[len(e):] if side == "front" else rest[:len(rest) - len(e)]
                    total = bits + (mids[m] if m in mids else 6 * (1 - self.soft) if self.soft else new + (len(m) + 1) * LETTER)
                    if best is None or (total, e) < best[:2]:
                        best = (total, e, m)
            self.memo[key] = best
        return self.memo[key]


def groups(src) -> list:
    """For each place p (and -1, the start): {event: bitmask of the source words it may lead to}. Inside a clause the source's
    order is never looked at; between clauses only whether a word stands in the next, the one before or a further clause."""
    out, number = [], {}
    for w in src:
        number.setdefault(w[CLAUSE], len(number))
    for p in [*range(len(src)), -1]:
        g = collections.defaultdict(int)
        for i, w in enumerate(src):
            if i == p:
                continue
            step = number[w[CLAUSE]] - (number[src[p][CLAUSE]] if p >= 0 else -1)
            if p < 0:
                rel = "next" if step == 1 else "further"
            elif i in src[p][OWNERS]:
                rel = "owner"
            elif src[p][OWNED] == i:
                rel = "owned"
            else:
                rel = {1: "next", -1: "before"}.get(step, "further") if step else "part" if w[PART] == src[p][PART] else "clause"
            g[rel if rel in ("owner", "owned") else f"{rel}:{w[CAT]}"] |= 1 << i
        out.append(dict(g))
    return out


def context(src, g, p: int, used: int, linker: bool) -> str:
    if p < 0:
        return "start"
    free = ~used
    mode = "owner" if g[p].get("owner", 0) & free else "owned" if g[p].get("owned", 0) & free else ""
    return f"{src[p][CAT]}|{mode}|{'linker' if linker else ''}"


def offers(v, prices: Prices) -> list:
    """For each target word: [(source place, bits of the form, stem, how, edge, middle)], the cheapest spelling per source word."""
    src = v["src"]
    here = [(i, s, bits) for i, w in enumerate(src) for s, bits in prices.rows.get(w[X], {}).items()]
    out = []
    for word in v["tgt"]:
        best: dict = {}
        for i, s, bits in here:
            if s not in word:
                continue
            extra, cat, cell = len(word) - len(s), src[i][CAT], src[i][CELL]
            ways = []
            if not extra:
                ways.append((bits + prices.how(cat, "whole"), s, "whole", "", ""))
            elif len(s) >= LEAST_STEM:
                if extra <= REST and word.endswith(s):
                    b, e, m = prices.rest("front", cell, word[:extra])
                    ways.append((bits + prices.how(cat, "front") + b, s, "front", e, m))
                if extra <= REST and word.startswith(s):
                    b, e, m = prices.rest("end", cell, word[len(s):])
                    ways.append((bits + prices.how(cat, "end") + b, s, "end", e, m))
                k = word.find(s, 1)
                while 0 < k < extra and k <= REST:       # inside the word, wherever it stands
                    if extra - k > REST:
                        k = word.find(s, k + 1)
                        continue
                    (b, e, m), (b2, e2, m2) = prices.rest("front", cell, word[:k]), prices.rest("end", cell, word[k + len(s):])
                    ways.append((bits + prices.how(cat, "both") + b + b2, s, "both", (e, e2), (m, m2)))
                    k = word.find(s, k + 1)
            for way in ways:
                if i not in best or way < best[i]:
                    best[i] = way
        out.append([(i, *way) for i, way in best.items()])
    return out


def encode(v, prices: Prices, base: Base, beam: int = 6) -> tuple:
    """(bits, links): the cheapest reading of a verse that a search of this width finds. links: one per target word, None (unexplained), "K" (linker) or (source place, stem, how, edge, middle)."""
    src, tgt = v["src"], v["tgt"]
    g = v.get("groups") or groups(src)
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows)
    states = {(0, -1, False): (0.0, None)}
    for word, offer in zip(tgt, offers(v, prices)):
        new: dict = {}
        plain = base.price(word)

        def put(key, bits, back):
            old = new.get(key)
            if old is None or bits < old[0]:
                new[key] = (bits, back)
        for (used, p, linker), (bits, back) in states.items():
            none, link, to = prices.steps(src, g, p, used, linker, have)
            put((used, p, False), bits + none + plain, (back, None))
            if link is not None and word in prices.linkers:
                put((used, p, True), bits + link + prices.linkers[word], (back, "K"))
            for i, form, *how in offer:
                if used >> i & 1:
                    continue
                put((used | 1 << i, i, False), bits + to[i] + form, (back, (i, *how)))
        states = dict(sorted(new.items(), key=lambda kv: (kv[1][0], kv[0]))[:beam]) if len(new) > beam else new
    bits, back = min(states.values(), key=lambda s: s[0])
    links = []
    while back is not None:
        back, link = back
        links.append(link)
    return bits, links[::-1]


def count(v, links, base: Base, into: dict | None = None, prices: Prices | None = None) -> dict:
    """What these links use; a state is made from this alone. With `prices` also what each row saves against leaving its words
    unexplained, and for each kind of step the places where it was open, each as 1 / (the open weights there)."""
    c = into if into is not None else fresh()
    src, g = v["src"], v.get("groups") or groups(v["src"])
    used, p, linker = 0, -1, False
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows) if prices else 0
    for word, link in zip(v["tgt"], links):
        ctx = context(src, g, p, used, linker)
        if prices:
            none, _, to = prices.steps(src, g, p, used, linker, have)
            for e in prices.open:
                c["open"][ctx, e] += 1 / prices.all
        if link is None:
            c["events"][ctx, "U"] += 1
            linker = False
            continue
        if link == "K":
            c["events"][ctx, "K"] += 1
            c["linkers"][word] += 1
            linker = True
            continue
        i, stem, how = link[:3]
        e = next(e for e, mask in g[p].items() if mask >> i & 1)
        c["events"][ctx, e] += 1
        w = src[i]
        c["rows"][w[X], stem] += 1
        c["hows"][w[CAT], how] += 1
        for side, e, m in sides(link):
            c["edges"][f"{side}|{w[CELL]}", e] += 1
            c["mids"][f"{side}|{family(w[CELL])}", m] += 1
        if prices:
            form = prices.rows[w[X]][stem] + prices.how(w[CAT], how)
            for side, e, m in sides(link):
                form += prices.rest(side, w[CELL], said(side, e, m))[0]
            c["saved"][w[X], stem] += none + base.price(word) - to[i] - form
        used, p, linker = used | 1 << i, i, False
    return c


def price_of(v, links, prices: Prices, base: Base) -> dict:
    """The bits of one verse read with these links, by kind."""
    src, g = v["src"], v.get("groups") or groups(v["src"])
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows)
    used, p, linker = 0, -1, False
    plain = step = form = 0.0
    for word, link in zip(v["tgt"], links):
        none, k, to = prices.steps(src, g, p, used, linker, have)
        linker = link == "K"
        if link is None:
            plain, step = plain + base.price(word), step + none
        elif linker:
            step, form = step + k, form + prices.linkers[word]
        else:
            i, stem, how = link[:3]
            step += to[i]
            form += prices.rows[src[i][X]][stem] + prices.how(src[i][CAT], how)
            for side, e, m in sides(link):
                form += prices.rest(side, src[i][CELL], said(side, e, m))[0]
            used, p = used | 1 << i, i
    return {"unexplained words": plain, "which source word": step, "which form": form}


def fresh() -> dict:
    return {"events": Counter(), "rows": Counter(), "hows": Counter(), "edges": Counter(), "mids": Counter(), "linkers": Counter(), "saved": Counter(), "open": Counter()}


def add(a: dict, b: dict) -> dict:
    for k, x in b.items():
        if isinstance(x, float):
            a[k] += x
        else:
            a[k].update(x)
    return a


def state_of(c: dict) -> dict:
    """The state these counts give: whatever is not used is gone. A kind of step that is seldom open weighs more than its uses say:
    uses * (the sum of "open" for leaving a word unexplained, which is open everywhere) / (its own sum)."""
    s = empty()
    for name in ("rows", "events", "hows", "edges", "mids"):
        for (a, b), n in sorted(c[name].items()):
            if name == "events" and c["open"].get((a, b)):
                n = int(n * c["open"][a, "U"] / c["open"][a, b] + .5)
            s[name].setdefault(a, {})[b] = n
    s["linkers"] = dict(sorted(c["linkers"].items()))
    return s


KIT, TEXT = ("rows", "edges", "middles", "linkers", "tables"), ("unexplained words", "which source word", "which form")     # the parts of the number, in the order they are added up
WEIGHTS = (0, 10, 30, 100, 300, 1000)        # how many uses a table of the related language may count for; 0: not at all


def blended(own: dict, given: dict, weight: int) -> dict:
    """The language's own counts, and the related language's shares as if they had been seen `weight` times."""
    t, whole = dict(own), sum(given.values())
    for e, n in given.items():
        k = (2 * weight * n + whole) // (2 * whole)
        if k:
            t[e] = t.get(e, 0) + k
    return dict(sorted(t.items()))


def with_given(s: dict, given: dict, habits) -> dict:
    """The state, its tables made of own counts alone, with those named in `given` blended with the related language's."""
    s["given"] = dict(sorted(given.items()))
    for key, weight in s["given"].items():
        name, where = key.split("|", 1)
        s[name][where] = blended(s[name].get(where, {}), habits[name][where], weight)
    return s


def table_bits(t: dict, weight: int = 0) -> float:
    """What a table costs. One that starts from a related language's costs only as far as the own uses move it."""
    n = sum(t.values())
    return len(t) * (.5 * math.log2(max(1.0, n / weight)) if weight else .5 * math.log2(n + 1) + 3)


NAME = 5.0        # about what one more source word adds to the list of those with rows; used while reading, never in the number


def row_cost(x: str, stem: str, base: Base, uses: float, rows=None) -> float:
    return NAME + spell(stem, base, x, rows) + .5 * math.log2(uses + 1)


def kit_bits(s: dict, base: Base, lexemes: int) -> dict:
    """What writing the state down costs. `lexemes`: how many source words there are to name."""
    size = lambda t: .5 * math.log2(sum(t.values()) + 1)
    cells = math.log2(max(2, len(s["edges"])))
    k = len(s["rows"])
    which = sum(-n * math.log2(n / lexemes) for n in (k, lexemes - k) if n) + .5 * math.log2(lexemes)     # the list of source words with rows
    return {"rows": which + sum(2 + spell(stem, base, x, s["rows"]) + size(t) for x, t in s["rows"].items() for stem in t),
            "edges": sum((cells + 1 + (len(e) + 1) * LETTER + size(t) if e else size(t) for t in s["edges"].values() for e in t if len(t) > 1 or e), 0.0),
            "middles": sum(((len(m) + 1) * LETTER + size(t) for t in s["mids"].values() for m in t if m), 0.0),
            "linkers": sum((math.log2(len(base.count)) + size(s["linkers"]) for _ in s["linkers"]), 0.0),
            "tables": sum((table_bits(t, s["given"].get(f"{n}|{c}", 0)) for n in ("events", "hows") for c, t in sorted(s[n].items())), 0.0) + 3 * sum(map(len, base.habits.values()))}


def with_total(parts: dict) -> dict:
    return {**parts, "total": sum(parts.values())}


def occurrences(verses) -> Counter:
    return Counter(w[X] for v in verses for w in v["src"])


def length(verses, links, base: Base, lexemes: int) -> dict:
    """The number for a text read with given links: the state these links make, and the text's bits with it."""
    c = fresh()
    for v, k in zip(verses, links):
        count(v, k, base, c)
    s, parts = state_of(c), Counter()
    prices = Prices(s, seen=occurrences(verses))
    for v, k in zip(verses, links):
        parts.update(price_of(v, k, prices, base))
    return with_total({**kit_bits(s, base, lexemes), **parts})
