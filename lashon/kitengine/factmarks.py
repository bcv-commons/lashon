"""How the language shows a fact of the clause: "not", "if", a question, a command, "I / we" as the subject. No ties are made.

  factmarks RUN OUT [--into-database]   ->  OUT/marks.tsv    field, value (the fact), kind (word | begins | ends), piece, clauses, per mille with, per mille without, surprise
                                            OUT/facts.tsv    field, value, clauses with it, marks, per mille of them that show a mark, per mille of the others
                                            OUT/report.json  counts

The facts are those the source states of its clauses (settings factmarks: facts, as field and value of the registry). For each one ALL places with it are looked up, wherever they
stand in the text, and the pieces of the text over them (between punctuation marks, table `frame`) are set against all other pieces: what do they share that the others lack, a word,
a beginning, an ending? Learned on the odd chapters, then looked at again on the even ones; only what holds there too is written, with the figures of the even chapters. Held-back
verses are left out. The program knows no language. With --into-database the marks also become the table `fact_mark` of the run's own database."""
import collections as C, json, math
from pathlib import Path
from .engine import SET
from .headpiece import held_verses
H = SET["factmarks"]

def surprise(a, m, b, n):
    """How little chance explains that a of m and b of n differ as they do (log likelihood ratio)."""
    f = lambda k, t, r: (k * math.log(r) if k else 0) + ((t - k) * math.log(1 - r) if t - k else 0)
    return 2 * (f(a, m, a / m) + f(b, n, b / n) - f(a, m, (a + b) / (m + n)) - f(b, n, (a + b) / (m + n)))

def traits(words):
    """What a piece of text can show: its words, their beginnings and endings."""
    X = set()
    for w in words:
        X.add(("word", w))
        for k in range(1, H["longest"] + 1):
            if len(w) > k + 2: X.add(("begins", w[:k])); X.add(("ends", w[-k:]))
    return X

def marks(units, facts):
    """units: [(chapter, letters of the words, facts of the clauses over it)]. {fact: (clauses, [(kind, piece, clauses, with, without, surprise)], shown, shown by others)}."""
    U = [(c % 2, traits(ws), fs) for c, ws, fs in units]; out = {}
    def count(half, f):
        a, b, m, n = C.Counter(), C.Counter(), 0, 0
        for h, X, fs in U:
            if h == half:
                if f in fs: a.update(X); m += 1
                else: b.update(X); n += 1
        return a, b, m, n
    def strong(x, a, b, m, n, places, bar): return a[x] >= places and a[x] / m >= H["times"] * b[x] / n and surprise(a[x], m, b[x], n) >= bar
    for f in facts:
        a, b, m, n = count(1, f); c, d, k, l = count(0, f)
        if min(m, k) < H["min_clauses"] or not n or not l: continue
        L = sorted(((surprise(a[x], m, b[x], n), x) for x in a if strong(x, a, b, m, n, H["min_places"], H["surprise"])), key=lambda z: (-z[0], z[1]))[:H["most"]]
        keep = [(*x, c[x], c[x] / k, d[x] / l, s) for s, x in L if strong(x, c, d, k, l, H["min_places"] / 2, H["again"])]; K = {x[:2] for x in keep}; e = [(f in fs, bool(X & K)) for h, X, fs in U if h == 0]
        out[f] = (m + k, keep, sum(y and z for y, z in e) / k, sum(z and not y for y, z in e) / l)
    return out

def main(run, out, into=False):
    import duckdb
    run, out = Path(run), Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(run / "language.duckdb"), read_only=not into); q = lambda s, *a: con.execute(s, a).fetchall(); ed = SET["answers"]["source_edition"]
    if into and q("select count(*) from information_schema.tables where table_name = 'fact_mark'")[0][0]: raise SystemExit("the database has a table fact_mark already")
    F = [tuple(f) for f in H["facts"]]; said = C.defaultdict(set); of = C.defaultdict(set); CL = H["clause_class"]
    for i, f, v in q("select id, try_cast(field as integer), try_cast(value as integer) from s_layer where layer = ?", H["layer"]):
        if (f, v) in F: said[i].add((f, v))
    par = {g: (p, k) for g, p, k in q("select f1, f3, f8 from s_group where ed = ?", ed)}
    for g, p in q("select f1, f3 from s_word where ed = ?", ed):
        if g not in said: continue
        while p and par.get(p, (0, 0))[1] != CL: p = par.get(p, (0, 0))[0]
        of[p or 0] |= said[g]
    held = held_verses(run); W, S = C.defaultdict(dict), C.defaultdict(set)
    for w, k, c, l in q("select f.word_id, f.piece, f.clause_id, w.letters from frame f join word w using (word_id)"):
        v = w // 100000
        if v not in held: W[v, k][w] = l; S[v, k] |= of.get(c, set())
    M = marks([(u[0] // 1000 % 1000, [l for _, l in sorted(x.items())], S[u]) for u, x in sorted(W.items())], F); out.mkdir(parents=True); mil = lambda x: round(1000 * x)
    with open(out / "marks.tsv", "w", encoding="utf-8") as f:
        f.write("field\tvalue\tkind\tpiece\tclauses\twith\twithout\tsurprise\n"); f.writelines(f"{a}\t{v}\t{k}\t{p}\t{n}\t{mil(x)}\t{mil(y)}\t{round(s)}\n" for (a, v), r in M.items() for k, p, n, x, y, s in r[1])
    (out / "facts.tsv").write_text("field\tvalue\tclauses\tmarks\tshown\tothers\n" + "".join(f"{a}\t{v}\t{n}\t{len(L)}\t{mil(x)}\t{mil(y)}\n" for (a, v), (n, L, x, y) in M.items()), encoding="utf-8")
    if into:
        con.execute("create table fact_mark (field integer, value integer, kind varchar, piece varchar, clauses integer, \"with\" integer, \"without\" integer, surprise integer)")
        R = [(a, v, k, p, n, mil(x), mil(y), round(s)) for (a, v), r in M.items() for k, p, n, x, y, s in r[1]]
        if R: con.executemany("insert into fact_mark values (?, ?, ?, ?, ?, ?, ?, ?)", R)
    con.close(); rep = {"pieces of text": len(W), "facts": len(M), "facts with a mark": sum(bool(r[1]) for r in M.values()), "marks": sum(len(r[1]) for r in M.values())}
    json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
