"""The word class of a form the text never showed, and the case of a noun: what its beginning and its ending say, learned from the forms of the text whose links agree.

  classes TREE OUT.tsv      TREE: a finished tree folder (forms.tsv, words.tsv)

OUT.tsv: asks (class, case), where (beginning, ending, stem), letters, values (8=CLASS, names count as nouns; 14=CASE, or the source's preposition that the noun's form
stands for: 6=WORD 8=50, as many languages say `in` by an ending), weight (thousandths), seen, of. Counted are dictionary WORDS of the
source (each once), not forms and not running words: ten forms of one verb say of its first letters what one says. A beginning of 4 letters or more may also be a stem;
then its forms are counted (where = stem). The weight is the lower bound of the share (Wilson): few cases weigh little. Lines under `least` are left out: on text outside the Bible
they were right no more often than calling every new word a noun. Of all lines that fit a form the heaviest speaks. A line is left out only where a shorter one that always speaks with it weighs as much.
Nothing about any language is given: a language that marks its verbs at the front gets its lines from the beginnings."""
import csv, math, zlib, collections as C
from pathlib import Path

R = {"links": 2, "agree": .7, "ending": (1, 8, 5), "beginning": (1, 8, 5), "stem": (4, 10, 2), "least": .7, "case": ((.7, .6, .5), .8), "z": 1.28}      # shortest, longest, seen on so many; case: the lowest of these weights at which word families kept back are right so often

def low(a, n, z=R["z"]):
    p = a / n; return (p + z * z / 2 / n - z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n)

def value(src, before, g, ask):
    """What a source word gives a form: its class, or, if it is a noun, the preposition that hangs on it, else its case."""
    d = src[g]; c = d.get("8", "0")
    if ask == "class": return None if c == "0" else "8=10" if c == "11" else "8=" + c
    return None if c not in ("10", "11") or d.get("14", "0") == "0" else f"6={before[g]} 8=50" if g in before else "14=" + d["14"]

def forms(tree, source=None, ask="class"):
    """{form: (value, dictionary word of the source)} of the forms whose sure links agree."""
    if source is None:
        from . import engine
        source = engine.Source(engine.SET["paths"]["source_tree"])
    src = source.w; before = {d["76"]: d["6"] for d in src.values() if d.get("8") == "50" and d.get("76", "0") != "0"}
    csv.field_size_limit(10 ** 9); letters = {}
    with open(Path(tree) / "forms.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            z = l.rstrip("\n").split("\t")
            if len(z) > 1: letters[z[0]] = z[1]
    g = csv.reader(open(Path(tree) / "words.tsv", encoding="utf-8"), delimiter="\t", quoting=3); ix = {h: i for i, h in enumerate(next(g))}; form = {}; n = C.defaultdict(C.Counter); word = C.defaultdict(C.Counter)
    for r in g:
        if r[0] == r[ix["98"]]: form[r[0]] = letters.get(r[ix["67"]], "")
        elif r[ix["60"]] in src and r[ix["64"]] in ("2", "3") and r[ix["40"]] != "3":
            f = form[r[ix["98"]]]; n[f][value(src, before, r[ix["60"]], ask)] += 1; word[f][src[r[ix["60"]]].get("6", "0")] += 1
    out = {}
    for f, c in n.items():
        if len(f) < 2 or any(x.isdigit() for x in f): continue
        t = sum(c.values()); said = C.Counter({k: a for k, a in c.items() if k}); m = sum(said.values())
        if m < R["links"] or m < R["agree"] * t: continue
        k, a = said.most_common(1)[0]
        if a >= R["agree"] * m: out[f] = k, word[f].most_common(1)[0][0]
    return out

def affixes(f):
    part = lambda side: range(R[side][0], min(R[side][1], len(f) - (side == "ending")) + 1)
    return [("ending", f[-k:]) for k in part("ending")] + [(side, f[:k]) for side in ("beginning", "stem") for k in part(side)]

def learn(known, least=None, stems=True):
    """stems: a stem says a word's class; it says nothing of its case."""
    n = C.defaultdict(lambda: C.defaultdict(C.Counter))
    for f, (c, word) in known.items():
        for x in affixes(f):
            if stems or x[0] != "stem": n[x][f if x[0] == "stem" else word][c] += 1
    got = {}
    for (side, x), words in n.items():
        c = C.Counter(y.most_common(1)[0][0] for y in words.values()); k, a = c.most_common(1)[0]; t = sum(c.values())
        if t >= R[side][2] and low(a, t) >= (R["least"] if least is None else least): got[side, x] = (low(a, t), k, a, t)
    less = lambda side, x: [x[i:] for i in range(1, len(x))] if side == "ending" else [x[:i] for i in range(1, len(x))]
    return {(s, x): v for (s, x), v in got.items() if not any((s, y) in got and got[s, y][0] >= v[0] for y in less(s, x))}

def say(lines, f):
    """(weight, class) of a form, or None."""
    z = [lines[x] for x in affixes(f) if x in lines]
    return max(z)[:2] if z else None

def bar(known):
    """The lowest weight of the settings at which whole families of words kept back (by their first 4 letters) still come out right."""
    bars, right = R["case"]; back = {f for f in known if zlib.crc32(f[:4].encode()) % 5 == 0}; lines = learn({f: v for f, v in known.items() if f not in back}, min(bars), stems=False); best = None
    said = [(x[0], x[1] == known[f][0]) for f in back for x in [say(lines, f)] if x]
    for b in bars:
        z = [ok for w, ok in said if w >= b]
        if z and sum(z) >= right * len(z): best = b
    return best

def main(tree, out):
    assert not Path(out).exists(), out
    from . import engine
    source = engine.Source(engine.SET["paths"]["source_tree"]); rep = {}
    with open(out, "w", encoding="utf-8") as f:
        f.write("asks\twhere\tletters\tvalues\tweight\tseen\tof\n")
        for ask in ("class", "case"):
            known = forms(tree, source, ask); least = R["least"] if ask == "class" else bar(known); lines = learn(known, least, stems=ask == "class") if least else {}
            rep[ask] = {"forms": len(known), "least": least, "lines": len(lines), "values": dict(C.Counter(v[1] for v in lines.values()).most_common(8))}
            for (s, x), (w, k, a, t) in sorted(lines.items(), key=lambda z: (-z[1][0], z[0])): f.write(f"{ask}\t{s}\t{x}\t{k}\t{round(w * 1000)}\t{a}\t{t}\n")
    return rep
