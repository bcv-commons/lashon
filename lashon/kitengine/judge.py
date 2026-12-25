"""An outside judge: a table that says, for a written form, which values some reading of it has. Nothing is learned from it.

The table is a TSV of `form, field, value` (numbers of the registry; one line per value a reading has; a form with a line
`form, 0, 0` is known to the table without values). A row of the tree is judged when the table has the row's form with
some value of the row's field: right when the table has that value for the form. With a second tree, the rows are sorted
into: both the same, they differ, only the first, only the second.
"""
import csv, collections as C
from pathlib import Path

def table(path):
    T = C.defaultdict(lambda: C.defaultdict(set))
    with open(path, encoding="utf-8") as f:
        for l in f:
            p = l.rstrip("\n").split("\t")
            if len(p) >= 3 and p[1].isdigit(): T[p[0]][p[1]].add(p[2])
    return T

def values(tree, fields):
    tree = Path(tree); F = dict(r[:2] for r in csv.reader(open(tree / "forms.tsv", encoding="utf-8"), delimiter="\t")); W = {}; V = C.defaultdict(lambda: C.defaultdict(set))
    for r in csv.DictReader(open(tree / "words.tsv", encoding="utf-8"), delimiter="\t"):
        if r["1"] == r["98"]: W[r["98"]] = F.get(r["67"], "").lower()
        if int(r["64"] or 0) >= 1:
            for f in fields:
                if r.get(f) not in ("", "0", None): V[r["98"]][f].add(r[f])
    return W, V

def main(tree, tab, other=None):
    T = table(tab); fields = sorted({f for d in T.values() for f in d} - {"0"}, key=int)
    W, A = values(tree, fields); B = values(other, fields)[1] if other else {}
    n = C.Counter()
    for w, form in W.items():
        d = T.get(form)
        for f in fields:
            a = A[w][f] if w in A else set(); b = B[w][f] if w in B else set()
            if not a and not b: continue
            kind = "the tree" if not other else "both the same" if a == b else "they differ" if a and b and not (a & b) else "only the first" if not b else "only the second" if not a else "they overlap"
            if d is None or not d.get(f): n[f, kind, "table silent"] += 1; continue
            sa, sb = bool(a & d[f]), bool(b & d[f])
            n[f, kind, ("both right" if sa and sb else "the first right" if sa else "the second right" if sb else "neither") if kind in ("they differ", "they overlap") else ("right" if sa or sb else "wrong")] += 1
    out = {}
    for (f, kind, v), k in sorted(n.items()): out.setdefault(f"field {f}", {}).setdefault(kind, {})[v] = k
    return out
