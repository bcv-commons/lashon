"""THE single command: python -m lashon.kitengine build KIT_FOLDER TREE_IN OUT_FOLDER [--compare]
TREE_IN gives the text (written words) and the frozen links; the kit gives everything else. With --compare the rows are set
against the own rows of TREE_IN (the reference made the old way) and report.json is written."""
import sys, os
import json, hashlib, collections as C
from pathlib import Path
from . import engine, refs

SRC = engine.SET["paths"]["source_tree"]

def main(kitdir, tree, out, compare=False, hide=None, ref=None):
    assert Path(kitdir).is_dir(), kitdir
    t = engine.Text(tree, own=compare and not ref, hide=hide); k = engine.Kit(kitdir)
    need_src = True
    run = engine.Run(t, k, engine.Source(SRC) if need_src else None).run()
    out = run.write(out)
    made = {(i, sp, vals) for i, d in run.rows.items() for (sp, vals) in d}
    nx = sum(1 for d in run.rows.values() for sups in d.values() if all(s[0] == "X" for s in sups))
    withrow = sum(1 for i in range(len(t.units)) if run.rows.get(i) or t.links.get(t.units[i][0]))
    rep = {"kit": str(kitdir), "text and links": str(tree), "rules": len(k.rules), "exceptions": len(k.exceptions), "rows made": len(made), "of them only by an exception": nx,
           "words": len(t.units), "words with a live row": withrow,
           "words.tsv sha256": hashlib.sha256(open(out / "words.tsv", "rb").read()).hexdigest()[:16]}
    if hide is not None:                     # the self-check: links kept back from learner and engine; does a rule find them again?
        c = C.Counter(); S_ = run.s; ix = t.ix
        for u, rs in t.hidden.items():
            i = t.pos[u]; made_g = set(run.ties.get(i, ())); want = {r[ix["60"]] for r in rs if int(r[ix["64"]] or 0) >= 2}
            if not want: continue
            wd = {S_.w.get(g, {}).get("6") for g in want}
            c["words"] += 1
            c["no link made" if not made_g else "the same source word" if made_g & want else "another word of the same dictionary word" if {S_.w.get(g, {}).get("6") for g in made_g} & wd else "another source word"] += 1
        n = c["words"] - c["no link made"]
        rep["self-check, links kept back"] = {**dict(c), "found": round((c["words"] - c["no link made"]) / max(c["words"], 1), 3), "right of the found": round(c["the same source word"] / max(n, 1), 3)}
    if compare:
        t2 = t
        if ref:                              # the reference is another tree of the same text (--ref=FOLDER)
            t2 = engine.Text(ref, own=True); assert [u[0] for u in t2.units] == [u[0] for u in t.units], "the reference is not a tree of the same words"
            rep["reference"] = str(ref)
        R = refs.Ref(t2); ref = {(i, sp, vals) for i in range(len(t.units)) for sp, vals in R.own[i]}
        hard = lambda vals: frozenset(x for x in vals if x[0] not in refs.SOFT)
        byunit = C.defaultdict(list)
        for (i, sp, vals) in made: byunit[i].append(hard(vals))
        said = sum(1 for (i, sp, vals) in ref - made if any(hard(vals) <= h for h in byunit[i]))
        extra = C.Counter(R.cat(i, sp, vals) for (i, sp, vals) in made - ref)
        rep.update({"reference own rows": len(ref), "of them rule-made link rows": sum(1 for k in ref if any(f == "60" for f, _ in k[2])), "link rows reproduced exactly": sum(1 for k in ref & made if any(f == "60" for f, _ in k[2])), "reproduced exactly": len(ref & made), "said by a fuller or differently placed row": said, "missing": len(ref - made) - said,
                    "extra, the reference says the same on a link or in another shape": extra["agree"], "extra, another value in the reference": extra["conflict"], "extra, new": extra["new"]})
    json.dump(rep, open(out / "report.json", "w"), indent=1)
    print(Path(tree).name, {k: v for k, v in rep.items() if k not in ("kit", "text and links")})

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; h = [x for x in sys.argv if x.startswith("--hide=")]
    rf = [x for x in sys.argv if x.startswith("--ref=")]
    main(a[0], a[1], a[2], "--compare" in sys.argv or bool(rf), hide=int(h[0][7:]) if h else None, ref=rf[0][6:] if rf else None)
