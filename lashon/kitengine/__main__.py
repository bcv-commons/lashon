import sys
from . import learner, build, bystep, gap

def main(argv):
    if len(argv) < 2 or argv[1] not in ("learn", "build", "bystep", "gap", "intake", "priors", "anchor", "weigh", "judge", "layers"):
        import lashon.kitengine as k; print(k.__doc__); return 2
    cmd, a = argv[1], argv[2:]
    if cmd == "layers":                      # layers OUT_FOLDER [CATALOG]: answer the catalog's layers from Context Fabric (needs its environment)
        from . import layers
        print(layers.main(a[0], a[1] if len(a) > 1 else None)); return 0
    if cmd == "judge":                       # judge TREE TABLE.tsv [OTHER_TREE]: an outside table of form, field, value judges a tree's rows; nothing is learned from it
        from . import judge
        import json
        print(json.dumps(judge.main(a[0], a[1], a[2] if len(a) > 2 else None), ensure_ascii=False, indent=1)); return 0
    if cmd == "weigh":                       # weigh KIT TREE OUT.tsv: what the text says of each line of a kit
        from . import weigh
        print(weigh.main(a[0], a[1], a[2])); return
    if cmd == "priors":
        from . import priors
        mw = [x for x in a if x.startswith("--min-weight=")]; p = [x for x in a if not x.startswith("--")]
        priors.main(p[0], p[1], p[2], min_weight=int(mw[0][13:]) if mw else None); return 0
    if cmd == "intake":
        from . import intake
        wo = [x for x in a if x.startswith("--without=")]; p = [x for x in a if not x.startswith("--")]
        an = [x for x in a if x.startswith("--anchor=")]
        intake.main(p[0], p[1], without=tuple(wo[0][10:].split(",")) if wo else (), anchor=an[0][9:] if an else None); return 0
    if cmd == "anchor":
        from . import anchor
        mw = [x for x in a if x.startswith("--min-weight=")]; p = [x for x in a if not x.startswith("--")]
        al = [x for x in a if x.startswith("--also=")]
        anchor.main(p[0], p[1], p[2], min_weight=int(mw[0][13:]) if mw else None, also=tuple(al[0][7:].split(",")) if al else ()); return 0
    if cmd == "learn": learner.main(a[0], a[1], hide=int(a[2]) if len(a) > 2 and a[2] != "-" else None, stepfile=a[3] if len(a) > 3 else None)
    elif cmd == "build":
        p = [x for x in a if not x.startswith("--")]; h = [x for x in a if x.startswith("--hide=")]
        rf = [x for x in a if x.startswith("--ref=")]
        build.main(p[0], p[1], p[2], "--compare" in a or bool(rf), hide=int(h[0][7:]) if h else None, ref=rf[0][6:] if rf else None)
    elif cmd == "bystep": print(bystep.main(a[0], a[1], bands=len(a) > 2))
    else: print(gap.main(a[0], a[1]))
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv))
