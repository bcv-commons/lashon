# SPDX-License-Identifier: MIT
"""A second looking glass: the same verses with a Hebrew translation as the source, part by part (trees/hebrew_nt.py), in the shape model.py reads.

A Hebrew word is several source words here: the preposition, the article, the joined pronoun ("his") and the verb stand each for themselves, so that a piece of a
word of the language can be laid against a part of a Hebrew word. Configuration: glass: {table: FILE.tsv}. Nothing of the first source is touched by it."""
from __future__ import annotations

import collections
import csv
from functools import lru_cache

from . import model as M

ROLES = {"s": "S", "o": "O", "o2": "O", "pp": "A", "adv": "A", "p": "N"}          # relations of a part to its clause; those with ":" hang on a word
LINKS = (("DetNP", "3"), ("DetAdjp", "3"), ("DetNump", "3"), ("PrepNp", "6"), ("PrepCL", "6"), ("OmpNP", "8"), ("NpAdjp", "2"), ("NpNump", "2"), ("QuanNP", "2"), ("NumpNP", "2"), ("NpRelp", "2"), ("Np-Appos", "5"))
PASSIVE = ("niphal", "pual", "hophal")
MOST = 120          # source words in a verse, with what is said inside words


@lru_cache(maxsize=4)
def rows(table) -> dict:
    """{verse: [row]}, numbers as numbers."""
    out = collections.defaultdict(list)
    with open(table, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out[r["verse"]].append({k: int(v) if k in ("id", "class", "person", "number", "gender", "state", "stem", "clause", "head", "name") else v for k, v in r.items()})
    return dict(out)


def source(config) -> dict:
    """{'MAT 1:1': [source word]}"""
    out = {}
    for verse, ws in rows(config["glass"]["table"]).items():
        at, got = {w["id"]: i for i, w in enumerate(ws)}, []
        owned = {}
        for i, w in enumerate(ws):
            h = at.get(w["head"])
            if w["rel"] == "NPofNP:1" and h is not None and h != i and ws[h]["class"] in (10, 11, 12):
                owned[i] = h
        owners = collections.defaultdict(list)
        for i, h in owned.items():
            owners[h].append(i)
        links = collections.defaultdict(dict)
        for i, w in enumerate(ws):
            h = at.get(w["head"])
            name = next((n for start, n in LINKS if w["rel"].startswith(start + ":")), "7" if w["class"] == 51 and ":" in w["rel"] else None)
            if name and h is not None and h != i and h not in links[i]:
                links[h][i], links[i][h] = f"{name}>", f"{name}<"
        for i, w in enumerate(ws):
            top, seen = i, set()            # climb to the part of the clause this word stands in
            while ":" in ws[top]["rel"] and not ws[top]["rel"].startswith(("run", "CL", "Cl")) and ws[top]["head"] in at and top not in seen and ws[at[ws[top]["head"]]]["clause"] == w["clause"]:
                seen.add(top)
                top = at[ws[top]["head"]]
            kind, number, mine = w["class"], {1: "s", 2: "p"}.get(w["number"], "p" if w["number"] else ""), owned.get(i, -1)
            lexeme = w["lexeme"]
            if kind == 12 and w["person"]:
                lexeme = f"hbo:p{w['person']}{number}"          # I, you, he, joined or alone, are one word each
            if kind == 20:
                alone = w["form"].startswith(("participle", "infinitive")) or not w["person"]
                cat, cell = ("W", "participle" if w["form"].startswith("participle") else "infinitive") if alone else ("V", f"{w['person']}{number}" + ("!" if w["form"] in ("imperative", "jussive", "cohortative") else ""))
            elif kind in (10, 11, 30, 13, 12):
                cat = "P" if kind == 12 and mine >= 0 else "G" if mine >= 0 and kind in (10, 11) else "J" if kind in (30, 13) else ROLES.get(ws[top]["rel"], "N")
                cell = f"n:{number}:{'owner' if mine >= 0 else 'owned' if owners[i] else ''}" if kind in (10, 11) else f"{ {30: 'adj', 13: 'num', 12: 'pron'}[kind]}:{number}"
            else:
                cat, cell = "c", ""
            clause = f"cl{w['clause']}" if w["clause"] else "-"
            got.append((lexeme, cat, cell, clause, f"{clause} {ws[top]['id']}", tuple(owners[i]), mine, tuple(sorted(links[i].items()))))
        if len(got) <= MOST:
            out[verse] = got
    return out


def marks_of(config, verses) -> dict:
    """{verse: [(kind, value, place)]}: the form of each verb as its tense (the story form apart from the plain past), and that it is passive by its stem."""
    from lashon.trees.numbers import STEM
    out = {}
    for verse, ws in rows(config["glass"]["table"]).items():
        if verse in verses:
            out[verse] = [("tense", w["form"].replace(" ", "-"), i) for i, w in enumerate(ws) if w["class"] == 20 and w["form"]]
            out[verse] += [("voice", "passive", i) for i, w in enumerate(ws) if w["class"] == 20 and STEM.get(w["stem"], ("",))[0] in PASSIVE]
    return out


def kinds(config) -> dict:
    """{source word: name | noun | verb | other}"""
    seen = collections.defaultdict(collections.Counter)
    for verse, src in source(config).items():
        for w, r in zip(src, rows(config["glass"]["table"])[verse]):
            seen[w[M.X]]["name" if r["name"] else "noun" if r["class"] in (10, 11) else "verb" if r["class"] == 20 else "other"] += 1
    return {x: max(t, key=lambda k: (t[k], k)) for x, t in seen.items()}


def names(config, lemmas: dict) -> dict:
    """{source name: the form of the name it renders in the first source} (`lemmas`: those forms), since a translation has its names from there."""
    which, seen = kinds(config), collections.defaultdict(collections.Counter)
    for verse, src in source(config).items():
        for w, r in zip(src, rows(config["glass"]["table"])[verse]):
            if which.get(w[M.X]) == "name":
                for one in r["other"].split():
                    said = lemmas.get(one.split(":")[0])
                    if said:
                        seen[w[M.X]][said] += 1
    return {x: max(t, key=lambda k: (t[k], k)) for x, t in seen.items()}


LEAST, SHARE, TOLD = 3, .1, 5       # a first-source word goes with a glass's word when it has so many links and this share of them; a proposal is offered as if met so often


def word_links(table) -> dict:
    """{word of the glass: {word of the first source: links}}"""
    config, out = {"glass": {"table": table}}, collections.defaultdict(collections.Counter)
    src = source(config)
    for verse, ws in rows(table).items():
        for w, r in zip(src.get(verse, ()), ws):
            for one in r["other"].split():
                out[w[M.X]]["grc:" + one.split(":")[0]] += 1
    return out


def proposals(state, kits: dict) -> list:
    """Rows to offer to the first source's kit: pairs of word and stem that the kits of ALL glasses have ({table: state}) and the first one has for none of the
    words that word goes with. They are offers: the loop keeps what makes the language's own text shorter (learned: right ones help, wrongly dealt ones do not)."""
    links = collections.defaultdict(collections.Counter)
    for table in kits:
        for x, t in word_links(table).items():
            links[x].update(t)
    first, *more = [k["rows"] for k in kits.values()]
    out = set()
    for x, stems in first.items():
        all_ = sum(links[x].values())
        near = {y for y, n in links[x].items() if n >= LEAST or n >= SHARE * all_}
        for stem in stems:
            if all(stem in r.get(x, {}) for r in more) and not any(stem in state["rows"].get(y, {}) for y in near):
                out |= {("row", y, stem, TOLD) for y, n in links[x].items() if n >= LEAST and n >= SHARE * all_}
    return sorted(out)
