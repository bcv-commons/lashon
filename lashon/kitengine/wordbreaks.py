"""Where the words begin and end in a writing that does not say so with blanks.

    python -m lashon.kitengine words EDITION OUT [--kit=FOLDER] [--rules=FILE] [--tool=FILE] [--checked=FILE] [--unchecked]

OUT gets
  words.json    the language's part, for its kit: how its words are found (`way`), whether that was checked, and whether it is in use
  words.tsv     the pairs of neighbouring units that make one word, with how sure (only for the way "joined"); for every edition of the language
  units.tsv     the edition's word table, for any client: verse, first, last. Places are those of the alignment format's tokenizer, from 0, both ends
                included; only words of two tokens or more, every other token is a word by itself. Places only, no text. units.json: counts and SHA-256
  sure.tsv      verse, first, sure (0 to 1) of the same words, for a client that shows only sure ones
  text/         a local copy of the edition with its words written as such, for `language EDITION OUT --words=FOLDER` (only for the way "joined")

The ways (settings `words`):
  as-written    the breaks of the text are words, or the tokenizer leaves its words whole: nothing to do, no table
  publisher     the text has break marks at words, but the tokenizer cuts finer: the words are the publisher's, nothing is computed
  joined        break marks at syllables only: neighbours that make one word are joined by eight signs, from the text and from the aligner's runs
  unbroken      no marks: smallest units stand side by side; joined by the same signs
  tool          a language with a good word divider of its own (Japanese): --tool=FILE names it, {"name", "version", "licence", "command"}. The command gets
                one text per line and gives back the same lines with U+200B between words; it may change no letter. The kit keeps which tool it was, no pairs.
                units.tsv can only join tokens; a word that begins inside a token stands as such in text/ alone
Weights and cut in the settings were learned on ONE language (Burmese) and carry over badly: a language may have its own (--rules=FILE: {"weights", "cut",
"learned on"}), which then stand in its words.json. A computed joining is in use only when a judged sample of
this language shows better links (--checked: {"judge", "verses", "gain", "low", "high"}, the 95 % range above 0), or when it is asked for as unchecked."""
import collections as C, hashlib, io, json, math, re, subprocess, unicodedata
from pathlib import Path
from .engine import SET

def W(): return SET["words"]

# ---- the text as small units

def units(text):
    """The smallest units of a verse as [(letters, break before it, start, end)]: 0 nothing between, 1 a break mark, 2 a blank or any other sign."""
    from lashon.vendor.bibles import bcv_tokenize as K
    marks = {chr(int(x, 16)) for x in W()["break_marks"]}; within = {chr(int(x, 16)) for x in W()["no_break"]}; karen = K._is_karen(text); out = []; prev = None; i = 0; n = len(text)
    letter = lambda ch: unicodedata.category(ch)[0] in "LM"
    while i < n:
        if not letter(text[i]): i += 1; continue
        z = i
        while z < n and letter(text[z]): z += 1
        gap = set(text[prev:i]) - within if prev is not None else {" "}; k = i
        for x, s in enumerate(K._split_unspaced(text[i:z], karen)):
            out.append((s, 0 if x or not gap else 1 if gap <= marks else 2, k, k + len(s))); k += len(s)
        prev = i = z
    return out

def way_of(verses):
    """The way of a text from its breaks; verses: lists of units."""
    c = C.Counter(u[1] for v in verses for u in v); n = sum(c.values()) or 1; s = W(); near = c[0] + c[1]
    if c[1] / n >= s["least_marked"]:
        if c[0] / near >= s["finer_than_marks"]: return "publisher"
        return "joined" if one_syllable(verses) else "as-written"
    return "unbroken" if c[0] / n >= s["least_unbroken"] else "as-written"

def one_syllable(verses):
    """Do the marks stand at syllables? Yes for the writings whose mark is a syllable's, or whose syllables the tokenizer knows."""
    c = C.Counter(any(int(a, 16) <= ord(ch) <= int(b, 16) for a, b in W()["syllable_writings"]) for v in verses[:2000] for u in v for ch in u[0][:1])
    return c[True] > c[False]

# ---- the signs of a joint

def one_source(run, n, k):
    """Per verse {unit: its one source word}, from the direction of a run in which every unit has at most one."""
    for side in ("forward", "reverse"):
        L = [[tuple(map(int, p.split("-"))) for p in l.split()] for l in (Path(run) / f"{k}.{side}").read_text().split("\n")[:n]]
        if all(len(l) == len({j for _, j in l}) for l in L): return [{j: i for i, j in l} for l in L]
    raise SystemExit("no direction of the aligner gives every unit one source word")

def stretches(b):
    a = 0
    for i in range(1, len(b) + 1):
        if i == len(b) or b[i] == 2: yield a, i; a = i

def dictionary(T, same, base, seen, bare):
    """The joints of the shortest dictionary of the text, helped by the source: the best path through every stretch, counted again some rounds."""
    d = W()["dictionary"]; most = d["longest"]; uni = C.Counter(s for t, _ in T for s in t); n = sum(uni.values()); e = {}
    for p, c in seen.items(): r = (same[p] + 4 * base) / (c + 4); e[p] = math.log(r / (1 - r))
    many = C.Counter(tuple(t[i:i + m]) for t, b in T for a, z in stretches(b) for i in range(a, z) for m in range(2, most + 1) if i + m <= z)
    cnt = C.Counter({(k,): c for k, c in uni.items()}); cnt.update({k: c for k, c in many.items() if c >= d["least"]}); lu = {k: math.log(c / n) for k, c in uni.items()}; J = []
    for _ in range(d["rounds"]):
        memo = {}; tot = sum(cnt.values())
        def worth(w):
            y = memo.get(w)
            if y is None:
                y = math.log((cnt.get(w, 0) + math.exp(math.log(d["free"]) + math.log(.5) * len(w) + sum(lu[s] for s in w))) / (tot + d["free"]))
                for i in range(1, len(w)): y += d["source"] * e.get((w[i - 1], w[i]), -3.0) + (d["bare"] if bare(w[i - 1]) else 0)
                memo[w] = y
            return y
        new = C.Counter(); J = []
        for t, b in T:
            j = [0] * len(t)
            for a, z in stretches(b):
                best = [0.0] + [-1e18] * (z - a); back = [0] * (z - a + 1)
                for k in range(1, z - a + 1):
                    for m in range(1, min(most, k) + 1):
                        q = best[k - m] + worth(tuple(t[a + k - m:a + k]))
                        if q > best[k]: best[k] = q; back[k] = m
                k = z - a
                while k: m = back[k]; new[tuple(t[a + k - m:a + k])] += 1; j[a + k - m + 1:a + k] = [1] * (m - 1); k -= m
            J.append(j)
        if new == cnt: break
        cnt = new
    return J

def rank(values, weights):
    """{value: the share of all joints below it, half of its own}: a sign as a place inside its own language."""
    c = C.Counter()
    for v, w in zip(values, weights): c[v] += w
    n = sum(c.values()); at = 0; out = {}
    for v in sorted(c): out[v] = (at + c[v] / 2) / n; at += c[v]
    return out

def learn_pairs(T, S, runs, rules=None):
    """T: per verse (units, breaks); S: its source words; runs: per run and verse {unit: source place}. -> {(a, b): [seen, share of its places joined, sure]}"""
    bare = lambda s: len(s) == 1; R = len(runs); seen, same = C.Counter(), C.Counter(); uni = C.Counter(s for t, _ in T for s in t); n = sum(uni.values())
    for t, b in T:
        for i in range(1, len(t)):
            if b[i] != 2: seen[t[i - 1], t[i]] += 1
    if not seen: return {}
    for L in runs:
        for (t, b), l in zip(T, L):
            for i in range(1, len(t)):
                if b[i] != 2 and i in l and l.get(i - 1) == l[i]: same[t[i - 1], t[i]] += 1 / R
    base = max(sum(same.values()) / sum(seen.values()), 1e-6); right, left, one = C.defaultdict(C.Counter), C.defaultdict(C.Counter), C.defaultdict(C.Counter)
    for (t, b), o, l in zip(T, S, runs[0]):
        for i in range(len(t)):
            if i and b[i] != 2:
                left[t[i]][t[i - 1]] += 1; right[t[i - 1]][t[i]] += 1
                if i in l and l.get(i - 1) == l[i]: one[t[i - 1], t[i]][o[l[i]]] += 1
            else: left[t[i]]["#"] += 1
            if i == len(t) - 1 or b[i + 1] == 2: right[t[i]]["#"] += 1
    free = lambda c: -sum(x / sum(c.values()) * math.log(x / sum(c.values())) for x in c.values()); er, el = {a: free(c) for a, c in right.items()}, {a: free(c) for a, c in left.items()}
    P = list(seen); w = [seen[p] for p in P]
    raw = [[(same[p] + 3 * base) / (seen[p] + 3) for p in P], [math.log((seen[p] + .5) * n / (uni[p[0]] * uni[p[1]])) for p in P], [er[p[0]] for p in P], [el[p[1]] for p in P], w, None, None,
           [max(one[p].values(), default=0) / (seen[p] + 2) for p in P]]
    X = {}
    for k in (0, 1, 2, 3, 4, 7): r = rank([round(x, 9) for x in raw[k]], w); X[k] = [r[round(x, 9)] for x in raw[k]]
    J = dictionary(T, same, base, seen, bare); inside = C.Counter((t[i - 1], t[i]) for (t, b), j in zip(T, J) for i in range(1, len(t)) if j[i])
    v, cut = (rules or W())["weights"], (rules or W())["cut"]; out = {}
    for q, p in enumerate(P):
        x = [X[0][q], X[1][q], X[2][q], X[3][q], X[4][q], float(bare(p[0])), 0.0, X[7][q]]; z = sum(a * b for a, b in zip(v, x)) + v[8] * x[0] * x[1] + v[9] * x[2] * x[3] + v[10]
        no, yes = 1 / (1 + math.exp(-z)), 1 / (1 + math.exp(-z - v[6])); k = inside[p] / seen[p]
        out[p] = [seen[p], (k if yes > cut else 0) + (1 - k if no > cut else 0), k * yes + (1 - k) * no]
    return out

def join(verse, pairs):
    """verse: units with their breaks -> per unit how sure it is joined to the one before (0 = a word begins)."""
    return [0.0 if not i or u[1] == 2 else pairs.get((verse[i - 1][0], u[0]), 0.0) for i, u in enumerate(verse)]

# ---- the table, and the text with its words

def table(text, U, J):
    """[(first, last, sure)] in the tokenizer's places; J as from `join`. The letters of the units and of the tokens must agree."""
    from lashon.base.usj_source import tokenize
    ends = {0: 0}; at = 0; out = []
    for k, t in enumerate(tokenize(text)): at += len(t); ends[at] = k + 1
    done = 0; i = 0
    while i < len(U):
        z = i + 1
        while z < len(U) and J[z]: z += 1
        to = done + sum(len(t) for t in tokenize(text[U[i][2]:U[z - 1][3]]))
        if to in ends and done in ends:
            if ends[to] - ends[done] > 1: out.append((ends[done], ends[to] - 1, round(min(J[i + 1:z], default=1.0), 3)))
        else: return None
        done = to; i = z
    return out if done == at else None

def ask_tool(tool, texts):
    """{text: the places where a word begins, or None if a letter was changed}, from the outside divider."""
    texts = sorted(set(texts)); flat = [re.sub("[\n\r\u200b]", " ", t) for t in texts]
    r = subprocess.run(tool["command"], input="\n".join(flat) + "\n", capture_output=True, text=True, encoding="utf-8")
    back = r.stdout.split("\n")[:-1]
    if r.returncode or len(back) != len(flat): raise SystemExit(f"{tool['name']}: {len(back)} lines back for {len(flat)}; {r.stderr.strip()[-300:]}")
    out = {}
    for t, f, b in zip(texts, flat, back):
        at = 0; begins = {0}
        for w in b.split("\u200b"): at += len(w); begins.add(at)
        out[t] = begins if b.replace("\u200b", "") == f else None
    return out

def join_by(verse, begins):
    """As `join`, from the places where the divider lets a word begin; a unit is never divided."""
    return [0.0 if not i or u[1] == 2 or begins is None or u[2] in begins else 1.0 for i, u in enumerate(verse)]

def rewrite_by(s, begins):
    """A string with a break mark wherever the divider lets a word begin between two letters: also inside what the tokenizer leaves whole."""
    letter = lambda ch: unicodedata.category(ch)[0] in "LM"
    return "".join(("\u200b" if i and i in (begins or ()) and letter(ch) and letter(s[i - 1]) else "") + ch for i, ch in enumerate(s))

def tool_of(file):
    t = json.loads(Path(file).read_text(encoding="utf-8"))
    if not all(t.get(k) for k in ("name", "version", "licence", "command")) or not isinstance(t["command"], list): raise SystemExit(f"{file}: needs name, version, licence and command (a list)")
    return t

def strings(x):
    """The strings of a USJ file that `rewrite_usj` touches."""
    if isinstance(x, list): return [z for y in x for z in ([y] if isinstance(y, str) else strings(y))]
    if isinstance(x, dict): return strings(x.get("content", []))
    return []

def rewrite(s, pairs):
    """A string with its words written as such: nothing between the units of a word, one break mark (U+200B, or the mark that stands there) between words."""
    if callable(pairs): return pairs(s)
    U = units(s); J = join(U, pairs); out = []; at = 0
    for i, (u, b, a, z) in enumerate(U):
        if i and b != 2: out.append("" if J[i] else s[at:a] or "\u200b")
        else: out.append(s[at:a])
        out.append(s[a:z]); at = z
    return "".join(out) + s[at:]

def rewrite_usj(x, pairs):
    if isinstance(x, list): return [rewrite(y, pairs) if isinstance(y, str) else rewrite_usj(y, pairs) for y in x]
    if isinstance(x, dict): return {k: rewrite_usj(v, pairs) if k == "content" else v for k, v in x.items()}
    return x

# ---- the kit's part

def in_use(way, checked, unchecked):
    if way in ("publisher",): return True
    return way in ("joined", "unbroken", "tool") and (unchecked or bool(checked and checked.get("low", 0) > 0))

def write_pairs(path, got, cut):
    P = sorted(((a, b, c, s) for (a, b), (c, share, s) in got.items() if share > .5), key=lambda x: (-x[2], x[0], x[1]))
    Path(path).write_text("a\tb\tseen\tsure\n" + "".join(f"{a}\t{b}\t{c}\t{s:.3f}\n" for a, b, c, s in P), encoding="utf-8"); return len(P)

def read_pairs(path): return {(x[0], x[1]): float(x[3]) for x in (l.split("\t") for l in Path(path).read_text(encoding="utf-8").split("\n")[1:] if l)}

def rules_of(file):
    """A language's own weights and cut, learned from verses whose words were marked."""
    r = json.loads(Path(file).read_text(encoding="utf-8"))
    if len(r.get("weights", [])) != len(W()["weights"]) or not 0 < r.get("cut", 0) < 1 or not r.get("learned on"): raise SystemExit(f"{file}: needs {len(W()['weights'])} weights, a cut between 0 and 1, and what they were learned on")
    return {k: r[k] for k in ("weights", "cut", "learned on")}

def main(edition, out, kit=None, checked=None, unchecked=False, rules=None, tool=None):
    from lashon.base.usj_source import TOKENIZER_VERSION, read_verses
    from . import onboard as B
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    B.refuse(edition); V, _ = B.load(edition); files = sorted(Path(B.config(edition)["text"]).glob("*-*.json")); text = {}
    for f in files:
        b = f.stem.split("-", 1)[1]
        for (ch, v), s in read_verses(f, warn=io.StringIO()).items(): text[f"{b} {ch}:{v}"] = unicodedata.normalize("NFC", s)
    U = {k: units(s) for k, s in text.items()}; way = way_of(list(U.values())); out.mkdir(parents=True); about = {"format": "words/0.1", "language": edition[:3].lower(), "way": way, "checked": None, "learned from": edition}; pairs = {}
    tool = tool_of(tool) if tool else None; usj = {}
    if tool and way in ("joined", "unbroken"):
        way = about["way"] = "tool"; about["tool"] = {k: tool[k] for k in ("name", "version", "licence")}; about.pop("learned from")
        usj = {f: json.loads(f.read_text(encoding="utf-8")) for f in files}; said = ask_tool(tool, [*text.values(), *(z for x in usj.values() for z in strings(x))])
        about["texts whose letters the tool changed"] = sum(v is None for v in said.values()); pairs = lambda s, u=None: rewrite_by(s, said[s]) if u is None else join_by(u, said[s])
        if checked: about["checked"] = json.loads(Path(checked).read_text())
    if way in ("joined", "unbroken"):
        if kit:                                  # another edition of the language: the kit's pairs, nothing learned
            old = json.loads((Path(kit) / "words.json").read_text()); about.update({k: old[k] for k in ("checked", "learned from", "rules") if k in old}); unchecked = unchecked or old.get("unchecked in use", False)
            (out / "words.tsv").write_bytes((Path(kit) / "words.tsv").read_bytes())
        else:
            at = [v for v in V if U.get(v["id"]) and v["src"]]; T = [([u[0] for u in U[v["id"]]], [u[1] for u in U[v["id"]]]) for v in at]; r = W()["runs"]
            B.align([(out / "aligner", [" ".join(v["src"]) for v in at], [" ".join(t) for t, _ in T], r)])
            own = rules_of(rules) if rules else None
            if own: about["rules"] = own
            about["pairs"] = write_pairs(out / "words.tsv", learn_pairs(T, [v["src"] for v in at], [one_source(out / "aligner", len(at), k) for k in range(r)], own), (own or W())["cut"])
        pairs = read_pairs(out / "words.tsv")
        if checked: about["checked"] = json.loads(Path(checked).read_text())
    use = about["in use"] = in_use(way, about["checked"], unchecked)
    if use and not (about["checked"] or way == "publisher"): about["unchecked in use"] = True
    (out / "words.json").write_text(json.dumps(about, ensure_ascii=False, indent=1), encoding="utf-8"); n = C.Counter()
    if use:
        rows = []
        for k, s in text.items():
            J = pairs(s, U[k]) if callable(pairs) else join(U[k], pairs) if pairs else [float(i > 0 and u[1] == 0) for i, u in enumerate(U[k])]; t = table(s, U[k], J); n["verses"] += 1
            if t is None: n["verses left out"] += 1; continue
            rows += [(k, a, z, c) for a, z, c in t]
        body = "verse\tfirst\tlast\n" + "".join(f"{k}\t{a}\t{z}\n" for k, a, z, _ in rows); (out / "units.tsv").write_text(body, encoding="utf-8")
        (out / "sure.tsv").write_text("verse\tfirst\tsure\n" + "".join(f"{k}\t{a}\t{c:g}\n" for k, a, _, c in rows), encoding="utf-8")
        (out / "units.json").write_text(json.dumps({"format": "joined-units", "edition": edition, "tokenizer_version": TOKENIZER_VERSION, "file": "units.tsv", "sha256": hashlib.sha256(body.encode()).hexdigest(), "way": way,
                                                    "checked": about["checked"], "joined units": len(rows), **n}, ensure_ascii=False, indent=1), encoding="utf-8")
        if pairs:
            to = out / "text" / f"usj-{edition}"; to.mkdir(parents=True)
            for f in files: (to / f.name).write_text(json.dumps(rewrite_usj(json.loads(f.read_text(encoding="utf-8")), pairs), ensure_ascii=False), encoding="utf-8")
        n["joined units"] = len(rows)
    return {**about, **n}

def take(folder, edition):
    """`language ... --words=FOLDER`: the text the onboarding reads from now on; nothing changes where the kit's part is not in use or the text needs no copy."""
    if not (Path(folder) / "words.json").exists(): raise SystemExit(f"no words.json in {folder}")
    p = Path(folder) / "text" / f"usj-{edition}"
    if p.is_dir(): SET["paths"]["onboard"]["texts"] = str(Path(folder).resolve() / "text") + "/usj-{edition}"

def into_kit(folder, kit):
    """The language's part (words.json, words.tsv) into its kit's folder."""
    for f in ("words.json", "words.tsv"):
        if (Path(folder) / f).exists(): (Path(kit) / f).write_bytes((Path(folder) / f).read_bytes())
