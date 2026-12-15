# SPDX-License-Identifier: MIT
"""Decode a project file with a given decoder and check the result by counts against an earlier decoding.

Written for the sealed runner: the project file may be one nobody has opened. The decoder is someone else's frozen
program; it is copied into the result folder and run there, so everything it writes and prints stays in that folder.
This program reads only the COUNTS of the two statistics files and writes one small table of counts.

    decode_check.py DECODER PROJECT CONCEPTS BASELINE_STATS

DECODER         the decoder script (called as: DECODER PROJECT --ontology CONCEPTS; it writes <name>.rules.json and
                <name>.stats.json beside itself)
PROJECT         the project file to decode
CONCEPTS        the concept database the decoder looks references up in (copied into the result folder first, so the
                given file is never written to)
BASELINE_STATS  the statistics of an earlier decoding to compare with (counts; any examples in it are ignored)

The decoding is REFUSED (exit 1, with one word in error_class.txt) when, against the baseline:
    new_table            a rule table appears that the baseline does not have
    table_emptied        a table that had rows has none
    complete_share_fell  the share of completely decoded values falls by more than 0.005
    decoder_error        the decoder failed, or did not write exactly one statistics file
Otherwise it writes table.json: rows = the counts below, columns = baseline, new.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROWS = ("tables", "rule_rows", "encoded_values", "complete", "with_residue", "with_open_points")
MAX_FALL = 0.005


def counts(stats: dict) -> dict:
    return {"tables": len(stats["rows_per_table"]), **{row: int(stats[row]) for row in ROWS[1:]}}


def refusal(baseline: dict, new: dict) -> str | None:
    old_tables, new_tables = baseline["rows_per_table"], new["rows_per_table"]
    if set(new_tables) - set(old_tables):
        return "new_table"
    if any(rows > 0 and new_tables.get(table, 0) == 0 for table, rows in old_tables.items()):
        return "table_emptied"
    share = lambda s: s["complete"] / max(1, s["encoded_values"])
    if share(baseline) - share(new) > MAX_FALL:
        return "complete_share_fell"
    return None


def fail(word: str) -> int:
    Path("error_class.txt").write_text(word, encoding="utf-8")
    return 1


def main(argv) -> int:
    decoder, project, concepts, baseline_file = (Path(a) for a in argv)
    here = Path.cwd()
    shutil.copyfile(decoder, here / "decoder.py")
    shutil.copyfile(concepts, here / "concepts.sqlite")
    with open("decoder.stdout.txt", "wb") as so, open("decoder.stderr.txt", "wb") as se:
        code = subprocess.run([sys.executable, "-I", "decoder.py", str(project), "--ontology", "concepts.sqlite"],
                              cwd=here, stdin=subprocess.DEVNULL, stdout=so, stderr=se).returncode
    made = sorted(here.glob("*.stats.json"))
    if code != 0 or len(made) != 1:
        return fail("decoder_error")
    new = json.loads(made[0].read_text(encoding="utf-8"))
    baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
    word = refusal(baseline, new)
    if word:
        return fail(word)
    old_counts, new_counts = counts(baseline), counts(new)
    Path("table.json").write_text(json.dumps({row: {"baseline": old_counts[row], "new": new_counts[row]} for row in ROWS}),
                                  encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
