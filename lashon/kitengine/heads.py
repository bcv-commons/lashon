"""Which word each word of a translation hangs on: the links between the words of a sentence, a layer of the language's own tree.

  heads RUN OUT [--check]      ->  OUT/heads.tsv, OUT/heads.json

Two voices. The source: every tree of the source at hand (the source tree's field 76, and the files of the local path `source_heads`, fields 1, 76, 86) names the
head of the source word a word is tied to; where that head is tied surely to one other word of the same verse, the tree votes for it. The language itself: weights
learned from this one translation, from the links the trees agree on, say which words belong together here, by class, order, distance and what stands between.
A projected link stands when most trees name it (`voices` at least; the local path `head_voices` says otherwise for a source
whose further trees are often silent: with 1, one voice is enough and a second one that names another word takes the link out) AND the language's own weights give it `own` or more. It is weighed
by weights that did not learn from its verse: the verses are dealt into `folds` parts, and each part is weighed by what the others teach. A word the source says
nothing of gets a head from the weights alone, when they are sure (`alone`). No circles: the better founded link goes in first.

  heads.tsv    word, head (the tree's row ids; head 0 = nothing above it in the verse), how (1 projected, 2 by the language's weights alone), share (per thousand), sure (2: at least two trees and the
               language agree; 1: one tree and the language, or the language alone), role, relation (what the source tree says of its own
               word there, fields 84 and 85; 0 where that tree did not name this head, and for links by the weights alone)
--check learns without the held-back verses (heldback.py) and says how often the first choice of the weights is the projected head there; it writes no table.
Numbers only, no letters. Needs numpy."""
import collections as C, json, zlib
from pathlib import Path
from . import engine, orders
R = {"voices": 2, "own": .3, "alone": .9, "folds": 4, "reach": 15, "common": 150, "written": 5, "known": .2, "rounds": 4, "step": .3, "size": 1 << 20}
OPEN = {"10", "11", "20", "30"}      # nouns, names, verbs, describing words: seen as their class; the commonest other words as themselves
TOP = "top"

def trees():
    """[{source word: its head, "0" = the top, None = no head named}], the source tree first. In the other trees a missing head is silence, not a top."""
    s = engine.Source(engine.SET["paths"]["source_tree"]).w; h = orders.head_of(s); t = [{g: h.get(g, "0") for g in s}]
    for f in engine.SET["paths"].get("source_heads", ()):
        import duckdb
        t.append({str(g): str(h) if h else None for g, h in duckdb.sql(f"""select "1", coalesce(nullif("76", 0), nullif("86", 0)) from '{f}'""").fetchall()})
    return t

def read(tree):
    """(place -> form number, place -> class of the best row, place -> row id) of the written words of a tree."""
    W, cl, ids = {}, {}, {}
    with open(Path(tree) / "words.tsv", encoding="utf-8") as f:
        ix = {x: i for i, x in enumerate(next(f).rstrip("\n").split("\t"))}
        for l in f:
            r = l.rstrip("\n").split("\t"); k = tuple(int(r[ix[c]]) for c in ("78", "79", "80", "81"))
            if r[0] == r[ix["98"]]: W[k] = r[ix["67"]]; ids[k] = r[0]
            elif r[ix["8"]] not in ("0", "92"):
                s = r[ix["65"]] == "1" and r[ix["64"]] in orders.R["sure"], int(r[ix["502"]] or 0) if "502" in ix else 0
                if k not in cl or s > cl[k][0]: cl[k] = s, r[ix["8"]]
    return W, {k: v[1] for k, v in cl.items()}, ids

def votes(at, T):
    """{word: {tree number: the word it names, or TOP}} from the sure ties `at` (orders.places)."""
    of = C.defaultdict(set); out = {}
    for g, ws in at.items():
        for w in ws: of[w].add(g)
    for w, gs in of.items():
        top = [g for g in gs if T[0].get(g) not in gs]      # the one of its source words that hangs on none of the others
        if len(top) != 1: continue
        for n, t in enumerate(T):
            h = t.get(top[0])
            if h == "0": out.setdefault(w, {})[n] = TOP
            elif h and len(at.get(h, ())) == 1:
                x = next(iter(at[h]))
                if x != w and x[:3] == w[:3]: out.setdefault(w, {})[n] = x
    return out

def said(at, T, source):
    """{word: (role, relation)} of the source word the first tree votes by."""
    of = C.defaultdict(set); out = {}
    for g, ws in at.items():
        for w in ws: of[w].add(g)
    for w, gs in of.items():
        top = [g for g in gs if T[0].get(g) not in gs]
        if len(top) == 1: s = source.get(top[0], {}); out[w] = s.get("84") or "0", s.get("85") or "0"
    return out

def agreed(V, voices):
    """{word: (head or TOP, how many trees name it)}: the one most trees name; nothing when two are named equally often or by too few."""
    out = {}
    for w, v in V.items():
        b = C.Counter(v.values()).most_common(2)
        if b[0][1] >= voices and (len(b) == 1 or b[0][1] > b[1][1]): out[w] = b[0]
    return out

class Weights:
    def __init__(self, W, cl):
        self.W, self.fr = W, C.Counter(W.values()); n = C.defaultdict(C.Counter); self.memo = {}
        for k, c in cl.items(): n[W[k]][c] += 1
        few = {f for f, x in sorted(self.fr.items(), key=lambda z: (-z[1], z[0]))[:R["common"]]}; self.k = {}
        for f in self.fr:                    # a word is seen by the commonest class of its form, so that tied and untied words look alike
            c = min(n[f], key=lambda x: (-n[f][x], x)) if f in n and sum(n[f].values()) >= R["known"] * self.fr[f] else "?"
            self.k[f] = "w" + f if f in few and c not in OPEN else c
        v = C.defaultdict(list)
        for k in sorted(W): v[k[:3]].append(k)
        self.v = dict(v); self.at = {k: i for x in v.values() for i, k in enumerate(x)}
    def h(self, *a):
        if a not in self.memo: self.memo[a] = zlib.crc32("|".join(map(str, a)).encode()) % R["size"]
        return self.memo[a]
    def choices(self, w):
        """(the numbers of the weights of every choice, the choices): each word within reach, and TOP."""
        import numpy as np
        v, i, W, k_, h = self.v[w[:3]], self.at[w], self.W, self.k, self.h; f = W[w]; c = k_[f]; form = lambda g: "f" + g if self.fr[g] >= R["written"] else k_[g]; fx = form(f); out, ids = [], []
        for j in range(max(0, i - R["reach"]), min(len(v), i + R["reach"] + 1)):
            if j == i: continue
            g = W[v[j]]; k = k_[g]; s = "L" if j < i else "R"; a = abs(j - i); b = a if a < 4 else 4 if a < 7 else 5 if a < 11 else 6; m = [k_[W[x]] for x in v[min(i, j) + 1:max(i, j)]]
            out.append([h(1, c, k, s, b), h(2, c, k, s), h(3, fx, k, s), h(4, fx, s, min(a, 3)), h(5, c, k, s, "20" in m, "10" in m or "11" in m, k in m), h(6, s, b), h(7, k, b), h(8, fx, form(g))]); ids.append(v[j])
        out.append([h(9, c), h(10, fx), h(11, i == 0), h(12, len(v) < 8), h(13, "20" in [k_[W[x]] for x in v], c)] + [h(14)] * 3); ids.append(TOP)
        return np.array(out), ids
    def learn(self, cases, seed=1):
        """cases: [(choices, which one is right)] -> the weights"""
        import numpy as np
        t, G, r = np.zeros(R["size"]), np.full(R["size"], 1e-6), np.random.default_rng(seed)
        for _ in range(R["rounds"]):
            for n in r.permutation(len(cases)):
                A, y = cases[n]; p = shares(t, A); p[y] -= 1; g = np.repeat(p, A.shape[1]); x = A.ravel(); G[x] += g * g; t[x] -= R["step"] * g / np.sqrt(G[x])
        return t

def shares(t, A):
    import numpy as np
    s = t[A].sum(1); p = np.exp(s - s.max()); return p / p.sum()

def without_circles(links):
    """[(word, head, ...)], the best founded first -> ({word: link}, how many were left out because they would close a circle)"""
    out, bad = {}, 0
    for l in links:
        x = l[1]
        while x != l[0] and x in out: x = out[x][1]      # ends: what stands in `out` has no circle
        if x == l[0]: bad += 1
        else: out[l[0]] = l
    return out, bad

def main(run, out, check=False):
    out = Path(out)
    if not check and out.exists(): raise SystemExit(f"exists: {out}")
    T = trees(); W, cl, ids = read(Path(run) / "tree"); at = orders.places(Path(run) / "tree"); V = votes(at, T); P = agreed(V, min(engine.SET["paths"].get("head_voices", R["voices"]), len(T))); P = {w: x for w, x in P.items() if w in W and (x[0] == TOP or x[0] in W)}
    M = Weights(W, cl); case = {}
    for w, (h, _) in P.items():
        A, c = M.choices(w)
        if h in c: case[w] = A, c.index(h)
    if check:
        from .heldback import held, key
        from .onboard import BOOKS
        back = lambda w: held(key(BOOKS[w[0] - 1], w[1], w[2])); t = M.learn([case[w] for w in sorted(case) if not back(w)]); n = C.Counter()
        for w in P:
            if not back(w): continue
            n["projected"] += 1
            if w not in case: continue
            p = shares(t, case[w][0]); right = int(p.argmax()) == case[w][1]; n["right"] += right
            if p.max() >= R["alone"]: n["sure"] += 1; n["sure and right"] += right
        return dict(n)
    fold = lambda w: zlib.crc32("{}.{}.{}".format(*w[:3]).encode()) % R["folds"]; own = {}
    for f in range(R["folds"]):
        t = M.learn([case[w] for w in sorted(case) if fold(w) != f])
        for w in case:
            if fold(w) == f: own[w] = float(shares(t, case[w][0])[case[w][1]])
    t = M.learn([case[w] for w in sorted(case)]); n = C.Counter(words=len(W), projected=sum(h != TOP for h, _ in P.values())); links = []; tops = {}
    for w, (h, v) in P.items():
        if own.get(w, 0) < R["own"]: n["projected, not the language's own"] += 1
        elif h == TOP: tops[w] = own[w], 1, 1 + (v > 1)
        else: links.append((w, h, 1, own[w], 1 + (v > 1), v))
    for w in W:
        if w in P: continue
        A, c = M.choices(w); p = shares(t, A); j = int(p.argmax())
        if p[j] < R["alone"]: n["open"] += 1
        elif c[j] == TOP: tops[w] = float(p[j]), 2, 1
        else: links.append((w, c[j], 2, float(p[j]), 1, 0))
    links.sort(key=lambda l: (l[2], -l[5], -l[3], l[0])); L, n["left out as circles"] = without_circles(links); rows = [(w, l[1], l[2], l[3], l[4]) for w, l in L.items()] + [(w, None, h, s, u) for w, (s, h, u) in tops.items()]
    for r in rows: n[("top" if r[1] is None else "head") + (", projected" if r[2] == 1 else ", by the weights alone")] += 1
    name = said(at, T, engine.Source(engine.SET["paths"]["source_tree"]).w); what = lambda w, h, a: name.get(w, ("0", "0")) if a == 1 and h and V[w].get(0) == h else ("0", "0")
    n["with role or relation"] = sum(what(*r[:3]) != ("0", "0") for r in rows)
    out.mkdir(parents=True); (out / "heads.tsv").write_text("word\thead\thow\tshare\tsure\trole\trelation\n" + "".join(f"{ids[w]}\t{ids[h] if h else 0}\t{a}\t{round(1000 * s)}\t{u}\t{what(w, h, a)[0]}\t{what(w, h, a)[1]}\n" for w, h, a, s, u in sorted(rows, key=lambda r: r[0])), encoding="utf-8")
    rep = {"trees of the source": len(T), "rules": {k: x for k, x in R.items()}, "counts": dict(n)}; (out / "heads.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8"); return rep["counts"]
