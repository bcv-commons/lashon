"""Part to part with open slots: every piece of every word of the translation, every part of every source word, each filled, filled weakly, or open.

  slots WORDS.tsv|RUN OUT [--source=hbo]     WORDS.tsv: verse (as 'MAT 1:1', numbered as the source), t (token), p (piece), part, token and, if the cut says it, slot (prefix,
                                             stem, suffix, whole): a text in its cut.
                                             RUN: a finished run of the kit engine (the text in the cut of its view)

A source word has one slot for itself and one for each thing its form says beyond that (SAYS): the person of a verb, 'more than one', a case. What is the usual
form and says nothing (one; the case of a subject or an object) has no slot.

Round 1: three runs of the aligner, pieces against slots. A link both ways in all runs is grade 3, both ways in one or two runs grade 2, one way in every run 1.
A second look, three runs with the words of the source alone: a link steady there and not in the first look is grade 2 (42 of 55 right).
Round 2: an open or weak slot is filled from what the whole text shows, without the aligner. A source word is at home on the token its own slot is tied to. What says
its person or its case is a piece of that token, or a small word beside it. A piece SAYS a value when it stands with source words of that value `ratio` times as often
as with words of the same kind and another value. A thing may be said twice (a pronoun and the ending of its verb): further
signs of the same value are tied too, one grade lower. An ending goes with many words, a stem with few: the cases must come from `words` different dictionary words, and
hold without the commonest of them, and a stem says nothing of another word's grammar (pronouns, which are few, are left out of that count). A piece tied to another source word is not taken. An open source word and an open
piece that were steadily tied elsewhere are tied weakly. A language need not say what the source says: where fewer than `said` of the words of a slot have a sign near
them, the slot stays open, and slots.json shows the share. Nothing of round 1 is taken away.

  links.tsv    verse, t, p, source, slot, grade (3 sure, 2 likely, 1 weak), round
  signs.tsv    slot, value, where (0 in the word, 1 the word before, 2 the word after), letters, place (whole, prefix, stem, suffix; first, later where the cut does not say), ratio, seen, of
  (what a piece says of the time, the command, the negation of a verb and of much else: the stored questions, asker.py)
  slots.json   slots, and how many each round filled
Judged by a language model that does not see the grade: filled slots 175 of 216 right on Swahili, Turkish and Finnish, on which this was made; 77 of 120 on Kyaka, a language
nothing was made on. So a filled slot is never grade 3."""
import collections as C, csv, json
from pathlib import Path
from . import engine

R = {"ratio": 4, "seen": 20, "words": 5, "small word": 6, "runs": 3, "steady": 3, "steady share": .3, "said": .05,
     "grade": {"case": (2, 2), "many": (2, 2), "who": (1, 2), "word": (1, 1)}}      # of a filled slot: (by a whole word, by a piece)
VERB, PRONOUN = "20", "12"
SAYS = {"who": lambda w: f"{w.get('11') or 0}.{w.get('12') or 0}" if w.get("8") == VERB and (w.get("11") or "0") != "0" else None,
        "many": lambda w: w.get("12") if w.get("8") in ("10", "11", "12", "30") and (w.get("12") or "0") != "0" else None,
        "case": lambda w: w.get("14") if w.get("8") in ("10", "11", "12", "30") and (w.get("14") or "0") != "0" else None}
MARKED = {"who": lambda x: True, "many": lambda x: x != "1", "case": lambda x: x in ("2", "3")}      # the values that have a slot

class Piece(str):
    """The letters of a piece; `at`: what it is in its word, as the cut says: prefix, stem, suffix, whole."""
    at = None
    def __new__(cls, letters, at=None): x = super().__new__(cls, letters); x.at = at; return x
KIND = {"0": "stem", "2": "prefix", "3": "suffix"}      # the kinds of piece of a run's view

def words(path):
    """{verse: {token: {piece: letters}}}, from a table, or from a finished run of the kit engine: its text in the cut its own view makes."""
    W = C.defaultdict(dict)
    if Path(path).is_dir():
        from . import onboard
        path = Path(path); form = {}; letters = dict(l.rstrip("\n").split("\t") for l in list(open(path / "tree" / "forms.tsv", encoding="utf-8"))[1:])
        with open(path / "tree" / "words.tsv", encoding="utf-8") as f:
            ix = {x: i for i, x in enumerate(next(f).rstrip("\n").split("\t"))}
            for l in f:
                z = l.rstrip("\n").split("\t")
                if z[ix["67"]] not in ("", "0") and z[0] == z[ix["98"]]: form[z[0]] = letters[z[ix["67"]]], f"{onboard.BOOKS[int(z[ix['78']]) - 1]} {int(z[ix['79']])}:{int(z[ix['80']])}", int(z[ix["81"]]) - 1
        cuts = C.defaultdict(list)
        for l in open(path / "view" / "t.ids", encoding="utf-8"):
            for x in l.split(): u, a, b, _ = x.split(":"); cuts[u].append((int(a), int(b), KIND.get(_)))
        for u, (w, v, t) in form.items():
            at = {a: q for a, _, q in sorted(cuts.get(u) or [], key=str)}; k = [a for a in sorted(at) if 1 < a <= len(w)]
            W[v][t] = {n: Piece(w[a - 1:b].lower(), at.get(a) if k else "whole") for n, (a, b) in enumerate(zip([1] + k, [a - 1 for a in k] + [len(w)]))}
        return W
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE): W[r["verse"]].setdefault(int(r["t"]), {})[int(r["p"] or 0)] = Piece((r["part"] or r["token"]).lower(), r.get("slot") or None)
    return W

def cut_of(path, out, twin=False):
    """A text in its cut for learning: a twin's without the verses held back. None without a path."""
    if not path: return None
    from . import heldback
    with open(path, encoding="utf-8") as f, open(out, "x", encoding="utf-8") as g:
        g.write(next(f)); g.writelines(l for l in f if not (twin and heldback.held(l.split("\t", 1)[0])))
    return Path(out)

def small(x):
    """A small word, whole, also where the cut takes it apart (Hindi 'ko'); '' for a longer one or none."""
    n = "".join(str(x[p]) for p in sorted(x)) if x else ""; return n if len(n) <= R["small word"] else ""

def spot(w, p):
    """_place, told more finely: a beginning with another piece before it is "prefix+", an ending with another piece behind it "suffix+" (Swahili si- is 'I ... not' in front, only 'not' in m-si-)."""
    x = _place(w, p); return x + "+" if x == "prefix" and p != min(w) or x == "suffix" and p != max(w) else x

def _place(w, p):
    """What a piece is in its word. Where the cut does not say: whole, first, later."""
    return "whole" if len(w) == 1 else getattr(w[p], "at", None) or ("first" if p == min(w) else "later")

def aligned(rows):
    """One run: per row the links both ways, and those one way."""
    import shutil, subprocess, tempfile
    exe = shutil.which("eflomal-align") or "/opt/homebrew/bin/eflomal-align"
    if not Path(exe).exists(): raise SystemExit("the outside aligner is not here: eflomal-align")
    with tempfile.TemporaryDirectory() as d:
        for k, f in enumerate("st"): Path(d, f).write_text("".join(" ".join(x.replace(" ", "_") for x in r[k]) + "\n" for r in rows), encoding="utf-8")
        subprocess.run([exe, "--overwrite", "-m", "3", "-s", d + "/s", "-t", d + "/t", "-f", d + "/f", "-r", d + "/r"], check=True, capture_output=True)
        rd = lambda f: [{tuple(map(int, x.split("-"))) for x in l.split()} for l in open(d + "/" + f)]
        return [(a & b, a | b) for a, b in zip(rd("f"), rd("r"))]

def first(W, S, src, align):
    """Round 1 -> {(verse, t, p, source, slot): grade}"""
    rows, at = [], []
    for v in W:
        s = [(g, k) for g in S[v] for k in ["word"] + [k for k, say in SAYS.items() if say(src[g]) and MARKED[k](say(src[g]))]]; t = [(t, p) for t in sorted(W[v]) for p in sorted(W[v][t])]
        if not s or not t: continue
        rows.append(([f"g{src[g].get('6')}" if k == "word" else f"{k}{SAYS[k](src[g])}" for g, k in s], [W[v][a][p] + ("" if len(W[v][a]) == 1 else "~" + _place(W[v][a], p)) for a, p in t])); at.append((v, s, t))
    both, one = C.Counter(), C.Counter()
    for _ in range(R["runs"]):
        for n, (b, u) in enumerate(align(rows)): both.update((n, *z) for z in b); one.update((n, *z) for z in u)
    out = {}
    for (n, i, j), c in one.items():
        g = 3 if both[n, i, j] == R["runs"] else 2 if both[n, i, j] else 1 if c == R["runs"] else 0
        if g: v, s, t = at[n]; out[(v, *t[j], *s[i])] = g
    only = [([x for x, (_, k) in zip(row[0], s) if k == "word"], row[1]) for row, (_, s, _) in zip(rows, at)]; both = C.Counter()      # the second look: the words alone
    for _ in range(R["runs"]):
        for n, (b, _) in enumerate(align(only)): both.update((n, *z) for z in b)
    for (n, i, j), c in both.items():
        v, s, t = at[n]; z = (v, *t[j], [x for x in s if x[1] == "word"][i][0], "word")
        if c == R["runs"] and out.get(z, 0) < 2: out[z] = 2
    return out

def second(W, S, src, L):
    """Round 2 -> the new links [(verse, t, p, source, slot, grade)], the signs"""
    st, ss, home, busy = C.defaultdict(int), C.defaultdict(int), {}, C.defaultdict(set); pron = lambda g: src[g].get("8") == PRONOUN
    for (v, t, p, g, k), q in sorted(L.items()):
        st[v, t, p] = max(st[v, t, p], q); ss[g, k] = max(ss[g, k], q)
        if k == "word" and q >= 2:
            busy[v, t, p].add(g)
            if q > home.get(g, (0,))[0]: home[g] = (q, v, t, p)
    def near(g):                             # where the slots of g may be said: [(place beside, token, piece)]
        _, v, t, p = home[g]; w = W[v][t]; free = lambda *x: not busy[(v, *x)] - {g}
        c = [(0, t, q) for q in sorted(w) if q != p and free(t, q) and (_place(w, q) != "stem" or pron(g))] if len(w) > 1 else []
        if len(w) == 1 or pron(g): c.append((0, t, p))
        for side, n in ((1, t - 1), (2, t + 1)):
            x = W[v].get(n)
            if small(x) and all(free(n, q) for q in x): c.append((side, n, min(x)))
        return c
    sign = lambda v, c: (c[0], small(W[v][c[1]]), "whole") if c[0] else (c[0], W[v][c[1]][c[2]], spot(W[v][c[1]], c[2])); inside = lambda v, c: not c[0] and len(W[v][c[1]]) > 1
    n, N, M, D = C.Counter(), C.Counter(), C.Counter(), C.defaultdict(C.Counter); A = C.defaultdict(C.Counter); cand = {g: near(g) for g in home}
    for g, (_, v, t, p) in home.items():
        for k, say in SAYS.items():
            x = say(src[g])
            if not x: continue
            N[k, x] += 1; N[k] += 1; w6 = "" if pron(g) else src[g].get("6"); M[k, x, w6] += 1; M[k, w6] += 1
            for z in {sign(v, c) for c in cand[g]}: n[k, x, z] += 1; n[k, z] += 1; D[k, x, z][w6] += 1; A[k, z][w6] += 1
    def ratio(k, x, z):
        d = D[k, x, z]; few = d[""]; o = {w: c for w, c in d.items() if w}; a = n[k, x, z]; b = n[k, z] - a; yes, no = N[k, x], N[k] - N[k, x]
        if a < R["seen"]: return 0
        plain = (a / yes) / ((b + 1) / max(1, no))
        if sum(o.values()) <= few: return plain
        top = max(o, key=o.get); a2 = a - o[top]; b2 = b - (A[k, z][top] - o[top]); yes2, no2 = yes - M[k, x, top], no - (M[k, top] - M[k, x, top])      # an ending goes with many words: it must hold without its commonest one
        if len(o) < R["words"] or a2 < R["seen"]: return 0
        return min(plain, (a2 / max(1, yes2)) / ((b2 + 1) / max(1, no2)))
    say_of = lambda k, g: SAYS[k](src[g])
    wide = lambda *z: sum(D[z].values()) > 2 * D[z][""]
    new, of, has = [], C.Counter(), C.Counter(); best = {}; known = {}
    def rated(*z):
        if z not in known: known[z] = ratio(*z)
        return known[z]
    for g, (_, v, t, p) in home.items():
        for k, say in SAYS.items():
            x = say(src[g])
            if not x or not MARKED[k](x): continue
            z = [(rated(k, x, sign(v, c)), c) for c in cand[g]]
            if pron(g): z = [y for y in z if y[0] >= R["ratio"] and wide(k, x, sign(v, y[1]))] or z      # 'I-of': the piece that says 'of' of other words too, not the 'I'
            best[g, k] = max(z, default=(0, None)); of[k] += 1; has[k] += best[g, k][0] >= R["ratio"]
    said = {k: round(has[k] / of[k], 3) for k in of}      # a language need not say what the source says: a few chance signs are no reason to fill a slot
    for g, (_, v, t, p) in home.items():
        for k in SAYS:
            if (g, k) not in best or said[k] < R["said"]: continue
            r, c = best[g, k]; x = say_of(k, g)
            for c2 in cand[g]:               # a language may say a thing twice: a pronoun and the ending of its verb
                if (c2 != c or ss[g, k] >= 2) and (v, c2[1], c2[2], g, k) not in L and rated(k, x, sign(v, c2)) >= R["ratio"]: new.append((v, c2[1], c2[2], g, k, max(1, R["grade"][k][inside(v, c2)] - 1)))
            if ss[g, k] >= 2: continue
            if r >= R["ratio"]: new.append((v, c[1], c[2], g, k, R["grade"][k][inside(v, c)]))
    tied, all_ = C.Counter(), C.Counter(); name = lambda v, t, p: (W[v][t][p], _place(W[v][t], p))
    for (v, t, p, g, k), q in L.items():
        if k == "word" and q == 3: tied[name(v, t, p), src[g].get("6")] += 1; all_[name(v, t, p)] += 1
    for v in W:
        open_ = [(t, p) for t in W[v] for p in W[v][t] if st[v, t, p] < 2]
        c = [(g, x) for g in S[v] if ss[g, "word"] < 2 for x in open_ if tied[name(v, *x), src[g].get("6")] >= max(R["steady"], R["steady share"] * all_[name(v, *x)])]; a, b = C.Counter(g for g, _ in c), C.Counter(x for _, x in c)
        new += [(v, *x, g, "word", 1) for g, x in c if a[g] == b[x] == 1]
    signs = sorted((k, x, z[0], z[1], z[2], round(ratio(k, x, z), 1), n[k, x, z], n[k, z]) for k, x, z in (q for q in n if len(q) == 3) if MARKED[k](x) and said.get(k, 0) >= R["said"] and ratio(k, x, z) >= R["ratio"])
    return [z for z in new if z[:5] not in L or L[z[:5]] < z[5]], signs, said

def main(path, out, source=None, align=aligned):
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    from . import onboard
    if source is None: source = engine.Source(engine.SET["paths"]["source_tree"])
    src = source.w; S = C.defaultdict(list); W = words(path)
    for g in sorted(src, key=lambda g: (len(g), g)):
        b, c, v = source.verse(g); S[f"{onboard.BOOKS[int(b) - 1]} {int(c)}:{int(v)}"].append(g)
    W = {v: w for v, w in W.items() if v in S}
    if not W: raise SystemExit(f"{path}: no verse of it is a verse of the source")
    L = first(W, S, src, align); new, signs, said = second(W, S, src, L); rep = {"what": "every part of the source and of the translation as a slot", "verses": len(W), "slots": {}}
    a, b = {(z[3], z[4]) for z in L}, {(z[3], z[4]) for z in new}; n = C.Counter()
    for v in W:
        for g in S[v]:
            for k in ["word"] + [k for k, say in SAYS.items() if say(src[g]) and MARKED[k](say(src[g]))]: n[k] += 1; n[k, 1] += (g, k) in a; n[k, 2] += (g, k) in a or (g, k) in b
    for k in ("word", *SAYS):
        if n[k]: rep["slots"][k] = {"all": n[k], "filled in round 1": n[k, 1], "after round 2": n[k, 2], "open": n[k] - n[k, 2], **({"said by a piece here": said.get(k, 0)} if k != "word" else {})}
    pieces = {(v, t, p) for v in W for t in W[v] for p in W[v][t]}; rep["pieces"] = {"all": len(pieces), "filled in round 1": len({z[:3] for z in L}), "after round 2": len({z[:3] for z in L} | {z[:3] for z in new})}; rep["signs"] = len(signs)
    out.mkdir(parents=True)
    with open(out / "links.tsv", "w", encoding="utf-8") as f:
        f.write("verse\tt\tp\tsource\tslot\tgrade\tround\n")
        for z, q, r in sorted([(z, q, 1) for z, q in L.items()] + [(z[:5], z[5], 2) for z in new], key=lambda y: (y[0][3], y[0][4], y[0][1:3], y[2])): f.write("\t".join(map(str, (*z, q, r))) + "\n")
    with open(out / "signs.tsv", "w", encoding="utf-8") as f: f.write("slot\tvalue\twhere\tletters\tplace\tratio\tseen\tof\n"); f.writelines("\t".join(map(str, z)) + "\n" for z in signs)
    json.dump(rep, open(out / "slots.json", "w"), indent=1); return rep
