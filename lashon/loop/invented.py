# SPDX-License-Identifier: MIT
"""Invented languages whose kit is known: source clauses with trees, and a text made from them by rules we choose."""
from __future__ import annotations

import random

PERSONS = ("1s", "2s", "3s", "1p", "2p", "3p")
DEFAULT = {"order": "SVO", "of": "between", "owner_first": False, "person": "front", "verses": 900, "nouns": 120, "verbs": 60, "noise": .05, "dropped": .05, "owners": .4, "tails": ()}


def _word(rng, taken, parts):
    while True:
        w = "".join(rng.choice("bdfgklmnprstvz") + rng.choice("aeiou") for _ in range(parts))
        if w not in taken:
            taken.add(w)
            return w


def make(seed: int = 0, **choice) -> tuple:
    """(verses, truth). of: between | on_owner | on_owned | order; person: front | end | none; order: any of SVO, SOV, VSO ...; tails: what a verb may end on after its stem (then every verb has something before and after it)."""
    o = {**DEFAULT, **choice}
    rng, taken = random.Random(f"invented {seed}"), set()
    nouns = {f"n{i}": _word(rng, taken, rng.choice((2, 3))) for i in range(o["nouns"])}
    verbs = {f"v{i}": _word(rng, taken, rng.choice((2, 3))) for i in range(o["verbs"])}
    if o["tails"]:
        verbs = {x: w + rng.choice("bdfgklmnprstvz") for x, w in verbs.items()}
    small = {f"c{i}": _word(rng, taken, 1) for i in range(4)}
    person = dict(zip(PERSONS, rng.sample(["ni", "u", "a", "tu", "mo", "wa", "ke", "si"], 6)))
    tense, between, mark = ["li", "na", "ta"], _word(rng, taken, 1), "sho"
    fillers = [_word(rng, taken, 2) for _ in range(15)]
    pick = lambda names: names[min(int(rng.paretovariate(.7)) - 1, 10 ** 6) % len(names)]
    N, V, C = list(nouns), list(verbs), list(small)

    def phrase(role, clause, part, src):
        """One noun, perhaps with an owner, in the source's order; returns its words in the new language."""
        head = len(src)
        owned = rng.random() < o["owners"]
        x = pick(N)
        src.append([x, role, "n:s:" + ("owned" if owned else ""), clause, part, (head + 1,) if owned else (), -1])
        if not owned:
            return [nouns[x]]
        y = pick(N)
        src.append([y, "G", "n:s:owner", clause, part, (), head])
        a, b = nouns[x], nouns[y]
        if o["of"] == "on_owner":
            b += mark
        if o["of"] == "on_owned":
            a += mark
        mid = [between] if o["of"] == "between" else []
        return [b, *mid, a] if o["owner_first"] else [a, *mid, b]

    verses = []
    for k in range(o["verses"]):
        src, tgt = [], []
        for clause in range(rng.choice((1, 1, 2, 3))):
            says, c = {}, pick(C)
            src.append([c, "c", "", clause, f"{clause}c", (), -1])
            # the source's own order changes from clause to clause and is not the new language's
            for role in rng.choice(("VSO", "SVO", "VOS", "OVS")):
                if role == "V":
                    x, cell = pick(V), rng.choice(PERSONS)
                    src.append([x, "V", cell, clause, f"{clause}V", (), -1])
                    stem, t = verbs[x], rng.choice(tense)
                    says["V"] = [person[cell] + t + stem if o["person"] == "front" else stem + t + person[cell] if o["person"] == "end" else t + stem]
                    if o["tails"]:
                        says["V"][0] += rng.choice(o["tails"])
                elif rng.random() < .75:
                    says[role] = phrase(role, clause, f"{clause}{role}", src)
            tgt += [small[c], *(w for role in o["order"] for w in says.get(role, []))]
        tgt = [w for w in tgt if rng.random() >= o["dropped"]]
        for _ in range(len(tgt)):
            if rng.random() < o["noise"]:
                tgt.insert(rng.randrange(len(tgt) + 1), rng.choice(fillers))
        if tgt:
            verses.append({"id": f"{k}", "src": [tuple(w) for w in src], "tgt": tgt})
    truth = {"rows": {**nouns, **verbs, **small}, "between": between, "mark": mark, "person": person, **{k: o[k] for k in ("of", "order", "owner_first")}, "person_side": o["person"]}
    return verses, truth


def mixed(verses, seed: int = 0) -> list:
    """The twin: every text verse gets the source of another verse of about the same length."""
    rng = random.Random(f"mixed {seed}")
    by = sorted(range(len(verses)), key=lambda i: (len(verses[i]["src"]), rng.random()))
    other = [0] * len(by)
    for a in range(0, len(by), 20):
        block = by[a:a + 20]
        if len(block) < 2 and a:
            block = by[a - 20:a] + block
        for i, j in zip(block, block[1:] + block[:1]):
            other[i] = j
    return [{"id": v["id"], "src": verses[other[i]]["src"], "tgt": v["tgt"]} for i, v in enumerate(verses)]
