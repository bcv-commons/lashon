import sys
from . import learner, build, bystep, gap

def main(argv):
    if len(argv) < 2 or argv[1] not in ("learn", "build", "bystep", "gap"):
        import lashon.kitengine as k; print(k.__doc__); return 2
    cmd, a = argv[1], argv[2:]
    if cmd == "learn": learner.main(a[0], a[1], hide=int(a[2]) if len(a) > 2 and a[2] != "-" else None, stepfile=a[3] if len(a) > 3 else None)
    elif cmd == "build":
        p = [x for x in a if not x.startswith("--")]; h = [x for x in a if x.startswith("--hide=")]
        rf = [x for x in a if x.startswith("--ref=")]
        build.main(p[0], p[1], p[2], "--compare" in a or bool(rf), hide=int(h[0][7:]) if h else None, ref=rf[0][6:] if rf else None)
    elif cmd == "bystep": print(bystep.main(a[0], a[1], bands=len(a) > 2))
    else: print(gap.main(a[0], a[1]))
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv))
