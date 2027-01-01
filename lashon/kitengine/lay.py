"""A kit laid over the build of another aligner, from plain files: the words it left open get a source word where the kit names one.

  lay KIT WORDS.tsv LINKS.tsv OUT      ->  OUT/kit-links.tsv, OUT/kit-links.json
    words.tsv      verse (as the source counts it, "MRK 1:1"), t, p, part, token: the parts of every token, in the order of the text
    links.tsv      verse, t, p, source (word id of the source tree), state (held | dropped), runs: what the build holds, and what it made and let go
    kit-links.tsv  verse, t, source, kit_row (renders:NAME), weight, how (new: found by the kit alone; raised: a dropped link the kit speaks for)

Nothing the build holds is changed. A token with a held link on any of its parts is not touched; a source word that is held is not given out again, and none
is given to two tokens: the surest line chooses first. Only the kit's renders.tsv speaks here: the lines that name a source word for a form or a stem.
Which part of the token takes the link is the builder's to say. The words are compared as the kit was learned: small letters, one form of every sign.
The source set is told as for every command (--source=hbo for the Tanakh); books it does not have are passed over, so one pair of files may hold a whole Bible. Its verses are taken from the word ids, so as the source counts them."""
import csv, hashlib, json, tempfile, unicodedata, collections as C
from pathlib import Path
from . import dictionary, engine, kitcard, onboard

WORDS, LINKS, OUT = ["verse", "t", "p", "part", "token"], ["verse", "t", "p", "source", "state", "runs"], ["verse", "t", "source", "kit_row", "weight", "how"]
form = lambda w: unicodedata.normalize("NFC", w).lower()

def rows(path, cols):
    with open(path, encoding="utf-8") as f:
        head = next(f).rstrip("\n").split("\t")
        if head[:len(cols)] != cols: raise SystemExit(f"{path}: the columns are not {' '.join(cols)}")      # further columns behind them (a piece's slot) are not read
        for n, l in enumerate(f, 2):
            z = l.rstrip("\n").split("\t")
            if len(z) != len(head): raise SystemExit(f"{path}, line {n}: {len(z)} cells")
            yield dict(zip(cols, z))

def by_ids(src):
    """The source's words under the verses their ids say."""
    src.place = {}; src.byverse = C.defaultdict(list)
    for g in src.w: src.byverse[str(int(g[1:3])), str(int(g[3:6])), str(int(g[6:9]))].append(g)
    src.own_verse, src.verse_of = src.byverse, {}; return src

def read(words, links, src):
    """-> (tokens {(verse, t): word}, held {token: {source}}, dropped {token: {source}})"""
    T = {}; held, dropped = C.defaultdict(set), C.defaultdict(set); books = {onboard.BOOKS[int(b) - 1] for b, _, _ in src.byverse}
    for r in rows(words, WORDS):
        if r["verse"].split(" ")[0] not in books: continue          # a book of the other source: another kit's
        k = r["verse"], int(r["t"])
        if T.setdefault(k, form(r["token"])) != form(r["token"]): raise SystemExit(f"{words}: two tokens at {k}")
    for r in rows(links, LINKS):
        if r["verse"].split(" ")[0] not in books: continue
        k = r["verse"], int(r["t"])
        if k not in T: raise SystemExit(f"{links}: a link on {k}, which is not among the words")
        if r["source"] not in src.w: raise SystemExit(f"{links}: {r['source']} is not a word of the source tree")
        if r["state"] not in ("held", "dropped"): raise SystemExit(f"{links}: state {r['state']}")
        (held if r["state"] == "held" else dropped)[k].add(r["source"])
    return T, held, dropped

def tree(folder, T, held, dropped):
    """The build in the form the engine reads: words, held links (sureness 3), dropped ones (0). -> {unit: token}"""
    H = ["1", "8", "60", "64", "65", "67", "78", "79", "80", "81", "98"]; F = {}; at = {}; folder = Path(folder); order = {b: i for i, b in enumerate(onboard.BOOKS, 1)}
    def place(k): b, cv = k[0].split(" "); c, v = cv.split(":"); return order[b], int(c), int(v), k[1]
    with open(folder / "words.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(H) + "\n")
        for k in sorted(T, key=place):
            b, c, v, t = place(k); u = f"{b:02d}{c:03d}{v:03d}{t + 1:03d}00"; at[u] = k
            if t > 998: raise SystemExit(f"more than 999 tokens in {k[0]}")
            f.write("\t".join(map(str, (u, 0, 0, 0, 0, F.setdefault(T[k], len(F) + 1), b, c, v, t + 1, u))) + "\n"); n = 0
            for L, s in ((held, 3), (dropped, 0)):
                for g in sorted(L.get(k, ())): n += 1; f.write("\t".join(map(str, (int(u) + n, 0, g, s, 1, 0, b, c, v, t + 1, u))) + "\n")
    (folder / "forms.tsv").write_text("form\tletters\n" + "".join(f"{i}\t{w}\n" for w, i in F.items()), encoding="utf-8"); return at

def main(kit, words, links, out):
    out, kit = Path(out), Path(kit)
    if out.exists(): raise SystemExit(f"exists: {out}")
    bad = kitcard.check(kit, program=False)
    if bad: raise SystemExit(f"{kit}: " + "; ".join(bad))
    if not (kit / "renders.tsv").exists(): raise SystemExit(f"{kit}: no renders.tsv")
    card = json.load(open(kit / "kit.json", encoding="utf-8"))["card"]; src = by_ids(engine.Source(engine.SET["paths"]["source_tree"])); T, held, dropped = read(words, links, src)
    if card["learned from"][0]["source"] != engine.SET["answers"]["source_edition"]: raise SystemExit(f"the kit was learned beside {card['learned from'][0]['source']}, the source set here is {engine.SET['answers']['source_edition']}")
    k = engine.Kit(kit); names = {r["row"] for r in csv.DictReader(open(kit / "renders.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)}; k.rules = [r for r in k.rules if r["id"] in names]; k.exceptions = []
    raises = {r["id"] for r in k.rules if any(a[0] == "dropped" for a in r["body"])}
    with tempfile.TemporaryDirectory(prefix="lashon-lay-") as d: at = tree(d, T, held, dropped); t = engine.Text(d)
    run = engine.Run(t, k, src).run(); taken = {g for s in held.values() for g in s}; offers = []
    for i, d in run.rows.items():
        key = at[t.units[i][0]]
        if held.get(key): continue
        for (_, vals), sups in d.items():
            g = dict(vals).get("60")
            if g and g not in taken: w, name = max((s[1], s[0]) for s in sups); offers.append((-w, i, g, name, key))
    got = {}
    for w, i, g, name, key in sorted(offers):
        if key not in got and g not in taken: got[key] = (g, name, -w); taken.add(g)
    out.mkdir(parents=True); order = {k_: n for n, k_ in enumerate(at.values())}; how = C.Counter()
    with open(out / "kit-links.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(OUT) + "\n")
        for key in sorted(got, key=order.get): g, name, w = got[key]; h = "raised" if name in raises else "new"; how[h] += 1; f.write("\t".join(map(str, (*key, g, f"renders:{name}", w, h))) + "\n")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(); open_ = sum(1 for k_ in T if not held.get(k_))
    rep = {"what": "links a kit gives to the open tokens of a build", "kit": {"id": card["id"], "twin": card["twin"], "sha256 of kit.json": sha(kit / "kit.json")}, "applied by": kitcard.applied_by(), "from": {"words": sha(words), "links": sha(links)},
           "kit-links.tsv": sha(out / "kit-links.tsv"), "counts": {"tokens": len(T), "open before": open_, "given by the kit": len(got), "still open": open_ - len(got), **how}}
    json.dump(rep, open(out / "kit-links.json", "w", encoding="utf-8"), indent=1); return rep

OPINION = ["verse", "t", "p", "source", "runs", "kit_row", "opinion"]

def opinion(kit, words, links, out, most=2):
    """opinion KIT WORDS.tsv LINKS.tsv OUT -> OUT/kit-opinion.tsv, OUT/kit-opinion.json: the kit's word on the links the build holds from at most `most` runs.
    supported: a line of the kit says this form renders this dictionary word; doubted: it has lines for the form, but only for other words; none: no line for the
    form. A mark, no more: no link is changed. The kit speaks of whole tokens, so a link on a part gets the word on its token."""
    out, kit = Path(out), Path(kit)
    if out.exists(): raise SystemExit(f"exists: {out}")
    bad = kitcard.check(kit, program=False)
    if bad: raise SystemExit(f"{kit}: " + "; ".join(bad))
    card = json.load(open(kit / "kit.json", encoding="utf-8"))["card"]; src = by_ids(engine.Source(engine.SET["paths"]["source_tree"]))
    if card["learned from"][0]["source"] != engine.SET["answers"]["source_edition"]: raise SystemExit(f"the kit was learned beside {card['learned from'][0]['source']}, the source set here is {engine.SET['answers']['source_edition']}")
    T, _, _ = read(words, links, src); table = lambda n: csv.DictReader(open(kit / n, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
    F = {r["form"]: r["letters"] for r in table("forms.tsv")}; L = C.defaultdict(dict); books = {onboard.BOOKS[int(b) - 1] for b, _, _ in src.byverse}; how = C.Counter()
    for r in table("renders.tsv"):
        if r["key"] == "form" and r["source"] not in ("", "0"):
            d, k = L[F[r["form"]]], (r["source"], r["letter"] or "0"); d[k] = max(d.get(k, (-1, "")), (int(r["weight"]), r["row"]))
    out.mkdir(parents=True)
    with open(out / "kit-opinion.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(OPINION) + "\n")
        for r in rows(links, LINKS):
            if r["state"] != "held" or int(r["runs"]) > most or r["verse"].split(" ")[0] not in books: continue
            w = src.w[r["source"]]; d = L.get(T[r["verse"], int(r["t"])]); k = w.get("6", "0"), w.get("7", "0") or "0"
            o, row = ("none", "") if not d else ("supported", d[k][1]) if k in d else ("doubted", max(d.values())[1]); how[f"{r['runs']} {o}"] += 1
            f.write("\t".join((r["verse"], r["t"], r["p"], r["source"], r["runs"], f"renders:{row}" if row else "", o)) + "\n")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    rep = {"what": "a kit's word on held links; a mark, no link is changed", "kit": {"id": card["id"], "twin": card["twin"], "sha256 of kit.json": sha(kit / "kit.json")}, "applied by": kitcard.applied_by(),
           "from": {"words": sha(words), "links": sha(links)}, "kit-opinion.tsv": sha(out / "kit-opinion.tsv"), "counts (runs, opinion)": dict(sorted(how.items()))}
    json.dump(rep, open(out / "kit-opinion.json", "w", encoding="utf-8"), indent=1); return rep
