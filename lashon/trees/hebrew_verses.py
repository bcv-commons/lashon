# SPDX-License-Identifier: MIT
"""The Tanakh as source verses for the loop, from the numbered Hebrew tree (hebrew.py): one file, no language's text in it.

    python -m lashon.trees hebrew-verses TREE_FOLDER SOURCE_FOLDER OUT.json [GREEK_CARRIED.parquet]
SOURCE_FOLDER is the Hebrew-Greek corpus the tree was built from. A Hebrew word stands under the number of the Greek word that renders it in the Septuagint (its own sure
link, else the word's most frequent one), so that a kit of the New Testament can go on with it; a word without one stands under its own number (hbo:). With the last file
each verb also has its tense, mood and voice and each noun its case, as the Septuagint says them (CC BY-SA 4.0, and so is what is written here).
Written: {"verses": {verse: [source word]}, "keys": {verse: [id of each word]}, "marks": {verse: [[kind, value, place]]}}; verses by the English numbering."""
from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

from . import tf

PERSON = {1: "grc:1473", 2: "grc:4771", 3: "grc:846"}
NOUNS, CLAUSE = (10, 11, 12), 200


def numbers_of(source, words) -> dict:
    """{position: the Greek number the word stands under}"""
    strong, own, often = tf.node_feature(source, "strong"), {}, collections.defaultdict(collections.Counter)
    same = {w["position"]: (w["lexeme"], w["sub"]) for w in words}
    for a, b, how in tf.edge_feature(source, "lxx", values=True):
        if how == "sure" and a in same and strong.get(b, "").isdigit():
            own.setdefault(a, f"grc:{int(strong[b])}")
            often[same[a]][f"grc:{int(strong[b])}"] += 1
    return {p: own.get(p) or (often[k].most_common(1)[0][0] if often.get(k) else f"hbo:{k[0]}") for p, k in same.items()}


def build(tree, source, carried=None) -> dict:
    from lashon.loop import real as T
    tree, source = Path(tree), Path(source) / "tf"
    read = lambda f: [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(tree / f, encoding="utf-8"), delimiter="\t")]
    words, groups = read("words.tsv"), {g["id"]: g for g in read("groups.tsv")}
    spans, verse = tf.slots(source), {}
    for n, v in tf.node_feature(source, "lay_verse_ref_en").items():
        if n in spans and spans[n][0] <= len(words):
            verse.update(dict.fromkeys(spans[n], v))
    command = {w for n, v in tf.node_feature(source, "cx_mood").items() if v == "directive" and n in spans for w in spans[n]}
    number, links = numbers_of(source, words), T.named_links(tree)
    kind, owned = {w["id"]: w["class"] for w in words}, {}
    for one, me in [(g, g["head"]) for g in groups.values()] + [(w, w["id"]) for w in words]:
        if one["relation"] == 1 and one["parent"] in groups and kind.get(groups[one["parent"]]["head"]) in NOUNS:
            owned.setdefault(me, groups[one["parent"]]["head"])
    by = collections.defaultdict(list)
    for w in words:
        by[verse[w["position"]]].append(w)
    out = {"verses": {}, "keys": {}, "marks": {}}
    for v, ws in by.items():
        here, owners = {w["id"]: n for n, w in enumerate(ws)}, collections.defaultdict(list)
        for w in ws:
            if owned.get(w["id"]) in here and owned[w["id"]] != w["id"]:
                owners[owned[w["id"]]].append(here[w["id"]])
        out["verses"][v] = [source_word(w, here, owners, owned, groups, number, command, links, T) for w in ws]
        out["keys"][v] = [w["id"] for w in ws]
    if carried:
        out["marks"] = marks(by, out["verses"], carried)
    return out


def source_word(w, here, owners, owned, groups, number, command, links, T) -> tuple:
    i, child = w["parent"], None
    while i and groups[i]["class"] != CLAUSE:
        child, i = i, groups[i]["parent"]
    role = (groups[child]["role"] if child else w["role"]) if i else 0
    mine = here.get(owned.get(w["id"]), -1)
    mine = -1 if mine == here[w["id"]] else mine
    k, many, clause = w["class"], {1: "s", 2: "p"}.get(w["number"], "p" if w["number"] else ""), f"cl{i}" if i else "-"
    lexeme = PERSON[w["person"]] if k == 12 and w["person"] else number[w["position"]]
    cat, cell = "c", ""
    if k == 20:
        cat = "V" if w["person"] else "W"
        cell = f"{w['person']}{many}" + ("!" if w["person"] == 2 and w["position"] in command else "") if w["person"] else "participle" if w["gender"] else "infinitive"
    elif k in (10, 11, 30, 13, 12):
        cat = "P" if k == 12 and mine >= 0 else "G" if mine >= 0 and k in (10, 11) else "J" if k in (30, 13) else T.ROLES.get(T.TREE_ROLES.get(role, ""), "N")
        cell = f"n:{many}:{'owner' if mine >= 0 else 'owned' if owners[w['id']] else ''}" if k in (10, 11) else f"{ {30: 'adj', 13: 'num', 12: 'pron'}[k]}:{many}"
    near = tuple(sorted((here[d], n) for d, n in links.get(w["id"], {}).items() if d in here))
    return lexeme, cat, cell, clause, f"{clause} {child}" if i and child else f"{clause} {-w['id']}" if i else f"{clause} -", tuple(owners[w["id"]]), mine, near


def marks(by, verses, carried) -> dict:
    """{verse: [(kind, value, place)]} in the shape of real.marks_of."""
    import pyarrow.parquet as pq
    said, out = {int("".join(c for c in r["macula_id"] if c.isdigit())): r for r in pq.read_table(carried).to_pylist()}, {}
    for v, ws in by.items():
        rows, got, done = verses[v], [], set()
        led = {r[4] for r, w in zip(rows, ws) if w["class"] == 50}          # parts with a preposition say their case by it
        for i, (w, r) in enumerate(zip(ws, rows)):
            g = said.get(w["id"])
            if not g:
                continue
            if w["class"] == 20 and g["grc_mood"]:
                value = g["grc_tense"] if g["grc_mood"] == "indicative" else g["grc_mood"]
                got += [("tense", value, i)] * bool(value) + [("voice", "passive", i)] * (g["grc_voice"] == "passive")
            case = g["grc_case"]
            if case and case not in ("nominative", "vocative") and r[1] in ("O", "I", "A", "N") and r[4] not in led | done:
                done.add(r[4])
                got.append(("case", case, i))
        out[v] = got
    return out


def write(tree, source, to, carried=None) -> dict:
    if Path(to).exists():
        raise SystemExit(f"{to} is there: take a new name")
    got = build(tree, source, carried)
    Path(to).write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
    return {k: len(v) for k, v in got.items()}
