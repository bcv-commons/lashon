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
from pathlib import Path

WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")
APOSTROPHES = str.maketrans({chr(n): "'" for n in (0x2018, 0x2019, 0x201B, 0x02BB, 0x02BC, 0x02BD, 0x00B4, 0x0060, 0x2032)})
ROLES = {"s": "S", "o": "O", "o2": "O", "io": "I", "adv": "A", "p": "N"}
PERSON, NUMBER = {"first": "1", "second": "2", "third": "3"}, {"singular": "s", "plural": "p"}


def chapters(config) -> tuple:
    """(chapters the loop reads, chapters left out for the measurement). The same for every start of one configuration."""
    never = {c.replace(" ", ".") for c in config["unread"]}
    with open(config["split"], encoding="utf-8") as f:
        mine = sorted(r["key"] for r in csv.DictReader(f, delimiter="\t") if r["deal_D"] in ("A", "B") and r["key"].split(".")[0] in config["books"] and r["key"] not in never)
    out = {c for c in mine if int(hashlib.sha256(f"{config['name']} left out {c}".encode()).hexdigest(), 16) % 10 == 0}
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
    return out


def kinds(config) -> dict:
    """{source word: name | noun | verb | other}, from the source side alone; a source word of several classes goes with the most frequent."""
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
    which, db = kinds(config), sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True)
    return {x: lemma for x, lemma in db.execute("select lexeme, min(lemma) from spine_words where lexeme like 'grc:%' group by lexeme") if which.get(x) == "name" and lemma}


def text(config, wanted) -> dict:
    """{'MAT 1:1': [word]} of these chapters only, lower case, apostrophes inside words kept."""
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
                out[f"{book} {ch}:{vs}"] = [m.group().lower() for m in WORD.finditer(unicodedata.normalize("NFC", said).translate(APOSTROPHES))]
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
    """(verses for the loop, verses left out). Writes the ledger line first."""
    from lashon.ledger.run import log_run
    read, out = chapters(config)
    log_run(config["ledger"], config["material"], config["tag"], program, read + out, by="lashon.loop", plan=None, note=f"loop {config['name']}; {len(out)} chapters used only to measure the finished kit")
    trees, said = source(config), text(config, read + out)
    left = set(out)
    both = [{"id": v, "src": trees[v], "tgt": said[v]} for v in sorted(said) if trees.get(v) and said[v]]
    inside = lambda v: v["id"].rsplit(":", 1)[0].replace(" ", ".") in left
    read, held = [v for v in both if not inside(v)], [v for v in both if inside(v)]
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
    return read, held
