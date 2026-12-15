"""Formal checks, step B: findings as records, and rule sets as queries (local, TBTA line; plan rev 3).

Findings
  SCHEMA below; one row per finding. finding_id is computed from the record's content (never assigned), so the same
  measurement written twice gets the same id. Records are appended as new files (findings/<date>-<id>.parquet), never
  edited; a correction is a new record whose `supersedes` names the old id.
  Required: measure, value, n_sites, edition, check_function, check_version, script, commit, status, and one of rule_key /
  structure_key / cell_key / set_query.
  status: measured | carried | carried-hypothesis (a rb: finding carried to a language without a TBTA project).
  clause_source: macula | tagger | none (the clause source of the features the rule's test used; plan D2).
  value_source: tbta | sources | mixed (research: a spec value from a TBTA project is not independent support).
  Null run (research's d.null): null_pass, null_n, null_p95, null_seeds.

Rule sets
  rule_sets/<name>.toml:
      level = "rule" | "structure"
      [select]  any of: lang = [...], table = [...], active = true, kinds_any = [...], kinds_all = [...],
                rule_key = [...], structure_key = [...], family = [...], action_family = [...], rb = [...]
  run_query(path) -> {"set_query": name, "keys": [...sorted], "result_hash": "rs:<12 hex>", "norm_version", "kinds_version"}.
  The result hash is stored with every record that cites the set; if the keys or kinds change, the hash changes and the
  record no longer matches (flagged, never re-pointed).

    cd <repo> && shoresh/.venv/bin/python -I internal-docs/tbta-line/formal/findings.py query <rule_sets/x.toml>
"""
from __future__ import annotations

import datetime
import hashlib
import json
import sys
import tomllib
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
KEYS = HERE / "out"
FINDINGS = HERE / "findings"
FINDINGS_SCHEMA_VERSION = "rk-findings/1"

SCHEMA = pa.schema([
    ("finding_id", pa.string()), ("schema_version", pa.string()), ("date", pa.string()),
    ("rule_key", pa.string()), ("structure_key", pa.string()), ("cell_key", pa.string()), ("rb", pa.string()),
    ("set_query", pa.string()), ("set_result_hash", pa.string()),
    ("lang", pa.string()), ("edition", pa.string()),
    ("measure", pa.string()), ("value", pa.float64()), ("n_sites", pa.int64()), ("base", pa.float64()), ("base_n", pa.int64()),
    ("base_frame", pa.string()), ("decision", pa.string()), ("decision_function", pa.string()),
    ("null_pass", pa.int64()), ("null_n", pa.int64()), ("null_p95", pa.float64()), ("null_seeds", pa.string()),
    ("spec_version", pa.string()), ("spec_hash", pa.string()), ("expectation_id", pa.string()), ("value_source", pa.string()),
    ("clause_source", pa.string()), ("clause_anchor_split", pa.string()),
    ("check_function", pa.string()), ("check_version", pa.string()), ("script", pa.string()), ("commit", pa.string()),
    ("norm_version", pa.string()), ("kinds_version", pa.string()),
    ("status", pa.string()), ("supersedes", pa.string()), ("note_ref", pa.string()),
])
REQUIRED = ("measure", "value", "n_sites", "edition", "check_function", "check_version", "script", "commit", "status")
STATUS = {"measured", "carried", "carried-hypothesis"}
CLAUSE_SOURCE = {None, "macula", "tagger", "none"}
VALUE_SOURCE = {None, "tbta", "sources", "mixed"}
SITE_SCHEMA = pa.schema([("finding_id", pa.string()), ("edition", pa.string()), ("part_id", pa.string()),
                         ("site_key", pa.string()), ("site_key_kind", pa.string()), ("outcome", pa.string()),
                         ("clause_anchor", pa.string())])


def _manifest():
    return json.loads((KEYS / "manifest.json").read_text(encoding="utf-8"))


def record(**kw):
    """one finding record, checked; finding_id computed from its content"""
    for k in REQUIRED:
        if kw.get(k) is None:
            raise ValueError(f"finding: {k} is required")
    if not any(kw.get(k) for k in ("rule_key", "structure_key", "cell_key", "set_query")):
        raise ValueError("finding: one of rule_key / structure_key / cell_key / set_query is required")
    if kw["status"] not in STATUS or kw.get("clause_source") not in CLAUSE_SOURCE or kw.get("value_source") not in VALUE_SOURCE:
        raise ValueError("finding: status / clause_source / value_source not in their vocabularies")
    if kw.get("set_query") and not kw.get("set_result_hash"):
        raise ValueError("finding: a set_query needs its set_result_hash")
    unknown = set(kw) - set(SCHEMA.names)
    if unknown:
        raise ValueError(f"finding: unknown fields {sorted(unknown)}")
    m = _manifest()
    kw.setdefault("norm_version", m["norm_version"])
    kw.setdefault("kinds_version", m["kinds_version"])
    kw["schema_version"] = FINDINGS_SCHEMA_VERSION
    kw.setdefault("date", datetime.date.today().isoformat())
    content = {k: kw.get(k) for k in SCHEMA.names if k not in ("finding_id", "date")}
    kw["finding_id"] = "f:" + hashlib.sha1(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return {k: kw.get(k) for k in SCHEMA.names}


def append(records, sites=None, where=FINDINGS):
    """write records (and optional site rows) as a new file; existing files are never touched"""
    where.mkdir(parents=True, exist_ok=True)
    tag = hashlib.sha1("".join(r["finding_id"] for r in records).encode()).hexdigest()[:10]
    stem = f"{datetime.date.today().isoformat()}-{tag}"
    p = where / f"{stem}.parquet"
    if p.exists():
        return p                                  # the same records again: nothing new
    pq.write_table(pa.Table.from_pylist(records, schema=SCHEMA), p, compression="zstd")
    if sites:
        pq.write_table(pa.Table.from_pylist(sites, schema=SITE_SCHEMA), where / f"{stem}.sites.parquet", compression="zstd")
    return p


def run_query(path):
    q = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    level = q.get("level", "rule")
    sel = q.get("select", {})
    rules = {r["rule_key"]: r for r in pq.read_table(KEYS / "rule_keys.parquet").to_pylist()}
    rows = list(rules.values()) if level == "rule" else \
        [{**rules[s["rule_key"]], **s} for s in pq.read_table(KEYS / "structure_keys.parquet").to_pylist()]
    key = "rule_key" if level == "rule" else "structure_key"

    def ok(r):
        for f in ("lang", "table", "rule_key", "structure_key", "family", "action_family", "rb"):
            if f in sel and r.get(f) not in sel[f]:
                return False
        if "active" in sel and r["active"] != sel["active"]:
            return False
        ks = set(r.get("kinds") or [])
        if "kinds_any" in sel and not ks & set(sel["kinds_any"]):
            return False
        if "kinds_all" in sel and not set(sel["kinds_all"]) <= ks:
            return False
        return True
    keys = sorted(r[key] for r in rows if ok(r))
    m = _manifest()
    rh = "rs:" + hashlib.sha1(json.dumps([level, keys, m["norm_version"], m["kinds_version"]]).encode()).hexdigest()[:12]
    return {"set_query": Path(path).stem, "level": level, "keys": keys, "n": len(keys), "result_hash": rh,
            "norm_version": m["norm_version"], "kinds_version": m["kinds_version"]}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "query":
        r = run_query(sys.argv[2])
        print(json.dumps({k: (v if k != "keys" else v[:10]) for k, v in r.items()}, ensure_ascii=False))
    else:
        print(__doc__)
