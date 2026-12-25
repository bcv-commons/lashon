"""The English names of fields and values, for the one comment line above a kit line. Without the table the numbers stand."""
import csv
from pathlib import Path
from . import engine

NAMES = {}
def load_names():
    tbl = {}; base = engine.SET["paths"].get("numbers")
    if base and (Path(base) / "fields.tsv").exists():
        for r in csv.reader(open(Path(base) / "fields.tsv", encoding="utf-8"), delimiter="\t"):
            if r and r[0].isdigit() and len(r) > 1 and r[1].isdigit(): tbl[r[0]] = r[1]
        for r in csv.reader(open(Path(base) / "names.en.tsv", encoding="utf-8"), delimiter="\t"):
            if len(r) >= 4: NAMES[r[0], r[1], r[2]] = r[3]
    for r in csv.reader(open(engine.DATA / "local_names.tsv", encoding="utf-8"), delimiter="\t"):
        if len(r) >= 4: NAMES[r[0], r[1], r[2]] = r[3]
    return tbl
def say(vals, tbl):
    out = []
    for f, v in vals:
        if f == "97": continue
        fn = NAMES.get(("field", "0", f)) or f"field {f}"
        vn = NAMES.get(("value", tbl.get(f, ""), v), v)
        out.append(f"{fn} = {vn}")
    return ", ".join(out) or "placed"
