"""The onboarding: a language from its text to the plain files the intake reads.

  onboard EDITION OUT [--sister=INTAKE_TREE]   ->  OUT/words.tsv      verse n, verse id, part (read | held), place j, word, letters, joined (0 | 1)
                                                   OUT/pairs.tsv      verse n, place j, source place i, source word id, its class, its dictionary
                                                                      word, the passes (forward and reverse of each run), short-form steadiness,
                                                                      then one column per witness: 1 confirmed, -1 against, 0 silent, empty = no answer
                                                   OUT/source.tsv     every source word of every verse: place, id, class, dictionary word
                                                   OUT/witnesses.json the witnesses in column order, which answer the same at every strength
                                                                      ("flat"), and their answers on pairs dealt by lot
                                                   OUT/aligner/...    the aligner's files of every run, kept
  language EDITION OUT [--sister=...]          ->  OUT/in (the above) and OUT/run (the whole path: intake, kit, tree, view, kit, tree)

What is done, the same for every language:
  1. the text is loaded verse by verse beside the source (the loader of lashon.loop: it writes the ledger line first, reads
     every chapter (`all_chapters` in the settings; else those kept for an exam stay closed) and keeps a fifth of the chapters apart as `held`: scored on, never learned from);
  2. the aligner (a tool, no seed) runs on the text against the source's dictionary words; on the text against each translation of the
     source into a third language that is tied to the source word by word (a WITNESS: a pair is confirmed when a word of that
     translation tied to the source word is tied to the word of the text); on the text cut to its first letters (short forms); and on
     the language's own books of the second source, where it has them;
  3. names are compared by their spelling (a witness without the aligner); a related language's finished tree may be a witness;
  4. every pair any run proposes is written with what each run and each witness says of it. Nothing is decided here: the intake decides.

Every number is in settings.json under "onboard". What lies on the machine is said in the local paths file under "onboard": the loader's
tables, where the texts are, the translations to go through, and the list of CLOSED languages, without which nothing is onboarded; an
edition of a closed language is refused. The aligner's binary is `paths.aligner`."""
import contextlib, fcntl, os, json, random, subprocess, tempfile, unicodedata, collections as C
from pathlib import Path
from .engine import SET, DATA, merged
from . import heldback

BOOKS = [l.split("\t")[1].strip() for l in list(open(DATA / "books.tsv"))[1:]]
LETTERS = {chr(int(l.split("\t")[0], 16)): l.rstrip("\n").split("\t")[1] for l in list(open(DATA / "sound_letters.tsv", encoding="utf-8"))[1:]}      # letters of other scripts as Latin letters
HYPHENS = ("-", "\u2011", "\u2010")

def O(): return SET["onboard"]

def local():
    p = SET["paths"].get("onboard")
    if not p or not p.get("closed"): raise SystemExit("onboarding needs the local paths file with its 'onboard' block and the list of closed languages")
    return p

def refuse(edition):
    if edition[:3].lower() in {x.lower() for x in local()["closed"]}: raise SystemExit(f"refused: {edition[:3]} is a closed language")

def config(edition, tanakh=False):
    P = local(); c = dict(P["loader"]); text = P["texts"].format(edition=edition)
    if not Path(text).is_dir(): raise SystemExit(f"no text of {edition}")
    c.update(name=O()["name"], text=text, material=f"text/{edition}", part=None, fold=O()["fold"])
    if O()["all_chapters"]: c.update(all_chapters=True, unread=[])
    if tanakh: c["tanakh"] = P["tanakh"]
    return c

def load(edition):
    """(verses, joined): the verses read and held, in the loader's order, each {n, id, part, tgt [words], src [dictionary words], pairs {}};
    joined {(n, j): 1} for a word written with a hyphen onto the word before."""
    refuse(edition)
    from lashon.loop import real as T, model as M
    c = config(edition); read, held = T.load(c, Path(__file__))
    V = [{"n": n, "id": v["id"], "part": "read" if n < len(read) else "held", "tgt": [x.lower() for x in v["tgt"]], "src": [w[M.X] for w in v["src"]], "pairs": {}} for n, v in enumerate(read + held)]
    return V, between(V, c)

def between(V, c):
    """What stands between the words, from the same chapters read again: {(n, j): 1} for a word joined by a hyphen; every verse gets its pieces (`cut`). c: the edition's config."""
    from lashon.loop import real as T
    from lashon.base import usj_source as U
    by = {v["id"]: v for v in V}; J = {}
    for book in sorted({i.split(" ")[0] for i in by}):      # the same chapters again, for what stands between the words
        with open(os.devnull, "w") as quiet: verses = U.read_verses(next(Path(c["text"]).glob(f"*-{book}.json")), warn=quiet)
        for (ch, vs), said in verses.items():
            v = by.get(f"{book} {ch}:{vs}")
            if v is None: continue
            said = unicodedata.normalize("NFC", said).translate(T.APOSTROPHES); prev = None; z = []; cut = []; k = 0; marks = set(SET["frame"]["marks"])
            for m in T.WORD.finditer(said):
                k += bool(prev is not None and marks & set(said[prev:m.start()])); cut.append(k); z.append((m.group().lower(), int(prev is not None and said[prev:m.start()] in HYPHENS))); prev = m.end()
            if [w for w, _ in z] == v["tgt"]: J.update({(v["n"], j): 1 for j, (_, x) in enumerate(z) if x}); v["cut"] = cut
    return J

def tanakh_verses(edition, nt, twin=False):
    """The language's own books of the second source, as (dictionary words, words) per verse; None when it has too few. The loader
    writes the ledger line."""
    from lashon.loop import real as T, model as M
    try: read, _ = T.load(config(edition, tanakh=True), Path(__file__))
    except (SystemExit, Exception) as x: return None, f"none ({str(x)[:80] or type(x).__name__})"
    if twin:                                 # the New Testament's held verses are not in `nt`: told by the book; the Hebrew number of a verse by the English one
        N = ((SET["paths"].get("sources") or {}).get("hbo") or SET["paths"]).get("second_source", {}).get("numberings"); own = {b: a for a, b in json.load(open(Path(N) / "eng.json", encoding="utf-8"))["map"].items()} if N else {}
        first_source = lambda i: i.split(" ")[0] in BOOKS[39:]
    V = [([w[M.X] for w in v["src"]], [x.lower() for x in v["tgt"]]) for v in read if v.get("id") not in nt and not (twin and (first_source(v.get("id") or "") or any(heldback.held(k) for k in (v["id"], own.get(v["id"], v["id"])))))]
    return (V, f"{len(V)} verses") if len(V) >= O()["tanakh_min_verses"] else (None, f"none (only {len(V)} verses)")

# ---- the aligner

def one_run(folder, k):
    """One run of the aligner on folder/s and folder/t, started; the caller waits."""
    return subprocess.Popen([SET["paths"]["aligner"], "--overwrite", "-m", str(O()["model"]), "-s", str(folder / "s"), "-t", str(folder / "t"), "-f", str(folder / f"{k}.forward"), "-r", str(folder / f"{k}.reverse")],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

@contextlib.contextmanager
def aligner_alone():
    """The aligner fills every core by itself: of several runs of this program on one computer only one aligns at a time, the others wait."""
    with open(Path(tempfile.gettempdir()) / f"lashon-aligner-{os.getuid()}.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)        # given back when the file is closed, also when the program ends early
        yield

def align(jobs):
    """jobs: (folder, source lines, target lines, runs). Every run of every job, a few side by side."""
    q = []
    for folder, s, t, runs in jobs:
        folder.mkdir(parents=True)
        (folder / "s").write_text("".join(x + "\n" for x in s), encoding="utf-8"); (folder / "t").write_text("".join(x + "\n" for x in t), encoding="utf-8")
        q += [(folder, k) for k in range(runs)]
    live = []
    with aligner_alone():
        while q or live:
            while q and len(live) < O()["side_by_side"]: f, k = q.pop(0); live.append((f, k, one_run(f, k)))
            f, k, p = live.pop(0)
            if p.wait(): raise SystemExit(f"the aligner failed: {f.name}, run {k}")

def lines_of(folder, k, side, n):
    got = (folder / f"{k}.{side}").read_text().split("\n")[:n]
    if len(got) != n: raise SystemExit(f"the aligner gave another number of lines than there are verses: {folder.name}, run {k}")
    return got

def both_ways(folder, runs, n):
    """Per line: {(source place, target place): the runs in which the pair stands in both directions}."""
    got = [C.Counter() for _ in range(n)]
    for k in range(runs):
        f, r = (lines_of(folder, k, s, n) for s in ("forward", "reverse"))
        for x in range(n):
            for p in set(f[x].split()) & set(r[x].split()): got[x][tuple(map(int, p.split("-")))] += 1
    return got

def passes(V, folder, runs):
    """Every pair any pass proposes, with its passes: forward and reverse of each run."""
    for k in range(runs):
        for d, side in enumerate(("forward", "reverse")):
            for v, line in zip(V, lines_of(folder, k, side, len(V))):
                for p in line.split(): i, j = map(int, p.split("-")); v["pairs"].setdefault((i, j), [0] * (2 * runs))[2 * k + d] = 1

def short(V, folders, runs, text_runs):
    """{(n, i, j): 1 tied both ways in some run of the short text, 2 in every run at one length, 3 at both}; a pair only the short text
    ties steadily is added to the verse's pairs as a proposal without passes."""
    t = [both_ways(f, runs, len(V)) for f in folders]; got = {}
    for x, v in enumerate(V):
        for ij in sorted(set().union(*(c[x] for c in t))):
            st = 1 + sum(c[x][ij] == runs for c in t); got[(v["n"],) + ij] = st
            if ij not in v["pairs"] and st >= 2: v["pairs"][ij] = [0] * (2 * text_runs)
    return got

# ---- the source's ids

def greek_ids():
    """{(verse key, dictionary word number): [(word id, class) in the verse's order]} of the source tree."""
    import pyarrow.parquet as pq
    g = pq.read_table(SET["paths"]["source_tree"], columns=["1", "4", "6", "8"]).to_pydict(); got = C.defaultdict(list)
    for gid, pos, lx, cl in sorted(zip(g["1"], g["4"], g["6"], g["8"]), key=lambda x: x[1]): got[gid // 1000, lx].append((gid, cl))
    return got

def number(vid):
    """The verse's number in the tree's word ids: 'ACT 15:26' -> 205015026."""
    bk, cv = vid.split(); ch, vs = map(int, cv.split(":")); return (200000 + (BOOKS.index(bk) + 1) * 1000 + ch) * 1000 + vs

def join_merged(V, ids):
    """Merged verses (engine.merged): the source words of the verses the text lacks go to the verse that holds their words. v["more"] = [(verse
    id, where its source words start)]. Returns how many verses were joined."""
    size = C.Counter(); words = C.defaultdict(list); split = lambda n: (n // 1000000, n // 1000 % 1000, n % 1000); at = {split(number(v["id"])): v for v in V}; n = 0
    for (k, lx), have in ids.items():
        size[split(k)] += len(have)
        for g, _ in have: words[split(k)].append((g, lx))
    token = {w.split(":")[1]: w for v in V for w in v["src"]}; prefix = next((w.split(":")[0] for v in V for w in v["src"]), "")
    for k, more in merged({k: len(v["tgt"]) for k, v in at.items()}, size).items():
        v = at[k]; v["more"] = []
        for m in more:
            v["more"].append((v["id"].split(":")[0] + f":{m[2]}", len(v["src"]))); n += 1
            v["src"] = v["src"] + [token.get(str(lx), f"{prefix}:{lx}") for _, lx in sorted(words[m])]
    return n

def join_third(V, words):
    """The third text of merged verses, its verses one after the other: {verse id: [(joined to, where it starts)]}."""
    moved = {}
    for v in V:
        for vid, _ in v.get("more", ()): have = words.get(v["id"], []); moved[vid] = (v["id"], len(have)); words[v["id"]] = have + words.get(vid, [])
    return moved

def move_bridge(bridge, moved):
    """The bridge's places of the joined verses, moved along."""
    for (g, vid) in [k for k in bridge if k[1] in moved]: to, start = moved[vid]; bridge[g, to] = {x + start for x in bridge.pop((g, vid))}
    return bridge

def gids(v, ids):
    """{source place: (word id, class)} of a verse: the n-th word with a dictionary word is the n-th word of the tree with it."""
    taken = C.Counter(); got = {}; starts = [(0, v["id"])] + [(s, vid) for vid, s in v.get("more", ())]; keys = {s: number(vid) for s, vid in starts}; key = None
    for i, w in enumerate(v["src"]):
        if i in keys: key = keys[i]; taken.clear()
        d = w.split(":")[1]; lx = int(d) if d.isdigit() else -1; have = ids.get((key, lx), []); k = taken[lx]; taken[lx] += 1; got[i] = have[k] if k < len(have) else (0, 0)
    return got

# ---- the witnesses: each answers vote(verse, source word id, place j) with 1 confirmed, -1 against, 0 silent, None no answer

def third(parts):
    """A translation of the source into a third language, from its published parts: ({verse id: [dictionary word of each written word]},
    {verse id: [the words' numbers in the verse]})."""
    import pyarrow.parquet as pq
    p = pq.read_table(parts, columns=["level", "word_id", "lexeme", "carrier", "text"]).to_pydict(); word = {}
    for lv, wid, lx, car, tx in zip(p["level"], p["word_id"], p["lexeme"], p["carrier"], p["text"]):
        if lv == 1 and (car or wid not in word): word[wid] = (lx or tx or "x").replace(" ", "_")
    got = C.defaultdict(dict)
    for wid, lx in word.items():
        d = wid.split(":")[1]; got[f"{BOOKS[int(d[:2]) - 1]} {int(d[2:5])}:{int(d[5:8])}"][int(d[8:])] = lx
    return {k: [x for _, x in sorted(v.items())] for k, v in got.items()}, {k: sorted(v) for k, v in got.items()}

def bridge_of(path, places):
    """{(source word id, verse id): the places, in the third text's verse, of the words the published bridge ties to the source word}."""
    import pyarrow.parquet as pq
    b = pq.read_table(path, columns=["greek_id", "book", "chapter", "verse", "i"]).to_pydict(); got = C.defaultdict(set)
    at = {k: {w: x for x, w in enumerate(ws)} for k, ws in places.items()}      # the bridge's place i is the written word numbered i + 1
    for gid, bk, ch, vs, i in zip(b["greek_id"], b["book"], b["chapter"], b["verse"], b["i"]):
        x = at.get(f"{bk} {ch}:{vs}", {}).get(i + 1)
        if x is not None: got[200000000000 + int(gid[1:]), f"{bk} {ch}:{vs}"].add(x)
    return got

class Through:
    """The path through a third text. tie: {verse n: {place there: {word place j: runs tied both ways}}}; bridge as bridge_of gives it."""
    def __init__(self, tie, bridge, runs):
        self.tie, self.bridge = tie, bridge; self.need = max(1, runs // 3); self.strong = (2 * runs + 2) // 3
    def vote(self, v, gid, j):
        hs = self.bridge.get((gid, v["id"]))
        if not hs or v["n"] not in self.tie: return 0
        ties = self.tie[v["n"]]; other = False
        for h in hs:
            t = ties.get(h)
            if t:
                if t.get(j, 0) >= self.need: return 1
                if max(t.values()) >= self.strong: other = True
        return -1 if other else 0

def plain(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
def latin(w): return "".join(LETTERS.get(c, c) for c in plain(w))
def skeleton(s, source=False):
    """A word as its consonants by sound class, doubles as one; of a source name without its citation ending."""
    o = O(); s = latin(s)
    if source and len(s) > 3 and s.endswith(o["name_source_ending"]): s = s[:-len(o["name_source_ending"])]
    cl = {c: k for k, cs in o["sound_classes"].items() for c in cs}; k = [cl[c] for c in s if c in cl]
    return "".join(a for n, a in enumerate(k) if n == 0 or a != k[n - 1])
def lcs(a, b):
    row = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for n, y in enumerate(b, 1): prev, row[n] = row[n], prev + 1 if x == y else max(row[n], row[n - 1])
    return row[-1]
def like(a, b): return lcs(a, b) / max(len(a), len(b)) if a and b else 0.0
def best(sims, j):
    top = max(sims); return 1 if sims[j] >= O()["like"] and sims[j] == top else -1 if top >= O()["like"] else 0

class Names:
    """The spelling of names: a name in a translation mostly resembles the source's. of: {source word id: (dictionary word, class)};
    skel: {dictionary word: the skeleton of its letters}."""
    flat = True
    def __init__(self, of, skel): self.of, self.skel, self.memo = of, skel, {}
    def vote(self, v, gid, j):
        lx, cl = self.of.get(gid, (0, 0))
        if cl != O()["name_class"]: return None
        a = self.skel.get(lx)
        if not a or len(a) < O()["name_min_skeleton"]: return None
        if (v["n"], lx) not in self.memo: self.memo[v["n"], lx] = [like(a, skeleton(w)) for w in v["tgt"]]
        return best(self.memo[v["n"], lx], j)

def names_witness(bridges):
    import pyarrow.parquet as pq
    g = pq.read_table(SET["paths"]["source_tree"], columns=["1", "6", "8"]).to_pydict(); skel = {}
    for path in bridges:      # the letters of the source's names come from the published bridges
        b = pq.read_table(path, columns=["greek_strong", "greek_lemma"]).to_pydict()
        for s, l in zip(b["greek_strong"], b["greek_lemma"]):
            if s and l and s[1:].isdigit(): skel.setdefault(int(s[1:]), skeleton(l, source=True))
    return Names({i: (lx, cl) for i, lx, cl in zip(g["1"], g["6"], g["8"])}, skel)

class Tanakh:
    """The language's own books of the second source: a form steadily tied there to a dictionary word (in two verses or more) is a
    witness for a pair of that form. ties: {form: {dictionary word: verses}}; lex: {source word id: dictionary word number}."""
    flat = True
    def __init__(self, ties, lex):
        num = lambda x: int("".join(c for c in x.split(":")[-1] if c.isdigit()) or 0); o = O()
        self.ties = {w: {num(h): c for h, c in t.items() if c >= o["tanakh_min_ties"] and num(h)} for w, t in ties.items()}; self.ties = {w: t for w, t in self.ties.items() if t}; self.lex = lex
    def vote(self, v, gid, j):
        t = self.ties.get(v["tgt"][j])
        if not t: return None
        return 1 if self.lex.get(gid) in t else -1 if sum(t.values()) >= O()["tanakh_against"] else 0

class Family:
    """A related language's finished input tree: its word for the SAME source word (its best tie, by its own intake) is compared letter
    by letter with the words of this verse. word: {source word id: that word in Latin letters}."""
    flat = True
    def __init__(self, word): self.word, self.memo = word, {}
    def vote(self, v, gid, j):
        w = self.word.get(gid)
        if not w or len(w) < O()["sister_min_letters"]: return None
        if (v["n"], gid) not in self.memo: self.memo[v["n"], gid] = [like(w, x) if x[:1] == w[:1] else 0.0 for x in map(latin, v["tgt"])]
        return best(self.memo[v["n"], gid], j)

def family_witness(tree):
    tree = Path(tree); F = dict(l.rstrip("\n").split("\t")[:2] for l in open(tree / "forms.tsv", encoding="utf-8")); form = {}; got = {}
    with open(tree / "words.tsv", encoding="utf-8") as f:
        h = next(f).rstrip("\n").split("\t"); a, b, c = h.index("1"), h.index("98"), h.index("67")
        for l in f:
            r = l.rstrip("\n").split("\t")
            if r[a] == r[b]: form[r[a]] = F.get(r[c], "")
    with open(tree / "sureness.tsv", encoding="utf-8") as f:
        h = next(f).rstrip("\n").split("\t"); w, s, ch = h.index("word"), h.index("source"), h.index("chance")
        for l in f:
            r = l.rstrip("\n").split("\t"); x = int(r[ch])
            if x >= O()["sister_chance"] and x > got.get(int(r[s]), (0, ""))[0]: got[int(r[s])] = (x, latin(form.get(r[w], "")))
    return Family({g: x for g, (_, x) in got.items()})

# ---- the plain files

def letters(w):
    """How many letters a word has: a sign written above or below belongs to its letter."""
    n = 0
    for ch in w:
        if not (n and unicodedata.combining(ch)): n += 1
    return n

def export(V, J, W, names, stem, ids, out, more=None):
    out = Path(out); rnd = random.Random(O()["lot_seed"]); lot = [C.Counter() for _ in W]; n = C.Counter()      # the witnesses' answers on pairs dealt by lot: what an answer is worth when nothing is known
    with open(out / "source.tsv", "w", encoding="utf-8") as fs, open(out / "words.tsv", "w", encoding="utf-8") as fw, open(out / "pairs.tsv", "w", encoding="utf-8") as fp:
        fs.write("n\ti\tsource\tclass\tword6\n"); fw.write("n\tverse\tpart\tj\tword\tletters\tjoined\n"); fp.write("n\tj\ti\tsource\tclass\tword6\tpasses\tshort\t" + "\t".join(names) + "\n")
        for v in V:
            g = ids(v) if callable(ids) else gids(v, ids)
            for i, w in enumerate(v["src"]): fs.write(f"{v['n']}\t{i}\t{g[i][0]}\t{g[i][1]}\t{w}\n")
            for j, w in enumerate(v["tgt"]): fw.write(f"{v['n']}\t{v['id']}\t{v['part']}\t{j}\t{w}\t{letters(w)}\t{J.get((v['n'], j), 0)}\n"); n["words"] += 1
            for (i, j), p in v["pairs"].items():
                votes = [x.vote(v, g[i][0], j) for x in W]; n["pairs"] += 1
                j2 = rnd.randrange(len(v["tgt"]))
                if j2 != j and (i, j2) not in v["pairs"]:
                    for a, x in enumerate(W):
                        y = x.vote(v, g[i][0], j2)
                        if y is not None: lot[a][y] += 1
                fp.write(f"{v['n']}\t{j}\t{i}\t{g[i][0]}\t{g[i][1]}\t{v['src'][i]}\t{''.join(map(str, p))}\t{'' if stem is None else stem.get((v['n'], i, j), 0)}\t" + "\t".join("" if y is None else str(y) for y in votes) + "\n")
    rep = {"witnesses": names, "flat": [k for k, x in zip(names, W) if getattr(x, "flat", False)], "by lot": {k: {str(y): c[y] for y in (1, -1, 0)} for k, c in zip(names, lot)},
           "aligner runs": len(next(iter(V[0]["pairs"].values()))) // 2 if V and V[0]["pairs"] else O()["runs"], "counts": dict(n), **(more or {})}
    json.dump(rep, open(out / "witnesses.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return rep

def freeness(V):
    """How freely an edition is translated, seen before any tie: how unevenly its verses' lengths follow the source's (the median distance of the
    log of letters per source word from its own median; verses of 8 source words and more). About .13 is close to the source, .20 and above is free."""
    import math, statistics as st
    X = [math.log(sum(map(len, v["tgt"])) / len(v["src"])) for v in V if len(v["src"]) >= 8 and v["tgt"]]
    if not X: return None
    m = st.median(X); return round(st.median(abs(x - m) for x in X), 3)

def write_pieces(V, out):
    """pieces.tsv: for every word the piece of its verse it stands in, counted from 0; a new piece begins after a mark (settings frame / marks)."""
    with open(Path(out) / "pieces.tsv", "w", encoding="utf-8") as f:
        f.write("n\tj\tpiece\n")
        for v in V:
            for j, k in enumerate(v.get("cut", ())): f.write(f"{v['n']}\t{j}\t{k}\n")

def main(edition, out, sister=None, twin=False):
    """twin: without the verses of the held-back tenth (heldback.py), taken out before the aligner runs."""
    out = Path(out); o = O()
    if out.exists(): raise SystemExit(f"exists: {out}")
    refuse(edition); P = local(); V, J = load(edition); ids = greek_ids(); joined = join_merged(V, ids)
    if twin: V, J = heldback.without(V, J, lambda v: [v["id"], *(m for m, _ in v.get("more", ()))])
    out.mkdir(parents=True); A = out / "aligner"; src = [" ".join(v["src"]) for v in V]; tgt = [" ".join(v["tgt"]) for v in V]
    jobs = [(A / "text", src, tgt, o["runs"])]; thirds = []
    for w in P["through"]:
        words, places = third(w["parts"]); moved = join_third(V, words); at = [v["n"] for v in V if words.get(v["id"])]; thirds.append((w, places, at, moved))
        jobs.append((A / w["name"], [" ".join(words[V[n]["id"]]) for n in at], [tgt[n] for n in at], o["witness_runs"]))
    for L in o["short_lengths"]: jobs.append((A / f"short-{L}", src, [" ".join(t[:L] for t in v["tgt"]) for v in V], o["short_runs"]))
    tk, said = tanakh_verses(edition, {v["id"] for v in V}, twin)
    if tk: jobs.append((A / "tanakh", [" ".join(s) for s, _ in tk], [" ".join(t) for _, t in tk], o["tanakh_runs"]))
    align(jobs)
    passes(V, A / "text", o["runs"]); stem = short(V, [A / f"short-{L}" for L in o["short_lengths"]], o["short_runs"], o["runs"])
    W, names = [], []
    for w, places, at, moved in thirds:
        (A / w["name"] / "lines.json").write_text(json.dumps(at)); tie = {}
        for n, c in zip(at, both_ways(A / w["name"], o["witness_runs"], len(at))):
            t = tie[n] = C.defaultdict(C.Counter)
            for (h, j), k in c.items(): t[h][j] = k
        W.append(Through(tie, move_bridge(bridge_of(w["bridge"], places), moved), o["witness_runs"])); names.append(w["name"])
    W.append(names_witness([w["bridge"] for w in P["through"]])); names.append("spelling-of-names")
    if sister: W.append(family_witness(sister)); names.append("related-language")
    if tk:
        ties = C.defaultdict(C.Counter)
        for (s, t), c in zip(tk, both_ways(A / "tanakh", o["tanakh_runs"], len(tk))):
            for (i, j), k in c.items():
                if k == o["tanakh_runs"] and i < len(s) and j < len(t): ties[t[j]][s[i]] += 1
        json.dump({w: dict(c) for w, c in ties.items()}, open(A / "tanakh" / "ties.json", "w", encoding="utf-8"), ensure_ascii=False)
        W.append(Tanakh(ties, {g: lx for (_, lx), have in ids.items() for g, _ in have})); names.append("tanakh-books")
    write_pieces(V, out)
    return export(V, J, W, names, stem, ids, out, more={"edition": edition, "freeness": freeness(V), "verses": {"read": sum(v["part"] == "read" for v in V), "held": sum(v["part"] == "held" for v in V)}, "merged verses joined": joined, "the second source's books": said})
