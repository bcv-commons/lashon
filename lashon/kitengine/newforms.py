"""What a word form says that the text never showed: by its letters. An ending or beginning that goes with an answer in the FORMS the text has will go with it in a new form.

  newforms WORDS.tsv|RUN SLOTS OUT [--keep-back]

Each form has one vote, however often it stands in the text, for the answer it has most often. An ending (or beginning) of up to `long` letters is a rule when it stands in `forms` forms of
`stems` dictionary words, none of them with more than half of it. Two sets of rules, learned alike: WHETHER a question is asked of such a form at all (the person is asked of a verb, and
nobody says of a new form that it is one), and WHAT it then says. Of several rules for one form the one with the highest share speaks, also when it says no.
Judged is over all words of the text. Left out are only words the source cannot judge: of a class the question is asked of, but without the mark (a participle has no person; the verb the
language has for it may). Questions that are asked of a choice of words only have no rules.
The language decides question by question, on its own forms (learned on one half, tried on the other, both ways): endings its cut knows or any, and how high both shares must be. Taken is
what reaches most among those right at least `right` of the time in both halves. Where nothing is that good, nothing is written.
  newforms.tsv    question, asks (what, whether), writes (empty: no, and weaker rules are silent), letters, place, share, forms
  newforms.json   per question: what was taken, and its reach and share right on the forms not learned from"""
import collections as C, hashlib, json
from pathlib import Path
from . import asker, engine, heldback, slots

R = {"long": 9, "forms": 8, "stems": 4, "one word": .5, "right": .8, "least": 30, "shares": (.5, .6, .7, .8, .9), "gate": (0, .5, .6, .7, .8, .9)}
half = lambda w: int(hashlib.sha256(w.encode()).hexdigest(), 16) % 2

def ways(w, known=None):
    """The endings, longest first, then the beginnings, longest first; the whole form is none of them."""
    n = range(min(R["long"], len(w) - 1), 0, -1); o = [(w[-i:], "suffix") for i in n] + [(w[:i], "prefix") for i in n]
    return o if known is None else [y for y in o if y in known]

def learn(F, known=None):
    """F: {form: (answer, dictionary word)} -> {(letters, place): (share, answer, forms)}"""
    n, L = C.defaultdict(C.Counter), C.defaultdict(C.Counter)
    for w, (a, l) in F.items():
        for y in ways(w, known): n[y][a] += 1; L[y][l] += 1
    out = {}
    for y, c in n.items():
        k = sum(c.values()); a, m = c.most_common(1)[0]
        if k >= R["forms"] and len(L[y]) >= R["stems"] and L[y].most_common(1)[0][1] <= R["one word"] * k: out[y] = ((m + .5) / (k + 1), a, k)
    return out

def speaks(w, rules, share):
    """The answer of the best rule for a form; None when none is good enough, or when the best says there is no such mark."""
    b = max((rules[y] for y in ways(w) if y in rules), default=None, key=lambda z: z[0]); return b[1] or None if b and b[0] >= share else None

def read(rows, letters):
    """{question: ({(letters, place): (share, values, row)} what it says, the same for whether it is asked)} from a kit's newforms.tsv"""
    out = C.defaultdict(lambda: ({}, {}))
    for r in rows: out[r["question"]][r["asks"] == "whether"][letters[r["form"]], r["slot"]] = float(r["share"]), r["values"], r["row"]
    return out

def tells(w, rules):
    """[(values, row, question)] a kit's rules say of a form."""
    o = []
    top = lambda D: max((D[y] for y in ways(w) if y in D), default=None, key=lambda z: z[0])
    for q, (D, J) in rules.items():
        b, g = top(D), top(J)
        if b and b[1] and (not J or g and g[1]): o.append((b[1], b[2], q))
    return o

def split(F):
    """(the forms the question is asked of with their answers, all forms with "1" where it is asked)"""
    return {w: z for w, z in F.items() if z[0] is not None}, {w: ("" if a is None else "1", l) for w, (a, l) in F.items()}

def answer(w, rules, share, gate, least):
    """What is said of a form: first whether it is a word the question is asked of (a verb, for the person), then the answer."""
    return speaks(w, rules, share) if not least or speaks(w, gate, least) else None

def choose(F, known):
    """(endings the cut knows or any, share, share of the gate, reach, right): what the language's own forms allow, over ALL its words. None: nothing."""
    H = [{w: z for w, z in F.items() if half(w) == k} for k in (0, 1)]; best = None; G = [learn(split(H[k])[1]) for k in (0, 1)]; top = lambda w, R: max((R[y] for y in ways(w) if y in R), default=None, key=lambda z: z[0])
    gate = [{w: top(w, G[1 - k]) for w in H[k]} for k in (0, 1)]
    for name, K in (("known", known), ("any", None)):
        T = [learn(split(H[k])[0], K) for k in (0, 1)]; say = [{w: top(w, T[1 - k]) for w in H[k]} for k in (0, 1)]
        for t in R["shares"]:
            for m in R["gate"]:
                hit, need, rights = 0, 0, []
                for k in (0, 1):
                    ok = n = 0
                    for w, (a, _) in H[k].items():
                        b, g = say[k][w], gate[k][w]; need += bool(a)
                        if b and b[0] >= t and b[1] and (not m or g and g[0] >= m and g[1]): n += 1; ok += b[1] == a
                    hit += ok; rights.append(ok / n if n >= R["least"] else 0)
                if min(rights) >= R["right"] and (best is None or hit / max(1, need) > best[3]): best = (name, t, m, hit / max(1, need), min(rights))
    return best

def silent(A, src):
    """Whether the source cannot judge a word: the question is not asked of it, though it is asked of its class (a participle has no person; its verb in the language may). A word of another class (a noun) is judged: there is no such mark."""
    n = C.Counter(z.get("8") for z in src.values()); a = C.Counter(src[g].get("8") for g, x in A.items() if x and g in src); mine = {c for c, k in a.items() if k >= .05 * n[c]}
    return lambda g: g not in A and src[g].get("8") in mine

def forms(X, A, T, lemma, mute=lambda g: False):
    """{form: (its commonest answer, its commonest dictionary word)}; None: a word the question is not asked of (a noun, for the person of a verb)."""
    a, l = C.defaultdict(C.Counter), C.defaultdict(C.Counter)
    for g in X:
        if g in T and (g in A or not mute(g)): a[T[g]][A.get(g)] += 1; l[T[g]][lemma(g)] += 1
    return {w: (c.most_common(1)[0][0], l[w].most_common(1)[0][0]) for w, c in sorted(a.items())}

def main(path, slots_dir, out, questions=None, source=None, keep_back=False):
    from . import onboard
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = source.w; W = slots.words(path); S = C.defaultdict(list); T = {}; rep = {"held back": keep_back, "questions": {}}
    for g in sorted(src, key=lambda g: (len(g), g)):
        b, c, v = source.verse(g); S[f"{onboard.BOOKS[int(b) - 1]} {int(c)}:{int(v)}"].append(g)
    with open(Path(slots_dir) / "links.tsv", encoding="utf-8") as f:
        next(f)
        for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f):
            if k == "word" and int(q) >= asker.R["tie"] and int(t) in W.get(v, ()): T[g] = v, int(t)
    tok = lambda v, t: "".join(str(W[v][t][p]) for p in sorted(W[v][t])); known = C.Counter((str(x[p]), slots._place(x, p)) for V in W.values() for x in V.values() if len(x) > 1 for p in x); known = {y for y, n in known.items() if n >= 20 and y[1] in ("prefix", "suffix")}
    E = {n: e for n, e in asker.entries(questions).items() if e["asks"][0] != "next-verb" and not {"against", "varies"} & set(e)}      # these are asked of a choice of words only: no answer for any new form
    A, _ = asker.answers(E, src, S); free = lambda v: not (keep_back and heldback.held(v)); form = {g: tok(*z) for g, z in T.items()}; seen = {tok(v, t) for v in W if free(v) for t in W[v]}; out.mkdir(parents=True)
    with open(out / "newforms.tsv", "w", encoding="utf-8") as f:
        f.write("question\tasks\twrites\tletters\tplace\tshare\tforms\n")
        for n in E:
            if n not in A: continue
            F = forms([g for g, (v, _) in T.items() if free(v)], A[n], form, lambda g: src[g].get("6"), mute := silent(A[n], src)); b = choose(F, known)
            if not b: continue
            D = learn(split(F)[0], known if b[0] == "known" else None); J = learn(split(F)[1]); r = rep["questions"][n] = {"endings": b[0], "share": b[1], "gate": b[2], "reach": round(b[3], 3), "right": round(b[4], 3)}
            if keep_back:                    # the forms only the verses held back have
                Z = forms([g for g, (v, _) in T.items() if not free(v) and form[g] not in seen], A[n], form, lambda g: "", mute); said = [(answer(w, D, b[1], J, b[2]), a) for w, (a, _) in Z.items()]; k = sum(1 for x, _ in said if x); ok = sum(1 for x, a in said if x and x == a)
                r["forms never seen"] = {"marked": sum(1 for _, a in said if a), "said": k, "right": round(ok / max(1, k), 3), "reach": round(ok / max(1, sum(1 for _, a in said if a)), 3)}
            for asks, rules, least in (("what", D, b[1]), ("whether", J if b[2] else {}, b[2])):      # a rule that says "no" stands there too: it silences weaker ones
                f.writelines(f"{n}\t{asks}\t{'' if not a else 'yes' if asks == 'whether' else asker.says(E[n], a)}\t{y}\t{s}\t{q:.4f}\t{k}\n" for (y, s), (q, a, k) in sorted(rules.items(), key=lambda z: (-z[1][0], z[0])) if q >= least)
    json.dump(rep, open(out / "newforms.json", "w"), indent=1); return rep
