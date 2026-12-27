"""The alignment made from the kit, and the rest that the kit does not say.

  tietable RUN OUT_KIT    ->  OUT_KIT/ties.tsv              what the forms of the language are usually tied to (a section of the kit; numbers only)
  rest     RUN KIT OUT    ->  OUT/made.tsv, rest.tsv        the ties the kit gives for the text, from the kit and the source alone (no aligner, no witness), and the
                                                            run's alignment where it differs from them; report.json says how much the kit gave. It refuses
                                                            to write unless kit + rest (unpack) is the run's alignment again, link for link.

The table (ties.tsv): kind, form, cut, word, n, of, mark, path.
  kind 1: the form (its number in the kit's forms) is tied to the source's dictionary word `word` at n of the `of` places where both stand in one verse.
  kind 2: the same for a family of forms: those that begin (cut > 0) or end (cut < 0) with the first / last |cut| letters of the form named.
  kind 3: a word tied to a source word of class `cut` is also tied to the word hanging on it whose dictionary word is `word` (kind 4: whose class is `word`),
          at n of the `of` places where no other word of the verse has that hanging word. So a preposition goes with its noun where the language says so.
  mark, path: what such a tie mostly is in the run (3 sure, 2 likely; the alignment's path letter).
The rule, the same for every language (settings fromkit): a word takes the source word of its verse that its form is tied to at the highest share of places,
if that share reaches `rate` (and n `min_ties`); a form without such a line asks its families, the longest first (`family`). Of several equal source words in the verse
it takes the free one nearest to its own relative place. The surest claims choose first. A word no line speaks for stays open: so a form that mostly stays
untied is left alone, which is what the share says.
The rest holds, word by word, the whole answer of the run wherever it is not exactly what the kit gives (other source word, other mark or path, more than one
link, or no link at all: an empty line). Nothing is judged here: the rest is what is needed to get the run's alignment back, no more."""
import json, collections as C
from pathlib import Path
from .engine import SET
R0 = SET["fromkit"]

def pieces(l, least):
    """The beginnings and endings of a form that may name a family: (cut, letters), the longest first."""
    return [(k * d, l[:k] if d > 0 else l[-k:]) for k in range(len(l) - 1, least - 1, -1) for d in (1, -1)]

def main_link(d):
    """Of a word's links the main one: the surest, of the word's own tree before the others, the earliest."""
    return min(d, key=lambda s: (-d[s][0], d[s][1] != "t", s))

def table(verses, source, links, R=R0, tree=None):
    """verses: {verse: [(word, form number, letters)]}; source: {verse: [(source id, dictionary word)]}; links: {word: {source id: (mark, path)}}.
    -> rows (kind, form, cut, dictionary word, n, of, mark, path), sorted."""
    lex = {s: x for v in source.values() for s, x in v}; F = R["family"]; tied, what = C.Counter(), C.defaultdict(C.Counter); ptied = C.Counter(); name = {}
    def top(w):
        d = links.get(w)
        if not d: return {}
        out = {}
        for s, (g, p) in sorted(d.items(), key=lambda x: (x[1][0], -x[0])):      # of two links to one dictionary word the surer stays
            if s in lex: out[lex[s]] = (g, p)
        return out
    for k, ws in verses.items():
        here = {x for _, x in source.get(k, ())}
        for w, f, l in ws:
            for x, mp in top(w).items():
                if x not in here: continue
                tied[f, x] += 1; what[f, x][mp] += 1
                for cut, pc in pieces(l, F["letters"]): ptied[cut > 0, pc, x] += 1
    keep = {k for k, n in ptied.items() if n >= F["min_ties"]}; of, pof, pwhat = C.Counter(), C.Counter(), C.defaultdict(C.Counter)
    for k, ws in verses.items():
        here = {x for _, x in source.get(k, ())}
        for w, f, l in ws:
            t = top(w)
            for x in here:
                if (f, x) in tied: of[f, x] += 1
            for cut, pc in pieces(l, F["letters"]):
                for x in here:
                    if (cut > 0, pc, x) in keep:
                        pof[cut > 0, pc, x] += 1; name.setdefault((cut > 0, pc), (f, cut))
                        if x in t: pwhat[cut > 0, pc, x][t[x]] += 1
    rows = [(1, f, 0, x, n, of[f, x], *what[f, x].most_common(1)[0][0]) for (f, x), n in tied.items() if n >= R["min_ties"] and n >= R["rate"] * of[f, x]]
    if tree:      # {source id: (class, the word it hangs on)}
        deps = C.defaultdict(list); H = R["hanging"]; dn, dof, dwhat = C.Counter(), C.Counter(), C.defaultdict(C.Counter)
        for s, (_, h) in tree.items():
            if h: deps[h].append(s)
        for k, ws in verses.items():
            mine = C.defaultdict(set)
            for w, _, _ in ws:
                for s in links.get(w, ()): mine[s].add(w)
            for w, _, _ in ws:
                d = links.get(w)
                if not d: continue
                m = main_link(d)
                for x in deps.get(m, ()):
                    if x not in lex or mine[x] - {w}: continue
                    for key in ((3, lex[x], tree[m][0]), (4, tree[x][0], tree[m][0])):
                        dof[key] += 1
                        if x in d: dn[key] += 1; dwhat[key][d[x]] += 1
        rows += [(kind, 0, cm, x, n, dof[kind, x, cm], *dwhat[kind, x, cm].most_common(1)[0][0]) for (kind, x, cm), n in dn.items() if n >= H["min_ties"] and n >= H["rate"] * dof[kind, x, cm]]
    rows += [(2, *name[b, pc], x, n, pof[b, pc, x], *pwhat[b, pc, x].most_common(1)[0][0]) for (b, pc, x), n in ptied.items() if (b, pc, x) in keep and n >= F["rate"] * pof[b, pc, x]]
    return sorted(rows)

def make(verses, source, rows, letters, R=R0, fired=None, tree=None):
    """verses, source as for table(); rows: the kit's table; letters: {form number: letters}. -> {word: [(source id, mark, path)]}; fired: {word: [(place of the line in rows, source id)]}, filled if given."""
    F = R["family"]; by_form, by_piece, hang, deps = C.defaultdict(list), C.defaultdict(list), {}, C.defaultdict(list)
    for s, (_, h) in (tree or {}).items() if hang is not None else ():
        if h: deps[h].append(s)
    for i, (kind, f, cut, x, n, of, m, p) in enumerate(rows):
        if kind == 1: by_form[f].append((n / of, n, x, m, p, -i))
        elif kind > 2: hang[kind, x, cut] = (m, p, i)
        else: by_piece[cut > 0, letters[f][:cut] if cut > 0 else letters[f][cut:]].append((n / of, n, x, m, p, -i))
    out = {}
    for k, ws in verses.items():
        G = source.get(k, ()); here = C.defaultdict(list)
        for i, (s, x) in enumerate(G): here[x].append(i)
        claims = []
        for j, (w, f, l) in enumerate(ws):
            c = [r for r in by_form.get(f, ()) if r[2] in here]; depth = 0
            if not c:
                for cut, pc in pieces(l, F["letters"]):
                    c = [r for r in by_piece.get((cut > 0, pc), ()) if r[2] in here]
                    if c: depth = 1; break
            for r in (sorted(c, reverse=True)[:R["links"]] if depth == 0 else [max(c)] if c else []): claims.append((depth, -r[0], -r[1], j, w, r))
        used = set()
        for depth, _, _, j, w, (_, _, x, m, p, line) in sorted(claims):
            pos = j / max(1, len(ws) - 1) * max(1, len(G) - 1); free = [i for i in here[x] if i not in used] or here[x]; i = min(free, key=lambda i: (abs(i - pos), i)); used.add(i); out.setdefault(w, []).append((G[i][0], m, p))
            if fired is not None: fired.setdefault(w, []).append((-line, G[i][0]))
        if hang:
            lexof = dict(G); taken = {s for w, _, _ in ws for s, _, _ in out.get(w, ())}
            for w, _, _ in ws:
                if w not in out: continue
                m = out[w][0][0]
                for x in sorted(deps.get(m, ())):
                    if x in taken or x not in lexof: continue
                    line = hang.get((3, lexof[x], tree[m][0])) or hang.get((4, tree[x][0], tree[m][0]))
                    if line:
                        out[w].append((x, line[0], line[1])); taken.add(x)
                        if fired is not None: fired[w].append((line[2], x))
    for v in out.values(): v.sort()
    return out

def pruned(verses, source, links, rows, letters, R=R0, tree=None):
    """The table without the lines that never speak, or that are wrong more often than right (the source word they give is none of the run's for that word)."""
    for _ in range(R["prune_rounds"]):
        fired = {}; made = make(verses, source, rows, letters, R, fired, tree); good, bad = C.Counter(), C.Counter()
        for w, v in fired.items():
            for i, s in v: (good if s in links.get(w, ()) else bad)[i] += 1
        keep = [r for i, r in enumerate(rows) if good[i] and good[i] >= bad[i]]
        if len(keep) == len(rows): break
        rows = keep
    return rows

def rest(links, made):
    """{word: [(source id, mark, path)]} wherever the run's answer is not exactly the kit's; [] = the kit links a word the run leaves open."""
    out = {}
    for w in sorted(set(links) | set(made)):
        full = sorted((s, g, p) for s, (g, p) in links.get(w, {}).items())
        if full != made.get(w, []): out[w] = full
    return out

def unpack(made, R):
    """{word: [(source id, mark, path)]}: the kit's ties with the rest laid over them."""
    return {w: v for w, v in {**made, **R}.items() if v}

def read_run(run):
    """(verses, source, links, {form number: letters}, {source id: (class, the word it hangs on)}) from a run's database."""
    import duckdb
    from .alignment import links
    con = duckdb.connect(str(Path(run) / "language.duckdb"), read_only=True); q = lambda s, *a: con.execute(s, a).fetchall(); num = {l: f for f, l in q("select form, letters from form")}
    verses, source = C.defaultdict(list), C.defaultdict(list)
    for w, l, b, ch, v in q("select word_id, letters, book, chapter, verse from word order by word_id"): verses[b, ch, v].append((w, num[l], l))
    tree = {}
    for s, x, b, ch, v, cl, h in q("select f1, f6, f78, f79, f80, f8, f76 from s_word where ed = ? order by f1", SET["answers"]["source_edition"]): source[b, ch, v].append((s, x)); tree[s] = (cl, h)
    L = {w: dict(d) for w, d in links(q).items()}; con.close(); return verses, source, L, {f: l for l, f in num.items()}, tree

HEAD = "kind\tform\tcut\tword\tn\tof\tmark\tpath\n"
def write_table(rows, kit):
    kit = Path(kit); kit.mkdir(parents=True, exist_ok=True)
    if (kit / "ties.tsv").exists(): raise SystemExit(f"exists: {kit / 'ties.tsv'}")
    with open(kit / "ties.tsv", "w", encoding="utf-8") as f: f.write(HEAD); f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
def read_table(kit):
    return [tuple(int(x) if i < 7 else x for i, x in enumerate(l.rstrip("\n").split("\t"))) for l in list(open(Path(kit) / "ties.tsv", encoding="utf-8"))[1:]]

def main_table(run, kit):
    verses, source, L, letters, tree = read_run(run); rows = pruned(verses, source, L, table(verses, source, L, tree=tree), letters, tree=tree); write_table(rows, kit)
    return {"lines for forms": sum(r[0] == 1 for r in rows), "lines for families": sum(r[0] == 2 for r in rows), "lines for hanging words": sum(r[0] > 2 for r in rows)}

def main_rest(run, kit, out):
    """The rest of a run against its kit, checked: kit + rest must be the run's alignment exactly."""
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    verses, source, L, letters, tree = read_run(run); made = make(verses, source, read_table(kit), letters, tree=tree); X = rest(L, made)
    full = {w: sorted((s, g, p) for s, (g, p) in d.items()) for w, d in L.items() if d}
    if unpack(made, X) != full: raise SystemExit("kit and rest do not give the run's alignment again")
    out.mkdir(parents=True)
    with open(out / "rest.tsv", "w", encoding="utf-8") as f:
        f.write("word\tsource\tmark\tpath\n"); f.writelines(f"{w}\t{s}\t{g}\t{p}\n" for w, v in X.items() for s, g, p in (v or [("", "", "")]))
    with open(out / "made.tsv", "w", encoding="utf-8") as f: f.write("word\tsource\tmark\tpath\n"); f.writelines(f"{w}\t{s}\t{g}\t{p}\n" for w, v in sorted(made.items()) for s, g, p in v)
    n = sum(len(v) for v in verses.values()); same = sum(1 for w in made if w not in X); why = C.Counter(); pairs = lambda v: {s for s, _, _ in v}
    for w, v in X.items():
        if w not in made: why["no line of the kit speaks"] += 1
        elif not v: why["the kit links, the run leaves open"] += 1
        elif pairs(v) == pairs(made[w]): why["same source words, other mark or path"] += 1
        elif pairs(v) > pairs(made[w]): why["the run has a further link"] += 1
        elif pairs(v) < pairs(made[w]): why["the kit gives a link too many"] += 1
        else: why["another source word"] += 1
    src = sum(1 for w, v in made.items() if pairs(v) == set(L.get(w, ())))
    rep = {"words": n, "words whose source words the kit gives": src, "share (source word)": round(src / max(1, len(full)), 4), "words with a link in the run": len(full), "links in the run": sum(map(len, full.values())), "given by the kit exactly": same, "share of the run's linked words": round(same / max(1, len(full)), 4),
           "words in the rest": len(X), "share of all words in the rest": round(len(X) / max(1, n), 4), "why in the rest": dict(why.most_common()), "exact": True}
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8"); return rep
