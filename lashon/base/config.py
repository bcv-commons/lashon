# SPDX-License-Identifier: MIT
"""Paths the base layer reads.

Data that stays with the alignment project (the source spine, the sense sidecar, the per-edition text-strip rules) is read
from anaf's checkout: `LASHON_ANAF_ROOT`, else the sibling folder `anaf` (or its old name `lexeme-aligner`) beside this
repository. The environment variables are anaf's own, so a run inside anaf and a run of lashon read the same files.
"""
from __future__ import annotations

import os
from pathlib import Path

LASHON_ROOT = Path(__file__).resolve().parents[2]


def _p(env: str, default: Path) -> Path:
    v = os.environ.get(env)
    return Path(v) if v else default


def _first(*paths: Path) -> Path:
    return next((p for p in paths if p.exists()), paths[0])


ANAF_ROOT = _p("LASHON_ANAF_ROOT", _first(LASHON_ROOT.parent / "anaf", LASHON_ROOT.parent / "lexeme-aligner")).resolve()
_PIPELINE = ANAF_ROOT / "pipeline"

SPINE_DB = _p("ALIGNER_SPINE_DB", _PIPELINE / "lexeme-spine-macula.db")
HBO_DB = _p("ALIGNER_HBO_DB", _PIPELINE / "hbo.db")
TEXT_STRIP_RULES = _p("ALIGNER_TEXT_STRIP_RULES", ANAF_ROOT / "config" / "text_strip_rules.json")

# The alignment project's outputs and inputs the analysis reads (anaf's environment variables, anaf's defaults)
OUT = _p("ALIGNER_OUT", _PIPELINE / "work" / "out")                         # word-view alignment files
PRIOR_PACK = _p("ALIGNER_PRIOR_PACK", _PIPELINE / "vendor" / "prior-pack" / "prior_pack.parquet")
LEX_ROOT = _p("ALIGNER_LEX_ROOT", ANAF_ROOT / "publish" / "lexeme-alignments")

# The source-side project geza, beside this repository (its old name bcv-query also accepted)
GEZA_ROOT = _p("ALIGNER_GEZA_ROOT", _first(LASHON_ROOT.parent / "geza", LASHON_ROOT.parent / "bcv-query"))
GEZA_LANGUAGES_DB = _p("ALIGNER_LANGUAGES_DB", GEZA_ROOT / "resources" / "languages" / "languages.db")
