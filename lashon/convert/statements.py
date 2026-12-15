# SPDX-License-Identifier: MIT
"""Decoded rule tables into testable statements (the converter, version below).

A rule of a generation project says: where these conditions hold, do this. A STATEMENT is the part of "do this" that
shows on the surface of the text, in one of a few templates:

    word      a new word is added            forms = its roots or its literal text
    choice    a target word is chosen        forms = the chosen roots
    affix     a prefix or suffix is added    forms = the morpheme(s), side = prefix | suffix
    replace   a word's form is replaced      forms = the new form(s)

Everything else the converter does NOT read, and says so with one class per rule or structure (below). Nothing is
guessed and nothing is fixed by hand: a rule the converter cannot read is counted as not read.

It works on the decoded format's field names alone (tables, structures, output lines, layers, cells) and holds no
language's forms. It writes `statements.jsonl` (rule content: stays where the caller says, sealed for a sealed project)
and `table.json`, the counts by template and by class of "not read", which is all it shows.

    statements.py RULES_JSON LANG [--out DIR]        counts to table.json in DIR (default: the working folder)

Classes of "not read":
    inactive            the rule is switched off (counted, never converted)
    no_surface_form     structures that only delete, move, copy or set features, or insert a node without a word
    form_by_table       a form given per lexicon entry or by a selection among stored forms: no form in the rule
    sound_rule          a sound or spelling change on the built word or text
    order               a phrase-structure (order) rule
    feature_only        a rule that only sets or collapses features (tense tables, feature rules, styles)
    bookkeeping         tables that are not rules (groups, tags, topics, edit log, relationship and relative tables)
    shape_not_read      a shape this version does not know (its presence is a reason for a new version)
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

VERSION = "lashon-convert/1"
TEMPLATES = ("word", "choice", "affix", "replace")
UNREAD = ("inactive", "no_surface_form", "form_by_table", "sound_rule", "order", "feature_only", "bookkeeping",
          "shape_not_read")
FEATURE_ONLY = {"TenseAspectMood", "FeatureCopying", "FeatureCollapsing", "SpeechStyles"}
BOOKKEEPING = {"Groups", "PhraseStructureTags", "Topics", "RecentlyEdited", "NounNounRelationships", "RelativeClauses"}
SOUND = {"WordMorphophonemic", "FindReplace"}
ORDER = {"PhraseStructure"}
FORM_TABLES = {"Spellout", "PronounSpellout", "Lexical", "AffixHopping", "Clitic"}
SIDES = {"prefix": "prefix", "suffix": "suffix", "infix": "infix", "circumfix": "circumfix"}


def _structures(rule):
    found = rule.get("structures")
    found = found.get("structures") if isinstance(found, dict) else found
    return [s for s in found or [] if isinstance(s, dict)]


def _roots(line):
    return [w["root"] for w in line.get("target_words") or [] if isinstance(w, dict) and w.get("root")]


def structure_statements(structure) -> list[dict]:
    """The surface statements of one structure of a structure rule."""
    out = []
    for line in structure.get("output") or []:
        if not isinstance(line, dict):
            continue
        added = line.get("op") == "insert" or line.get("new")
        roots = _roots(line)
        if added and roots:
            out.append({"template": "word", "forms": roots, "by": "root"})
        elif added and line.get("target_text"):
            out.append({"template": "word", "forms": [line["target_text"]], "by": "text"})
        elif roots and not added and str(line.get("op") or "") != "delete":
            out.append({"template": "choice", "forms": roots, "by": "root"})
    return out


def form_rule_statements(rule) -> tuple[list[dict], str | None]:
    """A spell-out, pronoun or lexical rule: (statements, class of "not read" or None)."""
    kind, change = str(rule.get("rule_type") or ""), str(rule.get("modification") or "")
    body = rule.get("body") or {}
    template = "word" if change == "add word" else "replace" if change.startswith("replace") else "affix"
    side = SIDES.get(change)
    if template == "affix" and side is None:
        return [], "shape_not_read"
    if kind == "morphophonemic":
        return [], "sound_rule"
    if kind.startswith("suppletive") or kind == "form selection":
        return [], "form_by_table"
    if kind == "simple":
        text = (rule.get("morpheme") or {}).get("text")
        if not text:
            return [], "shape_not_read"
        return [{"template": template, "forms": [text], "side": side, "by": "morpheme"}], None
    if kind == "table" or kind.startswith("phrase builder"):
        layers = body.get("layers")
        if not isinstance(layers, list) or not layers:
            return [], "shape_not_read"
        out = []
        for li, layer in enumerate(layers):
            for ci, cell in enumerate(layer.get("cells") or []):
                forms = [f for f in (cell if isinstance(cell, list) else [cell]) if isinstance(f, str) and f.strip()]
                if forms:
                    out.append({"template": template, "forms": forms, "side": side, "by": "cell", "cell": f"L{li}C{ci}"})
        return (out, None) if out else ([], "no_surface_form")
    return [], "shape_not_read"


def convert(tables: dict, lang: str):
    """-> (statements, counts). `tables` = the decoded file's `tables`."""
    statements, counts = [], collections.Counter()
    for name, rules in tables.items():
        table = name.removeprefix("Rules_")
        for rule in rules or []:
            key = f"tbta:{lang}/{table}/{rule.get('id')}"
            if table in BOOKKEEPING:
                counts["bookkeeping"] += 1
            elif "active" in rule and not rule["active"]:
                counts["inactive"] += 1
            elif table in FEATURE_ONLY:
                counts["feature_only"] += 1
            elif table in SOUND:
                counts["sound_rule"] += 1
            elif table in ORDER:
                counts["order"] += 1
            elif table in FORM_TABLES:
                made, unread = form_rule_statements(rule)
                counts[unread or "rules_with_a_statement"] += 1
                statements += [{"rule_key": key, "structure": None, **s} for s in made]
            elif _structures(rule) or "structures" in rule:
                made = [{"rule_key": key, "structure": s.get("n"), **st} for s in _structures(rule)
                        for st in structure_statements(s)]
                counts["rules_with_a_statement" if made else "no_surface_form"] += 1
                statements += made
            else:
                counts["shape_not_read"] += 1
    for s in statements:
        counts["statements_" + s["template"]] += 1
    return statements, counts


ROWS = ("rules", "rules_with_a_statement", *UNREAD, *("statements_" + t for t in TEMPLATES))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Decoded rule tables into testable statements; shows counts only.")
    parser.add_argument("rules_json")
    parser.add_argument("lang")
    parser.add_argument("--out", default=".")
    args = parser.parse_args(argv)
    tables = json.loads(Path(args.rules_json).read_text(encoding="utf-8"))["tables"]
    statements, counts = convert(tables, args.lang)
    counts["rules"] = sum(len(r or []) for r in tables.values())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "statements.jsonl", "w", encoding="utf-8") as f:
        for s in statements:
            f.write(json.dumps({"origin": "tbta", "converter": VERSION, **s}, ensure_ascii=False) + "\n")
    (out / "table.json").write_text(json.dumps({row: {"count": int(counts[row])} for row in ROWS}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
