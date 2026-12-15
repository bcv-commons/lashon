# SPDX-License-Identifier: MIT
"""The sweep at verse level (version below): the simplest complete form of the text-only method.

A CANDIDATE is a source condition (a feature of the source text that holds in some verses) with a target FORM (a word of
the translation, or the beginning or end of one). The claim: where the condition holds, the form is in the verse more
often than elsewhere. Nothing about the language is assumed: the forms come from the text's own words.

The procedure, the same for every language and fixed by SETTINGS:
1. Forms: every word, and every beginning and end of a word up to AFFIX letters, that stands in at least MIN verses
   and in at most TOP of all verses.
2. Find, on one half of the text: a candidate is found when the condition holds in at least MIN verses of the half, the
   form is in at least HITS of them and in at least SHARE of them, at least LIFT times as often as the form's rate in the
   half, and its probability under that rate (binomial tail) passes the false-discovery cut Q over every pair tried.
3. Confirm, on the other half: the same tail, with the form's rate in that half.
4. Both ways (found on A and confirmed on B; found on B and confirmed on A), and ONE test per candidate
   (`lashon.bars.two_way`): found one way, its confirm probability times 2; found both ways, the larger of the two.
5. The family is every candidate found in either direction; the false-discovery cut Q over it gives the confirmed ones.
6. Null runs: the same procedure with the conditions' verses shuffled inside each stratum of the deal (so a condition
   keeps its size and its spread over the kinds of books but loses its tie to the verses).

Limits of this version, by design: a verse is the unit, so it cannot say WHICH word of the verse carries the form, and
forms that belong together (one prefix in three spellings) are separate candidates.
"""
from __future__ import annotations

import random

import numpy as np
from scipy import stats

from lashon import bars

VERSION = "lashon-sweep-verse/1"
SETTINGS = {"MIN": 20, "HITS": 8, "SHARE": 0.2, "LIFT": 1.5, "AFFIX": 3, "TOP": 0.5, "Q": 0.05}


def forms_of(words, affix: int):
    out = set()
    for w in words:
        out.add(("word", w))
        for k in range(1, min(affix, len(w) - 1) + 1):
            out.add(("prefix", w[:k]))
            out.add(("suffix", w[-k:]))
    return out


def _fdr_mask(p: np.ndarray, q: float) -> np.ndarray:
    """Benjamini-Hochberg over an array of probabilities."""
    flat = p.ravel()
    order = np.argsort(flat, kind="stable")
    ranked = flat[order]
    passing = np.nonzero(ranked <= q * (np.arange(1, flat.size + 1) / flat.size))[0]
    mask = np.zeros(flat.size, dtype=bool)
    if passing.size:
        mask[order[: passing[-1] + 1]] = True
    return mask.reshape(p.shape)


def sweep(verses: dict, conditions: dict, parts: dict, settings: dict = SETTINGS) -> dict:
    """verses: {verse: set of words}; conditions: {name: set of verses}; parts: {verse: "A" | "B"} (other verses are
    not read). Returns the candidates found and confirmed, with their figures."""
    s = settings
    keys = sorted(v for v in verses if parts.get(v) in ("A", "B"))
    half = np.array([parts[v] == "A" for v in keys])
    per_verse = [forms_of(verses[v], s["AFFIX"]) for v in keys]
    support: dict = {}
    for fs in per_verse:
        for f in fs:
            support[f] = support.get(f, 0) + 1
    forms = sorted(f for f, n in support.items() if s["MIN"] <= n <= s["TOP"] * len(keys))
    column = {f: i for i, f in enumerate(forms)}
    M = np.zeros((len(keys), len(forms)), dtype=np.float32)
    for i, fs in enumerate(per_verse):
        idx = [column[f] for f in fs if f in column]
        M[i, idx] = 1
    names = sorted(conditions)
    row = {v: i for i, v in enumerate(keys)}
    C = np.zeros((len(keys), len(names)), dtype=np.float32)
    for j, name in enumerate(names):
        idx = [row[v] for v in conditions[name] if v in row]
        C[idx, j] = 1

    def one_half(mask):
        Mh, Ch = M[mask], C[mask]
        n = Ch.sum(0)                                   # verses with the condition
        k = Ch.T @ Mh                                   # ... that hold the form
        rate = Mh.mean(0)                               # the form's rate in the half
        p = stats.binom.sf(k - 1, n[:, None], rate[None, :])
        return n, k, rate, p

    figures = {"A": one_half(half), "B": one_half(~half)}
    found = {}
    for find, confirm in (("A", "B"), ("B", "A")):
        n, k, rate, p = figures[find]
        tried = (n[:, None] >= s["MIN"]) & (rate[None, :] > 0)
        chosen = tried & (k >= s["HITS"]) & (k >= s["SHARE"] * n[:, None]) & (k >= s["LIFT"] * n[:, None] * rate[None, :])
        p_tried = np.where(tried, p, 1.0)
        chosen &= _fdr_mask(p_tried, s["Q"])
        n2, k2, rate2, p2 = figures[confirm]
        for j, i in zip(*np.nonzero(chosen)):
            share2 = float(k2[j, i] / n2[j]) if n2[j] else 0.0
            found.setdefault((names[j], forms[i]), {})[find] = {
                "find": {"sites": int(n[j]), "hits": int(k[j, i]), "rate": float(rate[i]), "p": float(p[j, i])},
                "confirm": {"sites": int(n2[j]), "hits": int(k2[j, i]), "rate": float(rate2[i]),
                            "p": float(p2[j, i]) if n2[j] else 1.0, "share": share2}}
    candidates = []
    for (name, form), ways in found.items():
        a, b = ways.get("A"), ways.get("B")
        test = bars.two_way(a["confirm"]["p"] if a else None, b["confirm"]["p"] if b else None,
                            a["confirm"]["share"] if a else None, b["confirm"]["share"] if b else None)
        candidates.append({"condition": name, "template": form[0], "form": form[1], "ways": ways, **test})
    family = bars.benjamini_hochberg({str(i): c["p"] for i, c in enumerate(candidates)}, s["Q"]) if candidates else None
    for i, c in enumerate(candidates):
        c["confirmed"] = bool(family["members"][str(i)]["holds"])
    return {"version": VERSION, "settings": dict(s), "verses": len(keys), "forms": len(forms), "conditions": len(names),
            "found": len(candidates), "confirmed": sum(c["confirmed"] for c in candidates), "candidates": candidates}


def shuffled(conditions: dict, strata: dict, seed: int) -> dict:
    """The conditions with their verses shuffled inside each stratum (`strata`: {verse: stratum}): the null run's input."""
    rng = random.Random(seed)
    groups: dict = {}
    for v in sorted(strata):
        groups.setdefault(strata[v], []).append(v)
    out = {}
    for name in sorted(conditions):
        moved = set()
        for stratum, members in sorted(groups.items()):
            inside = [v for v in members if v in conditions[name]]
            moved.update(rng.sample(members, len(inside)))
        out[name] = moved
    return out
