# SPDX-License-Identifier: MIT
"""python -m lashon.trees greek SOURCE_FOLDER OUT_FOLDER: build the numbered tree, write it as tables of numbers, check it."""
import hashlib
import json
import sys
from pathlib import Path

from . import check, greek, numbers


def write(tree, out: Path, source: Path, columns_words, columns_nodes):
    out.mkdir(parents=True, exist_ok=False)          # a fresh folder: never write over an earlier build
    for name, rows, cols in (("words", tree.words, columns_words), ("groups", tree.nodes, columns_nodes)):
        with open(out / f"{name}.tsv", "w") as f:
            f.write("\t".join(cols) + "\n")
            f.writelines("\t".join(str(r[c]) for c in cols) + "\n" for r in rows)
    with open(out / "rules.tsv", "w") as f:
        f.write("number\tsource rule\n")
        f.writelines(f"{k}\t{name}\n" for name, k in sorted(tree.rules.items(), key=lambda r: r[1]))
    (out / "NUMBERS.md").write_text(numbers.markdown())
    report = check.report(tree.words, tree.nodes)
    sums = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.glob("*.xml"))}
    meta = {"source": str(source.name), "source files": sums, "report": report,
            "not numbered (source value: places)": {f"{a}: {v[:60]}": n for (a, v), n in sorted(tree.unknown.items(), key=lambda r: -r[1])}}
    (out / "build.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    return report


if __name__ == "__main__":
    what, src, dst = sys.argv[1:4]
    if what != "greek":
        sys.exit("only: greek")
    t = greek.build(src)
    print(json.dumps(write(t, Path(dst), Path(src), greek.WORD_COLUMNS, greek.NODE_COLUMNS), indent=1))
