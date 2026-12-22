# SPDX-License-Identifier: MIT
"""The kit of a finished run as one file: kit.yaml (for programs; source words by number only) and kit.md (to read).

Every entry is marked sure, likely or guess. The marks are set by how an entry did in the text the loop has read: how often it
was used and for which share of its places. What a mark is worth is measured apart from that, on the chapters left out, and
stands in the kit beside its meaning (`how_sure`): how often entries of that mark are found again there, and how often they would
be by chance. Nothing is dropped for being a guess; whoever uses the kit chooses.
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

from . import forms as F, grammar as Q, invented, model as M, page, patterns, rules as R, slotlearn

Counter = collections.Counter
MARKS = ("sure", "likely", "guess")
FORMAT = "lashon-kit-file/1"
ROLES = {"S": "the subject", "O": "the object", "I": "the receiver", "A": "a circumstance", "N": "a noun without a verb", "G": "an owner", "J": "a describing word", "P": "a pronoun that owns", "W": "a verb form without a person", "c": "a small word", "H": "a word for a person"}
FAMILIES = {"v": "verb", "n": "noun", "adj": "describing word", "num": "number word", "pron": "pronoun", "pers": "word for a person", "-": "small word", "": "small word", "participle": "participle", "infinitive": "infinitive"}
SLOT_NAMES = {"who": "who does it", "when": "when or how", "whom": "to whom", "voice": "done to the subject"}
PERSON_NAMES = {"1s": "I", "2s": "you (one)", "3s": "he, she, it", "1p": "we", "2p": "you (many)", "3p": "they"}
MEANING = {
    "words": "sure: at least 5 uses and 15 % of the places of the source word; likely: at least 2 uses and 15 %, or 10 uses and 5 %; guess: the rest",
    "small words, marks of form": "sure: at least 30 uses; likely: at least 10; guess: the rest",
    "order": "sure: at least 100 places, 80 % on one side; likely: at least 50 places, 65 %; guess: the rest",
    "rules": "sure: at least 20 places, the form right in 70 % of them; likely: at least 8 places, 50 %; guess: the rest"}


def slot_shown(slot: str, piece: dict) -> str:
    v = piece["for"]
    v = PERSON_NAMES.get(v) or (f"a noun of kind {v}" if slot == "who" else v)
    return f"{v}: {piece['form']} ({piece['uses']}{'' if piece['mark'] == 'sure' else ', ' + piece['mark']})"


def pair_shown(p: dict) -> str:
    named = [PERSON_NAMES.get(v) or (f"a noun of kind {v}" if slot == "who" else v) for slot, v in zip(p["slots"], p["values"])]
    return f"{named[0]} + {named[1]}: {p['form']} ({p['uses']}{'' if p['mark'] == 'sure' else ', ' + p['mark']})"


def word_mark(uses: int, share: float) -> str:
    return "sure" if uses >= 5 and share >= .15 else "likely" if uses >= 2 and share >= .15 or uses >= 10 and share >= .05 else "guess"


def uses_mark(uses: int) -> str:
    return "sure" if uses >= 30 else "likely" if uses >= 10 else "guess"


def order_mark(seen: int, share: float) -> str:
    return "sure" if seen >= 100 and share >= .8 else "likely" if seen >= 50 and share >= .65 else "guess"


def rule_mark(places: int, right: float) -> str:
    return "sure" if places >= 20 and right >= .7 else "likely" if places >= 8 and right >= .5 else "guess"


def readings(verses, state, seen) -> list:
    base, prices = M.Base(verses), M.Prices(state, seen=seen)
    return [M.encode(v, prices, base)[1] for v in verses]


def words_of(verses, links) -> dict:
    """{source word: {stem: Counter of whole words}} as the kit reads the text."""
    out: dict = collections.defaultdict(lambda: collections.defaultdict(Counter))
    for v, ks in zip(verses, links):
        for word, k in zip(v["tgt"], ks):
            if isinstance(k, tuple):
                out[v["src"][k[0]][M.X]][k[1]][word] += 1
    return out


def again(entries, verses) -> dict:
    """{mark: [found, places, foretold]}: in verses that have the source word, does a word with the stem stand there? Foretold: the entry's share of its places in the text read, added up."""
    having, out = collections.defaultdict(list), {m: [0, 0, 0.0] for m in MARKS}
    for v in verses:
        for x in {w[M.X] for w in v["src"]}:
            having[x].append(v["tgt"])
    for x, stem, mark, part in entries:
        for tgt in having.get(x, ()):
            out[mark][0] += any(stem in w for w in tgt)
            out[mark][1] += 1
            out[mark][2] += min(1.0, part)
    return out


def rules_right(found, sights) -> dict:
    """{(place, number of the rule): [right, places]} on these sights."""
    out, own = collections.defaultdict(lambda: [0, 0]), found.own
    for h, place, what, x, *more in sights:
        if place in F.ALL:
            k, got = Q.decide(found.rules[place], found.features(place, h, own.get(h), x, near=Q._near(more)))
            if k is not None:
                out[place, k][0] += got == F.said(place, what)
                out[place, k][1] += 1
    return out


def verb_tables(found, sights, unread) -> dict:
    """The verb taken apart (slotlearn.py), for its beginning and its ending: the slots from left to right, each piece with its uses and mark,
    and the pieces that say two things at once.
    Only where the table writes clearly more verbs right, in the text read, than the one commonest form would."""
    out = {}
    for place in F.WHOLE:
        rows = lambda some: [(found.features(place, h, found.own.get(h), x, near=Q._near(more)), what) for h, p, what, x, *more in some if p == place]
        mine, other = rows(sights), rows(unread)
        got = slotlearn.learn_side(mine, place.split()[1])
        commonest, times = (Counter(w for _, w in mine).most_common(1) or [("", 0)])[0]
        if not got or got["right"] < times / len(mine) + .03:
            continue
        share = lambda right: round(right / len(other), 3) if other else None
        out[place.split()[1]] = {"slots": [{"slot": s, "pieces": [{"for": v, "form": p, "uses": got["uses"][s][v], "mark": uses_mark(got["uses"][s][v])} for v, p in got["tables"][s].items()]} for s in got["order"]],
                                 **({"said_together": [{**p, "mark": uses_mark(p["uses"])} for p in got["pairs"] if p["uses"]]} if any(p["uses"] for p in got["pairs"]) else {}), **({"sound_rule": "a piece loses its first vowel after a vowel"} if got["sound_rule"] else {}),
                                 **({"next_to_the_stem": got["by_stem_sound"]} if got["by_stem_sound"] else {}),
                                 "order_of_slots": [{"first": e["slots"][0], "then": e["slots"][1], "verbs_with_both": e["both"], "right_this_way": e["this_way"], "right_the_other_way": e["other_way"], "mark": e["mark"]} for e in got["order_evidence"]],
                                 "right": round(got["right"], 3), "places": got["places"], "right_in_unread_text": share(sum(slotlearn.write_side(got, f) == w for f, w in other)), "commonest_form_in_unread_text": share(sum(w == commonest for _, w in other))}
    return out


def by_tense(told: dict) -> dict:
    """{"front": {tense or mood: [entry]}, "end": ...}: what stands beside a verb under each tense of the source, where the kit learned it so."""
    out: dict = {}
    for k, t in sorted(told.items()):
        side, family, tense = k.split("|")
        row = [{"form": m, "uses": n, "mark": uses_mark(n)} for m, n in sorted(t.items(), key=lambda kv: (-kv[1], kv[0])) if m]
        if row and family == "v":
            out.setdefault(side, {})[tense] = row
    return out


def make(name, verses, held, state, *, about=None, kinds=None) -> dict:
    """The kit. `about`: what it was made from; `kinds`: {source word: name | noun | verb | other}."""
    seen, share = M.occurrences(verses), lambda a, b: round(a / b, 3) if b else None
    links, unread = readings(verses, state, seen), readings(held, state, seen)
    forms, sure = words_of(verses, links), {}
    words, persons, inside_words, entries = {}, {}, {}, []
    for x, t in sorted(state["rows"].items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        row = []
        for stem, n in sorted(t.items(), key=lambda kv: (-kv[1], kv[0])):
            mark = word_mark(n, n / max(1, seen[x]))
            entries.append((x, stem, mark, n / max(1, seen[x])))
            shown = [w for w, _ in sorted(forms[x][stem].items(), key=lambda kv: (-kv[1], kv[0]))[:6]]
            row.append({"stem": stem, "uses": n, "of": seen[x], "mark": mark, **({"forms": shown} if shown != [stem] else {})})
        if x.startswith("@"):
            (inside_words if ":" in x else persons)[x[1:]] = row
        else:
            words[x] = {**({"kind": kinds[x]} if kinds and x in kinds else {}), "said": row}
    real, chance = again(entries, held), again(entries, invented.mixed(held, 3))
    sure["words"] = {m: {"entries": sum(e[2] == m for e in entries), "foretold": share(real[m][2], real[m][1]), "found again": share(*real[m][:2]), "by chance": share(*chance[m][:2])} for m in MARKS}

    used = Counter()            # what the reading of the unread text uses again
    for v, ks in zip(held, unread):
        last, phrase = None, M.phrase_words(ks)
        for j, (word, k) in enumerate(zip(v["tgt"], ks)):
            if j in phrase:
                used["phrase", (M.FURTHER if k == "W" else M.OPENER) + v["src"][phrase[j]][M.X], word] += 1
            elif k == "K":
                used["of", "", word] += 1
            elif k == "C":
                used["after", last, word] += 1
            elif isinstance(k, tuple):
                w = v["src"][k[0]]
                last = M.place(w)
                for side, edge, mid in M.sides(k):
                    used["edge", f"{side}|{w[M.CELL]}", edge] += 1
                    first, more = M.pieces_of(mid)
                    used["mid", f"{side}|{M.family(w[M.CELL])}", first] += 1
                    for piece in more:
                        used["mid", f"{side}|{M.family(w[M.CELL])}{M.CHAIN}", piece] += 1
                for j, piece in (k[5] if len(k) > 5 else ()):
                    used["piece", v["src"][j][M.X], piece] += 1
    small = [("of", "", w, n) for w, n in state["linkers"].items()] + [("phrase" if k[:1] in (M.FURTHER, M.OPENER) else "after", k, w, n) for k, t in state["company"].items() for w, n in t.items() if w]
    small += [(kind, k, e, n) for kind, table in (("edge", state["edges"]), ("mid", state["mids"]), ("piece", state["joined"])) for k, t in table.items() for e, n in t.items() if e]
    sure["small words, marks of form"] = {m: {"entries": len(them), "used again": share(sum(used[e[:3]] > 0 for e in them), len(them))} for m in MARKS for them in [[e for e in small if uses_mark(e[3]) == m]]}
    lists: dict = {k: collections.defaultdict(list) for k in ("of", "after", "phrase", "edge", "mid", "piece")}
    for kind, k, what, n in sorted(small, key=lambda e: (e[0], e[1], -e[3], e[2])):
        lists[kind][k].append({"form": what, "uses": n, "mark": uses_mark(n)})

    at = lambda ks: [{k[0]: n for n, k in enumerate(one) if isinstance(k, tuple)} for one in ks]
    here, there = (patterns.count(vs, {}, at(ks))["kinds"] for vs, ks in ((verses, links), (held, unread)))
    order, same = {}, {m: [0, 0] for m in MARKS}
    for kind, c in sorted(here.items()):
        p = patterns.pattern(c)
        if p["seen"]:
            mark = order_mark(p["seen"], p["share"])
            order[kind] = {"to": {"owner": "what it owns", "describing": "its noun"}.get(kind, "the verb"), "side": p["side"], "share": p["share"], "places": p["seen"], "mark": mark}
            if kind in there:
                same[mark][0] += there[kind][p["side"]]
                same[mark][1] += there[kind]["before"] + there[kind]["after"]
    sure["order"] = {m: {"entries": sum(o["mark"] == m for o in order.values()), "the same in unread text": share(*same[m])} for m in MARKS}

    inside, outside, kernels = page.gather(verses, held, state)
    flat = lambda by: [s for c in sorted(by) for s in by[c]]
    found = Q.Found(flat(inside), kernels)
    right, rules, kept = rules_right(found, flat(outside)), [], {m: [0, 0] for m in MARKS}
    which = [(place, k) for place, taken in found.rules.items() for k in range(len(taken))]
    for (place, k), (line, places, said) in zip(which, page.sentences(found)):
        _, copied, shown, hits = found.rules[place][k]
        good = (hits if copied else max(shown.values(), default=0)) / max(1, places)
        mark = rule_mark(places, good)
        rules.append({"rule": line, "says": said, "places": places, "right": round(good, 3), "mark": mark})
        for i in (0, 1):
            kept[mark][i] += right[place, k][i]
    sure["rules"] = {m: {"entries": sum(r["mark"] == m for r in rules), "right in unread text": share(*kept[m]), "places there": kept[m][1]} for m in MARKS}
    tables = verb_tables(found, flat(inside), flat(outside))
    nouns = {f"{k} ({'one' if s == 's' else 'many'})": sorted((found.own[h] for h, v in found.kinds.of.items() if v == k and h[-1] == s and h in found.own and found.kinds.at.get(h)))
             for s, names in sorted(found.kinds.names.items()) for k in names}
    return {"kit": name, "format": FORMAT, **(about or {}), "how_sure": {k: {"means": MEANING[k], **t} for k, t in sure.items()},
            "words": words, "person_words": persons, "form_words": inside_words, "of_words": lists["of"].get("", []), "words_after": dict(lists["after"]), **({"phrase_words": {("after " if k[0] == M.FURTHER else "before ") + k[1:]: t for k, t in lists["phrase"].items()}} if lists["phrase"] else {}), "order": order,
            "verb_and_noun_marks": {"edges": dict(lists["edge"]), "middles": dict(lists["mid"]), **({"by_tense": tenses} if (tenses := by_tense(state.get("told") or {})) else {})}, "written_onto_others": dict(lists["piece"]), "verb_table": tables, "rules": rules, "noun_kinds": nouns}


def readable(kit, lemma=None, gloss=None, most: int = 400) -> str:
    """The kit as a page. `lemma`, `gloss`: {source word: its dictionary form; a help for the reader}, never part of kit.yaml."""
    lemma, gloss = lemma or {}, gloss or {}
    pc = lambda v: "-" if v is None else f"{v:.0%}"
    out = [f"# {kit['kit']}: language kit", "", "Made by programs alone; nobody has checked it yet. Each entry is marked:", ""]
    for part, t in kit["how_sure"].items():
        keys = [k for k in t["sure"] if k != "places there"]
        out += [f"**{part[0].upper() + part[1:]}.** {t['means']}.", "", "| | " + " | ".join(keys) + " |", "|---" * (len(keys) + 1) + "|"]
        out += [f"| {m} | " + " | ".join(str(t[m][k]) if k == "entries" else pc(t[m][k]) for k in keys) + " |" for m in MARKS] + [""]
    def called(k):              # "end|3s" and the like in plain words
        side, _, cell = k.rpartition("|")
        c = cell.split(":")
        number = lambda n: {"s": "one", "p": "many"}.get(n, "")
        person = {"1": "I / we", "2": "you", "3": "he, she, it / they"}
        what = ROLES.get(cell) or FAMILIES.get(cell) or (f"verb, person {cell[0]}, {number(cell[1:2])}{', a command' if cell.endswith('!') else ''}" if cell[:1] in person and cell[1:2] in "sp" else " ".join(filter(None, [FAMILIES.get(c[0], c[0]), number(c[1]) if len(c) > 1 else "", c[2] if len(c) > 2 else ""])))
        return f"{ {'front': 'before', 'end': 'after'}[side]}: {what}" if side else what
    show = lambda row, few=5: ", ".join(f"{e.get('stem', e.get('form'))} ({e['uses']}{'' if e['mark'] == 'sure' else ', ' + e['mark']})" for e in row[:few])
    out += ["## Order of the sentence", "", "| | stands | how often | mark |", "|---|---|---|---|"] + [f"| {k} | {o['side']} {o['to']} | {o['share']:.0%} of {o['places']} | {o['mark']} |" for k, o in kit["order"].items()]
    if kit["of_words"]:
        out += ["", "## Between a noun and its owner", "", show(kit["of_words"], 12)]
    if kit.get("phrase_words"):
        of = collections.defaultdict(dict)
        for k, r in kit["phrase_words"].items():
            side, _, x = k.partition(" ")
            of[x][side] = r
        out += ["", "## Said by several words", "", "| source word | before | own word | after |", "|---|---|---|---|"]
        out += [f"| {lemma.get(x, x)} | {show(t.get('before', []))} | {show(kit['words'][x]['said'], 2) if x in kit['words'] else ''} | {show(t.get('after', []))} |" for x, t in sorted(of.items(), key=lambda kv: (-sum(e["uses"] for r in kv[1].values() for e in r), kv[0]))[:most]]
    if kit["person_words"]:
        out += ["", "## Words for the person of a verb", "", "| person | words |", "|---|---|"] + [f"| {called(k)} | {show(r, 8)} |" for k, r in sorted(kit["person_words"].items())]
    if kit["form_words"]:
        names = {"t": "", "v": "", "k": "case: "}
        out += ["", "## Words for what the source says inside a verb or a noun", "", "| form | words |", "|---|---|"] + [f"| {names.get(k[0], '')}{k[2:]} | {show(r, 8)} |" for k, r in sorted(kit["form_words"].items())]
    for title, table in (("Small words that follow a kind of word", kit["words_after"]), ("Beginnings and endings by form", kit["verb_and_noun_marks"]["edges"]), ("Further beginnings and endings", kit["verb_and_noun_marks"]["middles"]), ("Written onto another word", kit["written_onto_others"])):
        if table:
            out += ["", f"## {title}", "", "| | |", "|---|---|"] + [f"| {lemma[k] if k in lemma else called(k)} | {show(r, 10)} |" for k, r in sorted(table.items())]
    for side, t in kit["verb_and_noun_marks"].get("by_tense", {}).items():
        out += ["", f"## The {'beginning' if side == 'front' else 'ending'} of a verb by the tense or mood of the source", "", "| | |", "|---|---|"] + [f"| {k} | {show(r, 10)} |" for k, r in t.items()]
    for side, t in (kit.get("verb_table") or {}).items():
        out += ["", f"## The {side} of a verb, piece by piece", "", f"From left to right: {', then '.join(SLOT_NAMES[s['slot']] for s in t['slots'])}. Written right in {pc(t['right_in_unread_text'])} of the verbs of the unread text (always the commonest form: {pc(t['commonest_form_in_unread_text'])}).", "", "| | pieces (uses) |", "|---|---|"]
        out += [f"| {SLOT_NAMES[s['slot']]} | {', '.join(slot_shown(s['slot'], p) for p in s['pieces'])} |" for s in t["slots"]]
        if t.get("said_together"):
            out += [f"| two things in one piece | {', '.join(pair_shown(p) for p in t['said_together'])} |"]
        if t.get("next_to_the_stem"):
            where = "before a stem that begins with" if side == "beginning" else "after a stem that ends with"
            by = {}
            for e in t["next_to_the_stem"]:
                by.setdefault((e["slot"], e["for"]), {}).setdefault(e["form"], []).append(e["stem"] or "any other sound")
            out += ["", "Next to the stem a piece may take another form: " + "; ".join(
                f"{slot_shown(slot, {'for': v, 'form': '', 'uses': '', 'mark': 'sure'}).split(':')[0]}: " + ", ".join(f"{form} {where} {' '.join(sorted(letters))}" for form, letters in forms.items())
                for (slot, v), forms in by.items()) + "."]
        weak = [e for e in t.get("order_of_slots", []) if e["mark"] != "sure"]
        if weak:
            out += ["", "The order is not settled everywhere: " + "; ".join(f"{SLOT_NAMES[e['first']]} before {SLOT_NAMES[e['then']]}: {'not known' if e['mark'] == 'open' else 'likely'} ({e['verbs_with_both']} verbs have both, {e['right_this_way']} are written right this way, {e['right_the_other_way']} the other way)" for e in weak) + "."]
        if t.get("sound_rule"):
            out += ["", f"Sound rule: {t['sound_rule']}."]
    if kit["rules"]:
        out += ["", "## Rules (a later one wins)", "", "| mark | places | right | rule |", "|---|---|---|---|"] + [f"| {r['mark']} | {r['places']} | {r['right']:.0%} | {r['says'].replace('|', '/')} |" for r in kit["rules"]]
    if kit["noun_kinds"]:
        out += ["", "## Kinds of nouns", ""] + [f"- {k}: " + ", ".join(ws[:20]) for k, ws in kit["noun_kinds"].items()]
    out += ["", f"## Words (the {min(most, len(kit['words']))} most used of {len(kit['words'])}; all of them in kit.yaml)", "", "| source word | help for the reader | kind | in this language (uses) |", "|---|---|---|---|"]
    out += [f"| {lemma.get(x, x)} | {gloss.get(x, '')} | {w.get('kind', '')} | {show(w['said'])} |" for x, w in list(kit["words"].items())[:most]]
    return "\n".join(out) + "\n"


def write(folder, kit, lemma=None, gloss=None) -> str:
    import yaml
    folder = Path(folder)
    (folder / "kit.md").write_text(readable(kit, lemma, gloss), encoding="utf-8")
    (folder / "kit.yaml").write_text(yaml.safe_dump(json.loads(json.dumps(kit, ensure_ascii=False)), allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    return str(folder / "kit.yaml")


def of_run(path) -> str:
    """The kit of a finished run, by its configuration file."""
    import sqlite3
    import yaml
    from . import real as T
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    result = json.loads((Path(config["folder"]) / "result.json").read_text(encoding="utf-8"))
    verses, held = T.with_forms(config, *T.load(config, Path(__file__).parent / "real.py"))
    about = {"licence": "not settled: the owner decides before it is published", "made_from": {"text": config["material"], "verses_read": len(verses), "verses_left_out_to_measure": len(held), "source_words": "Greek New Testament, by dictionary number (grc:)", "tree": Path(config["links"]).name if config.get("links") else "", "layers": [Path(x if isinstance(x, str) else x[0]).name for x in config.get("layers", ())], "program": result["version"], "tools": ["eflomal (first guesses)"] if config.get("aligner") else []}}
    kit = make(Path(config["folder"]).name, verses, held, result["results"]["start 0"]["state"], about=about, kinds=T.kinds(config))
    db, lemma, gloss = sqlite3.connect(f"file:{config['spine']}?mode=ro", uri=True), {}, {}
    for into, column in ((lemma, "lemma"), (gloss, "gloss")):
        for x, said in db.execute(f"select lexeme, {column} from spine_words where {column} is not null and {column} <> '' group by lexeme, {column} order by count(*), {column}"):
            into[x] = said.replace("|", "/")
    return write(config["folder"], kit, lemma, gloss)
