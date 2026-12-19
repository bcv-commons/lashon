# SPDX-License-Identifier: MIT
"""Invented languages whose kit is known: source clauses with trees, and a text made from them by rules we choose."""
from __future__ import annotations

import random

PERSONS = ("1s", "2s", "3s", "1p", "2p", "3p")
DEFAULT = {"order": "SVO", "of": "between", "owner_first": False, "person": "front", "verses": 900, "nouns": 120, "verbs": 60, "noise": .05, "dropped": .05, "owners": .4, "tails": (), "groups": 0, "agree": ("link", "adj", "verb"), "adjs": 0, "plural": 0.0, "ends": (), "article": 0.0, "loose": 0.0, "named": False, "adjs_owned": 0.0, "helper": 0.0, "carried": 0.0, "fronted": False, "pronoun": 0.0, "auxiliary": 0.0, "casing": 0.0, "told": False, "inside": 0.0, "insides": 0, "tenses": 0}


def _word(rng, taken, parts):
    while True:
        w = "".join(rng.choice("bdfgklmnprstvz") + rng.choice("aeiou") for _ in range(parts))
        if w not in taken:
            taken.add(w)
            return w


def make(seed: int = 0, **choice) -> tuple:
    """(verses, truth). of: between | on_owner | on_owned | order; person: front | end | none; order: any of SVO, SOV, VSO ...; tails: what a verb may end on after its stem (then every verb has something before and after it).
    groups: how many groups the nouns fall into in each number (0: none); agree: where a noun's group shows: link (the word for
    "of"), adj (the front of a describing word), verb (the front of a verb with a noun as subject), noun (its own front);
    adjs: how many describing words there are; plural: how often a noun is plural, which puts it into another group;
    ends: places (adj, verb) whose mark stands at the end of the word in place of its front;
    article: how often a noun of the source has a small word "a0" before it that the new language does not say;
    carried: how often a noun of the source has an article "a1" and, apart from that, a pronoun "p0" to "p2"; both are said as a piece of the noun: before its stem and after it;
    fronted: the small word that opens a clause is written onto the clause's first word, whatever that is;
    helper: how often a verb in three of the six persons is followed by a helping word of that person, which no source word stands for;
    pronoun: how often a verb without a noun as subject has its person said as a word, which opens the clause after its small word;
    auxiliary: how often the tense of a verb (one of four, told in the verse's "marks") is said as a word after it;
    told: each verse says the tense of its verbs (the piece li, na or ta in the verb) in "forms";
    inside: how often the object is a pronoun, said by a piece in the verb, between its tense and its stem (person "front" only);
    tenses: so many further tenses beside the three;
    insides: so many further pieces that may stand there, each for a source word of its own;
    casing: how often the case of a noun as object (one of two, told in the marks) is said as a word after it;
    adjs_owned: how often a noun that owns or is owned has a describing word (two nouns and two such words in one part);
    named: describing words carry a named link to their noun, and it to them (model.NAMED);
    loose: how often a small word is left unsaid, and how often one is said that the source has not."""
    o = {**DEFAULT, **choice}
    rng, taken = random.Random(f"invented {seed}"), set()
    nouns = {f"n{i}": _word(rng, taken, rng.choice((2, 3))) for i in range(o["nouns"])}
    verbs = {f"v{i}": _word(rng, taken, rng.choice((2, 3))) for i in range(o["verbs"])}
    if o["tails"]:
        verbs = {x: w + rng.choice("bdfgklmnprstvz") for x, w in verbs.items()}
    small = {f"c{i}": _word(rng, taken, 1) for i in range(4)}
    person = dict(zip(PERSONS, rng.sample(["ni", "u", "a", "tu", "mo", "wa", "ke", "si"], 6)))
    tense, between, mark = ["li", "na", "ta"], _word(rng, taken, 1), "sho"
    tense += [c + v for c in "hsk" for v in "aeiou"][:o["tenses"]]
    fillers = [_word(rng, taken, 2) for _ in range(15)]
    more = random.Random(f"invented groups {seed}")          # a stream of its own: languages without groups stay as they were
    adjs = {f"j{i}": _word(more, taken, 2) for i in range(o["adjs"])}
    labels = [f"{n}{g}" for n in ("s", "p")[:2 if o["plural"] else 1] for g in range(o["groups"])]
    of_noun = {x: more.randrange(o["groups"]) for x in nouns} if o["groups"] else {}
    marks = {place: dict(zip(labels, more.sample([a + b for a in ("bdfgklmnprstvz" if place != "verb" else "bdfgklmnprstvzwy") for b in "aeiou"], len(labels)))) for place in ("link", "adj", "verb", "noun")}
    group = lambda x, n: f"{n}{of_noun[x]}" if of_noun else ""
    number = lambda: "p" if o["plural"] and more.random() < o["plural"] else "s"
    shows = lambda place, x, n, plain: marks[place][group(x, n)] if of_noun and place in o["agree"] else plain
    pick = lambda names: names[min(int(rng.paretovariate(.7)) - 1, 10 ** 6) % len(names)]
    truth_pieces = dict(zip(("a1", "p0", "p1", "p2"), ("el", "ik", "oth", "en"))) if o["carried"] else {}
    pick_small = lambda: C[min(int(stray.paretovariate(.7)) - 1, 10 ** 6) % len(C)]
    N, V, C = list(nouns), list(verbs), list(small)

    def phrase(role, clause, part, src):
        """One noun, perhaps with an owner, in the source's order; returns its words in the new language."""
        head = len(src)
        owned = rng.random() < o["owners"]
        x, n = pick(N), number()
        src.append([x, role, f"n:{n}:" + ("owned" if owned else ""), clause, part, (head + 1,) if owned else (), -1])
        says[role + " noun"] = x, n
        first = shows("noun", x, n, "") + nouns[x]
        adj = [pick(list(adjs))] if adjs and more.random() < .4 else []
        if not owned:
            src += [[j, "J", f"adj:{n}", clause, part, (), -1] for j in adj]
            return [first, *(adjs[j] + shows("adj", x, n, "") if "adj" in o["ends"] else shows("adj", x, n, "") + adjs[j] for j in adj)]
        y, m = pick(N), number()
        src.append([y, "G", f"n:{m}:owner", clause, part, (), head])
        a, b = first, shows("noun", y, m, "") + nouns[y]
        if o["of"] == "on_owner":
            b += mark
        if o["of"] == "on_owned":
            a += mark
        if o["adjs_owned"]:         # the source puts them all after the two nouns, the owner's first as often as not
            two = [(noun, k, num, pick(list(adjs))) for noun, k, num in ((head, x, n), (head + 1, y, m)) if more.random() < o["adjs_owned"]]
            more.shuffle(two)
            for noun, k, num, j in two:
                if o["named"]:
                    describes[len(src)] = noun
                src.append([j, "J", f"adj:{num}", clause, part, (), -1])
            after = lambda noun: "".join(" " + shows("adj", k, num, "") + adjs[j] for at, k, num, j in two if at == noun)
            a, b = a + after(head), b + after(head + 1)
        mid = [shows("link", x, n, between)] if o["of"] == "between" else []
        return [*b.split(), *mid, *a.split()] if o["owner_first"] else [*a.split(), *mid, *b.split()]

    stray = random.Random(f"invented small {seed}")      # its own stream too
    helpers = {c: _word(stray, taken, 2) for c in ("1s", "3s", "3p")} if o["helper"] else {}

    said_persons = {c: _word(stray, taken, 2) for c in PERSONS} if o["pronoun"] else {}

    said_tense = {t: _word(stray, taken, 2) for t in ("past", "now", "later", "ever")} if o["auxiliary"] else {}
    said_objects = {f"o{p}": w for p, w in zip(PERSONS, ("ni", "ku", "m", "tu", "wa", "zi"))} if o["inside"] else {}
    said_objects |= {f"q{n}s": c + v for n, (c, v) in enumerate([(c, v) for c in "bdfgjprv" for v in "aeiou"][:o["insides"]])}
    said_case = {k: _word(stray, taken, 1) for k in ("goal", "tool")} if o["casing"] else {}

    def articles(src):
        """The same source with an article before some nouns; places move along."""
        new, at = [], {}
        for i, w in enumerate(src):
            if w[0] in nouns and stray.random() < o["article"]:
                new.append(["a0", "c", "", w[3], w[4], (), -1])
            at[i] = len(new)
            new.append(list(w))
        for w in new:
            w[5], w[6] = tuple(at[i] for i in w[5]), at.get(w[6], -1)
        return new

    verses = []
    for k in range(o["verses"]):
        src, tgt, describes, marks_here, forms_here = [], [], {}, [], {}
        for clause in range(rng.choice((1, 1, 2, 3))):
            says, c, done = {}, pick(C), ""
            src.append([c, "c", "", clause, f"{clause}c", (), -1])
            # the source's own order changes from clause to clause and is not the new language's
            for role in rng.choice(("VSO", "SVO", "VOS", "OVS")):
                if role == "V":
                    x, cell = pick(V), rng.choice(PERSONS)
                    src.append([x, "V", cell, clause, f"{clause}V", (), -1])
                    stem, t = verbs[x], rng.choice(tense)
                    forms_here[len(src) - 1] = {"tense": {"li": "past", "na": "now", "ta": "later"}.get(t, t)}
                    says["V parts"] = cell, t, stem
                    says["V"] = [person[cell] + t + stem if o["person"] == "front" else stem + t + person[cell] if o["person"] == "end" else t + stem]
                    if said_objects and stray.random() < o["inside"]:
                        x = stray.choice(list(said_objects))
                        done = "O"
                        src.append([x, "O", f"pron:{x[-1]}", clause, f"{clause}O", (), -1])
                        forms_here[len(src) - 2]["object"] = x[1:]
                        says["V"][0] = person[cell] + t + said_objects[x] + stem
                    if said_tense:
                        t = stray.choice(list(said_tense))
                        marks_here.append(("tense", t, len(src) - 1))
                        says["V"] += [said_tense[t]] if stray.random() < o["auxiliary"] else []
                    if cell in helpers and stray.random() < o["helper"]:
                        says["V"].append(helpers[cell])
                    if o["tails"]:
                        says["V"][0] += rng.choice(o["tails"])
                elif rng.random() < .75 and role != done:
                    at = len(src)
                    says[role] = phrase(role, clause, f"{clause}{role}", src)
                    if said_case and role == "O":
                        form = stray.choice(list(said_case))
                        marks_here.append(("case", form, at))
                        says[role] += [said_case[form]] if stray.random() < o["casing"] else []
            if "verb" in o["agree"] and of_noun and "S noun" in says and "V parts" in says:       # a noun as subject: third person, and its group's mark
                (x, n), (_, t, stem) = says["S noun"], says["V parts"]
                at = next(i for i in range(len(src) - 1, -1, -1) if src[i][1] == "V")
                src[at][2] = f"3{n}"
                says["V"] = [t + stem + marks["verb"][group(x, n)] if "verb" in o["ends"] else marks["verb"][group(x, n)] + t + stem]
            said = [small[c]]
            if o["loose"]:
                said = (said if stray.random() >= o["loose"] else []) + ([small[pick_small()]] if stray.random() < o["loose"] else [])
            if said_persons and "S noun" not in says and "V parts" in says and stray.random() < o["pronoun"]:
                said = [*said, said_persons[says["V parts"][0]]]
            if o["fronted"]:
                first = [w for role in o["order"] for w in says.get(role, [])]
                tgt += [*said[:-1], said[-1] + first[0], *first[1:]] if said and first else [*said, *first]
                continue
            tgt += [*said, *(w for role in o["order"] for w in says.get(role, []))]
        tgt = [w for w in tgt if rng.random() >= o["dropped"]]
        for _ in range(len(tgt)):
            if rng.random() < o["noise"]:
                tgt.insert(rng.randrange(len(tgt) + 1), rng.choice(fillers))
        if o["named"]:
            heads = [i for i, w in enumerate(src) if w[1] == "J"]
            links = {i: [] for i in range(len(src))}
            for i in heads:
                h = describes[i] if i in describes else next(k for k in range(i - 1, -1, -1) if src[k][0] in nouns)
                links[i].append((h, "2<"))
                links[h].append((i, "2>"))
            src = [[*w, tuple(links[i])] for i, w in enumerate(src)]
        if o["article"]:
            src = articles(src)
        for i, w in enumerate(src if o["carried"] else ()):
            if w[0] in nouns and nouns[w[0]] in tgt:
                at = tgt.index(nouns[w[0]])
                if stray.random() < o["carried"]:
                    src, tgt = [*src, ["a1", "c", "", w[3], w[4], (), -1]], [*tgt[:at], truth_pieces["a1"] + tgt[at], *tgt[at + 1:]]
                if stray.random() < o["carried"] / 2:
                    x = stray.choice(("p0", "p1", "p2"))
                    src, tgt = [*src, [x, "P", "pron:s", w[3], w[4], (), -1]], [*tgt[:at], tgt[at] + truth_pieces[x], *tgt[at + 1:]]
        if tgt:
            verses.append({"id": f"{k}", "src": [tuple(w) for w in src], "tgt": tgt, **({"marks": marks_here} if marks_here else {}), **({"forms": forms_here} if o["told"] else {})})
    truth = {"rows": {**nouns, **verbs, **small, **adjs}, "between": between, "mark": mark, "person": person, "helpers": helpers, "pronouns": said_persons, "tense words": said_tense, "case words": said_case, "objects": said_objects, "carried": {x: ("front:" if x == "a1" else "end:") + w for x, w in truth_pieces.items()}, **{k: o[k] for k in ("of", "order", "owner_first")}, "person_side": o["person"], "group": {f"{x}|{n}": group(x, n) for x in of_noun for n in ("s", "p")[:2 if o["plural"] else 1]}, "marks": {p: t for p, t in marks.items() if p in o["agree"]}}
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
    return [{"id": v["id"], "src": verses[other[i]]["src"], "tgt": v["tgt"], **({"forms": verses[other[i]]["forms"]} if "forms" in v else {})} for i, v in enumerate(verses)]
