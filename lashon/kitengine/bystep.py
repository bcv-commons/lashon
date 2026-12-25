"""Per step (the part of a rule id before its number): what its rows are against a reference tree."""
import re, json, collections as C
from . import engine, refs, build

def main(kit, tree, bands=False):
    t = engine.Text(tree, own=True); S = engine.Source(build.SRC); k = engine.Kit(kit); run = engine.Run(t, k, S).run(); R = refs.Ref(t, S)
    c = C.defaultdict(C.Counter); where = C.defaultdict(set)      # source word -> the words the reference links to it
    for src_ in (t.links, t.rlinks):
        for u, rs in src_.items():
            for r in rs: where[r[t.ix["60"]]].add(t.pos[u])
    for i, d in run.rows.items():
        for (sp, vals), sups in d.items():
            cat = R.cat(i, sp, vals); g = dict(vals).get("60")
            if g:                            # a link is judged by where the reference puts its source word
                cat = "link: the reference has it too" if i in where[g] else "link: the reference links another word to it" if where[g] else "link: free in the reference"
            for s in {re.sub(r"-?\d+$", "", str(x[0])) + (" w%d+" % (x[1] // 100 * 100) if bands else "") for x in sups}: c[s][cat] += 1
    return json.dumps({s: dict(v) for s, v in c.items()})
