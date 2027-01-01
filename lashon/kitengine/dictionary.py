"""The dictionary of a kit as two tables (kit format 2). A learned kit is for the most part one sentence said again and again with other
numbers: "this form is such and such", "this form renders this word of the source". The sentence is written ONCE, in shapes.lisp; a table row
holds the numbers:
  is.tsv       what a form is: needs the word alone, no source beside it          (the LANGUAGE part of a kit, with rules.lisp)
  renders.tsv  which source word a form or stem renders: works beside a source    (the TIE part of a kit)
  shapes.lisp  (order KIND ...) the kinds in the order they were learned; (shape KIND (table T) (key form|stem) (block N) (if ...) (then ...)),
               with F the form's number, D the source word's, VALUES the row's field = value pairs
  rules.lisp   everything else: the grammar
A row says exactly what the line said that it stands for: `lines` gives the lines back, letter for letter, and `write` refuses a table that does
not. Which kinds go into which table: settings, "dictionary". A kit without shapes.lisp (written by hand, or of format 1) is read as before."""
import re
from pathlib import Path
from . import sexp

# A dictionary word of the source is a number (field 6) AND, in Hebrew and Aramaic, a letter (field 7): 790 numbers stand for more than one word.
# Inside the engine the two are one number, letter * LETTER + number, in the place of field 6, so that nothing can mix two words up; written down
# (kits, trees) they are always the two fields. A kit line with (6 n) and no (7 l) means the word without a letter.
LETTER = 10 ** 6
code = lambda n, letter: int(letter) * LETTER + int(n)
def joined(x):
    """A line as it is written -> as the engine holds it."""
    if not isinstance(x, list): return x
    f = {y[0]: y for y in x if isinstance(y, list) and len(y) == 2 and y[0] in (6, 7) and number(y[1])}
    if len(f) == 2: x = [[6, code(f[6][1], f[7][1])] if y is f[6] else y for y in x if y is not f[7]]
    return [joined(y) for y in x]
def parted(x):
    """A line as the engine holds it -> as it is written."""
    if not isinstance(x, list): return x
    out = []
    for y in x:
        if isinstance(y, list) and len(y) == 2 and y[0] == 6 and number(y[1]) and y[1] >= LETTER: out += [[6, y[1] % LETTER], [7, y[1] // LETTER]]
        else: out.append(parted(y))
    return out

COLS = ["row", "key", "form", "source", "letter", "values", "weight", "seen", "of", "sure", "origin"]
kind = lambda rid: re.sub(r"-\d+$", "", str(rid))
number = lambda v: isinstance(v, int)

def apart(line):
    """A line as (its shape, its numbers); None if it is not of the kind that can stand in a table."""
    d = {y[0]: y[1:] for y in line[2:]}
    if line[0] != "rule" or [y[0] for y in line[2:]] != ["block", "if", "then", "weight", "seen", "sure", "origin"]: return None
    body, then = d["if"], d["then"]
    if body[0][0] not in ("form", "starts") or not number(body[0][2]) or len(then) != 1 or then[0][0] != "row": return None
    src, let = [], []
    def out(y):
        if not isinstance(y, list): return y
        if y[:1] == [6] and len(y) == 2 and number(y[1]): src.append(y[1]); return [6, "D"]
        got = [out(z) for z in y]
        if y[:1] == ["src"]: let.extend(z[1] for z in y[2:] if isinstance(z, list) and len(z) == 2 and z[0] == 7 and number(z[1])); got = [z for z in got if not (isinstance(z, list) and len(z) == 2 and z[0] == 7 and number(z[1]))]
        return got
    rest = [out(a) for a in body[1:]]; head = then[0]
    vals = [v for v in head[2:] if number(v[0]) and v[0] != 97 and number(v[1])]
    if len(src) > 1 or head[2:2 + len(vals)] != vals: return None
    shape = [["block", *d["block"]], ["if", [body[0][0], body[0][1], "F", *body[0][3:]], *rest], ["then", [head[0], head[1], *(["VALUES"] if vals else []), *head[2 + len(vals):]]]]
    return shape, dict(form=body[0][2], source=src[0] if src else "", letter=(let[0] if let else 0) if src else "", vals=vals, weight=d["weight"][0], seen=d["seen"][0], sure=d["sure"][0], origin=d["origin"][0])

def together(rid, shape, r):
    def fill(y):
        if isinstance(y, list):
            o = []
            for z in y: o += r["vals"] if z == "VALUES" else [[6, r["source"]]] + ([[7, r["letter"]]] if r["letter"] else []) if z == [6, "D"] else [fill(z)]
            return o
        return r["form"] if y == "F" else y
    return ["rule", rid, *fill(shape), ["weight", r["weight"]], ["seen", r["seen"]], ["sure", r["sure"]], ["origin", r["origin"]]]

def note(rid, letters, line, seen, of):
    """The line of words above a kit line, made again from the row."""
    from . import names
    if not hasattr(note, "tbl"): note.tbl = names.load_names()
    head = [(str(v[0]), str(v[1])) for v in line[4][1][2:] if v[0] != "at"]
    said = names.say([(f, v) for f, v in head if not v.startswith("?") and f != "60"], note.tbl)
    return f"{kind(rid)} '{letters}': {said}{' + a link' if any(f == '60' for f, _ in head) else ''} ({seen} of {of}, holds {seen / of:.0%})"

def write(folder, out, tables):
    """out: [(note, line)] as learned; tables: {table: [kinds]}. Writes rules.lisp and, for the kinds named, the tables. -> rows per table"""
    folder = Path(folder); where = {k: t for t, ks in tables.items() if not t.startswith("about") for k in ks}; order = list(dict.fromkeys(kind(l[1]) for _, l in out)); shapes, rows = {}, {}
    for k in order:
        if k not in where: continue
        got = [(l, apart(l), re.search(r"\((\d+) of (\d+), holds", n)) for n, l in out if kind(l[1]) == k]
        if any(a is None or m is None for _, a, m in got) or len({sexp.dump(a[0]) for _, a, _ in got}) != 1: continue      # not one sentence: it stays a rule
        shapes[k] = got[0][1][0]; rows[k] = [(l[1], a[1], int(m.group(2))) for l, a, m in got]
    with open(folder / "rules.lisp", "w", encoding="utf-8") as f:
        for n, l in out:
            if kind(l[1]) not in shapes: f.write(n + "\n" + sexp.dump(l) + "\n")
    if not shapes: return {}
    with open(folder / "shapes.lisp", "w", encoding="utf-8") as f:
        f.write("; the sentence behind each kind of table row; F the form's number, D the source word's, VALUES the row's field = value pairs\n" + sexp.dump(["order", *order]) + "\n")
        for k, s in shapes.items(): f.write(sexp.dump(["shape", k, ["table", where[k]], ["key", "form" if s[1][1][0] == "form" else "stem"], *s]) + "\n")
    count = {}
    for t in dict.fromkeys(where[k] for k in shapes):
        with open(folder / f"{t}.tsv", "w", encoding="utf-8") as f:
            f.write("\t".join(COLS) + "\n")
            for k in shapes:
                if where[k] != t: continue
                key = "form" if shapes[k][1][1][0] == "form" else "stem"
                for rid, r, of in rows[k]:
                    f.write("\t".join(str(x) for x in (rid, key, r["form"], r["source"], r["letter"], " ".join(f"{a}={b}" for a, b in r["vals"]), r["weight"], r["seen"], of, r["sure"], r["origin"])) + "\n"); count[t] = count.get(t, 0) + 1
    back = [sexp.dump(l) for l, _ in lines(folder, notes=False)]
    if back != [sexp.dump(l) for _, l in out]: raise SystemExit(f"{folder}: the tables do not give the learned lines back")
    return count

def lines(folder, notes=True):
    """Every line of a kit, [(line, note)], in the order learned, whichever way it is written."""
    folder = Path(folder); p = folder / "rules.lisp"; R = sexp.parse(open(p, encoding="utf-8").read()) if p.exists() else []
    if not (folder / "shapes.lisp").exists(): return R
    top = [x for x, _ in sexp.parse(open(folder / "shapes.lisp", encoding="utf-8").read())]; order = next(x[1:] for x in top if x[0] == "order"); shapes = {}; tabs = []
    for x in top:
        if x[0] == "shape": shapes[x[1]] = x[4:]; tabs.append(x[2][1])
    by = {}
    for l, n in R: by.setdefault(kind(l[1]), []).append((l, n))
    letters = dict(l.rstrip("\n").split("\t")[:2] for l in list(open(folder / "forms.tsv", encoding="utf-8"))[1:]) if notes else {}
    for t in dict.fromkeys(tabs):
        with open(folder / f"{t}.tsv", encoding="utf-8") as f:
            if next(f).rstrip("\n").split("\t") not in (COLS, [*COLS, "slot"]): raise SystemExit(f"{folder}/{t}.tsv: not the columns of this format")
            for l in f:
                c = dict(zip(COLS, l.rstrip("\n").split("\t"))); k = kind(c["row"])
                if c["key"] == "piece": continue      # format 3: what a piece of a word renders makes no row of a tree (pieces.py)
                r = dict(form=int(c["form"]), source=int(c["source"]) if c["source"] else "", letter=int(c["letter"]) if c["letter"] else "", vals=[[int(a) for a in v.split("=")] for v in c["values"].split()], weight=int(c["weight"]), seen=int(c["seen"]), sure=int(c["sure"]), origin=int(c["origin"]))
                x = together(c["row"], shapes[k], r); by.setdefault(k, []).append((x, note(c["row"], letters[c["form"]], x, r["seen"], int(c["of"])) if notes else ""))
    known = set(order)
    return [y for k in order for y in by.get(k, [])] + [y for k, L in by.items() if k not in known for y in L]

def text(folder):
    """The whole kit as lines of the kit language, as format 1 wrote it."""
    return "".join((f"; {n}\n" if n else "") + sexp.dump(l) + "\n" for l, n in lines(folder))
