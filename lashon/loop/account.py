# SPDX-License-Identifier: MIT
"""The account of a text read with a kit: what every letter of the text is, where every source word went, and which clauses
are closed.

A letter of the text is one of
  stem      of a word linked to a source word: the letters of the kit's stem;
  mark      beside a stem: an edge or a middle that the kit lists for this cell (a form mark of the source word);
  other     a piece that is another source word, carried by this one (an article, a pronoun);
  link      a whole word the kit explains by a link of the tree (a linker between a noun and the noun that belongs to it);
  own       a word the kit lists as company of the kind of word linked before it: the language's own, with no source word behind;
  piece     beside a stem, spelt out: not in the kit;
  open      a word the reading left unexplained.
A source word is linked, silent (where the text of its clause is used up, its lexeme is left over nearly always: the language
does not say it as a word) or a gap. A clause is closed when no letter of its words is a piece or open and none of its source words
is a gap; a word of the text belongs to the clause of the source word it is linked to, an unlinked one to the clause of the
linked word before it (after it, at the start of a verse).

Nothing here changes the number or the kit: it is an account of one reading.
"""
from __future__ import annotations

import collections

from . import model as M, persons

Counter = collections.Counter
FIELDS = ("stem", "mark", "other", "link", "own", "piece", "open", "linked", "silent", "gap")       # of one clause: letters by kind, source words by fate
OFTEN, NEARLY = 10, .9          # so many places in clauses used up, and left over in such a share of them: silent


def reading(v, state, prices, base, beam: int = 6) -> list:
    """One entry per word of the text: (word, clause or None, source place or None, {kind of letter: how many})."""
    src, out = v["src"], []
    links = M.encode(v, prices, base, beam)[1]
    phrase = M.phrase_words(links)
    for j, (word, link) in enumerate(zip(v["tgt"], links)):
        if j in phrase:
            out.append([word, src[phrase[j]][M.CLAUSE], phrase[j], {"stem": len(word)}])
        elif link is None:
            out.append([word, None, None, {"open": len(word)}])
        elif link == "K":
            out.append([word, None, None, {"link": len(word)}])
        elif link == "C":
            out.append([word, None, None, {"own": len(word)}])
        else:
            i, stem, got = link[0], link[1], link[5] if len(link) > 5 else ()
            letters = Counter(stem=len(stem), other=sum(len(piece.partition(":")[2]) for _, piece in got))
            cell = src[i][M.CELL]
            for side, edge, mid in M.sides(link):
                letters["mark" if edge in state["edges"].get(f"{side}|{cell}", {}) else "piece"] += len(edge)
                first, more = M.pieces_of(mid)
                for part, table in ((first, ""), *((p, M.CHAIN) for p in more)):
                    letters["mark" if part in state["mids"].get(f"{side}|{M.family(cell)}{table}", {}) else "piece"] += len(part)
            out.append([word, src[i][M.CLAUSE], i, {k: n for k, n in letters.items() if n}, *([tuple(j for j, _ in got)] if got else [])])
    last = next((e[1] for e in out if e[1] is not None), None)      # a word without a link goes with the linked word before it
    for e in out:
        if e[1] is None:
            e[1] = last
        last = e[1]
    return out


def used_up(r) -> set:
    """The source places of a verse that its reading uses: linked words, and those a linked word carries as a piece."""
    return {i for e in r if e[2] is not None for i in (e[2], *(e[4] if len(e) > 4 else ()))}


def fates(verses, readings) -> tuple:
    """({lexeme: places in clauses whose side in the text is used up}, {lexeme: how many of those it is left over in}). Used up:
    the clause has a linked word, none of its words is open or has a spelt piece, and neither has the word just before its first
    one (an open word there may belong to this clause)."""
    stood, over = Counter(), Counter()
    for v, r in zip(verses, readings):
        rough, linked = set(), {e[1] for e in r if e[2] is not None}
        for k, e in enumerate(r):
            if "open" in e[3] or e[3].get("piece"):
                rough.add(e[1])
                if k + 1 < len(r):
                    rough.add(r[k + 1][1])
        used = used_up(r)
        for i, w in enumerate(v["src"]):
            if not persons.silent(w[M.X]) and w[M.CLAUSE] in linked and w[M.CLAUSE] not in rough:
                stood[w[M.X]] += 1
                over[w[M.X]] += i not in used
    return stood, over


def silent(verses, readings) -> set:
    """Lexemes that are left over nearly always where the text has no word left for them."""
    stood, over = fates(verses, readings)
    return {x for x, n in stood.items() if n >= OFTEN and over[x] >= NEARLY * n}


def account(verses, state, base, seen, beam: int = 6, quiet=None, each=None) -> dict:
    """The whole account. `seen`: how often each source word stood in the text the kit was made from (model.occurrences);
    `quiet`: the silent lexemes found on that text, for an account of other chapters (else found here).
    `each`: a list that gets one line per clause: verse, clause, closed or not, letters by kind, source words by fate."""
    prices = M.Prices(state, seen=seen)
    readings = [reading(v, state, prices, base, beam) for v in verses]
    quiet = silent(verses, readings) if quiet is None else quiet
    letters, words, clauses = Counter(), Counter(), Counter()
    open_words, pieces, gaps, gap_cats = Counter(), Counter(), Counter(), Counter()
    for v, r in zip(verses, readings):
        src = v["src"]
        used = used_up(r)
        bad = set()                     # clauses of this verse that are not closed
        lines = {w[M.CLAUSE]: Counter() for w in src}
        for word, clause, i, kinds, *_ in r:
            letters.update(kinds)
            if clause is not None:
                lines[clause].update(kinds)
            if "open" in kinds:
                open_words[word] += 1
                bad.add(clause)
            if kinds.get("piece"):
                bad.add(clause)
                pieces[(src[i][M.CELL], word)] += 1
        for i, w in enumerate(src):
            if persons.silent(w[M.X]):         # not a word of the source: nobody misses it
                continue
            fate = "linked" if i in used else "silent" if w[M.X] in quiet else "gap"
            words[fate] += 1
            lines[w[M.CLAUSE]][fate] += 1
            if fate == "gap":
                gaps[w[M.X]] += 1
                gap_cats[w[M.CAT]] += 1
                bad.add(w[M.CLAUSE])
        here = {w[M.CLAUSE] for w in src}
        clauses["all"] += len(here)
        clauses["closed"] += len(here - bad)
        clauses["closed with a word"] += sum(1 for k in here - bad if lines[k]["linked"])     # the measure of false finds on mixed-up text (owner, 2026-12-21)
        if each is not None:
            each += [(v["id"], k, int(k not in bad), *(c[f] for f in FIELDS)) for k, c in lines.items()]
    share = lambda c: {k: round(n / max(sum(c.values()), 1), 4) for k, n in sorted(c.items())}
    return {"letters": dict(letters), "letters, shares": share(letters), "source words": dict(words), "source words, shares": share(words),
            "clauses": clauses["all"], "clauses closed": clauses["closed"], "clauses closed, share": round(clauses["closed"] / max(clauses["all"], 1), 4),
            "clauses closed with a word": clauses["closed with a word"], "clauses closed with a word, share": round(clauses["closed with a word"] / max(clauses["all"], 1), 4),
            "silent lexemes": sorted(quiet), "open words, commonest": open_words.most_common(30), "gaps by lexeme, commonest": gaps.most_common(30),
            "gaps by category": dict(gap_cats.most_common()), "words with a spelt piece, commonest": [(c, w, n) for (c, w), n in pieces.most_common(30)]}
