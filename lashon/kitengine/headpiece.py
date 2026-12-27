"""Small source words written inside another word: 'not', a pronoun, a preposition as a beginning, an ending or a piece of the word that renders the word they hang on.

  headpiece RUN OUT [--into-database]   ->  OUT/ties.tsv     source, word, piece, per mille (the piece's worth), sureness (2 | 1), held (0 | 1)
                                            OUT/pieces.tsv   source word, piece, per mille, places with it, share with it, share without it
                                            OUT/report.json  counts

A small source word (settings headpiece / not_small names the classes that are not) hangs on a head (tree field 76). Where the head has a sure tie, the word tied to it
either carries the small word or not. A piece (letters at the beginning, at the end, at both, or inside; the program knows no language) is taken for the small word when it
is far more common in the words of heads that HAVE it than in the words of heads of the same classes that do not:
  worth = 1 - (share without it) / (share with it)
and only when it stands in many different words, under many different heads, none of which holds much of it: else it is a stem or a name. Learned from the verses read;
the held-back verses only get ties. Only a source word without any sure tie gets one; every tie names its piece, so all of it can be taken out in one step. The word may
have a tie of its own besides: one word then answers several source words. With --into-database the ties also become the table `tie_head` of the run's own database."""
import collections as C, json, math
from pathlib import Path
from .engine import SET
H = SET["headpiece"]

def pieces_of(w, longest=None):
    """Every piece a word could carry: {(where, letters)}; at least two letters are always left for the word itself."""
    n = len(w); S = set(); longest = longest or H["longest"]
    for a in range(1, longest + 1):
        if n > a + 1: S |= {("begin", w[:a]), ("end", w[-a:])}
        for b in range(1, longest):
            if a < longest and n > a + b + 1: S.add(("both", w[:a] + ".." + w[-b:]))
    for k in range(2, longest + 1):
        for x in range(2, n - k): S.add(("inside", w[x:x + k]))
    return S

def learn(having, lacking, cut=pieces_of):
    """having: [(word, head's dictionary word)] for the heads that have the small word, lacking: [word] for those that do not.
    {piece: (worth, places, share with, share without)} of the pieces that pass."""
    m, n = len(having), len(lacking)
    if m < H["min_heads_seen"] or not n: return {}
    y, z, words, heads, good = C.Counter(), C.Counter(), C.defaultdict(set), C.defaultdict(C.Counter), {}
    for w, lx in having:
        for p in cut(w): y[p] += 1; words[p].add(w); heads[p][lx] += 1
    for w in lacking: z.update(p for p in cut(w) if p in y)
    for p, a in y.items():
        if a < H["min_places"] or len(words[p]) < H["min_words"] or len(heads[p]) < H["min_heads"] or max(heads[p].values()) > H["most_of_one_head"] * a: continue
        without = (z[p] + 1) / (n + 1); worth = 1 - without / (a / m)
        if worth >= H["sureness"][-1][0]: good[p] = (worth, a, a / m, without)
    return good

def best(w, good, cut=pieces_of):
    """The piece of this word that is worth most (the more common one of two equals), or None."""
    return max(((good[p][0], good[p][1], p) for p in cut(w) if p in good), default=None)

def ties(source, tied, word, held=frozenset()):
    """source: {id: (dictionary word, class, head id)}; tied: {source id: {word id}} the sure ties; word: {word id: letters}; held: the held-back source ids.
    ([(source id, word id, piece, worth, sureness)], {small word: its pieces})."""
    same = {x: g[0] for g in H["one_word"] for x in g}; big = set(H["not_small"]); K = C.defaultdict(list); memo = {}; out, kept = [], {}
    def cut(w):
        if w not in memo: memo[w] = pieces_of(w)
        return memo[w]
    for i, (lx, cl, h) in source.items():
        if h in source and cl not in big: K[same.get(lx, lx)].append(i)
    for k, I in sorted(K.items(), key=lambda x: (-len(x[1]), x[0]))[:H["most_common"]]:
        have = {source[i][2] for i in I}; cls = C.Counter(source[h][1] for h in have); cls = {c for c, n in cls.items() if n >= H["class_share"] * len(have)}
        A = [(word[w], source[h][0]) for h in sorted(have) if h not in held for w in sorted(tied.get(h, ()))]
        B = [word[w] for h in sorted(tied) if h in source and h not in have and h not in held and source[h][1] in cls for w in sorted(tied[h])]
        good = learn(A, B, cut)
        if not good: continue
        kept[k] = good
        for i in I:
            if tied.get(i): continue
            got = max(((t, -w) for w in tied.get(source[i][2], ()) for t in [best(word[w], good, cut)] if t), default=None)
            if got: (worth, _, p), w = got[0], -got[1]; out.append((i, w, p, worth, next(s for lim, s in H["sureness"] if worth >= lim)))
    return sorted(out), kept

def main(run, out, into=False):
    import duckdb
    run, out = Path(run), Path(out); db = run / "language.duckdb"
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(db), read_only=not into); q = lambda s, *a: con.execute(s, a).fetchall()
    if into and q("select count(*) from information_schema.tables where table_name = 'tie_head'")[0][0]: raise SystemExit("the database has a table tie_head already")
    verse = "(book * 1000 + chapter) * 1000 + verse"; here = {v for v, in q(f"select distinct {verse} from word")}; word = dict(q("select word_id, letters from word")); tied = C.defaultdict(set)
    number = lambda i: i // 1000 - H["first_text"]
    source = {i: (lx, cl, h) for i, lx, cl, h in q("select f1, f6, f8, f76 from s_word where ed = ?", SET["answers"]["source_edition"]) if number(i) in here}
    for t in ("tie", "tie_whole"):
        for w, s in q(f"select distinct word_id, source_id from {t} where sure >= 2"):
            if w in word: tied[s].add(w)
    back = set(); names = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(Path(__file__).parent / "data" / "books.tsv"))[1:]}
    for l in list(open(run / "in-3" / "words.tsv", encoding="utf-8"))[1:]:
        _, v, part, *_ = l.split("\t", 3)
        if part != "read": bk, cv = v.split(); ch, vs = map(int, cv.split(":")); back.add((names[bk] * 1000 + ch) * 1000 + vs)
    held = {i for i in source if number(i) in back}; T, kept = ties(source, tied, word, held); out.mkdir(parents=True)
    with open(out / "ties.tsv", "w", encoding="utf-8") as f:
        f.write("source\tword\tpiece\tworth\tsureness\theld\n"); f.writelines(f"{i}\t{w}\t{p[0]} {p[1]}\t{round(1000 * x)}\t{s}\t{int(i in held)}\n" for i, w, p, x, s in T)
    with open(out / "pieces.tsv", "w", encoding="utf-8") as f:
        f.write("small\tpiece\tworth\tplaces\twith\twithout\n")
        for k, good in kept.items(): f.writelines(f"{k}\t{p[0]} {p[1]}\t{round(1000 * x)}\t{a}\t{r:.4f}\t{r0:.4f}\n" for p, (x, a, r, r0) in sorted(good.items(), key=lambda g: (-g[1][0] * math.log(g[1][1]), g[0])))
    if into: con.execute("create table tie_head (source_id bigint, word_id bigint, piece varchar, worth integer, sure integer, held integer)"); con.execute(f"insert into tie_head select * from read_csv('{out / 'ties.tsv'}', delim='\t', header=true, quote='')")
    con.close(); n = C.Counter(s for *_, s in T); rep = {"small source words with pieces": len(kept), "new ties, sure": n[2], "new ties, likely": n[1]}
    json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
