"""The text weighs a kit's lines. For every line: how often it fires; where its word has a sure link, how often the source word has
the line's values; and how often the verse has a source word with these values, beside the same share for a word taken by lot.
A given line (from a grammar) says what a piece means; this says how far that holds in this text. Nothing is changed in the kit."""
import csv, collections as C
from . import engine, build
SET = engine.SET

def main(kit, tree, out):
    t = engine.Text(tree); S = engine.Source(build.SRC); k = engine.Kit(kit); run = engine.Run(t, k, S).run()
    soft = {str(x) for x in SET["soft_fields"]} | {"60", str(SET["rule_id_field"])}
    known = set()                             # every (field, value) that some source word has: a value the source never has cannot be looked up
    for w in S.w.values(): known.update(w.items())
    def key(vals):                            # what of a row can be looked up on a source word
        v = tuple((f, x) for f, x in vals if f not in soft and (f, x) in known)
        rest = tuple(p for p in v if p[0] != "8")
        return rest or v
    has = lambda g, kv: all(S.w[g].get(f) == x for f, x in kv)
    vcache = {}
    def verse_has(verse, kv):
        if (verse, kv) not in vcache: vcache[verse, kv] = any(has(g, kv) for g in S.byverse.get(tuple(str(int(x)) for x in verse), ()))
        return vcache[verse, kv]
    bycount = C.Counter(u[2] for u in t.units); n_units = len(t.units); lot = {}
    def by_lot(kv):
        if kv not in lot: lot[kv] = sum(n for v, n in bycount.items() if verse_has(v, kv)) / n_units
        return lot[kv]
    c = C.defaultdict(C.Counter); kvs = {}
    for i, d in run.rows.items():
        for (sp, vals), sups in d.items():
            kv = key(vals)
            for rid in {str(x[0]) for x in sups}:
                c[rid]["fires"] += 1
                if not kv: continue
                kvs[rid] = kv; c[rid]["verse"] += verse_has(t.units[i][2], kv)
                gs = [g for g in run.ties.get(i, ()) if run.tsure.get((i, g), 1) >= SET["evidence_link_sureness"]]
                if gs: c[rid]["tied"] += 1; c[rid]["tied, same"] += any(has(g, kv) for g in gs)
                for f, x in kv:               # field by field, among the linked source words that have the field at all
                    hv = [S.w[g][f] for g in gs if f in S.w[g]]
                    if hv: c[rid]["has " + f] += 1; c[rid]["same " + f] += x in hv
    notes = {str(r["id"]): r.get("note", "") for r in k.rules}
    with open(out, "w", encoding="utf-8") as f:
        f.write("line\tfires\tits word has a sure link\tof them: the source word has the values\tshare\tthe verse has a source word with the values\tthe same for a word by lot\tlift\tvalues looked up\tfield by field: same / linked source words that have the field\tnote\n")
        for r in k.rules:
            rid = str(r["id"]); x = c.get(rid, C.Counter()); kv = kvs.get(rid)
            vs = x["verse"] / x["fires"] if x["fires"] and kv else None; bl = by_lot(kv) if kv else None
            f.write("\t".join(str(z) for z in (rid, x["fires"], x["tied"], x["tied, same"], f"{x['tied, same'] / x['tied']:.2f}" if x["tied"] else "", f"{vs:.2f}" if vs is not None else "", f"{bl:.2f}" if bl is not None else "",
                                               f"{vs / bl:.2f}" if bl else "", " ".join(f"{a}={b}" for a, b in kv) if kv else "",
                                               " ".join(f"{a}:{x['same ' + a]}/{x['has ' + a]}" for a, b in kv) if kv else "", notes[rid])) + "\n")
    silent = sum(1 for r in k.rules if not c.get(str(r["id"]), {}).get("fires")); return {"lines": len(k.rules), "never fire": silent, "table": str(out)}
