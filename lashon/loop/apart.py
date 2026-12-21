# SPDX-License-Identifier: MIT
"""Marks set apart (the rule for tone, 2026-12-21): a mark written over or under a letter that comes and goes on the same letters
(at least LEAST word forms are written both with and without it) is a candidate. For the cut its words are read without it, and the
text pays for putting it back (price), so that it is kept apart only where that makes the language's own text shorter: where the
mark runs through the language's forms (tone marked on many verbs), not where it tells a few words apart (then it stays a letter).
A mark the writer left out costs nothing extra: absence is not read as a value."""
from __future__ import annotations

import collections
import math
import unicodedata

LEAST = 5


def nfd(w: str) -> str:
    return unicodedata.normalize("NFD", w)


def candidates(words, least: int = LEAST) -> list:
    """The marks (single characters) that come and go on the same letters in at least `least` word forms, commonest first."""
    seen = {nfd(w) for w in words}
    both, uses = collections.defaultdict(set), collections.Counter()
    for w in seen:
        for m in {c for c in w if unicodedata.combining(c)}:
            uses[m] += 1
            if w.replace(m, "") in seen:
                both[m].add(w.replace(m, ""))
    return sorted((m for m, f in both.items() if len(f) >= least), key=lambda m: (-len(both[m]), m))


def plain(w: str, marks) -> str:
    """The word without these marks (other marks kept, composed again)."""
    return unicodedata.normalize("NFC", "".join(c for c in nfd(w) if c not in marks))


def price(words, marks) -> float:
    """Bits to put the marks back on the words, in order, knowing the words without them. Adaptive, so the price is fair on any text:
    a word seen before pays for which of its spellings so far (or a new one); a new word pays for being marked or not, as words have
    been so far, and a marked one for where its marks stand."""
    seen, bits, marked, total = collections.defaultdict(collections.Counter), 0.0, 0, 0
    for w in words:
        p = plain(w, marks)
        has = any(c in marks for c in nfd(w))
        places = sum(1 for c in nfd(p) if not unicodedata.combining(c)) * len(marks) + 1
        s = seen[p]
        n, k = sum(s.values()), len(s)
        if not n:
            bits -= math.log2(((marked if has else total - marked) + .5) / (total + 1))
            bits += math.log2(places) if has else 0
        elif s[w]:
            bits -= math.log2((s[w] + .5) / (n + .5 * (k + 1)))
        else:
            bits -= math.log2(.5 / (n + .5 * (k + 1)))
            bits += math.log2(places) if has else 0
        s[w] += 1
        marked, total = marked + has, total + 1
    return bits
