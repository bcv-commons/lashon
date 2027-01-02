"""Questions the text of a language answers by itself: the source only says which word is which. Are words doubled? Does a word change with the number of its noun?

A form is doubled when it is a word twice over (r r, r-r, rr), or a syllable before or behind a word that begins or ends with that syllable (ta-tangis beside tangis). To keep out what only looks so,
the syllable is counted where the plain word stands in the text too and both are tied to one dictionary word of the source; and a word said twice in a row is not counted in a verse where the
source itself says one twice (verily, verily). Each form goes with the class of the source word it stands for most often.
`chance`: how many such syllables there would be if they were put before or behind words without looking at them.

  doubled.tsv   letters, base (the plain word; empty: it does not stand alone in the text), class, how (whole, two, front, end), seen

An agreeing word (this, good) hangs on a noun in the source. Within one dictionary word of the source, does its form tell whether the noun is one or many? Learned on one half of the nouns, tried
on the other: how many bits a case the form gives beyond the word's own share of plural; the whole form, or its first or last letters taken over all such words, whichever gives most.
  agreeing.tsv  letters, source (dictionary word), number, seen, of: forms that go with one number, in a language that has a yes"""
import collections as C, math, unicodedata

D = {"syllable": (2, 3, 4), "word": 3, "whole": 6, "tie": 2, "share": .3, "chance": 2, "off": 2}

def letters(s):
    return "".join(c for c in s.lower() if c.isalpha() or unicodedata.category(c)[0] == "M" or c in "'’ʼʻ")      # vowel signs are marks in many scripts

def doubled(W, S, src, L, R=D):
    """({class: {"forms", "whole", "two", "syllables", "chance", "share"}}, rows of doubled.tsv). W: slots.words; S: {verse: [source words in order]}; L: [(verse, token, piece, source word, grade)]"""
    form = {(v, t): letters("".join(str(x[p]) for p in sorted(x))) for v, V in W.items() for t, x in V.items()}; F = C.Counter(form.values()); T, K = C.defaultdict(C.Counter), C.defaultdict(C.Counter); N = len(F)
    for v, t, p, g, q in L:
        if q >= R["tie"] and g in src and (v, t) in form: T[form[v, t]][src[g].get("6")] += 1; K[form[v, t]][src[g].get("8")] += 1
    top = {f: {d for d, n in c.items() if n >= R["share"] * sum(c.values())} for f, c in T.items() if f}; cls = {f: max(sorted(K[f], key=str), key=lambda c: K[f][c]) for f in top}
    front, end = C.Counter(f[:k] for f in F for k in R["syllable"] if len(f) > k), C.Counter(f[-k:] for f in F for k in R["syllable"] if len(f) > k); n, x = C.defaultdict(C.Counter), C.Counter(); rows = []
    for f in sorted(top):
        h = len(f) // 2
        if len(f) >= R["whole"] and len(f) % 2 == 0 and f[:h] == f[h:]: n[cls[f]]["whole"] += 1; rows.append((f, f[:h] if f[:h] in F else "", cls[f], "whole", F[f])); continue
        for k in R["syllable"]:
            for how, s, r, hit, of in (("front", f[:k], f[k:], f[k:].startswith(f[:k]), front), ("end", f[-k:], f[:-k], f[:-k].endswith(f[-k:]), end)):
                if len(r) < R["word"] or r not in top or not top[r] & top[f]: continue
                x[cls[f]] += of[s] / N
                if hit: n[cls[f]]["syllables"] += 1; rows.append((f, r, cls[f], how, F[f]))
    two = C.Counter()
    for v, V in W.items():
        if any(src[a].get("6") == src[b].get("6") for a, b in zip(S.get(v, ()), S.get(v, ())[1:])): continue
        t = sorted(V); two.update(form[v, a] for a, b in zip(t, t[1:]) if b == a + 1 and form[v, a] == form[v, b] and len(form[v, a]) >= R["word"] and form[v, a] in top)
    for f, k in sorted(two.items()): n[cls[f]]["two"] += 1; rows.append((f"{f} {f}", f, cls[f], "two", k))
    size = C.Counter(cls.values()); out = {}
    for c in size: z = n[c]; out[c] = {"forms": size[c], "whole": z["whole"], "two": z["two"], "syllables": z["syllables"], "chance": round(x[c], 1), "share": round(1000 * (z["whole"] + z["two"] + max(0, z["syllables"] - R["chance"] * x[c] - R["off"])) / size[c])}
    sure = {c for c in out if out[c]["syllables"] > R["chance"] * x[c] + R["off"]}      # syllables no more often than by chance are no rows
    return out, [r for r in rows if r[3] in ("whole", "two") or r[2] in sure]

A = {"tie": 2, "form": 5, "one": .8, "weight": 2}
NUMBER, HEAD, NOUN = "12", "76", "10"

def told(D, key, R=A):
    """Bits a case the key gives about the number, beyond what the agreeing word alone gives. D: [(agreeing word, noun, number, form)]"""
    bits = n = 0; half = lambda y: int(y) % 2 if str(y).isdigit() else len(str(y)) % 2
    for h in (0, 1):
        b, f = C.Counter(), C.Counter()
        for d, y, m, x in D:
            if half(y) != h: b[d, m] += 1; f[key(d, x), m] += 1
        for d, y, m, x in D:
            if half(y) != h: continue
            p = (b[d, m] + .5) / (b[d, "1"] + b[d, "2"] + 1); k = key(d, x); bits += math.log2((f[k, m] + R["weight"] * p) / (f[k, "1"] + f[k, "2"] + R["weight"]) / p); n += 1
    return bits / max(1, n)

def classed(D, R=A):
    """Bits a case the NOUN gives about the form of its agreeing word, within one dictionary word, number and case: learned in the chapters of one half (odd, even), tried in the other. Much = a noun always
    takes the same 'this', another noun another: gender or noun class. D: [((agreeing word, number, case), noun, form, chapter)]"""
    bits = n = 0
    for h in (0, 1):
        b, f, V = C.Counter(), C.Counter(), C.defaultdict(set)
        for c, y, x, k in D:
            if k % 2 != h: b[c, x] += 1; b[c] += 1; f[c, y, x] += 1; f[c, y] += 1; V[c].add(x)
        for c, y, x, k in D:
            if k % 2 == h: p = (b[c, x] + 1 / (len(V[c]) + 1)) / (b[c] + 1); bits += math.log2((f[c, y, x] + R["weight"] * p) / (f[c, y] + R["weight"]) / p); n += 1
    return bits / max(1, n)

def agreeing(W, src, L, of, but=(), R=A):
    """({"cases", "share" (bits a case, in thousandths), "classes" (the same for the noun's class)}, rows of agreeing.tsv) for the words with the values `of`: {field: {values}}, without the dictionary words `but`"""
    at = {}; D = []; E = []; tok = lambda x: "".join(str(x[p]) for p in sorted(x)).lower()
    for v, t, p, g, q in L:
        if q >= R["tie"] and t in W.get(v, ()): at.setdefault(g, (v, t))
    for g, (v, t) in at.items():
        x = src.get(g, {}); h = x.get(HEAD); y = src.get(h, {})
        if all(x.get(f) in a for f, a in of.items()) and x.get("6") not in but and y.get("8") == NOUN and y.get(NUMBER) in ("1", "2") and h in at and at[h][0] == v and at[h][1] != t: D.append((x["6"], y["6"], y[NUMBER], tok(W[v][t]))); E.append(((x["6"], y[NUMBER], y.get("14")), y["6"], tok(W[v][t]), int(v.split(":")[0].split()[-1])))
    n = C.Counter((x, d, m) for d, _, m, x in D); N = C.Counter((x, d) for d, _, _, x in D); keys = [lambda d, x: (d, x)] + [(lambda d, x, k=k: x[-k:]) for k in (1, 2)] + [lambda d, x: x[:2]]
    return {"cases": len(D), "share": round(1000 * max((told(D, k) for k in keys), default=0)) if D else 0, "classes": round(1000 * classed(E))}, [(x, d, m, k, N[x, d]) for (x, d, m), k in sorted(n.items()) if k >= R["form"] and k >= R["one"] * N[x, d]]

def yes(lines, W, S, src, L):
    """The `itself` lines of the questions file -> (lines of yes.tsv, figures, rows of doubled.tsv, rows of agreeing.tsv)
      (itself ID doubled (of CLASS...) (share N))                                     yes from N doubled forms in a thousand
      (itself ID agrees (of (FIELD VALUES)...) (but WORD...) (share N) (none M) (cases K))   yes from N thousandths of a bit, no up to M, either with K cases or more
      (itself ID classes (of ...) (share N) (cases K))                                 the same, for the class or gender of the noun in place of its number"""
    lines = [(e[1], e[2], {x[0]: x[1:] for x in e[3:]}) for e in lines if e[0] == "itself"]; out, rep, twice, forms = [], {}, [], []
    if any(k == "doubled" for _, k, _ in lines): rep["doubled"], twice = doubled(W, S, src, L)
    for q, k, o in lines:
        if k == "doubled":
            s = max((rep["doubled"][str(c)]["share"] for c in o["of"] if str(c) in rep["doubled"]), default=0)
            if s >= o["share"][0]: out.append((q, s, k, 1))
        else:
            rep[q], rows = agreeing(W, src, L, {str(f[0]): {str(a) for a in f[1:]} for f in o["of"]}, {str(x) for x in o.get("but", ())}); s, n = rep[q]["classes" if k == "classes" else "share"], rep[q]["cases"]
            if n < o["cases"][0]: continue
            if s >= o["share"][0]: out.append((q, s, k, 1)); forms += rows if k == "agrees" else []
            elif "none" in o and s <= o["none"][0]: out.append((q, max(0, s), k, 0))
    return out, rep, twice, forms
