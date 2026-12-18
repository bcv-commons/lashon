# SPDX-License-Identifier: MIT
"""The kind of each noun, named by a word or mark that goes with it: by its word for "of" ("the kya nouns") or by the front of its describing words or of its verb ("ki_"). Nouns seen with such a mark start the kinds;
then all that is seen of a noun speaks: how it begins and ends, its "of", the fronts of its describing words, its verbs. Each kind of
sight is counted per kind of noun and number, and a noun goes where its sights fit best. Nothing is told from outside, and a noun
of which nothing fits better than chance keeps no kind."""
from __future__ import annotations

import collections
import math

from . import forms as F, sights as G

Counter = collections.Counter
NOUNS, ROUNDS, SMALL = 3, 4, .5         # a kind needs so many nouns
PRIOR = 2.0
NAME = 10                # bits a kind has to save


def _wide(place):
    """The same place whatever the describing word."""
    return (place[0], "", place[2]) if place[0].startswith("adj") else place


class Kinds:
    def __init__(self, sights, rounds: int = ROUNDS, nouns: int = NOUNS):
        self.own = G.own_form(sights)
        self.at = collections.defaultdict(Counter)              # {noun: {(place, word that shows it, form): times}}
        for h, p, w, x, *_ in sights:
            if p in F.PLACES and not h.startswith(G.PERSON):
                self.at[h][p, x if p.startswith("adj") else "", F.said(p, w)] += 1
        self.seen_ones, self.memo = sorted(h for h, t in self.at.items() if t), {}
        best = None
        for place in F.PLACES:              # the kinds may start from any place: kept is the start that foretells the marks best
            self.place = place
            self._start(place, nouns)
            self._settle(rounds)
            self._clean()
            if any(self.names.values()):
                now = self.loss(), F.PLACES.index(place), self.of, self.names
                best = min(best or now, now, key=lambda t: t[:2])
        if best:
            _, k, self.of, self.names = best
            self.place = F.PLACES[k]
        self._count()
        self._settle(rounds, everyone=True)         # now also the nouns of which nothing but their letters is known
        self._or_none()
        self._name()
        self.link = {}                      # {(kind, number): its word for "of"}
        for k, s in self.size:
            t = self.seen.get((("link", "", s), k))
            if t and max(t.values()) > 0:
                self.link[k, s] = F._lead(t)

    def _name(self):
        """Nouns have moved since the kinds got their names: each is called by what its nouns show most now, the largest first."""
        if self.place == "link":
            new = {}
            for (k, s), _ in sorted(self.size.items(), key=lambda t: (-t[1], t[0])):
                t = self.seen.get((("link", "", s), k)) or {}
                free = [w for w in sorted(t, key=lambda w: (-t[w], w)) if t[w] > 0 and (w, s) not in new.values()]
                new[k, s] = (free[0] if free else k), s
            if len(set(new.values())) == len(new):
                self.of = {h: new[k, h[-1]][0] for h, k in self.of.items()}
                self.names = {s: sorted(new.get((k, s), (k, s))[0] for k in names) for s, names in self.names.items()}
                self._count()

    def _start(self, place, nouns):
        """Each noun begins in the kind of the mark it shows most at this place; a kind needs so many nouns."""
        marks = collections.defaultdict(Counter)
        for h, t in self.at.items():
            for (p, _, w), n in t.items():
                if p == place:
                    marks[h][w if place == "link" else (w or "0") + "_"] += n
        lead = {h: F._lead(t) for h, t in marks.items()}
        enough = {k for k, n in Counter((w, h[-1]) for h, w in lead.items()).items() if n >= nouns}
        self.of = {h: w for h, w in lead.items() if (w, h[-1]) in enough}
        self.names = {s: sorted(w for w, t in enough if t == s) for s in {h[-1] for h in [*self.own, *self.at]}}

    def _settle(self, rounds, everyone=False):
        """Every noun to the kind its sights fit best, until nothing moves."""
        self._count()
        for _ in range(rounds):
            new = {}
            for h in sorted(set(self.own) | set(self.at)) if everyone else self.seen_ones:
                k, sure = self.guess(h, self.own.get(h), self.at.get(h, {}))
                if k is not None and sure >= .5:
                    new[h] = k
            if new == self.of:
                break
            self.of = new
            self._count()

    def _count(self):
        """The tables: what stands with the nouns of each kind, and with nouns at large, those without a kind too."""
        self.memo = {}
        self.size = Counter((k, h[-1]) for h, k in self.of.items())
        self.seen, self.all, self.wide, self.wide_all = (collections.defaultdict(Counter) for _ in range(4))     # wide: over all describing words
        for h, t in self.at.items():
            if t:                           # a noun known by its letters alone teaches nothing about letters
                self._put(h, self.of.get(h), 1)
        self.speaks = self._speaking()

    def _speaking(self) -> set:
        """The letters of a noun that tell its kind in this language: those that fit, over all nouns seen with a mark, each judged
        without itself. {("begins", which), ("ends", 0)}"""
        gain, whole = Counter(), {}
        for h, k in self.of.items():
            if self.at.get(h):
                for place, w in self._letters(self.own.get(h), h[-1]):
                    t, a = self.seen[place, k], self.all[place]
                    n, m = whole.setdefault(place, sum(a.values())), sum(t.values())
                    base = (a[w] - 1 + SMALL) / (n - 1 + SMALL * (len(a) + 1))
                    gain[place[:2]] += math.log2((t[w] - 1 + PRIOR * base) / (m - 1 + PRIOR) / base)
        return {p for p, g in gain.items() if g > 0}

    def _share(self, place, what, k=None) -> float:
        """How often this stands at this place (with nouns of this kind): first over all describing words, then for this one."""
        big = self.wide_all.get(_wide(place), {})
        p = (big.get(what, 0) + SMALL) / (sum(big.values()) + SMALL * (len(big) + 1))
        for t, always in ((self.wide.get((_wide(place), k), {}), k is not None), (self.all.get(place, {}), place[1] != "" and k is None), (self.seen.get((place, k), {}), place[1] != "" and k is not None)):
            if always and t:
                p = (t.get(what, 0) + PRIOR * p) / (sum(t.values()) + PRIOR)
        return p

    def _put(self, h, k, n):
        """What is seen of one noun into the tables, or out of them."""
        sights = [(place, w, 1) for place, w in self._letters(self.own.get(h), h[-1])] + [((p, x, h[-1]), w, c) for (p, x, w), c in self.at[h].items()]
        self.memo = {}
        for place, w, c in sights:
            self.all[place][w] += n * c
            self.wide_all[_wide(place)][w] += n * c
            if k is not None:
                self.seen[place, k][w] += n * c
                self.wide[_wide(place), k][w] += n * c

    def loss(self) -> float:
        """Bits for foretelling every mark: the noun itself is out of the tables, and its kind is guessed from what else is seen of it."""
        out = 0.0
        for h in sorted(self.at):
            s, mine = h[-1], self.of.get(h)
            names = self.names.get(s, ())
            self._put(h, mine, -1)
            if mine is not None:
                self.size[mine, s] -= 1
            fits = {w: {k: self._fit((w[0], w[1], s), w[2], k) for k in names} for w in self.at[h]}
            total = self.weigh(h, self.own.get(h), self.at[h])
            for w, n in self.at[h].items():
                base = self._share((w[0], w[1], s), w[2])
                rest = {k: total[k] - fits[w][k] for k in names}
                if rest and (n + len(self.at[h]) > 2 or self.speaks):
                    top = max(rest.values())
                    odds = {k: 2 ** max(-60.0, v - top) for k, v in rest.items()}
                    base *= sum(o * 2 ** fits[w][k] for k, o in odds.items()) / sum(odds.values())
                out -= n * math.log2(base)
            self._put(h, mine, 1)
            if mine is not None:
                self.size[mine, s] += 1
        return out + NAME * sum(map(len, self.names.values()))

    def _clean(self):
        """A kind goes when the marks are foretold as well without it, the one first that is missed least: its nouns go where they fit next best."""
        first = True
        best, order = self.loss(), {(k, s): 0.0 for s, n in self.names.items() for k in n}
        while True:
            kept, gone = (self.of, self.names), None
            for k, s in sorted(order, key=lambda t: (order[t], t)):         # those first that were missed least the last time
                self.names = {t: [w for w in n if (w, t) != (k, s)] for t, n in kept[1].items()}
                self.of = {h: v for h, v in kept[0].items() if not (v == k and h[-1] == s)}
                self._settle(ROUNDS)
                now = self.loss()
                order[k, s] = now - best
                if now < best and not first:
                    gone = now, k, s, self.of, self.names
                    break
                if now < (gone[0] if gone else best):
                    gone = now, k, s, self.of, self.names
            first = False
            if gone is None:
                self.of, self.names = kept
                break
            best, k, s, self.of, self.names = gone
            del order[k, s]
        self._count()
        self._or_none()

    def _or_none(self):
        """Taken away one at a time, kinds that tell nothing may still hold each other up: in each number they have to save twice their
        price against no kinds at all."""
        for s in sorted(self.names):
            if self.names[s]:
                kept, have = (self.of, self.names), self.loss()
                self.of, self.names = {h: k for h, k in self.of.items() if h[-1] != s}, {**self.names, s: []}
                self._count()
                if self.loss() > have + NAME * len(kept[1][s]):
                    self.of, self.names = kept
                    self._count()

    @staticmethod
    def _letters(form, number) -> list:
        """The beginning, letter after letter, and the last letter."""
        return [] if not form else [(("begins", i, form[:i], number), form[i:i + 1]) for i in range(3)] + [(("ends", 0, "", number), form[-1])]

    def _fit(self, place, what, k) -> float:
        """How much better than for nouns at large this sight fits the kind."""
        if place[0] in ("begins", "ends") and place[:2] not in self.speaks:
            return 0.0
        key = place, what, k
        if key not in self.memo:
            self.memo[key] = math.log2(self._share(place, what, k) / self._share(place, what))
        return self.memo[key]

    def weigh(self, h, form, at) -> dict:
        s = h[-1]
        total = sum(self.size[k, s] for k in self.names.get(s, ())) or 1
        out = {}
        for k in self.names.get(s, ()):
            out[k] = math.log2((self.size[k, s] + SMALL) / total) + sum(self._fit(place, w, k) for place, w in self._letters(form, s)) \
                + sum(n * self._fit((p, x, s), w, k) for (p, x, w), n in at.items())
        return out

    def guess(self, h, form=None, at=None, without=None) -> tuple:
        """(kind, how sure); `without`: one sight that is not to speak (it is the one to be foretold)."""
        at = self.at.get(h, {}) if at is None else at
        if without and without in at:
            at = {w: n - (w == without) for w, n in at.items() if n - (w == without)}
        t = self.weigh(h, form or self.own.get(h), at)
        if not t or not at and not self.speaks:
            return None, 0.0
        k = max(t, key=lambda k: (t[k], k))
        return k, 1 / sum(2 ** max(-60.0, v - t[k]) for v in t.values())
