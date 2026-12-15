"""Formal checks, step A (plan: internal-docs/formal-checks-plan-2026-12-04.md, rev 3): computed keys for TBTA's rules.
Local, TBTA line: keys, hashes and codes only; no rule names, comments or English values are written out.

    cd <repo> && shoresh/.venv/bin/python -I internal-docs/tbta-line/formal/rule_keys.py --out internal-docs/tbta-line/formal/out

Keys (nobody assigns them; this script computes them from the rules files):
  rule_key       tbta:<lang>/<table>/<id>            where the rule is (table without the Rules_ prefix)
  rb             rb:<12 hex>  sha1 of [table, normalised body]   what the rule is: equal bodies across languages / versions
  structure_key  <rule_key>#s<n>                      n = the structure's own `n` (as `structure` in the occasions); the
                 condition structures of Spellout / PronounSpellout rules have no n: their position in the list (as condtables' si)
  sb             sb:<12 hex>  sha1 of the normalised structure (no table: one structure, one key, wherever it stands);
                 each structure also gets its own kinds (a rule's kinds = the union of its structures' and its table's)
  cell_key       <rule_key>#L<l>C<c>                   a column of a layer of a table / phrase-builder rule
Normaliser NORM_VERSION (see normalise()): drops, at any depth, what does not change what a rule does or only names it in
English: comment, name, group, references, n, values, to_values, group_number, cell_comments, time; a column's label;
at the top level also id and active (active is its own column). Feature names stay, layout positions (`pos`) go, so a body
hashes the same in projects whose feature layout differs. Keys are sorted (canonical JSON). Rules_RecentlyEdited is skipped
(an edit log, not rules).
Kinds: rule_kinds.KINDS (predicates on the normalised rule; tested in test_rule_kinds.py).
Families: p57/families/out/rule_families.parquet joined on (lang, table, rule_id); its build is part of the normaliser
version (its file hash goes into the manifest).
Out: rule_keys.parquet, structure_keys.parquet, cell_keys.parquet, kind_counts.tsv, manifest.json.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rule_kinds as K  # noqa: E402

RULES = Path.home() / "dev/make-tanakh-research/private/tbta/rules-decoding"
PROJ_JSON = {"ind": RULES / "Indonesian.rules.json", "swh": RULES / "Swahili.rules.json", "tgl": RULES / "Tagalog.rules.json"}
FAMILIES = HERE.parent / "p57/families/out/rule_families.parquet"
NORM_VERSION = "rk-norm/1"
DROP = {"comment", "name", "group", "references", "n", "values", "to_values", "group_number", "cell_comments", "time", "pos"}
TOP_DROP = {"id", "active"}
SKIP_TABLES = {"Rules_RecentlyEdited"}


def normalise(x, top=False):
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k in DROP or (top and k in TOP_DROP):
                continue
            if k == "label" and "when" in x:          # a column's label (an English name of the column)
                continue
            out[k] = normalise(v)
        return out
    if isinstance(x, list):
        return [normalise(v) for v in x]
    return x


def h(obj, prefix):
    s = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return f"{prefix}:{hashlib.sha1(s.encode('utf-8')).hexdigest()[:12]}"


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def structures_of(r):
    s = r.get("structures")
    s = s.get("structures") if isinstance(s, dict) else s
    return [x for x in (s or []) if isinstance(x, dict)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    fam = {(r["lang"], r["table"], r["rule_id"]): r for r in pq.read_table(FAMILIES).to_pylist()}
    rules, structs, cells = [], [], []
    for lang, path in PROJ_JSON.items():
        d = json.load(open(path, encoding="utf-8"))
        for tfull, rs in d["tables"].items():
            if tfull in SKIP_TABLES:
                continue
            table = tfull.removeprefix("Rules_")
            for r in rs:
                if not isinstance(r, dict) or "id" not in r:
                    continue
                rk = f"tbta:{lang}/{table}/{r['id']}"
                body = normalise(r, top=True)
                kinds = K.kinds_of(table, body)
                f = fam.get((lang, table, r["id"])) or {}
                sts = structures_of(r)
                rules.append({"rule_key": rk, "lang": lang, "table": table, "rule_id": r["id"], "active": bool(r.get("active")),
                              "category": None if r.get("category") is None else str(r.get("category")), "rb": h([table, body], "rb"), "n_structures": len(sts),
                              "kinds": kinds, "label": "·".join([table, str(r.get("category") or "-"), "+".join(kinds) or "-"]),
                              "family": f.get("family"), "cond_family": f.get("cond_family"), "near_family": f.get("near_family"),
                              "action_family": f.get("action_family")})
                for si, st in enumerate(sts):
                    ns = normalise(st)
                    n_ = st.get("n") if st.get("n") is not None else si     # condition structures have no n: their position
                    structs.append({"structure_key": f"{rk}#s{n_}", "rule_key": rk, "n": n_, "n_is_position": st.get("n") is None,
                                    "sb": h(ns, "sb"), "kinds": K.kinds_of(table, {**{k: v for k, v in body.items() if k != "structures"},
                                                                                     "structures": [ns]})})
                for li, layer in enumerate((r.get("body") or {}).get("layers") or []):
                    for ci, col in enumerate(layer.get("columns") or []):
                        cells.append({"cell_key": f"{rk}#L{li}C{ci}", "rule_key": rk, "layer": li, "column": ci,
                                      "cb": h(normalise(col), "cb")})
    assert len({r["rule_key"] for r in rules}) == len(rules), "rule_key not unique"
    assert len({s["structure_key"] for s in structs}) == len(structs), "structure_key not unique"
    pq.write_table(pa.Table.from_pylist(rules), a.out / "rule_keys.parquet", compression="zstd")
    pq.write_table(pa.Table.from_pylist(structs), a.out / "structure_keys.parquet", compression="zstd")
    pq.write_table(pa.Table.from_pylist(cells), a.out / "cell_keys.parquet", compression="zstd")
    kc = collections.Counter()
    for r in rules:
        for k in r["kinds"] or ["-"]:
            kc[(r["lang"], k, r["active"])] += 1
    with open(a.out / "kind_counts.tsv", "w", encoding="utf-8") as f:
        f.write("lang\tkind\tactive\trules\n")
        for (l_, k, act), n in sorted(kc.items()):
            f.write(f"{l_}\t{k}\t{act}\t{n}\n")
    act = [r for r in rules if r["active"]]
    byrb = collections.defaultdict(set)
    for r in act:
        byrb[r["rb"]].add(r["lang"])
    sbl = collections.defaultdict(set)
    rk_active = {r["rule_key"] for r in act}
    for s in structs:
        if s["rule_key"] in rk_active:
            sbl[s["sb"]].add(s["rule_key"])
    man = {"norm_version": NORM_VERSION, "kinds_version": K.KINDS_VERSION,
           "rules_files": {l_: {"path": str(p), "sha256": sha256(p)} for l_, p in PROJ_JSON.items()},
           "families_file": {"path": str(FAMILIES), "sha256": sha256(FAMILIES)},
           "rules": len(rules), "active_rules": len(act), "structures": len(structs), "cells": len(cells),
           "active_distinct_rb": len(byrb), "active_rb_in_2plus_langs": sum(1 for v in byrb.values() if len(v) > 1),
           "active_distinct_sb": len(sbl), "active_sb_in_2plus_rules": sum(1 for v in sbl.values() if len(v) > 1)}
    (a.out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in man.items() if k not in ("rules_files", "families_file")}))


if __name__ == "__main__":
    main()
