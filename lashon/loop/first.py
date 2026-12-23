# SPDX-License-Identifier: MIT
"""What a loop may start from in place of nothing: names that sound alike, an aligner's links, an earlier kit of the same language.

All of it is a guess. The loop reads the text with it and drops what does not pay; nothing here is protected later.
Guesses are made from the loop's own verses only. An earlier kit must not have been learned from the chapters left out.
"""
from __future__ import annotations

import collections
import json
import math

from . import anchors as A, model as M, run as R, sounds, split

STEMS = 4        # so many stems of one source word at most


def sister(path, names=()) -> dict:
    """{source word: main stem} of a related language's finished loop, names left out (they are nearer to the source's own form)."""
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)["best"]["state"]["rows"]
    return {x: max(t, key=lambda s: (t[s], s)) for x, t in rows.items() if x not in names}


def habits(path) -> dict:
    """The tables of a related language's finished loop: how often each kind of word is linked, in what order, and whether it has marks."""
    with open(path, encoding="utf-8") as f:
        s = json.load(f)["best"]["state"]
    return {"events": s["events"], "hows": s["hows"]}


def alike(paths, most: float = .6, native: bool = False) -> dict:
    """{source word: {another: distance}}, up to `most`, from one table or several; where two know a pair, the smaller distance.
    Two kinds of table: distances (two Strong's numbers with a letter for the language, and the distance), and checked candidates
    (strong_a, strong_b, near, checked ...), whose distance is 1.2 - near, and `most` for a pair that passed a check. `native`:
    only checks without English glosses and without a language model. A pair marked as opposites in any table is left out."""
    out, opposite = {}, set()
    for path in [paths] if isinstance(paths, str) else paths:
        with open(path, encoding="utf-8") as f:
            head = next(f).rstrip("\n").split("\t")
            for line in f:
                r = line.rstrip("\n").split("\t")
                if not r[0][0] == r[1][0] == "G":
                    continue
                pair = frozenset("grc:" + "".join(c for c in x if c.isdigit()).lstrip("0") for x in r[:2])
                if "near" in head:
                    r = dict(zip(head, r))
                    if r["opposite"]:
                        opposite.add(pair)
                    d = 1.2 - float(r["near"])
                    if d > most and (r["checked_native"] == "1" if native else r["checked"]):
                        d = most
                    d = max(0.0, round(d, 3))
                else:
                    d = float(r[2])
                if d <= most and len(pair) == 2:
                    out[pair] = min(d, out.get(pair, 9.0))
    by = {}
    for pair, d in out.items():
        if pair not in opposite:
            for x, y in (sorted(pair), sorted(pair, reverse=True)):
                by.setdefault(x, {})[y] = d
    return by


def directed(by, path) -> dict:
    """The same with a direction, from a table of verdicts (word_a, word_b, agreed: may b stand in the place of a?). Where b may, it
    comes first among the words a takes a stem from; where it may not, a takes nothing from it; the rest stays as it was."""
    out = {x: dict(t) for x, t in by.items()}
    with open(path, encoding="utf-8") as f:
        head = next(f).rstrip("\n").split("\t")
        for line in f:
            r = dict(zip(head, line.rstrip("\n").split("\t")))
            a, b = ("grc:" + r[k][1:].lstrip("0") for k in ("word_a", "word_b"))
            if r["agreed"] == "usable":
                out.setdefault(a, {})[b] = round(out.get(a, {}).get(b, 1.0) / 10, 4)
            elif r["agreed"] == "not_usable":
                out.get(a, {}).pop(b, None)
    return {x: t for x, t in out.items() if t}


def trust(w) -> int:
    """In how many of three runs an aligner's link must be there, by the class of the source word: pronouns and small words are linked much less well than names, nouns, verbs and adjectives."""
    return 3 if not w[M.CELL] or w[M.CELL].startswith("pron") else 2


def stems(forms, x, base) -> dict:
    """{stem: uses} for the forms linked to one source word: again and again the piece that saves most."""
    left, out, whole = dict(forms), {}, sum(forms.values())
    while left and len(out) < STEMS:
        gain, uses = collections.Counter(), collections.Counter()
        for form, n in left.items():
            least: dict = {}
            for p, ends in M.pieces(form):
                least[p] = min(ends, least.get(p, 2))
            for p, ends in least.items():
                gain[p] += n * (base.price(form) - R.LINK - 1.5 * ends - .5 * (len(form) - len(p)))     # what stands beside the stem has its price too
                uses[p] += n
        worth = lambda p: gain[p] - uses[p] * math.log2(whole / uses[p]) - M.NAME - M.spell(p, base, x)       # and so has the choice among several stems
        p = max(gain, key=lambda p: (worth(p), len(p), p))
        if worth(p) <= 0:
            break
        out[p] = sum(left.pop(f) for f in [f for f in left if p in {q for q, _ in M.pieces(f)}])
    return out


def from_links(verses, found, lemmas=None) -> dict:
    """A whole kit from an aligner's links: the stems its forms share, what stands beside them, and how often each kind of word is linked."""
    base = M.Base(verses, sounds.near({w for v in verses for w in v["tgt"]}, {w[M.X] for v in verses for w in v["src"]}, lemmas))
    own = {x: stems(t, x, base) for x, t in A.forms(verses, found).items()}
    of_verse, c, beside = collections.defaultdict(dict), M.fresh(), collections.Counter()
    for (n, i), j in found.items():
        of_verse[n][j] = i
    for n, v in enumerate(verses):
        links = [None] * len(v["tgt"])
        for j, i in of_verse[n].items():
            form, w = v["tgt"][j], v["src"][i]
            for stem in sorted((s for s in own[w[M.X]] if s in form), key=lambda s: (-len(s), s)):
                rest = M.around(form, stem)
                if any(len(r) > M.REST for r in rest.values()):
                    continue
                how = "whole" if not rest else "both" if len(rest) == 2 else next(iter(rest))
                mid = tuple(rest.values()) if how == "both" else next(iter(rest.values()), "")
                links[j] = (i, stem, how, ("", "") if how == "both" else "", mid)
                for side, r in rest.items():
                    beside[side, w[M.CELL], r] += 1
                break
        M.count(v, links, base, c)
    s = M.state_of(c)
    return R.changed(s, R.propose_edges(s, beside))


def given(verses, path) -> list:
    """The verses with stems in place of forms, as a cut made elsewhere says: a JSON file {form: [front, stem, end]}; a form it does not know stays whole."""
    with open(path, encoding="utf-8") as f:
        of = json.load(f)
    return [{**v, "tgt": [of[w][1] if w in of and of[w][1] else w for w in v["tgt"]]} for v in verses]


def state(verses, ways, *, lemmas=None, aligner=None, folder=None):
    """The state to start from, or None. `ways`: any of "names", "aligner" (the forms it links steadily), "links" (a whole kit from its links), "split" (the same, the aligner having seen the stems of split.py in place of the forms), "cut:FILE" (the same with the stems of a cut made elsewhere, see `given`), or the path of an earlier loop's state.json."""
    rows, start = collections.defaultdict(collections.Counter), M.empty()
    for way in ways:
        if way == "names":
            got = sounds.names(verses, lemmas)
        elif way == "aligner":
            got = {x: {f: n for f, n in t.items() if n >= 3 and n >= .1 * sum(t.values())} for x, t in A.forms(verses, A.links(verses, aligner, folder)).items()}
        elif way == "links":
            start, got = from_links(verses, A.links(verses, aligner, f"{folder}-by-class", need=trust), lemmas), {}
        elif way == "split":
            start, got = from_links(verses, A.links(split.split(verses)[0], aligner, f"{folder}-split", need=trust), lemmas), {}
        elif isinstance(way, str) and way.startswith("cut:"):
            start, got = from_links(verses, A.links(given(verses, way[4:]), aligner, f"{folder}-cut", need=trust), lemmas), {}
        else:
            with open(way, encoding="utf-8") as f:
                start, got = json.load(f)["best"]["state"], {}
        for x, t in got.items():
            for form, n in t.items():
                rows[x][form] = max(rows[x][form], n)
    batch = [("row", x, form, n) for x, t in sorted(rows.items()) for form, n in sorted(t.items()) if form not in start["rows"].get(x, {})]
    return R.changed(start, batch) if ways else None
