# SPDX-License-Identifier: MIT
"""The kind of each noun, named by the word for "of" that goes with it ("the kya nouns"). Nouns seen with an "of" start the kinds;
then all that is seen of a noun speaks: how it begins and ends, its "of", the fronts of its describing words, its verbs. Each kind of
sight is counted per kind of noun and number, and a noun goes where its sights fit best. Nothing is told from outside, and a noun
of which nothing fits better than chance keeps no kind."""
from __future__ import annotations

import collections
import math

from . import forms as F, sights as G

Counter = collections.Counter
NOUNS, ROUNDS, SMALL = 3, 4, .5         # a kind needs so many nouns
CAP = 1000          # a noun seen often speaks as often as it is seen
PRIOR = 2.0
NAME = 10                # bits a kind has to save


def _wide(place):
    """The same place whatever the describing word."""
    return (place[0], "", place[2]) if place[0] == "adj front" else place


class Kinds:
    def __init__(self, sights, rounds: int = ROUNDS, nouns: int = NOUNS):
        self.own = G.own_form(sights)
        self.at = collections.defaultdict(Counter)              # {noun: {(place, word that shows it, form): times}}
        for h, p, w, x in sights:
            if p in F.PLACES:
                self.at[h][p, x if p == "adj front" else "", F.said(p, w)] += 1
        links = {h: Counter({w: n for (p, _, w), n in t.items() if p == "link"}) for h, t in self.at.items()}
        lead = {h: F._lead(t) for h, t in links.items() if t}
        enough = {k for k, n in Counter((w, h[-1]) for h, w in lead.items()).items() if n >= nouns}
        self.of = {h: w for h, w in lead.items() if (w, h[-1]) in enough}
        self.names = {s: sorted(w for w, t in enough if t == s) for s in {h[-1] for h in [*self.own, *self.at]}}
        self._settle(rounds)
        self._clean()

    def _settle(self, rounds):
        """Every noun to the kind its sights fit best, until nothing moves."""
        self._count()
        for _ in range(rounds):
            new = {}
            for h in sorted(set(self.own) | set(self.at)):
                k, sure = self.guess(h, self.own.get(h), self.at.get(h, {}))
                if k is not None and sure >= .5:
                    new[h] = k
            if new == self.of:
                break
            self.of = new
            self._count()

    def _count(self):
        self.size, self.seen, self.all = Counter(), collections.defaultdict(Counter), collections.defaultdict(Counter)
        for h, k in self.of.items():
            self.size[k, h[-1]] += 1
            for what in self._letters(self.own.get(h), h[-1]) if self.at.get(h) else ():       # a noun known by its letters alone teaches nothing about letters
                self.seen[what[0], k][what[1]] += 1
            for (p, x, w), n in self.at.get(h, {}).items():
                self.seen[(p, x, h[-1]), k][w] += min(n, CAP)     # one noun seen often says little more about its kind
        self.wide, self.wide_all = collections.defaultdict(Counter), collections.defaultdict(Counter)      # the same over all describing words
        for (place, k), t in self.seen.items():
            self.all[place].update(t)
            self.wide[_wide(place), k].update(t)
            self.wide_all[_wide(place)].update(t)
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
        """What is seen of one noun into the tables of its kind, or out of them."""
        for place, w in self._letters(self.own.get(h), h[-1]):
            for t in (self.seen[place, k], self.all[place], self.wide[place, k], self.wide_all[place]):
                t[w] += n
        for (p, x, w), c in self.at[h].items():
            place = p, x, h[-1]
            for t in (self.seen[place, k], self.all[place], self.wide[_wide(place), k], self.wide_all[_wide(place)]):
                t[w] += n * min(c, CAP)

    def loss(self) -> float:
        """Bits for foretelling every mark: the noun itself is out of the tables, and its kind is guessed from what else is seen of it."""
        out = 0.0
        for h in sorted(self.at):
            s, mine = h[-1], self.of.get(h)
            names = self.names.get(s, ())
            if mine is not None:
                self._put(h, mine, -1)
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
                out -= min(n, CAP) * math.log2(base)
            if mine is not None:
                self._put(h, mine, 1)
                self.size[mine, s] += 1
        return out + NAME * sum(map(len, self.names.values()))

    def _clean(self):
        """A kind goes when the marks are foretold as well without it, the one first that is missed least: its nouns go where they fit next best."""
        best = self.loss()
        while True:
            kept, tried = (self.of, {t: list(n) for t, n in self.names.items()}), []
            for s in sorted(kept[1]):
                for k in kept[1][s]:
                    self.names = {t: [w for w in n if (w, t) != (k, s)] for t, n in kept[1].items()}
                    self.of = {h: v for h, v in kept[0].items() if not (v == k and h[-1] == s)}
                    self._settle(ROUNDS)
                    tried.append((self.loss(), s, k, self.of, self.names))
            least = min(tried, key=lambda t: t[:3], default=None)
            if least is None or least[0] >= best:
                self.of, self.names = kept
                self._count()
                return
            best, _, _, self.of, self.names = least

    @staticmethod
    def _letters(form, number) -> list:
        """The beginning, letter after letter, and the last letter."""
        return [] if not form else [(("begins", i, form[:i], number), form[i:i + 1]) for i in range(3)] + [(("ends", 0, "", number), form[-1])]

    def _fit(self, place, what, k) -> float:
        """How much better than for nouns at large this sight fits the kind."""
        if place[0] in ("begins", "ends") and place[:2] not in self.speaks:
            return 0.0
        return math.log2(self._share(place, what, k) / self._share(place, what))

    def weigh(self, h, form, at) -> dict:
        s = h[-1]
        total = sum(self.size[k, s] for k in self.names.get(s, ())) or 1
        out = {}
        for k in self.names.get(s, ()):
            out[k] = math.log2((self.size[k, s] + SMALL) / total) + sum(self._fit(place, w, k) for place, w in self._letters(form, s)) \
                + sum(min(n, CAP) * self._fit((p, x, s), w, k) for (p, x, w), n in at.items())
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
