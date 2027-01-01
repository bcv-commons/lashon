"""The kit engine: ONE set of fixed programs for every language (docs/architecture/kit-engine.md).

Knowledge is not in this code. What was found about a language stands in its kit (rules in Lisp notation over the numbered
tree); what may be tried stands in data/steps.lisp; how sure something must be stands in data/settings.json.
These programs are a reader (sexp, engine.Kit, engine.Text), a solver (engine.Run) and a judge (learner).

    python -m lashon.kitengine language EDITION OUT [--sister=TREE]          ONE command: a language from its text to its kit and tree
    python -m lashon.kitengine onboard  EDITION OUT [--sister=TREE]          the text to the intake's plain files (the aligner's runs, the witnesses)
    python -m lashon.kitengine words    EDITION OUT [--kit=FOLDER]           where words begin and end in a writing without word breaks: the kit's part and a table for any client; then language ... --words=OUT
    python -m lashon.kitengine run      IN_FOLDER OUT [--view=EARLIER/view]  the whole path from those files: intake, kit, tree, view, kit, tree
    python -m lashon.kitengine answer   RUN_FOLDER OUT [--questions=FILE]    the SECOND command: the questions asked of the run's database, the first layers of the language's own tree
    python -m lashon.kitengine questions CACHE [QUESTIONS]                   the Context Fabric queries of the questions, once for all languages (needs its environment)
    python -m lashon.kitengine learn  TREE_IN KIT_FOLDER [HIDE] [STEPFILE]   the kit proposed from the text and the first links
    python -m lashon.kitengine build  KIT_FOLDER TREE_IN OUT [--compare] [--hide=N]
    python -m lashon.kitengine intake IN_FOLDER OUT_TREE [--without=W,...]   the input tree from the aligner's pairs and the witnesses' votes
    python -m lashon.kitengine priors KIT_FOLDER OUT_FILE SOURCE_PREFIX       what the kit is sure of, as starting knowledge for the aligner
    python -m lashon.kitengine bystep KIT_FOLDER TREE [bands]               per step, against a reference tree
    python -m lashon.kitengine gap    KIT_FOLDER TREE                       what of a reference a kit does not say

Where the numbered source tree and its table of numbers lie is said in a local file, never in this repository:
the file named by LASHON_KITENGINE_PATHS, or local/kitengine-paths.json beside the package:
{"source_tree": ".../greek-nt/words.parquet", "numbers": ".../numbers"}. Reading the source tree needs duckdb.
The onboarding needs more there (onboard.py says what): the aligner's binary, the texts, the loader's tables, the translations to go
through, and the list of closed languages, without which it refuses to run."""
