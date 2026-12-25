"""The fixed tool that answers the catalog's layers from Context Fabric: `python -m lashon.kitengine layers OUT_FOLDER [CATALOG]`.

It runs in an environment that has Context Fabric (the engine itself never imports it); the data's place is said locally
(paths: context_fabric). Per layer it writes NAME.tsv (source word id, then one column per field number) and, in filled.json,
how many words each field got, by value, and which answers had no number. Same data and catalog: the same bytes.
"""
import json, collections as C
from pathlib import Path
from . import sexp

def catalog(path):
    return [x for x, _ in sexp.parse(open(path, encoding="utf-8").read())]

class Asker:
    def __init__(self, api):
        self.F, self.E, self.L, self.S = api.F, api.E, api.L, getattr(api, "S", None); self._inner = {}; self._found = {}; self._ids = None
    def inner(self, w, unit):
        k = (w, unit)
        if k not in self._inner:
            up = self.L.u(w, otype=unit); self._inner[k] = min(up, key=lambda n: len(self.L.d(n, otype="word"))) if up else None
        return self._inner[k]
    def feat(self, n, name):
        if n is None: return None
        if name == "node": return n
        if name == "id":                     # the unit's published id; a node number holds for one version of the data only
            if self._ids is None:
                from . import engine
                self._ids = {}; p = engine.SET["paths"].get("unit_ids")
                if p:                        # a plain table: node, id (made from the published table of unit ids)
                    with open(p, encoding="utf-8") as f:
                        next(f); self._ids = {int(z[0]): z[1] for z in (l.rstrip("\n").split("\t") for l in f) if len(z) > 1 and z[1]}
                self._ver = engine.SET.get("context_fabric_version", "?").replace(" ", "_")
            return self._ids.get(n) or f"{n}@{self._ver}"
        return getattr(self.F, name).v(n)
    def ask(self, w, q, m):
        """The answer for word w; m = the numbers of the answers (None: any answer, as it is)."""
        op = q[0]; keep = set(m) if m else None
        if op == "own": return self.feat(w, q[1])
        if op == "of": return self.feat(self.inner(w, q[1]), q[2])
        if op == "linked":
            where = [y[1:] for y in q[3:] if y[0] == "where"]; got = None
            for x in getattr(self.E, q[1]).f(w) or ():
                h = x if isinstance(x, int) else x[0]
                if any(self.feat(h, c[0]) not in [str(v) for v in c[1:]] for c in where): continue
                v = self.feat(h, q[2])
                if v is not None and (keep is None or str(v) in keep): got = v      # of several linked words the last one that answers
            return got
        if op == "agree":
            a = [self.ask(w, x, m) for x in q[1:]]
            if m: a = [m.get(str(x)) for x in a]      # they agree when their answers have the same NUMBER
            return ("#", a[0]) if m and a[0] is not None and all(x == a[0] for x in a) else a[0] if not m and a[0] is not None and all(x == a[0] for x in a) else None
        if op == "search":
            d = {y[0]: y[1] for y in q[2:]}; key = (q[1], d.get("word", 1))
            if key not in self._found: self._found[key] = {t[d.get("word", 1) - 1] for t in self.S.search(q[1])}
            return d.get("value", 1) if w in self._found[key] else None
        raise ValueError(op)

def main(out, cat=None, data=None):
    from . import engine
    import cfabric
    out = Path(out); out.mkdir(parents=True)
    CF = cfabric.Fabric(locations=data or engine.SET["paths"]["context_fabric"], silent="deep"); api = CF.loadAll(silent="deep"); A = Asker(api); F, L = api.F, api.L
    text = {F.name.v(t): t for t in F.otype.s("text")}; report = {}
    for lay in [x for x in catalog(cat or engine.DATA / "catalog.lisp") if x[0] == "layer"]:
        name = lay[1]; tx = next(y[1] for y in lay[2:] if y[0] == "text"); fields = [y for y in lay[2:] if y[0] == "field"]; rep = report[name] = {}
        maps = [({str(a): b for a, b in next((y[1:] for y in f[4:] if y[0] == "values"), [])} or None) for f in fields]
        with open(out / f"{name}.tsv", "w", encoding="utf-8") as g:
            g.write("1\t" + "\t".join(str(f[1]) for f in fields) + "\n")
            for w in L.d(text[tx], otype="word"):
                row = []
                for f, m in zip(fields, maps):
                    v = A.ask(w, f[3], m); r = rep.setdefault(str(f[1]), {"name": f[2], "words": 0, "by value": C.Counter(), "answers without a number": C.Counter()})
                    if isinstance(v, tuple): v = v[1]      # numbered already
                    elif v is not None and m is not None:
                        if str(v) in m: v = m[str(v)]
                        else: r["answers without a number"][str(v)] += 1; v = None
                    if v is None or v == "": row.append(""); continue
                    row.append(str(v)); r["words"] += 1
                    if m is not None: r["by value"][str(v)] += 1
                if any(row): g.write(str(F.nid.v(w)) + "\t" + "\t".join(row) + "\n")
    json.dump(report, open(out / "filled.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
    return {n: {f: r["words"] for f, r in d.items()} for n, d in report.items()}
