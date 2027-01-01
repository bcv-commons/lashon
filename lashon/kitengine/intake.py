"""The intake: the input tree of a text from the aligner's pairs and the witnesses' votes, with what each witness did to every link.

The aligner (three runs, both directions) is the given start: a WITNESS, the first one. Nothing of it is re-expressed here. From plain files
(words.tsv, pairs.tsv, witnesses.json: see docs/architecture/kit-engine.md) the intake
  1. names each pair's KIND from the aligner alone (in how many runs it is tied both ways; how often the same form is steadily tied to the same
     dictionary word elsewhere; whether that word is the form's usual one; whether the pair is the best of both its words; whether the form
     steadily renders another word; how steadily the short forms are tied);
  2. measures, inside this text, how each witness answers a right pair (the anchor kinds) and a wrong pair the aligner itself proposed;
  3. gives each kind its share of right pairs by unmixing the first witness's confirmations;
  4. moves a pair's chance from its kind's share by each witness's vote (the witnesses taken as independent given right / wrong);
  5. writes every proposed pair as a link row with its sureness, and beside the tree `sureness.tsv`: per link the kind, the kind's share, each
     witness's vote and the chance WITHOUT that witness, so that what came from what can be read off, and a witness taken out in one step.
Every number is in settings.json under "intake". python -m lashon.kitengine intake IN_FOLDER OUT_TREE [--without=WITNESS,...]"""
import sys, json, collections as C
from pathlib import Path
from .engine import SET, DATA
PARTS = {3: .89, 2: .69}      # the share of right ones among the ties of the aligner on PARTS (partruns.tsv) by the runs that hold them both ways, for words without a sure tie: judged 2027-01-01 on Turkish, Swahili, Amele (80 of 90; 64 of 90)
ALONE = .65                   # the same for a pair the runs on whole words never proposed, at most (49 of 75)

def main(folder, out, without=(), anchor=None):
    I = SET["intake"]; folder, out = Path(folder), Path(out); assert not out.exists(), out
    meta = json.load(open(folder / "witnesses.json")); names = [w for w in meta["witnesses"] if w not in without]; col = {w: 8 + k for k, w in enumerate(meta["witnesses"])}
    assert names, "the intake needs one witness beside the aligner: a kind's share of right pairs is unmixed from a witness's confirmations"
    dependent = set(meta.get("dependent", ()))
    flat = set(meta.get("flat", ())); books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(DATA / "books.tsv"))[1:]}
    runs = 0
    V = {}                                   # verse n -> {id, part, words [(word, letters)], pairs {(i, j): row}}
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            n, vid, part, j, w, L, *more = l.rstrip("\n").split("\t")      # a seventh column, if there: 1 = written joined to the word before (field 110)
            V.setdefault(int(n), {"id": vid, "part": part, "words": [], "pairs": {}, "joined": []})["words"].append((w, int(L))); V[int(n)]["joined"].append(1 if more and more[0] == "1" else 0)
    with open(folder / "pairs.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            z = l.rstrip("\n").split("\t"); p = tuple(int(c) for c in z[6])
            nb = sum(p[2 * r] & p[2 * r + 1] for r in range(len(p) // 2)); runs = max(runs, len(p) // 2)
            V[int(z[0])]["pairs"][int(z[2]), int(z[1])] = dict(g=z[3], cls=z[4], lex=z[5], p=p, nboth=nb, passes=sum(p), short=int(z[7]) if z[7] != "" else None,
                                                             votes=[int(z[col[w]]) if z[col[w]] != "" else None for w in names])
    if (folder / "partruns.tsv").exists():   # what the aligner on parts proposes (partwitness.py)
        P = {(int(z[0]), int(z[1]), z[2]): int(z[3]) for z in (l.rstrip("\n").split("\t") for l in list(open(folder / "partruns.tsv", encoding="utf-8"))[1:])}
        for n_, v in V.items():
            for (i, j), x in v["pairs"].items(): x["parts"] = P.get((n_, j, x["g"]), 0)
    # the aligner's runs as a level 0-3: by the count of runs that tie the pair both ways (settings run_levels; with three runs 1 / 2 / 3 of them)
    lv = I["run_levels"].get(str(runs)) or [1, -(-runs // 3), runs // 2 + 1]
    for v in V.values():
        for x in v["pairs"].values(): x["both"] = sum(1 for m in lv if x["nboth"] >= m)
    # the kit's anchor (anchor.py): these links are the kit's, the same on every run; what the aligner proposes for their words is set aside
    anch = {}
    if anchor:
        for l in list(open(anchor, encoding="utf-8"))[1:]: n_, j_, i_, g_, rid = l.rstrip("\n").split("\t"); anch[int(n_), int(j_)] = (int(i_), g_, rid)
    anch_src = {(n_, i_) for (n_, j_), (i_, g_, rid) in anch.items()}
    has_short = any(x["short"] is not None for v in V.values() for x in v["pairs"].values())
    # 1. the kind of each pair
    sup, form = C.Counter(), C.defaultdict(C.Counter)
    stem = {}; ssup = C.Counter()            # stems.tsv, if the folder has it (partwitness.py): the stem a view leaves of a word; forms differ, the stem comes again
    if (folder / "stems.tsv").exists() and I["support_by_stem"]:
        for l in list(open(folder / "stems.tsv", encoding="utf-8"))[1:]: n_, j_, L_ = l.split("\t"); stem[int(n_), int(j_)] = V[int(n_)]["words"][int(j_)][0][:int(L_)]
    for n_, v in V.items():
        if v["part"] != "read": continue
        for (i, j), x in v["pairs"].items():
            if x["both"] == 3:
                sup[v["words"][j][0], x["lex"]] += 1; form[v["words"][j][0]][x["lex"]] += 1
                if (n_, j) in stem: ssup[stem[n_, j], x["lex"]] += 1
    edges = I["support_buckets"]; bucket = lambda s: sum(1 for e in edges if s >= e)
    for n_, v in V.items():
        bi, bj = C.Counter(), C.Counter()
        for (i, j), x in v["pairs"].items(): bi[i] = max(bi[i], x["passes"]); bj[j] = max(bj[j], x["passes"])
        for (i, j), x in v["pairs"].items():
            w = v["words"][j][0]; own = 1 if (x["both"] == 3 and v["part"] == "read") else 0; s = sup[w, x["lex"]] - own; all_ = sum(form[w].values()) - own; other = 0
            if (n_, j) in stem: s = max(s, ssup[stem[n_, j], x["lex"]] - own)
            if s == 0 and all_ >= I["other_min_uses"]:
                top, c = form[w].most_common(1)[0]; other = int(top != x["lex"] and c >= I["other_share"] * all_)
            x["kind"] = (x["both"], bucket(s), int(all_ > 0 and s >= I["usual_share"] * all_), int(x["passes"] == bi[i] == bj[j]), other) + ((x["short"] or 0,) if has_short else ())
    # 2. how each witness answers a right and a wrong pair, measured in this text
    A = I["anchor_kind"]; is_anchor = lambda k: k[0] == A["runs"] and k[1] >= A["support_bucket_min"] and k[2] == A["usual"]
    ac = [C.Counter() for _ in names]; rc = [C.Counter() for _ in names]      # the same per class of the source word
    nk = C.Counter(); vk = [C.Counter() for _ in names]; va = [C.Counter() for _ in names]; rival = [C.Counter() for _ in names]
    for v in V.values():
        won = {i for (i, j), x in v["pairs"].items() if is_anchor(x["kind"])}
        for (i, j), x in v["pairs"].items():
            k = x["kind"]; nk[k] += 1
            for a, y in enumerate(x["votes"]):
                if y is not None:
                    vk[a][k, y] += 1; va[a][k] += 1
                    if is_anchor(k): ac[a][x["cls"], y] += 1
                    if k[0] == 0 and i in won: rc[a][x["cls"], y] += 1
                    if k[0] == 0 and i in won: rival[a][y] += 1      # a wrong pair the aligner itself proposed: a weak pair of a source word whose anchor pair goes to another word
    anchor = [k for k in nk if is_anchor(k)]; pT, pF, measured = [], [], {}; pTc, pFc = [], []; unable = {}
    for a, w in enumerate(names):
        lot = meta.get("by lot", {}).get(w, {}); tot = max(1, sum(lot.values())); pL = {y: lot.get(str(y), 0) / tot for y in (1, -1, 0)}
        tot = sum(rival[a].values()); f = {y: max(1e-3, rival[a][y] / tot) for y in (1, -1, 0)} if tot >= I["rival_min"] else {y: max(1e-3, pL[y]) for y in (1, -1, 0)}
        na = max(1, sum(va[a][k] for k in anchor)); obs = {y: sum(vk[a][k, y] for k in anchor) / na for y in (1, -1, 0)}
        t = {y: max(1e-4, (obs[y] - (1 - I["anchor_share"]) * f[y]) / I["anchor_share"]) for y in (1, -1, 0)}
        # per class of the source word, where the text gives enough: a witness may be unable to answer for a class (a language that writes 'and' or
        # 'the' as part of the next word cannot confirm a pair with them; its 'against' then says nothing)
        tc, fc = {}, {}
        for cl in {c for c, y in ac[a]}:
            n1 = sum(ac[a][cl, y] for y in (1, -1, 0)); n0 = sum(rc[a][cl, y] for y in (1, -1, 0))
            if n1 < I["class_min"]: continue
            fq = {y: max(1e-3, rc[a][cl, y] / n0) for y in (1, -1, 0)} if n0 >= I["class_min"] else f
            tq = {y: max(1e-4, (ac[a][cl, y] / n1 - (1 - I["anchor_share"]) * fq[y]) / I["anchor_share"]) for y in (1, -1, 0)}
            if tq[-1] >= I["class_unable"] * t[-1]: tc[cl] = tq; fc[cl] = fq; unable.setdefault(w, {})[cl] = round(tq[-1], 3)      # only where the witness speaks against RIGHT pairs of the class far more than against right pairs in general: there it cannot answer; elsewhere one measure for all classes
        pTc.append(tc); pFc.append(fc)
        pT.append(t); pF.append(f); measured[w] = {"right pair": {"confirmed": round(t[1], 4), "against": round(t[-1], 4)}, "wrong pair": {"confirmed": round(f[1], 4), "against": round(f[-1], 4)}, "anchor pairs": na, "rival pairs": tot}
    R, CAP = I["response"], I["response_caps"]
    def strength(k):
        if len(k) < 6 or I["strength"] == "whole": return k[0]
        return max(k[0], k[5]) if I["strength"] == "max" else (k[0] + k[5] + 1) // 2
    def answers(a, k, cl=None):              # a witness's answers to a right / a wrong pair of this strength (and of this class of source word)
        T, F_ = (pTc[a][cl], pFc[a][cl]) if I["by_class"] and cl in pTc[a] else (pT[a], pF[a])
        if names[a] in flat: return T, F_
        b = str(strength(k)); t = {1: min(CAP["right_confirm"], T[1] * R["right_confirm"][b]), -1: min(CAP["right_against"], T[-1] * R["right_against"][b])}
        f = {1: min(CAP["wrong_confirm"], F_[1] * R["wrong_confirm"][b], max(F_[1], CAP["wrong_confirm_of_right"] * t[1])), -1: F_[-1] * R["wrong_against"][b]}
        t[0] = max(CAP["silent_floor"], 1 - t[1] - t[-1]); f[0] = max(CAP["silent_floor"], 1 - f[1] - f[-1]); return t, f
    # 3. the share of right pairs of each kind, by unmixing the first witness's confirmations
    a0 = names.index(I["prior_from"]) if I["prior_from"] in names else 0; share = {}; short = lambda q: (q[0], q[3]) + q[5:]
    for k, c in nk.items():
        kk = k if c >= I["rare_kind_below"] else short(k)
        if kk not in share:
            same = [q for q in nk if (q if len(kk) == len(q) else short(q)) == kk]; conf = sum(vk[a0][q, 1] for q in same) / sum(nk[q] for q in same)
            t, f = answers(a0, k); share[kk] = min(.995, max(.005, (conf - f[1]) / (t[1] - f[1])))
        share[k] = share[kk]
    # 4. the chance of each pair; 5. the tree and what came from what
    def chance(k, votes, leave=None, cl=None):
        p, q = share[k], 1 - share[k]
        for a, y in enumerate(votes):
            if y is not None and a != leave:
                t, f = answers(a, k, cl); e = I["dependent_power"] if names[a] in dependent else 1      # a witness made with the aligner itself is no independent voice: its vote moves the chance less
                p *= t[y] ** e; q *= f[y] ** e
        return p / (p + q)
    decide = lambda ch: next((s for lim, s in I["sureness_from_chance"] if ch >= lim), 0)
    AN = SET["anchor"]; SRC_CLASS = {}
    if anch and (folder / "source.tsv").exists():
        for l in list(open(folder / "source.tsv", encoding="utf-8"))[1:]: n_, i_, g_, cl, w6 = l.rstrip("\n").split("\t"); SRC_CLASS[int(n_), int(i_)] = cl
    head = list(SET["tree_fields"]) + [str(x) for x in SET["local_fields"] if str(x) not in SET["tree_fields"]]; ix = {h: i for i, h in enumerate(head)}; forms = {}; WF = I["witness_fields"]; moved = C.Counter(); by_parts = C.Counter(); out.mkdir(parents=True)
    with open(out / "words.tsv", "w", encoding="utf-8") as fw, open(out / "sureness.tsv", "w", encoding="utf-8") as fs:
        fw.write("\t".join(head) + "\n")
        fs.write("row\tword\tsource\tkind\tshare of the kind\t" + "\t".join(f"{w}: vote\t{w}: chance without it" for w in names) + "\tchance\tsureness\n")
        def row(**kw):
            r = ["0"] * len(head)
            for k, x in kw.items(): r[ix[k[1:]]] = str(x)
            fw.write("\t".join(r) + "\n")
        for n in sorted(V):
            v = V[n]; bk, cv = v["id"].split(); ch, vs = map(int, cv.split(":")); b = books[bk]; per = C.defaultdict(list)
            for (i, j), x in v["pairs"].items():
                grade = 3 if x["both"] == 3 else 2 if x["both"] else 1 if x["passes"] else 0; c = chance(x["kind"], x["votes"], cl=x["cls"]); d = decide(c); x["anchor"] = ""
                if (n, j) in anch or (n, i) in anch_src:
                    if anch.get((n, j), (None,))[0] == i: continue      # the anchored pair itself: written below as the kit's
                    d = 0; x["anchor"] = "set aside: its word or its source word is anchored"
                if grade or d or x["anchor"] or x.get("parts"): per[j].append((d, c, i, grade, x))
            for j, z in per.items():         # a word no witness makes sure takes what the parts say of it, its best pair only
                if max(q[0] for q in z) >= 2 or (n, j) in anch: continue
                k = max(range(len(z)), key=lambda k: (z[k][4].get("parts", 0), z[k][1])); r = z[k][4].get("parts", 0); c = PARTS.get(min(r, 3), 0); c = min(c, ALONE) if not z[k][4]["passes"] else c
                if c > z[k][1] and not z[k][4]["anchor"]: z[k] = (max(z[k][0], decide(c)), c, *z[k][2:]); by_parts[decide(c)] += 1
            for j, (w, L) in enumerate(v["words"]):
                base = (((b * 1000 + ch) * 1000 + vs) * 1000 + j + 1) * 100; common = dict(f98=base, f71=I["text_number"], f78=b, f79=ch, f80=vs, f81=j + 1)
                row(f1=base, f67=forms.setdefault(w, len(forms) + 1), f110=v["joined"][j], **common); r0 = 0
                if (n, j) in anch:           # the kit's own link: sure, named by its line (field of the rule), marked in field 500
                    i_, g_, rid = anch[n, j]; px = v["pairs"].get((i_, j)); cl = px["cls"] if px else SRC_CLASS.get((n, i_), "0"); whole = cl not in I["place_not_known_classes"]; r0 = 1; moved[AN["came_in_as"], AN["sureness"]] += 1
                    row(f1=base + 1, f97=1 if whole else 4, f40=1 if whole else 0, f8=cl, f60=g_, f73=2, f64=AN["sureness"], f502=1000, f500=AN["came_in_as"], f65=1, f99=1 if whole else 0, f100=1 if whole else 0, f101=L if whole else 0,
                        **{"f" + str(SET["rule_id_field"]): rid}, **common)
                    fs.write(f"{base + 1}\t{base}\t{g_}\tanchor: {rid}\t\t" + "\t".join("\t" for _ in names) + f"\t1000\t{AN['sureness']}\n")
                for r_, (d, c, i, grade, x) in enumerate(sorted(per.get(j, ()), key=lambda z: (-z[0], -z[1], z[2])), 1 + r0):
                    main = r_ == 1 and d > 0 and x["cls"] not in I["place_not_known_classes"]; moved[grade, d] += 1      # a verb's link says the word renders the verb, not where in the word: a kit line places it
                    kw = dict(f1=base + r_, f97=1 if main else 4, f40=1 if main else 0, f8=x["cls"], f60=x["g"], f73=2 if x["g"] != "0" else 0, f64=d, f502=round(1000 * c), f500=grade, f501=1 if d > grade else 2 if d < grade else 0,
                              f65=1, f99=1 if main else 0, f100=1 if main else 0, f101=L if main else 0, **common)
                    for a, wn in enumerate(names):
                        if wn in WF and str(WF[wn]) in ix: kw["f" + str(WF[wn])] = {1: 1, -1: 2}.get(x["votes"][a], 0)
                    row(**kw)
                    fs.write(f"{base + r_}\t{base}\t{x['g']}\t{x['anchor'] + ': ' if x['anchor'] else ''}{','.join(map(str, x['kind']))}\t{round(1000 * share[x['kind']])}\t" +
                             "\t".join(f"{'' if y is None else y}\t{round(1000 * chance(x['kind'], x['votes'], leave=a, cl=x['cls']))}" for a, y in enumerate(x["votes"])) + f"\t{round(1000 * c)}\t{d}\n")
    with open(out / "forms.tsv", "w", encoding="utf-8") as f:
        f.write("form\tletters\n"); f.write("".join(f"{k}\t{s}\n" for s, k in sorted(forms.items(), key=lambda kv: kv[1])))
    rep = {"what": "input tree by the kit engine's intake", "from": str(folder), "witnesses": names, "cannot answer for the classes (share of right pairs it speaks against)": unable, "left out": list(without), "anchored by the kit": len(anch), "aligner runs": runs, "runs that must tie a pair both ways for level 1 / 2 / 3": lv, "measured in this text": measured,
           "kinds": {",".join(map(str, k)): [nk[k], round(share[k], 3)] for k in sorted(nk) if nk[k] >= 300},
           "links by sureness (as the aligner gave it -> decided)": {f"{g} -> {d}": c for (g, d), c in sorted(moved.items())}, "raised by the aligner on parts, to sureness": dict(by_parts), "not published": True}
    json.dump(rep, open(out / "build.json", "w"), indent=1)
    print(folder.name, {"witnesses": names, "links": sum(moved.values()), "by decided sureness": {d: sum(c for (g, x), c in moved.items() if x == d) for d in (3, 2, 1, 0)}})
