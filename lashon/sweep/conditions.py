# SPDX-License-Identifier: MIT
"""Source side -> the conditions of sweep version 3, per route, in two families.

  W   facts about a source word: `lexeme=<id>` (and `constituent.prep=<id>`); never an id of an ending, a verb prefix or another piece
      of a word, never a pronoun that carries person
  G   grammar: the clause and constituent values without a lexeme; person, number, gender of verbs and pronouns; and what else the
      route's source gives for at least 90 % of the words that can bear it (`COVERAGE`)

No target text is read here. Words of the source languages are never written: ids and codes only. A value that is empty or begins
with `unknown` makes no condition. A condition stays only if it holds in at least 20 verses of half A or of half B.

    conditions(route, split, parts_spine, pack, hebrew_nt) -> {"W": {name: verses}, "G": {name: verses}, "class": {name: content | function},
                                                               "coverage": {field: [with a value, can bear it]}}
"""
from __future__ import annotations

import collections
import sqlite3

from lashon.base import source_classes

ROUTES = ("heb_scg", "tanakh", "grc")
CLAUSE = ["kind", "pred_kind", "force", "polarity", "mood", "time", "time_abs", "aspect", "relation", "voice", "fronted",
          "subject_form", "transitivity", "subject_switch", "line_kind"]
CONSTITUENT = ["role", "class", "sem_role", "ref_status", "ref_form"]
MIN, CERTAIN, COVERAGE = 20, 0.98, 0.90
NT = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
PIECES = ("prefix", "ending", "preverb", "augment", "reduplication")
SHORT = {"first": "1", "second": "2", "third": "3", "singular": "s", "plural": "p", "dual": "d", "masculine": "m", "feminine": "f",
         "common": "c", "both": "b", "neuter": "n"}
GREEK_PERSON = {"grc:1473": "1", "grc:4771": "2"}                  # the spine gives Greek pronouns no person
FINITE = {"qatal", "yiqtol", "wayyiqtol", "weqatal", "jussive", "cohortative", "imperative"}
PLAIN = {("3", "qatal"), ("3", "weqatal"), ("2", "imperative")}


def value(x) -> str:
    """'' for an empty or unknown value; the short code of person, number and gender; everything else as it stands."""
    x = str(x or "")
    return "" if x.startswith("unknown") or x == "-" else SHORT.get(x, x)


def word_class(lexeme: str, table) -> str:
    """content / function / pronoun (one that carries person) of a lexeme, from the pinned class table; '' if it is not there."""
    row = table.get(lexeme)
    if lexeme in GREEK_PERSON or (row and row["function"] == "personal_pronoun"):
        return "pronoun"
    if row is None:
        return ""
    return "function" if row["function"] or row["class"] not in ("noun", "verb", "adj", "adv", "num") else "content"


def certain(counts: collections.Counter) -> str:
    """The one value that a lexeme has in at least 98 % of its places, else ''."""
    total = sum(counts.values())
    best, n = counts.most_common(1)[0] if total else ("", 0)
    return best if total and n >= CERTAIN * total else ""


def pronoun_features(connection) -> dict:
    """{lexeme: {"person", "number", "gender"}}: what a Hebrew pronoun's id says, each feature judged by itself."""
    seen = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for lexeme, *features in connection.execute("select lexeme, person, number, gender from spine_words where lexeme like 'hbo%' and "
                                                "part_kind in ('suffix', 'stem', 'fused') and person != ''"):
        for field, v in zip(("person", "number", "gender"), features):
            if value(v):
                seen[lexeme][field][value(v)] += 1
    return {l: {f: certain(c) for f, c in fields.items()} for l, fields in seen.items()}


class _Collector:
    def __init__(self):
        self.held, self.can, self.has = collections.defaultdict(set), collections.Counter(), collections.Counter()

    def add(self, field, v, verse, counts=True):
        """`counts`: this word can bear the field (a verb without person is not finite and is not counted for person)."""
        if counts:
            self.can[field] += 1
            self.has[field] += bool(v)
        if v:
            self.held[field, v].add(verse)

    def bundle(self, kind, person, number, verse):
        self.add(f"{kind}.person+number", person + number if person and number else "", verse, counts=bool(person))


def _spine_words(connection, side):
    """(verse, kind, lexeme, person, number, gender, stem, tense, voice, mood) of whole words and bound pronouns, pieces left out."""
    marks = ",".join("?" * len(PIECES))
    for b, c, v, kind, lexeme, *rest in connection.execute(
            f"select book, chapter, verse, part_kind, lexeme, person, number, gender, stem, tense, voice, mood from spine_words "
            f"where lexeme like '{side}%' and part_kind not in ({marks}) and instr(lexeme, '~') = 0", PIECES):
        yield (f"{b} {c}:{v}", kind, lexeme, *map(value, rest))


def _hebrew_bible(connection, table, out, words):
    nominal = {l for (l,) in connection.execute("select distinct lexeme from spine_words where lexeme like 'hbo%' and number != ''")}
    for verse, kind, lexeme, person, number, gender, stem, *_ in _spine_words(connection, "hbo"):
        cls = word_class(lexeme, table)
        if kind == "suffix" or cls == "pronoun":
            _pronoun("bound" if kind == "suffix" else "free", {"person": person, "number": number, "gender": gender}, verse, out)
            continue
        words[lexeme].add(verse)
        if stem:
            _verb(person, number, gender, verse, out)
            out.add("verb.stem", stem, verse)
        elif (table.get(lexeme) or {}).get("class") == "noun" and lexeme in nominal:                    # names bear no number
            out.add("noun.number", number, verse)
            out.add("noun.gender", gender, verse)


def _verb(person, number, gender, verse, out):
    out.add("verb.person", person, verse, counts=bool(person))
    if person:
        out.add("verb.number", number, verse)
        out.add("verb.gender", gender, verse)
        out.bundle("verb", person, number, verse)


def _pronoun(kind, features, verse, out):
    for field in ("person", "number", "gender"):
        out.add(f"{kind}.{field}", features.get(field, ""), verse)
    out.bundle(kind, features.get("person", ""), features.get("number", ""), verse)


def _greek(connection, table, out, words):
    for verse, kind, lexeme, person, number, gender, _, tense, voice, mood in _spine_words(connection, "grc"):
        if word_class(lexeme, table) == "pronoun":
            person = GREEK_PERSON.get(lexeme, "")                        # the others get no person, the first two no gender
            out.add("pronoun.person", person, verse, counts=bool(person))
            out.add("pronoun.number", number, verse)
            out.add("pronoun.gender", gender, verse, counts=not person)
            out.bundle("pronoun", person, number, verse)
            continue
        words[lexeme].add(verse)
        if tense or mood:
            for field, v in (("tense", tense), ("voice", voice), ("mood", mood)):
                out.add(f"verb.{field}", v, verse)
            if mood not in ("participle", "infinitive"):
                out.add("verb.person", person, verse)
                if person:
                    out.add("verb.number", number, verse)
                    out.bundle("verb", person, number, verse)
        elif (table.get(lexeme) or {}).get("class") == "noun":
            out.add("noun.number", number, verse)
            out.add("noun.gender", gender, verse)


def _hebrew_nt(connection, table, out, words, folder):
    """Salkinson-Ginsburg: form and person from the words file; number and gender of a finite verb from the code of its ending or prefix, and
    where there is none (the plain form) singular masculine, which the Hebrew Bible confirms (`plain_form_rule`)."""
    import pyarrow.parquet as pq
    pronouns = pronoun_features(connection)
    parts = pq.read_table(folder / "parts.parquet", columns=["part_id", "parent_id", "word_id", "level", "features", "class", "lexeme"]).to_pylist()
    codes, verb, free = collections.defaultdict(list), {}, set()
    for p in parts:
        if p["level"] == 2 and (p["features"] or "")[:1] == "V":
            codes[p["parent_id"]].append(p["features"])
    for w in pq.read_table(folder / "words.parquet", columns=["carrier", "class", "form", "person"]).to_pylist():
        if w["class"] == "verb":
            verb[w["carrier"]] = w
        elif w["class"] == "pron":
            free.add(w["carrier"])
    for p in parts:
        if p["level"] != 1 or not p["lexeme"] or "~" in p["lexeme"]:
            continue
        n = p["word_id"].split(":")[1]
        verse, lexeme = f"{NT[int(n[:2]) - 40]} {int(n[2:5])}:{int(n[5:8])}", p["lexeme"]
        if word_class(lexeme, table) == "pronoun" or (p["class"] == "pron" and lexeme in pronouns):
            _pronoun("free" if p["part_id"] in free else "bound", pronouns.get(lexeme, {}), verse, out)
            continue
        words[lexeme].add(verse)
        w = verb.get(p["part_id"])
        if w is None:
            continue
        form, person = value(w["form"]), value(w["person"])
        out.add("verb.form", form.replace(" ", "_"), verse)
        if form in FINITE:
            out.add("verb.person", person, verse)
        if form in FINITE and person:
            number, gender = _from_codes(codes.get(p["part_id"], []), person, form)
            out.add("verb.number", number, verse)
            out.add("verb.gender", gender, verse)
            out.bundle("verb", person, number, verse)


def _from_codes(codes, person, form) -> tuple:
    """Number and gender from codes such as Vqw3mp (person, gender, number at places 4 to 6); without a code the plain
    form, but only where the form has no prefix and no ending of its own (`PLAIN`): elsewhere a missing code means that the piece is not known."""
    found = [c for c in codes if len(c) >= 6 and c[3] == person]
    if found:
        c = found[-1]                                                     # the ending says it where prefix and ending differ
        return (c[5] if c[5] in "spd" else "", c[4] if c[4] in "mfcb" else "")
    return ("s", "m") if not codes and (person, form) in PLAIN else ("", "")


def plain_form_rule(connection, table) -> dict:
    """How often a finite verb without ending and prefix is singular, and masculine, in the Hebrew Bible: {person: [places, singular, masculine]}."""
    pieces = {k for (k,) in connection.execute("select distinct word_key from spine_words where lexeme like 'hbo%' and part_kind in "
                                               "('prefix', 'ending') and morph like 'V%'")}
    out = {"2": [0, 0, 0], "3": [0, 0, 0]}
    for key, person, number, gender in connection.execute("select word_key, person, number, gender from spine_words where lexeme like 'hbo%' "
                                                          "and part_kind = 'stem' and stem != '' and person != ''"):
        if key not in pieces and value(person) in out:
            row = out[value(person)]
            row[0] += 1
            row[1] += value(number) == "s"
            row[2] += value(gender) == "m"
    return out


def conditions(route, split, parts_spine, pack, hebrew_nt=None) -> dict:
    import pyarrow.parquet as pq
    table, out, words = source_classes.load(), _Collector(), collections.defaultdict(set)
    connection = sqlite3.connect(f"file:{parts_spine}?mode=ro", uri=True)
    {"heb_scg": lambda: _hebrew_nt(connection, table, out, words, hebrew_nt), "tanakh": lambda: _hebrew_bible(connection, table, out, words),
     "grc": lambda: _greek(connection, table, out, words)}[route]()
    coverage = {f: [out.has[f], out.can[f]] for f in sorted(out.can)}
    used = {f for f, (has, can) in coverage.items() if can and has >= COVERAGE * can}
    G = collections.defaultdict(set, {f"{f}={v}": vs for (f, v), vs in out.held.items()
                                        if f in used and not (f.endswith(".gender") and v in ("c", "b"))})      # `common` is no gender: in Hebrew it repeats the first person
    W = collections.defaultdict(set, {f"lexeme={l}": vs for l, vs in words.items()})
    for c in pq.read_table(pack.local("clause.kind", route)[0], columns=["book", "chapter", "verse"] + CLAUSE).to_pylist():
        for f in CLAUSE:
            if value(c[f]):
                G[f"clause.{f}={c[f]}"].add(f"{c['book']} {c['chapter']}:{c['verse']}")
    books = list(dict.fromkeys(NT))
    for c in pq.read_table(pack.local("constituent.role", route)[0], columns=["clause", "prep"] + CONSTITUENT).to_pylist():
        last = c["clause"].split(":")[-1]
        if "." in last:
            b, ch, v = last.split(".")[:3]
        else:
            b, ch, v = books[int(last[:2]) - 40], int(last[2:5]), int(last[5:8])
        verse = f"{b} {ch}:{v}"
        for f in CONSTITUENT:
            if value(c[f]):
                G[f"constituent.{f}={c[f]}"].add(verse)
        if value(c["role"]) and value(c["class"]):
            G[f"constituent.role+class={c['role']}+{c['class']}"].add(verse)
        if c["prep"]:
            W["constituent.prep=" + prep_id(c["prep"], route)].add(verse)
    half = lambda v: split.get(v.rsplit(":", 1)[0].replace(" ", "."))
    enough = lambda vs: max(collections.Counter(map(half, vs))[h] for h in "AB") >= MIN
    W, G = ({n: vs for n, vs in sorted(f.items()) if enough(vs)} for f in (W, G))
    return {"W": W, "G": G, "coverage": coverage, "used": sorted(used),
            "class": {n: "function" if n.startswith("constituent.prep=") else word_class(n.split("=", 1)[1], table) or "not in the class table" for n in W}}


def prep_id(v: str, route: str) -> str:
    """`lex:hbo:<word>:0871a` -> `hbo:0871a`: the id without the written word."""
    bits = v.split(":")
    return f"{bits[1]}:{bits[-1]}" if bits[0] == "lex" and len(bits) >= 4 else f"{'grc' if route == 'grc' else 'hbo'}:{bits[-1]}"
