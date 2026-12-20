# SPDX-License-Identifier: MIT
"""The two Hebrew New Testaments of hebrew-greek-cf as one table each, a row a word part, for loop/glass.py (CC BY-SA 4.0, and so is what is built here).

    python -m lashon.trees hebrew-nt SOURCE_FOLDER OUT_FOLDER
Columns: id, verse, lexeme, class and marks by the numbers of numbers.py, form (the Hebrew verb form), clause, head (an id), rel (the source's relation), name
(1: a proper name), other (the words of the other source language it renders, by dictionary number and id). Heads, relations and part of the marks were read by a model there."""
import collections
import json
from pathlib import Path

from . import hebrew, numbers as N, tf

EDITIONS = {"salkinson": "heb_scg", "delitzsch": "heb_mod"}
COLUMNS = ("id", "verse", "lexeme", "class", "person", "number", "gender", "state", "stem", "form", "clause", "head", "rel", "name", "other")


def tables(folder) -> dict:
    """{edition: [row]}"""
    folder = Path(folder)
    f = lambda name: tf.node_feature(folder, name)
    spans, names = tf.slots(folder), f("name")
    ends = {v: (spans[n][0], spans[n][-1]) for n, v in names.items() if v in EDITIONS and n in spans}
    low, high = min(a for a, _ in ends.values()), max(b for _, b in ends.values())
    key, pos, lexeme, strong, lemma, form, rel, definite = (f(x) for x in ("hkey", "pos", "hna_lexeme", "strong", "lemma", "hna_form", "hna_rel", "hna_definite"))
    marks = {m: f(m) for m in ("number", "gender", "state", "stem")} | {"person": f("hna_person")}
    tables_ = {**hebrew.MARKS}
    head = {a: b for a, b, _ in tf.edge_feature(folder, "hna_head")}
    kind = [line.split("\t") for line in tf._body(folder / "otype.tf") if "\t" in line]
    at, clauses = 1, None
    for nodes, what in sorted(((int(n.split("-")[-1]), k) for n, k in kind)):
        if what == "clause":
            clauses = range(at, nodes + 1)
        at = nodes + 1
    clause = {w: n for n in clauses if n in spans and low <= spans[n][0] <= high for w in spans[n]}
    other = collections.defaultdict(list)
    for e in EDITIONS.values():
        for a, b, _ in tf.edge_feature(folder, e, values=True):
            other[b].append((strong.get(a, ""), a))
    mid, out = f("mid"), {}
    for edition, (a, b) in ends.items():
        out[edition] = rows = []
        for w in range(a, b + 1):
            c = hebrew.WORD.get(pos.get(w, ""), 90)
            book, verse = key[w].split(" ")[1:3]
            row = {"id": w, "verse": f"{book} {verse}", "lexeme": lexeme.get(w) or f"hbo:~{lemma.get(w, '')}", "class": 11 if c == 10 and definite.get(w) == "name" else c,
                   "form": form.get(w, ""), "clause": clause.get(w, 0), "head": head.get(w, 0), "rel": rel.get(w, ""), "name": int(definite.get(w) == "name" and c == 10),
                   "other": " ".join(f"{s.lstrip('0')}:{mid.get(n, n)}" for s, n in other.get(w, ()))}
            for m, t in tables_.items():
                v = marks[m].get(w, "")
                row[m] = N.number(t, hebrew.NAMES.get(v, v))
            rows.append(row)
    return out


BOOKS = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()


def key_of(hkey: str) -> str:
    """'heb_mod 1CO 1:1 1.1' -> 'mod:460010010012': edition, book (40 to 66), chapter, verse, word, part of the word from 1."""
    edition, book, verse, word = hkey.split(" ")
    (c, v), (w, p) = verse.split(":"), word.split(".")
    return f"{edition.removeprefix('heb_')}:{BOOKS.index(book) + 40}{int(c):03}{int(v):03}{int(w):03}{int(p) + 1}"


def index(source, out) -> dict:
    """The index of an alignment file for each of the two texts, in the shape of part-alignments: OUT/_index-heb_scg/<BOOK>.json and <BOOK>_units.json. A unit is a whole
    word part here: the source cuts off what is joined to a word, not its ending. `ids`: {id of the tables: key}, for whoever reads the tables."""
    out, source = Path(out), Path(source) / "tf"
    if out.exists():
        raise SystemExit(f"{out} is there: take a new folder")
    said, hkey, made = tf.node_feature(source, "text"), tf.node_feature(source, "hkey"), {}
    for edition, rows in tables(source).items():
        short, books, units = EDITIONS[edition], collections.defaultdict(dict), collections.defaultdict(dict)
        for r in rows:
            book = r["verse"].split()[0]
            entry = books[book].setdefault(r["verse"], {"tokens": [], "unit_token": []})
            entry["unit_token"].append(len(entry["tokens"]))
            entry["tokens"].append([key_of(hkey[r["id"]]), r["lexeme"], int(r["class"] in (10, 11, 13, 20, 30)), len(entry["tokens"])])
            units[book].setdefault(r["verse"], []).append(["whole", said.get(r["id"], "")])
        to = out / f"_index-{short}"
        to.mkdir(parents=True)
        for book in books:
            for name, what in ((f"{book}.json", books[book]), (f"{book}_units.json", units[book])):
                (to / name).write_text(json.dumps(what, ensure_ascii=False), encoding="utf-8")
        (to / "ids.json").write_text(json.dumps({r["id"]: key_of(hkey[r["id"]]) for r in rows}), encoding="utf-8")
        made[short] = len(rows)
    return made


def write(source, out) -> dict:
    out = Path(out)
    if out.exists():
        raise SystemExit(f"{out} is there: take a new folder")
    got = tables(Path(source) / "tf")
    out.mkdir(parents=True)
    for edition, rows in got.items():
        with open(out / f"{edition}.tsv", "w", encoding="utf-8") as f:
            f.write("\t".join(COLUMNS) + "\n")
            f.writelines("\t".join(str(r[c]) for c in COLUMNS) + "\n" for r in rows)
    return {e: len(rows) for e, rows in got.items()}
