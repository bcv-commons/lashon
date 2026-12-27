"""More ties from the whole text at once:  python -m lashon.kitengine wholetext RUN OUT [--into-database]

RUN is a finished run (intake-2/sureness.tsv, language.duckdb); nothing in it is changed. The ties that are sure stay fixed; every OTHER word
is sought by ONE number for the whole text, the length of its shortest description: a word is either unexplained (its stem from the list of
unexplained stems) or tied to a source word of its verse (how often that dictionary word is said at all, how far it stands from where the
neighbours' sure ties point, whether another word holds it already; then the stem given that dictionary word, the end given its class).
The counts pay for themselves by their first uses, so a chance pairing is dear and a pairing that comes again is cheap. The search draws
every open word again and again from its options' prices. One search locks frequent words together by luck; the mean of several that start
apart does not (on invented languages with mixed-up verses: up to 2,500 false ties from one, 0 to 2 from six), so `chains` of them are averaged.
The held verses are read at the end and never counted.

That mean is then JOINED with the intake's own chance by fixed weights (settings `wholetext`), for words without a sure tie only.
OUT/frame.tsv     the clause frame (framewitness.py): word, the piece of the verse it stands in, each source clause matched to that piece; in the
                  database as the table `frame`. A pair inside the matched clause weighs more, one beside it or further off less (`join_frame`)
OUT/ties.tsv      word, source, the intake's chance, the whole text's chance, the joined chance (per mille), sureness 2 / 1, held
OUT/report.json   counts
With --into-database (the one command's last step) the same rows also become the table `tie_whole` of the run's own database."""
import array, json, math, os, subprocess, tempfile, collections as C
from multiprocessing import Pool
from pathlib import Path
from . import framewitness
from .engine import SET, merged
W = SET["wholetext"]
M64 = (1 << 64) - 1

class Lots:
    """The drawing of lots (SplitMix64), the same here and in the Rust program (rust/src/bin/lashon-wholetext.rs): both give the same shares to the last bit."""
    def __init__(self, seed): self.s = seed
    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64; z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64; z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64; return z ^ (z >> 31)
    def random(self): return (self.next() >> 11) * (1.0 / 9007199254740992.0)
    def shuffle(self, x):
        for i in range(len(x) - 1, 0, -1): j = self.next() % (i + 1); x[i], x[j] = x[j], x[i]

def program():
    p = Path(os.environ.get("LASHON_WHOLETEXT") or Path(__file__).parent / "rust/target/release/lashon-wholetext")
    return p if SET.get("solver", "rust") == "rust" and p.exists() else None

def bucket(d):
    a = abs(d); return (0 if a == 0 else 1 if a == 1 else 2 if a == 2 else 3 if a <= 4 else 4 if a <= 8 else 5) * (1 if d >= 0 else -1)

def expected(v):
    """Where each word's source word is looked for: between the places of the nearest fixed neighbours."""
    W, S = v["words"], v["src"]; fx = [(i, w[2]) for i, w in enumerate(W) if w[2] is not None]; out = []
    for i in range(len(W)):
        l = max((t for t in fx if t[0] < i), default=(-1, -1)); r = min((t for t in fx if t[0] > i), default=(len(W), len(S)))
        out.append(l[1] + (r[1] - l[1]) * (i - l[0]) / (r[0] - l[0]))
    return out

class Text:
    def __init__(self, verses, seed=0):
        self.V, self.rng = verses, Lots(seed); live = [v for v in verses if not v["held"]]
        self.bare = C.Counter(w[0] for v in live for w in v["words"]); self.nb = sum(self.bare.values()); self.types = len(self.bare) + 1
        self.ends = C.Counter(w[1] for v in live for w in v["words"])
        self.occ = C.Counter(x for v in live for x, _ in v["src"])
        self.cs, self.cl, self.ce, self.cc = C.Counter(), C.Counter(), C.Counter(), C.Counter()      # (lex, stem), lex, (class, end), class
        self.un, self.nu, self.ue = C.Counter(), 0, C.Counter(); self.dist = C.Counter({bucket(d): 1 for d in range(-9, 10)}); self.tied = self.again = 0
        for v in verses:
            v["exp"] = expected(v); v["at"] = [w[2] for w in v["words"]]; v["use"] = C.Counter(a for a in v["at"] if a is not None)
        for v in live:
            for i, w in enumerate(v["words"]): self.move(v, i, v["at"][i], 1)
    def bg(self, s): return (self.bare.get(s, 0) + .5) / (self.nb + .5 * self.types)
    def bge(self, e): return (self.ends.get(e, 0) + .5) / (self.nb + .5 * len(self.ends) + .5)
    def move(self, v, i, a, k):
        s, e, _ = v["words"][i]
        if a is None: self.un[s] += k; self.nu += k; self.ue[e] += k; return
        x, c = v["src"][a]; self.cs[x, s] += k; self.cl[x] += k; self.ce[c, e] += k; self.cc[c] += k; self.dist[bucket(a - v["exp"][i])] += k; self.tied += k
        if v["use"][a] > (1 if v["at"][i] == a else 0): self.again += k
    def options(self, v, i):
        """[(source place or None, share)] of one word, itself not counted."""
        s, e, _ = v["words"][i]; n = self.nu + self.tied; q = (self.nu + 1) / (n + 2); b, be = self.bg(s), self.bge(e)
        out = [q * (self.un[s] + W["back_unexplained"] * b) / (self.nu + W["back_unexplained"]) * (self.ue[e] + W["back_end"] * be) / (self.nu + W["back_end"])]
        rho = (self.again + 1) / (self.tied + 20); nd = sum(self.dist.values()); ws = []
        for a, (x, c) in enumerate(v["src"]):
            taken = v["use"][a] - (v["at"][i] == a)
            ws.append(min(1.0, (self.cl[x] + .5) / (self.occ[x] + 1)) * self.dist[bucket(a - v["exp"][i])] / nd * (rho if taken > 0 else 1.0))
        z = sum(ws) or 1.0
        for a, (x, c) in enumerate(v["src"]):
            out.append((1 - q) * ws[a] / z * (self.cs[x, s] + W["back_stem"] * b) / (self.cl[x] + W["back_stem"]) * (self.ce[c, e] + W["back_end"] * be) / (self.cc[c] + W["back_end"]))
        return out
    def run(self, warm, sweeps):
        spots = [(v, i) for v in self.V if not v["held"] for i, w in enumerate(v["words"]) if w[2] is None]; mean = {}
        for t in range(warm + sweeps):
            self.rng.shuffle(spots)
            for v, i in spots:
                a = v["at"][i]; self.move(v, i, a, -1)
                if a is not None: v["use"][a] -= 1
                v["at"][i] = None; p = self.options(v, i); z = sum(p); r = self.rng.random() * z; k = 0
                while k < len(p) - 1 and r >= p[k]: r -= p[k]; k += 1
                a = None if k == 0 else k - 1
                if a is not None: v["use"][a] += 1
                v["at"][i] = a; self.move(v, i, a, 1)
                if t >= warm:
                    m = mean.setdefault((id(v), i), [0.0] * len(p))
                    for j, x in enumerate(p): m[j] += x / z / sweeps
        self.found = [(v, i, mean[id(v), i]) for v in self.V if not v["held"] for i, w in enumerate(v["words"]) if w[2] is None]
        for v in self.V:
            if v["held"]:
                for i, w in enumerate(v["words"]):
                    if w[2] is None: p = self.options(v, i); z = sum(p); self.found.append((v, i, [x / z for x in p]))
        return self.found
    def held_bits(self):
        """Bits a word on the held verses' open words: as the kit reads them, and from the bare word list alone."""
        a = b = n = 0
        for v in self.V:
            if v["held"]:
                for i, w in enumerate(v["words"]):
                    if w[2] is None: a -= math.log2(sum(self.options(v, i))); b -= math.log2(self.bg(w[0]) * self.bge(w[1])); n += 1
        return (a / n, b / n, n) if n else (0, 0, 0)

def load(run):
    """The verses of a run, its sure ties fixed; the intake's chances; the words with a sure tie and the source words they hold."""
    import duckdb
    from .answer import held_verses
    run = Path(run); con = duckdb.connect(str(run / "language.duckdb"), read_only=True); held = held_verses(run); S = C.defaultdict(list); P = {}; ties = C.defaultdict(list); chance = {}; r = []
    for b, ch, v, f1, lex, cl in con.execute("select f78, f79, f80, f1, f6, f8 from s_word where ed = ? order by f78, f79, f80, f81, f1", (SET["answers"]["source_edition"],)).fetchall(): S[b, ch, v].append((f1, lex, cl))
    for w, k, l, kind in con.execute("select word_id, k, letters, kind from part order by word_id, k").fetchall():
        d = P.setdefault(w, ["", ""]); first = kind == "stem" and not d[0]; d[0 if first else 1] += l if first else "+" + l
    with open(run / "intake-2" / "sureness.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            x = l.rstrip("\n").split("\t"); k = (int(x[1]), int(x[2])); c = int(x[-2]); chance[k] = max(c, chance.get(k, 0))
            if int(x[-1]) >= 2: r.append((-c, *k))
    for _, w, s in sorted(r): ties[w].append(s)
    n = {tuple(k): c for *k, c in con.execute("select book, chapter, verse, count(*) from word group by 1, 2, 3").fetchall()}
    for k, more in merged(n, {k: len(x) for k, x in S.items()}).items():
        for m in more: x = S.pop(m); S[k] = x + S[k] if m < k else S[k] + x
    V = {}
    for w, l, b, ch, v in con.execute("select word_id, letters, book, chapter, verse from word order by book, chapter, verse, n").fetchall():
        if (b, ch, v) not in S: continue
        src = S[b, ch, v]; d = V.setdefault((b, ch, v), {"src": [(x, cl) for _, x, cl in src], "ids": [f for f, _, _ in src], "words": [], "wid": [], "more": C.Counter(), "held": (b, ch, v) in held})
        at = {f: j for j, f in enumerate(d["ids"])}; t = [at[s] for s in ties.get(w, ()) if s in at]; st, en = P.get(w, (l, "")); d["words"].append((st or l, en, t[0] if t else None)); d["wid"].append(w)
        for j in t[1:]: d["more"][j] += 1
    return list(V.values()), chance, ties

def fixed_uses(T):
    """A source word that several sure words hold counts as held once more for each of the others."""
    for v in T.V: v["use"].update(v["more"])
    return T

def chain(job):
    """One search in Python: the reference."""
    T = fixed_uses(Text(load(job[0])[0], job[1])); return [p for _, _, p in T.run(W["warm"], W["sweeps"])]

def fast(V, exe, chains, threads):
    """All searches in the Rust program: the shares of every open word, already averaged, in the order Text.run gives them."""
    L, S, E, K = {}, {}, {}, {}; n = lambda d, x: d.setdefault(x, len(d))
    with tempfile.TemporaryDirectory(prefix="lashon-wholetext-") as d:
        with open(d + "/in", "w", encoding="utf-8") as f:
            f.write(f"P {W['back_stem']} {W['back_unexplained']} {W['back_end']} {W['warm']} {W['sweeps']} {chains} 0 {threads}\n")
            for v in V:
                f.write(f"V {int(v['held'])}\n"); f.writelines(f"S {n(L, x)} {n(K, c)} {v['more'][j]}\n" for j, (x, c) in enumerate(v["src"]))
                f.writelines(f"W {n(S, s)} {n(E, e)} {-1 if t is None else t}\n" for s, e, t in v["words"])
        subprocess.run([str(exe), d + "/in", d + "/out"], check=True); a = array.array("d"); a.frombytes(open(d + "/out", "rb").read())
    out, k = [], 0
    for v, _ in spots(V): out.append(a[k:k + len(v["src"]) + 1]); k += len(v["src"]) + 1
    assert k == len(a); return out

def spots(V):
    """The open words in the order of the search's answer: the read verses, then the held ones."""
    return [(v, i) for h in (False, True) for v in V if bool(v["held"]) == h for i, w in enumerate(v["words"]) if w[2] is None]

def search(V, run):
    n, exe = W["chains"], program(); threads = min(n, W["at_once"], os.cpu_count() or 1)
    if exe: got = fast(V, exe, n, threads)
    else:
        with Pool(threads) as pool: G = pool.map(chain, [(str(run), c) for c in range(n)], chunksize=1)
        got = [[sum(g[k][j] for g in G) / n for j in range(len(G[0][k]))] for k in range(len(G[0]))]
    return {v["wid"][i]: p for (v, i), p in zip(spots(V), got)}

def weigh(V, chance, ties, got, frame):
    """The two chances of every pair of a word without a sure tie, joined into one by fixed weights; with a frame, the clause has its say.
    -> {word: (chance, source word, the intake's, the whole text's)}, the best of each word."""
    lo = lambda x: math.log((x + 5) / (1010 - x)) / 3; J = W["join"]; F = W["join_frame"]; CO = set(W["content"]); taken = {s for t in ties.values() for s in t}; out = {}
    for v in V:
        fr = frame.get(id(v)); by = C.defaultdict(list)           # source word -> the places of the words that hold it surely
        for i, w in enumerate(v["wid"]):
            for s in ties.get(w, ()): by[s].append(i)
        for i, w in enumerate(v["wid"]):
            if v["words"][i][2] is not None: continue
            best = None
            for j, s in enumerate(v["ids"]):
                a, b = chance.get((w, s), 0), round(1000 * got[w][j + 1]); y = fr.vote(j, i) if fr else ""; K = F if y else J
                near = {abs(k - i) for k in by.get(s, ())}      # one source word said with two words side by side: common; with two words far apart: rare
                z = K["all"] + K["intake"] * lo(a) + K["whole"] * lo(b) + K["held already"] * (s in taken) + K["grammar"] * (v["src"][j][1] not in CO) + (K[y] if y else 0) + K["held beside"] * (1 in near) + K["held two off"] * (2 in near); c = 1 / (1 + math.exp(-z))
                if best is None or c > best[0]: best = (c, s, a, b)
            if best: out[w] = best
    return out

def frames(V, ties, piece):
    """The clause frame of every verse whose pieces are known. (New ties taken back to match the clauses again change next to nothing: tried 2026-12-27.)"""
    of = framewitness.clauses() if piece else {}; out = {}
    for v in V:
        if v["ids"] and v["wid"] and all(w in piece for w in v["wid"]):
            at = {s: i for i, s in enumerate(v["ids"])}
            out[id(v)] = framewitness.Frame([piece[w] for w in v["wid"]], [of.get(str(s), 0) for s in v["ids"]],
                                            {j: [at[s] for s in ties[w] if s in at] for j, w in enumerate(v["wid"]) if w in ties})
    return out

def main(run, out, into=False, piece=None):
    out = Path(out); out.mkdir(parents=True); V, chance, ties = load(run); got = search(V, run); piece = framewitness.pieces_of(run) if piece is None else piece; rep = C.Counter()
    frame = frames(V, ties, piece); best = weigh(V, chance, ties, got, frame); rep["verses with a frame"] = sum(x.speaks for x in frame.values())
    with open(out / "ties.tsv", "w", encoding="utf-8") as f, open(out / "frame.tsv", "w", encoding="utf-8") as fr:
        f.write("word\tsource\tthe intake\tthe whole text\tchance\tsureness\theld\n"); fr.write("word\tpiece\tclause\n"); of = framewitness.clauses() if frame else {}
        for v in V:
            F = frame.get(id(v))
            if F: named = {k: of.get(str(s), 0) for s, k in zip(v["ids"], F.where)}
            for i, w in enumerate(v["wid"]):
                rep["words"] += 1
                if F:
                    for k in sorted(F.whole()[F.piece[i]]): fr.write(f"{w}\t{F.piece[i]}\t{named[k]}\n")
                if v["words"][i][2] is not None: rep["with a sure tie before"] += 1; continue
                b = best.get(w); k = next((g for lim, g in W["sureness"] if b and b[0] >= lim), 0)
                if k: rep[f"tied at sureness {k}"] += 1; f.write("\t".join(map(str, (w, b[1], b[2], b[3], round(1000 * b[0]), k, int(v["held"])))) + "\n")
    if into:
        import duckdb
        con = duckdb.connect(str(Path(run) / "language.duckdb")); con.execute("create table tie_whole (word_id bigint, source_id bigint, intake integer, whole integer, chance integer, sure integer, held integer)")
        con.execute(f"insert into tie_whole select * from read_csv('{out / 'ties.tsv'}', delim='\t', header=true)")
        con.execute(f"create table frame as select word::bigint as word_id, piece::integer as piece, clause::bigint as clause_id from read_csv('{out / 'frame.tsv'}', delim='\t', header=true, all_varchar=true)"); con.close()
    rep = dict(rep); json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
