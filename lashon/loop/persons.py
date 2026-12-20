# SPDX-License-Identifier: MIT
"""Silent words: what the source says inside a word, as a source word of its own, for languages that say it as a word.

    persons   the person inside a finite verb whose clause has no subject ("I went")                         "@1s"
    tense     the tense of a verb, or its mood where it is not a plain statement ("is going", "will go")     "@t:future"
    voice     that something is done to the subject ("was seen")                                             "@v:passive"
    case      the case of a noun that stands without a preposition ("to the man", "with a sword")            "@k:dative"

They are source words like any other: a kit may have a row for them, each can be said once, before or after its word, near or far; they
stand in the clause part of the word they come from. They stand after all other words of their verse, so that the places of the
source's own words stay what they are. The account (account.py) does not miss them where they are not said: the source has no such word.
"""
from __future__ import annotations

from . import model as M

CAT = {"persons": "H", "tense": "T", "voice": "U", "case": "K"}
KINDS = tuple(CAT)
CELL = {"persons": "pers:", "tense": "tense:", "voice": "voice:", "case": "case:"}


def silent(x) -> bool:
    return x.startswith("@")


def with_persons(verses) -> list:
    return with_silent(verses, ("persons",))


def with_silent(verses, kinds, marks=None, held=False) -> list:
    """`marks`: {verse id: [(kind, value, place of the word)]} for all kinds but the persons, which the words themselves tell.
    `held`: a word for a tense or a voice notes its verb (model.HELD), so that it does not take the place of that verb."""
    out = []
    for v in verses:
        src, more = v["src"], []
        of = lambda kind, name, w: ("@" + name, CAT[kind], CELL[kind], w[M.CLAUSE], w[M.PART], (), -1, *(((),) if len(w) > M.NAMED else ()))
        if "persons" in kinds:
            told = {w[M.CLAUSE] for w in src if w[M.CAT] == "S"}
            more += [of("persons", w[M.CELL], w) for w in src if w[M.CAT] == "V" and w[M.CELL][:1] in ("1", "2", "3") and w[M.CLAUSE] not in told]
        more += [of(kind, f"{ {'tense': 't', 'voice': 'v', 'case': 'k'}[kind]}:{value}", src[i])[:M.NAMED] + (((), f"{M.HELD}{i}") if held and kind in ("tense", "voice") else ((),) if len(src[i]) > M.NAMED else ()) for kind, value, i in (marks or {}).get(v["id"], ()) if kind in kinds]
        out.append({**v, "src": [*src, *more]} if more else v)
    return out
