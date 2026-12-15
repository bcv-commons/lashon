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

7. Facts: confirmed candidates that say the same thing are counted as one FACT (`facts`): the same condition with
   forms on the same side of the word where one form contains the other, or the same form with conditions that hold
   in largely the same verses (overlap of at least OVERLAP of the smaller one).

8. Blocks (version 2): with `blocks` given (a block per verse, e.g. its chapter), the rate a form is compared with
   is not its rate in the whole half but the rate expected from WHERE the condition's verses lie: the sum, over the
   blocks, of the condition's verses there times the form's rate there. A condition and a form that merely live in
   the same chapters (speech, law, narrative) then show no lift; only what holds verse by verse inside them does.

Limits of this version, by design: a verse is the unit, so it cannot say WHICH word of the verse carries the form, and
forms that belong together (one prefix in three spellings) are separate candidates.
"""
from __future__ import annotations

import random

import numpy as np
from scipy import stats

from lashon import bars

VERSION = "lashon-sweep-verse/2"
SETTINGS = {"MIN": 20, "HITS": 8, "SHARE": 0.2, "LIFT": 1.5, "AFFIX": 3, "TOP": 0.5, "Q": 0.05, "OVERLAP": 0.8}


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


def sweep(verses: dict, conditions: dict, parts: dict, settings: dict = SETTINGS, blocks: dict | None = None) -> dict:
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

    block_of = None
    if blocks is not None:
        names_of_blocks = sorted({blocks[v] for v in keys})
        index = {b: i for i, b in enumerate(names_of_blocks)}
        block_of = np.array([index[blocks[v]] for v in keys])

    def one_half(mask):
        Mh, Ch = M[mask], C[mask]
        n = Ch.sum(0)                                   # verses with the condition
        k = Ch.T @ Mh                                   # ... that hold the form
        rate = np.broadcast_to(Mh.mean(0)[None, :], k.shape)        # the form's rate in the half
        if block_of is not None:                        # ... or the rate expected from where the condition's verses lie
            G = np.zeros((int(mask.sum()), len(names_of_blocks)), dtype=np.float32)
            G[np.arange(G.shape[0]), block_of[mask]] = 1
            size = np.maximum(G.sum(0), 1)
            expected = (G.T @ Ch).T @ ((G.T @ Mh) / size[:, None])
            rate = expected / np.maximum(n, 1)[:, None]
        rate = np.clip(rate, 0.0, 1.0)
        p = stats.binom.sf(k - 1, n[:, None], rate)
        return n, k, rate, p

    figures = {"A": one_half(half), "B": one_half(~half)}
    found = {}
    for find, confirm in (("A", "B"), ("B", "A")):
        n, k, rate, p = figures[find]
        tried = (n[:, None] >= s["MIN"]) & (rate > 0)
        chosen = tried & (k >= s["HITS"]) & (k >= s["SHARE"] * n[:, None]) & (k >= s["LIFT"] * n[:, None] * rate)
        p_tried = np.where(tried, p, 1.0)
        chosen &= _fdr_mask(p_tried, s["Q"])
        n2, k2, rate2, p2 = figures[confirm]
        for j, i in zip(*np.nonzero(chosen)):
            share2 = float(k2[j, i] / n2[j]) if n2[j] else 0.0
            found.setdefault((names[j], forms[i]), {})[find] = {
                "find": {"sites": int(n[j]), "hits": int(k[j, i]), "rate": float(rate[j, i]), "p": float(p[j, i])},
                "confirm": {"sites": int(n2[j]), "hits": int(k2[j, i]), "rate": float(rate2[j, i]),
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
            "found": len(candidates), "confirmed": sum(c["confirmed"] for c in candidates), "candidates": candidates,
            "forms_tried": [list(f) for f in forms]}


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


def _same_side(a, b) -> bool:
    if a["template"] != b["template"]:
        return False
    x, y = sorted((a["form"], b["form"]), key=len)
    return x == y or (a["template"] == "prefix" and y.startswith(x)) or (a["template"] == "suffix" and y.endswith(x))


def facts(candidates: list, conditions: dict, overlap: float = SETTINGS["OVERLAP"]) -> list[list[int]]:
    """Groups of confirmed candidates (by their index in `candidates`) that state one fact; largest groups first."""
    chosen = [i for i, c in enumerate(candidates) if c.get("confirmed")]
    parent = {i: i for i in chosen}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    close = {}

    def near(a, b):
        if a == b:
            return True
        key = (a, b) if a < b else (b, a)
        if key not in close:
            x, y = conditions[a], conditions[b]
            close[key] = bool(x and y) and len(x & y) >= overlap * min(len(x), len(y))
        return close[key]

    for n, i in enumerate(chosen):
        for j in chosen[n + 1:]:
            a, b = candidates[i], candidates[j]
            if _same_side(a, b) and near(a["condition"], b["condition"]):
                parent[root(i)] = root(j)
    groups: dict = {}
    for i in chosen:
        groups.setdefault(root(i), []).append(i)
    return sorted(groups.values(), key=lambda g: (-len(g), g))


def has_form(words, template: str, form: str) -> bool:
    if template == "word":
        return form in words
    if template == "prefix":
        return any(w.startswith(form) and len(w) > len(form) for w in words)
    return any(w.endswith(form) and len(w) > len(form) for w in words)


def confirm_on(verses: dict, conditions: dict, blocks: dict, candidates: list, floor: int = 8, q: float = SETTINGS["Q"]) -> dict:
    """Test candidates once more on verses the method has never read (`verses`: {verse: set of words}).

    For each candidate: the condition's verses among them (sites), those that hold the form (hits), and the rate
    expected from the blocks where the sites lie (the form's rate per block). A candidate with fewer than `floor` sites
    is not testable. The false-discovery cut `q` runs over the testable ones. Returns one entry per candidate, in order."""
    by_block: dict = {}
    for v in verses:
        by_block.setdefault(blocks[v], []).append(v)
    present: dict = {}
    out, tested = [], {}
    for i, c in enumerate(candidates):
        key = (c["template"], c["form"])
        if key not in present:
            present[key] = {v for v, words in verses.items() if has_form(words, *key)}
        sites = [v for v in conditions.get(c["condition"], ()) if v in verses]
        entry = {"sites": len(sites), "testable": len(sites) >= floor}
        if entry["testable"]:
            hits = sum(v in present[key] for v in sites)
            per_block: dict = {}
            for v in sites:
                per_block[blocks[v]] = per_block.get(blocks[v], 0) + 1
            expected = sum(n * sum(v in present[key] for v in by_block[b]) / len(by_block[b]) for b, n in per_block.items())
            rate = min(1.0, expected / len(sites))
            entry.update(hits=hits, rate=rate, p=bars.binomial_tail(hits, len(sites), rate) if rate > 0 else (0.0 if hits else 1.0))
            tested[str(i)] = entry["p"]
        out.append(entry)
    family = bars.benjamini_hochberg(tested, q) if tested else {"members": {}}
    for i, entry in enumerate(out):
        entry["held"] = bool(entry["testable"] and family["members"][str(i)]["holds"])
    return {"entries": out, "testable": len(tested), "held": sum(e["held"] for e in out)}
