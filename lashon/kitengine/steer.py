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
  steer.json   every cut tried with its figures, and which was taken
`proven` (the same arguments) judges an outside list on NEW ties, piece by piece; `rounds` repeats steer with the text tied anew in between."""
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

PROVEN = {"stem": 3, "others": 2, "short": 2, "more": 4, "most": 3, "lower": .03, "gain": .05, "runs": 2, "alone": .7}

def peel(forms, pieces, take, R=PROVEN):
    """{form: ((beginnings), stem, (endings))}: the pieces of `take` cut off, up to `most` on a side. What is left must be a stem the text knows: it stands bare or with other pieces of the
    whole list, at least `others` of them, a stem shorter than `stem` letters with at least `more`. No tie is asked: a cut that is new has none yet."""
    with_ = C.defaultdict(set); off = lambda w, x, s: w[:-len(x)] if s == "suffix" else w[len(x):]; ends = lambda w, x, s: len(w) - len(x) >= R["short"] and (w.endswith(x) if s == "suffix" else w.startswith(x))
    for w in forms:
        with_[w].add("")
        for x, s in pieces:
            if ends(w, x, s): with_[off(w, x, s)].add((x, s))
    good = lambda r, k: len(with_[r] - {k}) >= R["others"] if len(r) >= R["stem"] else len(with_[r]) >= R["more"]; out = {}
    for w in forms:
        r, got = w, {"prefix": [], "suffix": []}
        for side in ("suffix", "prefix"):
            for _ in range(R["most"]):
                c = [(len(with_[off(r, *k)]), len(k[0]), k) for k in take if k[1] == side and ends(r, *k) and good(off(r, *k), k)]
                if not c: break
                k = max(c)[2]; got[side].append(k[0]); r = off(r, *k)
        if r != w: out[w] = (tuple(got["prefix"]), r, tuple(reversed(got["suffix"])))
    return out

def recut(W, how):
    """The text with these cuts; a word its own cut already takes into as many pieces keeps that."""
    new = {w: {n: slots.Piece(x, a) for n, (x, a) in enumerate([(x, "prefix") for x in b] + [(r, "stem")] + [(x, "suffix") for x in e])} for w, (b, r, e) in how.items()}
    return {v: {t: new[tok(x)] if len(new.get(tok(x), ())) > len(x) else x for t, x in T.items()} for v, T in W.items()}

def write(W, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("verse\tt\tp\tpart\ttoken\tslot\n")
        for v, T in W.items():
            for t, x in T.items(): w = tok(x); f.writelines(f"{v}\t{t}\t{n}\t{x[p]}\t{w}\t{slots._place(x, p)}\n" for n, p in enumerate(sorted(x)))

def tried_out(words, made, out, src, source, questions, learn):
    """Asked on the chapters with an even number, tried on those with an odd one: (the sure pieces, {"right", "said", "words"})."""
    even = lambda v: int(v.split()[1].split(":")[0]) % 2 == 0; out.mkdir(); S, tie, n = C.defaultdict(list), C.defaultdict(set), C.Counter()
    for a, b in ((words, "words.tsv"), (made / "links.tsv", "links.tsv")):
        with open(a, encoding="utf-8") as f, open(out / b, "w", encoding="utf-8") as g: g.write(next(f)); g.writelines(l for l in f if even(l.split("\t", 1)[0]) and learn(l.split("\t", 1)[0]))
    asker.main(out / "words.tsv", out, out / "asked", questions, source); W = slots.words(words)
    for r in csv.DictReader(open(out / "asked" / "asked.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["sure"] == "1" and r["where"] == "0" and r["place"] != "whole": S[r["letters"], r["place"]].append([x.split("=") for x in r["writes"].split()])
    with open(made / "links.tsv", encoding="utf-8") as f:
        next(f)
        for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f):
            if k == "word" and int(q) >= asker.R["tie"] and g in src and not even(v) and learn(v): tie[v, int(t)].add(g)
    for (v, t), G in tie.items():
        if len(G) != 1: continue
        x, c = W[v][t], src[next(iter(G))]; u = [all(c.get(f) == b for f, b in z) for p in x for z in S.get((str(x[p]), slots.spot(x, p)), ()) if all(c.get(f, "0") != "0" for f, _ in z)]; n.update(right=sum(u), said=len(u), words=bool(u))
    return set(S), {"right": round(n["right"] / max(1, n["said"]), 4), "said": n["said"], "words": n["words"]}

def worth(z):
    return (2 * z["right"] - 1) * z["said"]      # right less wrong

def better(a, b, R=PROVEN):
    """Is the cut with the runs b better than the one with the runs a? Its worse run wins over the better one, and of all it says about as much is right; where the old cut says nothing, `alone`."""
    n = sum(z["said"] for z in a); share = lambda y: sum(z["right"] * z["said"] for z in y) / max(1, sum(z["said"] for z in y))
    return min(map(worth, b)) > max(0, (1 + R["gain"]) * max(map(worth, a))) and share(b) >= (share(a) - R["lower"] if n else R["alone"])

def proven(path, slots_dir, out, lists=(), books=(), source=None, questions=None, everything=False, align=None, before=None):
    """The outside list one by one: cut by all of it, tie ANEW (a new cut judged by the old ties finds nothing new), keep the pieces that come out sure on the chapters with an even number, cut by
    these alone, tie anew, and try both cuts on the chapters with an odd number. The aligner works partly by chance, so each is tied twice; the new cut is taken only when its worse run wins
    over the better run of the cut it has (right less wrong), and it is right about as often. Writes what main writes; steer.json names the folder with the ties of the cut taken. before: the tries.tsv of the cut it has, whose
    pieces stay in the list."""
    from . import outside
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    out.mkdir(parents=True); source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = asker.mark(source.w); W = slots.words(path); learn = (lambda v: True) if everything else (lambda v: not heldback.held(v)); origin = C.defaultdict(set)
    for name, folder in books:
        for x, s, _ in outside.books(folder)[0]:
            if s in ("prefix", "suffix"): origin[x, s].add(name)
    for name, f in lists:
        for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["slot"] in ("prefix", "suffix"): origin[r["letters"], r["slot"]].add(name)
    forms = {tok(x) for T in W.values() for x in T.values()}; rep = {"what": "an outside list, each piece proven by itself", "held back": not everything, "taken": "as it was", "runs": {}}; slot = {**({"align": align} if align else {}), "source": source}
    def go(name, U):
        got = []; words = out / f"{name}.tsv"; write(U, words)
        for i in range(PROVEN["runs"]):
            made = out / f"{name}-slots-{i + 1}"
            if name == "was" and i == 0: made = Path(slots_dir)
            else: slots.main(words, made, **slot)
            got.append((*tried_out(words, made, out / f"{name}-asked-{i + 1}", src, source, questions, learn), made)); rep["runs"].setdefault(name, []).append(got[-1][1])
        return got
    all_ = recut(W, peel(forms, origin, origin)); changed = all_ != W; sure = set()
    if changed: sure = {k for z in go("list", all_) for k in z[0]} & set(origin)
    how = peel(forms, origin, sure) if sure else {}; used = C.Counter(); U = recut(W, how)
    if sure and U != W:
        a, b = go("was", W), go("proven", U)
        if better([z[1] for z in a], [z[1] for z in b]):
            rep["taken"] = "proven"; rep["slots"] = max(b, key=lambda z: worth(z[1]))[2].name; W = U
            for p, _, s in (how[w] for w in forms if w in how): used.update([(x, "prefix") for x in p] + [(x, "suffix") for x in s])
    given = len(origin)
    if before:
        for r in csv.DictReader(open(before, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE): k = r["letters"], r["slot"]; origin[k] |= set(r["origin"].split()); used[k] = max(used[k], int(r["forms"]))
    rep["list"] = {"given": given, "cut by": changed, "proven": sorted(map(list, sure))}; write(W, out / "words.tsv")
    with open(out / "tries.tsv", "w", encoding="utf-8") as f: f.write("letters\tslot\torigin\tforms\n"); f.writelines(f"{x}\t{s}\t{' '.join(sorted(o))}\t{used[x, s]}\n" for (x, s), o in sorted(origin.items()))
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
