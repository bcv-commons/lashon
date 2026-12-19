# SPDX-License-Identifier: MIT
"""Rules found in a text, written as the lines of rules.py: which form goes with which noun, told by how the noun begins or ends,
by its number, and by the word that shows the form.

One decision is one place (the word for "of", the front of a describing word, the front of a verb). Rules are taken in one at a
time, the one that saves most bits first, and only while it saves more than it costs to write down; single nouns that go their
own way come last, as facts. A later rule is judged by what the ones already taken leave open."""
from __future__ import annotations

import collections
import heapq
import math

from . import forms as F, sights as G, kinds as N, rules as R

Counter = collections.Counter
KIND = {"link": ("add", "link"), "adj front": ("form", "adj.front"), "verb front": ("form", "verb.front"), "adj end": ("form", "adj.end"), "verb end": ("form", "verb.end"),
        "verb beginning": ("form", "verb.beginning"), "verb ending": ("form", "verb.ending")}
LETTERS = (1, 2, 3)
LETTER = math.log2(27)
HIT, MISS = ("hit",), ("miss",)
MARGIN = 10.0        # bits a rule has to save beyond its price: thousands are tried, and a lucky one is to stay out
LOUD = (1000.0, 8.0, 2.0, .5, .1, .02)       # a rule may speak as loud as so many sightings of the word itself


TO = {"link": "", "adj front": "head.", "verb front": "subject.", "adj end": "head.", "verb end": "subject.", "verb beginning": "subject.", "verb ending": "subject."}
COPIES = {"adj front": [("head.form", 0, k) for k in (1, 2, 3)] + [("head.link", 0, k) for k in (1, 2, -1)] + [("previous.form", 0, k) for k in (1, 2, 3)],
          "verb front": [("subject.form", 0, 1), ("subject.link", 0, 1), ("previous.form", 0, 1)],
          "adj end": [("head.form", -k, None) for k in (1, 2)] + [("previous.form", -k, None) for k in (1, 2)], "verb end": [("previous.form", -1, None)]}


def features(place, h, form, x, stem="", kind=None, link=None, near=None) -> dict:
    """What a rule may ask about: {path: value}. At a describing word or a verb the noun stands behind a relation. `stem`: what does not
    change in the word that shows the form; `kind`: the noun's kind; `link`: the word for "of" that goes with it; `near`: the words before and after."""
    to = TO[place]
    out = {to + "number": h[-1], to + "lexeme": h.split("|")[0]}
    if place.startswith("verb"):
        out["person"] = h[len(G.PERSON)] if h.startswith(G.PERSON) else "3"
    if kind:
        out[to + "kind"] = kind
    if near and len(near) > 2:
        out |= near[2]                  # what the source says of the verb itself: tense, voice
    for side, v in zip(("previous", "next"), near or ()):
        if v:
            out[side + ".form"] = v
            out |= {f"{side}.begins{k}": v[:k] for k in LETTERS if len(v) > k} | {f"{side}.ends{k}": v[-k:] for k in LETTERS if len(v) > k}
    if form:
        out |= {f"{to}begins{k}": form[:k] for k in LETTERS if len(form) > k} | {f"{to}ends{k}": form[-k:] for k in LETTERS if len(form) > k}
    if form:
        out[to + "form"] = form
    if place != "link":
        out["lexeme"] = x
        if stem:
            out["stem.form"], out["stem.begins1"], out["stem.ends1"] = stem, stem[0], stem[-1]
        out |= {to + k: v for k, v in (("form", form), ("link", link)) if v}
    return out


def _tests(f: dict, place: str) -> list:
    """The conditions tried: one thing about the noun, with or without its number, and at other places also the word that shows the
    form, or how its stem begins."""
    number = next(p for p in f if p.endswith("number"))
    if place in F.WHOLE:
        have = lambda *paths: tuple((p, f[p]) for p in paths if p in f)
        who = [have("person"), have("person", number), have(number), have(next((p for p in f if p.endswith("kind")), "")), ()]
        what = [have("tense"), have("voice"), have("tense", "voice"), have("object"), have("tense", "object"), ()]
        word = [have("lexeme"), have("stem.ends1" if place == "verb ending" else "stem.begins1"), ()]
        return list({(*a, *b, *c): 0 for a in who for b in what for c in word if a or b or c})
    noun = [(p, v) for p, v in f.items() if ("begins" in p or "ends" in p) and not p.startswith(("stem", "previous", "next")) or p.endswith("kind") or p == "person" or p.endswith("lexeme") and (place == "link" or p != "lexeme")]
    one = [(q,) for q in noun] + [(q, (number, f[number])) for q in noun if not q[0].endswith("lexeme")] + [((number, f[number]),)]
    near = [(p, f[p]) for p in ("previous.form", "next.form") if p in f]
    by = [q for q in noun if q[0].endswith("kind")] + [(number, f[number])]
    one += [(q,) for q in near] + [(q, b) for q in near for b in by] + [((p, v),) for p, v in f.items() if p.startswith(("previous.", "next.")) and p[-1].isdigit()]
    if place == "link":
        return one
    word = [(p, f[p]) for p in ("lexeme", "stem.ends1" if place.endswith("end") else "stem.begins1") if p in f]
    return one + [(w,) for w in word] + [(*t, w) for t in one for w in word]


def _cost(tests, kinds: int, names: dict) -> float:
    """Which conditions and what is written (one of `kinds`), and their values: letters by the letter, anything else by its number in the list of what stands there."""
    return math.log2(kinds) + sum(len(v) * LETTER if "begins" in p or "ends" in p else names[p] for p, v in tests)


def _bits(t: Counter, whole: dict) -> float:
    """Telling these forms one after the other, beginning from how often each stands at this place. HIT: what a copy got right; where
    copies are, each place says first whether the copy is right."""
    lg = math.lgamma
    if HIT in t or MISS in t:
        hit, rest = t[HIT], Counter({m: k for m, k in t.items() if m not in (HIT, MISS) and k})
        miss = sum(rest.values())
        return (math.log(math.pi) + lg(hit + miss + 1) - lg(hit + .5) - lg(miss + .5)) / math.log(2) + _bits(rest, whole)
    return (lg(sum(t.values()) + 1) - sum(lg(k + whole[m]) - lg(whole[m]) for m, k in t.items() if k)) / math.log(2)


def copied(out, f: dict):
    """What a copy writes for these features; None: nothing to copy."""
    v = f.get(out[0])
    return None if v is None else v[out[1]:out[2]]


def learn(rows, place: str, least: int = 3) -> list:
    """[(tests, out, Counter of forms)] for one place, from [(features, form)], in the order they were taken: the later wins. The first
    has no test. `out` is None (the forms themselves, the commonest first) or a copy (path, from, to)."""
    if not rows:
        return []
    count, n = Counter(m for _, m in rows), len(rows)
    whole, forms = {m: k / n for m, k in count.items()}, [m for _, m in rows]
    places = collections.defaultdict(list)
    for i, (f, _) in enumerate(rows):
        tests = [tuple(sorted(t)) for t in _tests(f, place)]
        for t in tests:
            places[t, None].append(i)
        for c in COPIES.get(place, ()):
            if copied(c, f) is not None:
                for t in [()] + [t for t in tests if len(t) == 1 or all(p.startswith(("stem", "lexeme")) or p.endswith("number") for p, _ in t)]:
                    places[t, c].append(i)
    # a copy has to be right at least as often as the commonest form of its places, or it writes worse than a plain rule would
    # and what a rule writes has to stand at least `least` times at its places
    good = lambda t, p: max(Counter(rows[i][1] for i in p).values()) >= least if t[1] is None else sum(copied(t[1], rows[i][0]) == rows[i][1] for i in p) >= max(least, *Counter(rows[i][1] for i in p).values())
    places = {t: p for t, p in places.items() if len(p) >= least and good(t, p)}
    kinds = len({(tuple(p for p, _ in t), c) for t, c in places}) or 1
    values = collections.defaultdict(set)
    for f, _ in rows:
        for p, v in f.items():
            values[p].add(v)
    names = {p: math.log2(len(v) + 1) for p, v in values.items()}
    sees = lambda i, c: HIT if c and copied(c, rows[i][0]) == forms[i] else forms[i]

    def count_of(at, c):
        t = Counter(sees(i, c) for i in at)
        if c:
            t[MISS] = 0
        return t

    taken, rule_of = [((), None)], [0] * n
    here = [set(range(n))]
    held = [count]
    told = [_bits(count, whole)]

    def gain(key) -> float:
        at, out = places[key], 0.0
        lost = collections.defaultdict(list)
        for i in at:
            lost[rule_of[i]].append(i)
        for k, idx in lost.items():
            left = held[k].copy()
            left.subtract(Counter(sees(i, taken[k][1]) for i in idx))
            out += told[k] - _bits(left, whole)
        return out - _bits(count_of(at, key[1]), whole) - _cost(key[0], kinds, names) - .5 * math.log2(len(at) + 1) - MARGIN

    order = {t: k for k, t in enumerate(sorted(places, key=lambda t: (len(t[0]), str(t))))}         # of two that save the same, the plainer
    heap = [(-gain(t), k, t) for t, k in order.items()]
    heapq.heapify(heap)
    while heap:             # what a rule saves mostly falls as others are taken, so the best is looked at again before it is taken
        _, k, t = heapq.heappop(heap)
        now = gain(t)
        if now <= 0:
            continue
        if heap and -now > heap[0][0] + 1e-9:
            heapq.heappush(heap, (-now, k, t))
            continue
        mine = set(places[t])
        for r in {rule_of[i] for i in mine}:
            here[r] -= mine
            held[r] = count_of(here[r], taken[r][1])
            told[r] = _bits(held[r], whole)
        for i in mine:
            rule_of[i] = len(taken)
        taken.append(t)
        here.append(mine)
        held.append(count_of(mine, t[1]))
        told.append(_bits(held[-1], whole))
    return [(t, c, Counter(forms[i] for i in here[k]), sum(sees(i, c) == HIT for i in here[k])) for k, (t, c) in enumerate(taken) if here[k] or not k]


def decide(rules, f: dict):
    """(number of the rule, the form) for these features: the last rule that matches."""
    for k in range(len(rules) - 1, -1, -1):
        t, c, forms, _ = rules[k]
        if all(f.get(p) == v for p, v in t):
            got = copied(c, f) if c else max(forms or rules[k][2], key=lambda m: (forms[m], m), default=None)
            if got is not None:
                return k, got
    return None, None


class Found:
    """The kinds of the nouns, and the rules of all places. A rule may ask for the noun's kind, or copy letters from its "of"."""

    def __init__(self, sights, kernels=None):
        self.own, self.kernels, self.kinds = G.own_form(sights), kernels or {}, N.Kinds(sights)
        # a place is learned from as if this one sight of the noun had not been seen: so it is when a text is read
        self.rules = {p: learn([(self.features(p, h, None, x, (p, x if p.startswith("adj") else "", F.said(p, w)), _near(more)), F.said(p, w)) for h, q, w, x, *more in sights if q == p], p) for p in F.ALL}
        self.record = collections.defaultdict(Counter)          # {(place, noun at "of", elsewhere the word that shows the form): forms}
        for h, p, w, x, *_ in sights:
            if p in F.ALL:
                self.record[p, h if p == "link" else x][F.said(p, w)] += 1
        self.loud = {p: self._loud(sights, p) for p in F.ALL}

    def _loud(self, sights, place) -> float:
        """Whom to believe more here, the rule or the word's own record: what was right more often in the text read, where each sight is
        foretold from the others."""
        right = Counter({w: 0 for w in LOUD})
        for h, p, w, x, *more in sights:
            if p == place:
                m = F.said(p, w)
                others = self.record[p, h if p == "link" else x].copy()
                others[m] -= 1
                says = self._says(p, self.features(p, h, None, x, (p, x if p.startswith("adj") else "", m), _near(more)))
                for loud in LOUD:
                    right[loud] += F._lead(_both(says, others, loud)) == m
        return max(LOUD, key=lambda w: (right[w], w))

    def _says(self, place, f) -> dict:
        """{form: share} as the rule that matches has it."""
        k, got = decide(self.rules[place], f)
        if k is None:
            return {}
        _, c, forms, hits = self.rules[place][k]
        n = max(1, sum(forms.values()))
        return {got: max(hits, 1) / n} if c else {m: q / n for m, q in forms.items()}

    def features(self, place, h, form, x, without=None, near=None) -> dict:
        form = self.own.get(h, form)
        kind = None if h.startswith(G.PERSON) else self.kinds.guess(h, form, without=without)[0]
        return features(place, h, form, x, self.kernels.get(x, ""), kind, self.kinds.link.get((kind, h[-1])), near)

    def choose(self, place, h, form, x, near=None):
        return decide(self.rules[place], self.features(place, h, form, x, near=near))[1]

    def together(self, place, h, form, x, near=None):
        """The rule and the word's own record."""
        return F._lead(_both(self._says(place, self.features(place, h, form, x, near=near)), self.record.get((place, h if place == "link" else x), {}), self.loud[place]))


def _near(more):
    return tuple(more[0]) if more else None


def _both(says, record, loud) -> Counter:
    out = Counter({m: n for m, n in record.items() if n > 0})
    for m, q in says.items():
        out[m] += loud * q
    return out


def lines(learned: dict, share: float = .05) -> list:
    """The rules as rules.py has them, in the order they were taken: the later wins there too."""
    out = []
    for place, taken in learned.items():
        kind, where = KIND[place]
        for k, (t, c, forms, hits) in enumerate(taken):
            n = max(1, sum(forms.values()))
            tests = tuple(sorted(_as_test(p, v) for p, v in t))
            o = ("copy", *c, round(hits / n, 2)) if c else ("forms", tuple((m or "-", round(q / n, 2)) for m, q in sorted(forms.items(), key=lambda r: (-r[1], r[0]))[:3] if q >= share * n) or (("-", None),))
            out.append({"id": f"{place.split()[0]}{k}", "kind": kind, "place": where, "tests": tests, "out": o})
    return out


def _as_test(path: str, v: str) -> tuple:
    for end in ("begins", "ends"):
        if end in path:
            return path[:path.index(end)] + end, "=*" if end == "begins" else "=^", (v,)
    return path, "=", (v,)


class Kit(F.Kit):
    """The yardstick's kit with the rules beside its other ways."""

    def __init__(self, sights, kernels=None):
        super().__init__(sights)
        self.grammar = Found(sights, kernels)

    def choose(self, place, h, form=None, x="", near=None) -> dict:
        return {**super().choose(place, h, form, x), "rules": self.grammar.choose(place, h, form, x, near), "with record": self.grammar.together(place, h, form, x, near)}
