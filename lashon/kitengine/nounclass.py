"""Noun classes and genders, found in the language alone: nouns that take the same form of 'my' also take the same form of 'this' and of 'good'. No source tree knows them.

  nounclass WORDS.tsv|RUN SLOTS OUT

An agreeing word is a describing word, a 'this', a numeral or a 'my / your' that hangs on a noun in the source (not 'his': its form may go with the owner). Its form is compared only
among nouns of the same number and case. A model with hidden classes learns which forms go together; whole pairs of noun and agreeing word are held out, so that a fixed pair of
words says nothing. The language HAS classes when two or three of them foretell the held-out forms at least `gain` bits a case better than one class does, with `nouns` nouns or more.
Against Grambank on 46 languages: 7 of 8 yes right (the eighth, Tongan, has two kinds of possessive), 33 of 34 no right, 6 languages with classes missed: so only the yes is used.
The seven had been looked at while the model was made; of the 33 others 27 no were right, 5 classes missed, and the one yes was Tongan.
  nouns.tsv       noun (the source's dictionary word), class, share, forms of it in the text        only when the language has classes
  agree.tsv       source (dictionary word of the agreeing word), class, form, seen, of: the forms that two classes or more do not share
  nounclass.json  nouns, cases, gain in bits for each number of classes, has"""
import collections as C, json, math
from pathlib import Path
from . import engine, slots

R = {"gain": .05, "nouns": 100, "numbers": (1, 2, 3, 4, 6, 8), "folds": 5, "starts": 6, "rounds": 40, "pairs": 8, "share": .8, "agree": .6}

def agreeing(x):
    return x.get("8") in ("13", "30") or x.get("8") == "12" and (x.get("70") == "2" or x.get("70") == "1" and x.get("11") in ("1", "2"))

def pairs(W, src, L):
    """[((agreeing word, its class, number and case of the noun, person, number), noun, form, form of the noun)]"""
    at, tok = {}, lambda x: "".join(str(x[p]) for p in sorted(x)); out = []
    for v, t, p, g, q in L:
        if q >= 2 and t in W.get(v, ()): at.setdefault(g, (v, t))
    for g, (v, t) in at.items():
        x = src.get(g, {}); h = x.get("76"); y = src.get(h, {})
        if y.get("8") == "10" and agreeing(x) and h in at and at[h][0] == v and at[h][1] != t:
            out.append(((x.get("6"), x["8"], y.get("12"), y.get("14"), x.get("11"), x.get("12") if x["8"] == "12" else None), y.get("6"), tok(W[v][t]), tok(W[v][at[h][1]])))
    return out

def cells(D):
    """{(noun, agreeing word): {forms}}: forms three nouns or more take, agreeing words eight or more have, nouns with two agreeing words or more"""
    cell, by, wide, two = C.defaultdict(set), C.defaultdict(set), C.defaultdict(set), C.defaultdict(set)
    for d, n, f, _ in D: cell[n, d].add(f); by[d].add(n); wide[d, f].add(n)
    cell = {(n, d): s for (n, d), v in cell.items() if len(by[d]) >= R["pairs"] and (s := {f for f in v if len(wide[d, f]) >= 3})}
    for n, d in cell: two[n].add(d[0])
    return {k: v for k, v in cell.items() if len(two[k[0]]) >= 2}

def model(cell):
    """The bits a held-out case gains with K classes over one, and the classes of the best K learned from all: (gain, classes of each noun, [(agreeing word, form)], P)"""
    try: import numpy as np
    except ImportError: raise SystemExit("noun classes need numpy: pip install 'lashon[stats]'") from None
    keys = sorted(cell, key=str); N = {n: i for i, n in enumerate(sorted({n for n, _ in keys}, key=str))}; F = {z: i for i, z in enumerate(sorted({(d, f) for (_, d) in keys for f in cell[_, d]}, key=str))}
    D = {d: i for i, d in enumerate(dict.fromkeys(d for d, _ in F))}; J = np.array([D[d] for d, _ in F]); rng = np.random.default_rng(1); pair = sorted({(n, d[0]) for n, d in keys}, key=str)
    of = dict(zip(pair, rng.integers(0, R["folds"], len(pair)))); fold = [of[n, d[0]] for n, d in keys]; total = sum(len(v) for v in cell.values())
    def learn(K, rows, seed):
        X = np.zeros((len(N), len(F)))
        for n, d in rows:
            for f in cell[n, d]: X[N[n], F[d, f]] += 1
        tot = X.sum(0); bg = (tot + .5) / (np.bincount(J, tot, len(D))[J] + .5 * np.bincount(J)[J]); Q = np.random.default_rng(seed).dirichlet([1] * K, len(N))
        for _ in range(R["rounds"]):
            A = Q.T @ X; P = (A + 2 * bg) / (np.stack([np.bincount(J, a, len(D))[J] for a in A]) + 2); L = X @ np.log(P).T + np.log((Q.sum(0) + 1) / (len(N) + K))
            m = L.max(1, keepdims=True); Q = np.exp(L - m); fit = (m[:, 0] + np.log(Q.sum(1))).sum(); Q /= Q.sum(1, keepdims=True)
        return fit, Q, P
    best = lambda K, rows: max((learn(K, rows, s) for s in range(1 if K == 1 else R["starts"])), key=lambda z: z[0]); bits = {}
    for K in R["numbers"]:
        t = 0
        for q in range(R["folds"]):
            _, Q, P = best(K, [k for k, f in zip(keys, fold) if f != q]); t += sum(math.log2(Q[N[n]] @ P[:, F[d, f]]) for (n, d), z in zip(keys, fold) if z == q for f in cell[n, d])
        bits[K] = t / max(1, total)
    gain = {K: round(float(b - bits[1]), 3) for K, b in bits.items() if K > 1}; K = max(gain, key=gain.get); _, Q, P = best(K, keys); return gain, {n: (int(Q[i].argmax()) + 1, float(Q[i].max())) for n, i in N.items()}, F, P

def main(path, slots_dir, out, source=None):
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); W = slots.words(path)
    with open(Path(slots_dir) / "links.tsv", encoding="utf-8") as f:
        next(f); L = [(v, int(t), int(p), g, int(q)) for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f) if k == "word"]
    D = pairs(W, source.w, L); cell = cells(D); nouns = {n for n, _ in cell}; rep = {"nouns": len(nouns), "cases": sum(len(v) for v in cell.values()), "has": False}; out.mkdir(parents=True)
    if len(nouns) >= R["nouns"]:
        gain, own, _, _ = model(cell); rep.update(gain=gain, has=max(gain[2], gain[3]) >= R["gain"])
        if rep["has"]:
            own = {n: z for n, z in own.items() if z[1] >= R["share"]}; names = C.defaultdict(C.Counter); n_ = C.defaultdict(C.Counter); rep["classes"] = dict(sorted(C.Counter(k for k, _ in own.values()).items()))
            for d, n, f, w in D:
                if n in own: names[n][w] += 1; n_[d[0], own[n][0]][f] += 1
            with open(out / "nouns.tsv", "w", encoding="utf-8") as f: f.write("noun\tclass\tshare\tforms\n"); f.writelines(f"{n}\t{k}\t{s:.2f}\t{' '.join(w for w, _ in names[n].most_common(4))}\n" for n, (k, s) in sorted(own.items(), key=lambda z: (z[1][0], str(z[0]))))
            with open(out / "agree.tsv", "w", encoding="utf-8") as f:
                f.write("source\tclass\tform\tseen\tof\n")
                for (d, k), c in sorted(n_.items(), key=str):
                    for w, a in c.most_common(3):
                        if a >= 3 and a >= R["agree"] * sum(n_[d, j][w] for j in rep["classes"]): f.write(f"{d}\t{k}\t{w}\t{a}\t{sum(c.values())}\n")      # the form belongs to this class
    json.dump(rep, open(out / "nounclass.json", "w"), indent=1); return rep
