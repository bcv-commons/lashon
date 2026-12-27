# SPDX-License-Identifier: MIT
"""A real text for the loop: the Greek New Testament's trees and one edition, chapters chosen by the configuration.

Paths come from the configuration file. Of the table of noun pairs only `head` and `dependent` are read, never `relation`.
A read is entered in the ledger before a verse is opened; unread chapters named there are refused, whatever the split says.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import re
import sqlite3
import unicodedata
from functools import lru_cache
from pathlib import Path

from . import glass, model as M, persons

MARKS = "".join(c for c in map(chr, range(0x300, 0x10000)) if unicodedata.category(c) in ("Mn", "Mc")) + "\u200c\u200d"      # vowel signs and the like belong to their word
WORD = re.compile(rf"[^\W\d_](?:[^\W\d_]|[{MARKS}])*(?:'[^\W\d_](?:[^\W\d_]|[{MARKS}])*)*")
APOSTROPHES = str.maketrans({chr(n): "'" for n in (0x2018, 0x2019, 0x201B, 0x02BB, 0x02BC, 0x02BD, 0x00B4, 0x0060, 0x2032)})
ROLES = {"s": "S", "o": "O", "o2": "O", "io": "I", "adv": "A", "p": "N"}
PERSONAL = {"grc:1473": "1", "grc:4771": "2", "grc:846": "3"}          # I, you, he / she / it
PREPOSITION = ("prep", "preposition", "adp")
PERSON, NUMBER = {"first": "1", "second": "2", "third": "3"}, {"singular": "s", "plural": "p"}


def chapters(config) -> tuple:
    """(chapters the loop reads, chapters left out for the measurement). The same for every start of one configuration.
    With `all_chapters` no chapter stays closed: every one is read or, with `fold`, stands in the fifth that is only measured on."""
    never, every = {c.replace(" ", ".") for c in config["unread"]}, bool(config.get("all_chapters"))
    if every and never:
        raise SystemExit("all_chapters: true beside a list of chapters that must stay unread")
    with open(config["split"], encoding="utf-8") as f:
        mine = sorted(r["key"] for r in csv.DictReader(f, delimiter="\t") if (every or r["deal_D"] in ("A", "B")) and r["key"].split(".")[0] in config["books"] and r["key"] not in never)
    out = set() if every else {c for c in mine if int(hashlib.sha256(f"{config['name']} left out {c}".encode()).hexdigest(), 16) % 10 == 0}
    if config.get("fold"):      # for choosing between ways of working: a fifth (1 to 5) of the loop's own chapters stands in for those left out, which are not read at all
        own = [c for c in mine if c not in out]
        fifth = {c for c in own if int(hashlib.sha256(f"{config['name']} fold {c}".encode()).hexdigest(), 16) % 5 == config["fold"] - 1}
        return [c for c in own if c not in fifth], sorted(fifth)
    return [c for c in mine if c not in out and c.split(".")[0] in config.get("loop_books", config["books"])], sorted(out)      # loop_books: to learn from less, measured on the same chapters


def source(config) -> dict:
    """{'MAT 1:1': [source word]} in the shape model.py reads."""
    import pyarrow.parquet as pq
    folder = Path(config["trees"])
    bare = lambda i: re.sub(r"^\D*", "", i.split(":")[-1])
    of_class = {bare(r["word"]): r for r in pq.read_table(folder / "words.parquet").to_pylist()}
    db = sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    words, at = [], {}
    for r in db.execute("select book, chapter, verse, key, lexeme, person, number, case_ from spine_words where lexeme like 'grc:%' order by key"):
        key = bare(r["key"])
        at[key] = len(words)
        words.append({**dict(r), "tab": of_class.get(key, {}), "size": 1 << 30, "clause": None, "part": None, "role": None, "owners": [], "owned": -1})
    for r in pq.read_table(folder / "constituents.parquet", columns=["clause", "ord", "role", "first", "last"]).to_pylist():
        a, b = at.get(bare(r["first"])), at.get(bare(r["last"]))
        if a is not None and b is not None:
            for i in range(a, b + 1):
                if b - a < words[i]["size"]:
                    words[i].update(size=b - a, clause=r["clause"], part=f"{r['clause']} {r['ord']}", role=r["role"])
    for r in pq.read_table(config["pairs"], columns=["head", "dependent"]).to_pylist():
        h, d = at.get(bare(r["head"])), at.get(bare(r["dependent"]))
        if h is not None and d is not None and h != d and words[d]["owned"] < 0:
            words[d]["owned"] = h
            words[h]["owners"].append(d)
    verses = collections.defaultdict(list)
    for i, w in enumerate(words):
        verses[f"{w['book']} {w['chapter']}:{w['verse']}"].append(i)
    out = {}
    for v, places in verses.items():
        here, row, clause = {i: n for n, i in enumerate(places)}, [], None
        for i in reversed(places):      # a joining word outside every part goes with the clause that follows it
            clause = words[i]["clause"] or clause
            words[i]["clause"] = clause
        for i in places:
            w = words[i]
            kind, owned = w["tab"].get("class"), here.get(w["owned"], -1)
            owners = tuple(here[j] for j in w["owners"] if j in here)
            number = NUMBER.get(w["number"], "")
            if kind == "verb":
                mood = w["tab"].get("grc_mood")
                cell = mood if mood in ("participle", "infinitive") else PERSON.get(w["person"], "") + number + ("!" if mood == "imperative" else "")
                cat = "V" if mood not in ("participle", "infinitive") else "W"
            elif kind in ("noun", "adj", "num", "pron"):
                cat = "P" if kind == "pron" and w["case_"] == "genitive" else "G" if owned >= 0 and kind == "noun" else "J" if kind in ("adj", "num") else ROLES.get(w["role"], "N")
                cell = f"n:{number}:{'owner' if owned >= 0 else 'owned' if owners else ''}" if kind == "noun" else f"{kind}:{number}"
            else:
                cat, cell = "c", ""
            row.append((w["lexeme"], cat, cell, w["clause"] or "-", w["part"] or f"{w['clause']} -", owners, owned))
        out[v] = row
    if config.get("links"):         # the named links of a numbered tree beside this reader's own clauses, parts and owners
        out = with_links(out, {v: [int(bare(words[i]["key"])) for i in places] for v, places in verses.items()}, laid_over(named_links(config["links"], tuple(config.get("link_names", (2, 3, 4, 6, 7)))), config.get("layers", ())))
    return out


BOOKS = ("MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV").split()
TREE_ROLES = {2: "s", 3: "o", 4: "o2", 5: "io", 6: "p", 7: "adv"}
TREE_PERSON, TREE_NUMBER = {1: "1", 2: "2", 3: "3"}, {1: "s", 2: "p"}


def _above(i, groups):
    i = groups[i]["parent"]
    while i in groups:
        yield i
        i = groups[i]["parent"]


def source_numbered(config) -> dict:
    """{'MAT 1:1': [source word]} as `source` gives it, read from a numbered tree (python -m lashon.trees): the clause is the
    nearest clause above a word, the part is the clause part it stands in, with that part's role; a word owns the head of the
    group it stands under when its part has the relation "owner"."""
    import csv
    folder = Path(config["numbered"])
    read = lambda f: [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(folder / f), delimiter="\t")]
    words, groups = read("words.tsv"), {g["id"]: g for g in read("groups.tsv")}
    parent = lambda i: groups[i]["parent"] if i in groups else 0
    mood = {w["id"]: w["mood"] for w in words}
    if config.get("clauses") == "finite":       # a participle's or infinitive's clause is a part of the clause around it
        for g in groups.values():
            if g["class"] == 200 and mood.get(g["head"]) in (5, 6) and any(groups.get(i, {}).get("class") == 200 for i in _above(g["id"], groups)):
                g["class"] = 120
    out = collections.defaultdict(list)
    rows = {}
    for w in sorted(words, key=lambda w: w["id"]):
        i, part, clause = w["parent"], None, None
        child = None
        while i:                                    # climb to the nearest clause; the part is the child of that clause we came from
            if groups[i]["class"] == 200:
                clause, part = i, child
                break
            child, i = i, parent(i)
        if clause is not None and part is None:     # the word stands right under its clause
            part = -w["id"]
        role = w["role"] if part is not None and part < 0 else groups[part]["role"] if part else 0
        rows[w["id"]] = (w, clause, part, role)
    # owner: a part with relation 1 owns the head of the group above it
    owned, cls = {}, {w["id"]: w["class"] for w in words}
    nounish = lambda wid: cls.get(wid) in (10, 11, 12)     # the model links owners to nouns: "the least of these" stays out
    for gid, g in groups.items():
        if g["relation"] == 1 and g["parent"] in groups and nounish(groups[g["parent"]]["head"]):
            owned.setdefault(g["head"], groups[g["parent"]]["head"])
    for w in words:
        if w["relation"] == 1 and w["parent"] in groups and nounish(groups[w["parent"]]["head"]):
            owned.setdefault(w["id"], groups[w["parent"]]["head"])
    verse_of = lambda wid: f"{BOOKS[wid // 10 ** 9 - 40]} {wid // 10 ** 6 % 1000}:{wid // 10 ** 3 % 1000}"
    by_verse = collections.defaultdict(list)
    for wid in sorted(rows):
        by_verse[verse_of(wid)].append(wid)
    for v, ids in by_verse.items():
        here = {wid: n for n, wid in enumerate(ids)}
        owners = collections.defaultdict(list)
        for wid in ids:
            if owned.get(wid) in here:
                owners[owned[wid]].append(here[wid])
        clause = None
        for wid in reversed(ids):                   # a joining word outside every clause goes with the clause that follows it
            w, c, part, role = rows[wid]
            clause = c if c is not None else clause
            rows[wid] = (w, clause, part if c is not None else None, role)
        for wid in ids:
            w, c, part, role = rows[wid]
            kind, number = w["class"], TREE_NUMBER.get(w["number"], "")
            mine = here.get(owned.get(wid), -1)
            if kind == 20:
                cell = "participle" if w["mood"] == 6 else "infinitive" if w["mood"] == 5 else TREE_PERSON.get(w["person"], "") + number + ("!" if w["mood"] == 4 else "")
                cat = "W" if w["mood"] in (5, 6) else "V"
            elif kind in (10, 11, 30, 13, 12):
                cat = "P" if kind == 12 and w["case"] == 2 else "G" if mine >= 0 and kind in (10, 11) else "J" if kind in (30, 13) else ROLES.get(TREE_ROLES.get(role, ""), "N")
                cell = f"n:{number}:{'owner' if mine >= 0 else 'owned' if owners[wid] else ''}" if kind in (10, 11) else f"{ {30: 'adj', 13: 'num', 12: 'pron'}[kind]}:{number}"
            else:
                cat, cell = "c", ""
            name = f"cl{c}" if c is not None else "-"
            out[v].append((f"grc:{w['lexeme']}", cat, cell, name, f"{name} {part}" if part is not None else f"{name} -", tuple(owners[wid]), mine))
    return dict(out)


def named_links(folder, only=(2, 3, 4, 6, 7)) -> dict:
    """{word: {word: name}} from a numbered tree, both ways: "2>" from a noun to the describing word that hangs on it, "2<" back.
    The word a group hangs with is its head; a pair keeps the first name it gets."""
    import csv
    read = lambda f: [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(Path(folder) / f, encoding="utf-8"), delimiter="\t")]
    groups, out = {g["id"]: g for g in read("groups.tsv")}, collections.defaultdict(dict)
    hang = [(w["id"], w) for w in read("words.tsv")] + [(g["head"], g) for g in groups.values()]
    for d, one in hang:
        if one["relation"] in only and one["parent"] in groups:
            h = groups[one["parent"]]["head"]
            if h and d and h != d and h not in out[d]:
                out[h][d], out[d][h] = f"{one['relation']}>", f"{one['relation']}<"
    return out


def laid_over(links, layers) -> dict:
    """The named links with those of layers (folders beside the tree, each under its own licence). A pair that has a name keeps it.
    A layer holds clauses.tsv (word, other, kind): the main words of two joined clauses, named "c1>" and "c1<" by the kind; and
    links.tsv (word, head, kind), read only where the layer is given as [folder, "links"]: "l2>" and so on."""
    import csv
    for layer in layers:
        folder, files = (layer, ["clauses"]) if isinstance(layer, str) else (layer[0], layer[1:])
        for name in files:
            for r in csv.DictReader(open(Path(folder) / f"{name}.tsv", encoding="utf-8"), delimiter="\t"):
                d, h = int(r["word"]), int(r["head" if name == "links" else "other"])
                if h not in links[d]:
                    links[h][d], links[d][h] = f"{name[0]}{r['kind']}>", f"{name[0]}{r['kind']}<"
    return links


def with_links(trees, places, links) -> dict:
    """Source verses with named links added. `places`: {verse: the words' numbers in order}."""
    out = {}
    for v, row in trees.items():
        here = {wid: n for n, wid in enumerate(places[v])}
        out[v] = [(*w[:7], tuple(sorted((here[d], name) for d, name in links.get(wid, {}).items() if d in here))) for w, wid in zip(row, places[v])]
    return out


def kinds(config) -> dict:
    """{source word: name | noun | verb | other}, from the source side alone; a source word of several classes goes with the most frequent."""
    if config.get("glass"):
        return glass.kinds(config)
    import pyarrow.parquet as pq
    bare = lambda i: re.sub(r"^\D*", "", i.split(":")[-1])
    of_class = {bare(r["word"]): r["class"] for r in pq.read_table(Path(config["trees"]) / "words.parquet", columns=["word", "class"]).to_pylist()}
    db, seen = sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True), collections.defaultdict(collections.Counter)
    for key, lexeme, lemma in db.execute("select key, lexeme, lemma from spine_words where lexeme like 'grc:%'"):
        c = of_class.get(bare(key))
        seen[lexeme]["name" if c in ("noun", "adj") and (lemma or " ")[0].isupper() else c if c in ("noun", "verb") else "other"] += 1
    return {x: max(t, key=lambda k: (t[k], k)) for x, t in seen.items()}


def names(config) -> dict:
    """{source name: its dictionary form}"""
    if config.get("glass"):
        first = names({k: v for k, v in config.items() if k != "glass"})
        return glass.names(config, {x.split(":")[1]: lemma for x, lemma in first.items()})
    which, db = kinds(config), sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True)
    return {x: lemma for x, lemma in db.execute("select lexeme, min(lemma) from spine_words where lexeme like 'grc:%' group by lexeme") if which.get(x) == "name" and lemma}


def words(said: str, marks=None, apart=None) -> list:
    """The words of a verse, lower case. marks = "drop": without the signs written above or below a letter, for an edition that
    writes what most of its language leaves out (vowel points)."""
    said = unicodedata.normalize("NFC", said).translate(APOSTROPHES)
    if marks == "drop":
        said = unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", said) if unicodedata.category(c) != "Mn"))
    if apart:                           # marks set apart (apart.py): read without them; the text pays for putting them back
        said = unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", said) if c not in apart))
    return [m.group().lower() for m in WORD.finditer(said)]


def text(config, wanted) -> dict:
    """{'MAT 1:1': [word]} of these chapters only, lower case, apostrophes inside words kept; with `marks: drop` without the signs
    written above or below a letter."""
    from lashon.base import usj_source as U
    out, wanted = {}, set(wanted)
    if wanted & {c.replace(" ", ".") for c in config["unread"]}:
        raise SystemExit("refused: a chapter that must stay unread")
    for book in sorted({c.split(".")[0] for c in wanted}):
        path = next(Path(config["text"]).glob(f"*-{book}.json"))
        with open("/dev/null", "w") as quiet:
            verses = U.read_verses(path, warn=quiet)
        for (ch, vs), said in verses.items():
            if f"{book}.{ch}" in wanted:
                out[f"{book} {ch}:{vs}"] = words(said, config.get("marks"), config.get("apart"))
    return out


def joined(texts, least: int = 10, known: float = .5) -> set:
    """The small words written together with the next one by an apostrophe (n', olw'): pieces that stand before many different rests,
    most of which are found elsewhere without them. An apostrophe inside a word (ng'ombe) leaves rests that are no words."""
    words = {w for t in texts for w in t}
    rests = collections.defaultdict(set)
    for w in words:
        while "'" in w[1:-1]:
            front, w = w.split("'", 1)
            rests[front + "'"].add(w)
    alone = lambda w, front: w in words or any(w in t for f, t in rests.items() if f != front)
    return {f for f, t in rests.items() if len(t) >= least and sum(alone(w, f) for w in t) >= known * len(t)}


def parted(words, small) -> list:
    out = []
    for w in words:
        while "'" in w[1:-1] and w[:w.index("'") + 1] in small:
            k = w.index("'") + 1
            out.append(w[:k])
            w = w[k:]
        out.append(w)
    return out


def fronts(texts, least: int = 30, known: float = .45, longest: int = 3) -> set:
    """Small words written onto the front of the next one without a mark (Arabic "and", "the"): pieces of up to `longest` letters that
    stand before at least `least` different rests, of which at least `known` are found as words alone. A piece that begins with a
    shorter piece is left to that one (wal = w + al)."""
    words = {w for t in texts for w in t}
    rests = collections.defaultdict(set)
    for w in words:
        for k in range(1, longest + 1):
            if len(w) >= k + 2:
                rests[w[:k]].add(w[k:])
    found = {p for p, r in rests.items() if len(r) >= least and sum(x in words for x in r) >= known * len(r)}
    return {p for p in found if not any(p[:k] in found for k in range(1, len(p)))}


def parted_front(words, pieces, alone) -> list:
    """Each word parted into pieces and a rest, where the rest is a word found alone (or parts so in turn)."""
    def split(w):
        for k in sorted({len(p) for p in pieces}):
            if w[:k] in pieces and len(w) - k >= 2:
                rest = split(w[k:])
                if rest:
                    return [w[:k], *rest]
        return [w] if w in alone else None
    return [x for w in words for x in (split(w) or [w])]


def whole_forms(texts, small, most: float = .15, cover: float = .7) -> tuple:
    """({w': wa}, the letter that drops, the letters it drops before, how often it stays there) from parted texts. The one letter is
    looked for with which the small words are found as whole words too, and hardly ever where the short form stands; it has to
    explain most of them. ({}, "", set(), 0): there is none."""
    count, follows = collections.Counter(w for t in texts for w in t), collections.defaultdict(collections.Counter)
    for t in texts:
        for a, b in zip(t, t[1:]):
            follows[a][b[0]] += 1
    before = {c for w in small for c in follows[w]}
    stays = lambda w: sum(n for c, n in follows[w].items() if c in before)
    best = (0, 0, "")
    for letter in sorted({w[-1] for w in count if w[:-1] + "'" in small}):
        good = [w for w in small if count[w[:-1] + letter] and stays(w[:-1] + letter) <= most * max(count[w[:-1] + letter], 10)]
        best = max(best, (len(good), -sum(stays(w[:-1] + letter) for w in small), letter))
    if best[0] < cover * len(small) or not small:
        return {}, "", set(), 0
    return {w: w[:-1] + best[2] for w in small}, best[2], before, -best[1]


def load(config, program) -> tuple:
    """(verses for the loop, verses left out). Writes the ledger line first. `silent`: what the source says inside its words as source words of their own (persons.py): any of persons, tense, voice, case. `told: true`: each verb with its tense noted beside it. `held: true`: a word for the tense does not take the place of its verb."""
    got = _load(config, program)
    kinds = tuple(config.get("silent") or (("persons",) if config.get("persons") else ()))
    if set(kinds) - set(persons.KINDS):
        raise SystemExit(f"silent words: only {', '.join(persons.KINDS)}")
    marks = marks_of(config, {v["id"]: v["src"] for part in got for v in part}) if set(kinds) - {"persons"} else None
    got = tuple(persons.with_silent(part, kinds, marks, bool(config.get("held"))) for part in got) if kinds else got
    if not config.get("told"):
        return got
    marks = marks or marks_of(config, {v["id"]: v["src"] for part in got for v in part})
    return tuple([with_told(v, {i: value for kind, value, i in marks.get(v["id"], ()) if kind == "tense"}) for v in part] for part in got)


def with_told(v, tense: dict) -> dict:
    """The verse with the tense or mood of each verb {place: its name} noted beside the word (model.TOLD)."""
    return {**v, "src": [(*w[:M.NAMED], w[M.NAMED] if len(w) > M.NAMED else (), tense[i]) if i in tense and M.family(w[M.CELL]) == "v" else w for i, w in enumerate(v["src"])]}


def with_forms(config, *parts) -> tuple:
    """Each verse with "forms": {place of a verb: its tense, its voice, the person of its object}, for the rules on verb forms (sights.py)."""
    marks = marks_of(config, {v["id"]: v["src"] for part in parts for v in part})
    out = []
    for part in parts:
        out.append([])
        for v in part:
            forms = collections.defaultdict(dict)
            for kind, value, i in marks.get(v["id"], ()):
                if kind != "case":
                    forms[i][kind] = value
            for i, told in forms.items():                   # whom the verb is done to: the one object or receiver of its clause that is a pronoun, if there is just one
                them = [w for w in v["src"] if w[3] == v["src"][i][3] and w[1] in ("O", "I") and w[2] in ("pron:s", "pron:p") and w[0] in PERSONAL]
                if len(them) == 1:
                    told["object"] = PERSONAL[them[0][0]] + them[0][2][-1]
            out[-1].append({**v, "forms": dict(forms)})
    return tuple(out)


def marks_of(config, verses) -> dict:
    """{verse: [(kind, value, place)]}: tense, voice and case of the source's words, from its own form marks. The mood stands for the tense where a verb
    states nothing (a command, a wish, a participle). A case counts once for each clause part that has no preposition, at its first noun or pronoun that is no owner."""
    if config.get("glass"):
        return glass.marks_of(config, verses)
    if config.get("tanakh"):
        more = _tanakh(config["tanakh"]["table"])["marks"]
        return {**marks_of({k: v for k, v in config.items() if k != "tanakh"}, {v: ws for v, ws in verses.items() if v not in more}), **{v: more[v] for v in verses if v in more}}
    import pyarrow.parquet as pq
    db, out, at = sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True), collections.defaultdict(list), collections.Counter()
    bare, done = lambda i: re.sub(r"^\D*", "", i.split(":")[-1]), set()
    before_a_noun = {bare(r["word"]) for r in pq.read_table(Path(config["trees"]) / "words.parquet", columns=["word", "class"]).to_pylist() if r["class"] in PREPOSITION}
    preposed = collections.defaultdict(set)
    rows = db.execute("select book, chapter, verse, tense, voice, mood, case_, key from spine_words where lexeme like 'grc:%' order by key").fetchall()
    for first in (True, False):
        at.clear()
        for book, chapter, verse, tense, voice, mood, case, key in rows:
            v = f"{book} {chapter}:{verse}"
            i, src = at[v], verses.get(v)
            at[v] += 1
            if src is None or i >= len(src):
                continue
            w = src[i]
            if first:
                if bare(key) in before_a_noun:
                    preposed[v].add(w[4])
                continue
            if mood:
                out[v].append(("tense", tense if mood == "indicative" else mood, i))
            if voice == "passive" and mood:
                out[v].append(("voice", "passive", i))
            if case and case not in ("nominative", "vocative") and w[1] in ("O", "I", "A", "N") and w[4] not in preposed[v] and (v, w[4]) not in done:
                done.add((v, w[4]))
                out[v].append(("case", case, i))
    return dict(out)


LONG, WIDE = 60, 120        # a verse of the Tanakh with more words, or with more source words, is not read


@lru_cache(maxsize=2)
def _tanakh(table) -> dict:
    import json
    deep = lambda x: tuple(deep(y) for y in x) if isinstance(x, list) else x
    with open(table, encoding="utf-8") as f:
        got = json.load(f)
    return {"verses": {v: [deep(w) for w in ws] for v, ws in got["verses"].items()}, "keys": got["keys"], "marks": {v: [tuple(m) for m in ms] for v, ms in got["marks"].items()}}


def tanakh_chapters(config) -> list:
    """The chapters of the Tanakh the language has and the loop may read: halves A and B of the split, without those kept for an exam (`left`: a table with book and chapter); all of them with `all_chapters`."""
    own, every = config["tanakh"], bool(config.get("all_chapters"))
    with open(own["left"], encoding="utf-8") as f:
        left = set() if every else {f"{r['book']}.{r['chapter']}" for r in csv.DictReader(f, delimiter="\t")}
    books = {v.split()[0] for v in _tanakh(own["table"])["verses"]}
    have = {b for b in own.get("books", books) if b in books and any(Path(config["text"]).glob(f"*-{b}.json"))}
    with open(config["split"], encoding="utf-8") as f:
        return sorted(r["key"] for r in csv.DictReader(f, delimiter="\t") if (every or r["deal_D"] in ("A", "B")) and r["key"].split(".")[0] in have and r["key"] not in left)


def tanakh(config, program, cut) -> list:
    """The verses of those chapters, with the Hebrew behind them (trees/hebrew_verses.py); `cut`: what parts a verse's words as those of the first source's text are parted."""
    from lashon.ledger.run import log_run
    want, src = tanakh_chapters(config), _tanakh(config["tanakh"]["table"])["verses"]
    if not want:
        return []
    log_run(config["ledger"], config["material"], config["tanakh"]["tag"], program, want, by="lashon.loop", plan=None, note=f"loop {config['name']}; the Tanakh beside the New Testament")
    said = {v: cut(t) for v, t in text(config, want).items()}
    return [{"id": v, "src": src[v], "tgt": said[v]} for v in sorted(said) if src.get(v) and said[v] and len(said[v]) < LONG and len(src[v]) < WIDE]


def _load(config, program) -> tuple:
    got, cut = _read(config, program)
    return (got[0] + tanakh(config, program, cut), got[1]) if config.get("tanakh") else got


def _read(config, program) -> tuple:
    from lashon.ledger.run import log_run
    read, out = chapters(config)
    log_run(config["ledger"], config["material"], config["tag"], program, read + out, by="lashon.loop", plan=None, note=f"loop {config['name']}; {len(out)} chapters used only to measure the finished kit")
    trees, said = (glass.source(config) if config.get("glass") else source_numbered(config) if config.get("numbered") else source(config)), text(config, read + out)
    left = set(out)
    both = [{"id": v, "src": trees[v], "tgt": said[v]} for v in sorted(said) if trees.get(v) and said[v]]
    inside = lambda v: v["id"].rsplit(":", 1)[0].replace(" ", ".") in left
    read, held = [v for v in both if not inside(v)], [v for v in both if inside(v)]
    if config.get("part") == "front":   # small words written onto the front of the next, learned from the text read
        pieces = fronts([v["tgt"] for v in read])
        alone = {w for v in read for w in v["tgt"]}
        for v in both:
            v["tgt"] = parted_front(v["tgt"], pieces, alone)
        print("parted at the front:", " ".join(sorted(pieces)) or "nothing", flush=True)
        return (read, held), lambda t: parted_front(t, pieces, alone)
    if config.get("part"):              # what is written together is learned from the text read, and parted in both
        small = joined([v["tgt"] for v in read])
        for v in both:
            v["tgt"] = parted(v["tgt"], small)
        print("parted:", " ".join(sorted(small)) or "nothing", flush=True)
        whole, letter, before, stays = whole_forms([v["tgt"] for v in read], small) if config["part"] == "whole" else ({}, "", set(), 0)
        if whole:
            for v in both:
                v["tgt"] = [whole.get(w, w) for w in v["tgt"]]
            print(f"sound : {letter} => - / _ {'|'.join(sorted(before))}   # written with an apostrophe; stays {stays} times", flush=True)
        return (read, held), lambda t: [whole.get(w, w) for w in parted(t, small)]
    return (read, held), list
