# SPDX-License-Identifier: MIT
"""The sweep, version 3: version 2's procedure (`lashon.sweep.verse`, unchanged) over two families of conditions, and a mark on every fact.

  W   facts about a source word: conditions that name a lexeme, with WHOLE WORDS of the translation only
  G   grammar: all other conditions, with whole words and beginnings / ends of words
Each family has its own false-discovery cuts, for finding and for confirming. The conditions come from `lashon.sweep.conditions`.

THE MARK. A verse holds many words, so a form that goes with one condition also seems to go with that condition's usual neighbours.
Every confirmed fact (c, f) is compared with every other condition c2 that goes with f: every confirmed fact of either family with
the same form, and for a beginning or ending also every W condition that passes version 2's four screens for f in a half (used for the
comparison only, never reported as facts). Looked at are only the verses WITHOUT c2, and the number expected there comes from those
verses alone, chapter by chapter. n = places of c left, s = share of all places of c that hold f, k = places left that hold f.
    n x s < 8                              not separable from c2
    k < 1.5 times the expected, or k < 8   follows c2
    else                                   c stands against c2
`follows` goes before `not separable`, and that before `own`. `own` means: no single tested condition explains it. It is no proof.
A c2 THAT c's NAME CONTAINS (`verb.person=1` for `verb.person+number=1p`) is true wherever c is, so no place of c is left without it. It is compared
in another way, whether it is confirmed for f or not. First c2 against c, as above: `not separable` -> c is not separable from c2; `follows c` -> c stands.
If c2 stands, the places of c and the rest (c2 without c) are set side by side: found to expected, both expected numbers from the verses without
c2, chapter by chapter, chapters without such verses left out. If c's ratio is under 1.5 times the rest's, c follows c2; else c stands.
If either expected number is under 8, a few stray words would decide the ratio (or there is none): then the plain shares of places holding f are compared
with the same 1.5 (what the ratios come to when the chance is alike everywhere).
A mark is not a filter: every fact stays in the output.
"""
from __future__ import annotations

import collections

import numpy as np

from lashon.sweep import verse as V

VERSION = "lashon-sweep-verse/3-development"
SETTINGS = {**V.SETTINGS, "SEPARABLE": 8}
FAMILIES = ("W", "G")


def family_settings(family: str) -> dict:
    """Version 2's numbers; for W no beginnings and ends."""
    return {**V.SETTINGS, "AFFIX": 0} if family == "W" else dict(V.SETTINGS)


def components(name: str) -> set:
    """The conditions that a condition's own name contains: `a.x+y=1p` -> `a.x=1`, `a.y=p`; `constituent.prep=ID` -> `lexeme=ID`."""
    path, _, value = name.partition("=")
    if path == "constituent.prep":
        return {f"lexeme={value}"}
    head, _, fields = path.rpartition(".")
    if "+" not in fields:
        return set()
    names = fields.split("+")
    values = value.split("+") if "+" in value else list(value) if len(value) == len(names) else []
    return {f"{head}.{f}={v}" for f, v in zip(names, values)}


def sweep(verses: dict, conditions: dict, parts: dict, blocks: dict, mark: bool = True) -> dict:
    """conditions: {"W": {name: verses}, "G": {name: verses}}. Returns per family version 2's result, its candidates with a `mark`."""
    out = {"version": VERSION, "settings": dict(SETTINGS)}
    for family in FAMILIES:
        out[family] = V.sweep(verses, conditions[family], parts, family_settings(family), blocks=blocks)
    if mark:
        marks(verses, conditions, parts, blocks, out)
    return out


def marks(verses, conditions, parts, blocks, result) -> None:
    """Writes `mark`, `mark_against` and `mark_figures` on every confirmed candidate of `result`."""
    s = SETTINGS
    keys = sorted(v for v in verses if parts.get(v) in ("A", "B"))
    row = {v: i for i, v in enumerate(keys)}
    number = {b: i for i, b in enumerate(sorted({blocks[v] for v in keys}))}
    block = np.array([number[blocks[v]] for v in keys])
    half = np.array([parts[v] == "A" for v in keys])
    everything = {n: vs for family in FAMILIES for n, vs in conditions[family].items()}
    held = {}

    def column(name):
        if name not in held:
            held[name] = np.zeros(len(keys), dtype=bool)
            held[name][[row[v] for v in everything[name] if v in row]] = True
        return held[name]
    confirmed = [c for family in FAMILIES for c in result[family]["candidates"] if c["confirmed"]]
    by_form = collections.defaultdict(list)
    for c in confirmed:
        by_form[c["template"], c["form"]].append(c)
    words = sorted(conditions["W"])
    affixes = any(t != "word" for t, _ in by_form)
    table = np.stack([column(n) for n in words]).astype(np.float32) if affixes and words else None
    size = {h: np.bincount(block[half == h], minlength=len(number)) for h in (True, False)}

    def against(mine, other, has):
        """(0 follows | 1 not separable | None stands, figures) of the condition `mine` against the condition `other`."""
        places = int(mine.sum())
        share, left = float(has[mine].mean()) if places else 0.0, ~other
        n = int((mine & left).sum())
        if n * share < s["SEPARABLE"]:
            return (1, n * share), {"places": n, "share": round(share, 4)}
        there = np.bincount(block[left], minlength=len(number))
        rate = np.bincount(block[left & has], minlength=len(number)) / np.maximum(there, 1)
        expected = float(rate @ np.bincount(block[mine & left], minlength=len(number)))
        k = int((mine & left & has).sum())
        figures = {"places": n, "share": round(share, 4), "hits": k, "expected": round(expected, 2)}
        return (None if k >= s["LIFT"] * expected and k >= s["HITS"] else (0, k / expected if expected else 0.0)), figures

    def against_part(mine, part, has):
        """The same for a `part` that the name of `mine` contains."""
        verdict, figures = against(part, mine, has)
        if verdict is not None:
            return (verdict if verdict[0] == 1 else None), {"part against the whole": figures}
        left = ~part
        there = np.bincount(block[left], minlength=len(number))
        rate = np.bincount(block[left & has], minlength=len(number)) / np.maximum(there, 1)
        usable = there[block] > 0
        sides = []
        for side in (mine & usable, part & ~mine & usable):
            sides.append((int((side & has).sum()), float(rate @ np.bincount(block[side], minlength=len(number))), int(side.sum())))
        (k, e, n), (k_rest, e_rest, n_rest) = sides
        figures = {"places": n, "hits": k, "expected": round(e, 2), "rest places": n_rest, "rest hits": k_rest, "rest expected": round(e_rest, 2)}
        if min(e, e_rest) < s["SEPARABLE"]:
            e, e_rest = n, n_rest
        less = k * e_rest < s["LIFT"] * k_rest * e
        return ((0, k * e_rest / (k_rest * e)) if less else None), figures

    for (template, form), facts in sorted(by_form.items()):
        has = np.fromiter((V.has_form(verses[v], template, form) for v in keys), dtype=bool, count=len(keys))
        rivals = {c["condition"] for c in facts}
        if template != "word" and table is not None:
            rivals |= _screened(table, words, has, half, block, size)
        for c in facts:
            mine, worst = column(c["condition"]), None
            parts_of_it = components(c["condition"]) & set(everything)
            others = rivals - parts_of_it - {c["condition"]}
            for name in sorted(others | parts_of_it):
                verdict, figures = (against_part if name in parts_of_it else against)(mine, column(name), has)
                if verdict is not None and (worst is None or verdict < worst[0]):
                    worst = (verdict, name, figures)
            c["mark"] = "own" if worst is None else ("follows", "not separable")[worst[0][0]]
            c["mark_against"], c["mark_figures"] = (worst[1], worst[2]) if worst else (None, None)
            c["rivals"] = len(others | parts_of_it)


def _screened(table, names, has, half, block, size) -> set:
    """The W conditions that pass version 2's four screens for a form in half A or half B (before its false-discovery cut)."""
    s, out = SETTINGS, np.zeros(len(names), dtype=bool)
    for h in (True, False):
        at = half == h
        n = table[:, at].sum(1)
        k = table[:, at & has].sum(1)
        rate = np.bincount(block[at & has], minlength=len(size[h])) / np.maximum(size[h], 1)
        expected = table[:, at] @ rate[block[at]].astype(np.float32)
        out |= (n >= s["MIN"]) & (k >= s["HITS"]) & (k >= s["SHARE"] * n) & (k >= s["LIFT"] * expected)
    return {names[i] for i in np.nonzero(out)[0]}


def stopped(real: int, nulls: list) -> str:
    """The stop rule for one family, language and route: the confirmed candidates of the real run against those of the null runs."""
    if any(n > 2 and n > 0.05 * real for n in nulls):
        return "STOP"
    return "too small to judge" if real < 30 else "passes"
