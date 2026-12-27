"""The whole path for one language, as one command: from the plain files of an onboarding to its tree and kit.

  run INTAKE_IN OUT        ->  OUT/intake   the input tree (the aligner's ties, each with its sureness and what moved it)
                               OUT/kit-1    the kit learned from it
                               OUT/tree-1   the tree built by that kit
                               OUT/view     the cut as a view of that tree, and the aligner on parts
                               OUT/in-2     the onboarding's files with one more witness: what the aligner on parts says of each pair
                               OUT/in-3     the same with one more: words that share a beginning, as one word in several forms
                               OUT/intake-2 the input tree made again with both witnesses (more ties are sure)
                               OUT/kit      the kit learned again on it, with the part ties
                               OUT/tree     the tree built by it: the result
                               OUT/language.duckdb   one local database of this run: every word and every part of a word with its
                                            place, its ties and who cut it, beside all the source data (only where the local
                                            paths file names the source sets; made fresh by every run, not kept, never published)
                               OUT/whole    more ties, sought by one number for the whole text for the words without a sure tie; also the
                                            table tie_whole of the database (left out where the database is)
                               OUT/small    small source words (not, my, in) found as a piece of the word that renders the word they hang on;
                                            also the table tie_head of the database (left out where the database is)
                               OUT/second   words that share a neighbour's tie: the second word of one source word; also the table tie_second
                                            of the database (left out where the database is)
                               OUT/facts    how the language shows a fact of the clause (not, if, a question, "I" as the subject): words, beginnings, endings;
                                            also the table fact_mark of the database (left out where the database is)
                               OUT/articles the last look at the ties: where a language has no article of its own, sure ties to the source's article become
                                            guesses, in the database (table tie_lowered says which; left out where the database is)
                               OUT/run.json the steps, their seconds, and the report of each

The aligner has no seed: the part runs of the view differ a little from one run to the next, and the second kit with them. Everything
else gives the same bytes. A kit of given lines (cuts per word form, lines written from a grammar) is taken in by both kits with --given=KIT_FOLDER (may be repeated).
To repeat a run exactly, give the view of an earlier run:  run INTAKE_IN OUT --view=EARLIER_OUT/view
(the view step is then left out and the part ties are read from there).

Each step is the same program for every language, run as a process of its own (so that the memory of one step is given back before the
next); its output goes to OUT/<step>.log. OUT must be new. A step that fails stops the run; what was made stays for looking at."""
import sys, json, time, subprocess
from . import engine
from pathlib import Path

STEPS = (("intake", ["intake", "{in}", "{out}/intake"]),
         ("kit-1", ["learn", "{out}/intake", "{out}/kit-1"]),
         ("tree-1", ["build", "{out}/kit-1", "{out}/intake", "{out}/tree-1"]),
         ("view", ["view", "{out}/tree-1", "{out}/view"]),
         ("witness", ["partwitness", "{in}", "{out}/view", "{out}/in-2"]),
         ("beginnings", ["beginwitness", "{out}/in-2", "{out}/in-3"]),
         ("intake-2", ["intake", "{out}/in-3", "{out}/intake-2"]),
         ("kit", ["learn", "{out}/intake-2", "{out}/kit", "--parts={out}/view/parts.tsv"]),
         ("tree", ["build", "{out}/kit", "{out}/intake-2", "{out}/tree"]),
         ("database", ["database", "{out}"]),
         ("whole", ["wholetext", "{out}", "{out}/whole", "--into-database"]),
         ("small", ["headpiece", "{out}", "{out}/small", "--into-database"]),
         ("second", ["secondword", "{out}", "{out}/second", "--into-database"]),
         ("facts", ["factmarks", "{out}", "{out}/facts", "--into-database"]),
         ("articles", ["articles", "{out}", "{out}/articles", "--into-database"]))

def main(intake_in, out, options=()):
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    view = next((x[7:] for x in options if x.startswith("--view=")), None); options = [x for x in options if not x.startswith("--view=")]
    given = [x for x in options if x.startswith("--given=")]; options = [x for x in options if not x.startswith("--given=")]      # kits of given lines: taken in by both kits
    out.mkdir(parents=True); rep = {"what": "the whole path of the kit engine for one language", "from": str(intake_in), "steps": []}
    if view: rep["view taken from"] = view
    for name, args in STEPS:
        if view and name == "view": continue
        if name in ("database", "whole", "small", "second", "facts", "articles") and not engine.SET["paths"].get("database"): rep["steps"].append({"step": name, "skipped": "the local paths file names no source sets"}); continue
        if view: args = [view.rstrip("/") if a == "{out}/view" else a.replace("{out}/view/", view.rstrip("/") + "/") for a in args]
        cmd = [sys.executable, "-m", "lashon.kitengine"] + [a.replace("{in}", str(intake_in)).replace("{out}", str(out)) for a in args] + (options if name in ("intake", "intake-2") else given if name in ("kit-1", "kit") else [])
        t = time.time()
        with open(out / f"{name}.log", "w", encoding="utf-8") as log: code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
        rep["steps"].append({"step": name, "seconds": round(time.time() - t), "ok": code == 0})
        with open(out / "run.json", "w", encoding="utf-8") as f: json.dump(rep, f, ensure_ascii=False, indent=1)
        if code: raise SystemExit(f"step {name} failed: see {out / (name + '.log')}")
    return rep
