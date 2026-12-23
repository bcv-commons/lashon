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
import shutil
from pathlib import Path

from .loop import __main__ as loop, glass, kitfile, model as M, patterns, persons, real, run as rounds_, wheel, why

NEEDED = ("name", "trees", "spine", "pairs", "split", "ledger", "tag", "books", "unread")
FROM_SOURCE = (*NEEDED, "aligner", "alike", "alike_native", "links", "layers")
TANAKH, GLASS, AGAIN, WHEEL, INSIDE, BESIDE, ROWS, PHRASE = "tanakh", "glass", "again", "wheel", "inside", "beside", "rows", "phrase"         # the folders of the later stages
TURNS, LEAST = 6, .001         # the wheel (loop/wheel.py) turns at most so often, and stops where a turn makes the own text shorter by less than this
LISTED, TOLD = True, True       # what the source file may say otherwise (listed: each word form pays for its letters while learning; told: the tense beside the verb)
SETTINGS = {"starts": 1, "company": True, "joined": True, "max_rounds": 600}
STEPS = (("learning the words", "result.json", loop.real), ("the grammar", "grammar.txt", loop.grammar), ("the account", "account.json", loop.account), ("words written onto others", "pieces.json", loop.pieces), ("the kit", "kit.yaml", kitfile.of_run))
KINDS = {"S": "the subject", "O": "the object", "I": "the receiver", "A": "a circumstance", "N": "a noun without a verb", "G": "an owner", "J": "a describing word",
         "P": "a pronoun that owns", "W": "a verb form without a person", "c": "a small word"}
PERSONS = {"1s": "I", "2s": "you (one)", "3s": "he, she, it", "1p": "we", "2p": "you (many)", "3p": "they"}


def source_file(given=None) -> Path:
    path = Path(given or os.environ.get("LASHON_SOURCE") or "local/source.yaml")
    if not path.is_file():
        raise SystemExit(f"no source file at {path}: it says where the analysed source lies (--source FILE)")
    return path


def configuration(text, name, out, source: dict, marks=None, rounds=None, cut=None) -> dict:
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
               "settings": {**SETTINGS, **({"listed": True} if source.get("listed", LISTED) else {}), **({"max_rounds": rounds} if rounds else {})}}
    if source.get("aligner"):
        config |= {"first": ["split"], "guess": True}
        if cut:      # a cut made elsewhere (by a tokenizer): the aligner of the first guess sees its stems; the other starts keep the split of split.py
            config["first"] = [f"cut:{Path(cut).resolve()}"]
    if marks:
        config["marks"] = marks
    return config


def run(text, name, *, out="analyses", source=None, marks=None, rounds=None, phrases=True, cut=None) -> str:
    """Everything, in order; returns where the report is."""
    import yaml
    source_says = yaml.safe_load(source_file(source).read_text(encoding="utf-8"))
    config = configuration(text, name, out, source_says, marks, rounds, cut)
    folder = Path(config["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    where = folder / "config.yaml"
    if where.exists():
        if yaml.safe_load(where.read_text(encoding="utf-8")) != config:
            raise SystemExit(f"{folder} holds an analysis with other settings: take another name")
    else:
        where.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    home = folder                       # where the report and the kit are put, whichever stage is kept
    if source_says.get("apart", True) and not config.get("marks"):
        config, folder, where = apart_stage(config, folder, where)
    top, silent = folder, source_says.get("silent", list(persons.KINDS))        # an empty list in the source file: none
    for step, (title, result, make) in enumerate(STEPS, 1):
        if step == 2 and source_says.get("glasses"):
            config, folder, where = glass_stage(config, folder, where, source_says["glasses"])
        if step == 2 and silent:
            config, folder, where = second_stage(config, folder, where, silent)
        if step == 2 and source_says.get("tanakh"):
            config, folder, where = tanakh_stage(config, folder, where, source_says["tanakh"])
        if step == 2 and config.get("aligner") and source_says.get("wheel", True):
            config, folder, where = wheel_stage(config, folder, where)
        if step == 2 and phrases:       # on for all seven test languages (the owner, 2026-12-21); false finds counted only in clauses where a word of the text is found
            config, folder, where = learn_on(config, folder, where, PHRASE, "one source word said by several words of the language", {}, {"phrase": True})
        if step == 2 and source_says.get("told", TOLD):
            config, folder, where = learn_on(config, folder, where, BESIDE, "beginnings and endings chosen by the tense of the verb", {"told": True})
        if step == 2 and source_says.get("chain", True):
            config, folder, where = third_stage(config, folder, where)
        print(f"step {step} of {len(STEPS) + 1}: {title}{' (done before)' if (folder / result).exists() else ''}", flush=True)
        if not (folder / result).exists():
            if step == 1:
                print(f"  a whole text takes some five to ten minutes, longer on a busy computer; how it goes: {folder / 'run.log'}", flush=True)
            with open(folder / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
                make(where)
    print(f"step {len(STEPS) + 1} of {len(STEPS) + 1}: the report", flush=True)
    with contextlib.redirect_stdout(io.StringIO()):
        verses, _ = real.load(config, real.__file__)
    report = home / "report.md"
    report.write_text(write(name, folder, verses, lemmas(config), json.loads((top / "result.json").read_text(encoding="utf-8"))["results"].get("mixed up")), encoding="utf-8")
    if folder != home:
        for part in ("kit.yaml", "kit.md"):
            shutil.copyfile(folder / part, home / part)
    return str(report)


def tanakh_stage(config, folder: Path, where: Path, says: dict) -> tuple:
    """The language's books of the Tanakh as more text, with the Hebrew behind them. With more text the room it takes cannot be compared, so this stage is always
    kept where there are such books: learned beforehand on four languages (Genesis: shorter unread New Testament in 16 of 16 runs)."""
    says = {**says, **{k: str(Path(says[k]).resolve()) for k in ("table", "left")}}
    if not real.tanakh_chapters({**config, "tanakh": says}):
        return config, folder, where
    return learn_on(config, folder, where, TANAKH, "the language's own books of the Tanakh beside the New Testament", {"tanakh": says}, always=True)


def glass_stage(config, folder: Path, where: Path, tables: dict) -> tuple:
    """Kits of the same text learned from zero through other translations of it ({name: table}, loop/glass.py); what all of them have and this kit has not is offered to it."""
    import yaml
    kits, state = {}, lambda f: json.loads((f / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["state"]
    for name, table in sorted(tables.items()):
        at = folder / f"{GLASS}-{name}"
        if not (at / "result.json").exists():
            print(f"  the same text through {name}: learning from the beginning", flush=True)
            at.mkdir(exist_ok=True)
            own = {k: v for k, v in config.items() if k not in ("habits", "alike", "alike_native", "links", "layers", "tanakh")} | {"folder": str(at), "glass": {"table": str(Path(table).resolve())}, "settings": {**config["settings"], "twin": False}}
            (at / "config.yaml").write_text(yaml.safe_dump(own, allow_unicode=True, sort_keys=False), encoding="utf-8")
            with open(at / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
                loop.real(at / "config.yaml")
        kits[str(Path(table).resolve())] = state(at)
    start = folder / f"{GLASS}-start.json"
    if not start.exists():
        saved = json.loads((folder / "start-0" / "state.json").read_text(encoding="utf-8"))
        offers = glass.proposals(saved["best"]["state"], kits)
        saved["best"]["state"] = rounds_.changed(saved["best"]["state"], offers)
        start.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        print(f"  {len(offers)} proposals from {len(kits)} other translations", flush=True)
    return learn_on(config, folder, where, GLASS, "what other translations of the same text propose", {}, start=start)


def wheel_stage(config, folder: Path, where: Path) -> tuple:
    """Kit, aligner and cutter in turn (loop/wheel.py), each turn learned on from the one before, until the language's own text gains too little."""
    size = lambda f: json.loads((f / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["bits"]["total"]
    for k in range(TURNS + 1):
        name, start, old, before = f"{WHEEL}-{k}" if k else AGAIN, folder / (f"{WHEEL}-{k}-start.json" if k else f"{AGAIN}-start.json"), folder, size(folder)
        if not start.exists():
            with contextlib.redirect_stdout(io.StringIO()):
                verses, _ = real.load(config, real.__file__)
                bare, _ = real.load({a: b for a, b in config.items() if a not in ("silent", "told")}, real.__file__)
            saved = json.loads((folder / "start-0" / "state.json").read_text(encoding="utf-8"))
            now = saved["best"]["state"]
            saved["best"]["state"], n = wheel.turn(verses, bare, now, config["aligner"], folder / f"{name}-aligner") if k else wheel.again(bare, now, folder / "first" / "start-0-split")
            start.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
            print(f"  {n} pairs offered that the kit does not have", flush=True)
        config, folder, where = learn_on(config, folder, where, name, f"turn {k} of the wheel: the aligner reads the text as the kit cuts it" if k else "the first guess once more", {}, start=start)
        if k and (folder == old or size(folder) > before * (1 - LEAST)):
            break
    return config, folder, where


def second_stage(config, folder: Path, where: Path, silent: list) -> tuple:
    """What the source says only inside its words (loop/persons.py), as words of its own."""
    return learn_on(config, folder, where, INSIDE, f"words for what the source says inside its words ({', '.join(silent)})", {"silent": list(silent)})


def third_stage(config, folder: Path, where: Path) -> tuple:
    """Beginnings and endings as rows of known pieces (loop/chains.py): only where pieces are in use at the end."""
    living = lambda state: any(any(t) for side, t in state["mids"].items() if side.endswith(M.CHAIN))
    return learn_on(config, folder, where, ROWS, "beginnings and endings made of several pieces", {}, {"chain": True}, living)


def apart_stage(config, folder: Path, where: Path) -> tuple:
    """Marks set apart (loop/apart.py, the rule for tone): where marks come and go on the same letters, the first kit is learned again with each read apart in turn,
    commonest first (the text paying to put them back); a mark is kept apart only where the text gets shorter beside those already kept."""
    import yaml
    from lashon.ledger.run import log_run
    from .loop import apart
    if not (folder / "apart.json").exists():
        read = real.chapters(config)[0]
        log_run(config["ledger"], config["material"], config["tag"], Path(apart.__file__), read, by="lashon.analyse", plan=None, note=f"{config['name']}: marks that come and go on the same letters")
        found = apart.candidates([w for ws in real.text(config, read).values() for w in ws])
        (folder / "apart.json").write_text(json.dumps({"marks": found}), encoding="utf-8")
    found = json.loads((folder / "apart.json").read_text(encoding="utf-8"))["marks"]
    if not found:
        return config, folder, where
    import unicodedata
    print(f"  marks that come and go on the same letters: {', '.join(unicodedata.name(m, repr(m)).lower() for m in found)}; the first kit is learned with each read apart in turn", flush=True)
    if not (folder / "result.json").exists():
        with open(folder / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
            loop.real(where)
    total = lambda f: json.loads((f / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["bits"]["total"]
    best, kept = (config, folder, where), []
    for k, m in enumerate(found, 1):     # one mark at a time, commonest first: each is kept only where it makes the text shorter beside those kept
        then_in = folder / f"apart-{k}"
        then = config | {"folder": str(then_in), "apart": kept + [m]}
        if not (then_in / "result.json").exists():
            then_in.mkdir(exist_ok=True)
            (then_in / "config.yaml").write_text(yaml.safe_dump(then, allow_unicode=True, sort_keys=False), encoding="utf-8")
            with open(then_in / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
                loop.real(then_in / "config.yaml")
        before, after = total(best[1]), total(then_in)
        print(f"  {unicodedata.name(m, repr(m)).lower()}: {'set apart' if after < before else 'stays a letter'}; the text takes {abs(after / before - 1):.2%} {'less' if after < before else 'more'} room (putting it back paid)", flush=True)
        if after < before:
            best, kept = (then, then_in, then_in / "config.yaml"), kept + [m]
    return best


def learn_on(config, folder: Path, where: Path, name: str, what: str, more: dict, settings=None, asked=lambda state: True, start=None, always=False) -> tuple:
    """A further stage, learned on from the finished kit. It is kept where the language's own text gets shorter by it, and only there:
    (config, folder, where) of the stage to go on with. The unread chapters have no say in it."""
    import yaml
    result = lambda f: json.loads((f / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]
    then_in = folder / name
    then = config | {"folder": str(then_in), **more, "first": [str(start or folder / "start-0" / "state.json")],
                     "settings": {**config["settings"], "climb": 0, "twin": False, **(settings or {})}}
    if not (then_in / "result.json").exists():
        print(f"  {what}: learning on from the finished kit", flush=True)
        then_in.mkdir(exist_ok=True)
        if (folder / "first").is_dir() and not (then_in / "first").exists():
            shutil.copytree(folder / "first", then_in / "first")          # the same first guesses, not new ones
        (then_in / "config.yaml").write_text(yaml.safe_dump(then, allow_unicode=True, sort_keys=False), encoding="utf-8")
        with open(then_in / "run.log", "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
            loop.real(then_in / "config.yaml")
    if always:
        print("  kept: more text of the same language", flush=True)
        return then, then_in, then_in / "config.yaml"
    before, after = result(folder)["bits"]["total"], result(then_in)["bits"]["total"]
    if not asked(result(then_in).get("state")):
        print("  not kept: none found in this language", flush=True)
        return config, folder, where
    print(f"  {'kept' if after < before else 'not kept'}: the text takes {abs(after / before - 1):.2%} {'less' if after < before else 'more'} room with them", flush=True)
    return (then, then_in, then_in / "config.yaml") if after < before else (config, folder, where)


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


def write(name, folder, verses, lemma: dict, twin=None) -> str:
    """The report, from the parts in the folder."""
    load = lambda f: json.loads((folder / f).read_text(encoding="utf-8"))
    results, account = load("result.json")["results"], load("account.json")
    true, twin = results["start 0"], results.get("mixed up") or twin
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
             f"| clauses with nothing left open | {out['clauses closed, share']:.1%} | {account['mixed up']['clauses closed, share']:.1%} |",
             f"| the same, with at least one word of the text found in the clause | {out.get('clauses closed with a word, share', 0):.1%} | {account['mixed up'].get('clauses closed with a word, share', 0):.1%} |", "",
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
    for k, t in sorted(((k, t) for k, t in (state.get("company") or {}).items() if k[:1] not in (M.FURTHER, M.OPENER)), key=lambda kv: -sum(kv[1].values()))[:14]:
        kind = KINDS.get(k) or f"a verb with \"{PERSONS.get(k.rstrip('!'), k)}\"" + (", as a command" if k.endswith("!") else "")
        lines += ["", f"Right after {kind}, with no source word behind it: " + ", ".join(f"{w} ({n})" for w, n in most(t, 8))]
    phrases = {}
    for k, t in (state.get("company") or {}).items():
        if k[:1] in (M.FURTHER, M.OPENER):
            phrases.setdefault(k[1:], {"=": {}, "<": {}})[k[0]] = {w: n for w, n in t.items() if w}
    if phrases:
        lines += ["", "## Said by several words", "", "The source word's own word stands between the two.", "", "| source word | before (uses) | own word | after (uses) |", "|---|---|---|---|"]
        for x, t in sorted(phrases.items(), key=lambda kv: (-sum(sum(p.values()) for p in kv[1].values()), kv[0]))[:60]:
            own = ", ".join(w for w, _ in most(state["rows"].get(x, {}), 2))
            lines.append(f"| {lemma.get(x, x)} | " + " | ".join((", ".join(f"{w} ({n})" for w, n in most(t["<"], 6)), own, ", ".join(f"{w} ({n})" for w, n in most(t["="], 6)))) + " |")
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
    said_alone = {x[1:]: t for x, t in state["rows"].items() if x.startswith("@") and ":" not in x}
    if said_alone:
        lines += ["", "## The person of a verb, said as a word of its own", "", "Where the clause has no subject of its own, the source says the person inside the verb only. The words found for it (pronouns, and now and then a helping verb):", "", "| | words (uses) |", "|---|---|"]
        for cell in sorted(said_alone, key=lambda c: (c.endswith("!"), list(PERSONS).index(c.rstrip("!")))):
            lines.append(f"| {PERSONS[cell.rstrip('!')]}{', as a command' if cell.endswith('!') else ''} | {', '.join(f'{w} ({n})' for w, n in most(said_alone[cell], 6))} |")
    inside = {x[1:]: t for x, t in state["rows"].items() if x.startswith("@") and ":" in x}
    if inside:
        lines += ["", "## Tense, voice and case said as words of their own", "", "The source says these inside its verbs and nouns:", "", "| form in the source | words (uses) |", "|---|---|"]
        lines += [f"| {'case: ' if k[0] == 'k' else ''}{k[2:]} | {', '.join(f'{w} ({n})' for w, n in most(t, 8))} |" for k, t in sorted(inside.items())]
    lines += ["", "## The surest words", "", "| source word | in this language (uses) |", "|---|---|"]
    for x, t in sorted(((x, t) for x, t in state["rows"].items() if not x.startswith("@")), key=lambda kv: (-sum(kv[1].values()), kv[0]))[:60]:
        lines.append(f"| {lemma.get(x, x)} | {', '.join(f'{s} ({n})' for s, n in most(t, 4))} |")
    lines += ["", "## Not said as a word of its own", "", ", ".join(lemma.get(x, x) for x in out["silent lexemes"]) or "nothing found", "",
              "## What is still open", "",
              "In the text: " + ", ".join(f"{w} ({n})" for w, n in account["read"]["open words, commonest"][:20]), "",
              "In the source: " + ", ".join(f"{lemma.get(x, x)} ({n})" for x, n in account["read"]["gaps by lexeme, commonest"][:20]), "",
              "## More", "", "- `kit.md`: the language kit to read, every entry marked sure, likely or guess; `kit.yaml`: the same for programs", "- `grammar.txt`: kinds of nouns, rules of agreement, and how often they choose the right form",
              "- `result.json`: the whole kit and its measurements", "- `clauses.tsv`: the account clause by clause", ""]
    return "\n".join(lines)
