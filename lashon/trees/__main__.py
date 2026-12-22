# SPDX-License-Identifier: MIT
"""python -m lashon.trees greek SOURCE_FOLDER OUT_FOLDER [NODES_FOLDER], or hebrew SOURCE_FOLDER OUT_FOLDER, or hebrew-nt SOURCE_FOLDER OUT_FOLDER, or hebrew-verses TREE_FOLDER SOURCE_FOLDER OUT.json; also names OUT.tsv LANGUAGE [FILE], numbered TABLE OUT, view TABLE LANGUAGE [FILE] (registry.py) [GREEK_CARRIED.parquet]: build the numbered tree, write it as tables of numbers, check it.
With NODES_FOLDER (the source's fuller files) the heads are mended by them (greek_heads.py), and changes.tsv lists every cell that differs."""
import hashlib
import json
import sys
from pathlib import Path

from . import check, greek, greek_heads, greek_nodes, hebrew, hebrew_nt, hebrew_verses, numbers


def write(tree, out: Path, source: Path, columns_words, columns_nodes, nodes: Path | None = None, changes=None, files="*.xml"):
    out.mkdir(parents=True, exist_ok=False)          # a fresh folder: never write over an earlier build
    for name, rows, cols in (("words", tree.words, columns_words), ("groups", tree.nodes, columns_nodes)):
        with open(out / f"{name}.tsv", "w") as f:
            f.write("\t".join(cols) + "\n")
            f.writelines("\t".join(str(r[c]) for c in cols) + "\n" for r in rows)
    with open(out / "rules.tsv", "w") as f:
        f.write("number\tsource rule\n")
        f.writelines(f"{k}\t{name}\n" for name, k in sorted(tree.rules.items(), key=lambda r: r[1]))
    if changes is not None:
        with open(out / "changes.tsv", "w") as f:
            f.write("\t".join(greek_heads.CHANGE_COLUMNS) + "\n")
            f.writelines("\t".join(str(r[c]) for c in greek_heads.CHANGE_COLUMNS) + "\n" for r in changes)
    (out / "NUMBERS.md").write_text(numbers.markdown())
    report = check.report(tree.words, tree.nodes)
    sums = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.glob(files))}
    meta = {"source": str(source.name), "source files": sums, "report": report,
            "not numbered (source value: places)": {f"{a}: {v[:60]}": n for (a, v), n in sorted(tree.unknown.items(), key=lambda r: -r[1])}}
    if nodes is not None:
        meta["heads from"] = {"folder": nodes.name, "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(nodes.glob("*.xml"))}, "cells changed": len(changes)}
    (out / "build.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    return report


if __name__ == "__main__":
    what, src, dst, *more = sys.argv[1:]
    if what in ("names", "numbered", "view"):
        from . import registry
        if what == "names":                 # names OUT.tsv LANGUAGE [NAMES_FILE_OF_THAT_LANGUAGE]: the names file of a language, every number in it
            registry.write_names(Path(src), dst, Path(more[0]) if more else None)
        elif what == "numbered":            # numbered TABLE.tsv OUT.tsv: the same table with field numbers as its first row
            registry.numbered(Path(src), Path(dst))
        else:                               # view TABLE.tsv LANGUAGE [NAMES_FILE]: the first rows with names in that language
            print(registry.view(Path(src), dst, Path(more[0]) if more else None))
        sys.exit()
    if what == "hebrew" and not more:
        t = hebrew.build(Path(src) / "tf")
        print(json.dumps(write(t, Path(dst), Path(src), hebrew.WORD_COLUMNS, hebrew.NODE_COLUMNS, files="tf/*.tf"), indent=1))
        sys.exit()
    if what == "hebrew-nt-index" and not more:
        print(json.dumps(hebrew_nt.index(src, dst)))
        sys.exit()
    if what == "hebrew-nt" and not more:
        print(json.dumps(hebrew_nt.write(src, dst)))
        sys.exit()
    if what == "hebrew-verses" and len(more) in (1, 2):
        print(json.dumps(hebrew_verses.write(src, dst, *more)))
        sys.exit()
    if what != "greek" or len(more) > 1:
        sys.exit("only: greek SOURCE_FOLDER OUT_FOLDER [NODES_FOLDER], hebrew (or hebrew-nt) SOURCE_FOLDER OUT_FOLDER")
    t = greek.build(src)
    if more:
        changed = greek_heads.mend(t, greek_nodes.sentences(more[0]))
        print(json.dumps(write(t, Path(dst), Path(src), greek.WORD_COLUMNS, greek_heads.NODE_COLUMNS, Path(more[0]), changed), indent=1))
    else:
        print(json.dumps(write(t, Path(dst), Path(src), greek.WORD_COLUMNS, greek.NODE_COLUMNS), indent=1))
