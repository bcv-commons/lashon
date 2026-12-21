# SPDX-License-Identifier: MIT
"""The measuring number: how many bits describe a text, given the source's trees and a kit.

A verse is {"id", "src", "tgt"}. A source word is a tuple (lexeme, cat, cell, clause, part, owners, owned): cat = its place in
the order tables (verb, subject ...), cell = what a form may mark (person and number of a verb; number and owner / owned of a
noun), owners = places of the nouns that belong to it, owned = place of the noun it belongs to, or -1. It may have an
eighth member, its named links: ((place, name), ...), name = the number of the relation (lashon/trees/numbers.py) and ">" towards
what hangs on this word or "<" towards what it hangs on. A named link is a kind of step of its own, like owner and owned.

The target is read from left to right. Each word is one of
  unexplained   its price is that of the bare word list (`Base`), the same in every state of the loop;
  linked        one unused source word is chosen (by clause, part and cat, never by its place in the source's order), and the
                form is spelt as a stem of the kit, alone, with edge + middle before it, middle + edge after it, or both;
  a linker      a word of the kit standing between a noun and the noun that belongs to it;
  company       a word of the kit that stands right after the kind of word linked last (a verb in the third person, an object ...), or after more company: the
                language's own word there, with no source word used up.
A linked form may carry, outside its own stem and ends, a piece that is another source word: a small word or pronoun near by
(`carried`), which is then used up as well. Where such a word is free and nothing of it is carried, that has its price too.
Choosing a source word costs only what is open at that place: words with a row in the kit, not yet used.
Total = kit + these prices. Every row, edge, linker, middle and table entry costs bits, so a useless rule makes it longer.
"""
from __future__ import annotations

import collections
import copy
import math

LETTER = math.log2(27)
REST = 6          # longest edge + middle, in letters
LEAST_STEM = 2
WAYS = ("whole", "front", "end", "both")
X, CAT, CELL, CLAUSE, PART, OWNERS, OWNED, NAMED, TOLD = range(9)        # the last two may be missing
HELD, ALONE = "of:", 5.0      # a form word ("will") said while its own verb, which the kit could say, is still open: so many bits, given back when the verb comes. So "is" goes to the verb "to be", and to the tense only beside another verb
Counter = collections.Counter


class Base:
    """The bare word list of the training text: seen words by their share, unseen ones by their letters."""

    def __init__(self, verses, near=None, habits=None, alike=None, listed=False):
        self.listed = listed         # while learning: a word form also pays for its own letters, shared out over its uses; else the list of forms is a gift, and a rich form is cheaper unexplained than explained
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
            return -math.log2((c - .5) / self.n) + (self.spelt(w) / c if self.listed else 0.0)
        return self.spelt(w) - math.log2(.5 * len(self.count) / self.n)

    def spelt(self, w: str) -> float:
        return -sum(math.log2((self.two[a + b] + .1) / (self.one[a] + .1 * self.letters)) for a, b in zip("^" + w, w + "$"))

    def plain(self):
        """The same list with the prices by which a text not read is judged, whatever the learning went by."""
        if not self.listed:
            return self
        out = copy.copy(self)
        out.listed = False
        return out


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
    how, edge, mid = link[2:5]
    return [] if how == "whole" else [(how, edge, mid)] if how != "both" else [("front", edge[0], mid[0]), ("end", edge[1], mid[1])]


def said(side: str, edge: str, mid: str) -> str:
    return (edge + mid if side == "front" else mid + edge).replace(CHAIN, "")


CHAIN = "+"         # after each piece of a middle in a language whose middles may be rows of pieces: "me+wa+". The pieces after the first have a table of their own, "side|family+", in which "" is the end of the row; where that table is missing a middle is one whole


def pieces_of(mid: str) -> tuple:
    """What a middle counts as: (its first piece, the next ones with "" for the end); without CHAIN: (itself, ())."""
    first, *more = mid.split(CHAIN)
    return first, more


def chained(m: str, first: dict, then: dict) -> tuple | None:
    """The cheapest way to say a middle in known pieces: (bits, "me+wa+"); None: there is none."""
    best: list = [(0.0, 0)] + [None] * len(m)          # up to each letter: (bits, where the last piece begins)
    for j in range(1, len(m) + 1):
        for i in range(j):
            b = (then if i else first).get(m[i:j])
            if b is not None and best[i] is not None and (best[j] is None or best[i][0] + b < best[j][0]):
                best[j] = (best[i][0] + b, i)
    if not m or best[-1] is None:
        return None
    out, j = [], len(m)
    while j:
        out.append(m[best[j][1]:j])
        j = best[j][1]
    return best[-1][0] + then[""], CHAIN.join(out[::-1]) + CHAIN


def empty() -> dict:
    """A state with nothing learned. rows {lexeme: {stem: uses}}, edges {side|cell: {edge: uses}}, linkers {form: uses}; company {kind of word linked last: {form: uses}}; joined {lexeme: {"front:letters" or "end:letters": uses, "": times it was free and not carried}}; told {side|family|what the source says of the word, as its tense: {first piece of the middle: uses}}; given {table|context: weight}: started from a related language's; the rest are tables."""
    return {"rows": {}, "edges": {}, "linkers": {}, "mids": {}, "events": {}, "hows": {}, "given": {}, "company": {}, "joined": {}, "told": {}}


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


LEAN = 10.0         # how many uses the common table of middles counts for beside those of one tense


def leaning(own: dict, common: dict) -> dict:
    """{middle: (share, uses, the common share)}: the uses under one tense (or whatever is told), leaning on the common table of the family; it lists no middles of its own."""
    n, each = sum(common.values()) + 1.0, 1.0 / (len({"", *common}) + 1)
    base = {m: (common.get(m, 0) + each) / n for m in sorted({"", *common})}
    whole = sum(k for m, k in own.items() if m in base)
    return {m: ((own.get(m, 0) + LEAN * q) / (whole + LEAN), own.get(m, 0), q) for m, q in base.items()}


def told_cost(own: dict, common: dict) -> float:
    """What knowing the uses under one tense costs: coded one use after the other, each by those before it, they need that much more than with the final shares."""
    out, k = 1.0, 0
    for share, n, q in leaning(own, common).values():
        for i in range(n):
            out += math.log2(LEAN + k) - math.log2(LEAN * q + i) + math.log2(share)
            k += 1
    return out


def told(w) -> str:
    return w[TOLD] if len(w) > TOLD and not w[TOLD].startswith(HELD) else ""


def holding(src) -> tuple:
    """({place of a form word (persons.py): the place of its verb}, {place of a verb: its form words}), where the source notes it: "of:3" in the place of TOLD."""
    to = {i: int(w[TOLD][len(HELD):]) for i, w in enumerate(src) if len(w) > TOLD and w[TOLD].startswith(HELD)}
    of: dict = {}
    for i, verb in to.items():
        of[verb] = of.get(verb, 0) | 1 << i
    return to, of


def family(cell: str) -> str:
    """Which forms share their middles: those of verbs, of nouns, of each other class. A frequent noun ending says nothing about verbs."""
    return cell.split(":")[0] if ":" in cell else "v" if cell else "-"


FURTHER, OPENER = "=", "<"          # tables of `company` that go by one source word: the words that follow its own word, and those that open its phrase ("" in it: its own word at once)
INSIDE = 3                          # a phrase has been opened: its own word, or one more opener, comes next
LEAVE, STAY = 6.0, -math.log2(1 - 2 ** -6.0)       # bits of an open word in there (it ends the phrase), and of going on


def place(w) -> str:
    """The kind of a linked word, for the company it keeps: a finite verb by its person and number, the rest by their place in the clause."""
    return w[CELL] if w[CAT] == "V" else w[CAT]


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
        self.company = {k: shares(t, weight=.5) for k, t in (state.get("company") or {}).items()}
        self.further = {k[1:] for k in self.company if k.startswith(FURTHER)}
        self.opener = {k[1:]: t for k, t in self.company.items() if k.startswith(OPENER)}
        self.joined = {x: shares({"": 0, **t}) for x, t in (state.get("joined") or {}).items()}
        self.widely = {x for x, t in self.joined.items() if any("*" in piece.partition(":")[0] for piece in t)}
        if kit:
            base, lexemes, rows_too = kit
            for x, t in (state.get("joined") or {}).items():
                for piece, n in t.items():
                    if piece:
                        self.joined[x][piece] += joined_cost(piece, 0) / max(n, 1)
            for x, t in state["rows"].items() if rows_too else ():
                for s, n in t.items():
                    self.rows[x][s] += (NAME + spell(s, base, x, state["rows"])) / max(n, 1)
            for k, t in (state.get("company") or {}).items() if rows_too else ():
                for w, n in t.items():
                    if not w:
                        continue
                    self.company[k][w] += (NAME + math.log2(len(base.count))) / max(n, 1)
            for side, t in state["mids"].items():
                for m, n in t.items():
                    if m:
                        self.mids[side][0][m] += (len(m) + 1) * LETTER / max(n, 1)
            for k, t in state["edges"].items():
                for e, n in t.items():
                    if e:
                        self.edges[k][e] += (len(e) + 4) * LETTER / max(n, 1)
        self.told, self.telling = {}, set()         # the middles as each tense uses them
        for key, t in (state.get("told") or {}).items():
            side = key.rpartition("|")[0]
            common = state["mids"].get(side)
            if common:
                self.telling.add(side)
                self.told[key] = {m: -math.log2(share) + ((len(m) + 1) * LETTER / max(common.get(m, 0), 1) if kit and m else 0.0) for m, (share, _, _) in leaning(t, common).items()}
        whole = Counter()
        for t in state["events"].values():
            whole.update(t)
        n = sum(whole.values())
        self.floor = {e: (c + .5) / (n + 20) for e, c in whole.items()}
        self.least = .5 / (n + 20)
        self.events = {ctx: (t, sum(t.values())) for ctx, t in state["events"].items()}
        self.hows = {c: shares({**dict.fromkeys(WAYS, 0), **t}) for c, t in state["hows"].items()}
        self.memo: dict = {}

    def wide(self, x: str) -> bool:
        """Whether any word near by may carry this small word, not only the one it belongs to."""
        return x in self.widely

    def weight(self, ctx: str, e: str) -> float:
        got = self.memo.get((ctx, e))
        if got is None:
            t, n = self.events.get(ctx, ({}, 0))
            got = self.memo[ctx, e] = (1 - self.soft) * (t.get(e, 0) + 2 * self.floor.get(e, self.least)) / (n + 2) + self.soft / 4
        return got

    def steps(self, src, g, p: int, used: int, linker: bool, have: int) -> tuple:
        """What may come next here and its price: (bits of an unexplained word, bits of a linker or None, {source place: bits}, bits of a word that keeps company or None, bits of a further word of the last one's phrase or None).
        Only source words with a row in the kit count; within one kind of step they share by how often each is translated at all."""
        ctx = context(src, g, p, used, linker)
        free = have & ~used
        self.open = ["U"]
        u = all_ = self.weight(ctx, "U")
        k = self.weight(ctx, "K") if self.linkers and p >= 0 and linker != 1 and (g[p].get("owner", 0) | g[p].get("owned", 0)) & ~used else 0.0
        all_ += k
        if k:
            self.open.append("K")
        with_ = self.weight(ctx, "C") if p >= 0 and linker == 0 and place(src[p]) in self.company else 0.0
        all_ += with_
        if with_:
            self.open.append("C")
        more = self.weight(ctx, "W") if self.further and p >= 0 and linker == 0 and src[p][X] in self.further else 0.0
        all_ += more
        if more:
            self.open.append("W")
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
        to = {i: math.log2(all_ / (w * r)) for w, here in open_ for i, r in here}
        if any(len(w) > TOLD and w[TOLD].startswith(HELD) for w in src):
            verb, words = holding(src)
            for i in to:
                if i in verb and free >> verb[i] & 1:
                    to[i] += ALONE
                elif i in words:
                    to[i] -= ALONE * (words[i] & used).bit_count()
        return -math.log2(u / all_), -math.log2(k / all_) if k else None, to, -math.log2(with_ / all_) if with_ else None, -math.log2(more / all_) if more else None

    def how(self, cat: str, how: str) -> float:
        bits = self.hows[cat][how] if cat in self.hows else math.log2(len(WAYS))
        return min(bits, 2.0) if self.soft else bits

    def rest(self, side: str, cell: str, rest: str, told: str = "") -> tuple:
        """The cheapest way to say `rest` as edge and middle: (bits, edge, middle). `told`: what the source says of the word beside its cell, as its tense."""
        key = (side, cell, rest, told)
        if key not in self.memo:
            edges, (mids, new) = self.edges.get(f"{side}|{cell}", {"": 0.0}), self.mids.get(f"{side}|{family(cell)}", ({}, 1.0))
            then = self.mids.get(f"{side}|{family(cell)}{CHAIN}", (None, 0.0))[0]
            mids = self.told.get(f"{side}|{family(cell)}|{told}", mids) if told else mids
            best = None
            for e, bits in edges.items():
                if rest.startswith(e) if side == "front" else rest.endswith(e):
                    m = rest[len(e):] if side == "front" else rest[:len(rest) - len(e)]
                    way = mids[m] if m in mids else 6 * (1 - self.soft) if self.soft and then is None else new + (len(m) + 1) * LETTER      # beside known pieces an unknown whole is never cheap
                    if then is not None and m:
                        way, chain = way + then[""], chained(m, mids, then)
                        way, m = chain if chain and chain[0] <= way else (way, m + CHAIN)
                    total = bits + way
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
        named = dict(src[p][NAMED]) if p >= 0 and len(src[p]) > NAMED else {}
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
            if rel not in ("owner", "owned"):
                rel = named.get(i) or f"{rel}:{w[CAT]}"
            g[rel] |= 1 << i
        out.append(dict(g))
    return out


def context(src, g, p: int, used: int, linker: bool) -> str:
    if p < 0:
        return "start"
    free = ~used
    mode = "owner" if g[p].get("owner", 0) & free else "owned" if g[p].get("owned", 0) & free else ""
    return f"{src[p][CAT]}|{mode}|{'linker' if linker == 1 else ''}"


PARTNER = ("3<", "6<", "6>")      # the links that join a small word to one other: article and noun, preposition and its word


def carried(src) -> list:
    """For each place (near, opening, clause, wide): the places of small words and pronouns that its word may carry as a piece: those a
    named link joins to it, those of its own clause part, and for a verb the pronouns of its clause. `opening`: the joining words
    that stand before the parts of its clause, which any word may carry while no other word of the clause is said yet
    (`clause`: the places, as bits, that end this). A small word that a named link joins to one word (an article, a preposition)
    is near that word only; the others that could carry it are `wide`, and count where its piece is written "front*:" or "end*:"."""
    small = [w[CAT] in ("c", "P") or w[CELL].startswith("pron:") for w in src]
    content = {w[PART] for w in src if w[CAT] != "c"}
    joins = [w[CAT] == "c" and w[PART] not in content for w in src]
    partners = [{k for k, name in w[NAMED] if name in PARTNER} if len(w) > NAMED else () for w in src]
    out = []
    for i, w in enumerate(src):
        named = dict(w[NAMED]) if len(w) > NAMED else {}
        around = ([j for j, u in enumerate(src) if j != i and small[j] and (j in named or u[PART] == w[PART] or w[CAT] in ("V", "W") and u[CLAUSE] == w[CLAUSE] and u[CAT] != "c")])
        opening = [j for j, u in enumerate(src) if j != i and joins[j] and u[CLAUSE] == w[CLAUSE] and j not in around]
        near = [j for j in around if not partners[j] or i in partners[j]]
        out.append((near, opening, sum(1 << j for j, u in enumerate(src) if j != i and not joins[j] and u[CLAUSE] == w[CLAUSE]), [j for j in around if j not in near]))
    return out


def may_carry(one, used: int, wide=lambda j: False) -> list:
    """The places a word may carry where these are used. `one`: its entry in `carried`; `wide`: whether any word near by may carry the small word at a place."""
    near, opening, clause, more = one
    return near + [j for j in more if wide(j)] + (opening if opening and not used & clause else [])


def piece_of(piece: str) -> tuple:
    """(side, letters) of a piece "front:letters", "front*:letters", "end:..." or "end*:..."."""
    side, _, letters = piece.partition(":")
    return side.rstrip("*"), letters


def offers(v, prices: Prices) -> list:
    """For each target word: [(source place, bits of the form, stem, how, edge, middle)], the cheapest spelling per source word;
    with a seventh member, ((place, "side:letters"), ...), where the form carries pieces of other source words."""
    plain = plain_offers(v, prices, v["tgt"])
    if not prices.joined:
        return plain
    src, near, out = v["src"], v.get("carried") or carried(v["src"]), []
    for word, own in zip(v["tgt"], plain):
        more: dict = {}
        inner = [(word, (), 0.0)]
        for _ in range(2):              # at most two pieces, the outer one first
            new = []
            for rest, got, bits in inner:
                for j, w in enumerate(src):
                    for piece, b in prices.joined.get(w[X], {}).items():
                        side, letters = piece_of(piece)
                        if piece and j not in [k for k, _ in got] and len(rest) - len(letters) >= LEAST_STEM and (rest.startswith(letters) if side == "front" else rest.endswith(letters)):
                            new.append((rest[len(letters):] if side == "front" else rest[:-len(letters)], (*got, (j, piece)), bits + b))
            for rest, got, bits in new:
                key = (rest, tuple(sorted(got)))
                if key not in more or bits < more[key][0]:
                    more[key] = (bits, got)
            inner = new
        row = list(own)
        for (rest, _), (bits, got) in more.items():
            for i, form, *how in plain_offers(v, prices, [rest])[0]:
                if all(j in near[i][0] or j in near[i][1] or j in near[i][3] and prices.wide(src[j][X]) for j, _ in got):
                    row.append((i, form + bits, *how, got))
        out.append(row)
    return out


def left_alone(prices, src, near, used: int, i: int, got=()) -> list:
    """The small words word i could carry and does not: [(lexeme, bits)]."""
    if not prices.joined:
        return []
    taken = {j for j, _ in got}
    return [(src[j][X], prices.joined[src[j][X]][""]) for j in may_carry(near[i], used, lambda j: prices.wide(src[j][X])) if src[j][X] in prices.joined and j not in taken and not used >> j & 1]


def plain_offers(v, prices: Prices, words) -> list:
    src = v["src"]
    here = [(i, s, bits) for i, w in enumerate(src) for s, bits in prices.rows.get(w[X], {}).items()]
    out = []
    for word in words:
        best: dict = {}
        for i, s, bits in here:
            if s not in word:
                continue
            extra, cat, cell, tense = len(word) - len(s), src[i][CAT], src[i][CELL], told(src[i])
            ways = []
            if not extra:
                ways.append((bits + prices.how(cat, "whole"), s, "whole", "", ""))
            elif len(s) >= LEAST_STEM:
                if extra <= REST and word.endswith(s):
                    b, e, m = prices.rest("front", cell, word[:extra], tense)
                    ways.append((bits + prices.how(cat, "front") + b, s, "front", e, m))
                if extra <= REST and word.startswith(s):
                    b, e, m = prices.rest("end", cell, word[len(s):], tense)
                    ways.append((bits + prices.how(cat, "end") + b, s, "end", e, m))
                k = word.find(s, 1)
                while 0 < k < extra and k <= REST:       # inside the word, wherever it stands
                    if extra - k > REST:
                        k = word.find(s, k + 1)
                        continue
                    (b, e, m), (b2, e2, m2) = prices.rest("front", cell, word[:k], tense), prices.rest("end", cell, word[k + len(s):], tense)
                    ways.append((bits + prices.how(cat, "both") + b + b2, s, "both", (e, e2), (m, m2)))
                    k = word.find(s, k + 1)
            for way in ways:
                if i not in best or way < best[i]:
                    best[i] = way
        out.append([(i, *way) for i, way in best.items()])
    return out


def encode(v, prices: Prices, base: Base, beam: int = 6) -> tuple:
    """(bits, links): the cheapest reading of a verse that a search of this width finds. links: one per target word, None (unexplained), "K" (linker), "C" (company), "W" (a further word of the phrase of the word linked last), a number (opens the phrase of that source place) or (source place, stem, how, edge, middle)."""
    src, tgt = v["src"], v["tgt"]
    g = v.get("groups") or groups(src)
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows)
    near = (v.get("carried") or carried(src)) if prices.joined else None
    states = {(0, -1, False): (0.0, None)}
    opening = bool(prices.opener)
    after_open = 2 if prices.company else 0         # an open word ends the company; told apart only where the kit has any
    for word, offer in zip(tgt, offers(v, prices)):
        new: dict = {}
        plain = base.price(word)

        def put(key, bits, back):
            old = new.get(key)
            if old is None or bits < old[0]:
                new[key] = (bits, back)
        for (used, p, linker), (bits, back) in states.items():
            inside = linker == INSIDE
            none, link, to, with_, more = prices.steps(src, g, p, used, linker, have) if not inside else (LEAVE, None, {p: STAY}, None, None)
            put((used, p, after_open), bits + none + plain, (back, None))
            if link is not None and word in prices.linkers:
                put((used, p, True), bits + link + prices.linkers[word], (back, "K"))
            if with_ is not None and word in prices.company[place(src[p])]:
                put((used, p, False), bits + with_ + prices.company[place(src[p])][word], (back, "C"))
            if more is not None and word in prices.company[FURTHER + src[p][X]]:
                put((used, p, False), bits + more + prices.company[FURTHER + src[p][X]][word], (back, "W"))
            for i in to if opening else ():
                if word in prices.opener.get(src[i][X], ()):
                    put((used | 1 << i, i, INSIDE), bits + to[i] + prices.opener[src[i][X]][word], (back, i))
            for i, form, *how in offer:
                if i != p if inside else used >> i & 1:
                    continue
                if opening and src[i][X] in prices.opener:
                    form += prices.opener[src[i][X]][""]
                now = used | 1 << i
                if near:
                    got = how[4] if len(how) > 4 else ()
                    if any(now >> j & 1 for j, _ in got) or not all(j in may_carry(near[i], now, lambda j: prices.wide(src[j][X])) for j, _ in got):
                        continue
                    form += sum(b for _, b in left_alone(prices, src, near, now, i, got))
                    for j, _ in got:
                        now |= 1 << j
                put((now, i, False), bits + to[i] + form, (back, (i, *how)))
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
    used, p, linker, owed = 0, -1, False, 0.0
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows) if prices else 0
    near = (v.get("carried") or carried(src)) if prices and prices.joined else None
    for word, link in zip(v["tgt"], links):
        ctx = context(src, g, p, used, linker)
        inside = linker == INSIDE
        if inside:
            none, to, owed = LEAVE, {p: STAY}, owed
        elif prices:
            none, _, to, with_, more = prices.steps(src, g, p, used, linker, have)
            owed = 0.0
            for e in prices.open:
                c["open"][ctx, e] += 1 / prices.all
        if link is None:
            if not inside:
                c["events"][ctx, "U"] += 1
            linker = 2 if prices and prices.company else 0
            continue
        if link == "K":
            c["events"][ctx, "K"] += 1
            c["linkers"][word] += 1
            linker = True
            continue
        if link == "C":
            k = place(src[p])
            c["events"][ctx, "C"] += 1
            c["company"][k, word] += 1
            if prices:
                c["saved"]["@" + k, word] += none + base.price(word) - with_ - prices.company[k][word]
            linker = False
            continue
        if link == "W":
            k = FURTHER + src[p][X]
            c["events"][ctx, "W"] += 1
            c["company"][k, word] += 1
            if prices:
                c["saved"]["@" + k, word] += none + base.price(word) - more - prices.company[k][word]
            linker = False
            continue
        i = link if isinstance(link, int) else link[0]
        if not inside:
            c["events"][ctx, next(e for e, mask in g[p].items() if mask >> i & 1)] += 1
        w = src[i]
        if isinstance(link, int):
            k = OPENER + w[X]
            c["company"][k, word] += 1
            if prices:
                c["saved"]["@" + k, word] += none + base.price(word) - (STAY if inside else 0.0) - prices.company[k][word]
                owed = owed if inside else to[i]
            used, p, linker = used | 1 << i, i, INSIDE
            continue
        stem, how = link[1:3]
        if prices and w[X] in prices.opener:
            c["company"][OPENER + w[X], ""] += 1
            c["saved"]["@" + OPENER + w[X], ""] -= prices.opener[w[X]][""]
        c["rows"][w[X], stem] += 1
        c["hows"][w[CAT], how] += 1
        for side, e, m in sides(link):
            c["edges"][f"{side}|{w[CELL]}", e] += 1
            first, more = pieces_of(m)
            c["mids"][f"{side}|{family(w[CELL])}", first] += 1
            if prices and told(w) and f"{side}|{family(w[CELL])}" in prices.telling:
                c["told"][f"{side}|{family(w[CELL])}|{told(w)}", first] += 1
            for piece in more:
                c["mids"][f"{side}|{family(w[CELL])}{CHAIN}", piece] += 1
        if prices:
            form = prices.rows[w[X]][stem] + prices.how(w[CAT], how)
            for side, e, m in sides(link):
                form += prices.rest(side, w[CELL], said(side, e, m), told(w))[0]
            got = link[5] if len(link) > 5 else ()
            form += sum(prices.joined[src[j][X]][piece] for j, piece in got)
            c["saved"][w[X], stem] += none + base.price(word) - to[i] - form - owed
            if near:
                now = used | 1 << i
                for x, b in left_alone(prices, src, near, now, i, got):
                    c["joined"][x, ""] += 1
                    c["saved"]["+" + x, ""] -= b
                if got:         # against the cheapest way without these pieces
                    other = min([none + base.price(word)] + [to[i] + f[1] for f in plain_offers(v, prices, [word])[0] if f[0] == i])
                    for j, piece in got:
                        c["joined"][src[j][X], piece] += 1
                        c["saved"]["+" + src[j][X], piece] += (other - to[i] - form) / len(got)
                        used |= 1 << j
        used, p, linker = used | 1 << i, i, False
    return c


def phrase_words(links) -> dict:
    """{place in the text: source place} of the words that are said for a source word beside its own one."""
    out, last = {}, None
    for j, link in enumerate(links):
        if isinstance(link, tuple):
            last = link[0]
        elif isinstance(link, int):
            out[j] = link
        elif link == "W":
            out[j] = last
    return out


def price_of(v, links, prices: Prices, base: Base) -> dict:
    """The bits of one verse read with these links, by kind."""
    src, g = v["src"], v.get("groups") or groups(v["src"])
    have = sum(1 << i for i, w in enumerate(src) if w[X] in prices.rows)
    used, p, linker = 0, -1, False
    plain = step = form = 0.0
    for word, link in zip(v["tgt"], links):
        none, k, to, with_, more = prices.steps(src, g, p, used, linker, have) if linker != INSIDE else (LEAVE, None, {p: STAY}, None, None)
        linker = 1 if link == "K" else 2 if link is None and prices.company else 0
        if link is None:
            plain, step = plain + base.price(word), step + none
        elif linker == 1:
            step, form = step + k, form + prices.linkers[word]
        elif link == "C":
            step, form = step + with_, form + prices.company[place(src[p])][word]
        elif link == "W":
            step, form = step + more, form + prices.company[FURTHER + src[p][X]][word]
        elif isinstance(link, int):
            step, form = step + to[link], form + prices.opener[src[link][X]][word]
            used, p, linker = used | 1 << link, link, INSIDE
        else:
            i, stem, how = link[:3]
            step += to[i]
            if src[i][X] in prices.opener:
                form += prices.opener[src[i][X]][""]
            form += prices.rows[src[i][X]][stem] + prices.how(src[i][CAT], how)
            for side, e, m in sides(link):
                form += prices.rest(side, src[i][CELL], said(side, e, m), told(src[i]))[0]
            used, p = used | 1 << i, i
            if prices.joined:
                got = link[5] if len(link) > 5 else ()
                form += sum(prices.joined[src[j][X]][piece] for j, piece in got) + sum(b for _, b in left_alone(prices, src, v.get("carried") or carried(src), used, i, got))
                for j, _ in got:
                    used |= 1 << j
    return {"unexplained words": plain, "which source word": step, "which form": form}


def fresh() -> dict:
    return {"events": Counter(), "rows": Counter(), "hows": Counter(), "edges": Counter(), "mids": Counter(), "linkers": Counter(), "company": Counter(), "joined": Counter(), "told": Counter(), "saved": Counter(), "open": Counter()}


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
    for name in ("rows", "events", "hows", "edges", "mids", "company", "joined", "told"):
        for (a, b), n in sorted(c[name].items()):
            if name == "events" and c["open"].get((a, b)):
                n = int(n * c["open"][a, "U"] / c["open"][a, b] + .5)
            s[name].setdefault(a, {})[b] = n
    s["linkers"] = dict(sorted(c["linkers"].items()))
    return s


KIT, TEXT = ("rows", "edges", "middles", "linkers", "tables", "company", "joined"), ("unexplained words", "which source word", "which form")     # the parts of the number, in the order they are added up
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
            "middles": sum(((len(m) + 1) * LETTER + size(t) for t in s["mids"].values() for m in t if m), 0.0)
                       + sum((told_cost(t, s["mids"][key.rpartition("|")[0]]) for key, t in sorted((s.get("told") or {}).items()) if key.rpartition("|")[0] in s["mids"]), 0.0),
            "linkers": sum((math.log2(len(base.count)) + size(s["linkers"]) for _ in s["linkers"]), 0.0),
            "tables": sum((table_bits(t, s["given"].get(f"{n}|{c}", 0)) for n in ("events", "hows") for c, t in sorted(s[n].items())), 0.0) + 3 * sum(map(len, base.habits.values())),
            "company": sum((company_cost(base, sum(t.values())) for t in (s.get("company") or {}).values() for w in t if w), 0.0),
            "joined": sum((joined_cost(piece, n) for t in (s.get("joined") or {}).values() for piece, n in t.items() if piece), 0.0)}


def joined_cost(piece: str, uses: int) -> float:
    """One piece that is another source word: which one, the side, who may carry it, its letters, its uses."""
    return NAME + 2 + (len(piece.partition(":")[2]) + 1) * LETTER + .5 * math.log2(uses + 1)


def company_cost(base: Base, uses: int) -> float:
    """One company word: which kind of word it goes with, the word, its uses."""
    return NAME + math.log2(len(base.count)) + .5 * math.log2(uses + 1)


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
