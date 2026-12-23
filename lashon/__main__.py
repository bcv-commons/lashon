# SPDX-License-Identifier: MIT
"""lashon: a translated text in, an analysis of its language out.

python -m lashon analyse TEXT --name NAME [--out FOLDER] [--source FILE] [--marks drop] [--rounds N] [--cut FILE]

TEXT      folder of the translated text, one file per book
--name    what to call it; the results go to FOLDER/NAME (FOLDER: ./analyses)
--source  the file that says where the analysed source lies (default: $LASHON_SOURCE, else ./local/source.yaml)
--marks   drop: read the text without the signs written above or below its letters (vowel points)
--cut     a cut made elsewhere, {form: [front, stem, end]} as JSON: the first guess aligns its stems
--rounds  stop after so many rounds, for a first look
Started again with the same name it goes on where it stopped. The report: FOLDER/NAME/report.md"""
from __future__ import annotations

import argparse
import sys


def main(argv) -> int:
    if not argv or argv[0] != "analyse":
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(prog="python -m lashon analyse")
    p.add_argument("text")
    p.add_argument("--name", required=True)
    p.add_argument("--out", default="analyses")
    p.add_argument("--source")
    p.add_argument("--marks", choices=["drop"])
    p.add_argument("--cut", help="a JSON file {form: [front, stem, end]}: a cut made elsewhere, for the first guess")
    p.add_argument("--rounds", type=int)
    p.add_argument("--no-phrases", dest="phrases", action="store_false", help="do not learn words that come with a source word's own word (measured to help on all seven test languages, 2026-12-21)")
    a = p.parse_args(argv[1:])
    from . import analyse
    print(analyse.run(a.text, a.name, out=a.out, source=a.source, marks=a.marks, rounds=a.rounds, phrases=a.phrases, cut=a.cut))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
