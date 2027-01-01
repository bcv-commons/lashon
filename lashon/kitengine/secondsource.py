"""The books of the second source: a language's text of the Tanakh, with the Hebrew and Aramaic words behind it, as the plain files the intake reads.

  onboard EDITION OUT --source=hbo [--knows=RUN]    ->  OUT/words.tsv, pairs.tsv, source.tsv, pieces.tsv, witnesses.json, aligner/ (as onboard.py writes them)
  language EDITION OUT --source=hbo [--knows=RUN]   ->  OUT/in and OUT/run, the whole path
  modern-verses TREE NUMBERINGS OUT                 ->  OUT/words.parquet: the same source tree with fields 78 to 81 (book, chapter, verse, place) by the numbers
                                                        English translations use (NUMBERINGS: a folder of eng.json, org.json ...); a psalm's title is verse 0

Which numbering a text follows is measured, book by book (`numbering`); the tree with these numbers is made when it is first needed.

`--source=hbo` puts the block `sources / hbo` of the settings, and the block of the same name of the local paths file, over the others: another source
tree, another main text of the database. All steps are the same programs.

A source word here is a PART of a written word (the article, "and", a preposition, a stem, a possessive ending), as the numbered tree has them.
Verses are the text's own; where it joins some (engine.merged) their source words go together. Witnesses:
  septuagint          an old translation tied to the source word by word: aligned with the text; a pair is confirmed when a word tied to the source
                      word is tied to the word of the text
  first-source-run    what the language's run on the first source is sure of (--knows, the folder with its language.duckdb): the form is known there for
                      the dictionary word the old translation has at this place"""
import io, json, math, os, zlib, collections as C
from pathlib import Path
from . import onboard as B, heldback
from .engine import SET, merged, take_tree

def key(vid): b, cv = vid.split(); ch, vs = cv.split(":"); return B.BOOKS.index(b) + 1, int(ch), int(vs)

def home(sizes, words):
    """{verse of the source: the verse of the text that holds it}, merged verses joined. sizes: {verse: words of the text}; words: {verse: source words}."""
    to = {k: k for k in words}
    for k, more in merged(sizes, {k: len(x) for k, x in words.items()}).items(): to.update({m: k for m in more})
    return to

def old_verses(old, ties, at):
    """The old translation under the text's verses: ({verse: [its dictionary words]}, {(source word, verse): places there}, {source word: its dictionary word}). old: [(id, dictionary
    word)] in order; ties: {id: [source words]}; at: {source word: verse}. A word stands in the verse most of its source words stand in, one without a tie with the word before it."""
    lines, bridge, says, now = C.defaultdict(list), C.defaultdict(set), {}, None
    for i, lx in old:
        vs = C.Counter(at[h] for h in ties.get(i, ()) if h in at); now = max(sorted(vs), key=vs.get) if vs else now
        if now is None: continue
        for h in ties.get(i, ()):
            if at.get(h) == now: bridge[h, now].add(len(lines[now])); says.setdefault(h, lx)
        lines[now].append(lx)
    return lines, bridge, says

def known(run):
    """{form: {dictionary word: places}} of a run on the first source: its sure ties."""
    import duckdb
    with duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True) as c:
        got = C.defaultdict(dict); whole = c.execute("select count(*) from information_schema.tables where table_name = 'tie_whole'").fetchone()[0]
        for w, x, n in c.execute("select w.letters, s.f6, count(distinct t.word_id) from (select word_id, source_id from tie where sure >= 2" + (" union select word_id, source_id from tie_whole where sure >= 2" if whole else "") +
                                 ") t join word w using (word_id) join s_word s on s.f1 = t.source_id group by 1, 2 order by 1, 2").fetchall(): got[w][f"x:{x}"] = n
    return got

def no_article(run):
    """Whether a run on the first source found that the language has no article: sure ties to it were lowered (articles.py)."""
    import duckdb
    from . import articles
    with duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True) as c:
        if c.execute("select count(*) from information_schema.tables where table_name = 'tie_lowered'").fetchone()[0]: return c.execute("select count(*) from tie_lowered where was >= 2").fetchone()[0] > 0
        q = lambda s, *a: c.execute(s, a).fetchall(); ed = q("select s.ed, count(*) n from tie t join s_word s on s.f1 = t.source_id group by 1 order by 2 desc limit 1")[0][0]      # a run from before that step: asked now
        return any(g >= 2 for *_, g in articles.lowered(*articles.ties(q, ed))[2])

def main(edition, out, knows=None, twin=False):
    import duckdb
    from lashon.loop import real as T
    out = Path(out); o = B.O(); S = SET["paths"].get("second_source")
    if out.exists(): raise SystemExit(f"exists: {out}")
    if not S: raise SystemExit("the local paths file names no second source")
    B.refuse(edition); cfg = B.config(edition, tanakh=True); first = set(B.BOOKS[-S["first_source_books"]:])
    read, _ = T.load(cfg, Path(__file__)); read = [v for v in read if v["id"].split()[0] not in first ]
    if not read: raise SystemExit(f"{edition} has no book of the second source")
    c = duckdb.connect(); H, words, at = {}, C.defaultdict(list), {}
    for i, lx, cl, *v in c.execute(f"""select "1", "6", "8", "78", "79", "80" from read_parquet('{SET["paths"]["source_tree"]}') order by "1" """).fetchall(): H[int(i)] = (lx, cl); words[tuple(map(int, v))].append(int(i))
    text = {key(v["id"]): v for v in read}; to = home({k: len(v["tgt"]) for k, v in text.items()}, words); src = C.defaultdict(list)
    for k in sorted(words): src[to[k]] += words[k]; at.update({i: to[k] for i in words[k]})
    V = [{"n": n, "id": v["id"], "part": "read", "tgt": [x.lower() for x in v["tgt"]], "ids": src[k], "src": [f"{SET['answers']['source_edition']}:{H[i][0]}" for i in src[k]], "pairs": {}}
         for n, (k, v) in enumerate(sorted((k, v) for k, v in text.items() if src.get(k)))]
    J = B.between(V, cfg)
    if twin: V, J = heldback.without(V, J, lambda v: {heldback.key_of(i) for i in v["ids"]})
    ties = C.defaultdict(list)
    for a, h in c.execute(f"""select "1", "60" from read_parquet('{S["ties"]}') order by "1", "60" """).fetchall(): ties[int(a)].append(int(h))
    lines, bridge, says = old_verses([(int(a), f"x:{x}") for a, x in c.execute(f"""select "1", "6" from read_parquet('{S["old_translation"]}') order by "1" """).fetchall()], ties, at); c.close()
    A = out / "aligner"; out.mkdir(parents=True); s = [" ".join(v["src"]) for v in V]; t = [" ".join(v["tgt"]) for v in V]; have = [v["n"] for v in V if lines.get(key(v["id"]))]
    B.align([(A / "text", s, t, o["runs"]), (A / "septuagint", [" ".join(lines[key(V[n]["id"])]) for n in have], [t[n] for n in have], o["witness_runs"])]
            + [(A / f"short-{L}", s, [" ".join(w[:L] for w in v["tgt"]) for v in V], o["short_runs"]) for L in o["short_lengths"]])
    B.passes(V, A / "text", o["runs"]); stem = B.short(V, [A / f"short-{L}" for L in o["short_lengths"]], o["short_runs"], o["runs"]); tie = {}
    for n, x in zip(have, B.both_ways(A / "septuagint", o["witness_runs"], len(have))):
        d = tie[n] = C.defaultdict(C.Counter)
        for (h, j), k in x.items(): d[h][j] = k
    W, names = [B.Through(tie, {(h, V_id(k)): p for (h, k), p in bridge.items()}, o["witness_runs"])], ["septuagint"]
    if knows: W.append(B.Tanakh(known(knows), {h: int(x.split(":")[1]) for h, x in says.items()})); names.append("first-source-run")
    B.write_pieces(V, out)
    return B.export(V, J, W, names, stem, lambda v: {i: (s, H[s][1]) for i, s in enumerate(v["ids"])}, out, more={"edition": edition, "source": SET["answers"]["source_edition"], "freeness": B.freeness(V), "verses": {"read": len(V), "with the old translation": len(have)},
                                                          "merged verses joined": sum(k != x for k, x in to.items()), "no article of its own": no_article(knows) if knows else None})

def V_id(k): return f"{B.BOOKS[k[0] - 1]} {k[1]}:{k[2]}"

def places(tree):
    """{source word id: (book, chapter, verse)} by the source's own numbers, which stand in the id."""
    import pyarrow.parquet as pq
    return {i: (int(s[1:3]), int(s[3:6]), int(s[6:9])) for i in map(int, pq.read_table(Path(tree) / "words.parquet", columns=["1"])["1"].to_pylist()) for s in (str(i),)}

def numbered(v, m):
    """The number a numbering m ({"PSA 3:2": "PSA 3:1"}, only where it differs) gives the verse v = (book, chapter, verse); a title is verse 0."""
    x = m.get(V_id(v))
    if not x: return v
    b, cv = x.split(); ch, vs = cv.split(":"); return B.BOOKS.index(b) + 1, int(ch), int(vs) if vs.isdigit() else 0

def numbering(words, source, maps, first="eng", gain=.95):
    """Which numbering each book of a text follows: {book: name}, only the books that do not follow `first`. words: {(book, chapter, verse): how many words of the text}; source: the same of
    the source by its OWN numbers; maps: {name: numbering}. Asked over the chapters in which the numberings differ: how far the lengths of the verses are from what the source's
    verses let expect. A source verse the text lacks goes with the one before it. Another numbering than `first` must be better by the factor `gain`."""
    out = {}; chapters = C.defaultdict(dict); src = C.defaultdict(list)
    for (b, c, v), n in words.items(): chapters[b, c][v] = n
    for v, n in sorted(source.items()): src[v[0]].append((v, n))
    for b in sorted({b for b, _ in chapters}):
        fits = {}
        for name, m in maps.items():
            by = C.defaultdict(C.Counter)
            for v, n in src[b]:
                b2, c, vs = numbered(v, m); have = chapters.get((b2, c), {}); k = vs if vs in have else max((x for x in have if x < vs), default=None)
                if vs and k is not None: by[c][k] += n
            fits[name] = by
        mine = [c for b2, c in chapters if b2 == b and len({tuple(sorted(f[c].items())) for f in fits.values()}) > 1]; res = {}
        if not mine: continue
        total = sum(sum(chapters[b, c].values()) for c in mine)
        for name, f in fits.items():
            r = total / max(1, sum(sum(f[c].values()) for c in mine)); z = [abs(math.log(max(n, 1) / (r * f[c][v]))) if f[c][v] else 2 for c in mine for v, n in chapters[b, c].items()]; res[name] = sum(z) / len(z)
        best = min(sorted(res), key=res.get)
        if best != first and res[best] <= gain * res[first]: out[B.BOOKS[b - 1]] = best
    return out

def maps(): return {p.stem: json.load(open(p, encoding="utf-8"))["map"] for p in sorted(Path(SET["paths"]["second_source"]["numberings"]).glob("*.json"))}

def take_numbers(edition):
    """Finds the numbering of the edition's books and takes the source tree that has it, made once for every numbering met; the steps of a run inherit it (engine.take_tree)."""
    from lashon.base import usj_source as U
    S = SET["paths"]["second_source"]; B.refuse(edition); c = B.config(edition); words = {}
    for i, b in enumerate(B.BOOKS[:-S["first_source_books"]]):
        f = next(iter(Path(c["text"]).glob(f"*-{b}.json")), None)
        if f: words.update({(i + 1, int(ch), int(v)): len(U.tokenize(x)) for (ch, v), x in dict(U.read_verses(f, warn=io.StringIO())).items() if str(v).isdigit()})
    M = maps(); got = numbering(words, C.Counter(places(S["tree"]).values()), M); name = "-".join(f"{b}={n}" for b, n in sorted(got.items())); folder = Path(S["trees"]) / ("tanakh-verses-" + (f"{zlib.crc32(name.encode()):08x}" if got else "eng"))
    if not folder.exists():
        tmp = folder.with_name(f"{folder.name}.part{os.getpid()}"); modern_verses(S["tree"], S["numberings"], tmp, got); os.rename(tmp, folder)
    os.environ["LASHON_KITENGINE_SOURCE_TREE"] = str(folder); take_tree(str(folder)); return got

def modern_verses(tree, numberings, out, other={}):
    """The source tree with the verses as the translations number them: fields 78 to 81 added, all else as it is. other: {book: numbering} where it is not the English one."""
    import pyarrow as pa, pyarrow.parquet as pq
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    M = {n: json.load(open(Path(numberings) / f"{n}.json", encoding="utf-8")) for n in {"eng", *other.values()}}; own = places(tree); at = {}
    for i, v in own.items():               # "words": the words of a verse that is divided between two
        m = M[other.get(B.BOOKS[v[0] - 1], "eng")]; x = m.get("words", {}).get(str(i)); at[i] = numbered(v, {V_id(v): x} if x else m["map"])
    t = pq.read_table(Path(tree) / "words.parquet"); ids = [int(i) for i in t["1"].to_pylist()]; n, place = C.Counter(), {}
    for i in sorted(ids): n[at[i]] += 1; place[i] = n[at[i]]
    for f, x in zip(("78", "79", "80", "81"), (*zip(*(at[i] for i in ids)), [place[i] for i in ids])): t = t.append_column(f, pa.array(list(x), type=pa.int64()))
    out.mkdir(parents=True); pq.write_table(t, out / "words.parquet")
    for f in sorted(Path(tree).iterdir()):
        if f.name != "words.parquet": (out / f.name).symlink_to(f.resolve())
    (out / "NUMBERS.json").write_text(json.dumps({"all but these": "eng", **other}), encoding="utf-8")
    return {"words": len(ids), "verses": len(n)}
