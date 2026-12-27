"""The clause frame as a WITNESS of the intake:  python -m lashon.kitengine framewitness INTAKE_IN INTAKE OUT_INTAKE_IN

The text is gone through verse by verse. The language's own marks (comma, full stop, ...) cut a verse into pieces (pieces.tsv, written by the
onboarding); the source's verse is a row of clauses (its numbered groups). Pieces and clauses are matched in order: one to one, or up to
three to one, so that the lengths fit, and the sure ties of an intake already made (INTAKE/sureness.tsv) pull the piece and the clause they
join together. Then a proposed pair is confirmed when its source word stands in a clause matched to the word's piece, spoken against when it
stands further off than the next clause, and left without a word when it stands just beside. A word's own sure tie is taken away before the word is
asked about, so that no tie confirms itself. A verse with one piece or one clause says nothing. The intake measures in the text how far the
witness is to be believed. (Owner's idea of a walk clause by clause, 2026-12-27; settings `frame`.)"""
import json, random, shutil, collections as C
from pathlib import Path
from .engine import SET, DATA

STEPS = ((1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 2), (1, 0), (0, 1))

def match(a, b, ties, pull, step):
    """Pieces (lengths a) to clauses (lengths b), in order; ties: {(piece, clause): how many sure ties}. -> for each piece the set of its clauses."""
    r = sum(a) / max(1, sum(b)); INF = 1e9; m, n = len(a), len(b); D = [[INF] * (n + 1) for _ in range(m + 1)]; B = {}; D[0][0] = 0
    for i in range(m + 1):
        for j in range(n + 1):
            if D[i][j] >= INF: continue
            for x, y in STEPS:
                if i + x > m or j + y > n: continue
                t = sum(ties.get((p, k), 0) for p in range(i, i + x) for k in range(j, j + y)) if ties else 0
                c = D[i][j] + abs(sum(a[i:i + x]) - r * sum(b[j:j + y])) + step * (x + y - 2 if x and y else 2) - pull * t
                if c < D[i + x][j + y]: D[i + x][j + y] = c; B[i + x, j + y] = (x, y)
    out = [set() for _ in a]; i, j = m, n
    while (i, j) != (0, 0):
        x, y = B[i, j]
        for p in range(i - x, i): out[p] |= set(range(j - y, j))
        i, j = i - x, j - y
    return out

def clauses():
    """{source word id: the id of its smallest clause} from the source's numbered groups, beside its words."""
    import duckdb
    folder = Path(SET["paths"]["source_tree"]).parent; con = duckdb.connect(); F = SET["frame"]
    par = {g: (p, k) for g, p, k in con.execute(f"""select "1", "3", "8" from '{folder}/groups.parquet'""").fetchall()}; got = {}
    for w, p in con.execute(f"""select "1", "3" from '{SET["paths"]["source_tree"]}'""").fetchall():
        while p and par.get(p, (0, 0))[1] != F["clause"]: p = par.get(p, (0, 0))[0]
        got[str(w)] = p or 0
    return got

def pieces_of(run):
    """{word id: its piece} of a run, from its intake folder; empty when the onboarding wrote no pieces."""
    folder = next((Path(run) / x for x in ("in-3", "in-2") if (Path(run) / x / "pieces.tsv").exists()), None)
    if folder is None: return {}
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(DATA / "books.tsv"))[1:]}; at = {}; got = {}
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: z = l.split("\t", 2); b, cv = z[1].split(" "); ch, vs = cv.split(":"); at[z[0]] = ((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000
    with open(folder / "pieces.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: n, j, k = l.split(); got[(at[n] + int(j) + 1) * 100] = int(k)
    return got

class Frame:
    """One verse. where: for each source place its clause's number in the verse; piece: for each word its piece; ties: {word place: [source places]}."""
    def __init__(self, piece, clause, ties):
        F = SET["frame"]; order = []; [order.append(k) for k in clause if k not in order]; at = {k: i for i, k in enumerate(order)}
        self.piece, self.where, self.ties = piece, [at[k] for k in clause], ties; self.b = [self.where.count(i) for i in range(len(order))]; self.a = [piece.count(k) for k in range(max(piece) + 1)]
        self.T = C.Counter((piece[j], self.where[i]) for j, s in ties.items() for i in s); self.memo = {}; self.F = F; self.speaks = len(self.a) > 1 and len(self.b) > 1
    def of(self, j):
        """The clauses of word j's piece, found without the word's own ties."""
        mine = tuple(sorted((self.piece[j], self.where[i]) for i in self.ties.get(j, ())))
        if mine not in self.memo:
            T = self.T.copy(); T.subtract(mine); self.memo[mine] = match(self.a, self.b, T, self.F["pull"], self.F["step"])
        return self.memo[mine][self.piece[j]]
    def whole(self):
        """The clauses of every piece, with all ties."""
        return match(self.a, self.b, self.T, self.F["pull"], self.F["step"])
    def vote(self, i, j):
        if not self.speaks: return ""
        ks = self.of(j)
        if not ks: return ""
        d = min(abs(self.where[i] - k) for k in ks); return "1" if d == 0 else "0" if d == 1 else "-1"

def main(folder, intake, out):
    F = SET["frame"]; name = F["name"]; folder, out = Path(folder), Path(out); out.mkdir(parents=True); meta = json.load(open(folder / "witnesses.json")); assert name not in meta["witnesses"], name
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(DATA / "books.tsv"))[1:]}; uid = {}; size = C.Counter(); piece = C.defaultdict(dict); src = C.defaultdict(list); of = clauses()
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            z = l.split("\t"); b, cv = z[1].split(" "); ch, vs = cv.split(":"); uid[str((((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000 + int(z[3]) + 1) * 100)] = (z[0], int(z[3])); size[z[0]] += 1
    with open(folder / "pieces.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: n, j, k = l.split(); piece[n][int(j)] = int(k)
    with open(folder / "source.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: z = l.split("\t"); src[z[0]].append(z[2])
    place = {n: {g: i for i, g in enumerate(s)} for n, s in src.items()}; tied = C.defaultdict(lambda: C.defaultdict(list))
    with open(Path(intake) / "sureness.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            x = l.rstrip("\n").split("\t")
            if int(x[-1]) >= 2 and x[1] in uid:
                n, j = uid[x[1]]
                if x[2] in place[n]: tied[n][j].append(place[n][x[2]])
    frame = {}
    for n, s in src.items():
        if len(piece.get(n, ())) == size[n] and size[n]: frame[n] = Frame([piece[n][j] for j in range(size[n])], [of.get(g, 0) for g in s], tied[n])
    rnd = random.Random(F["lot_seed"]); lot, n_ = C.Counter(), C.Counter(); width = 8 + len(meta["witnesses"])
    with open(folder / "pairs.tsv", encoding="utf-8") as f, open(out / "pairs.tsv", "w", encoding="utf-8") as o:
        o.write(next(f).rstrip("\n") + "\t" + name + "\n")
        for l in f:
            z = l.rstrip("\n").split("\t"); fr = frame.get(z[0]); v = fr.vote(int(z[2]), int(z[1])) if fr else ""; n_[v] += 1
            if v: lot[fr.vote(int(z[2]), rnd.randrange(size[z[0]]))] += 1
            o.write("\t".join(z + [""] * (width - len(z)) + [v]) + "\n")
    for x in folder.iterdir():
        if x.name not in ("pairs.tsv", "witnesses.json") and x.is_file(): shutil.copy(x, out / x.name)
    meta["witnesses"].append(name); meta.setdefault("by lot", {})[name] = {k: lot[k] for k in ("1", "-1", "0")}
    if F["flat"]: meta.setdefault("flat", []).append(name)
    if F["dependent"]: meta.setdefault("dependent", []).append(name)
    json.dump(meta, open(out / "witnesses.json", "w"), indent=1, ensure_ascii=False)
    return {"verses with a frame": sum(x.speaks for x in frame.values()), "of": len(size), "pairs in the clause": n_["1"], "beside it": n_["0"], "further": n_["-1"], "no answer": n_[""]}
