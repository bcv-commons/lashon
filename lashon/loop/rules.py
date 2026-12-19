# SPDX-License-Identifier: MIT
"""The rules of a kit: one rule is one line, which a person can read and a program can apply (docs/rule-language.md).

    [ID] KIND [PLACE] : TEST TEST ... => OUTCOME

  word    the word written for a source word       word : lexeme=xyz:12 => na            (- = nothing is written)
  add     a word beside it, or between it and      add link : group=2 => ya 0.9 | wa 0.1
          the word it belongs to (link)
  form    one mark of its form: CLASS.SIDE         form verb.front : subject.group=1 => a
  order   where its word stands                    order : class=adj => after owned
  sound   letters where two parts meet             sound : n => m / _ b|p
Declarations:  language CODE key=value ...  |  table NAME by FIELD = KEY:FORM ...  |  fact FIELD NAME = VALUE

A test is PATH=A|B, PATH!=A|B, PATH? (has a value), PATH>=N or PATH<=N; A* is a beginning, *A an ending. A path is a field of the source word,
reached through at most three relations (RELATIONS). `-` stands for an empty field and for every field of a word that is not
there. An outcome is a form, several forms with their shares (the first is what the rule writes), an entry of a table NAME[PATH],
a place, or letters copied from elsewhere: copy head.form 0:2 (the first two letters of the word it describes), copy head.link 0:-1
(all but the last of that word's "of"), with a share if wanted. One decision = one kind and place. Of the rules that match, the LAST
one in the file wins: general rules stand first, exceptions after them.

This file reads, writes, explains and applies rules. It finds none, and knows no language."""
from __future__ import annotations

import re

KINDS = ("word", "add", "form", "order", "sound")
RELATIONS = {"previous": "the word before", "next": "the next word", "owner": "the word that belongs to it", "owned": "the word it belongs to", "subject": "its subject", "object": "its object", "head": "the word it describes", "verb": "its verb", "clause": "its clause"}
PLACES = {"add": ("before", "after", "link")}
TEST = re.compile(r"([a-z_][\w.]*)(!=|>=|<=|=|\?)(.*)", re.S)


class RuleError(ValueError):
    pass


def _cut(text: str, at) -> list:
    """Parts of a text between the characters for which `at` holds, outside double quotes."""
    out, quoted = [""], False
    for c in text:
        quoted ^= c == '"'
        if at(c) and not quoted:
            out.append("")
        else:
            out[-1] += c
    if quoted:
        raise RuleError(f"a quote is not closed: {text}")
    return out


def _words(text: str) -> list:
    return [w for w in _cut(text, str.isspace) if w]


def _bare(v: str) -> str:
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v


def _safe(v: str) -> str:
    return f'"{v}"' if not v or re.search(r'[\s|=:\[\]#]', v) and not re.fullmatch(r"\w+:\w+", v) or v.endswith("*") or v.startswith("*") else v


def _test(text: str) -> tuple:
    m = TEST.fullmatch(text)
    if not m:
        raise RuleError(f"not a test: {text}")
    path, op, rest = m.groups()
    if op == "?":
        if rest:
            raise RuleError(f"nothing may follow ?: {text}")
        return path, op, ()
    if op in (">=", "<="):
        return path, op, (float(rest),)
    values = [(_bare(v[:-1]), "*") if v.endswith("*") else (_bare(v[1:]), "^") if v.startswith("*") else (_bare(v), "") for v in _cut(rest, "|".__contains__)]
    if len({b for _, b in values}) > 1:
        raise RuleError(f"whole values, beginnings and endings mixed: {text}")
    return path, op + values[0][1], tuple(v for v, _ in values)


def _outcome(kind: str, text: str) -> tuple:
    """("forms", ((form, share or None), ...)) | ("table", name, path) | ("place", side, relation or "") | ("sound", to, left, right)"""
    words = _words(text)
    if not words:
        raise RuleError("no outcome")
    if kind == "sound":
        to, _, around = text.partition("/")
        left, here, right = around.partition("_")
        if around.strip() and not here:
            raise RuleError("the surroundings of a sound need a _")
        return "sound", to.strip(), left.strip(), right.strip()
    if kind == "order":
        if words in (["first"], ["last"]):
            return "place", words[0], ""
        if len(words) == 2 and words[0] in ("before", "after") and words[1] in RELATIONS:
            return "place", *words
        raise RuleError(f"not a place: {text}")
    if words[0] == "copy" and len(words) > 1:
        m = re.fullmatch(r"copy ([a-z_][\w.]*) (-?\d):(-?\d)?(?: ([\d.]+))?", " ".join(words))
        if not m:
            raise RuleError(f"copy needs a path and letters from:to: {text}")
        return "copy", m[1], int(m[2]), int(m[3]) if m[3] else None, float(m[4]) if m[4] else None
    m = re.fullmatch(r"(\w+)\[([\w.]+)\]", text.strip())
    if m:
        return "table", *m.groups()
    forms = []
    for one in _cut(text, "|".__contains__):
        w = _words(one)
        if len(w) not in (1, 2):
            raise RuleError(f"a form and at most its share: {one}")
        forms.append((_bare(w[0]), float(w[1]) if len(w) == 2 else None))
    return "forms", tuple(forms)


def read_line(line: str) -> dict | None:
    """A rule {"id", "kind", "place", "tests", "out"}, a declaration {"declares": ...}, or None for an empty line or a remark."""
    line = line.split("\n")[0].strip()
    if not line or line[0] == "#":
        return None
    line = re.split(r"\s#", line)[0] if '"' not in line else line
    m = re.fullmatch(r"(?:\[([^\]]+)\]\s*)?(\w+)\s*(.*)", line)
    if not m:
        raise RuleError(f"not a rule: {line}")
    name, head, rest = m.groups()
    if head in ("language", "table", "fact"):
        front, _, back = rest.partition("=") if head != "language" else (rest, "", "")
        w = _words(front)
        if head == "language" and w:
            return {"declares": head, "name": w[0], "settings": dict(x.split("=", 1) for x in w[1:])}
        if head == "table" and len(w) == 3 and w[1] == "by":
            entries = [_cut(x, ":".__contains__) for x in _words(back)]
            if any(len(e) != 2 for e in entries):
                raise RuleError(f"a table's entries are KEY:FORM: {line}")
            return {"declares": head, "name": w[0], "by": w[2], "entries": {_bare(k): _bare(v) for k, v in entries}}
        if head == "fact" and len(w) == 2:
            return {"declares": head, "field": w[0], "name": _bare(w[1]), "value": _bare(back.strip())}
        raise RuleError(f"not a {head}: {line}")
    if head not in KINDS:
        raise RuleError(f"no such kind of rule: {head}")
    front, arrow, out = rest.partition("=>")
    place, colon, tests = front.partition(":")
    if not arrow or not colon:
        raise RuleError(f"a rule needs : and =>: {line}")
    r = {"id": name, "kind": head, "place": place.strip(), "tests": (), "out": _outcome(head, out.strip())}
    if head == "sound":
        r["from"] = tests.strip()
    else:
        r["tests"] = tuple(sorted(_test(t) for t in _words(tests)))
    return r


def read(text: str) -> tuple:
    """(declarations, rules) of a whole file; every fault is told with its line."""
    said, rules, faults = [], [], []
    for n, line in enumerate(text.splitlines(), 1):
        try:
            got = read_line(line)
        except ValueError as e:
            faults.append(f"line {n}: {e}")
            continue
        if got:
            (said if "declares" in got else rules).append(got)
    tables = {d["name"] for d in said if d["declares"] == "table"}
    for r in rules:
        faults += [f"{write(r)}: {f}" for f in wrong(r, tables)]
    if faults:
        raise RuleError("\n".join(faults))
    return said, rules


def wrong(r: dict, tables=()) -> list:
    out = []
    if r["kind"] in PLACES and r["place"] not in PLACES[r["kind"]]:
        out.append(f"{r['kind']} needs one of {', '.join(PLACES[r['kind']])}")
    if r["kind"] == "form" and not re.fullmatch(r"\w+\.\w+", r["place"]):
        out.append("form needs CLASS.SIDE")
    if r["kind"] in ("word", "order", "sound") and r["place"]:
        out.append(f"{r['kind']} takes no place")
    if r["out"][0] == "table" and r["out"][1] not in tables:
        out.append(f"no table {r['out'][1]}")
    for path in [t[0] for t in r["tests"]] + ([r["out"][2]] if r["out"][0] == "table" else [r["out"][1]] if r["out"][0] == "copy" else []):
        *way, _ = path.split(".")
        if len(way) > 3 or any(w not in RELATIONS for w in way):
            out.append(f"no such path: {path}")
    return out


def write(x: dict) -> str:
    """The line of a rule or a declaration; read_line gives the same back."""
    if x.get("declares") == "language":
        return " ".join(["language", x["name"], *(f"{k}={v}" for k, v in x["settings"].items())])
    if x.get("declares") == "table":
        return f"table {x['name']} by {x['by']} = " + " ".join(f"{_safe(k)}:{_safe(v)}" for k, v in x["entries"].items())
    if x.get("declares") == "fact":
        return f"fact {x['field']} {_safe(x['name'])} = {_safe(x['value'])}"
    tests = x["from"] if x["kind"] == "sound" else " ".join(_write_test(t) for t in x["tests"])
    kind, *o = x["out"]
    if kind == "forms":
        out = " | ".join(_safe(f) + ("" if share is None else f" {share:g}") for f, share in o[0])
    elif kind == "table":
        out = f"{o[0]}[{o[1]}]"
    elif kind == "copy":
        out = f"copy {o[0]} {o[1]}:{'' if o[2] is None else o[2]}" + ("" if o[3] is None else f" {o[3]:g}")
    elif kind == "place":
        out = " ".join(w for w in o if w)
    else:
        out = o[0] + (" / " + " ".join(w for w in (o[1], "_", o[2]) if w) if o[1] or o[2] else "")
    front = " ".join(w for w in (f"[{x['id']}]" if x["id"] else "", x["kind"], x["place"]) if w)
    return " ".join(w for w in (front, ":", tests, "=>", out) if w)


CLASSES = {"adj": "describing word"}


def _write_test(t: tuple) -> str:
    path, op, values = t
    if op[0] in "<>":
        return f"{path}{op}{values[0]:g}"
    front, end = "*" * op.endswith("^"), "*" * op.endswith("*")
    return path + op.rstrip("*^") + "|".join(front + _safe(v) + end for v in values)


def say(r: dict) -> str:
    """The rule as an English sentence, always made from the rule."""
    def path(p):
        if p in ("person", "tense", "voice", "object"):
            return f"its {p}"
        *way, field = p.split(".")
        if way[:1] == ["stem"]:
            return "its stem"
        if field in ("form", "begins", "ends"):
            field = None
        whose = RELATIONS[way[0]] + "".join(f", {RELATIONS[w]}" for w in way[1:]) if way else "the word"
        return whose if field is None else f"the {field.replace('_', ' ')} of {whose}"

    def test(t):
        p, op, values = t
        if op == "?":
            return f"{path(p)} is known"
        if op[0] in "<>":
            return f"{path(p)} is at {'least' if op[0] == '>' else 'most'} {values[0]:g}"
        if op in ("=*", "!=*", "=^", "!=^"):
            values = [f"{v}-" if op[-1] == "*" else f"-{v}" for v in values]
        does = {"=": "is", "!=": "is not", "=*": "begins with", "!=*": "does not begin with", "=^": "ends with", "!=^": "does not end with"}[op]
        return f"{path(p)} {does} {' or '.join(values)}"

    kind, *o = r["out"]
    if kind == "sound":
        around = " and ".join(w for w in (f"after {o[1]}" if o[1] else "", f"before {o[2]}" if o[2] else "") if w)
        return f"{r['from']} becomes {o[0]}" + (f" {around}" if around else "") + "."
    if kind == "forms":
        first, *rest = [("nothing" if f == "-" else f'"{f}"') for f, _ in o[0]]
        what = first + (f" (sometimes {', '.join(rest)})" if rest else "")
    elif kind == "table":
        what = f"the entry of the table {o[0]} for {path(o[1])}"
    elif kind == "copy":
        part = (f"the last {-o[1]} letters" if o[1] < -1 else "the last letter") if o[2] is None else f"the first {o[2]} letters" if not o[1] and o[2] > 1 else "the first letter" if (o[1], o[2]) == (0, 1) else f"all but the last {-o[2] if o[2] < -1 else 'letter'}" if not o[1] and o[2] < 0 else f"the letters {o[1] + 1} to {o[2]}"
        what = f"{part} of {path(o[0])}".replace("the link of ", 'the "of" that goes with ')
    else:
        what = f"{o[0]} {RELATIONS[o[1]]}" if o[1] else f"{o[0]} in its clause"
    when = f"If {' and '.join(map(test, r['tests']))}, " if r["tests"] else "In general, "
    where = {"word": "the word is written as ", "order": "the word stands ", "add": {"before": "before the word comes ", "after": "after the word comes ", "link": "between the word and the one it belongs to comes "}.get(r["place"]),
             "form": "the {} has at its {} ".format(*(CLASSES.get(w, w) for w in (r["place"].split(".") + ["", ""])[:2]))}[r["kind"]]
    return when + where + what + "."


def value(word: dict, path: str) -> str:
    """A field of a source word, a dict in which a relation holds another such dict."""
    *way, field = path.split(".")
    for w in way:
        word = (word or {}).get(w)
    v = (word or {}).get(field)
    return "-" if v is None or v == "" else v


def holds(t: tuple, word: dict) -> bool:
    path, op, values = t
    v = value(word, path)
    if op == "?":
        return v != "-"
    if op[0] in "<>":
        return v != "-" and (float(v) >= values[0] if op[0] == ">" else float(v) <= values[0])
    hit = v != "-" and (str(v).startswith(values) if op.endswith("*") else str(v).endswith(values)) if op[-1] in "*^" else str(v) in values
    return hit == (op[0] == "=")


def decide(rules, word: dict, tables=None) -> tuple | None:
    """(rule, what it writes) for rules of ONE decision: the last that matches; None where none does. A table without an entry for the
    word, and a copy from nothing, do not match."""
    for r in reversed(rules):
        if all(holds(t, word) for t in r["tests"]):
            kind, *o = r["out"]
            if kind == "table":
                got = tables[o[0]]["entries"].get(str(value(word, o[1])))
            elif kind == "copy":
                whole = str(value(word, o[0]))
                got = None if whole == "-" else whole[o[1]:o[2]]
            else:
                got = o[0][0][0] if kind == "forms" else tuple(o)
            if got is not None:
                return r, got
    return None
