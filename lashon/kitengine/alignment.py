"""The alignment file of a language, written from the database of its run:  python -m lashon.kitengine alignment RUN EDITION OUT

One file per book in the format part-alignments/0.1, numbers only, no word of any text:
  OUT/_index/<BOOK>.json, <BOOK>_units.json     the numbered parts of the source, made from the published word parts in the database
  OUT/<x>/<iso>/<edition>/<BOOK>_<fp>.json      one string for each verse of the index: "unit:words ..."; the words by their places in the verse, as the
                                                format's tokenizer cuts it; only the SURE links
  the same name with .answers.json              for each verse: every link as [unit, words, mark, path], one letter for every word of the text, and the
                                                source words nobody is linked to
  OUT/manifest.json                             the editions, their files and counts
Marks: 3 sure, 2 likely, 1 a guess (only toward a Hebrew translation). Paths: t the tie of the word's own tree, w the search over the whole text, s the word shares or follows a neighbour (second word,
helper, small word by its place), h the small source word is written inside the word of its head,
e the word answers only the ending of the source's verb ("we"): that link goes to the ending's unit and does not count as an answer to the verb.
Words: l linked surely, m linked likely only, o open. Nothing is filled in: a word without a tie is open and says so; one with a guess only is open too.
Every other link goes to the unit that carries the source word's meaning (its stem). The Hebrew translations of the New Testament named in the local paths file (`through`: their word parts and the published bridge from the Greek) get files of
their own, `<edition>-<translation>`, with an index of their own: path b, over the Greek word the word is tied to and the bridge. Such a link is sure only
where the tie is sure and the aligner, set on that translation directly, had found the same (its vote in the table tie_why), likely where the tie alone is sure, and a guess where the tie is only likely.
Text and database must be the same edition: the letters are compared verse by
verse, and a verse that does not fit is left out and counted. The text is read again for the places of its words, after a line in the ledger."""
import io, json, unicodedata, collections as C
from pathlib import Path
from .engine import SET

LINKED, LIKELY, OPEN = "l", "m", "o"
SOURCE = 200000000000       # a source id is this and the key of the word in the published word parts
def letters(w):
    """The letters alone, for comparing two readings of one text; signs above letters and the apostrophe that counts as a letter (Lm) are left out."""
    return "".join(x for x in unicodedata.normalize("NFKD", w.lower()) if unicodedata.category(x)[0] == "L" and unicodedata.category(x) != "Lm")

def across(one, other):
    """{place in one: [places in other]} for two ways of cutting the same letters; None where the letters differ."""
    a, b = [letters(w) for w in one], [letters(w) for w in other]
    if "".join(a) != "".join(b): return None
    owner, out, at = [j for j, w in enumerate(b) for _ in w], {}, 0
    for i, w in enumerate(a): out[i] = sorted(set(owner[at:at + len(w)])); at += len(w)
    return out

def span(places):
    """0-2 for a run, 1,4 for single places."""
    p = sorted(places); return f"{p[0]}-{p[-1]}" if len(p) > 1 and p[-1] - p[0] == len(p) - 1 else ",".join(map(str, p))

def index(q, books, content):
    """({book: {verse: {tokens, unit_token}}}, {book: {verse: [[kind, letters]]}}, {source id: (verse, carrying unit, place of the word)})"""
    parts, verses = C.defaultdict(list), C.defaultdict(list)
    for w, n, k, t in q("select word_id, n, kind, text from g_parts__greek_parts"): parts[int(w)].append((int(n), k, t))
    for s, lx, cl, b, ch, vs in q("select f1, f6, f8, f78, f79, f80 from s_word where ed = ? order by f1", SET["answers"]["source_edition"]):
        if b not in books or s - SOURCE not in parts: continue
        ps = sorted(parts[s - SOURCE]); c = next((i for kind in ("stem", "fused") for i, x in enumerate(ps) if x[1] == kind), 0)      # the carrying unit: the stem, else a fused form, else the first
        verses[books[b], ch, vs].append((s, str(s - SOURCE), str(lx), int(cl in content), [[k, t, f"{s - SOURCE}{n}"] for n, k, t in ps], c))
    return number(verses)

def number(verses):
    """The format's way of numbering. verses: {(book, chapter, verse): [(id, key, dictionary word, 1 for a content word, [[kind, letters, id] of its units], which of them carries its
    meaning)]}. One dictionary word twice or more side by side ("amen, amen") is ONE token, whose first carrying unit joins those of all of them. Returned as `index` says."""
    I, U, at = C.defaultdict(dict), C.defaultdict(dict), {}
    for (b, ch, vs), ws in verses.items():
        v = f"{b} {ch}:{vs}"; tokens, of, units, runs = [], [], [], []
        for x in ws:
            if runs and runs[-1][-1][2] == x[2]: runs[-1].append(x)
            else: runs.append([x])
        for run in runs:
            k, carry = len(tokens), len(units) + run[0][5]
            for x in run: at[x[0]] = (v, carry, k)
            if len(run) == 1: mine = [u[:2] for u in run[0][4]]
            else:
                one = [run[0][4][run[0][5]][0]] + [sep.join(x[4][x[5]][f] for x in run) for f, sep in ((1, " "), (2, "+"))]
                mine = [one if n == 0 and i == x[5] else u for n, x in enumerate(run) for i, u in enumerate(x[4]) if n == 0 or i != x[5]]
            tokens.append(["+".join(x[1] for x in run), run[0][2], run[0][3], carry]); of += [k] * len(mine); units += mine
        I[b][v], U[b][v] = {"tokens": tokens, "unit_token": of}, units
    return I, U, at

def links(q):
    """{word: {source id: (mark, path)}}: the surest of its ties, and of two alike the one of the word's own tree."""
    have = {t for t, in q("select table_name from information_schema.tables")}; out = C.defaultdict(dict)
    for table, path in (("tie", "'t'"), ("tie_whole", "'w'"), ("tie_second", "case when kind = 'subject' then 'e' else 's' end"), ("tie_head", "'h'")):
        if table not in have: continue
        for w, s, path, g in q(f"select word_id, source_id, {path}, max(sure) from {table} where sure >= 1 group by 1, 2, 3 order by 1, 2, 3"):
            m = 3 if g >= 2 else 2
            if m > out[w].get(s, (0, ""))[0]: out[w][s] = (m, path)
    return out

def endings(I, U, at):
    """{source id: the unit of its ending}, for the source words that have one: where a link is to go that answers only the ending."""
    last = {(v, k): i for b in I for v, e in I[b].items() for i, k in enumerate(e["unit_token"]) if U[b][v][i][0] == "ending"}
    return {s: last[v, k] for s, (v, _, k) in at.items() if (v, k) in last}

def third(parts, bridge, books):
    """A Hebrew translation: (index, units, {token id: (verse, carrying unit, place)}, {source id: [token ids]}). Tokens: the parts of level 1; units: those of level 2, or the token itself.
    Where the translation numbers a verse otherwise than the Greek (verse_map.tsv beside its parts) its words stand under the Greek number."""
    import pyarrow.parquet as pq
    r = pq.read_table(parts, columns=["part_id", "level", "parent_id", "word_id", "n", "text", "kind", "class", "lexeme", "carrier"]).to_pylist(); under, verses, of = C.defaultdict(list), C.defaultdict(list), {}
    for x in r:
        if x["level"] == 2: under[x["parent_id"]].append(x)
    p = Path(parts).with_name("verse_map.tsv"); here = {}
    for l in p.read_text(encoding="utf-8").splitlines()[1:] if p.exists() else (): 
        z = l.split("\t"); g = z[3].split()
        if len(g) > 1: here[z[0], int(z[1]), int(z[2])] = (g[0], *map(int, g[1].split(":")))      # a verse the Greek has not keeps its own number
    num = lambda x: x["word_id"].split(":")[1]
    for x in sorted((x for x in r if x["level"] == 1), key=lambda x: (num(x), x["n"])):
        k = num(x); b, ch, vs, w = int(k[:2]), int(k[2:5]), int(k[5:8]), int(k[8:])
        if b not in books or not x["text"]: continue       # an article nobody wrote has no letters and no number
        mine = sorted(under.get(x["part_id"], []), key=lambda y: y["n"]) or [x]; of[f"{books[b]} {ch}:{vs}", w - 1, x["n"] - 1] = x["part_id"]
        verses[here.get((books[b], ch, vs), (books[b], ch, vs))].append((x["part_id"], x["part_id"], x["lexeme"] or "", int(x["class"] in SET["alignment"]["hebrew_content"]), [[y["kind"] or "whole", y["text"], y["part_id"] if y is not x else x["part_id"] + "1"] for y in mine], next((i for i, y in enumerate(mine) if y["carrier"]), 0)))
    b = pq.read_table(bridge, columns=["greek_id", "book", "chapter", "verse", "i", "part"]).to_pylist(); to = C.defaultdict(list)
    for x in b:
        t = of.get((f"{x['book']} {x['chapter']}:{x['verse']}", x["i"], x["part"]))
        if t: to[SOURCE + int(x["greek_id"][1:])].append(t)
    return *number(verses), to

def over(L, to, agreed):
    """The links of the words to a third text over the source words they are tied to. agreed: {(word, source id)} the aligner had found directly too."""
    out = C.defaultdict(dict)
    for w, ss in L.items():
        for s, (m, path) in ss.items():
            if path == "e": continue            # an answer to the Greek ending says nothing of the other text's word
            for t in to.get(s, ()): out[w][t] = (max(1 if m < 3 else 3 if (w, s) in agreed else 2, out[w].get(t, (0,))[0]), "b")
    return out

def build(words, tokens, L, I, at, ends={}):
    """words: {verse: [(word id, letters)]}; tokens: {verse: [the words as the format cuts them]}. ({verse of the index: string}, {verse: answers}, counts)"""
    n, rows, told, said, home = C.Counter(), C.defaultdict(lambda: C.defaultdict(set)), C.defaultdict(list), {}, {}
    for v, ws in words.items():
        places = across([x for _, x in ws], tokens.get(v, []))
        if places is None: n["verses that do not fit the text"] += 1; continue
        mine = [OPEN] * len(tokens[v]); sharp = [not letters(t) for t in tokens[v]]
        for j, (w, _) in enumerate(ws):
            for s, (m, path) in sorted(L.get(w, {}).items()):
                if s not in at: n["links to a source word without parts"] += 1; continue
                v2, unit, k = at[s]; unit = ends.get(s, unit) if path == "e" else unit; told[v2].append([unit, span(places[j]), m, path] + ([v] if v2 != v else [])); n["links " + ("guessed", "likely", "sure")[m - 1]] += 1
                if v2 == v and m == 3: rows[v][unit] |= set(places[j])
                if m < 2: continue
                if path != "e": home.setdefault(v2, {})[k] = max(m, home.get(v2, {}).get(k, 0))
                for p in places[j]: mine[p] = LINKED if m == 3 or mine[p] == LINKED else LIKELY
        said[v] = "".join("-" if x else a for a, x in zip(mine, sharp))
        for a, x in zip(mine, sharp): n["numbers and signs" if x else {LINKED: "words sure", LIKELY: "words likely", OPEN: "words open"}[a]] += 1
    strings, answers = {}, {}
    for b in I:
        for v, e in I[b].items():
            if v not in said and v not in told: continue
            h = home.get(v, {}); strings[v] = " ".join(f"{u}:{span(p)}" for u, p in sorted(rows[v].items())) if v in rows else ""
            answers[v] = {"links": sorted(told.get(v, []), key=lambda x: (x[0], x[1])), "words": said.get(v, ""), "source open": [k for k in range(len(e["tokens"])) if k not in h]}
            n["source words"] += len(e["tokens"]); n["source words sure"] += sum(m == 3 for m in h.values()); n["source words likely"] += sum(m == 2 for m in h.values()); n["source words open"] += len(answers[v]["source open"])
    return strings, answers, dict(sorted(n.items()))

def main(run, edition, out, iso=None):
    import duckdb
    from lashon.base import usj_source as T
    from lashon.ledger.run import log_run
    from . import onboard as O
    O.refuse(edition); iso = iso or edition[:3]; out = Path(out); to = out / iso[0] / iso / edition
    if to.exists(): raise SystemExit(f"{to} is there: take a new folder")
    con = duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True); q = lambda s, *p: con.execute(s, list(p)).fetchall()
    c = O.config(edition); books = {40 + i: b for i, b in enumerate(O.BOOKS[-27:])}; words = C.defaultdict(list)
    for w, x, b, ch, vs in q("select word_id, letters, book, chapter, verse from word order by word_id"):
        if b in books: words[f"{books[b]} {ch}:{vs}"].append((w, x))
    log_run(c["ledger"], c["material"], c["tag"], Path(__file__), sorted({v.split(":")[0].replace(" ", ".") for v in words}), by="lashon.kitengine", plan=None, note=f"alignment file of {edition}: the places of its words")
    used = [b for b in books.values() if any(v.startswith(b + " ") for v in words)]; tokens, names = {}, {}
    for b in used:
        text = dict(T.read_verses(next(Path(c["text"]).glob(f"*-{b}.json")), warn=io.StringIO())); tokens.update({f"{b} {ch}:{vs}": T.tokenize(x) for (ch, vs), x in text.items()})
        names[b] = f"{b}_{T._BCV.file_hash(T._BCV.fingerprints(text)[0])}.json" if hasattr(T._BCV, "fingerprints") else f"{b}.json"
    kept = {k: b for k, b in books.items() if b in used}; L = links(q); (out / "_index").mkdir(parents=True, exist_ok=True); counts = {}
    dump = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); p = out / "manifest.json"
    m = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"format": "part-alignments/0.1", "tokenizer_version": T.TOKENIZER_VERSION, "made_by": "lashon.kitengine.alignment", "languages": {}}
    def write(name, folder, I, U, at, L, **more):
        strings, answers, n = build(words, tokens, L, I, at, endings(I, U, at)); to = out / iso[0] / iso / name; to.mkdir(parents=True); (out / folder).mkdir(exist_ok=True)
        for b in used:
            for f, x in ((f"{b}.json", I[b]), (f"{b}_units.json", U[b])):
                if not (out / folder / f).exists(): dump(out / folder / f, x)
            dump(to / names[b], [strings.get(v, "") for v in I[b]]); dump(to / names[b].replace(".json", ".answers.json"), {v: answers[v] for v in I[b] if v in answers})
        m["languages"].setdefault(iso, {"editions": {}})["editions"][name] = {"books": names, "counts": n, **more}; counts[name] = n
    write(edition, "_index", *index(q, kept, set(SET["alignment"]["content"])), L)
    votes = {x for x, in q("select column_name from information_schema.columns where table_name = 'tie_why'")}
    for t in O.local().get("through", []):
        I, U, at, to3 = third(t["parts"], t["bridge"], kept); short = Path(t["bridge"]).stem
        agreed = set(q(f"select word_id, source_id from tie_why where \"{t['name']}\" >= 1")) if t["name"] in votes else set()
        write(f"{edition}-{short}", f"_index-{short}", I, U, at, over(L, to3, agreed), index=f"_index-{short}", source=short)
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8"); con.close()
    return counts
