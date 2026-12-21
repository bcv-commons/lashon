# SPDX-License-Identifier: MIT
"""The full alignment file of a language: every word of the text and every part of the source with an answer (internal goal 2).

    python -m lashon.loop.links CONFIG.yaml INDEX_FOLDER OUT_FOLDER ISO EDITION
CONFIG is that of a finished stage (its result.json beside it). INDEX_FOLDER holds the numbered source parts as bcv-commons/part-alignments has them
(<BOOK>.json, <BOOK>_units.json). Written, without a word of any text: <iso[0]>/<iso>/<edition>/<BOOK>_<fp8>.json in the format part-alignments/0.1, and beside it
<BOOK>_<fp8>.answers.json, which says of every link where it comes from and how far it is to be trusted, and of every word without one why.

Where links come from: the aligner's first guess, steady in all its runs ("first"); the finished kit ("kit"); both ("both").
Marks: 3 sure (both say it), 2 likely (one says it and the other says nothing against it), 1 guess (the kit against the first guess, or a word for what stands inside a word).
Chapters kept unread are left out, and named in the manifest."""
from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

from lashon.base import usj_source as U

from . import anchors, fast, first, glass, model as M, persons, real as T, split

FORMAT = "part-alignments/0.1"
SURE, LIKELY, GUESS = 3, 2, 1
LINKED, GRAMMAR, OPEN = "l", "g", "o"           # of a word of the text: linked, the language's own grammar, not known
EDITION_NUMBERS = "_versification_eng.json"         # the Tanakh is read by the English numbering, the index goes by the Hebrew one
digits = lambda key: re.sub(r"\D", "", key.split(":")[-1].split("+")[0])


def letters(word) -> str:
    return "".join(x for x in unicodedata.normalize("NFKD", word.lower()) if unicodedata.category(x)[0] == "L")


def across(one, other):
    """{place in one: [places in other]} for two ways of cutting the same letters, or None where the letters differ."""
    a, b = [letters(w) for w in one], [letters(w) for w in other]
    if "".join(a) != "".join(b):
        return None
    owner, out, at = [j for j, w in enumerate(b) for _ in w], {}, 0
    for i, w in enumerate(a):
        out[i] = sorted(set(owner[at:at + len(w)]))
        at += len(w)
    return out


def span(places) -> str:
    """0-2 for a run, 1,4 for single places."""
    places = sorted(places)
    if len(places) > 1 and places[-1] - places[0] == len(places) - 1:
        return f"{places[0]}-{places[-1]}"
    return ",".join(map(str, places))


def hosts(src, kinds, marks) -> list:
    """Of the source words that stand for what is said inside a word (persons.py), in their order: the place of that word."""
    n = next((i for i, w in enumerate(src) if persons.silent(w[M.X])), len(src))
    own, out = src[:n], []
    if "persons" in kinds:
        told = {w[M.CLAUSE] for w in own if w[M.CAT] == "S"}
        out += [i for i, w in enumerate(own) if w[M.CAT] == "V" and w[M.CELL][:1] in ("1", "2", "3") and w[M.CLAUSE] not in told]
    out += [i for kind, _, i in marks if kind in kinds]
    if len(out) != len(src) - n:
        raise ValueError("the words for what is said inside a word do not fit their verse")
    return out


def join(first: set, kit: set, inside: set, carried: set, phrase: set = frozenset()) -> dict:
    """{(source place, word): (mark, path)}. `inside`: a word for the person, tense or case of a source word. `carried`: a source word said by a piece of another's word. `phrase`: a further word the kit has for a source word."""
    out, sources, words = {}, {i for i, _ in first}, {j for _, j in first}
    for link in first:
        out[link] = (SURE, "both") if link in kit else (LIKELY, "first")
    for i, j in kit - first:
        if i in sources and j in words:
            continue            # both have another partner in the first guess, which is right more often
        out[i, j] = (GUESS if i in sources or j in words else LIKELY, "kit")
    for link in carried - set(out):
        out[link] = (LIKELY, "kit")
    for link in phrase - set(out):
        out[link] = (GUESS, "phrase")           # until the marks of these have been measured
    for link in inside - set(out):
        out[link] = (GUESS, "inside")
    return out


def verse(src, tgt, steady: set, read: list, host: list) -> tuple:
    """({link: (mark, path)}, [answer for each word], [inside links])"""
    n = len(src) - len(host)
    kit, inside, carried, answer = set(), set(), set(), []
    for j, link in enumerate(read):
        answer.append(OPEN if link is None else GRAMMAR if not isinstance(link, tuple) else LINKED)
        if isinstance(link, tuple):
            (kit if link[0] < n else inside).add((link[0] if link[0] < n else host[link[0] - n], j))
            carried |= {(place, j) for place, _ in (link[5] if len(link) > 5 else ()) if place < n}
    phrase = set()
    for j, i in M.phrase_words(read).items():
        (phrase if i < n else inside).add((i if i < n else host[i - n], j))
    links = join(steady, kit, inside, carried, phrase)
    for _, j in links:
        answer[j] = LINKED
    return links, answer, inside


def readings(verses, state, base, seen, workers: int = 4) -> list:
    """What the kit says of each word of each verse: by the fast program where it is built, else by the reference; both give the same. `seen`: of the kit's own text."""
    if not fast.program():
        prices = M.Prices(state, seen=seen)
        return [M.encode(v, prices, base)[1] for v in verses]
    joined = bool(state.get("joined"))
    run = fast.Process([{**v, "groups": M.groups(v["src"]), **({"carried": M.carried(v["src"])} if joined else {})} for v in verses], base, 6, workers, joined)
    try:
        return run.links(state, seen)
    finally:
        run.close()


def units(entry) -> dict:
    """{token: ([its parts], the part that carries its meaning)}"""
    of = collections.defaultdict(list)
    for u, t in enumerate(entry["unit_token"]):
        of[t].append(u)
    return {t: (us, entry["tokens"][t][3]) for t, us in of.items()}


def build(config, state, steady, index, keys, more=None) -> tuple:
    """({book: {verse of the index: (links string, answers)}}, counts). `steady`: {verse id: {(source place, word)}}; `index`: {book: index}; `keys`: {verse id: [source key in the order of the loop's words]}.
    `more`: the same configuration with other verses to answer for (books of the Tanakh the kit was not learned from); prices stay those of the kit's own text."""
    with contextlib.redirect_stdout(io.StringIO()):
        verses, _ = T.load(config, __file__)
        asked = T.load(more, __file__)[0] if more else verses
    base, seen, kinds = M.Base(verses), M.occurrences(verses), tuple(config.get("silent") or ())
    if more:
        config, asked = more, [v for v in asked if v["id"].split()[0] not in config["books"]]
    marks = T.marks_of(config, {v["id"]: v["src"] for v in asked}) if kinds else {}
    raw, written = texts(config, asked)
    where = {digits(t[0]): (v, k) for b in index.values() for v, entry in b.items() for k, t in enumerate(entry["tokens"])}
    wide = 12 if more else 0         # keys of the Tanakh are numbers here, so that the 0 of 01 for the first book has to come back
    out, count, hold = collections.defaultdict(dict), collections.Counter(), {}
    for v, read in zip(asked, readings(asked, state, base, seen)):
        if v["id"].split()[0] not in index:
            continue            # a book of the Tanakh, read beside the New Testament: its file has another source (the Hebrew)
        places = across(written[v["id"]], U.tokenize(raw[v["id"]]))
        host = hosts(v["src"], kinds, marks.get(v["id"], ()))
        if places is None or len(keys[v["id"]]) != len(v["src"]) - len(host):
            count["verses left out"] += 1
            continue
        links, answer, inside = verse(v["src"], v["tgt"], steady.get(v["id"], set()), read, host)
        rows, told = collections.defaultdict(lambda: collections.defaultdict(set)), []
        for (i, j), (mark, path) in sorted(links.items()):
            at = where.get(digits(str(keys[v["id"]][i])).zfill(wide))
            if at is None:
                count["source words without a number"] += 1
                continue
            entry = index[at[0].split()[0]][at[0]]
            us, carrier = units(entry)[at[1]]
            own = next((u for u in us if u > carrier), carrier) if path == "inside" else carrier
            rows[at[0]][own] |= set(places[j])
            told.append([own, span(places[j]), mark, path[0]] + ([at[0]] if at[0] != v["id"] else []))
            count[f"links {mark}"] += 1
        said = [OPEN] * len(U.tokenize(raw[v["id"]]))
        for j, a in enumerate(answer):
            for p in places[j]:
                if said[p] != LINKED:
                    said[p] = a
        count.update(f"words {a}" for a in said)
        for own in {where[d][0] for d in (digits(str(k)).zfill(wide) for k in keys[v["id"]]) if d in where} or {v["id"]}:
            if own in hold or own not in index.get(own.split()[0], {}):
                count["source verses in two verses of the text"] += own in hold
                continue
            hold[own], entry, mine = v["id"], index[own.split()[0]][own], rows.get(own, {})
            linked = {entry["unit_token"][u] for u in mine}
            count["source words"] += len(entry["tokens"])
            count["source words linked"] += len(linked)
            out[own.split()[0]][own] = (" ".join(f"{u}:{span(p)}" for u, p in sorted(mine.items()) if p),
                                        {"links": [t[:4] for t in told if (t[4] if len(t) > 4 else v["id"]) == own], "words": "".join(said), "source open": [k for k in range(len(entry["tokens"])) if k not in linked], **({"verse": v["id"]} if own != v["id"] else {})})
    return out, count


def texts(config, verses) -> tuple:
    """({verse id: its text as it stands}, {verse id: its words cut as the loop cuts them, before a left-out letter is put back})"""
    raw = {}
    for book in sorted({v["id"].split()[0] for v in verses}):
        for (ch, vs), said in U.read_verses(next(Path(config["text"]).glob(f"*-{book}.json")), warn=io.StringIO()).items():
            raw[f"{book} {ch}:{vs}"] = said
    if not config.get("part"):
        return raw, {v["id"]: v["tgt"] for v in verses}
    said = T.text(config, sorted({v["id"].rsplit(":", 1)[0].replace(" ", ".") for v in verses}))
    small = T.joined(list(T.text(config, T.chapters(config)[0]).values()))
    written = {v["id"]: T.parted(said[v["id"]], small) for v in verses}
    return raw, {v["id"]: written[v["id"]] if len(written[v["id"]]) == len(v["tgt"]) else v["tgt"] for v in verses}


def first_guess(folder, ids) -> dict:
    """{verse id: {(source place, word)}} of the aligner's links kept by the loop's first stage."""
    out = collections.defaultdict(set)
    for n, i, j in json.loads((Path(folder) / "first/start-0-split/steady.json").read_text(encoding="utf-8")):
        out[ids[n]].add((i, j))
    return out


def keys_of(config, index_folder) -> dict:
    """{verse id: [the key of each source word]}, in the loop's order."""
    if not config.get("glass"):
        return greek_keys(config)
    ids = json.loads((Path(index_folder) / "ids.json").read_text(encoding="utf-8"))
    return {v: [ids[str(r["id"])] for r in rows] for v, rows in glass.rows(config["glass"]["table"]).items()}


def greek_keys(config) -> dict:
    import sqlite3
    out = collections.defaultdict(list)
    for b, ch, vs, key in sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True).execute("select book, chapter, verse, key from spine_words where lexeme like 'grc:%' order by key"):
        out[f"{b} {ch}:{vs}"].append(key)
    return out


def write(config, folder, index_folder, out, iso, edition) -> dict:
    """The files of one edition and the manifest; returns the counts."""
    out, index_folder = Path(out), Path(index_folder)
    to = out / iso[0] / iso / edition
    if to.exists():
        raise SystemExit(f"{to} is there: take a new folder")
    top = next(p for p in (Path(folder), *Path(folder).parents) if (p / "first/start-0-split/steady.json").exists())
    state = json.loads((Path(folder) / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["state"]
    with contextlib.redirect_stdout(io.StringIO()):
        ids = [v["id"] for v in T.load({k: v for k, v in config.items() if k not in ("silent", "told", "tanakh")}, __file__)[0]]
    books = sorted({i.split()[0] for i in ids})
    index = {b: json.loads((index_folder / f"{b}.json").read_text(encoding="utf-8")) for b in books}
    made, count = build(config, state, first_guess(top, ids), index, keys_of(config, index_folder))
    to.mkdir(parents=True)
    name = index_folder.name
    (out / name).mkdir(exist_ok=True)
    if config.get("tanakh") and (index_folder / EDITION_NUMBERS).exists():
        shutil.copyfile(index_folder / EDITION_NUMBERS, out / name / EDITION_NUMBERS)
    ot = tanakh(config, folder, state, index_folder) if config.get("tanakh") else None
    if ot:
        for b in ot[1]:
            made[b] = ot[0].get(b, {})
        index |= ot[1]
        books += sorted(ot[1])
    read = {i.rsplit(":", 1)[0] for i in ids} | {v.rsplit(":", 1)[0] for b in (ot[1] if ot else ()) for v in made[b]}
    names, unread = {}, {}
    for b in books:
        for part in (f"{b}.json", f"{b}_units.json"):
            shutil.copyfile(index_folder / part, out / name / part)
        text = {k: v for k, v in U.read_verses(next(Path(config["text"]).glob(f"*-{b}.json")), warn=io.StringIO()).items()}
        names[b] = f"{b}_{U._BCV.file_hash(U._BCV.fingerprints(text)[0])}.json" if hasattr(U._BCV, "fingerprints") else f"{b}.json"
        rows = made.get(b, {})
        missing = sorted({int(v.split()[1].split(":")[0]) for v in index[b]} - {int(c.split()[1]) for c in read if c.split()[0] == b})
        if missing:
            unread[b] = missing
        (to / names[b]).write_text(json.dumps([rows[v][0] if v in rows else "" for v in index[b]], ensure_ascii=False), encoding="utf-8")
        (to / names[b].replace(".json", ".answers.json")).write_text(json.dumps({v: r[1] for v, r in rows.items()}, ensure_ascii=False), encoding="utf-8")
    manifest = out / "manifest.json"
    all_ = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"format": FORMAT, "tokenizer_version": U.TOKENIZER_VERSION, "made_by": "lashon.loop.links", "languages": {}}
    all_["languages"].setdefault(iso, {"editions": {}})["editions"][edition] = {"books": names, "methods": ["first", "kit"], **({"index": name} if name != "_index" else {}), "chapters not read": unread, "books not read": sorted(set(config["books"]) - set(books)), "counts": dict(sorted(count.items())), **({"counts tanakh": dict(sorted(ot[2].items())), "verse_map": EDITION_NUMBERS} if ot else {})}
    manifest.write_text(json.dumps(all_, ensure_ascii=False, indent=1), encoding="utf-8")
    return dict(count) | ({"tanakh": dict(ot[2])} if ot else {})


def tanakh(config, folder, state, index_folder) -> tuple:
    """({book: {verse: answer}}, {book: index}, counts) for every book of the Tanakh the language has, read with the finished kit and a first guess of their own."""
    more = {**config, "tanakh": {k: v for k, v in config["tanakh"].items() if k != "books"}}
    with contextlib.redirect_stdout(io.StringIO()):
        verses = T.load({k: v for k, v in more.items() if k not in ("silent", "told")}, __file__)[0]
    found = anchors.links(split.split(verses)[0], config["aligner"], Path(folder) / "first-tanakh", need=first.trust)
    steady = collections.defaultdict(set)
    for (n, i), j in found.items():
        steady[verses[n]["id"]].add((i, j))
    books = sorted({v["id"].split()[0] for v in verses} - set(config["books"]))
    index = {b: json.loads((Path(index_folder) / f"{b}.json").read_text(encoding="utf-8")) for b in books}
    made, count = build(config, state, steady, index, T._tanakh(config["tanakh"]["table"])["keys"], more)
    return made, index, count


if __name__ == "__main__":
    import yaml
    where, index_folder, out, iso, edition = sys.argv[1:]
    said = yaml.safe_load(Path(where).read_text(encoding="utf-8"))
    folder = Path(where).parent if (Path(where).parent / "result.json").exists() else Path(said["folder"])
    print(json.dumps(write(said, folder, index_folder, out, iso, edition), indent=1))
