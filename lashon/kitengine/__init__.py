"""The kit engine: ONE set of fixed programs for every language (docs/architecture/kit-engine.md).

Knowledge is not in this code. What was found about a language stands in its kit (rules in Lisp notation over the numbered
tree); what may be tried stands in data/steps.lisp; how sure something must be stands in data/settings.json.
These programs are a reader (sexp, engine.Kit, engine.Text), a solver (engine.Run) and a judge (learner).

    python -m lashon.kitengine learn  TREE_IN KIT_FOLDER [HIDE] [STEPFILE]   the kit proposed from the text and the first links
    python -m lashon.kitengine build  KIT_FOLDER TREE_IN OUT [--compare] [--hide=N]
    python -m lashon.kitengine intake IN_FOLDER OUT_TREE [--without=W,...]   the input tree from the aligner's pairs and the witnesses' votes
    python -m lashon.kitengine priors KIT_FOLDER OUT_FILE SOURCE_PREFIX       what the kit is sure of, as starting knowledge for the aligner
    python -m lashon.kitengine bystep KIT_FOLDER TREE [bands]               per step, against a reference tree
    python -m lashon.kitengine gap    KIT_FOLDER TREE                       what of a reference a kit does not say

Where the numbered source tree and its table of numbers lie is said in a local file, never in this repository:
the file named by LASHON_KITENGINE_PATHS, or local/kitengine-paths.json beside the package:
{"source_tree": ".../greek-nt/words.parquet", "numbers": ".../numbers"}. Reading the source tree needs duckdb."""
