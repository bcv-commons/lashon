"""A sparse alignment file: a full file in the format part-alignments/0.1 minus what the kit gives.

  sparse RUN INDEX EDITION OUT [--tree=WORDS.parquet,...] [--cut=EDITION.split.json.gz]
      RUN: a run of this engine on the same edition (only its words are read: the text, verse by verse); INDEX: the folder `_index` of the published
      alignments; EDITION: the folder of one edition there (its <BOOK>_<fingerprint>.json files); --tree: the published numbered source trees.
      -> OUT/forms.tsv, ties.tsv, places.tsv    the kit's lines, learned from the full file (letters only in forms.tsv)
         OUT/<BOOK>_<fp>.sparse.json            the sparse file: one string per verse of the index, as in the full file
         OUT/sparse.json                        the format, the settings, counts and sizes
      It refuses to write unless kit + sparse file give every verse's string of the full file back, letter for letter.
Another program (the aligner's own build) calls pack_edition / unpack_edition with its own way of getting the words of a verse.

A sparse file is written like a full one: per verse one string of entries `unit:places` (a unit = a part of a Greek or Hebrew word, the `srcOrd` of the format;
places = words of the translation). A unit that is not there is given by the kit, or has no link; an entry says all the unit's places, whatever the kit gives;
`7:_` = unit 7 has no link, though the kit would give one.

The kit gives a unit's places in two passes over a verse:
  1. ties.tsv, by the form: a word of this form renders this dictionary word (fromkit.py, kinds 1 and 2: the form, or a family of forms). Entries correct it.
  2. places.tsv, by the place: every unit no form spoke for, the units that carry a word's dictionary word first, then the endings and other parts. A line names
     the unit (its dictionary word, or its kind and letters, or its class), what stands beside it, and a RELATION: the word after the unit before it, the last
     word of the unit it hangs on, no word at all ... The links around it are the true ones, since a reader has every correction at hand. The most special line speaks.
The second line of an edition aligned on the parts of its own words (the meta channel `parts`: `unit:word.part,...`, a bare word = the whole word) is treated the
same way, once the first line is known: <BOOK>_<fp>.parts.sparse.json, with parts.tsv: a line names the unit (its name or its class), the pattern of the word's cut
(the roles of its pieces, from the edition's cut) or the form, and which pieces the unit goes to. A missing unit = as the kit says; `7:_` = unit 7 has no part link.
An ending hangs on the unit that carries its word's dictionary word, that unit on the one of the word its word hangs on (class and head from the numbered
trees; without them all words have class 0 and no head). Nothing is judged here."""
import json, re, zlib, collections as C
from pathlib import Path
from . import fromkit as K
from .engine import SET

FORMAT = "part-alignments-sparse/0.1"
RELATIONS = "none same-head before-head after-head after-prev same-prev before-next same-next gap free-after-prev first-head last-head".split()
KINDS = ["stem", "ending", "augment", "particle", "preverb", "fused", "reduplication", "prefix", "suffix", "infix"]      # a unit's kind -> class 900 + its place here
ENTRY = re.compile(r"(\d+):(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*|_)")
MARK = (3, "a")

def parse(line):
    """A verse's string -> {unit: (places, the entry as written)}; `_` = no place."""
    out = {}
    for t in (line or "").split():
        m = ENTRY.fullmatch(t); P = set()
        if not m or int(m[1]) in out: raise SystemExit(f"an entry this program cannot read: {t}")
        for x in m[2].split(",") if m[2] != "_" else ():
            a, _, b = x.partition("-"); P.update(range(int(a), int(b or a) + 1))
        out[int(m[1])] = (P, t)
    return out

def span(P):
    """Places as the aligner's build writes them: one place as it is, a run without a gap as lo-hi, anything else as the full list with commas."""
    P = sorted(P)
    return str(P[0]) if len(P) == 1 else f"{P[0]}-{P[-1]}" if P[-1] - P[0] == len(P) - 1 else ",".join(map(str, P))

def lexnum(lexeme, hebrew):
    """A dictionary word of the index as a number, the same in every run: 746 -> 74600, 0871a -> 87101; Hebrew ones above ten million."""
    m = re.fullmatch(r"[A-Za-z]?(\d+)([a-z]?)", lexeme)
    n = int(m[1]) * 100 + (ord(m[2]) - 96 if m[2] else 0) if m else 1_000_000_000 + zlib.crc32(lexeme.encode())
    return n + (10_000_000 if hebrew else 0)

def tree_of(paths):
    """{the index's key of a source word: (class, key of the word it hangs on or None)} from the words of the numbered trees (Greek ids 2 + 11 digits, Hebrew 1 + 12)."""
    out = {}
    def rows(p):
        try: import duckdb
        except ImportError:      # the aligner's environment reads parquet with pyarrow
            import pyarrow.parquet as pq
            t = pq.read_table(p, columns=["1", "8", "76"]); return zip(*(t.column(c).to_pylist() for c in ("1", "8", "76")))
        return duckdb.connect().execute(f'select "1", "8", "76" from \'{p}\'').fetchall()
    def key(i): return None if not i else str(i - 200_000_000_000).zfill(11) if i < 1_000_000_000_000 else str(i - 1_000_000_000_000).zfill(12)
    for p in paths:
        for i, c, h in rows(p): out[key(i)] = (c or 0, key(h))
    return out

class Frame:
    """The verses of an edition as the kit step reads them. books: [(name, index {key: {tokens, unit_token}}, units {key: [[kind, letters], ...]}, words {key: [word]})]."""
    def __init__(self, books, tree=None):
        tree = tree or {}; texts = sorted({w.lower() for _, _, _, W in books for ws in W.values() for w in ws}); self.num = {l: i + 1 for i, l in enumerate(texts)}; self.letters = {i: l for l, i in self.num.items()}
        self.verses, self.source, self.tree, self.lex, self.base, self.name, carrier, late = {}, {}, {}, {}, {}, {}, {}, []
        for bi, (name, X, UN, W) in enumerate(books):
            for vi, (k, v) in enumerate(X.items()):
                b = (bi * 100_000 + vi) * 1000; self.base[name, vi] = b; T = v["tokens"]; row = []
                self.verses[b] = [(b + j, self.num[w.lower()], w.lower()) for j, w in enumerate(W.get(k, ()))]
                for u, t in enumerate(v["unit_token"]):
                    key = T[t][0].split("+")[0]; heb = len(key) > 11; c, h = tree.get(key, (0, None))
                    if u == T[t][3]:
                        x = lexnum(T[t][1], heb); self.lex[x] = self.name[b + u] = T[t][1]; carrier[key] = b + u; row.append((b + u, x)); self.tree[b + u] = (c, None); late.append((b + u, h))
                    else:
                        kind = UN[k][u][0]
                        if kind not in KINDS: raise SystemExit(f"a kind of unit this program does not know: {kind}")
                        kc = 900 + KINDS.index(kind); self.name[b + u] = f"~{kind}:{UN[k][u][1].lower()}"; row.append((b + u, -kc)); late.append((b + u, key)); self.tree[b + u] = (kc, None)
                self.source[b] = row
        for uid, key in late: self.tree[uid] = (self.tree[uid][0], carrier.get(key) if key else None)
        for uid, (c, h) in self.tree.items():
            if h == uid: self.tree[uid] = (c, None)

    def links(self, name, lines):
        """The strings of one book's full file as the kit step's links {word: {unit: mark}}; and per verse the parsed string."""
        L, read = {}, []
        for vi, line in enumerate(lines):
            d = parse(line); read.append(d); b = self.base[name, vi]
            for u, (P, _) in d.items():
                for j in P: L.setdefault(b + j, {})[b + u] = MARK
        return L, read

    def by_form(self, rows, R):
        """Pass 1: {unit: {place}}."""
        out = C.defaultdict(set)
        for w, v in K.make(self.verses, self.source, rows, self.letters, R, tree=self.tree).items():
            for uid, _, _ in v: out[uid].add(w % 1000)
        return out

def around(u, h, known, nw, units, used):
    """{relation: places} of unit u from the links known so far (h: the unit it hangs on); a relation that names no word of the verse is left out."""
    o = {}; H = known.get(h) if h is not None else None
    if H: a, z = min(H), max(H); o = {"same-head": frozenset(H), "before-head": frozenset([a - 1]), "after-head": frozenset([z + 1]), "first-head": frozenset([a]), "last-head": frozenset([z])}
    p = next((known[i] for i in range(u - 1, -1, -1) if known.get(i)), None); q = next((known[i] for i in range(u + 1, units) if known.get(i)), None)
    a, b = max(p) if p else -1, min(q) if q else nw; o["after-prev"] = frozenset([a + 1]); o["before-next"] = frozenset([b - 1])
    if p: o["same-prev"] = frozenset(p)
    if q: o["same-next"] = frozenset(q)
    if 0 < b - a - 1 <= 3: o["gap"] = frozenset(range(a + 1, b))
    f = next((j for j in range(a + 1, min(nw, a + 6)) if j not in used), None)
    if f is not None: o["free-after-prev"] = frozenset([f])
    return {k: v for k, v in o.items() if all(0 <= j < nw for j in v)}

def keys(name, c, hc, H, o, forms, used, common):
    """The keys a place line may have for a unit, the most special first: (kind of key, who, class of the head, what stands beside)."""
    def beside(rel):
        if rel not in o: return "-"
        j = min(o[rel]); f = forms[j]; return (f if f in common else "0") + ("*" if j in used else "")
    a, b, n = beside("after-head"), beside("before-head"), beside("free-after-prev"); st = "-" if H is None else "1" if H else "0"; c, hc = str(c), str(hc)
    return (("1", name, "", a, n), ("2", name, "", b, ""), ("3", name, "", a, ""), ("4", name, "", n, ""), ("5", c, hc, a, n), ("6", c, hc, b, ""), ("7", c, hc, a, ""), ("8", c, hc, n, ""),
            ("9", name, hc, st, ""), ("10", name, "", st, ""), ("11", c, hc, st, ""), ("12", c, "", st, ""))

def walk(fr, b, first, entries, common, see):
    """One verse, in the order a reader goes: units a form spoke for, then the others. see(unit, name keys, relations) -> places. -> {unit: places}, all of them known.
    entries: {unit: places} that overrule (in packing: the whole truth)."""
    row = fr.source[b]; forms = [l for _, _, l in fr.verses[b]]; nw = len(forms); known, used = {}, set()
    for uid, _ in row:
        if uid in first: u = uid - b; known[u] = entries.get(u, first[uid]); used |= known[u]
    for uid, x in sorted((r for r in row if r[0] not in first), key=lambda r: (r[1] < 0, r[0])):
        u = uid - b; h = fr.tree[uid][1]; o = around(u, h - b if h is not None else None, known, nw, len(row), used); H = known.get(h - b) if h is not None else None
        got = see(u, keys(fr.name[uid], fr.tree[uid][0], fr.tree[h][0] if h is not None else 0, H, o, forms, used, common), o); known[u] = entries.get(u, got); used |= known[u]
    return known

def speak(places):
    """see() for walk(): the most special place line, or no link."""
    def see(u, ks, o):
        rel = next((places[k] for k in ks if k in places), "none"); return o.get(rel, frozenset())
    return see

def learn_places(fr, first, truth, common, gain):
    """The place lines {key: relation}, from the general keys to the special: a line only where it saves `gain` letters against the more general ones."""
    obs = []
    for b, full in truth.items():
        def see(u, ks, o):
            t = full.get(u, frozenset()); obs.append((ks, {r for r in RELATIONS if o.get(r, frozenset()) == t}, len(f"{u}:{span(t)}") + 1 if t else len(f"{u}:_") + 1)); return t
        walk(fr, b, first, _Truth(full), common, see)
    best, now = {}, ["none"] * len(obs)
    for lev in range(11, -1, -1):
        have, could = C.Counter(), C.defaultdict(C.Counter)
        for (ks, hit, e), rel in zip(obs, now):
            k = ks[lev]
            if rel in hit: have[k] += e
            for r in hit: could[k][r] += e
        for k, c in could.items():
            r = min(c, key=lambda r: (-c[r], RELATIONS.index(r)))
            if c[r] - have[k] >= gain: best[k] = r
        now = [best.get(ks[lev], rel) for (ks, _, _), rel in zip(obs, now)]
    spoke = {next((k for k in ks if k in best), None) for ks, _, _ in obs}; return {k: r for k, r in best.items() if k in spoke}

class _Truth(dict):
    """A verse's full links: a unit that is not there has none."""
    def get(self, u, other=None): return super().get(u, frozenset())

def rest_line(full, got):
    """The sparse string of one verse: the entries the table does not give just so."""
    out = []
    for u in sorted(set(full) | set(got)):
        if u not in full: out.append(f"{u}:_")
        elif u not in got or f"{u}:{span(got[u])}" != full[u][1]: out.append(full[u][1])
    return " ".join(out)

def full_line(known, entries):
    """A verse's full string: every unit with a link, an entry as it was written."""
    return " ".join(entries[u][1] if u in entries else f"{u}:{span(P)}" for u, P in sorted(known.items()) if P)

def rows_out(fr, rows):
    """The table for its file: the form as its letters' number in forms.tsv, a dictionary word as the index writes it, a kind of unit as ~name."""
    word = lambda x: fr.lex[x] if x > 0 else "~" + KINDS[-x - 900]
    forms = sorted({fr.letters[r[1]] for r in rows}); fn = {l: i + 1 for i, l in enumerate(forms)}
    return forms, [(k, fn[fr.letters[f]], cut, word(x), n, of) for k, f, cut, x, n, of, _, _ in rows]

def rows_in(fr, forms, lines, hebrew_of):
    """The table from its file, for this frame (a form the text does not have gets no number: its lines cannot speak)."""
    out = []
    for k, f, cut, x, n, of in lines:
        l = forms[f - 1] if f else None
        if l is not None and l not in fr.num: continue
        x = -(900 + KINDS.index(x[1:])) if x.startswith("~") else lexnum(x, hebrew_of(x))
        out.append((k, fr.num[l] if l is not None else 0, cut, x, n, of, *MARK))
    return out

def book_files(edition):
    return sorted((f.name.split("_")[0], f) for f in Path(edition).glob("*_*.json") if f.name.count(".") == 1 and not f.name.startswith("_"))

def load(index, edition, words, books=None):
    """[(name, index, units, words)] and {name: (file, strings)} for the books of the edition that have words."""
    B, files = [], {}
    for name, f in book_files(edition):
        if books and name not in books: continue
        W = words(name)
        if not W: continue
        X = json.loads((Path(index) / f"{name}.json").read_text(encoding="utf-8")); UN = json.loads((Path(index) / f"{name}_units.json").read_text(encoding="utf-8"))
        lines = json.loads(f.read_text(encoding="utf-8"))
        if len(lines) != len(X): raise SystemExit(f"{name}: the file has {len(lines)} verses, the index {len(X)}")
        B.append((name, X, UN, W)); files[name] = (f, lines)
    return B, files

PIECE = re.compile(r"(\d+)(?:\.(\d+))?")

def parse_parts(line):
    """A verse's string of the channel `parts` -> {unit: ({word: pieces or None for the whole word}, the entry as written)}."""
    out = {}
    for t in (line or "").split():
        u, _, x = t.partition(":"); d = {}
        for y in x.split(",") if x != "_" else ():
            m = PIECE.fullmatch(y)
            if not m: raise SystemExit(f"a part entry this program cannot read: {t}")
            w = int(m[1]); d[w] = None if m[2] is None else (d.get(w) or ()) + (int(m[2]),)
        if int(u) in out: raise SystemExit(f"a unit twice in the parts of a verse: {t}")
        out[int(u)] = (d, t)
    return out

def part_entry(u, d):
    """The entry of a unit's part links; none if every word is linked whole."""
    if not any(d.values()): return None
    return f"{u}:" + ",".join(f"{w}.{k}" if k is not None else str(w) for w, P in sorted(d.items()) for k in (P if P else (None,)))

def part_keys(fr, b, full, cut):
    """For every pair (unit, word) of a verse's first line, the keys a line of parts.tsv may have, the most special first. A word without a cut has none."""
    ws = fr.verses[b]; on = C.defaultdict(list)
    for u, P in sorted(full.items()):
        for j in P: on[j].append(u)
    for j, us in sorted(on.items()):
        roles = cut.get(ws[j][2]) if j < len(ws) else None
        if not roles or len(roles) < 2: continue
        pat = "+".join(roles)
        for i, u in enumerate(us):
            n, c, k = fr.name[b + u], str(fr.tree[b + u][0]), f"{i + 1}/{len(us)}"
            yield u, j, (("1", n, ws[j][2], ""), ("2", n, pat, k), ("3", n, pat, ""), ("4", c, pat, k), ("5", c, pat, ""))

def given_parts(fr, b, full, cut, lines):
    """{unit: entry} as the kit gives a verse's part links."""
    got = {}
    for u, j, ks in part_keys(fr, b, full, cut):
        P = next((lines[k] for k in ks if k in lines), None)
        if P: got.setdefault(u, {w: None for w in full[u]})[j] = P
    return {u: e for u, d in got.items() if (e := part_entry(u, d))}

def learn_parts(fr, truth, parts, cut, gain):
    """The lines of parts.tsv {key: pieces}, from the general keys to the special, each saving `gain` letters or more."""
    obs = []
    for b, full in truth.items():
        for u, j, ks in part_keys(fr, b, full, cut):
            e = parts[b].get(u); obs.append((ks, (e[0].get(j) if e else None) or (), len(e[1]) / len(e[0]) + 1 if e else 4))
    best, now = {}, [()] * len(obs)
    for lev in range(4, -1, -1):
        have, could = C.Counter(), C.defaultdict(C.Counter)
        for (ks, P, e), g in zip(obs, now):
            could[ks[lev]][P] += e
            if P == g: have[ks[lev]] += e
        for k, c in could.items():
            P = min(c, key=lambda P: (-c[P], P))
            if c[P] - have[k] >= gain: best[k] = P
        now = [best.get(ks[lev], g) for (ks, _, _), g in zip(obs, now)]
    return best

def common_forms(fr, least):
    n = C.Counter(l for ws in fr.verses.values() for _, _, l in ws); return {l for l, k in n.items() if k >= least}

def pack_edition(index, edition, words, out, tree=None, books=None, R=None, cut=None):
    """Learn the kit's lines from the edition's full files and write them with the sparse files; -> the report. words(book) -> {the index's verse key: [word]};
    cut: {word in small letters: [the role of each piece]}: then the channel `parts` of the .meta.json files is made sparse too."""
    R = R or SET["sparse"]; out = Path(out)
    if out.exists(): raise SystemExit(f"refused: {out} exists")
    B, files = load(index, edition, words, books); fr = Frame(B, tree); L, read, truth = {}, {}, {}
    for name, (f, lines) in files.items():
        l, read[name] = fr.links(name, lines); L.update(l)
        for vi, d in enumerate(read[name]): truth[fr.base[name, vi]] = {u: frozenset(P) for u, (P, _) in d.items()}
    rows = K.pruned(fr.verses, fr.source, L, K.table(fr.verses, fr.source, L, R), fr.letters, R); forms, ties = rows_out(fr, rows)
    heb = {l: x > 10_000_000 for x, l in fr.lex.items()}; first = fr.by_form(rows_in(fr, forms, ties, lambda x: heb[x]), R); common = common_forms(fr, R["common"])      # as a reader will make it
    places = learn_places(fr, first, truth, common, R["gain"]); sparse = {}; n = C.Counter(books=len(files))
    n["form lines"], n["place lines"] = len(ties), len(places); see = speak(places)
    for name, (f, lines) in files.items():
        sparse[name] = []
        for vi, (line, full) in enumerate(zip(lines, read[name])):
            b = fr.base[name, vi]; got = {uid - b: first[uid] for uid, _ in fr.source[b] if uid in first}
            def note(u, ks, o): got[u] = see(u, ks, o); return got[u]
            walk(fr, b, first, _Truth(truth[b]), common, note); r = rest_line(full, {u: P for u, P in got.items() if P}); sparse[name].append(r)
            kept = sum(not t.endswith(":_") for t in r.split()); n["verses"] += 1; n["entries"] += len(full); n["entries kept"] += kept; n["entries saying no link"] += len(r.split()) - kept
            n["letters of the full strings"] += len(line or ""); n["letters of the sparse strings"] += len(r)
    second, pl = {}, {}
    if cut:
        channel = {name: json.loads(f.with_name(f.stem + ".meta.json").read_text(encoding="utf-8"))["parts"] for name, (f, _) in files.items()}
        P = {fr.base[name, vi]: parse_parts(l) for name, ls in channel.items() for vi, l in enumerate(ls)}; pl = learn_parts(fr, truth, P, cut, R["gain"]); n["part lines"] = len(pl)
        for name, ls in channel.items():
            second[name] = []
            for vi, l in enumerate(ls):
                b = fr.base[name, vi]; g = given_parts(fr, b, truth[b], cut, pl); t = {u: e for u, (_, e) in P[b].items()}
                r = " ".join(t.get(u, f"{u}:_") for u in sorted(set(g) | set(t)) if g.get(u) != t.get(u)); second[name].append(r)
                n["part entries"] += len(t); n["part entries kept"] += sum(not x.endswith(":_") for x in r.split()); n["letters of the full parts"] += len(l or ""); n["letters of the sparse parts"] += len(r)
    out.mkdir(parents=True); save = lambda f, t: (out / f).write_text(t, encoding="utf-8")
    save("forms.tsv", "form\tletters\n" + "".join(f"{i + 1}\t{l}\n" for i, l in enumerate(forms)))
    save("ties.tsv", "form\tcut\tword\tn\tof\n" + "".join("\t".join(map(str, r[1:])) + "\n" for r in ties))
    save("places.tsv", "key\tunit\thead\tbeside\tfree\trelation\n" + "".join("\t".join((*k, r)) + "\n" for k, r in sorted(places.items(), key=lambda x: (int(x[0][0]), x[0]))))
    for name, (f, _) in files.items(): save(f.stem + ".sparse.json", json.dumps(sparse[name], ensure_ascii=False))
    for name in second: save(files[name][0].stem + ".parts.sparse.json", json.dumps(second[name], ensure_ascii=False))
    if cut: save("parts.tsv", "key\tunit\tword\tplace\tpieces\n" + "".join("\t".join((*k, ",".join(map(str, P)) or "-")) + "\n" for k, P in sorted(pl.items())))
    n["letters of the kit's lines"] = sum(len((out / f).read_text(encoding="utf-8")) for f in ("forms.tsv", "ties.tsv", "places.tsv")); full = max(1, n["letters of the full strings"])
    rep = {"format": FORMAT, "of": "part-alignments/0.1", "settings": {k: v for k, v in R.items() if k != "about"}, "kinds": KINDS, "relations": RELATIONS, "tree": bool(tree), "parts": bool(cut), "counts": dict(n),
           "sparse strings against the full ones": round(n["letters of the sparse strings"] / full, 4), "with the kit's lines": round((n["letters of the sparse strings"] + n["letters of the kit's lines"]) / full, 4)}
    if cut: k = len((out / "parts.tsv").read_text(encoding="utf-8")); rep["sparse parts against the full ones"] = round(n["letters of the sparse parts"] / max(1, n["letters of the full parts"]), 4); rep["parts with their lines"] = round((n["letters of the sparse parts"] + k) / max(1, n["letters of the full parts"]), 4)
    save("sparse.json", json.dumps(rep, ensure_ascii=False, indent=1)); back = unpack_edition(index, out, words, tree=tree, cut=cut)
    for name in second:
        if [x or "" for x in channel[name]] != back["parts", name]: save("NOT-EXACT", f"{name} parts\n"); raise SystemExit(f"{name}: the channel `parts` does not come back")
    for name, (f, lines) in files.items():
        for vi, (x, y) in enumerate(zip(lines, back[name])):
            if (x or "") != y: save("NOT-EXACT", f"{name} line {vi}\n"); raise SystemExit(f"{name}, line {vi}: the full string does not come back (an entry `_`, or units out of order in the full file?)")
    return {**rep, "exact": True}

def unpack_edition(index, sparse, words, out=None, tree=None, cut=None):
    """{book: [the full strings]} from the kit's lines + the sparse files; written as <BOOK>_<fp>.json into `out` if given.
    With the cut also {('parts', book): [the strings of the channel `parts`]}, written as <BOOK>_<fp>.parts.json."""
    sparse = Path(sparse); rep = json.loads((sparse / "sparse.json").read_text(encoding="utf-8")); tsv = lambda f: [l.split("\t") for l in (sparse / f).read_text(encoding="utf-8").split("\n")[1:] if l]
    if rep["format"] != FORMAT: raise SystemExit(f"not {FORMAT}: {rep['format']}")
    if (rep["kinds"], rep["relations"]) != (KINDS, RELATIONS): raise SystemExit("made with other kinds of units or relations than this program knows")
    if rep["tree"] != bool(tree): raise SystemExit("made with the source trees: give them" if rep["tree"] else "made without the source trees: give none")
    R = rep["settings"]; B, files = [], {}
    for f in sorted(x for x in sparse.glob("*.sparse.json") if not x.name.endswith(".parts.sparse.json")):
        name = f.name.split("_")[0]; X = json.loads((Path(index) / f"{name}.json").read_text(encoding="utf-8")); UN = json.loads((Path(index) / f"{name}_units.json").read_text(encoding="utf-8"))
        B.append((name, X, UN, words(name) or {})); files[name] = (f, json.loads(f.read_text(encoding="utf-8")))
    fr = Frame(B, tree); heb = {l: x > 10_000_000 for x, l in fr.lex.items()}; forms = [l for _, l in tsv("forms.tsv")]
    ties = [(1 if c == "0" else 2, int(f), int(c), x, int(n), int(of)) for f, c, x, n, of in tsv("ties.tsv") if x.startswith("~") or x in heb]
    first = fr.by_form(rows_in(fr, forms, ties, lambda x: heb[x]), R); see = speak({tuple(l[:5]): l[5] for l in tsv("places.tsv")}); common = common_forms(fr, R["common"]); full = {}
    if cut and not rep["parts"]: raise SystemExit("this sparse edition has no parts line: give no cut")
    pl = {tuple(l[:4]): tuple(map(int, l[4].split(","))) if l[4] != "-" else () for l in tsv("parts.tsv")} if cut else {}
    for name, (f, lines) in files.items():
        full[name] = []; two = json.loads(f.with_name(f.name.replace(".sparse.json", ".parts.sparse.json")).read_text(encoding="utf-8")) if cut else None
        for vi, line in enumerate(lines):
            e = parse(line); b = fr.base[name, vi]; known = walk(fr, b, first, {u: P for u, (P, _) in e.items()}, common, see); full[name].append(full_line(known, e))
            if cut:
                g = {**given_parts(fr, b, {u: P for u, P in known.items() if P}, cut, pl), **{int(t.split(":")[0]): t for t in two[vi].split()}}
                full.setdefault(("parts", name), []).append(" ".join(t for _, t in sorted(g.items()) if not t.endswith(":_")))
        if out and cut: Path(out).mkdir(parents=True, exist_ok=True); (Path(out) / f.name.replace(".sparse.json", ".parts.json")).write_text(json.dumps(full["parts", name], ensure_ascii=False), encoding="utf-8")
        if out: Path(out).mkdir(parents=True, exist_ok=True); (Path(out) / f.name.replace(".sparse.json", ".json")).write_text(json.dumps(full[name], ensure_ascii=False), encoding="utf-8")
    return full

def run_words(run):
    """words(book) for a run of this engine: {the index's verse key: [letters]} (the run's own verse numbers)."""
    import duckdb
    from .engine import DATA
    con = duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True); code = {int(l.split("\t")[0]): l.split("\t")[1].strip() for l in (DATA / "books.tsv").read_text().split("\n")[1:] if l}
    by = C.defaultdict(lambda: C.defaultdict(list))
    for l, b, ch, v in con.execute("select letters, book, chapter, verse from word order by word_id").fetchall(): by[code[b]][f"{code[b]} {ch}:{v}"].append(l)
    con.close(); return lambda book: dict(by.get(book, {}))

def read_cut(path):
    """{word: [the role of each piece]} from a delivered cut (.split.json or .split.json.gz: words: {word: [[letters, role], ...]})."""
    import gzip
    with (gzip.open if str(path).endswith(".gz") else open)(path, "rt", encoding="utf-8") as f: d = json.load(f)["words"]
    return {w.lower(): [r for _, r in v] for w, v in d.items()}

PLACE = {"stem": "stem", "before the stem": "prefix", "after the stem": "suffix", "inside": "infix"}

def split_words(rows):
    """(form, word, piece number, piece, kind) of every word's first cut -> {form: [[piece, role]]}: the cut most of the form's places have; only cuts whose pieces are the form's letters."""
    by, n = C.defaultdict(list), C.defaultdict(C.Counter)
    for form, w, k, piece, kind in rows: by[form, w].append((k, piece, kind))
    for (form, _), v in by.items():
        v.sort(); cut = tuple((p, PLACE.get(kind, "other")) for _, p, kind in v)
        n[form][cut if "".join(p for p, _ in cut) == form else ((form, "whole"),)] += 1
    out = {}
    for form, c in sorted(n.items()):
        cut = min(c, key=lambda x: (-c[x], x)); out[form] = [list(x) for x in cut] if len(cut) > 1 else [[form, "whole"]]
    return out

def main_split(args):
    """splitfile RUN OUT.json: the kit's own cut of every form of the run in the shape of a delivered cut (read_cut reads it)."""
    import duckdb
    run, out = args[:2]
    if Path(out).exists(): raise SystemExit(f"refused: {out} exists")
    con = duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True)
    W = split_words(con.execute("select w.letters, p.word_id, p.k, p.letters, p.kind from part p join word w using (word_id) where p.cut_id = 1").fetchall()); con.close()
    st = {"format": "bcv-split", "made_by": "lashon.kitengine.sparse splitfile", "forms": len(W), "forms cut": sum(len(v) > 1 for v in W.values())}
    Path(out).write_text(json.dumps({"stats": st, "words": W}, ensure_ascii=False), encoding="utf-8"); print(json.dumps(st))

def main(args):
    opts = {a.split("=")[0]: a.split("=", 1)[1] for a in args if a.startswith("--")}; run, index, edition, out = [a for a in args if not a.startswith("--")]
    tree = tree_of(opts["--tree"].split(",")) if "--tree" in opts else None; words = run_words(run); rep = pack_edition(index, edition, words, out, tree, cut=read_cut(opts["--cut"]) if "--cut" in opts else None)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("settings", "kinds", "relations")}, ensure_ascii=False))
