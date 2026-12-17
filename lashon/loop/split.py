# SPDX-License-Identifier: MIT
"""Words split into what stands before the stem, the stem, and what stands after it, so that an aligner sees one stem where it saw many forms.

Nothing but the word list is needed: marks are what many stems share, stems are what many forms share. Marks that a related
language has, or that a loop has found, may be given as a guess; those this word list does not bear out lose their weight."""
from __future__ import annotations

import collections
import math

from . import model as M

LEAST = 3       # letters of a stem that has marks
ROUNDS = 15
GUESS = 60      # all guessed marks of one side together weigh as much as so many forms


def marks_of(state) -> dict:
    """{"front": {letters: uses}, "end": ...}: what stands beside the stems in a kit."""
    out = {"front": collections.Counter(), "end": collections.Counter()}
    for name in ("edges", "mids"):
        for key, t in state[name].items():
            for r, n in t.items():
                if r:
                    out[key.split("|")[0]][r] += n
    return out


def discover(words, side: str, least: int = 5) -> dict:
    """{letters: stems}: beginnings (or ends) that stand with at least `least` stems of four letters or more, each of which is also found without them."""
    beside = collections.defaultdict(set)
    for w in words:
        for k in range(0, min(M.REST, len(w) - 4) + 1):
            stem, rest = (w[k:], w[:k]) if side == "front" else (w[:len(w) - k], w[len(w) - k:])
            beside[stem].add(rest)
    seen = collections.Counter(r for t in beside.values() if len(t) > 1 for r in t if r)
    return {r: n for r, n in seen.items() if n >= least}


def stems(words, guess=None) -> tuple:
    """({form: (front, stem, end)}, {"front": {mark: forms}, "end": ...}). Each form takes the split with the smallest price: a mark
    and "no mark" by how many forms have it, a stem by how many forms share it and its letters, which they pay together."""
    words, guess = sorted(words), guess or {}
    prior, ways = {}, {}
    for side in ("front", "end"):
        t = {r: n for r, n in guess.get(side, {}).items() if len(r) <= M.REST}
        prior[side] = {r: GUESS * n / sum(t.values()) for r, n in t.items()}
    known = {side: set(discover(words, side)) | set(prior[side]) for side in prior}
    for w in words:
        cut = lambda side, has: [""] + [r for r in (w[:k] if side == "front" else w[-k:] for k in range(1, min(M.REST, len(w) - LEAST) + 1)) if r in has]
        ways[w] = [(f, w[len(f):len(w) - len(e)], e) for f in cut("front", known["front"]) for e in cut("end", known["end"]) if len(w) - len(f) - len(e) >= LEAST or not f + e]
    held = collections.Counter(s for t in ways.values() for s in {s for _, s, _ in t})      # at first every form that may have a stem, or a mark, counts for it
    uses = {side: collections.Counter(r for t in ways.values() for r in {k[at] for k in t}) for side, at in (("front", 0), ("end", 2))}
    now = None
    for _ in range(ROUNDS):
        price = {}
        for side, t in uses.items():
            total = sum(t.values()) + sum(prior[side].values()) + 1
            price[side] = {r: -math.log2((t[r] + prior[side].get(r, 0) + .01) / total) + (len(r) + 1) * M.LETTER / (t[r] + prior[side].get(r, 0) + 1) for r in {"", *known[side]}}
        stem = {s: -math.log2((held[s] or .5) / len(words)) + M.LETTER * (len(s) + 1) / (held[s] or 1) for t in ways.values() for _, s, _ in t}
        new = {w: min(t, key=lambda k: (price["front"][k[0]] + price["end"][k[2]] + stem[k[1]], -len(k[1]), k)) for w, t in ways.items()}
        if new == now:
            break
        now = new
        held = collections.Counter(s for _, s, _ in now.values())
        uses = {side: collections.Counter(k[at] for k in now.values()) for side, at in (("front", 0), ("end", 2))}
    return now, {side: {r: n for r, n in t.most_common() if r} for side, t in uses.items()}


def split(verses, guess=None) -> tuple:
    """(the verses with stems in place of forms, the split of each form, the marks)."""
    of, marks = stems({w for v in verses for w in v["tgt"]}, guess)
    return [{**v, "tgt": [of[w][1] for w in v["tgt"]]} for v in verses], of, marks
