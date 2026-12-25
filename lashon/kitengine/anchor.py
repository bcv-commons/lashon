"""The anchor: the links a kit makes by itself, before the aligner is asked. A kit line "this form renders this dictionary word" that is sure enough
(settings.json, "anchor") ties a word to a source word of its verse when both are the only candidates there: one word of the verse with a form anchored
to that dictionary word, one source word of that dictionary word. Everything else is left to the aligner. The same on every run.
python -m lashon.kitengine anchor KIT_FOLDER IN_FOLDER OUT_FILE [--min-weight=N] [--also=KIT,...]      IN_FOLDER: words.tsv and source.tsv of the intake's plain files
OUT_FILE: verse n, place j of the word, place i of the source word, the source word's id, the kit line."""
import collections as C
from pathlib import Path
from .engine import SET
from . import sexp

def lines(kit, min_weight=None):
    """{(form | starts, letters): {dictionary word number: (rule id, weight, seen)}} of the kit lines that may anchor: the kit's own link lines
    (a form, or words beginning so, go to one dictionary word; their weight is how often that held wherever both stood in a verse) and, by setting,
    its lines "this form renders this dictionary word"."""
    A = SET["anchor"]; lo = A["min_weight"] if min_weight is None else min_weight; kit = Path(kit); got = C.defaultdict(dict)
    forms = dict(l.rstrip("\n").split("\t")[:2] for l in list(open(kit / "forms.tsv", encoding="utf-8"))[1:])
    for x, _ in sexp.parse(open(kit / "rules.lisp", encoding="utf-8").read()):
        if x[0] != "rule": continue
        d = {y[0]: y[1:] for y in x[2:] if isinstance(y, list)}; body, head = d["if"], d["then"][0]
        if head[0] != "row" or body[0][0] not in ("form", "starts") or d.get("weight", [0])[0] < lo or d.get("seen", [0])[0] < A["min_seen"]: continue
        vals = {str(v[0]): v[1] for v in head[2:] if isinstance(v, list)}; key = (body[0][0], forms[str(body[0][2])])
        if "60" in vals:                     # a link line: the dictionary word is in its source condition
            if "links" not in A["from"] or any(a[0] == "dropped" for a in body): continue
            w6 = next((str(f[1]) for a in body if a[0] == "src" for f in a[2:] if f[0] == 6 and not isinstance(f[1], list) and not str(f[1]).startswith("?")), None)
            if w6: got[key][w6] = max(got[key].get(w6, ("", 0, 0)), (x[1], d["weight"][0], d["seen"][0]), key=lambda z: z[1])
        elif "6" in vals and len(body) == 1 and "words" in A["from"] and w_ok(got, key, vals):
            got[key][str(vals["6"])] = (x[1], d["weight"][0], d["seen"][0])
    return got
def w_ok(got, key, vals): return str(vals["6"]) not in got.get(key, {})

def main(kit, folder, out, min_weight=None, also=()):
    """also: kits learned from other, independent onboardings of the same text. A line anchors only when every one of them has it too."""
    folder, out = Path(folder), Path(out); assert not out.exists(), out; L = lines(kit, min_weight)
    for other in also:
        O = lines(other, min_weight); L = {w: {d: x for d, x in ds.items() if d in O.get(w, ())} for w, ds in L.items()}; L = {w: ds for w, ds in L.items() if ds}
    SL = sorted({len(k[1]) for k in L if k[0] == "starts"})
    words, src = C.defaultdict(list), C.defaultdict(list)
    for l in list(open(folder / "words.tsv", encoding="utf-8"))[1:]: n, vid, part, j, w, _ = l.rstrip("\n").split("\t"); words[n].append((int(j), w))
    for l in list(open(folder / "source.tsv", encoding="utf-8"))[1:]: n, i, g, cl, w6 = l.rstrip("\n").split("\t"); src[n].append((int(i), g, w6.split(":")[-1]))
    made = 0; nw = sum(len(v) for v in words.values())
    with open(out, "w", encoding="utf-8") as f:
        f.write("n\tj\ti\tsource\tline\n")
        for n in sorted(words, key=int):
            by_d = C.defaultdict(list)
            for i, g, d in src[n]: by_d[d].append((i, g))
            cand = C.defaultdict(list)       # dictionary word -> words of the verse with a form anchored to it
            for j, w in words[n]:
                keys = [("form", w)] + [("starts", w[:k]) for k in SL if len(w) > k]
                for key in keys:
                    for d in L.get(key, ()):
                        if d in by_d and (j, key) not in [(q[0], q[1]) for q in cand[d]]: cand[d].append((j, key))
            for d in cand: cand[d] = sorted({j: (j, key) for j, key in reversed(cand[d])}.values())      # one candidate per word; the whole form before a beginning
            taken = C.Counter(j for d, js in cand.items() for j, _ in js)
            for d, js in sorted(cand.items()):
                if len(js) == 1 and len(by_d[d]) == 1 and taken[js[0][0]] == 1 and by_d[d][0][1] != "0":
                    (j, w), (i, g) = js[0], by_d[d][0]; f.write(f"{n}\t{j}\t{i}\t{g}\t{L[w][d][0]}\n"); made += 1
    print(Path(kit).name, {"kit lines that may anchor": sum(len(v) for v in L.values()), "links anchored": made, "of the words": round(made / max(nw, 1), 3)})
