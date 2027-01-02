import os, sys
for _x in [x for x in sys.argv[2:] if x.startswith("--source=")]: os.environ["LASHON_KITENGINE_SOURCE"] = _x[9:]; sys.argv.remove(_x)      # before the settings are read; the steps of a run inherit it
from . import learner, build, bystep, gap

def main(argv):
    if len(argv) < 2 or argv[1] not in ("slots", "ask", "when", "nounclass", "newforms", "septuagint", "steer", "proven", "pieces", "partsays", "outside", "classes", "orders", "heads", "lay", "opinion", "kitcard", "kitcheck", "feedback", "words", "tietable", "rest", "sparse", "languagekit", "splitfile", "treefiles", "cutlearn", "cutkit", "cutwords", "cutline", "learn", "build", "bystep", "gap", "intake", "priors", "anchor", "weigh", "judge", "layers", "view", "partwitness", "beginwitness", "alignment", "framewitness", "answerwitness", "wholetext", "headpiece", "secondword", "factmarks", "articles", "given", "run", "onboard", "language", "modern-verses", "freeness", "database", "ask", "answer", "questions"):
        import lashon.kitengine as k; print(k.__doc__); return 2
    cmd, a = argv[1], argv[2:]
    if cmd in ("lay", "opinion", "partsays", "pieces", "slots", "ask", "when", "nounclass", "newforms", "steer", "proven"):      # these read the source tree: say what is missing, not that a query failed
        from . import engine
        if not engine.SET["paths"].get("source_tree"): print("no source tree: set LASHON_KITENGINE_PATHS to the local paths file (data/settings.json, \"paths\")", file=sys.stderr); return 2
    if cmd == "freeness":                    # freeness EDITION...: how freely each edition is translated, before any run; the smallest number first
        from . import onboard
        got = []
        for e in a: onboard.refuse(e); V, _ = onboard.load(e); got.append((onboard.freeness(V), e, len(V)))
        for f, e, n in sorted(got, key=lambda x: (x[0] is None, x[0])): print(f"{e}\t{f}\t{n} verses")
        return 0
    if cmd == "words":                       # words EDITION OUT [--kit=FOLDER] [--rules=FILE] [--tool=FILE] [--checked=FILE] [--unchecked]: where words begin and end, for the kit and as a table
        from . import wordbreaks
        import json
        o = {x.split("=")[0]: x.split("=", 1)[-1] for x in a if x.startswith("--")}; p = [x for x in a if not x.startswith("--")]
        print(json.dumps(wordbreaks.main(p[0], p[1], kit=o.get("--kit"), checked=o.get("--checked"), unchecked="--unchecked" in o, rules=o.get("--rules"), tool=o.get("--tool")), ensure_ascii=False)); return 0
    if cmd == "slots":                       # slots WORDS.tsv OUT: every part of every source word and every piece of the text: filled, weak or open
        from . import slots
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(slots.main(p[0], p[1]))); return 0
    if cmd == "ask":                         # ask WORDS.tsv|RUN SLOTS OUT [--questions=FILE]: the stored questions, asked of the pieces of words
        import json; from . import asker; p = [x for x in a if not x.startswith("--")]; print(json.dumps(asker.main(*p[:3], questions=next((x[12:] for x in a if x.startswith("--questions=")), None)))); return 0
    if cmd == "septuagint":                  # septuagint OUT.tsv --source=hbo: what the Septuagint marks and Hebrew does not, on the Hebrew words
        from . import septuagint; print(septuagint.main(a[0])); return 0
    if cmd == "newforms":                    # newforms WORDS.tsv|RUN SLOTS OUT [--keep-back]: what a form the text never showed says, by its letters
        import json; from . import newforms; p = [x for x in a if not x.startswith("--")]; print(json.dumps(newforms.main(*p[:3], keep_back="--keep-back" in a))); return 0
    if cmd == "nounclass":                   # nounclass WORDS.tsv|RUN SLOTS OUT: noun classes and genders, found in the language alone
        import json; from . import nounclass; print(json.dumps(nounclass.main(*a[:3]))); return 0
    if cmd == "when":                        # when WORDS.tsv|RUN SLOTS OUT [--questions=FILE]: which facts of the source decide whether a piece stands there
        import json; from . import when; p = [x for x in a if not x.startswith("--")]; print(json.dumps(when.main(*p[:3], questions=next((x[12:] for x in a if x.startswith("--questions=")), None)))); return 0
    if cmd == "proven":                      # proven WORDS.tsv|RUN SLOTS OUT [--book=NAME=FOLDER]... [--list=NAME=FILE]... [--all]: an outside list, each piece proven by itself after the text is tied anew
        import json; from . import steer; p = [x for x in a if not x.startswith("--")]; o = lambda n: [tuple(x.split("=", 2)[1:]) for x in a if x.startswith(f"--{n}=")]
        print(json.dumps(steer.proven(*p[:3], books=o("book"), lists=o("list"), everything="--all" in a))); return 0
    if cmd == "steer":                       # steer WORDS.tsv|RUN SLOTS OUT [--book=NAME=FOLDER]... [--list=NAME=FILE]... [--all]: a list of pieces steers the cut, decided by the language's own verses
        import json; from . import steer; p = [x for x in a if not x.startswith("--")]; o = lambda n: [tuple(x.split("=", 2)[1:]) for x in a if x.startswith(f"--{n}=")]
        r = steer.main(*p[:3], books=o("book"), lists=o("list"), everything="--all" in a); print(json.dumps({"taken": r["taken"], "list": r["list"]})); return 0
    if cmd == "pieces":                      # pieces KIT SLOTS WORDS.tsv|RUN [TREE]: what the pieces of words say, into a kit (format 3)
        import json; from . import pieces; print(json.dumps(pieces.add(*a[:4]))); return 0
    if cmd == "outside":                     # outside KIT [--sheet=FILE] [--book=NAME=FOLDER]... [--checks=FILE] | --take-out [ORIGIN]: facts that do not come from the text, in one file of the kit
        import json; from . import outside; o = lambda n: [x.split("=", 1)[1] for x in a if x.startswith(f"--{n}=")]; p = [x for x in a if not x.startswith("--")]
        print(json.dumps(outside.take_out(*p[:2]) if "--take-out" in a else outside.add(p[0], *o("sheet")[:1] or [None], [tuple(x.split("=", 1)) for x in o("book")], *o("checks")[:1]))); return 0
    if cmd == "partsays":                    # partsays KIT WORDS.tsv LINKS.tsv OUT: the same over a build's text
        import json; from . import pieces; print(json.dumps(pieces.lay(*a[:4]))); return 0
    if cmd == "classes":                     # classes TREE OUT.tsv: which word class a form the text never showed has, by its beginning and its ending
        import json; from . import classes; print(json.dumps(classes.main(*a[:2]), ensure_ascii=False)); return 0
    if cmd == "orders":                      # orders RUN KIT: the language's own order of two words that belong together, as a table of the kit
        from . import orders
        import json
        print(json.dumps(orders.main(a[0], a[1]))); return 0
    if cmd == "heads":                       # heads RUN OUT [--check]: which word each word hangs on, from the source's trees and the language's own weights
        from . import heads
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps(heads.main(p[0], p[1] if len(p) > 1 else ".", check="--check" in a))); return 0
    if cmd in ("lay", "opinion"):                         # lay KIT WORDS.tsv LINKS.tsv OUT [--source=hbo]: a kit over the build of another aligner; only its open tokens get links
        from . import lay
        import json
        p = [x for x in a if not x.startswith("--")]; print(json.dumps((lay.main if cmd == "lay" else lay.opinion)(*p[:4]), ensure_ascii=False)); return 0
    if cmd in ("kitcard", "kitcheck", "feedback"):      # kitcard KIT IN EDITION [--twin]; kitcheck KIT; feedback KIT FILE.kit-feedback.json OUT [--map=VERSE_MAP.json]
        from . import kitcard, feedback
        import json
        p = [x for x in a if not x.startswith("--")]; vm = next((x[6:] for x in a if x.startswith("--map=")), None)
        if cmd == "kitcard": print(json.dumps(kitcard.write(p[0], p[1], p[2], twin="--twin" in a), ensure_ascii=False)); return 0
        if cmd == "kitcheck": bad = kitcard.check(p[0]); print("the files are the card's" if not bad else "\n".join(bad)); return 1 if bad else 0
        print(json.dumps(feedback.main(p[0], p[1], p[2], json.load(open(vm, encoding="utf-8"))["map"] if vm else None), ensure_ascii=False)); return 0
    if cmd in ("onboard", "language"):       # onboard EDITION OUT [--sister=INTAKE_TREE]: the text to the intake's plain files; language EDITION OUT: that and the whole path
        if len([x for x in argv[2:] if not x.startswith("--")]) != 2 or len({x.split("=")[0] for x in argv[2:] if x in ("--twin",) or x.startswith("--cut=")}) != len([x for x in argv[2:] if x == "--twin" or x.startswith("--cut=")]): raise SystemExit(f"{cmd} EDITION OUT and its options, each once; two lines run together? {argv[2:]}")
        from . import onboard, run
        import json
        from pathlib import Path
        p = [x for x in a if not x.startswith("--")]; sis = next((x[9:] for x in a if x.startswith("--sister=")), None)
        from .engine import SET
        twin = "--twin" in a                 # --twin: the measuring kit, from the text without the held-back tenth (heldback.py), and without what others say of the language
        if twin and [x for x in a if x.startswith(("--sister=", "--given="))]: raise SystemExit("a twin takes no --sister and no --given: what it is measured on may stand in them")
        wd = next((x[8:] for x in a if x.startswith("--words=")), None)      # --words=FOLDER: the word breaks as `words` found them
        if wd: from . import wordbreaks; wordbreaks.take(wd, p[0])
        if SET["paths"].get("second_source"):    # --source=hbo [--knows=RUN]: the books of the second source
            from . import secondsource
            numbers = secondsource.take_numbers(p[0]); print(json.dumps({"books numbered otherwise": numbers}), flush=True)
            begin = lambda to: secondsource.main(p[0], to, knows=next((x[8:] for x in a if x.startswith("--knows=")), None), twin=twin)
        else: begin = lambda to: onboard.main(p[0], to, sister=sis, twin=twin)
        if cmd == "onboard": print(json.dumps(begin(p[1]), ensure_ascii=False)); return 0
        if Path(p[1]).exists(): raise SystemExit(f"exists: {p[1]}")
        rep = {"onboarding": begin(Path(p[1]) / "in")}; rep["run"] = run.main(Path(p[1]) / "in", Path(p[1]) / "run", options=[x for x in a if x.startswith("--") and x != "--twin" and not x.startswith(("--sister=", "--knows=", "--words=", "--cut=", "--book=", "--list=", "--also=", "--sheet="))])
        if wd: wordbreaks.into_kit(wd, Path(p[1]) / "run" / "kit")
        from . import orders; rep["orders"] = orders.main(Path(p[1]) / "run", Path(p[1]) / "run" / "kit")
        from . import asker, slots, pieces, steer      # every part of the source and every piece of the text as a slot: filled, weak or open (--cut=WORDS.tsv: the text in that cut, else in the cut of the kit's view)
        cut = slots.cut_of(next((x[6:] for x in a if x.startswith("--cut=")), None), Path(p[1]) / "cut.tsv", twin) or Path(p[1]) / "run"
        rep["slots"] = slots.main(cut, Path(p[1]) / "slots"); named = lambda n: [] if twin else [tuple(x.split("=", 2)[1:]) for x in a if x.startswith(f"--{n}=")]      # a twin measures the text alone: no book steers it
        cut, made, tries, rep["cut"] = steer.rounds(cut, Path(p[1]) / "slots", Path(p[1]) / "cuts", books=named("book"), lists=named("list"), everything=not twin)
        if named("book") or named("list"):       # what the outside names, piece by piece, tied anew (rounds judges by the ties there are)
            rep["proven"] = steer.proven(cut, made, Path(p[1]) / "proven", books=named("book"), lists=named("list"), everything=True, before=tries)
            if rep["proven"]["taken"] == "proven": o = Path(p[1]) / "proven"; cut, made, tries = o / "words.tsv", o / rep["proven"]["slots"], o / "tries.tsv"
        rep["asked"] = len(asker.main(cut, made, Path(p[1]) / "asked")["questions"]); from . import when; rep["when"] = when.main(cut, made, Path(p[1]) / "when"); from . import newforms; rep["new forms"] = newforms.main(cut, made, Path(p[1]) / "newforms")
        import importlib.util
        if importlib.util.find_spec("numpy"): from . import nounclass; rep["noun classes"] = nounclass.main(cut, made, Path(p[1]) / "nounclass")
        else: rep["noun classes"] = "not looked for: numpy is not here"
        rep["pieces"] = pieces.add(Path(p[1]) / "run" / "kit", made, cut, Path(p[1]) / "run" / "tree", asked=Path(p[1]) / "asked", tries=tries, when=Path(p[1]) / "when", nouns=Path(p[1]) / "nounclass", fresh=Path(p[1]) / "newforms", also=[tuple(x.split("=", 2)[1:]) for x in a if x.startswith("--also=")] or asker.other_part(cut, Path(p[1]) / "other-part"), sheet=None if twin else next((x[8:] for x in a if x.startswith("--sheet=")), None))      # --sheet=FILE: what public lists say of the language (asker.chosen). --also=NAME=ASKED: what another text of the language answered; without it the Tanakh of this text, if it has one, in the same cut
        from . import kitcard; rep["kit"] = kitcard.write(Path(p[1]) / "run" / "kit", Path(p[1]) / "in", p[0], twin=twin)["id"]      # the last step: what the kit says of itself
        if twin: print(json.dumps(rep, ensure_ascii=False)); return 0        # a twin is for measuring: no alignment file is made from it
        from . import alignment              # the second end product: the alignment file, beside the kit
        rep["alignment"] = alignment.main(Path(p[1]) / "run", p[0], Path(p[1]) / "alignment")
        if SET["paths"].get("source_heads"):      # the links between the words of a sentence, beside the tree: only where more than one tree of the source is at hand
            try: import numpy
            except ImportError: rep["heads"] = "not made: numpy is not installed"
            else: from . import heads; rep["heads"] = heads.main(Path(p[1]) / "run", Path(p[1]) / "heads")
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
    if cmd == "cutlearn":      # cutlearn INDEX EDITION TEXT TREEFILES OUT: a language's cutting instructions learned from its text (cutlearn.py)
        from . import cutlearn
        cutlearn.main(argv[2:]); return 0
    if cmd in ("cutkit", "cutwords", "cutline"):      # cutkit SPLIT.json OUT: a language's cutting instructions as data; cutwords KITCUT USJ EDITION OUT: an edition cut by them, as a bcv-split folder (cutter.py)
        from . import cutter
        {"cutkit": cutter.main_kit, "cutwords": cutter.main_words, "cutline": cutter.main_line}[cmd](argv[2:]); return 0
    if cmd == "treefiles":      # treefiles INDEX OUT WORDS.parquet[,...]: class and head of every source word beside the index, for a reader without parquet (sparse.py)
        from . import sparse
        print(sparse.tree_files(argv[2], sparse.tree_of(argv[4].split(",")), argv[3]), "books"); return 0
    if cmd == "splitfile":       # splitfile RUN OUT.json: the kit's own cut of every form, in the shape of a delivered cut (sparse.py)
        from . import sparse
        sparse.main_split(argv[2:]); return 0
    if cmd == "sparse":          # sparse RUN INDEX EDITION OUT [--tree=...]: a full alignment file minus what a tie table learned from it gives (sparse.py)
        from . import sparse
        sparse.main(argv[2:]); return 0
    if cmd == "languagekit":     # languagekit LANGUAGE INDEX KITS [--tree=...] RUN=EDITION[=CUT] ...: one kit's lines for a language, from all its editions given (sparse.py)
        from . import sparse
        sparse.main_kit(argv[2:]); return 0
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
