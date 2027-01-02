"""Kit format 3: what a kit says of the PIECES of words, beside what it says of whole forms. Written into a finished kit, before its card.

  renders.tsv   further rows with key `piece`: the piece (its letters and what it is in its word, column `slot`: prefix, stem, suffix) renders this word of the source
  says.tsv      what a piece says beyond a word: field=value pairs (a person, more than one, a case, a future, a command, the word for 'not');
                where: 0 the piece stands in the word itself, 1 the small word before it, 2 the small word after it;
                question: the stored question it answers (data/questions.lisp)
  yes.tsv       what the language surely has, by the numbers of a public list of questions, and its answer (asker.py; a no only where silence means one; orders.py for the order of words)
  newforms.tsv  for a form the text never showed: what its ending or beginning says, by its letters; of several rows for one form the highest share speaks (newforms.py)
  doubled.tsv   words that are another word doubled, whole or by a syllable, with the plain word and the class of source word they stand for (itself.py)
  agreeing.tsv  forms of 'this' and of describing words that go with one thing or with many (itself.py)
  when.tsv      for a piece that stands in some places and not in others: the facts of the source that decide, one line for each leaf of the rule (when.py)
  nouns.tsv     only in a language with noun classes or genders: the class of each noun (the source's dictionary word); agree.tsv: the form an agreeing word takes with a class
  tries.tsv     the beginnings and endings the cut of this language was steered by, where each comes from, and how many forms bear it out (steer.py)
  unseen.tsv    for a form the text never showed: its class, or its case, by its beginning, its ending or its stem (classes.py)
Nothing here makes a row of a tree: the tree a kit gives is the same with and without these rows. Letters stand in forms.tsv only.
`sure` 1: a row to rely on by the bars of R; 0: a weak witness. A bar decides how sure a row is, never whether it is written.

  pieces KIT SLOTS WORDS.tsv|RUN [TREE]     adds them to a kit of format 2 (SLOTS: what the command `slots` made of the same words)
  partsays KIT WORDS.tsv LINKS.tsv OUT      lays them over a build's text: OUT/kit-pieces.tsv: verse, t, p, source, values, kit_row, sure: the piece says this of the source word
                                            its token is tied to, and the source word has it; OUT/kit-unseen.tsv: verse, t, values, kit_row for tokens without a link and without a line of their own"""
import collections as C, csv, hashlib, json, math, os, re, tempfile
from pathlib import Path
from . import asker, dictionary, engine, slots

R = {"seen": 3, "share": .1, "sure seen": 10, "sure": .5}
SAYS = ["row", "form", "slot", "where", "values", "ratio", "seen", "of", "sure", "origin", "question"]
UNSEEN = ["row", "asks", "where", "form", "values", "weight", "seen", "of", "sure", "origin"]
table = lambda p: csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
FINER = "570"      # a case with its preposition (questions.lisp)
def low(a, n, z=1.64):
    """The lower bound of a share: a of n."""
    p = a / n; return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
def values(slot, value):
    """A sign of slots.py as field=value pairs of the numbered trees."""
    if slot == "who": a, b = value.split("."); return f"11={a}" + (f" 12={b}" if b != "0" else "")
    return {"many": "12", "case": "14"}[slot] + f"={value}"

OF = {"who": "person-and-number", "many": "number", "case": "case"}      # a slot of slots.py, and the stored question of the same matter
def contradicted(also, made, words, src, least=5):
    """{(letters, place, where, values)}: sure answers of another text of the language (its Tanakh) that this text has at least `least` times and mostly does not bear out. Judged only
    where a token is tied surely to one source word that carries these fields. They stay as rows, but are not sure: each language decides on its own verses."""
    S = C.defaultdict(set)
    for _, f in also:
        for r in table(Path(f) / "asked.tsv"):
            if r["sure"] == "1": S[int(r["where"]), r["letters"], r["place"]].add(r["writes"])
    if not S: return set()
    W, tie, n = slots.words(words), C.defaultdict(set), C.Counter()
    for r in table(Path(made) / "links.tsv"):
        if r["slot"] == "word" and int(r["grade"]) >= 2 and r["source"] in src: tie[r["verse"], int(r["t"])].add(r["source"])
    for (v, t), G in tie.items():
        V = W.get(v, {})
        if len(G) != 1 or t not in V: continue
        w = src[next(iter(G))]; signs = {(0, str(V[t][p]), slots.spot(V[t], p)) for p in V[t]} | {(s, slots.small(V[j]), "whole") for s, j in ((1, t - 1), (2, t + 1)) if j in V and slots.small(V[j])}
        for y in signs:
            for x in S.get(y, ()):
                P = [z.split("=") for z in x.split()]
                if all(w.get(f, "0") != "0" for f, _ in P): n[y, x, all(w[f] == z for f, z in P)] += 1
    return {(y[1], y[2], str(y[0]), x) for y, x in {k[:2] for k in n} if n[y, x, True] + n[y, x, False] >= least and n[y, x, True] < n[y, x, False]}

def sayings(made, asked, form, also=(), quiet=(), against=()):
    """The rows of says.tsv: the signs of the slots (slots.py) and the answers to the stored questions (asker.py), one row for one piece, place and value. Where both found it, the
    slot's figures stand, (also: [(name, folder)], the answers of other texts of the language, as its Tanakh asked in Hebrew: their questions carry the name) for it also knows which word the piece belongs to. A row is sure when the question's answer held on both halves of the language's own verses."""
    rows, seen = [], {}
    def put(r, x, q, sure, name):
        k = (r["letters"], r["place"], r["where"], x)
        if k in seen:
            z = seen[k]; z[-1] += "" if name in z[-1].split("+") else f"+{name}"; z[-3] = max(z[-3], int(sure))      # another question, or another source tree, found the same: both are named
        else: seen[k] = z = [f"says-{len(rows) + 1}", form(r["letters"]), r["place"], r["where"], x, q, r["seen"], r["of"], int(sure), 1, name]; rows.append(z)
    answers = list(table(Path(asked) / "asked.tsv")) if asked else []; answers += [{**r, "question": r["question"] + "@" + name, "sure": "0" if (r["letters"], r["place"], r["where"], r["writes"]) in against else r["sure"]} for name, f in also for r in table(Path(f) / "asked.tsv")]; held = {(r["letters"], r["place"], r["where"], r["writes"]) for r in answers if r["sure"] == "1"}
    for r in table(Path(made) / "signs.tsv"): x = values(r["slot"], r["value"]); put(r, x, float(r["ratio"]), not asked or (r["letters"], r["place"], r["where"], x) in held, OF[r["slot"]])
    for r in answers: put(r, r["writes"], float(r["odds"]), r["sure"] == "1", r["question"])
    for k, z in seen.items():
        if k[3] in quiet: z[-3] = 0                       # settled by a public list's answer about the language (asker.chosen)
    asks_case = any(r["question"] == "case" for r in answers)
    finer = {k[:3] for k, z in seen.items() if z[-3] and k[3].split("=")[0] == FINER and int(k[3].split("=")[1]) >= 500}      # 'from' is no genitive, though Greek says it with one
    for k, z in seen.items():
        if k[3].startswith("14=") and " " not in k[3] and (k[:3] in finer or asks_case and "case" not in z[-1].split("+")): z[-3] = 0      # another source tree alone (the Septuagint) does not see the preposition
    return rows

def new_rows(folder, form, quiet=()):
    return ["row\tform\tslot\tvalues\tshare\tforms\tquestion\tasks"] + [f"new-{n}\t{form(r['letters'])}\t{r['place']}\t{'' if r['writes'] in quiet else r['writes']}\t{r['share']}\t{r['forms']}\t{r['question']}\t{r['asks']}" for n, r in enumerate(table(Path(folder) / "newforms.tsv"), 1)]

def when_rows(when, form):
    return ["row\tform\tslot\twhere\tquestion\tif\tseen\tof\texplains"] + [f"when-{n}\t{form(r['letters'])}\t{r['place']}\t{r['where']}\t{r['question']}\t{r['if']}\t{r['seen']}\t{r['of']}\t{r['explains']}" for n, r in enumerate(table(Path(when) / "when.tsv"), 1)]

def answered(asked, kit):
    """The lines of yes.tsv: what the pieces say about the language (asker.py) and what the order of its words says (orders.py), under the same public numbers."""
    from . import orders
    l = (Path(asked) / "yes.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n"); t = Path(kit) / "orders.tsv"
    if "answer" not in l[0].split("\t"): l = [l[0] + "\tanswer", *(x + "\t1" for x in l[1:])]      # asked by an older program
    return l + (["\t".join(map(str, z)) for z in orders.points(t)] if t.exists() else [])

def itself_rows(asked, form):
    """{file: lines} of what the text says by itself (itself.py); a file without a row is not written."""
    out = {}
    if (Path(asked) / "doubled.tsv").exists(): out["doubled.tsv"] = ["row\tform\tbase\tclass\thow\tseen"] + [f"doubled-{n}\t{form(r['letters'])}\t{form(r['base']) if r['base'] else ''}\t{r['class']}\t{r['how']}\t{r['seen']}" for n, r in enumerate(table(Path(asked) / "doubled.tsv"), 1)]
    if (Path(asked) / "agreeing.tsv").exists(): out["agreeing.tsv"] = ["row\tform\tsource\tnumber\tseen\tof"] + [f"agreeing-{n}\t{form(r['letters'])}\t{r['source']}\t{r['number']}\t{r['seen']}\t{r['of']}" for n, r in enumerate(table(Path(asked) / "agreeing.tsv"), 1)]
    return {n: x for n, x in out.items() if len(x) > 1}

def ask_again(kit, made, asked, out, also=(), new=None, when=None, sheet=None, words=None, source=None):
    """A finished kit of format 3 with the rows of says.tsv written anew (with `new` and `when`, also those of newforms.tsv and when.tsv), as a new kit in a folder of its own; the old one stays. It has no card yet."""
    import shutil
    out = Path(out); meta = json.load(open(Path(kit) / "kit.json", encoding="utf-8"))
    if meta.get("format") != 3: raise SystemExit(f"{kit}: a kit of format {meta.get('format')}")
    shutil.copytree(kit, out); lines = open(out / "forms.tsv", encoding="utf-8").read().rstrip("\n").split("\n"); F = {}
    for l in lines[1:]: z = l.split("\t"); F.setdefault(z[1], int(z[0]))
    free = max(F.values())
    def form(x):
        nonlocal free
        if x not in F: free += 1; F[x] = free; lines.append(f"{free}\t{x}")
        return F[x]
    (out / "yes.tsv").write_text("\n".join(answered(asked, out)) + "\n", encoding="utf-8"); settled = asker.chosen(sheet); rows = sayings(made, asked, form, also, {x[0] for x in settled}, contradicted(also, made, words, asker.mark((source or engine.Source(engine.SET["paths"]["source_tree"])).w)) if words and also else ())
    if new: (out / "newforms.tsv").write_text("\n".join(new_rows(new, form, {x[0] for x in settled})) + "\n", encoding="utf-8")
    for n, x in itself_rows(asked, form).items(): (out / n).write_text("\n".join(x) + "\n", encoding="utf-8")
    if when: (out / "when.tsv").write_text("\n".join(when_rows(when, form)) + "\n", encoding="utf-8")
    (out / "says.tsv").write_text("\n".join(["\t".join(SAYS)] + ["\t".join(map(str, r)) for r in rows]) + "\n", encoding="utf-8"); (out / "forms.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    meta["pieces"]["says"] = len(rows); meta["settled"] = [dict(zip(("quiet", "question", "answer", "origin"), x)) for x in settled]
    for k in ("card", "weak by its own twin"): meta.pop(k, None)
    (out / "kit.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8"); return len(rows)

def add(kit, made, words, tree=None, source=None, asked=None, tries=None, also=(), when=None, nouns=None, fresh=None, sheet=None):
    kit, made = Path(kit), Path(made); meta = json.load(open(kit / "kit.json", encoding="utf-8"))
    if meta.get("format") != 2: raise SystemExit(f"{kit}: a kit of format {meta.get('format')}; pieces are added to format 2")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); W = slots.words(words); F = {}; lines = open(kit / "forms.tsv", encoding="utf-8").read().rstrip("\n").split("\n")
    for l in lines[1:]: z = l.split("\t"); F.setdefault(z[1], int(z[0]))
    free = max(F.values(), default=0); new = []
    def form(x):
        nonlocal free
        if x not in F: free += 1; F[x] = free; new.append(f"{free}\t{x}")
        return F[x]
    of, tie = C.Counter(), C.defaultdict(C.Counter); name = lambda v, t, p: (str(W[v][t][p]), slots._place(W[v][t], p))
    for v in W:
        for t, x in W[v].items():
            if len(x) > 1: of.update((str(x[p]), slots._place(x, p)) for p in x)
    for r in table(made / "links.tsv"):
        v, t, p = r["verse"], int(r["t"]), int(r["p"])
        if r["slot"] == "word" and int(r["grade"]) >= 2 and len(W[v][t]) > 1: tie[name(v, t, p)][source.w[r["source"]].get("6", "0")] += 1
    rows = []
    for (x, s), c in sorted(tie.items()):
        for d, n in sorted(c.items(), key=lambda z: (-z[1], int(z[0]))):
            a = of[x, s]
            if n < R["seen"] or n < R["share"] * a or d == "0": continue
            n = min(n, a); w = low(n, a); d = int(d); rows.append([f"piece-{len(rows) + 1}", "piece", form(x), d % dictionary.LETTER, d // dictionary.LETTER, "", round(w * 1000), n, a, int(n >= R["sure seen"] and w >= R["sure"]), 1, s])
    old = open(kit / "renders.tsv", encoding="utf-8").read().rstrip("\n").split("\n") if (kit / "renders.tsv").exists() else ["\t".join(dictionary.COLS)]; put = {}
    put["renders.tsv"] = ["\t".join([*dictionary.COLS, "slot"])] + [l + "\t" for l in old[1:]] + ["\t".join(map(str, r)) for r in rows]
    settled = asker.chosen(sheet); quiet = {x[0] for x in settled}; said = sayings(made, asked, form, also, quiet, contradicted(also, made, words, asker.mark(source.w)) if also else ()); put["says.tsv"] = ["\t".join(SAYS)] + ["\t".join(map(str, r)) for r in said]
    unseen = []
    if tree:
        from . import classes
        with tempfile.TemporaryDirectory(prefix="lashon-pieces-") as d:
            classes.main(tree, Path(d) / "c.tsv")
            for r in table(Path(d) / "c.tsv"): unseen.append([f"unseen-{len(unseen) + 1}", r["asks"], r["where"], form(r["letters"]), r["values"], r["weight"], r["seen"], r["of"], 0, 1])
        put["unseen.tsv"] = ["\t".join(UNSEEN)] + ["\t".join(map(str, r)) for r in unseen]
    if nouns and (Path(nouns) / "nouns.tsv").exists():
        put["nouns.tsv"] = ["row\tnoun\tclass\tshare"] + [f"nouns-{n}\t{r['noun']}\t{r['class']}\t{r['share']}" for n, r in enumerate(table(Path(nouns) / "nouns.tsv"), 1)]
        put["agree.tsv"] = ["row\tsource\tclass\tform\tseen\tof"] + [f"agree-{n}\t{r['source']}\t{r['class']}\t{form(r['form'])}\t{r['seen']}\t{r['of']}" for n, r in enumerate(table(Path(nouns) / "agree.tsv"), 1)]
    if fresh: put["newforms.tsv"] = new_rows(fresh, form, quiet)
    if when: put["when.tsv"] = when_rows(when, form)
    if tries: put["tries.tsv"] = ["row\tform\tslot\torigin\tforms"] + [f"tries-{n}\t{form(r['letters'])}\t{r['slot']}\t{r['origin']}\t{r['forms']}" for n, r in enumerate(table(tries), 1)]
    if asked: put["yes.tsv"] = answered(asked, kit)
    if asked: put.update(itself_rows(asked, form))
    put["forms.tsv"] = lines + new; meta["format"] = 3; meta["pieces"] = {"renders": len(rows), "says": len(said), "unseen": len(unseen), "bars": R}; meta["settled"] = [dict(zip(("quiet", "question", "answer", "origin"), x)) for x in settled]
    for n, x in put.items(): (kit / (n + ".new")).write_text("\n".join(x) + "\n", encoding="utf-8")
    (kit / "kit.json.new").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    for n in [*put, "kit.json"]: os.replace(kit / (n + ".new"), kit / n)
    return meta["pieces"]

def weaken(kit, tried, least=20, right=.5):
    """What a language's own twin showed on its held verses, taken into its kit: tried {(field=value, in the word?): (right, of)}. A row that says a value which was right in less
    than `right` of at least `least` cases is written as weak. Nothing is taken out, and no other language has a say."""
    kit = Path(kit); meta = json.load(open(kit / "kit.json", encoding="utf-8")); bad = {k for k, (a, n) in tried.items() if n >= least and a < right * n}; rows = list(table(kit / "says.tsv")); n = 0
    for r in rows:
        if r["sure"] == "1" and any((v, r["where"] == "0") in bad for v in r["values"].split()): r["sure"] = "0"; n += 1
    (kit / "says.tsv.new").write_text("\n".join(["\t".join(SAYS)] + ["\t".join(r.get(c) or "" for c in SAYS) for r in rows]) + "\n", encoding="utf-8"); os.replace(kit / "says.tsv.new", kit / "says.tsv")
    meta["weak by its own twin"] = {"rows": n, "values": sorted(f"{v} {'in the word' if w else 'beside it'}" for v, w in bad)}; meta.pop("card", None)
    (kit / "kit.json.new").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(kit / "kit.json.new", kit / "kit.json"); return meta["weak by its own twin"]

def lay(kit, words, links, out, source=None):
    from . import kitcard
    kit, out = Path(kit), Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    bad = kitcard.check(kit, program=False)
    if bad: raise SystemExit(f"{kit}: " + "; ".join(bad))
    meta = json.load(open(kit / "kit.json", encoding="utf-8")); card = meta["card"]
    if meta["format"] < 3: raise SystemExit(f"{kit}: a kit of format {meta['format']} says nothing of pieces")
    source = source or engine.Source(engine.SET["paths"]["source_tree"]); src = asker.mark({**source.w}); letters = {r["form"]: r["letters"] for r in table(kit / "forms.tsv")}; W = slots.words(words); tie = C.defaultdict(set)
    for r in table(links):
        if r["state"] == "held" and r["source"] in src: tie[r["verse"], int(r["t"])].add(r["source"])
    books = {v.split(" ")[0] for v, _ in tie}; S = C.defaultdict(list); own = {letters[r["form"]] for r in table(kit / "renders.tsv") if r["key"] == "form"} | ({letters[r["form"]] for r in table(kit / "is.tsv")} if (kit / "is.tsv").exists() else set()); U = C.defaultdict(list)
    for r in table(kit / "says.tsv"): S[int(r["where"]), letters[r["form"]], r["slot"]].append(r)
    spot = slots.spot if any(k[2].endswith("+") for k in S) else slots._place      # a kit from before the finer places
    for r in table(kit / "unseen.tsv") if (kit / "unseen.tsv").exists() else (): U[r["where"], letters[r["form"]]].append(r)
    from . import newforms
    fresh = newforms.read(table(kit / "newforms.tsv"), letters) if (kit / "newforms.tsv").exists() else {}; told = {}
    no = str(engine.SET["headpiece"]["one_word"][0][0]); near = negated(src, source); pair = lambda x: [y.split("=") for y in x.split()]; has = lambda g, x: all(g in near if a == "6" and b == no else src[g].get(a) == b for a, b in pair(x)); n = C.Counter(); out.mkdir(parents=True)
    with open(out / "kit-pieces.tsv", "w", encoding="utf-8") as f, open(out / "kit-unseen.tsv", "w", encoding="utf-8") as h, open(out / "kit-newforms.tsv", "w", encoding="utf-8") as j:
        f.write("verse\tt\tp\tsource\tvalues\tkit_row\tsure\n"); h.write("verse\tt\tvalues\tkit_row\n"); j.write("verse\tt\tvalues\tkit_row\tsource\n")
        for v in W:
            if v.split(" ")[0] not in books: continue
            for t in sorted(W[v]):
                w = W[v][t]
                for g in sorted(tie.get((v, t), ())):
                    at = [(0, t, p) for p in sorted(w)] + [(s, k, min(W[v][k])) for s, k in ((1, t - 1), (2, t + 1)) if slots.small(W[v].get(k))]
                    for s, k, p in at:
                        for r in S.get((s, slots.small(W[v][k]), "whole") if s else (s, str(W[v][k][p]), spot(W[v][k], p)), ()):
                            n["said"] += 1
                            if has(g, r["values"]): n["as the source"] += 1; f.write(f"{v}\t{k}\t{p}\t{g}\t{r['values']}\tsays:{r['row']}\t{r['sure']}\n")
                x = "".join(w[p] for p in sorted(w))
                if x in own: continue
                if x not in told: told[x] = newforms.tells(x, fresh)
                for values, row, _ in told[x]:                       # a form the kit does not know: what its letters say; beside a tied source word, whether that says the same
                    G = sorted(tie.get((v, t), ())); same = [g for g in G if has(g, values)]; n["new form"] += 1; n["new form, tied"] += bool(G); n["new form, as the source"] += bool(same)
                    j.write(f"{v}\t{t}\t{values}\tnewforms:{row}\t{same[0] if same else '-' if G else ''}\n")
                if (v, t) in tie: continue
                for ask in ("class", "case"):
                    c = [(int(r["weight"]), r["row"], r["values"]) for i in range(1, len(x)) for y in (("ending", x[i:]), ("beginning", x[:i])) for r in U.get(y, ()) if r["asks"] == ask]
                    if c: n[f"unseen {ask}"] += 1; z = max(c); h.write(f"{v}\t{t}\t{z[2]}\tunseen:{z[1]}\n")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    rep = {"what": "what a kit's pieces say over a build's text; nothing is joined or changed", "kit": {"id": card["id"], "twin": card["twin"], "sha256 of kit.json": sha(kit / "kit.json")}, "from": {"words": sha(words), "links": sha(links)}, "counts": dict(n)}
    json.dump(rep, open(out / "kit-pieces.json", "w", encoding="utf-8"), indent=1); return rep

def negated(src, source):
    """The verbs with a word for 'not' close before them, as the stored question asks it."""
    S = C.defaultdict(list)
    for g in sorted(src, key=lambda g: (len(g), g)): S[source.verse(g)].append(g)
    return {g for g, x in asker.answers({"denied-verb": asker.entries()["denied-verb"]}, src, S)[0]["denied-verb"].items() if x}
