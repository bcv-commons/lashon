# SPDX-License-Identifier: MIT
"""The account of a text read with a kit: what every letter of the text is, where every source word went, and which clauses
are closed.

A letter of the text is one of
  stem      of a word linked to a source word: the letters of the kit's stem;
  mark      beside a stem: an edge or a middle that the kit lists for this cell (a form mark of the source word);
  link      a whole word the kit explains by a link of the tree (a linker between a noun and the noun that belongs to it);
  piece     beside a stem, spelt out: not in the kit;
  open      a word the reading left unexplained.
A source word is linked, silent (its lexeme stands often in the text and is hardly ever linked: the language seems not to
say it as a word) or a gap. A clause is closed when no letter of its words is a piece or open and none of its source words
is a gap; a word of the text belongs to the clause of the source word it is linked to, an unlinked one to the clause of the
linked word before it (after it, at the start of a verse).

Nothing here changes the number or the kit: it is an account of one reading.
"""
from __future__ import annotations

import collections

from . import model as M

Counter = collections.Counter
OFTEN, RARELY = 20, .05         # a lexeme seen so often and linked so rarely counts as silent


def reading(v, state, prices, base, beam: int = 6) -> list:
    """One entry per word of the text: (word, clause or None, source place or None, {kind of letter: how many})."""
    src, out = v["src"], []
    links = M.encode(v, prices, base, beam)[1]
    for word, link in zip(v["tgt"], links):
        if link is None:
            out.append([word, None, None, {"open": len(word)}])
        elif link == "K":
            out.append([word, None, None, {"link": len(word)}])
        else:
            i, stem = link[0], link[1]
            letters = Counter(stem=len(stem))
            cell = src[i][M.CELL]
            for side, edge, mid in M.sides(link):
                letters["mark" if edge in state["edges"].get(f"{side}|{cell}", {}) else "piece"] += len(edge)
                letters["mark" if mid in state["mids"].get(f"{side}|{M.family(cell)}", {}) else "piece"] += len(mid)
            out.append([word, src[i][M.CLAUSE], i, dict(letters)])
    last = next((e[1] for e in out if e[1] is not None), None)      # a word without a link goes with the linked word before it
    for e in out:
        if e[1] is None:
            e[1] = last
        last = e[1]
    return out


def silent(verses, readings) -> set:
    """Lexemes that stand at least OFTEN times and are linked in at most RARELY of their places."""
    seen, linked = Counter(), Counter()
    for v, r in zip(verses, readings):
        seen.update(w[M.X] for w in v["src"])
        linked.update(v["src"][e[2]][M.X] for e in r if e[2] is not None)
    return {x for x, n in seen.items() if n >= OFTEN and linked[x] <= RARELY * n}


def account(verses, state, base, seen, beam: int = 6, quiet=None) -> dict:
    """The whole account. `seen`: how often each source word stood in the text the kit was made from (model.occurrences);
    `quiet`: the silent lexemes found on that text, for an account of other chapters (else found here)."""
    prices = M.Prices(state, seen=seen)
    readings = [reading(v, state, prices, base, beam) for v in verses]
    quiet = silent(verses, readings) if quiet is None else quiet
    letters, words, clauses = Counter(), Counter(), Counter()
    open_words, pieces, gaps, gap_cats = Counter(), Counter(), Counter(), Counter()
    for v, r in zip(verses, readings):
        src = v["src"]
        used = {e[2] for e in r if e[2] is not None}
        bad = set()                     # clauses of this verse that are not closed
        for word, clause, i, kinds in r:
            letters.update(kinds)
            if "open" in kinds:
                open_words[word] += 1
                bad.add(clause)
            if kinds.get("piece"):
                bad.add(clause)
                pieces[(src[i][M.CELL], word)] += 1
        for i, w in enumerate(src):
            if i in used:
                words["linked"] += 1
            elif w[M.X] in quiet:
                words["silent"] += 1
            else:
                words["gap"] += 1
                gaps[w[M.X]] += 1
                gap_cats[w[M.CAT]] += 1
                bad.add(w[M.CLAUSE])
        here = {w[M.CLAUSE] for w in src}
        clauses["all"] += len(here)
        clauses["closed"] += len(here - bad)
    share = lambda c: {k: round(n / max(sum(c.values()), 1), 4) for k, n in sorted(c.items())}
    return {"letters": dict(letters), "letters, shares": share(letters), "source words": dict(words), "source words, shares": share(words),
            "clauses": clauses["all"], "clauses closed": clauses["closed"], "clauses closed, share": round(clauses["closed"] / max(clauses["all"], 1), 4),
            "silent lexemes": sorted(quiet), "open words, commonest": open_words.most_common(30), "gaps by lexeme, commonest": gaps.most_common(30),
            "gaps by category": dict(gap_cats.most_common()), "words with a spelt piece, commonest": [(c, w, n) for (c, w), n in pieces.most_common(30)]}
