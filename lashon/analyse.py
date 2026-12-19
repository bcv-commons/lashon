# SPDX-License-Identifier: MIT
"""One command for one language: learn, write the grammar, take the account, and say it all in one report.

What is the same for every language (where the source lies, which chapters stay out, the ledger) comes from a source file; the
settings are fixed here. Every part is kept in the folder and not made twice, so that a stopped analysis goes on.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
from pathlib import Path

from .loop import __main__ as loop, model as M, patterns, real, why

NEEDED = ("name", "trees", "spine", "pairs", "split", "ledger", "tag", "books", "unread")
FROM_SOURCE = (*NEEDED, "aligner", "alike", "alike_native", "links")
SETTINGS = {"starts": 1, "company": True, "joined": True, "max_rounds": 600}
STEPS = (("learning the words", "result.json", loop.real), ("the grammar", "grammar.txt", loop.grammar), ("the account", "account.json", loop.account), ("words written onto others", "pieces.json", loop.pieces))
KINDS = {"S": "the subject", "O": "the object", "I": "the receiver", "A": "a circumstance", "N": "a noun without a verb", "G": "an owner", "J": "a describing word",
         "P": "a pronoun that owns", "W": "a verb form without a person", "c": "a small word"}
PERSONS = {"1s": "I", "2s": "you (one)", "3s": "he, she, it", "1p": "we", "2p": "you (many)", "3p": "they"}


def source_file(given=None) -> Path:
    path = Path(given or os.environ.get("LASHON_SOURCE") or "local/source.yaml")
    if not path.is_file():
        raise SystemExit(f"no source file at {path}: it says where the analysed source lies (--source FILE)")
    return path


def configuration(text, name, out, source: dict, marks=None, rounds=None) -> dict:
    if not re.fullmatch(r"[\w-]+", name):
        raise SystemExit("the name: letters, digits, - and _ only")
    missing = [k for k in NEEDED if not source.get(k)]
    if missing:
        raise SystemExit(f"the source file does not say: {', '.join(missing)}")
    text = Path(text).resolve()
    if not any(text.glob("*-*.json")):
        raise SystemExit(f"no books found in {text} (files like 41-MAT.json)")
    config = {k: source[k] for k in FROM_SOURCE if k in source}
    config |= {"folder": str((Path(out) / name).resolve()), "text": str(text), "material": f"text/{text.name.removeprefix('usj-')}", "part": "whole", "names": True,
               "settings": {**SETTINGS, **({"max_rounds": rounds} if rounds else {})}}
    if source.get("aligner"):
        config |= {"first": ["split"], "guess": True}
    if marks:
        config["marks"] = marks
    return config


def run(text, name, *, out="analyses", source=None, marks=None, rounds=None) -> str:
    """Everything, in order; returns where the report is."""
    import yaml
    config = configuration(text, name, out, yaml.safe_load(source_file(source).read_text(encoding="utf-8")), marks, rounds)
    folder = Path(config["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    where = folder / "config.yaml"
    if where.exists():
        if yaml.safe_load(where.read_text(encoding="utf-8")) != config:
            raise SystemExit(f"{folder} holds an analysis with other settings: take another name")
    else:
        where.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    for step, (title, result, make) in enumerate(STEPS, 1):
        print(f"step {step} of {len(STEPS) + 1}: {title}{' (done before)' if (folder / result).exists() else ''}", flush=True)
        if not (folder / result).exists():
            if step == 1:
                print(f"  a whole text takes some five to ten minutes, longer on a busy computer; how it goes: {folder / 'run.log'}", flush=True)
            with open(folder / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
                make(where)
    print(f"step {len(STEPS) + 1} of {len(STEPS) + 1}: the report", flush=True)
    with contextlib.redirect_stdout(io.StringIO()):
        verses, _ = real.load(config, real.__file__)
    report = folder / "report.md"
    report.write_text(write(name, folder, verses, lemmas(config)), encoding="utf-8")
    return str(report)


def lemmas(config) -> dict:
    import sqlite3
    db = sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True)
    return {x: lemma for x, lemma, _ in db.execute("select lexeme, lemma, count(*) as n from spine_words where lemma is not null group by lexeme, lemma order by n, lemma")}     # the commonest is the last one


def most(t: dict, few: int) -> list:
    return sorted(t.items(), key=lambda kv: (-kv[1], kv[0]))[:few]


def placed(verses, state) -> list:
    """For each verse {source place: text place}, as the finished kit reads it."""
    base, prices = M.Base(verses), M.Prices(state, seen=M.occurrences(verses))
    return [{k[0]: n for n, k in enumerate(M.encode(v, prices, base)[1]) if isinstance(k, tuple)} for v in verses]


def write(name, folder, verses, lemma: dict) -> str:
    """The report, from the parts in the folder."""
    load = lambda f: json.loads((folder / f).read_text(encoding="utf-8"))
    results, account = load("result.json")["results"], load("account.json")
    true, twin = results["start 0"], results.get("mixed up")
    state, out = true["state"], account["left out"]
    share = lambda a, what, k: a[what].get(k, 0)
    lines = [f"# {name}: what the programs found", "",
             "Made by programs alone from the text and its analysed source. Nobody has checked it; every item is a finding to be looked at, not a fact.", "",
             "## How far it got", "",
             f"Measured on {load('result.json')['left out']} verses that were never read for learning; beside it a copy of the text with its verses mixed up, which should give next to nothing.", "",
             "| | this text | mixed up |", "|---|---|---|",
             f"| unread text told more shortly by | {true['unread text']['saved']:.1%} | {twin['unread text']['saved']:.1%} |" if twin else f"| unread text told more shortly by | {true['unread text']['saved']:.1%} | - |",
             f"| letters of the text explained | {1 - share(out, 'letters, shares', 'open') - share(out, 'letters, shares', 'piece'):.0%} | {1 - share(account['mixed up'], 'letters, shares', 'open') - share(account['mixed up'], 'letters, shares', 'piece'):.0%} |",
             f"| source words found in the text | {share(out, 'source words, shares', 'linked'):.0%} | {share(account['mixed up'], 'source words, shares', 'linked'):.0%} |",
             f"| clauses with nothing left open | {out['clauses closed, share']:.1%} | {account['mixed up']['clauses closed, share']:.1%} |", "",
             "## Order of the sentence", "", "| | stands | how often | word between |", "|---|---|---|---|"]
    for kind, c in sorted(patterns.count(verses, {}, placed(verses, state))["kinds"].items()):
        p = patterns.pattern(c)
        if p["seen"] >= 50:
            head = {"owner": "what it owns", "describing": "its noun"}.get(kind, "the verb")
            side = f"{p['side']} {head}" if p["share"] >= .65 else f"on either side of {head}"
            lines.append(f"| {kind} | {side} | {p['share']:.0%} of {p['seen']} | {p['between'] or ''} |")
    lines += ["", "## Small words", ""]
    if state["linkers"]:
        lines.append("Between a noun and its owner (\"of\"): " + ", ".join(f"{w} ({n})" for w, n in most(state["linkers"], 12)))
    if not state["linkers"] and not state.get("company"):
        lines.append("None found that pay for themselves.")
    for k, t in sorted((state.get("company") or {}).items(), key=lambda kv: -sum(kv[1].values()))[:14]:
        kind = KINDS.get(k) or f"a verb with \"{PERSONS.get(k.rstrip('!'), k)}\"" + (", as a command" if k.endswith("!") else "")
        lines += ["", f"Right after {kind}, with no source word behind it: " + ", ".join(f"{w} ({n})" for w, n in most(t, 8))]
    if state.get("joined"):
        lines += ["", "## Written onto another word", "", "| source word | piece (uses) |", "|---|---|"]
        for x, t in sorted(state["joined"].items(), key=lambda kv: (-sum(n for p, n in kv[1].items() if p), kv[0])):
            lines.append(f"| {lemma.get(x, x)} | " + ", ".join(f"{p.partition(':')[2] + '-' if p.startswith('front') else '-' + p.partition(':')[2]} ({n})" for p, n in most({p: n for p, n in t.items() if p}, 6)) + " |")
    if (folder / "pieces.json").exists():
        said = {why.STEMS: "the stems in the kit hold these letters already", why.DIFFER: "the source word is often there without them", why.SELDOM: "too few words show it", why.LITTLE: "it would gain too little", why.OPEN: "would pay, but was not tried"}
        rows = [r for r in load("pieces.json") if not r["in the kit"]]
        if rows:
            lines += ["", "Looked at and not kept:", "", "| source word | letters | beside it | elsewhere | why not |", "|---|---|---|---|---|"]
            for r in rows:
                side, letters = M.piece_of(r["piece"])
                lines.append(f"| {lemma.get(r['lexeme'], r['lexeme'])} | {letters + '-' if side == 'front' else '-' + letters} | {r['beside']:.0%} | {r['elsewhere']:.0%} | {'; '.join(said[k] for k in r['reasons'])} |")
    lines += ["", "## Beginnings and endings of verbs, by person", "", "| | beginnings | endings |", "|---|---|---|"]
    for cell, said in PERSONS.items():
        show = lambda side: ", ".join(f"{e} ({n})" for e, n in most({e: n for e, n in state["edges"].get(f"{side}|{cell}", {}).items() if e}, 5))
        lines.append(f"| {said} | {show('front')} | {show('end')} |")
    lines += ["", "## The surest words", "", "| source word | in this language (uses) |", "|---|---|"]
    for x, t in sorted(state["rows"].items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))[:60]:
        lines.append(f"| {lemma.get(x, x)} | {', '.join(f'{s} ({n})' for s, n in most(t, 4))} |")
    lines += ["", "## Not said as a word of its own", "", ", ".join(lemma.get(x, x) for x in out["silent lexemes"]) or "nothing found", "",
              "## What is still open", "",
              "In the text: " + ", ".join(f"{w} ({n})" for w, n in account["read"]["open words, commonest"][:20]), "",
              "In the source: " + ", ".join(f"{lemma.get(x, x)} ({n})" for x, n in account["read"]["gaps by lexeme, commonest"][:20]), "",
              "## More", "", "- `grammar.txt`: kinds of nouns, rules of agreement, and how often they choose the right form",
              "- `result.json`: the whole kit and its measurements", "- `clauses.tsv`: the account clause by clause", ""]
    return "\n".join(lines)
