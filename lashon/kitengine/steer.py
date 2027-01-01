"""A list of pieces steers the cut of ONE language: beginnings and endings that its text, a grammar book or a related language names, each used only where the language's own text bears it out.

  steer WORDS.tsv|RUN SLOTS OUT [--book=NAME=FOLDER]... [--list=NAME=FILE]... [--all]

WORDS / RUN and SLOTS: the text in the cut it has, and its ties (`slots`). A book: a folder as a reader wrote it (outside.py); a list: a file with letters and slot (prefix, suffix). Only the
LETTERS are taken, never what a book says they mean: that stays a judge of what the programs find.
A word is beginning + stem + ending (one of the two may be missing). It is cut so when the same stem, tied to the same dictionary word of the source, also stands with at least one other
pair of the list (or bare). Of several such cuts the one with the most partners wins, then the one with the longer stem. A word without such a cut keeps the cut it has;
so does a form that mostly stands for a preposition or a conjunction (Turkish için 'for' is not iç + in); a pronoun may be made of pieces,
so the best cut is tried once more with the forms that mostly stand for pronouns left as they are, and the language decides.
Several lists (the text's own, the outside ones, both) and sides (endings, beginnings, both) are tried; each cut is judged by the stored questions (asker.py), learned on one half of the
language's own verses and tried on the other. Taken is the one with the highest reach times right, if its share right is not more than `lower` under that of the cut the language has;
and it wins at least `gain` (the books of unrelated languages win up to 3 in a hundred by chance);
else the cut stays. The language decides for itself: no figure of another language is used. Without --all the verses held back (heldback.py) are neither learned from nor judged on.
  words.tsv    the text in the cut taken (the input of `slots`, for a next round)
  tries.tsv    the list: letters, slot, origin (text, or the names given), forms: how many forms are cut with it in the cut taken (0: the text does not bear it out)
  steer.json   every cut tried with its figures, and which was taken"""
import collections as C, csv, json
from pathlib import Path
from . import asker, engine, heldback, slots

R = {"stem": 1, "longest": 12, "partners": 1, "seen": 20, "piece": 8, "share": .3, "lower": .03, "gain": .05}
QUESTIONS = ("person-and-number", "tense", "future-verb", "order-verb", "mood", "denied-verb", "chain-same", "chain-other", "number", "case", "role", "time-before", "same-time")
PRONOUN, WHOLE = "12", ", pronouns as they were"
tok = lambda x: "".join(str(x[p]) for p in sorted(x))

def own_pieces(W, learn):
    """What the present cut takes off before and behind a stem, whole: {(letters, slot)}"""
    n = C.Counter()
    for v in W:
        if not learn(v): continue
        for x in W[v].values():
            P = sorted(x); at = [slots._place(x, p) for p in P]
            for i in range(1, len(P)):
                if "suffix" in at[i:]: n["".join(str(x[p]) for p in P[i:]), "suffix"] += 1
                if "prefix" in at[:i]: n["".join(str(x[p]) for p in P[:i]), "prefix"] += 1
    return {k for k, a in n.items() if a >= R["seen"] and len(k[0]) <= R["piece"]}

def cuts(W, tie, pieces, learn):
    """{form: (beginning, stem, ending)} by a list of pieces. tie: {(verse, token): {dictionary words of the source}}"""
    P, S = {""} | {x for x, s in pieces if s == "prefix"}, {""} | {x for x, s in pieces if s == "suffix"}; lem, cnt = C.defaultdict(C.Counter), C.Counter()
    for (v, t), G in tie.items():
        if learn(v) and t in W.get(v, ()): w = tok(W[v][t]); cnt[w] += 1; lem[w].update(G)
    def ways(w):
        return [(w[:i], w[i:len(w) - j], w[len(w) - j:]) for i in range(min(R["longest"], len(w)) + 1) if w[:i] in P for j in range(min(R["longest"], len(w) - i) + 1) if len(w) - i - j >= R["stem"] and w[len(w) - j:] in S]
    top = {w: {g for g, n in c.items() if n >= R["share"] * cnt[w]} for w, c in lem.items()}; fam, stem = C.defaultdict(set), C.Counter()
    for w, G in top.items():
        for p, r, s in ways(w):
            for g in G: fam[r, g].add((p, s))
    for (r, g), e in fam.items(): stem[r] = max(stem[r], len(e))
    out = {}
    for w in {tok(x) for v in W for x in W[v].values()}:
        c = []
        for p, r, s in ways(w):
            if not p and not s: continue
            n = max((len(fam[r, g]) - 1 for g in top[w] if (r, g) in fam), default=0) if w in top else stem[r] - 1 if stem[r] > 2 else 0      # a form never tied: by a stem that is well known
            if n >= R["partners"]: c.append((n, len(r), p, r, s))
        if c: out[w] = max(c)[2:]
    return out

def cut(W, how):
    """The text in a new cut, as slots.words gives it."""
    new = {w: {n: slots.Piece(x, a) for n, (x, a) in enumerate(y for y in zip(z, ("prefix", "stem", "suffix")) if y[0])} for w, z in how.items()}
    return {v: {t: new.get(tok(x), x) for t, x in T.items()} for v, T in W.items()}

def judge(W, src, S, L, E):
    A, _ = asker.answers(E, src, S); A.update({n: asker.next_verb(W, src, L, str(e["asks"][1]), e["asks"][2]) for n, e in E.items() if e["asks"][0] == "next-verb"}); X = asker.cases(W, src, L); c = C.Counter(); by = {}
    for q in E:
        if q not in A: continue
        _, r = asker.ask([(g, h, z, A[q][g]) for g, h, z in X if g in A[q]], lambda g: src[g].get("6")); by[q] = [r["reach"], r["right"]]; c.update(need=r["with the answer"], hit=r["reach"] * r["with the answer"], said=r["said"], ok=r["right"] * r["said"])
    return {"reach": round(c["hit"] / max(1, c["need"]), 4), "right": round(c["ok"] / max(1, c["said"]), 4), "questions": by}

def main(path, slots_dir, out, books=(), lists=(), source=None, questions=None, everything=False):
    from . import onboard, outside
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = source.w; W = slots.words(path); S = C.defaultdict(list); learn = (lambda v: True) if everything else (lambda v: not heldback.held(v))
    for g in sorted(src, key=lambda g: (len(g), g)):
        b, c, v = source.verse(g); S[f"{onboard.BOOKS[int(b) - 1]} {int(c)}:{int(v)}"].append(g)
    with open(Path(slots_dir) / "links.tsv", encoding="utf-8") as f:
        next(f); L = [(v, int(t), int(p), g, int(q)) for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f) if k == "word" and learn(v)]
    tie, every = C.defaultdict(set), C.defaultdict(set)      # every: with the pronouns
    for v, t, p, g, q in L:
        if q >= asker.R["tie"] and g in src: every[v, t].update({src[g].get("6")} if src[g].get("8") in asker.CONTENT else ())
        if q >= asker.R["tie"] and g in src and src[g].get("8") != PRONOUN: tie[v, t].update({src[g].get("6")} if src[g].get("8") in asker.CONTENT else ())      # an empty set: it stands for a small word of the source
    origin = C.defaultdict(set); [origin[k].add("text") for k in own_pieces(W, learn)]
    for name, folder in books:
        for x, s, _ in outside.books(folder)[0]:
            if s in ("prefix", "suffix"): origin[x, s].add(name)
    for name, f in lists:
        for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE): origin[r["letters"], r["slot"]].add(name)
    E = {n: e for n, e in asker.entries(questions).items() if n in QUESTIONS}; text = {k for k, o in origin.items() if "text" in o}; given = {k for k, o in origin.items() if o - {"text"}}; tried, done, kept = {}, {}, {}
    tried["as it was"] = judge(W, src, S, L, E); done["as it was"] = {}
    for name, K in (("text", text), ("given", given), ("text and given", text | given)):
        if name != "text" and not given: continue
        for side in (("suffix",), ("prefix",), ("prefix", "suffix")):
            k = {z for z in K if z[1] in side}
            if {z[1] for z in k} != set(side): continue
            n = f"{name}, {' and '.join(side)}"; kept[n] = k; done[n] = cuts(W, tie, k, learn); tried[n] = {"forms": len(done[n]), **judge(cut(W, done[n]), src, S, L, E)}
    was = tried["as it was"]; choose = lambda: max((n for n in tried if tried[n]["right"] >= was["right"] - R["lower"]), key=lambda n: tried[n]["reach"] * tried[n]["right"]); worth = lambda n: tried[n]["reach"] * tried[n]["right"]
    best = choose()
    if best in kept: n = best + WHOLE; done[n] = cuts(W, every, kept[best], learn); tried[n] = {"forms": len(done[n]), **judge(cut(W, done[n]), src, S, L, E)}; best = choose()
    if worth(best) < (1 + R["gain"]) * worth("as it was"): best = "as it was"
    how = done[best]; used = C.Counter(); out.mkdir(parents=True)
    for p, r, s in how.values(): used.update([(p, "prefix")] * bool(p) + [(s, "suffix")] * bool(s))
    with open(out / "words.tsv", "w", encoding="utf-8") as f:
        f.write("verse\tt\tp\tpart\ttoken\tslot\n")
        for v, T in cut(W, how).items():
            for t, x in T.items(): w = tok(x); f.writelines(f"{v}\t{t}\t{n}\t{x[p]}\t{w}\t{slots._place(x, p)}\n" for n, p in enumerate(sorted(x)))
    with open(out / "tries.tsv", "w", encoding="utf-8") as f: f.write("letters\tslot\torigin\tforms\n"); f.writelines(f"{x}\t{s}\t{' '.join(sorted(o))}\t{used[x, s]}\n" for (x, s), o in sorted(origin.items()))
    rep = {"what": "a list of pieces steers the cut; decided by the language's own verses", "held back": not everything, "taken": best, "tried": tried, "list": {"text": len(text), "given": len(given), "given and used": sum(1 for k in given if used[k])}}
    json.dump(rep, open(out / "steer.json", "w"), indent=1); return rep

def fresh(W, tie, pieces, words):
    """{form: {piece number: Piece}} for forms of ANOTHER text, by what this one knows: a form it has is cut as it is there (as most often), a form it never showed by the list of pieces,
    where what is left is a stem this text shows in more than two shapes; any other new form stays whole. W, tie, pieces: as for cuts; words: the forms."""
    n = C.defaultdict(C.Counter)
    for V in W.values():
        for x in V.values(): n[tok(x)][tuple((str(x[p]), slots._place(x, p)) for p in sorted(x))] += 1
    new = {w for w in words if w not in n}; how = cuts({**W, None: {i: {0: slots.Piece(w, "whole")} for i, w in enumerate(sorted(new))}}, tie, pieces, lambda v: v is not None) if new else {}
    shape = lambda z: {i: slots.Piece(x, a) for i, (x, a) in enumerate(z)}
    return {w: shape(n[w].most_common(1)[0][0]) if w in n else shape([y for y in zip(how[w], ("prefix", "stem", "suffix")) if y[0]]) if w in how else {0: slots.Piece(w, "whole")} for w in set(words)}

def rounds(path, slots_dir, out, most=2, align=None, source=None, **how):
    """Cut, tie anew, and again, until the language's own verses show no gain: (the text in its cut, its ties, the list, what happened). A cut and the ties made on it stay together: they are
    taken as a pair when they are better than the pair before. Folders: OUT/steer-1, slots-1, steer-2 ..."""
    out = Path(out); now = (Path(path), Path(slots_dir), None); said = []; worth = lambda x: x["reach"] * x["right"]; was = None; before = now
    for n in range(1, most + 2):
        r = main(*now[:2], out / f"steer-{n}", source=source, **how); w = worth(r["tried"]["as it was"])
        if was is not None and w <= was: said.append(f"round {n - 1}: tied anew it is no better"); return (*before, said)
        if r["taken"] == "as it was" or n > most: return (*now, said + [f"after round {n - 1}: nothing more to win" if n <= most else "the last round"])
        said.append(f"round {n}: {r['taken']}"); was, before = w, now; words = out / f"steer-{n}" / "words.tsv"
        slots.main(words, out / f"slots-{n}", source=source, **({"align": align} if align else {})); now = (words, out / f"slots-{n}", out / f"steer-{n}" / "tries.tsv")
