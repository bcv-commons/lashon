"""The second command: the questions asked of a language's database, and the first layers of its OWN tree.
`python -m lashon.kitengine answer RUN_FOLDER OUT [--questions=FILE] [--cache=FOLDER]`

It reads RUN_FOLDER/language.duckdb (never writes it) and ../in/words.tsv (which verses are held back: scored on, never learned
from). The questions are data/questions.lisp: one entry = one question, with its bars and its judge. An entry asks the database
alone (the order of the pieces), the source through the sure ties (what a piece goes with), or the source texts through Context
Fabric (clause level; the answer of each query is read from a cache that `questions` fills once for all languages: the engine
itself never imports Context Fabric). Every answer about a piece is judged on the held chapters and taken back when it does not
hold there. It writes, without a source id in any tree file:
  tree.tsv    every part of every word as a numbered row (its slot, the categories its piece goes with, a sureness)
  words.tsv   every word with its broad class      groups.tsv  the language's phrases and clauses, each with its span
  forms.tsv   the only file with letters            group_ties.tsv  group -> source group, a layer of its own
  apart.tsv   the source's groups the language does not keep together
  pieces.tsv, parts.tsv, answers.tsv, report.json   every piece in its place, each answer with its held figures, the figures per entry
Same database, same questions, same cache: the same bytes."""
import json, hashlib, collections as C
from pathlib import Path
from . import sexp, engine
BOOKS = "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
SIDE = {"after": "after the stem", "before": "before the stem"}

from .pieceworth import ties, worth

def load(run):
    import duckdb
    con = duckdb.connect(str(run / "language.duckdb"), read_only=True); held = set()
    f = run.parent / "in" / "words.tsv"
    if f.exists():
        for l in open(f, encoding="utf-8"):
            x = l.split("\t")
            if x[2] == "held": b, cv = x[1].split(" "); c, v = cv.split(":"); held.add((BOOKS.index(b) + 1, int(c), int(v)))
    W = {}
    for w, k, of, l, kind, pid, b, c, v in con.execute("select p.word_id, p.k, p.of, p.letters, p.kind, p.part_id, w.book, w.chapter, w.verse from part p join word w using (word_id) where p.kind <> 'stem' order by 1, 2").fetchall():
        W.setdefault(w, {"held": (b, c, v) in held, "after": [], "before": []})["after" if kind == "after the stem" else "before" if kind == "before the stem" else "after"].append((l, pid))
    return con, W

def seqs(W, side, split):
    """word -> its pieces of one side, read OUTWARD from the stem, the outermost of a split piece marked '#'"""
    out = {}
    for w, d in W.items():
        ps = [l for l, _ in d[side]]
        if side == "before": ps = ps[::-1]
        if ps: out[w] = [p + ("#" if p in split and i == len(ps) - 1 else "") for i, p in enumerate(ps)]
    return out

def slots(S, W, MIN, RATIO):
    pair = C.Counter()
    for w, ps in S.items():
        if W[w]["held"]: continue
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)): pair[ps[i], ps[j]] += 1
    edges = sorted(((c, a, b) for (a, b), c in pair.items() if a != b and c >= MIN and 100 * c >= RATIO * (c + pair[b, a])), key=lambda e: (-e[0], e[1], e[2]))
    after = C.defaultdict(set)
    def reach(x, y):
        seen = set(); st = [x]
        while st:
            z = st.pop()
            if z == y: return True
            if z not in seen: seen.add(z); st.extend(after[z])
        return False
    for c, a, b in edges:
        if not reach(b, a): after[a].add(b)
    pre = C.defaultdict(set)
    for a, bs in after.items():
        for b in bs: pre[b].add(a)
    slot = {}
    def s(x):
        if x not in slot: slot[x] = 0; slot[x] = 1 + max((s(a) for a in pre[x]), default=0)
        return slot[x]
    for x in sorted({e for ps in S.values() for e in ps}): s(x)
    return slot, pair

def held_verses(run):
    held = set(); f = run.parent / "in" / "words.tsv"
    if f.exists():
        for l in open(f, encoding="utf-8"):
            x = l.split("\t")
            if x[2] == "held": b, cv = x[1].split(" "); c, v = cv.split(":"); held.add((BOOKS.index(b) + 1, int(c), int(v)))
    return held

def groups(con, e, out, held):
    """The language's phrases and clauses, second layer of its tree. groups.tsv: 1 id (the language's own, running), 3 the group it stands in
    (0 = none found), 8 its class (the registry's group classes), 78 79 80, 23 24 first and last word of its span (words of the translation), 544 words in the span,
    545 of them surely tied under the source's group (544 and 545 are fields of ours), 64 sureness (2), 518 the entry. group_ties.tsv (a layer of its own): group -> source group.
    apart.tsv: the source's groups whose words do NOT stand together in the language (where it orders otherwise)."""
    import math
    kinds = set(e["asks"][1:]); MINW = e["min-words"][0]
    ED = engine.SET["answers"]["source_edition"]
    parent = dict(con.execute(f"select f1, f3 from s_group where ed = '{ED}'").fetchall()); kind = dict(con.execute(f"select f1, f8 from s_group where ed = '{ED}'").fetchall())
    wpar = dict(con.execute(f"select f1, f3 from s_word where ed = '{ED}'").fetchall())
    pos = {w: (b, c, v, n) for w, b, c, v, n in con.execute("select word_id, book, chapter, verse, n from word").fetchall()}
    tie = C.defaultdict(set)
    for w, s_ in con.execute(f"select distinct word_id, source_id from {ties(con)} where sure >= {e['tie-sure'][0]}").fetchall(): tie[w].add(s_)
    under = C.defaultdict(set); owner = C.defaultdict(set)
    for w, ss in tie.items():
        for s_ in ss:
            g = wpar.get(s_)
            while g:
                if kind.get(g) in kinds: under[g].add(w); owner[w].add(g)
                g = parent.get(g)
    byverse = C.defaultdict(list)
    for w, p_ in pos.items(): byverse[p_[:3]].append((p_[3], w))
    for v in byverse.values(): v.sort()
    order = {w: i for v in byverse.values() for i, (_, w) in enumerate(v)}
    found = {}; apart = []; st = {k: C.Counter() for k in kinds}
    for g in sorted(under):
        ws = under[g]; k = kind[g]
        if len(ws) < MINW: st[k]["too few tied words"] += 1; continue
        vs = {pos[w][:3] for w in ws}
        if len(vs) > 1: st[k]["over more than one verse"] += 1; continue
        vk = next(iter(vs)); v = byverse[vk]; a_, b_ = min(order[w] for w in ws), max(order[w] for w in ws)
        foreign = sum(1 for _, w in v[a_:b_ + 1] if w not in ws and tie.get(w) and g not in owner[w])
        T = sum(1 for _, w in v if tie.get(w)); h = "held" if vk in held else "learned"
        st[k]["asked"] += 1; st[k]["by chance"] += (T - len(ws) + 1) / math.comb(T, len(ws)); st[k]["asked, " + h] += 1
        if foreign: apart.append((g, k, vk, len(ws), foreign)); continue
        st[k]["together"] += 1; st[k]["together, " + h] += 1; found[g] = (k, vk, v[a_][1], v[b_][1], b_ - a_ + 1, len(ws))
    same = {}                                # (class, first word, last word) -> the source groups that give it
    for g in sorted(found, key=lambda g: (-found[g][5], g)): same.setdefault((found[g][0], found[g][2], found[g][3]), []).append(g)
    lead = {g: gs[0] for gs in same.values() for g in gs}
    ids = {g: i + 1 for i, g in enumerate(sorted(set(lead.values()), key=lambda g: (found[g][1], order[found[g][2]], -found[g][4], found[g][0] != 200, g)))}
    def up(g):
        x = parent.get(g)
        while x and (x not in found or lead[x] == lead[g]): x = parent.get(x)
        x = lead.get(x)
        if x and found[x][1] == found[g][1] and order[found[x][2]] <= order[found[g][2]] and order[found[x][3]] >= order[found[g][3]]: return ids[x]
        return 0
    with open(out / "groups.tsv", "w", encoding="utf-8") as f, open(out / "group_ties.tsv", "w", encoding="utf-8") as t:
        f.write("1\t3\t8\t78\t79\t80\t23\t24\t544\t545\t64\t518\n"); t.write("group\tsource group\n")
        for g, i in sorted(ids.items(), key=lambda x: x[1]):
            k, vk, w1, w2, n, nt = found[g]; f.write("\t".join(map(str, [i, up(g), k, *vk, w1, w2, n, nt, 2, "groups"])) + "\n")
            for g2 in same[k, w1, w2]: t.write(f"{i}\t{g2}\n")
    with open(out / "apart.tsv", "w", encoding="utf-8") as f:
        f.write("source group\tclass\tbook\tchapter\tverse\ttied words\twords between tied outside\n" + "".join("\t".join(map(str, [g, k, *vk, n, fo])) + "\n" for g, k, vk, n, fo in apart))
    covered = set()
    for g, (k, vk, w1, w2, n, nt) in found.items():
        if k == 200: covered.update(w for _, w in byverse[vk][order[w1]:order[w2] + 1])
    return {"asks": "the source's groups " + " ".join(map(str, sorted(kinds))), "judge": "together-against-chance", "groups written": len(ids), "with a group above them": sum(1 for g in ids if up(g)), "fields of ours": {"544": "words in the group's span", "545": "words of the span surely tied under the source's group"},
            "words inside a clause of the language": [len(covered), len(pos)],
            "per class": {str(k): {"asked": c["asked"], "together": c["together"], "by chance": round(c["by chance"]), "together, held part": [c["together, held"], c["asked, held"]],
                                   "too few tied words": c["too few tied words"], "over more than one verse": c["over more than one verse"]} for k, c in sorted(st.items())}}

def word_class(con, e, out, held, near=None):
    """words.tsv, the word rows of the language's own tree: 1 word id, 78 79 80, 81 place in the verse, 546 broad class (ours: 1 a word of names,
    2 a word of verbs, 0 = not found: a gap), 64 sureness (2 by its own pieces, 1 by its stem or by the free word beside it), 518 the entry.
    near: word -> the free word forms standing directly beside it, as (side, form); they are asked as the pieces are, and used where the word's
    own pieces and stem say nothing."""
    NOM, VERB = set(e["names"]), set(e["verbs"]); MIN, SHARE = e["min"][0], e["share"][0] / 100; SMIN, SSHARE = e["stem-min"][0], e["stem-share"][0] / 100
    W = {}
    for w, b, c, v, n in con.execute("select word_id, book, chapter, verse, n from word").fetchall(): W[w] = {"at": (b, c, v, n), "held": (b, c, v) in held, "p": [], "stem": None}
    for w, l, k in con.execute("select word_id, letters, kind from part order by word_id, k").fetchall():
        if k == "stem": W[w]["stem"] = l
        else: W[w]["p"].append((k, l))
    src = C.defaultdict(set)
    for w, f8 in con.execute(f"select distinct t.word_id, s.f8 from {ties(con)} t join s_word s on s.f1 = t.source_id where t.sure = 3").fetchall(): src[w].add(1 if f8 in NOM else 2 if f8 in VERB else 0)
    one = {w: next(iter(s_)) for w, s_ in src.items() if len(s_) == 1}; cnt = C.defaultdict(C.Counter)
    for w, d in W.items():
        if not d["held"] and w in one:
            for p in d["p"]: cnt[p][one[w]] += 1
            for p in (near or {}).get(w, ()): cnt[p][one[w]] += 1
    lab = {p: k for p, c in cnt.items() for k in (1, 2) if sum(c.values()) >= MIN and c[k] >= SHARE * sum(c.values())}
    def by(d):
        s_ = {lab[p] for p in d["p"] if p in lab}; return next(iter(s_)) if len(s_) == 1 else (-1 if s_ else 0)
    cls = {w: by(d) for w, d in W.items()}; st = C.defaultdict(C.Counter)
    for w, d in W.items():
        if cls[w] > 0 and not d["held"]: st[d["stem"]][cls[w]] += 1
    stem = {s_: max(c, key=c.get) for s_, c in st.items() if sum(c.values()) >= SMIN and max(c.values()) >= SSHARE * sum(c.values())}
    # the stem route checks itself on the learned part: the words it would class, against the class of their surely tied source word. Below
    # the bar (stem-check) the route is switched off for this language: where little is cut, the few stems mislead.
    sc = [0, 0]
    for w, d in W.items():
        if cls[w] == 0 and not d["held"] and one.get(w, 0) > 0 and d["stem"] in stem: sc[1] += 1; sc[0] += stem[d["stem"]] == one[w]
    stem_on = "stem-check" not in e or not sc[1] or 100 * sc[0] >= e["stem-check"][0] * sc[1]
    if not stem_on: stem = {}
    ok = C.Counter(); n = C.Counter(); hc = C.Counter(); wrote = C.Counter()
    with open(out / "words.tsv", "w", encoding="utf-8") as f:
        f.write("1\t78\t79\t80\t81\t546\t64\t518\n")
        for w in sorted(W):
            d = W[w]; k, sure = (cls[w], 2) if cls[w] > 0 else (stem.get(d["stem"], 0), 1) if cls[w] == 0 else (0, 0)
            if not k: sure = 0
            how = "word-class"
            if not k and near:
                s_ = {lab[p] for p in near.get(w, ()) if p in lab}
                if len(s_) == 1: k, sure, how = next(iter(s_)), 3, "word-class,free-words"
            wrote[sure] += 1; f.write("\t".join(map(str, [w, *d["at"], k, min(sure, 2) if sure != 3 else 1, how if k else ""])) + "\n")
            if d["held"] and one.get(w, 0) > 0:
                hc[one[w]] += 1
                if k: n[sure] += 1; ok[sure] += k == one[w]
    return {"asks": "the class of the source word of the words that carry a piece", "judge": "held-source-class", "pieces with a class": len(lab), "words": len(W), "class by their pieces": wrote[2], "class by their stem": wrote[1], "the stem route on the learned part": sc, "the stem route is used": stem_on, "class by the free word beside them": wrote[3], "held, by the free word beside them": [ok[3], n[3]],
            "no class (gap)": wrote[0], "pieces of one word say both": sum(1 for c in cls.values() if c == -1), "held, agree with the source word's class, by pieces": [ok[2], n[2]], "held, by stem": [ok[1], n[1]],
            "held, the larger class alone": [max(hc.values(), default=0), sum(hc.values())], "fields of ours": {"546": "broad class of the word (1 of names, 2 of verbs)"}}

def admitted(S, W, slot, held):
    ok = n = 0
    for w, ps in S.items():
        if len(ps) > 1 and W[w]["held"] == held: n += 1; ok += all(slot[ps[i]] < slot[ps[i + 1]] for i in range(len(ps) - 1))
    return ok, n

def template(lines):
    """A Context Fabric query from an entry's lines: nested one under the other below the source text; or, when the first line is 'raw',
    the other lines as they stand (for a relation between two nodes). The answer is the LAST node of each result."""
    if lines and lines[0] == "raw": return "".join(l + "\n" for l in lines[1:])
    return f"text name={engine.SET['answers']['source_text']}\n" + "".join("  " * (i + 1) + l + "\n" for i, l in enumerate(lines))

def key(lines): return hashlib.sha256(template(lines).encode()).hexdigest()[:16]

def main(run, out, cat=None, cache=None):
    run, out = Path(run), Path(out); out.mkdir(parents=True, exist_ok=False)
    cat = Path(cat) if cat else engine.DATA / "questions.lisp"; text = cat.read_text(encoding="utf-8")
    E = {e[1]: ({x[0]: x[1:] for x in e[2:]}, note) for e, note in sexp.parse(text) if e[0] == "entry"}
    E = {n: x for n, x in E.items() if "looks" in x[0] or x[0]["asks"][0] not in ("source", "layer", "context-fabric", "near-word", "next-verb")}      # entries without `looks` are asked piece to piece only (asker.py)
    con, W = load(run); rep = {"catalog": hashlib.sha256(text.encode()).hexdigest()[:16], "held words with pieces": sum(d["held"] for d in W.values()), "entries": {}}
    split = {"after": set(), "before": set()}; SL = {}; SQ = {}
    for side in ("after", "before"):
        e, note = E["order-" + side]; MIN, RATIO = e["min"][0], e["ratio"][0]
        S = seqs(W, side, set()); slot, pair = slots(S, W, MIN, RATIO); base = admitted(S, W, slot, True)
        sp, _ = E["split-outermost"]; both = C.Counter()
        for (x, y), c in pair.items():
            if x != y and pair[y, x] and c <= pair[y, x]: both[x] += c; both[y] += c
        best = set(); cur = admitted(S, W, slot, False)[0]
        for p, c in sorted(both.items(), key=lambda t: (-t[1], t[0]))[:sp["candidates"][0]]:
            if c < sp["min"][0]: continue
            S2 = seqs(W, side, best | {p}); sl2, _ = slots(S2, W, MIN, RATIO); t = admitted(S2, W, sl2, False)[0]
            if t > cur + sp["gain"][0]: best.add(p); cur = t
        S = seqs(W, side, best); slot, pair = slots(S, W, MIN, RATIO); a, b = admitted(S, W, slot, False), admitted(S, W, slot, True)
        split[side] = best; SL[side] = slot; SQ[side] = S
        rep["entries"]["order-" + side] = {"words with pieces": len(S), "with two or more": sum(len(p) > 1 for p in S.values()), "pieces": len(slot), "slots": max(slot.values(), default=0),
            "split": sorted(best), "judge": "held-admitted", "admitted without the split, held part": [base[0], base[1]], "admitted, learned part": [a[0], a[1]], "admitted, held part": [b[0], b[1]]}
    # what the source says of the words of each piece in its place
    SRC = ("source", "layer")                # (asks source FIELD): a field of the source words; (asks layer FIELD): a field of the source layers (table s_layer)
    F = sorted({(e["asks"][0], e["asks"][1]) for e, _ in E.values() if e["asks"][0] in SRC}); SF = [f for k, f in F if k == "source"]; LF = [f for k, f in F if k == "layer"]; lay = {}
    if LF:
        for i_, f_, v_ in con.execute(f"select id, field, value from s_layer where field in ({', '.join(repr(str(f)) for f in LF)})").fetchall():
            try: lay[i_, int(f_)] = int(v_)
            except ValueError: pass
    def fields(r): return tuple(r[2 + SF.index(f)] if k == "source" else lay.get((r[1], f), 0) for k, f in F)
    src = C.defaultdict(list)
    # the Context Fabric entries: the query's answer (a set of source words) is read from the cache that cfcache.py fills once for all languages
    cdir = cache or engine.SET["paths"].get("question_cache"); cdir = Path(cdir) if cdir else None; CFE = {}; sid = C.defaultdict(list)
    for name, (e, note) in E.items():
        if e["asks"][0] == "context-fabric":
            f = cdir / (key(e["asks"][1:]) + ".tsv") if cdir else None
            if f and f.exists(): CFE[name] = {int(l) for l in open(f, encoding="utf-8") if not l.startswith("#")}
            else: rep["entries"][name] = {"asks": "Context Fabric: " + " | ".join(e["asks"][1:]), "not asked": "the query is not in the cache (the command 'questions' fills it)", "note": note}
    cfb = C.Counter(); cfp = C.defaultdict(C.Counter)
    for r in con.execute(f"select distinct t.word_id, s.f1, {', '.join(['s.f1'] + ['s.f' + str(f) for f in SF])} from {ties(con)} t join s_word s on s.f1 = t.source_id where t.sure >= 2 order by 1, 2").fetchall(): src[r[0]].append(fields(r[:2] + r[3:])); sid[r[0]].append(r[1])
    # free words: a word form that mostly has no sure tie of its own, standing directly before or after a tied word, is asked the same questions
    # as if it were a piece of that neighbour (sides word-before, word-after): the grammar of a language that puts it in words of their own
    SIDES = ("after", "before"); hv = held_verses(run); FREE = []; NEAR = C.defaultdict(list)
    if "free-words" in E:
        fe = E["free-words"][0]; V = C.defaultdict(list); occ = C.Counter(); free = C.Counter()
        for w, b, c, v, l in con.execute("select word_id, book, chapter, verse, letters from word order by book, chapter, verse, n").fetchall(): V[b, c, v].append((w, l.lower()))
        for vk, ws in V.items():
            for w, l in ws: occ[l] += 1; free[l] += w not in src
        fw = {l for l in occ if occ[l] >= fe["min"][0] and 100 * free[l] >= fe["share"][0] * occ[l]}; SQ["word-before"], SQ["word-after"] = {}, {}
        for vk, ws in V.items():
            for i, (w, l) in enumerate(ws):
                if i and ws[i - 1][1] in fw: NEAR[w].append(("word-before", ws[i - 1][1]))
                if i + 1 < len(ws) and ws[i + 1][1] in fw: NEAR[w].append(("word-after", ws[i + 1][1]))
                if w not in src: continue
                W.setdefault(w, {"held": vk in hv, "after": [], "before": []})
                if i and ws[i - 1][0] not in src and ws[i - 1][1] in fw: SQ["word-before"][w] = [ws[i - 1][1]]; FREE.append((ws[i - 1][0], vk, w, "word-before", ws[i - 1][1]))
                if i + 1 < len(ws) and ws[i + 1][0] not in src and ws[i + 1][1] in fw: SQ["word-after"][w] = [ws[i + 1][1]]; FREE.append((ws[i + 1][0], vk, w, "word-after", ws[i + 1][1]))
        SIDES += ("word-before", "word-after")
        for sd in ("word-before", "word-after"): SL[sd] = {p_: 0 for ps in SQ[sd].values() for p_ in ps}
        rep["entries"]["free-words"] = {"asks": "the database: word forms that mostly have no sure tie", "forms": len(fw), "standing before a tied word": len(SQ["word-before"]), "after": len(SQ["word-after"]), "note": E["free-words"][1]}
    base = [C.Counter() for _ in F]; nb = 0; per = {}; n = C.Counter(); words = C.Counter()
    for side in SIDES:
        for w, ps in SQ[side].items():
            for p in ps: words[side, p] += 1
    hn = C.Counter(); hper = {}; hcfp = C.defaultdict(C.Counter)        # the same counts on the held chapters: the judge of every answer
    for w, ss in src.items():
        if w in W and W[w]["held"]:
            for s_ in ss:
                for side in SIDES:
                    for p in SQ[side].get(w, ()):
                        hn[side, p] += 1; d = hper.setdefault((side, p), [C.Counter() for _ in F])
                        for i, v in enumerate(s_):
                            if v: d[i][v] += 1
            continue
        for s_ in ss:
            nb += 1
            for i, v in enumerate(s_):
                if v: base[i][v] += 1
            for side in SIDES:
                for p in SQ[side].get(w, ()):
                    n[side, p] += 1; d = per.setdefault((side, p), [C.Counter() for _ in F])
                    for i, v in enumerate(s_):
                        if v: d[i][v] += 1
    for w, ids_ in sid.items():
        if w in W and W[w]["held"]:
            for x in ids_:
                for nm, Q in CFE.items():
                    if x in Q:
                        for side in SIDES:
                            for p in SQ[side].get(w, ()): hcfp[side, p][nm] += 1
            continue
        for x in ids_:
            hit = [nm for nm, Q in CFE.items() if x in Q]
            for nm in hit: cfb[nm] += 1
            if hit:
                for side in SIDES:
                    for p in SQ[side].get(w, ()):
                        for nm in hit: cfp[side, p][nm] += 1
    says = C.defaultdict(dict)
    for name, Q in CFE.items():
        e, note = E[name]; found = 0; ag = e.get("against", [None])[0]       # (against OTHER): the share is counted among the words of this answer and the other's only
        bs = 100 * cfb[name] / max(cfb[name] + cfb[ag], 1) if ag else 100 * cfb[name] / max(nb, 1)
        for (side, p), c in sorted(n.items()):
            if ag: c = cfp[side, p][name] + cfp[side, p][ag]
            if c < e["min"][0] or side not in e["looks"]: continue
            sh = 100 * cfp[side, p][name] / c
            if sh >= e["share"][0] and sh * 10 >= e["lift"][0] * bs: says[side, p][name] = (e["writes"][0][2], round(sh), round(bs)); found += 1
        rep["entries"][name] = {"asks": "Context Fabric: " + " | ".join(e["asks"][1:]), "source words in the answer": len(Q), "share of all tied words": round(bs, 1), "pieces that answer": found, "writes": f"field {e['writes'][0][1]} value {e['writes'][0][2]}", "note": note}
    for name, (e, note) in E.items():
        if e["asks"][0] not in SRC: continue
        i = F.index((e["asks"][0], e["asks"][1])); only = set(e.get("only", ())); found = 0
        for (side, p), c in sorted(n.items()):
            if c < e["min"][0] or side not in e["looks"]: continue
            best = max(((per[side, p][i][v], -v) for v in per[side, p][i] if not only or v in only), default=None)
            if not best: continue
            k, v = best[0], -best[1]; sh = 100 * k / c; bs = 100 * base[i][v] / nb
            if v in e.get("unmarked", ()) and sh < engine.SET["answers"]["unmarked_share"]: continue      # the unmarked value: only from a higher share on
            if sh >= e["share"][0] and sh * 10 >= e["lift"][0] * bs: says[side, p][name] = (v, round(sh), round(bs)); found += 1
        rep["entries"][name] = {"asks": f"{'source' if e['asks'][0] == 'source' else 'source layer'} field {e['asks'][1]}", "pieces that answer": found, "note": note}
    # is the piece itself borne out? By the whole text (pieceworth.py): a piece with too few surely tied content words behind it gives no answer,
    # and one whose cutting off costs the text bits gives no sure one.
    WO = worth(con, engine.SET["answers"]["content"], lambda w: w in W and W[w]["held"]); WMIN = engine.SET["answers"]["piece_min_words"]; bad = C.Counter()
    borne = lambda side, p: side not in ("after", "before") or WO.get((side, p.rstrip("#")), (0, 0))[0] >= WMIN
    pays = lambda side, p: side not in ("after", "before") or WO.get((side, p.rstrip("#")), (0, 0))[1] >= 0
    for side, p in says:
        if not borne(side, p):
            for nm in says[side, p]: bad[nm] += 1
            says[side, p] = {}
    for nm, c in bad.items(): rep["entries"][nm]["pieces that answer"] -= c; rep["entries"][nm]["piece not borne out"] = c
    # the judge of every answer: does the piece go with the same value on the held chapters (never learned from)? Judged from HELD_MIN held
    # cases on; it holds when the held share reaches HELD_PART of the entry's bar. An answer that does not hold is taken back.
    # Holding says the answer comes again, not that it is right: what tells a right answer is its SHARE (how much of the piece's tied words
    # have the value), so each answer carries a sureness of its own: 2 from SURE_SHARE on, else 1; an answer naming a field's unmarked value stays at 1.
    HELD_MIN, HELD_PART = engine.SET["answers"]["held_min"], engine.SET["answers"]["held_part"] / 100; SURE_SHARE = engine.SET["answers"]["sure_share"]; hs_ = C.Counter(); hj = C.defaultdict(lambda: [0, 0, 0])
    with open(out / "answers.tsv", "w", encoding="utf-8") as f:
        f.write("side\tpiece\tentry\tvalue\tshare\tgeneral\theld cases\theld share\tholds\tsureness\n")
        for (side, p) in sorted(says):
            for name in sorted(says[side, p]):
                e = E[name][0]; v, sh, bs = says[side, p][name]
                if name in CFE:
                    ag = e.get("against", [None])[0]; k = hcfp[side, p][name]; m = k + hcfp[side, p][ag] if ag else hn[side, p]
                else:
                    i = F.index((e["asks"][0], e["asks"][1])); k = hper.get((side, p), [C.Counter() for _ in F])[i][v]; m = hn[side, p]
                ok = "" if m < HELD_MIN else int(100 * k / m >= HELD_PART * e["share"][0]); hj[name][0] += 1; hj[name][1] += ok != ""; hj[name][2] += ok == 1
                f.write("\t".join(map(str, [side, p.rstrip("#"), name, v, sh, bs, m, round(100 * k / m) if m else "", ok, 2 if sh >= SURE_SHARE and v not in e.get("unmarked", ()) and pays(side, p) else 1])) + "\n"); hs_[name] += ok != 0 and sh >= SURE_SHARE and v not in e.get("unmarked", ()) and pays(side, p)
                if ok == 0: says[side, p][name] = None
    for (side, p) in says: says[side, p] = {k: v for k, v in says[side, p].items() if v}
    for name, (a_, j_, h_) in hj.items(): rep["entries"][name].update({"judge": "held-share", "answers judged on the held part": j_, "held": h_, "taken back": j_ - h_, "pieces that answer": a_ - (j_ - h_), "of them sure (by their share)": hs_[name]})
    names = [k for k, (e, _) in E.items() if e["asks"][0] in SRC] + list(CFE)
    with open(out / "pieces.tsv", "w", encoding="utf-8") as f:
        f.write("side\tpiece\toutermost\tslot\twords\ttied words\t" + "\t".join(names) + "\n")
        for side in SIDES:
            for p, k in sorted(SL[side].items(), key=lambda t: (t[1], -words[side, t[0]], t[0])):
                f.write("\t".join(map(str, [side, p.rstrip("#"), int(p.endswith("#")), k, words[side, p], n[side, p]] + [":".join(map(str, says[side, p][x])) if x in says[side, p] else "" for x in names])) + "\n")
    with open(out / "parts.tsv", "w", encoding="utf-8") as f:
        f.write("part\tside\tpiece\toutermost\tslot\n")
        for w in sorted(W):
            for side in ("after", "before"):
                ids = [pid for _, pid in W[w][side]]; ids = ids[::-1] if side == "before" else ids
                for pid, p in zip(ids, SQ[side].get(w, ())): f.write(f"{pid}\t{side}\t{p.rstrip('#')}\t{int(p.endswith('#'))}\t{SL[side][p]}\n")
    # the language's own tree, first layer: every part of every word as a row, in the numbered format. No letters here: forms.tsv holds them.
    # 1 row id (the part's id), 98 word, 78 79 80 book chapter verse, 100 101 place in the word, 40 part of word (1 stem, 2 before, 3 after),
    # 67 form, 541 slot in the word's template (ours; 0 = none found: a gap), then one column per category the catalog fills (the source's
    # field number, with the value the pieces of that place go with), 64 sureness (2 = the word's pieces stand in the learned order, 1 = not, or
    # a piece without a slot), 518 the catalog entries that wrote the row.
    cats = [(name, e["writes"][0][1]) for name, (e, _) in E.items() if (e["asks"][0] in SRC or name in CFE) and isinstance(e["writes"][0], list) and e["writes"][0][0] == "category"]
    fields = list(dict.fromkeys(c for _, c in cats))
    piece_of = {}                            # part id -> (side, piece in its place)
    for w in W:
        for side in ("after", "before"):
            ids = [pid for _, pid in W[w][side]]; ids = ids[::-1] if side == "before" else ids
            for pid, p in zip(ids, SQ[side].get(w, ())): piece_of[pid] = (side, p)
    okw = {w: all(all(SL[side][ps[i]] < SL[side][ps[i + 1]] for i in range(len(ps) - 1)) for side in ("after", "before") for ps in [SQ[side].get(w, [])]) for w in W}
    forms = {}; nrow = C.Counter()
    with open(out / "tree.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(["1", "98", "78", "79", "80", "100", "101", "40", "67", "541"] + [str(c) for c in fields] + ["64", "518"]) + "\n")
        for pid, w, a_, b_, let, kind, bk, ch, vs in con.execute('select p.part_id, p.word_id, p."from", p."to", p.letters, p.kind, w.book, w.chapter, w.verse from part p join word w using (word_id) order by 1').fetchall():
            fo = forms.setdefault(let, len(forms) + 1); k40 = 1 if kind == "stem" else 2 if kind == "before the stem" else 3
            side, p = piece_of.get(pid, (None, None)); slot = SL[side].get(p, 0) if side else 0
            hit = [(name, c) for name, c in cats if side and name in says[side, p]]
            vals = [next((str(says[side, p][name][0]) for name, c in hit if c == fld), "0") for fld in fields]
            wrote = ([f"order-{side}"] if slot else []) + [name for name, _ in hit]
            sure = 2 if (k40 == 1 or (slot and okw.get(w, True))) else 1; nrow[k40, bool(slot), sure] += 1
            f.write("\t".join(map(str, [pid, w, bk, ch, vs, a_, b_, k40, fo, slot] + vals + [sure, ",".join(wrote)])) + "\n")
    # the free words that answer, as rows: 1 the free word's id, 78 79 80, 76 the word it stands with (the source's field for 'the word a word
    # hangs on'), 67 form, the category fields with the value its neighbours go with, 64 sureness 1, 518 the entries. A free word that stands
    # between two tied words and answers on both sides gets a row for each.
    if FREE:
        nf = C.Counter()
        with open(out / "free.tsv", "w", encoding="utf-8") as f:
            f.write("\t".join(["1", "78", "79", "80", "76", "67"] + [str(c) for c in fields] + ["64", "518"]) + "\n")
            for fid, vk, w, side, l in sorted(FREE):
                hit = [(name, c) for name, c in cats if name in says.get((side, l), {})]
                if not hit: continue
                fo = forms.setdefault(l, len(forms) + 1); nf["rows"] += 1; nf[fid] = 1
                f.write("\t".join(map(str, [fid, *vk, w, fo] + [next((str(says[side, l][name][0]) for name, c in hit if c == fld), "0") for fld in fields] + [1, ",".join(name for name, _ in hit)])) + "\n")
        rep["entries"]["free-words"].update({"rows written": nf["rows"], "free words with a row": len(nf) - 1 if nf else 0})
    with open(out / "forms.tsv", "w", encoding="utf-8") as f:
        f.write("form\tletters\n" + "".join(f"{i}\t{l}\n" for l, i in forms.items()))
    rep["tree"] = {"rows": sum(nrow.values()), "stems": sum(c for (k, _, _), c in nrow.items() if k == 1), "pieces with a slot": sum(c for (k, s_, _), c in nrow.items() if k != 1 and s_),
                   "pieces without a slot (gaps)": sum(c for (k, s_, _), c in nrow.items() if k != 1 and not s_), "pieces in a word whose order is not the learned one": sum(c for (k, s_, su), c in nrow.items() if k != 1 and s_ and su == 1),
                   "fields of ours": {"541": "slot of a piece in the word's template"}}
    if "word-class" in E: rep["entries"]["word-class"] = word_class(con, E["word-class"][0], out, held_verses(run), NEAR)
    if "groups" in E: rep["entries"]["groups"] = groups(con, E["groups"][0], out, held_verses(run))
    json.dump(rep, open(out / "report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); return rep
