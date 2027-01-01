"""The language's own order of two words that belong together, counted from the translated text: a table of the kit, orders.tsv.

  orders RUN KIT      ->  KIT/orders.tsv

For every word of the source that hangs on another (field 76), with both tied surely to one word each of the translation: does the depending word stand
before the one it hangs on? A translation may simply keep the source's order, so the places where the source has it before and those where it has it after are
counted apart, and the language's own order is the mean of the two shares. Where the source has only one of the two, the row says so (sides 1).

  orders.tsv   class, head_class (field 8), role (84), relation (85), before, of_before (the source has it before: it stands before in the translation / of),
               after, of_after (the source has it after: it stands before in the translation / of), share (per thousand), sides, order: 1 before, 2 after, 3 both
Numbers only, no letters. A row needs `least` cases on a side to count that side."""
import collections as C, json
from pathlib import Path
from . import engine, sexp
R = {"least": 10, "before": 600, "after": 400, "sure": ("2", "3")}
HEAD = ["class", "head_class", "role", "relation", "before", "of_before", "after", "of_after", "share", "sides", "order"]

def head_of(source):
    """{source word: the word it hangs on}. A joining word hangs on the later of the two it joins, in every source: a tree that hangs it on the
    first one ("A <- and, A <- B") is read as "B <- and": the nearest word after it that is joined (relation 4) to the same head takes its place."""
    own = {g: w["76"] for g, w in source.items() if w.get("76")}; after = C.defaultdict(list)
    for g, h in own.items():
        if source[g].get("85") == "4": after[h].append(g)
    k = lambda g: (len(g), g)
    for g, h in list(own.items()):
        if source[g].get("8") == "51" and k(h) < k(g):
            z = [x for x in after[h] if k(x) > k(g)]
            if z: own[g] = min(z, key=k)
    return own

def places(tree):
    """{source word: {(book, chapter, verse, place)}} of the sure ties of a tree."""
    at = C.defaultdict(set)
    with open(Path(tree) / "words.tsv", encoding="utf-8") as f:
        ix = {x: i for i, x in enumerate(next(f).rstrip("\n").split("\t"))}; g, s, w, v = ix["60"], ix["64"], ix["65"], [ix[x] for x in ("78", "79", "80", "81")]
        for l in f:
            r = l.rstrip("\n").split("\t")
            if r[g] != "0" and r[w] == "1" and r[s] in R["sure"]: at[r[g]].add(tuple(int(r[i]) for i in v))
    return at

def count(source, at):
    """-> {(class, head class, role, relation): [before, of, after, of]}"""
    n = C.defaultdict(lambda: [0, 0, 0, 0]); own = head_of(source)
    for g, w in source.items():
        h = own.get(g); H = source.get(h)
        if not H or len(at.get(g, ())) != 1 or len(at.get(h, ())) != 1: continue
        a, b = next(iter(at[g])), next(iter(at[h]))
        if a[:3] != b[:3] or a == b: continue
        z = n[w.get("8") or "0", H.get("8") or "0", w.get("84") or "0", w.get("85") or "0"]; i = 0 if g < h else 2; z[i] += a < b; z[i + 1] += 1
    return n

def own(z):
    """(share per thousand, sides, order) of one count, or None when too little stands there."""
    s = [z[i] / z[i + 1] for i in (0, 2) if z[i + 1] >= R["least"]]
    if not s: return None
    x = round(1000 * sum(s) / len(s)); return x, len(s), 1 if x >= R["before"] else 2 if x <= R["after"] else 3

def points(table, questions=None):
    """[(a public list's number, share, where it is read from, its answer)]: what the order of the words says about the language, by the `order` and `verb-place` lines of the questions file."""
    from . import asker
    with open(table, encoding="utf-8") as f: h = next(f).rstrip("\n").split("\t"); T = [dict(zip(h, l.rstrip("\n").split("\t"))) for l in f]
    def place(o):
        z = [0, 0, 0, 0]
        for r in T:
            if all(r[c] in {str(x) for x in o[k]} for k, c in (("class", "class"), ("head", "head_class"), ("role", "role"), ("relation", "relation")) if k in o): z = [a + int(r[c]) for a, c in zip(z, ("before", "of_before", "after", "of_after"))]
        return own(z) if z[1] + z[3] >= (o["least"][0] if "least" in o else R["least"]) else None
    out = []
    for e, _ in sexp.parse(Path(questions or asker.file()).read_text(encoding="utf-8")):
        if e[0] == "order":
            o = {x[0]: x[1:] for x in e[2:] if x[0] != "says"}; p = place(o)
            if p: out += [(e[1], p[0], "order", a) for _, a, when in (x for x in e[2:] if x[0] == "says") if when == ("before", "after", "either")[p[2] - 1]]
        if e[0] == "verb-place":
            o = {x[0]: x[1:] for x in e[3:]}; s, t = (place({"class": (10, 11), "head": (20,), "role": o[k]}) for k in ("subject", "object"))
            if s and t:
                is_ = "first" if s[0] < 500 and t[0] < 500 else "middle" if s[0] >= 500 > t[0] else "last" if s[0] >= 500 else None      # the object before and the subject after the verb: none of the three
                out.append((e[1], min(max(x[0], 1000 - x[0]) for x in (s, t)), "verb-place", int(e[2] == is_)))      # the share: how firm the less firm of the two orders is
    return out

def main(run, kit):
    n = count(engine.Source(engine.SET["paths"]["source_tree"]).w, places(Path(run) / "tree")); kit = Path(kit); rows = []
    if (kit / "orders.tsv").exists(): raise SystemExit(f"exists: {kit / 'orders.tsv'}")
    for k in sorted(n, key=lambda k: tuple(map(int, k))):
        o = own(n[k])
        if o: rows.append((*k, *n[k], *o))
    (kit / "orders.tsv").write_text("\t".join(HEAD) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8")
    return {"rows": len(rows), "with both sides": sum(r[9] == 2 for r in rows), "by order": dict(C.Counter(r[10] for r in rows))}
