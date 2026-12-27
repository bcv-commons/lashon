"""The second word of a neighbour's tie: one source word said with two words side by side (a preverb and its verb, a noun and its helper), of which only one is tied.

  secondword RUN OUT [--into-database]   ->  OUT/ties.tsv     word, source, per mille (the worth), other places, distance, sureness (2 | 1), held (0 | 1)
                                             OUT/report.json  counts

For a word without a sure tie and a source word surely tied to a word at most `within` places away:
  worth = 1 - (how often this form stands that near to words tied to OTHER dictionary words of the class) / (how often near words tied to this dictionary word)
counted over the verses read, the place itself left out; the held-back verses only get ties. From `worth` up the word is taken for a second word of that tie:
sure when its own likely tie already names the same source word, likely when it has no tie at all and stands right beside; if its likely tie names another
source word it gets none. The program knows no language. With --into-database the ties also become the table `tie_second` of the run's own database, apart from
all other ties: this one says that the word SHARES a neighbour's tie."""
import collections as C, json
from pathlib import Path
from .engine import SET
from .headpiece import held_verses
H = SET["secondword"]

def ties(verses, source, tied, likely, held=frozenset()):
    """verses: {verse: [(word id, letters)] in order}; source: {id: (dictionary word, class)}; tied / likely: {word id: {source id}}, of the source words of any class;
    held: the held-back verses. [(word id, source id, worth, other places, distance, sureness)]."""
    big = set(H["content"]); D = H["within"]; T = {w: sorted(s for s in S if s in source and source[s][1] in big) for w, S in tied.items()}
    near, base, uses, of_class = C.Counter(), C.Counter(), C.Counter(), C.Counter(); out = []
    around = lambda n, j: [k for k in range(max(0, j - D), min(n, j + D + 1)) if k != j]
    for v, ws in verses.items():
        if v in held: continue
        for j, (w, _) in enumerate(ws):
            for s in T.get(w, ()):
                lx, cl = source[s]; uses[lx] += 1; of_class[cl] += 1
                for u in {ws[k][1] for k in around(len(ws), j) if ws[k][0] not in tied}: near[u, lx] += 1; base[u, cl] += 1
    for v, ws in verses.items():
        own = 0 if v in held else 1                       # the place itself is no evidence for itself
        for j, (w, l) in enumerate(ws):
            if w in tied: continue
            b = None
            for k in sorted(around(len(ws), j), key=lambda k: (abs(k - j), k)):
                for s in T.get(ws[k][0], ()):
                    lx, cl = source[s]; a = near[l, lx] - own
                    if a < H["min_places"]: continue
                    here = a / max(1, uses[lx] - own); other = (base[l, cl] - near[l, lx] + 1) / (of_class[cl] - uses[lx] + 1); x = (1 - other / here, a, -abs(k - j))
                    if b is None or x > b[0]: b = (x, s)
            if b is None or b[0][0] < H["worth"]: continue
            (x, a, d), s = b; mine = likely.get(w)
            g = 2 if mine and s in mine else 1 if not mine and d == -1 else 0
            if g: out.append((w, s, x, a, -d, g))
    return sorted(out)

def main(run, out, into=False):
    import duckdb
    run, out = Path(run), Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(run / "language.duckdb"), read_only=not into); q = lambda s, *a: con.execute(s, a).fetchall()
    if into and q("select count(*) from information_schema.tables where table_name = 'tie_second'")[0][0]: raise SystemExit("the database has a table tie_second already")
    source = {i: (lx, cl) for i, lx, cl in q("select f1, f6, f8 from s_word where ed = ?", SET["answers"]["source_edition"])}; tied, likely, verses = C.defaultdict(set), C.defaultdict(set), C.defaultdict(list)
    for w, s, g in q("select word_id, source_id, sure from tie where sure >= 1 union select word_id, source_id, sure from tie_whole where sure >= 1"): (tied if g >= 2 else likely)[w].add(s)
    for w, l in q("select word_id, letters from word order by word_id"): verses[w // 100000].append((w, l))
    held = held_verses(run); T = ties(verses, source, tied, likely, held); out.mkdir(parents=True)
    with open(out / "ties.tsv", "w", encoding="utf-8") as f:
        f.write("word\tsource\tworth\tplaces\tdistance\tsureness\theld\n"); f.writelines(f"{w}\t{s}\t{round(1000 * x)}\t{a}\t{d}\t{g}\t{int(w // 100000 in held)}\n" for w, s, x, a, d, g in T)
    if into: con.execute("create table tie_second (word_id bigint, source_id bigint, worth integer, places integer, distance integer, sure integer, held integer)"); con.execute(f"insert into tie_second select * from read_csv('{out / 'ties.tsv'}', delim='\t', header=true)")
    con.close(); n = C.Counter(x[-1] for x in T); rep = {"words": sum(map(len, verses.values())), "second words, sure": n[2], "second words, likely": n[1]}
    json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
