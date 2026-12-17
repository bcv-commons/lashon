# SPDX-License-Identifier: MIT
"""Names that sound alike in two languages, whatever their scripts."""
from __future__ import annotations

import collections
import difflib
import functools
import unicodedata

from . import model as M, split

NEAR = 63        # so many words of the list are ranked by their likeness to a name
# the letters of any script by the names Unicode gives them; those whose first letter would mislead
SOUNDS = {"THETA": "t", "PHI": "f", "CHI": "k", "PSI": "ps", "XI": "ks", "ETA": "e", "ALEF": "", "AYIN": "", "SHIN": "s", "TSADI": "s", "HET": "h", "QOF": "k",
          "IE": "e", "ER": "r", "EL": "l", "EM": "m", "EN": "n", "ES": "s", "EF": "f"}
ALIKE = str.maketrans({"y": "i", "j": "i", "w": "u", "v": "b", "c": "k", "q": "k", "z": "s", "h": None})


@functools.lru_cache(None)
def sound(word: str) -> str:
    """A word in rough Latin letters, double ones once: for comparing names across scripts."""
    out = ""
    for c in unicodedata.normalize("NFD", word.lower()):
        name = unicodedata.name(c, "")
        if " LETTER " in name:
            letter = name.split(" LETTER ")[1].split()
            letter = letter[-1] if letter[0] in ("FINAL", "SMALL") else letter[0]
            for s in (c if name.startswith("LATIN") and c.isascii() else SOUNDS.get(letter, letter[0].lower())).translate(ALIKE):
                if not out.endswith(s):
                    out += s
    return out


def names(verses, lemmas, alike: float = .62) -> dict:
    """{source name: {word: verses}}: the word that sounds most like the name among those standing in at least a third of its verses."""
    lemmas = lemmas or {}
    where, words = collections.defaultdict(list), [set(v["tgt"]) for v in verses]
    for n, v in enumerate(verses):
        for x in {w[M.X] for w in v["src"]} & lemmas.keys():
            where[x].append(n)
    out = {}
    for x, places in sorted(where.items()):
        met, own, best = collections.Counter(w for n in places for w in words[n]), sound(lemmas[x]), []
        for w, n in met.items():
            if 3 * n >= len(places) and len(w) >= 3 and len(sound(w)) >= 2:
                close = difflib.SequenceMatcher(None, own, sound(w), autojunk=False).ratio()
                if close >= alike:
                    best.append((close * (n / len(places)) ** .5, w, n))
        if best:
            _, w, n = max(best)
            out[x] = {w: n}
    return out


def near(words, present, lemmas) -> dict:
    """{source name: {word: bits}} for the words of the list that sound most like it: naming the first costs least. The order is
    made from the bare word list and the source names alone, which whoever reads the kit has too."""
    pairs = lambda s: {a + b for a, b in zip("^" + s, s + "$")}
    of_pair, size = collections.defaultdict(list), {}
    for w in sorted(words) if lemmas else ():
        own = pairs(sound(w))
        size[w] = len(own)
        for p in own:
            of_pair[p].append(w)
    out = {}
    for x in sorted(present & lemmas.keys()) if lemmas else ():
        own, both = sound(lemmas[x]), collections.Counter()
        for p in pairs(own):
            both.update(of_pair.get(p, ()))
        some = sorted(both, key=lambda w: (-2 * both[w] / (size[w] + len(own) + 1), w))[:NEAR]
        ranked = sorted(some, key=lambda w: (-difflib.SequenceMatcher(None, own, sound(w), autojunk=False).ratio(), w))
        out[x] = {w: 2.0 + 2 * (k.bit_length() - 1) for k, w in enumerate(ranked, 1)}
    return out


def with_stems(verses) -> list:
    """The verses with the stems of split.py beside the forms, for comparing with another language's stems."""
    of, _ = split.stems({w for v in verses for w in v["tgt"]})
    return [{**v, "tgt": list(dict.fromkeys(p for w in v["tgt"] for p in (w, of[w][1])))} for v in verses]


def known(verses, lemmas, sister) -> dict:
    """`near` for names by their dictionary form, and for other source words by their stem in a related language. Both are known to whoever reads the kit."""
    present = {w[M.X] for v in verses for w in v["src"]}
    out = near({w for v in with_stems(verses) for w in v["tgt"]}, present, sister) if sister else {}
    return {**out, **near({w for v in verses for w in v["tgt"]}, present, lemmas)}
