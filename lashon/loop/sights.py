# SPDX-License-Identifier: MIT
"""What stands beside the nouns of a text: the places whose form may hang on the noun.

A noun in one number is a "holder" (xyz:12|s). Beside it stand the word between it and the noun that belongs to it (link), the
words that describe it (adj), and its verb (verb). Of a describing word or a verb only what changes among its forms is taken,
before and after the letters they share: those letters speak of that word, not of the noun."""
from __future__ import annotations

import collections

from . import model as M

Counter = collections.Counter
PERSON = "person:"          # a holder that is no noun: the person and number of a verb without a noun as its subject


def described(src, i) -> int:
    """The noun a describing word goes with: the nearest one of its part and number; -1: none."""
    number = src[i][M.CELL].split(":")[1]
    near = [(abs(i - j), j) for j, w in enumerate(src) if w[M.PART] == src[i][M.PART] and w[M.CELL].startswith(f"n:{number}:")]
    return min(near)[1] if near else -1


def holder(w) -> str:
    return f"{w[M.X]}|{w[M.CELL].split(':')[1]}"


def kernels(forms) -> dict:
    """{source word: the letters most of its forms share}, for those whose forms differ before or after them. forms: {source word: Counter of forms}"""
    out = {}
    for x, t in sorted(forms.items()):
        score, beside = Counter(), collections.defaultdict(set)
        for form, n in t.items():
            for piece in {p for p, _ in M.pieces(form)}:
                score[piece] += n * len(piece)
                beside[piece].add(form)
        good = [p for p in score if len(beside[p]) > 1 and len(p) >= 3]
        if good:
            out[x] = max(good, key=lambda p: (score[p], len(p), p))
    return out


def kernels_of(pairs) -> dict:
    forms = collections.defaultdict(Counter)
    for v, links in pairs:
        for n, k in enumerate(links):
            if isinstance(k, tuple) and v["src"][k[0]][M.CAT] in "JV":
                forms[v["src"][k[0]][M.X]][v["tgt"][n]] += 1
    return kernels(forms)


def in_verse(v, links, known) -> list:
    """[(holder, place, what stands there, the source word that shows it, (the word before, the word after))]; a noun itself
    stands at "own". At "of" the words around the noun, its owner and the word between them."""
    src, tgt, out = v["src"], v["tgt"], []
    at = {k[0]: n for n, k in enumerate(links) if isinstance(k, tuple)}
    subject = collections.defaultdict(list)
    for i, w in enumerate(src):
        if w[M.CAT] == "S" and w[M.CELL].startswith("n:"):
            subject[w[M.CLAUSE]].append(i)

    near = lambda a, b: (tgt[a - 1] if a > 0 else "", tgt[b + 1] if b + 1 < len(tgt) else "")

    told = v.get("forms")

    def changing(h, what, x, n, i=None):
        kernel, word = known.get(x), tgt[n]
        if kernel and kernel in word:
            k = word.find(kernel)
            out.extend([(h, f"{what} front", word[:k], x, near(n, n)), (h, f"{what} end", word[k + len(kernel):], x, near(n, n))])
            if what == "verb" and told is not None:
                beside = (*near(n, n), told.get(i) or {})
                out.extend([(h, "verb beginning", word[:k], x, beside), (h, "verb ending", word[k + len(kernel):], x, beside)])

    for i, n in at.items():
        w = src[i]
        if w[M.CELL].startswith("n:"):
            out.append((holder(w), "own", tgt[n], w[M.X], near(n, n)))
            for j in w[M.OWNERS]:
                if j in at and abs(at[j] - n) == 2 and not isinstance(links[min(n, at[j]) + 1], tuple):
                    out.append((holder(w), "link", tgt[min(n, at[j]) + 1], src[j][M.X], near(min(n, at[j]), max(n, at[j]))))
        elif w[M.CELL].startswith(("adj:s", "adj:p")):
            j = described(src, i)
            if j >= 0:
                changing(holder(src[j]), "adj", w[M.X], n)
        elif w[M.CAT] == "V" and w[M.CELL][:1] in "123" and w[M.CELL][1:2] in ("s", "p"):
            j = subject[w[M.CLAUSE]][0] if w[M.CELL][:1] == "3" and len(subject[w[M.CLAUSE]]) == 1 else -1
            if j >= 0 and src[j][M.CELL].split(":")[1] == w[M.CELL][1:2]:
                changing(holder(src[j]), "verb", w[M.X], n, i)
            else:               # no noun to stand for the subject: its person and number do
                changing(f"{PERSON}{w[M.CELL]}|{w[M.CELL][1]}", "verb", w[M.X], n, i)
    return out


def own_form(sights) -> dict:
    """{holder: its commonest form}"""
    t = collections.defaultdict(Counter)
    for h, place, what, *_ in sights:
        if place == "own":
            t[h][what] += 1
    return {h: max(c, key=lambda w: (c[w], w)) for h, c in t.items()}
