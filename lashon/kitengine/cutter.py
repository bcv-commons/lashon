"""The cutting instructions of a language, as data in its kit, and the one program that carries them out.

  cutkit SPLIT.json OUT            a chosen cut (the shape of a delivered cut: {"words": {form: [[letters, role], ...]}}) -> OUT/cut-pieces.tsv, cut-forms.tsv, cut.json
  cutwords KITCUT USJ EDITION OUT  the words of an edition cut by these instructions -> a bcv-split folder (OUT/words.parquet, _split.json), one row per part per occurrence,
                                   checked token by token against the text

  cutline KITCUT INDEX EDITION TEXT TREEFILES OUT [--map=VERSEMAP.json]      the parts line of an edition whose words are linked already: which piece of a cut word each link goes to -> OUT/<book file>.parts.json

cut-pieces.tsv: role (prefix, suffix, infix), letters, forms: the beginnings and endings this language's words are cut at, with the number of forms that have them.
cut-forms.tsv:  letters, cut: how a form of the text is cut, its pieces apart by `|`, the stem between brackets: `ba|[ntu]`. A form that is kept whole is not cut: `[ntu]`.
cut-renders.tsv: role, letters, source, n, of: of the `of` links this source word (its dictionary word, `~kind:letters` for a part of a word, or `class N`) has to words with this
piece, `n` go to the piece itself. The line by the word speaks before the line by its class. A link goes to the piece with the highest share, if that is at least a half; else to the stem.
The links of the words themselves are never changed, so nothing is lost by the parts line.
The program, the same for every language: a form of the table is cut as the table says. Any other form: beginnings and endings of the list are taken off, the longest
first, as long as what is left is at least `least` letters; it is cut only if what is left is a stem or a whole form of the table, and the most letters left wins. Else it stays whole.
Which pieces are in the list is decided per language, by what the pieces do in the alignment (see the kit engine's page); nothing here knows any language."""
import json, unicodedata as ud, collections as C
from pathlib import Path

LEAST = 2
SAME = str.maketrans("\u2019\u02bc\u2018\u02bb\ua78c", "'''''")
ROLES = {"prefix": "prefix", "suffix": "suffix", "infix": "infix"}

def one_stem(v):
    """A cut with one stem: where none is named the longest piece is it; two stems side by side stay two pieces, both stems."""
    if len(v) < 2 or any(r not in ROLES for _, r in v): return v
    k = max(range(len(v)), key=lambda i: (len(v[i][0]), -i))
    return [[p, "stem" if i == k else "prefix" if i < k else "suffix"] for i, (p, _) in enumerate(v)]

def write_kit(words, out, about):
    """The instructions from a chosen cut."""
    out = Path(out)
    if out.exists(): raise SystemExit(f"refused: {out} exists")
    words = {w: one_stem(v) for w, v in words.items()}
    n = C.Counter((r, p) for v in words.values() if len(v) > 1 for p, r in v if r in ROLES); out.mkdir(parents=True)
    (out / "cut-pieces.tsv").write_text("role\tletters\tforms\n" + "".join(f"{r}\t{p}\t{k}\n" for (r, p), k in sorted(n.items(), key=lambda x: (x[0][0], -x[1], x[0][1]))), encoding="utf-8")
    line = lambda w, v: "|".join(p if r in ROLES else f"[{p}]" for p, r in v) if len(v) > 1 else f"[{w}]"
    (out / "cut-forms.tsv").write_text("letters\tcut\n" + "".join(f"{w}\t{line(w, v)}\n" for w, v in sorted(words.items())), encoding="utf-8")
    st = {"format": "kit-cut/0.1", "least": LEAST, "forms": len(words), "forms cut": sum(len(v) > 1 for v in words.values()), "pieces": len(n), **about}
    (out / "cut.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8"); return st

class Cutter:
    def __init__(self, kit):
        kit = Path(kit); rows = lambda f: [l.split("\t") for l in (kit / f).read_text(encoding="utf-8").split("\n")[1:] if l]
        self.about = json.loads((kit / "cut.json").read_text(encoding="utf-8")); self.least = self.about["least"]; self.forms, self.stems = {}, set()
        for w, c in rows("cut-forms.tsv"):
            v, stem = [], None
            for p in c.split("|"):
                if p.startswith("["): stem = len(v) if stem is None else stem; v.append([p[1:-1], "stem"])
                else: v.append([p, None])
            for i, x in enumerate(v): x[1] = x[1] or ("prefix" if i < stem else "suffix" if all(y[1] != "stem" for y in v[i:]) else "infix")
            self.forms[w] = v if len(v) > 1 else [[w, "whole"]]; self.stems |= {p for p, r in self.forms[w] if r in ("stem", "whole")}
        self.pre = {p for r, p, _ in rows("cut-pieces.tsv") if r == "prefix"}; self.suf = {p for r, p, _ in rows("cut-pieces.tsv") if r == "suffix"}

    def small(self, w):
        """A form in small letters: [[piece, role]]."""
        if w in self.forms: return self.forms[w]
        best, todo, seen = None, [([], w, [])], set()
        while todo:
            a, m, z = todo.pop()
            if (m, len(a)) in seen: continue
            seen.add((m, len(a)))
            if (a or z) and m in self.stems and (best is None or (len(m), -len(a) - len(z)) > (len(best[1]), -len(best[0]) - len(best[2]))): best = (a, m, z)
            if len(a) + len(z) >= 4: continue
            for k in range(1, len(m) - self.least + 1):
                if m[-k:] in self.suf: todo.append((a, m[:-k], [m[-k:]] + z))
                if m[:k] in self.pre: todo.append((a + [m[:k]], m[k:], z))
        if best is None: return [[w, "whole"]]
        return [[p, "prefix"] for p in best[0]] + [[best[1], "stem"]] + [[p, "suffix"] for p in best[2]]

    def cut(self, word):
        """A word as it is written, its pieces as written: a cut that would fall inside a letter's change of case keeps the word whole."""
        w = ud.normalize("NFC", word); low = [c.lower().translate(SAME) for c in w]; v = self.small("".join(low))
        if "".join(low) != w.lower().translate(SAME): v = self.forms.get(w.lower().translate(SAME)) or v      # a letter whose small form depends on its place (sigma)
        if len(v) == 1 or sum(map(len, low)) != sum(len(p) for p, _ in v): return [[w, "whole"]]
        ends, k = {0: 0}, 0
        for i, c in enumerate(low): k += len(c); ends[k] = i + 1
        out, k = [], 0
        for p, r in v:
            if k not in ends or k + len(p) not in ends: return [[w, "whole"]]
            out.append([w[ends[k]:ends[k + len(p)]], r]); k += len(p)
        return out if all(p for p, _ in out) else [[w, "whole"]]

def learn_renders(verses, least=5):
    """verses: (pieces per word [[letters, role], ...], links [(word, name, class, content, set of pieces)]) from an alignment of the pieces -> the lines of cut-renders.tsv."""
    n, of = C.Counter(), C.Counter()
    for cuts, links in verses:
        for j, name, cl, content, ps in links:
            v = cuts[j]
            if len(v) < 2 or content: continue
            for k, (p, r) in enumerate(v):
                if r == "stem": continue
                for x in (name, f"class {cl}"): of[r, p.lower(), x] += 1; n[r, p.lower(), x] += k in ps
    return [(*k, n[k], of[k]) for k in sorted(of) if of[k] >= least and 2 * n[k] >= of[k]]

def read_renders(kit):
    return {(r, p, x): int(n) / int(of) for r, p, x, n, of in (l.split("\t") for l in (Path(kit) / "cut-renders.tsv").read_text(encoding="utf-8").split("\n")[1:] if l)}

def piece_of(v, name, cl, content, renders):
    """The place of the piece a source word goes to in a cut word, None for a word that is not cut. A source word with a meaning of its own (content) goes to the stem."""
    if len(v) < 2: return None
    best = (0.0, None)
    for k, (p, r) in enumerate(v):
        if r == "stem" or content: continue
        x = renders.get((r, p.lower(), name)); x = renders.get((r, p.lower(), f"class {cl}"), 0.0) if x is None else x
        if x > best[0]: best = (x, k)
    return best[1] if best[0] >= 0.5 else next((k for k, (_, r) in enumerate(v) if r == "stem"), None)

def parts_line(line, units, cuts, renders):
    """One verse: the full string of the word links, units [(name, class, content)], cuts per word -> the string of the channel `parts`."""
    from .sparse import parse
    out = []
    for u, (js, _) in sorted(parse(line).items()):
        t = []
        for j in sorted(js):
            k = piece_of(cuts[j], *units[u], renders) if j < len(cuts) else None; t.append(f"{j}" if k is None else f"{j}.{k}")
        if any("." in x for x in t): out.append(f"{u}:" + ",".join(t))
    return " ".join(out)

def rows_of(book, ch, vs, tokens, cutter):
    out = []
    for i, t in enumerate(tokens):
        v = cutter.cut(t)
        if "".join(p for p, _ in v) != ud.normalize("NFC", t): v = [[t, "whole"]]
        for k, (p, r) in enumerate(v):
            out.append({"book": book, "chapter": ch, "verse": vs, "i": i, "token": t, "word": t, "written": None, "host": None, "part": k, "slot": r, "text": p,
                        "form": None, "position": None, "chain_id": None, "tone": None, "label": None, "p_split": 1.0 if len(v) > 1 and k == 0 else None})
    return out

def main_kit(args):
    d = json.loads(Path(args[0]).read_text(encoding="utf-8")); print(json.dumps(write_kit(d["words"], args[1], {"from": Path(args[0]).name}), ensure_ascii=False))

def main_words(args):
    import hashlib, io, pyarrow as pa, pyarrow.parquet as pq
    from lashon.base.usj_source import TOKENIZER_VERSION, tokenize, read_verses
    from lashon.base.text_fingerprint import book_file_hash
    from lashon.cuts.split_format import SPEC, check
    kit, usj, edition, out = args[:4]; usj, out = Path(usj), Path(out)
    if out.exists(): raise SystemExit(f"refused: {out} exists")
    c = Cutter(kit); rows, fp, n = [], {}, C.Counter()
    for f in sorted(usj.glob("*.json")):
        book = f.stem.split("-", 1)[-1]; fp[book] = book_file_hash(f)
        for (ch, v), text in read_verses(f, warn=io.StringIO()).items():
            t = tokenize(text); r = rows_of(book, ch, v, t, c); rows += r; n["words"] += len(t); n["words cut"] += sum(x["part"] == 1 for x in r)
            n["words the table knows"] += sum(ud.normalize("NFC", x).lower().translate(SAME) in c.forms for x in t)
    s = pa.string(); i = pa.int64()
    schema = pa.schema([("book", s), ("chapter", i), ("verse", i), ("i", i), ("token", s), ("word", s), ("written", s), ("host", i), ("part", i), ("slot", s), ("text", s), ("form", s), ("position", i), ("chain_id", s), ("tone", s), ("label", s), ("p_split", pa.float64())])
    out.mkdir(parents=True); pq.write_table(pa.Table.from_pylist(rows, schema=schema), out / "words.parquet")
    head = {"spec": SPEC, "edition": edition, "tokenizer_version": TOKENIZER_VERSION, "source": f"lashon.kitengine.cutter, kit-cut/0.1 ({c.about.get('from', '')})", "basis": "derived", "numbering": "part = place in the kit's cut of the written token",
            "sha256": hashlib.sha256((out / "words.parquet").read_bytes()).hexdigest(), "text_licence": "see the edition's licence pointer", "books": list(fp), "text_fp": fp}
    (out / "_split.json").write_text(json.dumps(head, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(dict(n)), flush=True)
    if check(out, usj): raise SystemExit("the folder does not pass the check of its format")

def main_line(args):
    from .cutlearn import load
    opts = {a.split("=")[0]: a.split("=", 1)[1] for a in args if a.startswith("--")}; kit, index, edition, text, trees, out = [a for a in args if not a.startswith("--")]; out = Path(out)
    if out.exists(): raise SystemExit(f"refused: {out} exists")
    c, ren, by, memo, n = Cutter(kit), read_renders(kit), C.defaultdict(list), {}, C.Counter()
    for b, k, us, ws, _ in load(index, edition, text, trees, opts.get("--map")): by[b].append((us, [memo[w] if w in memo else memo.setdefault(w, c.cut(w)) for w in ws]))
    out.mkdir(parents=True)
    for b, rows in by.items():
        f = next(Path(edition).glob(f"{b}_????????.json")); lines = [parts_line(l, us, cu, ren) for l, (us, cu) in zip(json.loads(f.read_text(encoding="utf-8")), rows)]
        n["verses"] += len(lines); n["links to a piece"] += sum(t.count(".") for t in lines); (out / f"{f.stem}.parts.json").write_text(json.dumps(lines, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({"books": len(by), **n}))
