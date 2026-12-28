import os, sys
for _x in [x for x in sys.argv[2:] if x.startswith("--source=")]: os.environ["LASHON_KITENGINE_SOURCE"] = _x[9:]; sys.argv.remove(_x)      # before the settings are read; the steps of a run inherit it
from . import learner, build, bystep, gap

def main(argv):
    if len(argv) < 2 or argv[1] not in ("tietable", "rest", "sparse", "splitfile", "learn", "build", "bystep", "gap", "intake", "priors", "anchor", "weigh", "judge", "layers", "view", "partwitness", "beginwitness", "alignment", "framewitness", "answerwitness", "wholetext", "headpiece", "secondword", "factmarks", "articles", "given", "run", "onboard", "language", "modern-verses", "freeness", "database", "ask", "answer", "questions"):
        import lashon.kitengine as k; print(k.__doc__); return 2
    cmd, a = argv[1], argv[2:]
    if cmd == "freeness":                    # freeness EDITION...: how freely each edition is translated, before any run; the smallest number first
        from . import onboard
        got = []
        for e in a: onboard.refuse(e); V, _ = onboard.load(e); got.append((onboard.freeness(V), e, len(V)))
        for f, e, n in sorted(got, key=lambda x: (x[0] is None, x[0])): print(f"{e}\t{f}\t{n} verses")
        return 0
    if cmd in ("onboard", "language"):       # onboard EDITION OUT [--sister=INTAKE_TREE]: the text to the intake's plain files; language EDITION OUT: that and the whole path
        from . import onboard, run
        import json
        from pathlib import Path
        p = [x for x in a if not x.startswith("--")]; sis = next((x[9:] for x in a if x.startswith("--sister=")), None)
        from .engine import SET
        if SET["paths"].get("second_source"):    # --source=hbo [--knows=RUN]: the books of the second source
            from . import secondsource
            numbers = secondsource.take_numbers(p[0]); print(json.dumps({"books numbered otherwise": numbers}), flush=True)
            begin = lambda to: secondsource.main(p[0], to, knows=next((x[8:] for x in a if x.startswith("--knows=")), None))
        else: begin = lambda to: onboard.main(p[0], to, sister=sis)
        if cmd == "onboard": print(json.dumps(begin(p[1]), ensure_ascii=False)); return 0
        if Path(p[1]).exists(): raise SystemExit(f"exists: {p[1]}")
        rep = {"onboarding": begin(Path(p[1]) / "in")}; rep["run"] = run.main(Path(p[1]) / "in", Path(p[1]) / "run", options=[x for x in a if x.startswith("--") and not x.startswith(("--sister=", "--knows="))])
        from . import alignment              # the second end product: the alignment file, beside the kit
        rep["alignment"] = alignment.main(Path(p[1]) / "run", p[0], Path(p[1]) / "alignment")
        print(json.dumps(rep, ensure_ascii=False)); return 0
    if cmd == "modern-verses":               # modern-verses TREE NUMBERINGS OUT: the second source's tree with the verse numbers the translations use
        from . import secondsource
        import json
        print(json.dumps(secondsource.modern_verses(*a[:3]))); return 0
    if cmd in ("database", "ask"):           # database RUN_FOLDER [OUT.duckdb]: one local database for one language; ask DB "SQL" [rows]
        from . import database
        if cmd == "database": database.build(a[0], a[1] if len(a) > 1 else None)
        else: database.ask(a[0], a[1], int(a[2]) if len(a) > 2 else 60)
        return 0
    if cmd in ("answer", "questions"):       # answer RUN_FOLDER OUT [--questions=FILE] [--cache=FOLDER]: the questions asked of a language's database, the first layers of its own tree
        import json                          # questions CACHE_FOLDER [QUESTIONS]: the Context Fabric queries of the questions, once for all languages (needs its environment)
        o = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}; p = [x for x in a if not x.startswith("--")]
        if cmd == "questions":
            from . import questions
            print(json.dumps(questions.main(p[0], p[1] if len(p) > 1 else None), ensure_ascii=False)); return 0
        from . import answer
        r = answer.main(p[0], p[1], cat=o.get("--questions"), cache=o.get("--cache"))
        print(json.dumps({k: {x: y for x, y in v.items() if x != "note"} for k, v in r["entries"].items()}, ensure_ascii=False)); return 0
    if cmd == "run":                         # run INTAKE_IN OUT [--without=...] [--anchor=...] [--view=EARLIER/view]: the whole path for one language, each step a process of its own
        from . import run
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(run.main(p[0], p[1], options=[x for x in a if x.startswith("--")]), ensure_ascii=False)); return 0
    if cmd == "given":                       # given CUTS.tsv OUT_KIT [--keep-back=N] [--origin=N] [--from=NAME]: cuts given per word form, as a kit of its own
        from . import given
        import json
        o = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}; p = [x for x in a if not x.startswith("--")]
        print(json.dumps(given.main(p[0], p[1], back=int(o.get("--keep-back", 0)), origin=int(o.get("--origin", 4)), source=o.get("--from")), ensure_ascii=False)); return 0
    if cmd == "answerwitness":               # answerwitness INTAKE_IN ANSWERS RUN OUT_INTAKE_IN: what the answers say of each pair, as two more witnesses
        from . import answerwitness
        import json
        p = [x for x in a if not x.startswith("--")]; sf = [x[7:] for x in a if x.startswith("--sure=")]
        print(json.dumps(answerwitness.main(*p[:4], sure=sf[0] if sf else None), ensure_ascii=False)); return 0
    if cmd == "wholetext":                   # wholetext RUN OUT [--into-database]: more ties, sought by one number for the whole text; the sure ties stay fixed
        from . import wholetext
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(wholetext.main(*p[:2], into="--into-database" in a), ensure_ascii=False)); return 0
    if cmd == "secondword":                  # secondword RUN OUT [--into-database]: words that share a neighbour's tie (one source word said with two words side by side)
        from . import secondword
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(secondword.main(*p[:2], into="--into-database" in a), ensure_ascii=False)); return 0
    if cmd == "splitfile":       # splitfile RUN OUT.json: the kit's own cut of every form, in the shape of a delivered cut (sparse.py)
        from . import sparse
        sparse.main_split(argv[2:]); return 0
    if cmd == "sparse":          # sparse RUN INDEX EDITION OUT [--tree=...]: a full alignment file minus what a tie table learned from it gives (sparse.py)
        from . import sparse
        sparse.main(argv[2:]); return 0
    if cmd in ("tietable", "rest"):          # tietable RUN OUT_KIT: what the forms are usually tied to, as a section of the kit; rest RUN KIT OUT: the run's alignment where the kit does not give it (fromkit.py)
        from . import fromkit
        import json
        print(json.dumps(fromkit.main_table(*a[:2]) if cmd == "tietable" else fromkit.main_rest(*a[:3]), ensure_ascii=False)); return 0
    if cmd == "alignment":                   # alignment RUN EDITION OUT: the alignment file (part-alignments/0.1), every word of the text answered or marked open
        from . import alignment
        import json
        print(json.dumps(alignment.main(*a[:3]), ensure_ascii=False)); return 0
    if cmd == "factmarks":                   # factmarks RUN OUT [--into-database]: how the language shows a fact of the clause (not, if, a question, "I" as the subject); no ties
        from . import factmarks
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(factmarks.main(*p[:2], into="--into-database" in a), ensure_ascii=False)); return 0
    if cmd == "articles":                    # articles RUN OUT [--into-database]: the last look: sure ties to the article become guesses where the language has none of its own
        from . import articles
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(articles.main(*p[:2], into="--into-database" in a), ensure_ascii=False)); return 0
    if cmd == "headpiece":                   # headpiece RUN OUT [--into-database]: small source words written inside the word that renders the word they hang on
        from . import headpiece
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(headpiece.main(*p[:2], into="--into-database" in a), ensure_ascii=False)); return 0
    if cmd == "beginwitness":                # beginwitness INTAKE_IN OUT_INTAKE_IN: the same word in another form (a shared beginning) as one more witness of the intake
        from . import beginwitness
        import json
        print(json.dumps(beginwitness.main(a[0], a[1]), ensure_ascii=False)); return 0
    if cmd == "framewitness":                # framewitness INTAKE_IN INTAKE OUT_INTAKE_IN: the clause a word stands in, matched with the source's clauses, as one more witness
        from . import framewitness
        import json
        print(json.dumps(framewitness.main(a[0], a[1], a[2]), ensure_ascii=False)); return 0
    if cmd == "partwitness":                 # partwitness INTAKE_IN VIEW OUT_INTAKE_IN [--flat]: the part runs as one more witness of the intake
        from . import partwitness
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(partwitness.main(p[0], p[1], p[2], flat="--flat" in a, kind="--kind" in a), ensure_ascii=False)); return 0
    if cmd == "view":                        # view TREE OUT [--runs=N]: the cut as a view of the tree (the cutter reads the kit's rows only), the aligner on parts
        from . import view
        import json
        rn = [x for x in a if x.startswith("--runs=")]; p = [x for x in a if not x.startswith("--")]
        print(json.dumps(view.main(p[0], p[1], runs=int(rn[0][7:]) if rn else None, source=next((x[9:] for x in a if x.startswith("--source=")), None)), ensure_ascii=False)); return 0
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
    if cmd == "learn":
        pt = [x for x in a if x.startswith("--parts=")]; af = [x for x in a if x.startswith("--after=")]; gv = [x[8:] for x in a if x.startswith("--given=")]; a = [x for x in a if not x.startswith("--")]
        learner.main(a[0], a[1], hide=int(a[2]) if len(a) > 2 and a[2] != "-" else None, stepfile=a[3] if len(a) > 3 else None, parts=pt[0][8:] if pt else None, after=af[0][8:] if af else None, given=gv)
    elif cmd == "build":
        p = [x for x in a if not x.startswith("--")]; h = [x for x in a if x.startswith("--hide=")]
        rf = [x for x in a if x.startswith("--ref=")]
        build.main(p[0], p[1], p[2], "--compare" in a or bool(rf), hide=int(h[0][7:]) if h else None, ref=rf[0][6:] if rf else None)
    elif cmd == "bystep": print(bystep.main(a[0], a[1], bands=len(a) > 2))
    else: print(gap.main(a[0], a[1]))
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv))
