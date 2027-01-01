"""The cutting instructions of a language, learned from its own translated text and the numbered source: no list of endings, no name of a language.

  cutlearn INDEX EDITION TEXT TREEFILES OUT [--map=VERSEMAP.json] [--chains=whole|square] [--repeat=N] [--config=OWN.json]
      OWN.json: the settings of this language where they differ from the default (settings.json, `cut`); all settings used stand in the kit's cut.json
      INDEX, EDITION: an edition whose words are linked already (part-alignments/0.1); TEXT: its folder of USJ files; TREEFILES: class and head per source word (sparse.tree_files)
      -> OUT/cut-pieces.tsv, cut-forms.tsv, cut-renders.tsv, cut.json, carried out by cutter.py

1. The links the edition has between whole words say which form renders which source word. Forms whose main partner is the same source word with a meaning of its own are a family.
2. Every form is beginning + stem + ending. A beginning or ending is cheap if many forms have it, a stem if other forms of its family have it (or, for less, forms of other families), and letters cost what they cost in this
   edition; the analysis is drawn by sampling, warm first and cold at the end. Forms whose main partner is a small word stay whole.
3. Second pass: only beginnings and endings that contrast are allowed: the same stem of a family also stands with another one or with none, in enough families.
4. Endings that are chains are cut into their pieces: `whole` = where the pieces are cheaper than the chain, `square` = where others take the place of each piece beside the other.
5. The same stem gets the same cut (`same_stem`): forms of one stem that lie in different families hear of each other.
6. The text is aligned with the pieces (eflomal, an outside program): which source words a beginning or ending renders (cut-renders.tsv). With `--repeat=N` steps 1 to 6 are done N times, each time with the links of the time before."""
import json, math, os, random, shutil, subprocess, tempfile, collections as C
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import cutter as CT, sparse as S

def sym(F, R):
    """Two directions of an alignment made one: what both have, grown by its neighbours, then links of words that have none."""
    A = F & R; U = F | R; s = {a for a, _ in A}; t = {b for _, b in A}; go = True
    while go:
        go = False
        for a, b in sorted(A):
            for da, db in ((-1, 0), (0, -1), (1, 0), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                x = (a + da, b + db)
                if x in U and x not in A and (x[0] not in s or x[1] not in t): A.add(x); s.add(x[0]); t.add(x[1]); go = True
    for x in sorted(F) + sorted(R):
        if x not in A and x[0] not in s and x[1] not in t: A.add(x); s.add(x[0]); t.add(x[1])
    return A

def eflomal(rows, samplers=2):
    """rows [(source names, target pieces)] -> per row the links {(source place, target place)}."""
    exe = shutil.which("eflomal-align") or "/opt/homebrew/bin/eflomal-align"
    if not Path(exe).exists(): raise SystemExit("the outside aligner is not here: eflomal-align")
    with tempfile.TemporaryDirectory() as d:
        for k, f in enumerate("st"): Path(d, f).write_text("".join(" ".join(x.replace(" ", "_") for x in r[k]) + "\n" for r in rows), encoding="utf-8")
        subprocess.run([exe, "--overwrite", "-m", "3", "--n-samplers", str(samplers), "-s", d + "/s", "-t", d + "/t", "-f", d + "/f", "-r", d + "/r"], check=True, capture_output=True)
        rd = lambda f: [{tuple(map(int, x.split("-"))) for x in l.split()} for l in open(d + "/" + f)]
        return [sym(x, y) for x, y in zip(rd("f"), rd("r"))]

def families(verses, links, R):
    """verses [(units [(name, class, content)], words in small letters)], links per verse -> {form: its content source word}, {form: count}."""
    n, t, content = C.defaultdict(C.Counter), C.Counter(), set()
    for (us, ws), a in zip(verses, links):
        content |= {x[0] for x in us if x[2]}; t.update(ws)
        for s, j in a: n[ws[j]][us[s][0]] += 1
    G = {}
    for w, c in n.items():
        con = [(m, x) for x, m in c.items() if x in content]; small = max([m for x, m in c.items() if x not in content and x[0] != "~"] or [0])
        if con and max(con)[0] >= small * (R["against small"] if t[w] > 2 else 1) and max(con)[0] >= R["share"] * t[w]: G[w] = max(con)[1]
    return G, t

def analyse(G, R, allow=None):
    """{form: (beginning, stem, ending)}, the counts of beginnings and of endings, what each letter costs."""
    rnd = random.Random(R["seed"]); F = sorted(w for w in G if any(c.isalpha() for c in w)); lc = C.Counter(ch for w in F for ch in w); N = sum(lc.values()); bits = {c: -math.log(n / N) for c, n in lc.items()}
    size = C.Counter(G[w] for w in F); st = C.defaultdict(C.Counter); every = C.Counter(); P, E, an, cost = C.Counter(), C.Counter(), {}, {}; n = max(1, len(F))
    def b(s):
        x = cost.get(s)
        if x is None: x = cost[s] = math.exp(-sum(bits[c] for c in s) - 1)
        return x
    cand = {w: [(i, j) for i in range(0, min(R["longest beginning"], len(w) - 2) + 1) for j in range(max(i + 2, len(w) - R["longest ending"]), len(w) + 1)] if len(w) > 2 else [(0, len(w))] for w in F}
    if allow: cand = {w: [(i, j) for i, j in c if (not i or w[:i] in allow[0]) and (j == len(w) or w[j:] in allow[1])] for w, c in cand.items()}
    def put(w, i, j, d): st[G[w]][w[i:j]] += d; every[w[i:j]] += d; P[w[:i]] += d; E[w[j:]] += d
    for w in F: an[w] = (0, len(w)); put(w, 0, len(w), 1)
    for r in range(R["rounds"]):
        T = max(0.0, 1 - r / R["warm rounds"]); rnd.shuffle(F)
        for w in F:
            g = G[w]; put(w, *an[w], -1); best = []
            for i, j in cand[w]:
                p, s, q = w[:i], w[i:j], w[j:]; k = st[g][s]
                if k <= 0 and every[s] >= R["elsewhere"] and j - i >= 3: k = R["elsewhere counts"]      # a stem known from other families
                c = -math.log((P[p] + 5 * b(p)) / (n + 4)) - math.log((E[q] + 5 * b(q)) / (n + 4)) - math.log((k + b(s)) / size[g]) + (R["margin"] if (p or q) and k <= 0 else 0); best.append((c, i, j))
            m = min(best)
            if T > 0: m = rnd.choices(best, [math.exp(-(c - m[0]) / T) for c, _, _ in best])[0]
            an[w] = m[1:]; put(w, *m[1:], 1)
    return {w: (w[:i], w[i:j], w[j:]) for w, (i, j) in an.items()}, P, E, bits

def allowed(G, an, R):
    """The beginnings and the endings that contrast, and chains of them."""
    out = []
    for side in (0, 2):
        has = C.defaultdict(set)
        for w, v in an.items(): has[G[w], v[1]].add(v[side])
        g, ok, al = C.defaultdict(set), C.Counter(), C.Counter()
        for w, v in an.items():
            x = v[side]
            if x:
                c = len(has[G[w], v[1]]) > 1; al[x] += 1; ok[x] += c
                if c: g[x].add(G[w])
        A = {x for x in al if len(g[x]) >= R["contrast families"] and ok[x] >= R["contrast share"] * al[x]}
        def chain(x):
            r = [True] + [False] * len(x)
            for j in range(1, len(x) + 1): r[j] = any(r[i] and x[i:j] in A for i in range(j))
            return r[-1]
        out.append(A | {x for x in al if chain(x)})
    return out

def chains(cnt, bits, R, rounds=6):
    """{ending: its pieces}, cut where the pieces are cheaper than the whole."""
    X = {x: n for x, n in cnt.items() if x and n > 0}; seg = {x: [x] for x in X}
    for _ in range(rounds):
        U = C.Counter()
        for x, n in X.items():
            for p in seg[x]: U[p] += n
        t = max(1, sum(U.values())); cost = lambda p: -math.log(U[p] / t) if U[p] >= 5 else 1.0 + sum(bits[c] for c in p) - math.log(5 / t)
        for x in X:
            B = [(0.0, [])]
            for j in range(1, len(x) + 1): B.append(min((B[i][0] + cost(x[i:j]) + R["piece"], B[i][1] + [x[i:j]]) for i in range(j)))
            seg[x] = B[-1][1]
    return seg

def squares(cnt, A, R):
    """{ending: its pieces}, cut where the square stands: at least `square` others take each piece's place beside the other (wa-li: a-li, tu-li, ni-li and wa-na, wa-ta, wa-me)."""
    X = {x for x in A if cnt[x] >= 5}; L, Z = C.defaultdict(set), C.defaultdict(set); memo = {}
    for x in X:
        for i in range(1, len(x)):
            if x[:i] in X and x[i:] in X: L[x[:i]].add(x[i:]); Z[x[i:]].add(x[:i])
    def seg(x):
        if x not in memo:
            best = None
            for i in range(1, len(x)):
                a, b = x[:i], x[i:]
                if a in X and b in X and len(L[a]) >= R["square"] and len(Z[b]) >= R["square"]:
                    q = math.log(cnt[a]) + math.log(cnt[b]) + 0.5 * math.log(len(L[a]) * len(Z[b])); best = max(best or (q, a, b), (q, a, b))
            memo[x] = [x] if best is None or best[0] < math.log(max(1, cnt[x])) + R["square margin"] else seg(best[1]) + seg(best[2])
        return memo[x]
    return {x: seg(x) for x in cnt if x and cnt[x] > 0}

def vote(runs):
    """Several draws made one: per form the analysis most draws have; of two with the same number of votes the one whose ending and beginning more forms have."""
    P, E = sum((r[1] for r in runs), C.Counter()), sum((r[2] for r in runs), C.Counter()); an = {}
    for w in runs[0][0]: c = C.Counter(r[0][w] for r in runs); an[w] = max(c, key=lambda v: (c[v], P[v[0]] * E[v[2]], v))
    P, E = C.Counter(v[0] for v in an.values()), C.Counter(v[2] for v in an.values()); return an, P, E, runs[0][3]

def same_stem(words, G, R):
    """The sampling draws every form by itself; here the same stem gets the same cut. A form is cut again at a stem that more forms of its family have; then, across families, a form whose stem fewer than `same stem` other forms
    have is cut at the longest stem that at least so many forms have. Always only if the rest consists of pieces the cut already uses."""
    W = {}
    for w, v in words.items():
        i = next((n for n, (_, r) in enumerate(v) if r in ("stem", "whole")), 0); W[w] = ([p for p, _ in v[:i]], v[i][0], [p for p, _ in v[i + 1:]])
    n, least = R["same stem"], R["same stem letters"]
    def known(): return ({p: k for p, k in C.Counter(p for v in W.values() for p in v[x]).items() if k >= 5} for x in (0, 2))
    def fill(x, pieces):      # the fewest known pieces that make x, at most four
        best = {0: []}
        for i in range(1, len(x) + 1):
            c = [best[j] + [x[j:i]] for j in range(i) if j in best and x[j:i] in pieces and len(best[j]) < 4]
            if c: best[i] = min(c, key=lambda v: (len(v), -sum(pieces[p] for p in v), v))
        return best.get(len(x))
    fam = C.defaultdict(list)
    for w in sorted(G):
        if w in W: fam[G[w]].append(w)
    beg, end = known()
    for F in fam.values():
        have = C.Counter(W[w][1] for w in F)
        for w in F:
            s, best = W[w][1], None
            for t, k in have.items():
                if t == s or k < 2 or len(t) < least or k <= have[s] or (i := w.find(t)) < 0: continue
                x, y = fill(w[:i], beg), fill(w[i + len(t):], end)
                if x is not None and y is not None and (best is None or (k, len(t), t) > best[0]): best = ((k, len(t), t), (x, t, y))
            if best: W[w] = best[1]
    beg, end = known(); have = C.Counter(v[1] for v in W.values()); good = {t for t, k in have.items() if k >= n and len(t) >= least}; new = {}
    for w in (w for F in fam.values() for w in F):
        s = W[w][1]
        if have[s] - 1 >= n: continue
        for i, j in sorted(((i, j) for i in range(min(R["longest beginning"] + 1, len(w))) for j in range(i + least, len(w) + 1) if w[i:j] != s and w[i:j] in good), key=lambda x: (x[0] - x[1], x[0])):
            x, y = fill(w[:i], beg), fill(w[j:], end)
            if x is not None and y is not None: new[w] = (x, w[i:j], y); break
    W.update(new)
    return {w: [[x, "prefix"] for x in b] + [[s, "stem"]] + [[x, "suffix"] for x in e] if b or e else [[s, "whole"]] for w, (b, s, e) in W.items()}

def cut_words(verses, links, R):
    """{form: [[piece, role]]} for every form of the text, and what was found."""
    G, t = families(verses, links, R); an, P, E, bits = analyse(G, R); al = allowed(G, an, R); an, P, E, bits = vote([analyse(G, {**R, "seed": R["seed"] + i}, al) for i in range(R["votes"])])
    sp, se = (squares(P, al[0], R), squares(E, al[1], R)) if R["chains"] == "square" else (chains(P, bits, R), chains(E, bits, R)); O = {w: [[w, "whole"]] for w in t}
    for w, (p, s, q) in an.items():
        if p or q: O[w] = [[x, "prefix"] for x in (sp[p] if p else [])] + [[s, "stem"]] + [[x, "suffix"] for x in (se[q] if q else [])]
    if R["same stem"]: O = same_stem(O, G, R)
    return O, {"families": len(set(G.values())), "beginnings allowed": len(al[0]), "endings allowed": len(al[1])}

def align_cut(low, words, align):
    """Every part of the text aligned with its words cut: per verse {(unit, word): {pieces}}."""
    cut = {w: CT.one_stem(v) for w, v in words.items()}
    def pieces(ws): return [((p if r in ("stem", "whole") else "+" + p if r == "suffix" else p + "+"), j) for j, w in enumerate(ws) for p, r in cut[w]]
    with ThreadPoolExecutor(2) as ex: L = list(ex.map(lambda p: align([([u[0] for u in us], [x for x, _ in pieces(ws)]) for us, ws in p]), low))
    out = []
    for p, A in zip(low, L):
        out.append([])
        for (us, ws), a in zip(p, A):
            o = [j for _, j in pieces(ws)]; first, ln = {}, C.defaultdict(set)
            for i, j in enumerate(o): first.setdefault(j, i)
            for s, i in a: ln[s, o[i]].add(i - first[o[i]])
            out[-1].append(ln)
    return out

def learn(parts, R, out, about, align=eflomal):
    """parts: the text in one or two pieces (New Testament, Tanakh) that are aligned apart, each a list of (units, words as written, links {(unit, word)}) -> the kit's four files."""
    low = [[(us, [w.lower() for w in ws]) for us, ws, _ in p] for p in parts if p]
    links = [a for p in parts for _, _, a in p]; verses = [v for p in low for v in p]
    for r in range(R["repeat"]):      # the links of a round give the families, the families the cut, the cut the next links
        words, found = cut_words(verses, links, R); lined = [x for p, A in zip(low, align_cut(low, words, align)) for x in zip(p, A)]; links = [set(ln) for _, ln in lined]
    st = CT.write_kit(words, out, {**about, **found, "settings": R}); cut = {w: CT.one_stem(v) for w, v in words.items()}
    rows = [([cut[w] for w in ws], [(j, *us[s], ps) for (s, j), ps in ln.items()]) for (us, ws), ln in lined]
    ren = CT.learn_renders(rows); (Path(out) / "cut-renders.tsv").write_text("role\tletters\tsource\tn\tof\n" + "".join("\t".join(map(str, r)) + "\n" for r in ren), encoding="utf-8")
    return {**st, "lines of what pieces render": len(ren)}

def load(index, edition, text, trees, vmap=None):
    """[(book, verse key, units, words, links {(unit, word)})] of an edition; units [(name, class, content)]."""
    import io
    from lashon.base.usj_source import read_verses, tokenize
    M = json.loads(Path(vmap).read_text(encoding="utf-8"))["map"] if vmap else {}; J = lambda p: json.loads(Path(p).read_text(encoding="utf-8")); out = []
    for b in sorted(f.name[:3] for f in Path(edition).glob("???_????????.json")):
        X, U, T = J(Path(index) / f"{b}.json"), J(Path(index) / f"{b}_units.json"), J(Path(trees) / f"{b}_tree.json"); f = next(Path(text).glob(f"*-{b}.json"))
        V = {f"{b} {c}:{v}": tokenize(s) for (c, v), s in read_verses(f, warn=io.StringIO()).items()}
        for (k, v), line in zip(X.items(), J(next(Path(edition).glob(f"{b}_????????.json")))):
            ws = V.get(M.get(k, k), []); out.append((b, k, S.unit_names(v, U[k], T[k]), ws, {(u, j) for u, (js, _) in S.parse(line).items() for j in js if j < len(ws)}))
    return out

def main(args):
    opts = {a.split("=")[0]: a.split("=", 1)[1] for a in args if a.startswith("--")}; index, edition, text, trees, out = [a for a in args if not a.startswith("--")]
    R = {k: v for k, v in json.loads((Path(__file__).parent / "data" / "settings.json").read_text(encoding="utf-8"))["cut"].items() if k != "about"}; R["chains"] = opts.get("--chains", R["chains"]); own = json.loads(Path(opts["--config"]).read_text(encoding="utf-8")) if "--config" in opts else {}
    if set(own) - set(R): raise SystemExit(f"settings this program does not know: {sorted(set(own) - set(R))}")
    R.update(own); R["repeat"] = int(opts.get("--repeat", R["repeat"]))
    if Path(out).exists(): raise SystemExit(f"refused: {out} exists")
    V = load(index, edition, text, trees, opts.get("--map")); greek = lambda us: any(not n.startswith(("H", "~")) for n, _, _ in us)
    print(json.dumps(learn([[(u, w, a) for _, _, u, w, a in V if u and w and greek(u) == g] for g in (True, False)], R, out, {"edition": Path(edition).name}), ensure_ascii=False))
