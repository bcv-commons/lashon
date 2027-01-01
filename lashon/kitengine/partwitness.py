"""The aligner on parts as a WITNESS of the intake:  python -m lashon.kitengine partwitness INTAKE_IN VIEW OUT_INTAKE_IN [--flat]

The part runs (view.py) propose AND vote. They propose: every word whose stem they tie, both ways in two runs or more, to a source word is written to
partruns.tsv (n, j, source, runs), pairs the word runs never saw are added to pairs.tsv, and the intake gives them the chance measured for them.
They vote on the pairs the word runs proposed: a word whose stem the part runs tie, both
ways in `need` runs, to a source word's dictionary token confirms that pair and speaks against the other pairs of the word and of the source
word; where the part runs tie nothing steadily, the witness is silent. The intake measures in the text how far the witness is to be believed,
as for every witness, and writes what it did to each link. Out: a copy of the intake's input folder with one more witness column."""
import json, shutil, collections as C
from pathlib import Path
from .engine import SET, DATA

def main(folder, view, out, flat=False, kind=False):
    W = SET["view"]["witness"]; folder, view, out = Path(folder), Path(view), Path(out); out.mkdir(parents=True); name = W["name"]
    meta = json.load(open(folder / "witnesses.json")); assert name not in meta["witnesses"], name
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(DATA / "books.tsv"))[1:]}; uid = {}
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            z = l.split("\t"); b, cv = z[1].split(" "); ch, vs = cv.split(":")
            uid[z[0], z[3]] = str((((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000 + int(z[3]) + 1) * 100)
    lvl = {}                                 # (word, source word) -> in how many runs the part view ties the word's stem to it both ways
    tie, tied_src = {}, {}                   # word -> the source word its stem is tied to; source word -> that word
    with open(view / "parts.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            u, a, b, k, g, gk, n, *_ = l.rstrip("\n").split("\t")
            if k == "0" and gk in ("word", "stem") and int(n): lvl[u, g] = max(lvl.get((u, g), 0), int(n))
            if k == "0" and gk in ("word", "stem") and int(n) >= W["need"]: tie[u] = g; tied_src[g] = u
    back0 = {v: k for k, v in uid.items()}    # the stem the view leaves of each cut word: the intake counts support by stem too
    with open(out / "stems.tsv", "w", encoding="utf-8") as o:
        o.write("n\tj\tstem letters\n")
        for l in open(view / "t.ids", encoding="utf-8"):
            for x in l.split():
                u, a, b, k = x.split(":")
                if k == "0" and a == "1" and u in back0: o.write(f"{back0[u][0]}\t{back0[u][1]}\t{b}\n")
    back = {v: k for k, v in uid.items()}; own = {k: r for k, r in lvl.items() if r >= 2 and k[0] in back}; src = {}; seen = set()
    for l in list(open(folder / "source.tsv", encoding="utf-8"))[1:] if (folder / "source.tsv").exists() else (): z = l.rstrip("\n").split("\t"); src[z[0], z[2]] = z[1], z[3], z[4]
    n = C.Counter(); lot = C.Counter()
    if kind:                                 # the part runs as part of a pair's KIND (the column of the short forms): how steadily the cut forms are tied
        seen = set(); src = {}; back = {v: k for k, v in uid.items()}; added = 0
        with open(folder / "pairs.tsv", encoding="utf-8") as f, open(out / "pairs.tsv", "w", encoding="utf-8") as o:
            o.write(next(f))
            for l in f:
                z = l.rstrip("\n").split("\t"); u = uid[z[0], z[1]]; seen.add((u, z[3])); src[z[0], z[3]] = (z[2], z[4], z[5]); z[7] = str(lvl.get((u, z[3]), 0)); n[z[7]] += 1
                o.write("\t".join(z) + "\n")
            for (u, g), v in sorted(lvl.items()):          # a pair only the part runs propose: the word runs never tied it
                if (u, g) in seen or u not in back: continue
                vn, j = back[u]
                if (vn, g) not in src: continue
                i, cl, w6 = src[vn, g]; o.write("\t".join([vn, j, i, g, cl, w6, "0" * 6, str(v)] + [""] * len(meta["witnesses"])) + "\n"); added += 1
        for x in folder.iterdir():
            if x.name != "pairs.tsv" and x.is_file(): shutil.copy(x, out / x.name)
        return {"pairs by part runs": {k: n[k] for k in sorted(n)}, "pairs only the part runs propose": added}
    with open(folder / "pairs.tsv", encoding="utf-8") as f, open(out / "pairs.tsv", "w", encoding="utf-8") as o:
        o.write(next(f).rstrip("\n") + "\t" + name + "\n")
        for l in f:
            z = l.rstrip("\n").split("\t"); u = uid[z[0], z[1]]; g = z[3]; seen.add((u, g)); width = len(z[6])
            v = "1" if tie.get(u) == g else "-1" if (u in tie or g in tied_src) else ""
            n[v] += 1; lot[v or "0"] += 1 if z[6].strip("0") == "" or z[6].count("1") == 1 else 0
            o.write(l.rstrip("\n") + "\t" * (8 + len(meta["witnesses"]) - len(z)) + "\t" + v + "\n")
        for (u, g), r in sorted(own.items()):      # proposed by the parts alone: no run of whole words, no answer of the other witnesses
            vn, j = back[u]
            if (u, g) not in seen and (vn, g) in src: i, cl, w6 = src[vn, g]; o.write("\t".join([vn, j, i, g, cl, w6, "0" * width, ""] + [""] * len(meta["witnesses"]) + ["1" if tie.get(u) == g else ""]) + "\n"); n["new"] += 1
    with open(out / "partruns.tsv", "w", encoding="utf-8") as o:
        o.write("n\tj\tsource\truns\n"); o.write("".join("\t".join((*back[u], g, str(r))) + "\n" for (u, g), r in sorted(own.items())))
    for x in folder.iterdir():
        if x.name not in ("pairs.tsv", "witnesses.json") and x.is_file(): shutil.copy(x, out / x.name)
    meta["witnesses"].append(name); meta.setdefault("by lot", {})[name] = {k: lot[k] for k in ("1", "-1", "0")}
    if flat: meta.setdefault("flat", []).append(name)
    meta.setdefault("dependent", []).append(name)
    meta["part view"] = str(view.name); json.dump(meta, open(out / "witnesses.json", "w"), indent=1, ensure_ascii=False)
    return {"words the part runs tie": len(tie), "pairs confirmed": n["1"], "against": n["-1"], "silent": n[""], "pairs only the part runs propose": n["new"]}
