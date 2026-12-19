# SPDX-License-Identifier: MIT
"""The second yardstick: does the kit choose the right form? At every place where a form hangs on a noun (the word for "of", the
changing front of a describing word, the first letter of what changes in front of a verb) each way of choosing says one form, and
the text tells whether it stands there. Beside the rules (grammar.py) stand ways that know of none: the commonest form, the one
this noun had most often before, the one that nouns with the same beginning had, and the one this describing word or verb had."""
from __future__ import annotations

import collections
import random

from . import sights as G

Counter = collections.Counter
PLACES = ("link", "adj front", "verb front", "adj end", "verb end")
WHOLE = ("verb beginning", "verb ending")      # all that changes before and after what a verb's forms share, beside its person, number, tense and voice
ALL = PLACES + WHOLE
WAYS = ("commonest", "noun before", "beginning", "this word", "rules", "with record")


def said(place: str, what: str) -> str:
    if place == "link" and "'" in what[1:-1]:               # two words run together: the first
        return what[:what.index("'") + 1]
    return what[:1] if place == "verb front" else what[-1:] if place == "verb end" else what


def _lead(t) -> str | None:
    return max(t, key=lambda m: (t[m], m)) if t else None


class Kit:
    """What is learned from some sights, without any rule: how often each form stood at each place, beside this noun, beside nouns
    that begin alike, and at this word."""

    def __init__(self, sights):
        self.own = G.own_form(sights)
        self.any, self.noun, self.start, self.shown = (collections.defaultdict(Counter) for _ in range(4))
        for h, place, what, x, *_ in sights:
            if place in ALL:
                m = said(place, what)
                self.any[place][m] += 1
                self.noun[place, h][m] += 1
                self.shown[place, x][m] += 1
                for k in (1, 2, 3) if h in self.own else ():
                    self.start[place, self.own[h][:k], h[-1]][m] += 1

    def choose(self, place, h, form=None, x="", near=None) -> dict:
        form, any_ = self.own.get(h, form), _lead(self.any[place])
        begin = next((_lead(t) for k in (3, 2, 1) if form for t in [self.start.get((place, form[:k], h[-1]), {})] if sum(t.values()) >= 3), any_)
        return {"commonest": any_, "noun before": _lead(self.noun.get((place, h), {})) or any_, "beginning": begin, "this word": _lead(self.shown.get((place, x), {})) or any_}


def judge(kit: Kit, sights) -> dict:
    """{place: {"places": n, way: right ones}}; "PLACE, new noun": only nouns never seen at that place before."""
    out, forms = {p + more: Counter() for p in ALL for more in ("", ", new noun")}, G.own_form(sights)
    for h, place, what, x, *near in sights:
        if place in ALL:
            for row in (place, place + ", new noun") if (place, h) not in kit.noun else (place,):
                out[row]["places"] += 1
                for way, m in kit.choose(place, h, forms.get(h), x, tuple(near[0]) if near else None).items():
                    out[row][way] += m == said(place, what)
    return {p: dict(t) for p, t in out.items()}


def within(by_chapter: dict, folds: int = 5, seed: int = 0, make=Kit) -> dict:
    """The yardstick inside the text read: each fifth of the chapters judged by what the others taught. For decisions; the
    chapters left out are for the report alone."""
    names, total = sorted(by_chapter), collections.defaultdict(Counter)
    random.Random(f"folds {seed}").shuffle(names)
    for k in range(folds):
        away = set(names[k::folds])
        kit = make([s for c in names if c not in away for s in by_chapter[c]])
        for p, t in judge(kit, [s for c in sorted(away) for s in by_chapter[c]]).items():
            total[p].update(t)
    return {p: dict(t) for p, t in total.items()}
