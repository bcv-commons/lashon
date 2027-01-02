"""The one program that carries out the stored questions about PIECES (data/questions.lisp): which piece of a word, or small word beside it, goes with an answer the source gives?
A question is data; what it finds is a row of the language's own kit. A new question needs a new entry, no new program.

  ask WORDS.tsv|RUN SLOTS OUT [--questions=FILE]      the text in its cut, and what the command `slots` made of it (links.tsv: pieces tied to source words)

An entry (entry NAME (asks ...) (of (FIELD VALUE...)...) (unmarked V) (only V...) (against NAME) (writes ...)) gives every source word it is about one answer:
  asks   source F...         the word's own field (several fields: their values together)        layer F     a field other texts add to the source words
         context-fabric Q    yes or no: the word is in the answer of a query, read from the cache (the query is run once for all languages, never here)
         near-word N W...    yes or no: one of the dictionary words W stands at most N words before it
         next-verb F same    yes or no: the next verb in the language's own sentence has the same (or: other) value of field F as this one
         pair-subject R N...  yes or no, of verbs: the subject is exactly two (joined by relation R, or with a dictionary word N), followed through the chapter by what it refers to
  right  the share right a sign needs to be sure, where the source's no is not sure (without it: half)
  of     which source words are asked: only these values of a field. Without it: every word that has the field; for a query that ends in `word role=v`, the verbs
  else-none  a word without the field is a case whose answer is no
  varies N   only dictionary words that the source uses at least N times with the answer and N times without it: a causative among verbs that also stand without one
  against  only the words of this answer and of the other entry's are compared
A token tied surely (grade 2 or 3) to an asked word is a case. A piece SAYS the answer when the odds of the answer with it are `odds` times those without regard to it, also
without the commonest dictionary word behind it. A stem says nothing of another word's grammar. Every sign is looked for on one half of the verses and tried on the other, both ways round.
  asked.tsv   question, writes, where (0 in the word, 1 the word before, 2 after), letters, place, odds, seen, of, halves (in how many halves it was found), held (share right in the
              half it was not learned from), held of, sure (1: found in both halves and right at least half the time in each). Nothing is left out for being weak
  yes.tsv     what the language surely has, by the numbers of a public list (the `yes` lines of the questions file), with the share in a thousand, answer 1; and, from `silence`, what it
              most likely has not, answer 0, with the chance of that in a thousand (orders.py adds to a kit's file what the order of the words says)
  asked.json  per question: cases, rows, rows found when the same answers are dealt out by chance among the cases, and, learned on one half and tried on the other, how often
              a case with the answer has a sign of it (reach) and how often a sign is right; carried: for each answer the share of its cases
              with a sure sign, by where and place (0 the word itself, 1 before, 2 after): what a yes or no about the language is read from"""
import collections as C, hashlib, json, math, os, random
from pathlib import Path
from . import engine, sexp, slots

R = {"odds": 4, "seen": 20, "small word": 6, "right": .5, "tie": 2}
CONTENT = {"10", "11", "20", "30"}
def file():
    """The questions of the source tree in use: questions-hbo.lisp with --source=hbo."""
    f = engine.DATA / f"questions-{os.environ.get('LASHON_KITENGINE_SOURCE')}.lisp"; return f if f.exists() else engine.DATA / "questions.lisp"

def entries(path=None):
    """{name: {what: values}} of the entries this program carries out."""
    E = {e[1]: {x[0]: x[1:] for x in e[2:]} for e, _ in sexp.parse(Path(path or file()).read_text(encoding="utf-8")) if e[0] == "entry"}
    E = {n: {**{k: v for k, v in e.items() if k not in ("of-pieces", "unmarked")}, **{x[0]: x[1:] for x in e["of-pieces"]}} if "of-pieces" in e else e for n, e in E.items()}
    return {n: e for n, e in E.items() if e["asks"][0] in ("source", "layer", "context-fabric", "near-word", "next-verb", "pair-subject") and e["writes"][0][0] in ("category", "renders")}

def mark(src, path=None):
    """The `field` lines of the questions file: a field of a source word read from the word that hangs on it (a noun's case with its preposition). A noun with another such word gets none:
    it is not asked. A line with (verb F) reads it from the word's role and its verb: 1 acts on another, 2 only acts, 3 is acted on;
    2 only at a verb that seldom has an object: one who says or sees something without a noun for it is not asked. A line with (verb-of F) writes on the
    verb who is acted on, when one word alone says it: the person and number of a pronoun, or that it is a noun. Written into the source words themselves, so that a statement of a kit can be held against them."""
    for e, _ in sexp.parse(Path(path or file()).read_text(encoding="utf-8")):
        if e[0] != "field": continue
        name = str(e[1]); o = {x[0]: x[1:] for x in e[2:]}
        if "verb-of" in o:
            role, done = map(str, o["from"]); up = str(o["verb-of"][0]); f, *bad = map(str, o["not"]); host = {str(x) for x in o["of"]}; code = {(str(p), str(n)): str(v) for v, p, n in o["says"]}; on = C.defaultdict(set)
            for w in src.values():
                if w.get(role) == done and up in w: on[w[up]].add(code.get((w.get("11", "0"), w.get("12", "0"))) if w.get("8") == "12" else str(o["else"][0]) if w.get("8") in host else None)
            for m, z in on.items():
                if m in src and src[m].get("8") == slots.VERB and src[m].get(f) not in bad and len(z) == 1 and None not in z: src[m][name] = z.pop()
            continue
        if "verb" in o:
            role, up, acts, done = (str(o[k][0]) for k in ("from", "verb", "acts", "acted-on")); f, *bad = map(str, o["not"]); least = int(o["seldom"][0]); host = {str(x) for x in o["of"]}; full = {w[up] for w in src.values() if w.get(role) == done and up in w}; kind = lambda m: (m.get("6"), m.get("20")); A, B = C.Counter(), C.Counter()
            for g, w in src.items():
                if w.get("8") == slots.VERB and w.get(f) not in bad: A[kind(w)] += 1; B[kind(w)] += g in full
            for w in src.values():
                if w.get("8") not in host or w.get(role) not in (acts, done) or w.get(up) not in src: continue
                m = src[w[up]]
                if m.get("8") != slots.VERB or m.get(f) in bad: continue
                if w[role] == done: w[name] = "3"
                elif w[up] in full: w[name] = "1"
                elif A[kind(m)] >= 5 and 100 * B[kind(m)] < least * A[kind(m)]: w[name] = "2"
            continue
        base, host = str(o["from"][0]), {str(x) for x in o["of"]}; kind = str(o["hung"][0]); say = {(str(l), str(c)): str(v) for v, ls, cs in o["says"] for l in ls for c in cs}; on = C.defaultdict(set)
        for g, w in src.items():
            if w.get("8") == kind and "76" in w: on[w["76"]].add(w.get("6"))
        for g, w in src.items():
            c = w.get(base, "0")
            if c == "0" or w.get("8") not in host: continue
            z = {say.get((l, c)) for l in on.get(g, ())} or {c}
            if len(z) == 1 and None not in z: w[name] = z.pop()
    return src

def answers(E, src, S, cache=None):
    """{question: {source word: its answer, '' for none}} and [questions whose query is not in the cache]"""
    from .answer import key
    mark(src); cache = cache or engine.SET["paths"].get("question_cache"); out, missing, inside = {}, [], {}
    for n, e in E.items():
        if e["asks"][0] == "context-fabric":
            f = Path(cache) / (key(e["asks"][1:]) + ".tsv") if cache else None
            if f and f.exists(): inside[n] = {l.strip() for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")}
            else: missing.append(n)
    picked = {}
    def those(of):
        """The source words with these values, in their order; each choice of words is made once."""
        k = tuple((f, tuple(sorted(vs))) for f, vs in of)
        if k not in picked: picked[k] = [g for g, w in src.items() if all(w.get(f, "0") in vs for f, vs in of)]
        return picked[k]
    for n, e in E.items():
        if n in missing or e["asks"][0] == "next-verb": continue      # its answer depends on the language's own order: next_verb
        kind, what = e["asks"][0], e["asks"][1:]; of = [(str(f), {str(v) for v in vs}) for f, *vs in e.get("of", ())]; plain = {str(v) for v in e.get("unmarked", ())}; only = {str(v) for v in e.get("only", ())}; o = out[n] = {}
        if kind == "context-fabric" and not of and "role=v" in " ".join(what): of = [("8", {slots.VERB})]
        other = inside.get(e["against"][0], set()) if "against" in e else None
        if kind == "near-word":
            near, lemmas = what[0], {str(x) for x in what[1:]}
            for g, x in ((g, any(src[h].get("6") in lemmas for h in S[v][max(0, i - near):i])) for v in S for i, g in enumerate(S[v])): o[g] = "1" if x else ""
        elif kind == "pair-subject": o.update(pairs(src, str(what[0]), {str(x) for x in what[1:]}))
        elif kind == "context-fabric": o.update((g, "1" if g in inside[n] else "") for g in those(of) if other is None or g in inside[n] or g in other)
        else:
            fs = [str(f) for f in what]
            for g in those(of):
                w = src[g]; z = [w.get(f, "0") for f in fs]
                if "0" in z and "else-none" in e: o[g] = ""
                elif "0" not in z: x = ".".join(z); o[g] = "" if x in plain or only and x not in only else x
        if of and kind in ("near-word", "pair-subject"): keep = set(those(of)); o = {g: x for g, x in o.items() if g in keep}
        out[n] = o
        if fixed(e): out[n] = o = {g: "1" if x else "" for g, x in o.items()}
        if "varies" in e:
            c = C.Counter((src[g].get("6"), bool(x)) for g, x in o.items()); least = int(e["varies"][0]); out[n] = {g: x for g, x in o.items() if min(c[src[g].get("6"), True], c[src[g].get("6"), False]) >= least}
    return out, missing

def pairs(src, joined, two):
    """{verb: '1' when its subject is exactly two, '' otherwise}. Two: a subject with (or that is) one of the dictionary words `two`, or a single one with one other joined to it by
    the relation `joined`. Named once, they are followed by what the clause's subject refers to (525) through the chapter. Source trees do not say it of every pair: a no is not sure."""
    kids = C.defaultdict(list); seen = set(); chapter = lambda g: g[:-6]
    for h, w in src.items():
        if w.get("76", "0") != "0": kids[w["76"]].append(h)
    one = lambda x: src[x].get("8") in ("10", "11", "12") and src[x].get("12") == "1"
    def pair(h):
        if src[h].get("6") in two or any(src[x].get("6") in two for x in kids[h]): return True
        more = [x for x in kids[h] if src[x].get("85") == joined and src[x].get("14") == src[h].get("14")]      # every one joined to it, also those without an "and": A, B and C are not two
        return one(h) and len(more) == 1 and one(more[0]) and any(src[y].get("8") == "51" for y in kids[more[0]])
    verbs = [g for g, w in src.items() if w.get("8") == slots.VERB and w.get("525", "0") != "0"]
    for g in verbs:
        if any(src[h].get("84") == "2" and pair(h) for h in kids[g]): seen.add((src[g]["525"], chapter(g)))
    return {g: "1" if (src[g]["525"], chapter(g)) in seen else "" for g in verbs}

def next_verb(W, src, L, field, want):
    """Does the next verb of the sentence, in the order of the LANGUAGE, have the same value of a field (its subject, field 525) as this one? {source verb: "1" or ""}. A language that
    chains its clauses marks a verb by what follows in its own sentence, and that is often not the clause that follows in the source."""
    tie, out = C.defaultdict(list), {}
    for v, t, p, g, q in L:
        if q >= R["tie"] and g in src and src[g].get("8") == slots.VERB and t in W.get(v, ()): tie[v].append((t, g))
    for v, z in tie.items():
        first = {}
        for t, g in sorted(z): first.setdefault(t, g)
        z = [first[t] for t in sorted(first)]
        for a, b in zip(z, z[1:]):
            x, y = src[a].get(field, "0"), src[b].get(field, "0")
            if a != b and "0" not in (x, y): out[a] = "1" if (x == y) == (want == "same") else ""
    return out

def fixed(e):
    """The entry writes one value of its own, whatever value of the source it asked for: (asks source 41) ... (writes (category 534 1))."""
    return len(e["writes"][0]) == 3 and (e["asks"][0] not in ("source", "layer") or len(e["asks"]) == 2)

def says(e, x):
    """An answer as field=value pairs."""
    w = e["writes"][0][1:]
    if len(w) == 1: return f"{w[0]}={x}"
    return " ".join(f"{f}={v}" for f, v in zip(w, x.split("."))) if not fixed(e) else f"{w[0]}={w[1]}"

def cases(W, src, L):
    """[(source word, half of the verses, signs)]: every token tied to a source word, with its pieces and the small words beside it."""
    tie, busy = C.defaultdict(set), C.defaultdict(set); out = []
    for v, t, p, g, q in L:
        if q >= R["tie"] and g in src: tie[v, t].add(g); busy[v, t] |= {g} if src[g].get("8") in CONTENT else set()
    for (v, t), G in sorted(tie.items()):
        if t not in W.get(v, ()): continue
        w = W[v][t]; z = {(0, str(w[p]), slots.spot(w, p)) for p in w}; z = {y for y in z if y[2] != "stem"}; half = int(hashlib.sha256(v.encode()).hexdigest(), 16) % 2
        for side, k in ((1, t - 1), (2, t + 1)):
            x = W[v].get(k)
            n = slots.small(x)
            if n and not busy[v, k] - G: z.add((side, n, "whole"))
        out += [(g, half, tuple(sorted(z))) for g in sorted(G)]
    return out

odds = lambda a, b: (a + .5) / (b + .5)
def many(e, src, verse):
    """What a sign has to go with more than one of: the dictionary words of the source. Where the entry says (one-word CLASS...), a word of that class is one dictionary word in all its places
    (we), and a sign of it could never do so: there it is the books."""
    k = {str(x) for x in e.get("one-word", ())}; return lambda g: (src[g].get("6"), verse(g)[0]) if src[g].get("8") in k else src[g].get("6")

def found(X, lemma, seen):
    """{(sign, answer): (odds, with the answer, all)} in the cases [(source word, signs, answer)]"""
    n, N, B = C.Counter(), C.Counter(), C.Counter()
    for (z, x), k in C.Counter((z, x) for _, z, x in X).items():      # each distinct case once, with its number: the order of first sight stays, and with it every tie
        B[x] += k
        for y in z: N[y] += k; n[y, x] += k * bool(x)
    T = len(X); got = {k: a for k, a in n.items() if k[1] and a >= seen / 2 and N[k[0]] >= seen and odds(a, N[k[0]] - a) >= R["odds"] * odds(B[k[1]], T - B[k[1]])}
    if not got: return {}
    want = {y for y, _ in got}; D, A, M = C.defaultdict(C.Counter), C.defaultdict(C.Counter), C.Counter()
    for (l, z, x), k in C.Counter((lemma(g), z, x) for g, z, x in X).items():
        M[l] += k; M[l, x] += k
        for y in z:
            if y in want: A[y][l] += k; D[y, x][l] += k
    out = {}
    for (y, x), a in got.items():
        top, k = D[y, x].most_common(1)[0]; a2, n2 = a - k, N[y] - A[y][top]; b2 = B[x] - M[top, x]      # an ending goes with many words: it holds without its commonest one
        q = min(odds(a, N[y] - a) / odds(B[x], T - B[x]), odds(a2, n2 - a2) / odds(b2, T - M[top] - b2))
        if q >= R["odds"]: out[y, x] = (q, a, N[y])
    return out

def ask(X, lemma, right=None):
    """One question: rows [(answer, sign, odds, seen, of, halves, held share, held of, sure)] and its figures. X: [(source word, half, signs, answer)]"""
    whole = found([(g, z, x) for g, h, z, x in X], lemma, R["seen"]); part = [found([(g, z, x) for g, h, z, x in X if h == k], lemma, R["seen"] / 2) for k in (0, 1)]
    n, N, by = C.Counter(), C.Counter(), [C.defaultdict(list), C.defaultdict(list)]; need = hit = said = good = 0
    for k in (0, 1):
        for y, x in part[k]: by[k][y].append(x)
    for (h, z, x), i in C.Counter((h, z, x) for _, h, z, x in X).items():
        for y in z: N[h, y] += i; n[h, y, x] += i
        best = max(((part[1 - h][y, a][0], a) for y in z for a in by[1 - h].get(y, ())), default=None)
        need += i * bool(x); hit += i * bool(best and x and best[1] == x); said += i * bool(best); good += i * bool(best and best[1] == x)
    rows = []
    for (y, x), (q, a, c) in sorted(whole.items(), key=lambda k: (k[0][1], -k[1][0], k[0][0])):
        t = [(n[1 - k, y, x], N[1 - k, y]) for k in (0, 1) if (y, x) in part[k]]; r, m = sum(i for i, _ in t), sum(j for _, j in t)
        rows.append((x, *y, round(q, 1), a, c, len(t), round(r / m, 2) if m else "", m, int(len(t) == 2 and all(j and i >= (right or R["right"]) * j for i, j in t))))
    return rows, {"cases": len(X), "with the answer": need, "reach": round(hit / max(1, need), 3), "right": round(good / max(1, said), 3), "said": said}

def widened(E):
    """The entries asked of a choice inside a class of words (the future: of plain statements only), asked of the whole class. A kit's row is used on every word, and nobody tells it which
    verb is a plain statement: what holds only inside the choice stays as a row, but is not sure. Not for a choice the question itself needs: against another entry, verbs that vary.
    An entry may name the wider choice and its bar itself: (wide BAR (FIELD VALUES)), where the other words of the class have no answer at all and so prove nothing."""
    return {n: {**e, "of": [x for x in e["of"] if str(x[0]) == "8"] + list(e["wide"][1:] if "wide" in e else []), **({"right": e["wide"][:1]} if "wide" in e else {})} for n, e in E.items() if any(str(x[0]) != "8" for x in e.get("of", ())) and any(str(x[0]) == "8" for x in e["of"]) and not {"against", "varies"} & set(e)}

def holds(X, rows, right=None):
    """The signs of the sure rows that hold in both halves of these cases too."""
    sure = {(z[1:4], z[0]) for z in rows if z[-1]}; want = {y for y, _ in sure}; n, N = C.Counter(), C.Counter()
    for (h, z, x), i in C.Counter((h, z, x) for _, h, z, x in X).items():
        for y in z:
            if y in want: N[h, y] += i; n[h, y, x] += i
    return {k for k in sure if all(N[h, k[0]] and n[h, k[0], k[1]] >= (right or R["right"]) * N[h, k[0]] for h in (0, 1))}

def carried(X, rows):
    """{answer: {"where place": share of the cases with this answer that have a sure row for it there}}"""
    sure = {(z[0], z[1:4]): f"{z[1]} {z[3].rstrip('+')}" for z in rows if z[-1]}; n, N = C.Counter(), C.Counter()
    for g, h, z, x in X:
        if x: N[x] += 1; n.update((x, w) for w in {sure[x, y] for y in z if (x, y) in sure})
    return {x: {w: round(n[x, w] / N[x], 3) for y, w in sorted(n) if y == x} for x in sorted(N)}

def chosen(sheet, questions=None):
    """[(field=value no longer sure, the list's number, its answer, where that is from)]: what a public list's answers about the language settle, by the `choose` lines of the questions file.
    sheet: a TSV with question, answer, origin. A guess from a relative counts like the language's own answer and is named as such."""
    import csv
    if not sheet: return []
    A = {r["question"]: r for r in csv.DictReader(open(sheet, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)}; out = []
    for e, _ in sexp.parse(Path(questions or file()).read_text(encoding="utf-8")):
        if e[0] != "choose": continue
        o = {x[0]: [str(y) for y in x[1:]] for x in e[1:]}; n, *when = o["by"]
        if n in A and A[n]["answer"] in when: out.append((f"{o['quiet'][0]}={o['quiet'][1]}", n, A[n]["answer"], A[n]["origin"]))
    return out

def yes(questions, rep):
    """[(the list's number, share in a thousand, the question it is read from)]: what the language surely has, by the (yes ...) lines of the questions file."""
    out = []
    for e, _ in sexp.parse(Path(questions or file()).read_text(encoding="utf-8")):
        if e[0] != "yes": continue
        bar = next(x[1] for x in e[2:] if x[0] == "share"); got = []
        for x in e[2:]:
            if x[0] != "from": continue
            o = {y[0]: set(y[1:]) for y in x[2:]}
            had = [(round(1000 * sum(w.get(p, 0) for p in o["where"])), x[1]) for v, w in (rep["questions"].get(x[1], {}).get("carried") or {}).items() if "says" not in o or v in o["says"]]
            got += had if "both" not in o else [sorted(had)[-2]] if len(had) > 1 else []      # both: a language that tells two things apart has a sign for each, so the weaker of the two counts
        if got and max(got)[0] >= 10 * bar: out.append((e[1], *max(got)))
    return out

def variety(W, verses, most=20000):
    """How many different word forms there are among the words of the text, in an even sample of at most `most` of them: a measure that does not hang on the cut."""
    T = [["".join(str(x[p]) for p in sorted(x)) for _, x in sorted(W[v].items())] for v in sorted(W) if v in verses]; k = max(1, sum(map(len, T)) // most)
    z = [w for w in [w for v in T[::k] for w in v][:most] if any(c.isalpha() for c in w)]; return round(len(set(z)) / len(z), 4) if z else 0

def no(questions, rep):
    """[(the list's number, the chance of a no in a thousand, "silence", 0)]: where little or nothing was found and that means something, by the (silence ...) line of the questions file."""
    E = [e for e, _ in sexp.parse(Path(questions or file()).read_text(encoding="utf-8"))]; z = next((e for e in E if e[0] == "silence"), None)
    if z is None or not rep.get("variety"): return []
    o = {x[0]: x[1:] for x in z[1:]}; world = {str(p): n / 100 for p, n in o["world"]}; c, *u = (x / 1000 for x in o["weights"]); said = {y[0] for y in yes(questions, rep)}; Q = rep["questions"]; out = []
    at = lambda w, places: sum(w.get(p, 0) for p in places); odds = lambda x: math.log(x / (1 - x))
    for e in E:
        if e[0] != "yes" or e[1] not in world or e[1] in said: continue
        F = [(x[1], {y[0]: set(y[1:]) for y in x[2:]}) for x in e[2:] if x[0] == "from"]
        if sum(Q.get(n, {}).get("with the answer", 0) for n in {n for n, _ in F}) < o["cases"][0]: continue
        found = max((at(w, f["where"]) for n, f in F for v, w in (Q.get(n, {}).get("carried") or {}).items() if "says" not in f or v in f["says"]), default=0)
        p = 1 / (1 + math.exp(-(c + u[0] * odds(min(max(world[e[1]], .02), .98)) + u[1] * math.log(found + .005) + u[2] * math.log(rep["variety"]))))
        if 100 * p >= o["bar"][0]: out.append((e[1], round(1000 * p), "silence", 0))
    return out

def witnessed(n, E, kept):
    """An entry (with OTHER) is asked of another source tree too, by OTHER: the (value, where, letters, place) that only this one found. They stay, but are not sure."""
    o = str(E[n]["with"][0]) if "with" in E[n] else None
    return set() if o is None else {z[:4] for z in kept[n]} - {z[:4] for z in kept.get(o, ())}

def other_part(cut, out, source="hbo", least=300, call=None):
    """The other part of the SAME text (the Tanakh of an edition whose New Testament the kit is made from), asked through its own source tree, in the kit's OWN cut: [(name, folder of its answers)], [] where
    there is none. The cut must be the same: an ending the two parts cut otherwise is two endings, and what one part teaches fits no word of the other. In a program of its own, for a source is chosen before the settings are read."""
    import subprocess, sys
    from .onboard import BOOKS
    if os.environ.get("LASHON_KITENGINE_SOURCE") or Path(cut).is_dir() or source not in (engine.SET["paths"].get("sources") or {}): return []
    with open(cut, encoding="utf-8") as f: next(f); n = len({v for v in (l.split("\t", 1)[0] for l in f) if v[:3] in BOOKS[:39]})
    if n < least: return []
    out = Path(out); out.mkdir(parents=True); env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(Path(__file__).resolve().parents[2]), *filter(None, [os.environ.get("PYTHONPATH")])])}
    for a in (["slots", cut, out / "slots"], ["ask", cut, out / "slots", out / "asked"]):
        (call or subprocess.run)([sys.executable, "-m", "lashon.kitengine", *(str(Path(x).resolve()) if isinstance(x, Path) or x == cut else x for x in a), f"--source={source}"], check=True, env=env, stdout=subprocess.DEVNULL)
    return [(source, out / "asked")]

def main(path, slots_dir, out, questions=None, source=None, cache=None, seed=1):
    from . import onboard
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = source.w; W = slots.words(path); S = C.defaultdict(list)
    for g in sorted(src, key=lambda g: (len(g), g)):
        b, c, v = source.verse(g); S[f"{onboard.BOOKS[int(b) - 1]} {int(c)}:{int(v)}"].append(g)
    with open(Path(slots_dir) / "links.tsv", encoding="utf-8") as f:
        next(f); L = [(v, int(t), int(p), g, int(q)) for v, t, p, g, k, q, _ in (l.rstrip("\n").split("\t") for l in f) if k == "word"]
    E = entries(questions); A, missing = answers(E, src, S, cache); A.update({n: next_verb(W, src, L, str(e["asks"][1]), e["asks"][2]) for n, e in E.items() if e["asks"][0] == "next-verb"}); X = cases(W, src, L); rng = random.Random(seed)
    rep = {"what": "the stored questions, asked of the pieces of words", "variety": variety(W, S), "questions": {}, "not in the cache": missing}; out.mkdir(parents=True)
    with open(out / "asked.tsv", "w", encoding="utf-8") as f:
        kept = {}; wide = widened(E); AW, _ = answers(wide, src, S, cache)
        f.write("question\twrites\twhere\tletters\tplace\todds\tseen\tof\thalves\theld\theld of\tsure\n")
        for n, e in E.items():
            if n not in A: continue
            Y = [(g, h, z, A[n][g]) for g, h, z in X if g in A[n]]
            if not any(y[3] for y in Y): rep["questions"][n] = {"cases": len(Y), "with the answer": 0}; continue
            lemma = many(e, src, source.verse); rows, r = ask(Y, lemma, float(e["right"][0]) if "right" in e else None); dealt = [y[3] for y in Y]; rng.shuffle(dealt)
            if n in AW:
                good = holds([(g, h, z, AW[n][g]) for g, h, z in X if g in AW[n]], rows, float(wide[n]["right"][0]) if "right" in wide[n] else None); r["sure only inside the choice"] = sum(1 for z in rows if z[-1] and (z[1:4], z[0]) not in good)
                rows = [(*z[:-1], int(bool(z[-1]) and (z[1:4], z[0]) in good)) for z in rows]
            r["rows"] = len(rows); r["sure rows"] = sum(z[-1] for z in rows); r["rows by chance"] = len(found([(g, z, x) for (g, h, z, _), x in zip(Y, dealt)], lemma, R["seen"])); rep["questions"][n] = r
            r["carried"] = {says(e, x): w for x, w in carried(Y, rows).items()}; kept[n] = [(says(e, z[0]), *z[1:]) for z in rows]
        alone = {n: witnessed(n, E, kept) for n in kept}
        for n, Z in kept.items():
            if alone[n]: rep["questions"][n]["sure rows"] = sum(1 for z in Z if z[-1] and z[:4] not in alone[n]); rep["questions"][n]["seen by one tree only"] = len(alone[n])
            f.writelines("\t".join(map(str, (n, *z[:-1], int(bool(z[-1]) and z[:4] not in alone[n])))) + "\n" for z in Z)
    from . import itself
    own, rep["itself"], twice, agree = itself.yes([e for e, _ in sexp.parse(Path(questions or file()).read_text(encoding="utf-8"))], W, S, src, L)
    with open(out / "agreeing.tsv", "w", encoding="utf-8") as f: f.write("letters\tsource\tnumber\tseen\tof\n"); f.writelines("\t".join(map(str, z)) + "\n" for z in agree)
    with open(out / "doubled.tsv", "w", encoding="utf-8") as f: f.write("letters\tbase\tclass\thow\tseen\n"); f.writelines("\t".join(map(str, z)) + "\n" for z in twice)
    with open(out / "yes.tsv", "w", encoding="utf-8") as f: f.write("question\tshare\tfrom\tanswer\n"); f.writelines("\t".join(map(str, (*z, 1))) + "\n" for z in yes(questions, rep)); f.writelines("\t".join(map(str, z)) + "\n" for z in [*no(questions, rep), *own])
    json.dump(rep, open(out / "asked.json", "w"), indent=1); return rep
