"""What of a reference tree a kit does not say, by kind of row."""
import json, collections as C
from . import engine, refs, build

def main(kit, tree):
    t = engine.Text(tree, own=True); S = engine.Source(build.SRC); k = engine.Kit(kit); run = engine.Run(t, k, S).run(); R = refs.Ref(t, S)
    made = C.defaultdict(list)
    for i, d in run.rows.items():
        for (sp, vals) in d: made[i].append(frozenset(x for x in vals if x[0] not in refs.SOFT))
    at = [set(r[t.ix["60"]] for r in t.links.get(u, ())) for u, _, _, _ in t.units]
    c = C.Counter(); tot = C.Counter()
    for i in range(len(t.units)):
        for sp, vals in R.own[i]:
            d = dict(vals); h = frozenset(x for x in vals if x[0] not in refs.SOFT)
            if "60" in d: kind = "link: values passed on through an aligner link" if d["60"] in at[i] else "link: a new link made by rule"
            else: kind = ("from a grammar or outside table: " if R.tool[i, sp, vals] else "learned from the text: ") + R.kind(d)[0] + (", located" if d.get("97") in ("1", "2") else ", in the word, place not known" if d.get("97") in ("4", "5") else "")
            tot[kind] += 1
            if not any(h <= m for m in made[i]): c[kind] += 1
    return json.dumps({"total": dict(tot), "missing": dict(c)})
