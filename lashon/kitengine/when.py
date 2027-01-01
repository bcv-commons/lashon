"""When does it stand there? For a piece or a small word that is there in some places and not in others: which one or two facts of the source decide. A readable rule with its counts.

  when WORDS.tsv|RUN SLOTS OUT [--questions=FILE]      the text in its cut and its ties, as for `ask`

What is asked is data, the (when NAME (of (FIELD VALUE...)...) (facts F...) (beside N CONDITION)... (kind V QUERY)...) entries of the questions file:
  of       the source words whose places are compared, for instance the objects
  facts    fields of the word itself                         head      fields of the word it hangs on
  beside   a word that hangs on it and has these values is a fact of its own: field 557, value N          kind   the word is in the answer of a stored query: field 556, value V
  order    where it stands in the LANGUAGE: field 567, before (1) or after (2) the word it hangs on; field 568, value 1: the last word of its verse. Not for a small word beside it
  next     the verb that follows in the language's own sentence: field 569, the same subject (1), another (2), or no verb follows in the verse (3); and its fields F, written >F=V
A rule is a tree of at most `deep` facts; each fact must win `bits` bits. It is learned on one half of the verses and tried on the other, both ways: `explains` is the share of the
uncertainty it takes away there, the lower of the two; under `explains` nothing is written. A piece that goes with one dictionary word is not asked.
  when.tsv    question, letters, place, where, explains, if (field=value of the word, ^field=value of its head, >field=value of the next verb, ! before it: not so), seen, of: one line for each leaf of the rule
  when.json   per question: cases, pieces asked, pieces with a rule, and with a rule when the same pieces are dealt out by chance among the cases"""
import collections as C, json, math, random
from pathlib import Path
from . import asker, engine, sexp, slots

R = {"seen": 60, "most": .93, "one word": .25, "words": 15, "bits": 6, "side": 25, "explains": .05, "deep": 2}
ent = lambda a, n: 0 if a in (0, n) or not n else -(a / n * math.log2(a / n) + (1 - a / n) * math.log2(1 - a / n))
bits = int.bit_count

def entries(path=None):
    """{name: {what: [its lines]}}"""
    E = {}
    for e, _ in sexp.parse(Path(path or asker.file()).read_text(encoding="utf-8")):
        if e[0] == "when":
            d = E[e[1]] = C.defaultdict(list)
            for x in e[2:]: d[x[0]].append(x[1:])
    return E

def facts(e, src, kids, cache=None):
    """{source word asked: {fact}}"""
    from .answer import key
    has = lambda w, c: all(w.get(str(f), "0") in {str(v) for v in vs} for f, *vs in c); own, head = ([str(f) for z in e[k] for f in z] for k in ("facts", "head")); kind = {}
    for v, *q in e["kind"]:
        f = Path(cache or engine.SET["paths"].get("question_cache") or ".") / (key(q) + ".tsv")
        if f.exists(): kind[v] = {l.strip() for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")}
    out = {}
    for g, w in src.items():
        if not has(w, e["of"][0] if e["of"] and isinstance(e["of"][0][0], list) else e["of"]): continue
        h = src.get(w.get("76"), {}); out[g] = {f"{f}={w[f]}" for f in own if w.get(f, "0") != "0"} | {f"^{f}={h[f]}" for f in head if h.get(f, "0") != "0"}
        out[g] |= {f"557={n}" for n, *c in e["beside"] if any(has(src[x], c) for x in kids.get(g, ()))} | {f"556={v}" for v, s in kind.items() if g in s}
    return out

def around(e, W, src, L):
    """{source word: {fact}} by the order of the language's own words: see `order` and `next`. A source word tied to several words counts where it stands first."""
    at, verbs, out = {}, C.defaultdict(dict), C.defaultdict(set); ask = [str(f) for z in e["next"] for f in z]
    for v, t, p, g, q in L:
        if q >= asker.R["tie"] and g in src and t in W.get(v, ()): at[g] = min(at.get(g, (v, t)), (v, t))
    for g, (v, t) in at.items():
        if src[g].get("8") == slots.VERB: verbs[v][t] = min(verbs[v].get(t, g), g, key=lambda x: (len(x), x))
        if "order" in e:
            h = at.get(src[g].get("76"))
            if h and h[0] == v and h[1] != t: out[g].add(f"567={1 if t < h[1] else 2}")
            if t == max(W[v]): out[g].add("568=1")
    if "next" in e:
        for v, z in verbs.items():
            T = sorted(z)
            for a, b in zip(T, T[1:] + [None]):
                x, y = src[z[a]], src[z[b]] if b is not None else {}; s = (x.get("525", "0"), y.get("525", "0"))
                out[z[a]] |= {"569=3"} if b is None else ({f"569={1 if s[0] == s[1] else 2}"} if "0" not in s else set()) | {f">{f}={y[f]}" for f in ask if y.get(f, "0") != "0"}
    return out

def tree(Y, M, F, deep):
    """Y: the cases with the piece, M: the cases, F: {fact: cases}, all as bit sets. (fact, with it, without it) or (seen, of)."""
    n, a = bits(M), bits(Y & M); best = (R["bits"], None)
    if deep:
        for k, f in F.items():
            m = bits(f & M)
            if R["side"] <= m <= n - R["side"]: j = bits(f & M & Y); best = max(best, (ent(a, n) * n - m * ent(j, m) - (n - m) * ent(a - j, n - m), k), key=lambda z: z[0])
    k = best[1]; return (k, tree(Y, M & F[k], F, deep - 1), tree(Y, M & ~F[k], F, deep - 1)) if k else (a, n)

def leaves(t, M, F, way=()):
    return leaves(t[1], M & F[t[0]], F, (*way, t[0])) + leaves(t[2], M & ~F[t[0]], F, (*way, "!" + t[0])) if len(t) == 3 else [(way, t, M)]

def explains(Y, H, F):
    """Learned on one half, tried on the other: the lower share of the uncertainty taken away."""
    out = []
    for a, b in ((0, 1), (1, 0)):
        cost = lambda p, y, n: -(y * math.log2(p) + (n - y) * math.log2(1 - p)); p0 = (bits(Y & H[a]) + 1) / (bits(H[a]) + 2); all_ = cost(p0, bits(Y & H[b]), bits(H[b]))
        now = sum(cost((s + 1) / (o + 2), bits(Y & M & H[b]), bits(M & H[b])) for _, (s, o), M in leaves(tree(Y, H[a], F, R["deep"]), H[a] | H[b], F)); out.append(1 - now / all_ if all_ else 0)
    return min(out)

def rules(X, facts, lemma):
    """X: [(source word, half, signs)]. [(sign, explains, leaves)], how many signs were asked, and the rules found by chance."""
    X = [x for x in X if x[0] in facts]; F, Y, L = C.defaultdict(int), C.defaultdict(int), C.defaultdict(C.Counter); H = [0, 0]
    for i, (g, h, z) in enumerate(X):
        H[h] |= 1 << i
        for k in facts[g]: F[k] |= 1 << i
        for y in set(z): Y[y] |= 1 << i; L[y][lemma(g)] += 1
    F = {k: F[k] for k in sorted(F)}; ask = [y for y, b in Y.items() if R["seen"] <= bits(b) <= R["most"] * len(X) and len(L[y]) >= R["words"] and L[y].most_common(1)[0][1] <= R["one word"] * bits(b)]; out = []; chance = 0; rng = random.Random(1)
    for y in ask:
        near = {k: f for k, f in F.items() if not (y[0] and k.startswith(("567=", "568=", "569=")))}      # a neighbour word: where the verse ends or the other word stands says only whether there is room for it
        e = explains(Y[y], H, near); d = sum(1 << i for i in rng.sample(range(len(X)), bits(Y[y]))); chance += explains(d, H, near) >= R["explains"]
        if e >= R["explains"]: out.append((y, round(e, 2), [(w, t) for w, t, _ in leaves(tree(Y[y], H[0] | H[1], near, R["deep"]), H[0] | H[1], near)]))
    return sorted(out, key=lambda z: (-z[1], str(z[0]))), len(ask), chance, len(X)

def main(path, slots_dir, out, questions=None, source=None, cache=None):
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = source.w; W = slots.words(path); kids = C.defaultdict(list)
    for g, w in src.items(): kids[w.get("76")].append(g)
    with open(Path(slots_dir) / "links.tsv", encoding="utf-8") as f:
        next(f); L = [(v, int(t), int(p), g, int(q)) for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f) if k == "word"]
    X = asker.cases(W, src, L); rep = {}; out.mkdir(parents=True)
    with open(out / "when.tsv", "w", encoding="utf-8") as f:
        f.write("question\tletters\tplace\twhere\texplains\tif\tseen\tof\n")
        for n, e in entries(questions).items():
            G, more = facts(e, src, kids, cache), around(e, W, src, L) if {"order", "next"} & set(e) else {}
            Z, asked, chance, cases = rules(X, {g: z | more.get(g, set()) for g, z in G.items()}, lambda g: src[g].get("6")); rep[n] = {"cases": cases, "pieces asked": asked, "with a rule": len(Z), "by chance": chance}
            for (where, letters, place, *_), x, T in Z: f.writelines(f"{n}\t{letters}\t{place}\t{where}\t{x}\t{' '.join(w)}\t{s}\t{o}\n" for w, (s, o) in T)
    json.dump(rep, open(out / "when.json", "w"), indent=1); return rep
