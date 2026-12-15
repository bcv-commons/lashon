# SPDX-License-Identifier: MIT
"""One form for a plan, and the seven guards as refusals.

A plan is a JSON file (schema `lashon-plan/1`):

    id, question (a tag of the ledger), kind (below), statement (what is asked, in words)
    material     list of {name (the ledger's material), text, route, chapters (list of BOOK.chapter, or null = whole),
                 link_source, use: "find" | "confirm" | "whole"}
    program      {files: [{path, sha256}]}, optional: the programs that will read the material
    may_name     optional list: names the programs may contain although guard 1 forbids them, each with its reason
    reading      how a result is read (strict / lenient / ..., in words): fixed here, before the count
    reach        {floor, counted: {cell: units changed}}: counted per route and kind, without the reference
    edits        the declared causes of change (guard 5)
    family       {correction: "holm" | "benjamini_hochberg", alpha, over}: for a plan that tests many candidates
    budget       {language, verses}: held-back verses this plan counts on, debited at registration
    bars         list of {name, bar (a function of lashon.bars), args}; an arg "$a.b" is taken from the count's
                 results, "@name.a" from an earlier bar's answer
    verdicts     {verdict name: [bar answers that must all hold, e.g. "a1" or "holm.members.x"]}
    outcomes     what follows each verdict, in words

Kinds, and whether text is held back (section 5 of the plan of 2026-12-14):
    given_rule          one rule, complete as given: the whole text
    given_rule_filled   a given rule whose form or setting is found in the text: find and confirm parts
    many_given_rules    many given rules at once: the whole text, with a family correction
    sweep               candidates chosen by score: find and confirm parts, family correction, budget
    adoption            a change to links: held-back confirm material, two builds, reach
    recall              a fixed method against an outside check opened afterwards
    description         a count that claims nothing

The guards (each a refusal, with the guard's number in the message):
 1  held-back material is unread: confirm material has no earlier development or count read; the programs name no
    grammar file, TBTA file or sealed path; sealed material only with a sealed registration
 2  the evaluation is fixed first: the plan file's checksum is the ledger's latest version of the plan
 3  one count per plan, at most one revision before it, none after it
 4  reach counted where the change acts, per cell, against the floor; cells under it are not counted
 5  change attribution: every cause of change in the results was declared
 6  structured material: text, route, chapters and link source on every material (the verdict record carries them)
 7  multiplicity: a family correction stated where many candidates are tested; the confirm budget debited
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from lashon import bars as B
from lashon.ledger.ledger import Ledger
from lashon.ledger.ledger import Refused as LedgerRefused

SCHEMA = "lashon-plan/1"
KINDS = {  # kind: (text held back, family needed, reach needed)
    "given_rule": (False, False, False), "given_rule_filled": (True, True, False), "many_given_rules": (False, True, False),
    "sweep": (True, True, False), "adoption": (True, False, True), "recall": (False, False, False),
    "description": (False, False, False),
}
USES = ("find", "confirm", "whole")
FORBIDDEN_NAMES = ("family-internal/grammar", "tbta", "/sealed/")
CORRECTIONS = {"holm": B.holm, "benjamini_hochberg": B.benjamini_hochberg}


class Refused(Exception):
    """A guard refuses; nothing was counted or written."""


def need(condition, guard: int, message: str) -> None:
    if not condition:
        raise Refused(f"guard {guard}: {message}")


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path) -> dict:
    """Read a plan file and check its form (guards 4, 6 and 7 are partly matters of form)."""
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"the plan cannot be read: {error}") from None
    form = lambda condition, message: need(condition, 0, message)
    form(isinstance(plan, dict) and plan.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    for key in ("id", "question", "kind", "statement", "reading"):
        form(isinstance(plan.get(key), str) and plan[key].strip(), f"{key} is missing")
    form(plan["kind"] in KINDS, f"kind must be one of {sorted(KINDS)}")
    held_back, family, reach = KINDS[plan["kind"]]
    material = plan.get("material")
    form(isinstance(material, list) and material, "material is missing")
    for m in material:
        need(isinstance(m, dict) and all(isinstance(m.get(k), str) and m[k].strip()
                                         for k in ("name", "text", "route", "link_source")) and "chapters" in m,
             6, "each material states name, text, route, chapters and link source")
        form(m.get("use") in USES, f"a material's use must be one of {USES}")
        form(m["chapters"] is None or (isinstance(m["chapters"], list) and m["chapters"]), "chapters: a list, or null")
    if held_back:
        find = [m for m in material if m["use"] == "find"]
        confirm = [m for m in material if m["use"] == "confirm"]
        need(confirm and (find or plan["kind"] == "adoption"), 1,
             f"a plan of kind {plan['kind']} holds text back: it needs find and confirm material")
        for c in confirm:
            for f in find:
                if f["text"] == c["text"]:
                    need(f["chapters"] is not None and c["chapters"] is not None
                         and not set(f["chapters"]) & set(c["chapters"]), 1,
                         f"find and confirm chapters of {c['text']} overlap")
        budget = plan.get("budget")
        need(isinstance(budget, dict) and isinstance(budget.get("language"), str)
             and isinstance(budget.get("verses"), int) and budget["verses"] > 0, 7,
             "a plan that counts on held-back verses states its budget: language and verses")
    if family:
        fam = plan.get("family")
        need(isinstance(fam, dict) and fam.get("correction") in CORRECTIONS and isinstance(fam.get("alpha"), float)
             and isinstance(fam.get("over"), str), 7, "the family's correction, alpha and members are stated before the run")
    if reach or "reach" in plan:
        r = plan.get("reach")
        need(isinstance(r, dict) and isinstance(r.get("floor"), int) and isinstance(r.get("counted"), dict)
             and r["counted"] and all(isinstance(n, int) for n in r["counted"].values()), 4,
             "reach is counted per route and kind before registration")
        need(any(n >= r["floor"] for n in r["counted"].values()), 4,
             f"no cell reaches the floor of {r['floor']}: nothing can be counted")
    form(isinstance(plan.get("bars"), list) and isinstance(plan.get("verdicts"), dict) and plan["verdicts"],
         "bars and verdicts are missing")
    names = set()
    for bar in plan["bars"]:
        form(isinstance(bar, dict) and isinstance(bar.get("name"), str) and bar["name"] not in names
             and (hasattr(B, str(bar.get("bar"))) and not str(bar.get("bar")).startswith("_"))
             and isinstance(bar.get("args"), dict), "each bar: a name of its own, a function of lashon.bars, args")
        names.add(bar["name"])
    for name, wanted in plan["verdicts"].items():
        form(isinstance(wanted, list) and wanted and all(str(w).split(".")[0] in names for w in wanted),
             f"verdict {name}: a list of bar answers")
    form(isinstance(plan.get("outcomes"), dict) and set(plan["outcomes"]) >= set(plan["verdicts"]),
         "what follows each verdict is stated before the count")
    return plan


def countable(plan: dict) -> list[str]:
    """Guard 4: the cells that reach the floor. Cells under it are not counted."""
    reach = plan.get("reach")
    return [] if not reach else sorted(cell for cell, n in reach["counted"].items() if n >= reach["floor"])


def register(ledger: Ledger, path) -> str:
    """Enter this version of the plan in the ledger (guard 2), under guard 3, and debit its budget (guard 7)."""
    plan = load(path)
    versions = ledger.plan_versions(plan["id"])
    need(not ledger.verdicts(plan["id"]), 3, "the plan has been counted: a change is a new plan")
    need(len(versions) < 2, 3, "one revision at most before a count: this would be the second")
    digest = sha256(path)
    need(all(v["sha256"] != digest for v in versions), 3, "this version is registered already")
    need(plan["question"] in ledger.tags(), 1, f"unknown question tag: {plan['question']}")
    known = ledger.materials()
    for m in plan["material"]:
        need(m["name"] in known, 1, f"unknown material: {m['name']}")
    budget = plan.get("budget")
    if budget and not versions:
        try:
            ledger.debit(budget["language"], plan["id"], budget["verses"])
        except LedgerRefused as refusal:
            raise Refused(f"guard 7: {refusal}") from None
    ledger.add_plan_version(plan["id"], digest, "revision" if versions else "first version")
    return digest


def before_count(ledger: Ledger, path, root=".", sealed_registration: str | None = None) -> dict:
    """Every check that must hold before the count. Returns the plan."""
    plan = load(path)
    versions = ledger.plan_versions(plan["id"])
    need(versions and versions[-1]["sha256"] == sha256(path), 2,
         "the plan file's checksum is not the ledger's latest version of the plan")
    need(not ledger.verdicts(plan["id"]), 3, "the plan has been counted once already")
    allowed = {entry["name"] for entry in plan.get("may_name", []) if entry.get("reason")}
    for entry in (plan.get("program") or {}).get("files", []):
        file = Path(root) / entry["path"]
        need(file.is_file() and sha256(file) == entry["sha256"], 2, f"a program changed since the plan: {entry['path']}")
        text = file.read_text(encoding="utf-8", errors="replace").lower()
        for name in FORBIDDEN_NAMES:
            need(name in allowed or name not in text, 1,
                 f"{entry['path']} names '{name}': the method may not name grammar files, TBTA files or sealed paths")
    known = ledger.materials()
    for m in plan["material"]:
        state = known[m["name"]]["state"]
        need(state != "closed", 1, f"closed material is never read: {m['name']}")
        need(state != "sealed" or sealed_registration, 1, f"sealed material needs a sealed registration: {m['name']}")
        if m["use"] == "confirm":
            earlier = [e for e in ledger.reads(m["name"], m["chapters"])
                       if e["kind"] in ("development", "count") and e.get("plan") != plan["id"]]
            need(not earlier, 1, f"held-back material was read before: {m['name']} "
                                 f"({len(earlier)} reads, first for '{earlier[0]['question']}')" if earlier else "")
    return plan


def attribution(changed_by_cause: dict, declared) -> dict:
    """Guard 5: every cause of change found in the outputs was declared in the plan."""
    undeclared = sorted(cause for cause, n in changed_by_cause.items() if n and cause not in set(declared))
    return {"bar": "attribution", "declared": sorted(declared), "undeclared": undeclared, "holds": not undeclared}


def _take(path: str, results: dict, answers: dict):
    source = results if path.startswith("$") else answers
    for step in path[1:].split("."):
        if not isinstance(source, dict) or step not in source:
            raise Refused(f"the count's results lack '{path}'")
        source = source[step]
    return source


def _resolve(value, results, answers):
    if isinstance(value, str) and value[:1] in "$@":
        return _take(value, results, answers)
    if isinstance(value, dict):
        return {k: _resolve(v, results, answers) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, results, answers) for v in value]
    return value


def verdicts(plan: dict, results: dict) -> dict:
    """The bars' answers on a count's recorded results, and the plan's verdicts from them."""
    answers: dict = {}
    for bar in plan["bars"]:
        answers[bar["name"]] = getattr(B, bar["bar"])(**_resolve(bar["args"], results, answers))
    if "changed_by_cause" in results:
        answers["attribution"] = attribution(results["changed_by_cause"], plan.get("edits", []))
    out = {}
    for name, wanted in plan["verdicts"].items():
        holds = [bool(_take("@" + w + ("" if w.endswith(".holds") else ".holds"), results, answers)) for w in wanted]
        out[name] = all(holds) and answers.get("attribution", {"holds": True})["holds"]
    return {"bars": answers, "verdicts": out}


def record_count(ledger: Ledger, path, results: dict, by: str, when: str, root=".",
                 sealed_registration: str | None = None) -> dict:
    """The one count of a plan: guards, verdicts, the reads and the verdict record into the ledger."""
    plan = before_count(ledger, path, root, sealed_registration)
    answer = verdicts(plan, results)
    need(answer["bars"].get("attribution", {"holds": True})["holds"], 5,
         f"undeclared causes of change: {answer['bars'].get('attribution', {}).get('undeclared')}")
    known = ledger.materials()
    for m in plan["material"]:
        ledger.add_read(m["name"], plan["question"], by, when, kind="count", chapters=m["chapters"], plan=plan["id"],
                        sealed_run=sealed_registration if known[m["name"]]["state"] == "sealed" else None)
    record = {"plan_sha256": sha256(path), "kind": plan["kind"], "reading": plan["reading"],
              "material": [{k: m[k] for k in ("name", "text", "route", "chapters", "link_source", "use")}
                           for m in plan["material"]],
              "countable": countable(plan), "bars": answer["bars"], "verdicts": answer["verdicts"],
              "outcomes": {name: plan["outcomes"][name] for name in answer["verdicts"]}}
    ledger.add_verdict(plan["id"], record)
    return record
