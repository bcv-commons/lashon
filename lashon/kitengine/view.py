# SPDX-License-Identifier: MIT
"""The cut as a VIEW of the tree, and the aligner on parts:  python -m lashon.kitengine view TREE OUT [--runs=N]

The word stays whole in the tree. From the live piece rows (their place in the word, fields 100 / 101) each written word is given out as
tokens: what no piece covers stays plain, a piece after it is '+letters', before it 'letters+'. The cutter is guided by the kit alone:
every cut is a row that a named line of the kit made (also the endings the text writes on many stems, and an ending cut again before
another ending: both are lines of a kit); a word the kit says nothing about stays whole. The source side is the
published cut of the source words into parts (stem -> its dictionary word, ending -> its features, the rest as their kind). The aligner
then ties part to part; a tie counts by the number of runs in which it stands both ways.

Out: t, s (one verse a line), t.ids, s.ids, K.forward / K.reverse, and parts.tsv: word, from, to, part of word, source word, kind of the
source part, runs. The learner reads parts.tsv (learn ... --parts=FILE) as the relation (part ?a ?P ?g KIND). Nothing here knows a language."""
import csv, subprocess, collections as C
from pathlib import Path
from . import engine

def cut(let, ps):
    """The spans taken, surest and heaviest first; one whose start falls inside a taken span is left out unless it says something else."""
    took = []
    for s64, w, a, b, k, says in sorted(ps, key=lambda p: (-p[0], -p[1], p[3] - p[2])):
        if not (1 <= a <= b <= len(let)) or (a == 1 and b == len(let)): continue
        if any(a == a2 and b == b2 for a2, b2, _, _ in took): continue
        if any(a2 < a <= b2 and (says == s2 or not says) for a2, b2, _, s2 in took): continue
        if any(a <= a2 and b2 < b and b != b2 and a != a2 for a2, b2, _, _ in took): continue      # it would swallow a taken span on both sides
        took.append((a, b, k, says))
    edges = sorted({0, len(let)} | {a - 1 for a, b, k, s in took} | {b for a, b, k, s in took}); out = []
    for lo, hi in zip(edges, edges[1:]):
        cov = [k for a, b, k, s in took if a - 1 <= lo and hi <= b]
        out.append((lo + 1, hi, ("3" if "3" in cov else "2" if "2" in cov else cov[0]) if cov else "0"))
    return out

def tokens(tree, why=None):
    """Per verse: [(word id, letters, [(from, to, part of word)])]. THE CUTTER: it reads the live piece rows of the tree, each made by a
    named line of the kit, and the kit's rows 'these letters belong to the stem'; it cuts where they say and nowhere else, and guesses
    nothing. why: a dictionary that is filled with (word id, from) -> the name of the kit line that made that cut."""
    V = engine.SET["view"]; T = Path(tree)
    F = dict(l.rstrip("\n").split("\t")[:2] for l in open(T / "forms.tsv", encoding="utf-8"))
    r = csv.reader(open(T / "words.tsv", encoding="utf-8"), delimiter="\t"); h = next(r); ix = {x: i for i, x in enumerate(h)}
    says_f = [str(f) for f in V["says_fields"] if str(f) in ix]; words = {}; pieces = C.defaultdict(list); stem_at = C.defaultdict(set); line = {}
    for x in r:
        u = x[ix["98"]]
        if x[ix["1"]] == u: words[u] = (F.get(x[ix["67"]], ""), (int(x[ix["78"]]), int(x[ix["79"]]), int(x[ix["80"]])), int(x[ix["81"]]))
        elif x[ix["40"]] == "1" and x[ix["8"]] == "92" and x[ix["64"]] not in ("", "0") and x[ix["100"]] not in ("", "0"): stem_at[u].add(int(x[ix["100"]]))      # the kit says: these letters belong to the stem
        elif (x[ix["40"]] in ("2", "3", "4") or x[ix["8"]] == "92") and x[ix["64"]] not in ("", "0") and x[ix["100"]] not in ("", "0"):
            says = tuple((f, x[ix[f]]) for f in says_f if x[ix[f]] not in ("", "0")); wt = int(x[ix["502"]] or 0) if "502" in ix else 0
            pieces[u].append((int(x[ix["64"]]), wt, int(x[ix["100"]]), int(x[ix["101"]]), x[ix["40"]], says))
            if why is not None and "518" in ix:
                k = (u, int(x[ix["100"]]))
                if k not in line or (int(x[ix["64"]]), wt) > line[k][0]: line[k] = ((int(x[ix["64"]]), wt), x[ix["518"]])
    byv = C.defaultdict(list)
    for u, (let, v, n) in words.items():
        if not let: continue
        ps = [p for p in pieces.get(u, ()) if p[5] or p[2] not in stem_at.get(u, ())]      # a cut that says nothing gives way where the kit says the letters belong to the stem
        segs = cut(let, ps)
        if why is not None:
            for a_, b_, k_ in segs:
                if k_ != "0": why[u, a_] = line.get((u, a_), (None, ""))[1]
        byv[v].append((n, u, let, segs))
    return {v: [x[1:] for x in sorted(ws)] for v, ws in byv.items()}

def source_parts():
    """Per verse the parts of the source words: (source word id as the tree has it, token, kind)."""
    V = engine.SET["view"]; GP = Path(engine.SET["paths"]["source_parts"]); gw = {}; out = C.defaultdict(list)
    for i, l in enumerate(open(GP / "words.tsv", encoding="utf-8")):
        if i: z = l.rstrip("\n").split("\t"); gw[z[0]] = z[4]
    for i, l in enumerate(open(GP / "parts.tsv", encoding="utf-8")):
        if not i: continue
        z = l.rstrip("\n").split("\t"); wid, kind, feat = z[1], z[6], z[7] if len(z) > 7 else ""
        tok = "L:" + gw.get(wid, "?") if kind in ("stem", "particle") else "E:" + feat if kind == "ending" else "F:" + feat if kind == "fused" else "PV:" + z[5] if kind == "preverb" else kind.upper()
        out[(int(wid[:2]), int(wid[2:5]), int(wid[5:8]))].append((V["source_id_prefix"] + wid, tok.replace(" ", "_"), "word" if kind == "particle" else kind))
    return out

def source_fields():
    """Per verse the source words as their dictionary word, each followed by one token per MARKED value (settings view.field_tokens):
    a finite verb's person and number unless third singular, a plural. A written ending fuses and has several shapes; a field has one name."""
    V = engine.SET["view"]; S = engine.Source(engine.SET["paths"]["source_tree"]); out = C.defaultdict(list)
    for key, gs in S.byverse.items():
        for g in gs:
            w = S.w[g]; lst = out[tuple(int(x) for x in key)]; lst.append((g, "L:" + w.get("6", "?"), "word"))
            for ft in V["field_tokens"]:
                if "class" in ft and w.get("8") not in ft["class"]: continue
                if "class_not" in ft and w.get("8") in ft["class_not"]: continue
                vals = [w.get(f, "") for f in ft["fields"]]
                if "" in vals or vals in ft.get("skip", []): continue
                lst.append((g, ft["name"] + ":" + ".".join(vals), ft["name"]))
    return out

def main(tree, out, runs=None, source=None):
    V = engine.SET["view"]; O = Path(out); O.mkdir(parents=True); runs = runs or V["runs"]; source = source or V["source"]
    byv = tokens(tree); gparts = source_fields() if source == "fields" else source_parts(); shape = C.Counter(); TI = []; SI = []
    for v, more in engine.merged({k: len(x) for k, x in byv.items()}, {k: len({g for g, _, _ in x}) for k, x in gparts.items()}).items():      # merged verses
        for m in more: x = gparts.pop(m); gparts[v] = x + gparts[v] if m < v else gparts[v] + x
    with open(O / "t", "w", encoding="utf-8") as ft, open(O / "s", "w", encoding="utf-8") as fs:
        for v in sorted(byv):
            if v not in gparts: continue
            tt = []; ti = []
            for u, let, segs in byv[v]:
                shape[len(segs)] += 1
                for a, b, k in segs:
                    x = let[a - 1:b]; tt.append(x if k == "0" else x + "+" if k == "2" else "+" + x); ti.append((u, a, b, k))
            ft.write(" ".join(tt) + "\n"); fs.write(" ".join(t for _, t, _ in gparts[v]) + "\n"); TI.append(ti); SI.append([(g, k) for g, _, k in gparts[v]])
    with open(O / "t.ids", "w", encoding="utf-8") as f: f.write("".join(" ".join(":".join(map(str, x)) for x in l) + "\n" for l in TI))
    with open(O / "s.ids", "w", encoding="utf-8") as f: f.write("".join(" ".join(":".join(x) for x in l) + "\n" for l in SI))
    from .onboard import aligner_alone
    with aligner_alone():
        jobs = [subprocess.Popen([engine.SET["paths"]["aligner"], "--overwrite", "-m", "3", "-s", str(O / "s"), "-t", str(O / "t"), "-f", str(O / f"{k}.forward"), "-r", str(O / f"{k}.reverse")],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for k in range(runs)]      # the runs side by side
        ok = all([j.wait() == 0 for j in jobs])
    assert ok, "the aligner failed"
    both = C.Counter(); one = C.Counter()    # one: the runs in which the source token chooses this piece (the reverse direction alone)
    for k in range(runs):
        for li, (a, b) in enumerate(zip(open(O / f"{k}.forward"), open(O / f"{k}.reverse"))):
            fw = set(a.split()); rv = set(b.split())
            for p in fw & rv: both[li, p] += 1
            for p in rv: one[li, p] += 1
    with open(O / "parts.tsv", "w", encoding="utf-8") as g:
        g.write("word\tfrom\tto\tpart\tsource\tkind\truns\tone\n")
        for (li, p), n1 in sorted(one.items()):
            n = both.get((li, p), 0)
            if not n and n1 < runs: continue                     # one direction counts only when every run says it
            i, j = map(int, p.split("-")); u, a, b, k = TI[li][j]; gid, gk = SI[li][i]
            g.write(f"{u}\t{a}\t{b}\t{k}\t{gid}\t{gk}\t{n}\t{n1}\n")
    tot = sum(shape.values())
    return {"verses": len(TI), "words": tot, "tokens per word": {k: round(n / tot, 3) for k, n in sorted(shape.items())},
            "ties both ways in every run": sum(1 for n in both.values() if n == runs), "in some run": len(both), "runs": runs, "source": source}
