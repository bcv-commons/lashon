"""The same word in another form, as a WITNESS of the intake:  python -m lashon.kitengine beginwitness INTAKE_IN OUT_INTAKE_IN

A language with many forms says one dictionary word of the source with words that share only their beginning, and a form that comes once is
never tied steadily. For every dictionary word of the source (of a content class) the beginnings that keep company with it are learned from
the text alone, without any tie: a beginning (settings `beginnings`: 3 to 9 letters) that stands in the verses of the dictionary word far
more often than elsewhere, the best one first, then the best for the verses it left, up to `rounds`. Only the read part is learned from.
The witness confirms a pair whose word has such a beginning, speaks against it when another word of the verse has one, and is silent
otherwise; a pair the aligner never proposed is added as a proposal when its word is the only one of the verse with the beginning. The
intake measures in the text how far the witness is to be believed. Out: a copy of the input folder with one more witness column.
(Written after a reading of grammars, internal notes 2026-12-27: Quechuan, Yupik, Tamil.)"""
import json, math, random, shutil, collections as C
from pathlib import Path
from .engine import SET

def llr(a, n1, n2, N):
    """How far two things stand together beyond chance: a verses with both, n1 and n2 with each, of N."""
    b, c = n1 - a, n2 - a; d = N - a - b - c; f = lambda x: x * math.log(x) if x > 0 else 0
    r = 2 * (f(a) + f(b) + f(c) + f(d) - f(a + b) - f(c + d) - f(a + c) - f(b + d) + f(N)); return r if a * N > n1 * n2 else -r

def learn(words, source, read):
    """{dictionary word: [beginning]}. words: {verse: [word]}; source: {verse: [(dictionary word, class)]}; read: the verses to learn from."""
    B = SET["beginnings"]; lo, hi = B["min_letters"], B["max_letters"]; P = C.defaultdict(set); N = len(read); content = set(B["classes"])
    for v in read:
        for x in words.get(v, ()):
            for n in range(lo, min(len(x), hi) + 1): P[x[:n]].add(v)
    P = {p: s for p, s in P.items() if len(s) >= B["min_verses"]}; inv = C.defaultdict(list)
    for p, s in P.items():
        for v in s: inv[v].append(p)
    lem = C.defaultdict(set)
    for v in read:
        for m, c in source.get(v, ()):
            if c in content: lem[m].add(v)
    got = {}
    for m, V in lem.items():
        if len(V) < B["min_word_verses"]: continue
        left = set(V); mine = []
        for _ in range(B["rounds"]):
            cnt = C.Counter(p for v in left for p in inv[v]); best = None
            for p, a in cnt.items():
                if a < B["min_verses"] or (a / len(left)) / (len(P[p]) / N) < B["lift"]: continue
                s = llr(a, len(left), len(P[p]), N) + .01 * len(p)
                if best is None or s > best[0]: best = (s, p)
            if not best or best[0] < B["min_score"]: break
            mine.append(best[1]); left = {v for v in left if best[1] not in P or v not in P[best[1]]}
        if mine: got[m] = mine
    return got

def main(folder, out):
    B = SET["beginnings"]; name = B["name"]; folder, out = Path(folder), Path(out); out.mkdir(parents=True)
    meta = json.load(open(folder / "witnesses.json")); assert name not in meta["witnesses"], name
    words, part, source, cls = C.defaultdict(list), {}, C.defaultdict(list), {}
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: z = l.rstrip("\n").split("\t"); words[z[0]].append(z[4]); part[z[0]] = z[2]
    with open(folder / "source.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: z = l.rstrip("\n").split("\t"); source[z[0]].append((z[4], z[3])); cls[z[0], z[1]] = (z[2], z[3], z[4])
    begin = learn(words, source, [v for v in words if part[v] == "read"])
    has = {}                                 # (verse, dictionary word) -> the places of the words with one of its beginnings
    def places(v, m):
        if (v, m) not in has: has[v, m] = {j for j, x in enumerate(words[v]) if any(x.startswith(p) for p in begin[m])}
        return has[v, m]
    def vote(v, m, j):
        if m not in begin: return ""
        h = places(v, m); return "1" if j in h else "-1" if h else "0"
    rnd = random.Random(B["lot_seed"]); lot = C.Counter(); n = C.Counter(); seen = set(); width = 8 + len(meta["witnesses"])
    with open(folder / "pairs.tsv", encoding="utf-8") as f, open(out / "pairs.tsv", "w", encoding="utf-8") as o:
        o.write(next(f).rstrip("\n") + "\t" + name + "\n")
        for l in f:
            z = l.rstrip("\n").split("\t"); v, j, i, m = z[0], int(z[1]), z[2], z[5]; seen.add((v, i, j)); x = vote(v, m, j); n[x] += 1
            j2 = rnd.randrange(len(words[v])); y = vote(v, m, j2) if j2 != j else ""
            if y: lot[y] += 1
            o.write("\t".join(z + [""] * (width - len(z)) + [x]) + "\n")
        for (v, i), (g, c, m) in sorted(cls.items(), key=lambda t: (int(t[0][0]), int(t[0][1]))):      # a pair nobody proposed: the only word of the verse with the beginning
            if m not in begin or c not in B["classes"] or g == "0": continue
            h = places(v, m)
            if len(h) == 1 and sum(1 for m2, _ in source[v] if m2 == m) == 1:
                j = next(iter(h))
                if (v, i, j) not in seen: o.write("\t".join([v, str(j), i, g, c, m, "0" * (2 * meta.get("aligner runs", 9)), ""] + [""] * len(meta["witnesses"]) + ["1"]) + "\n"); n["added"] += 1
    for x in folder.iterdir():
        if x.name not in ("pairs.tsv", "witnesses.json") and x.is_file(): shutil.copy(x, out / x.name)
    meta["witnesses"].append(name); meta.setdefault("by lot", {})[name] = {k: lot[k] for k in ("1", "-1", "0")}
    json.dump(meta, open(out / "witnesses.json", "w"), indent=1, ensure_ascii=False)
    return {"dictionary words with a beginning": len(begin), "pairs confirmed": n["1"], "against": n["-1"], "silent": n["0"], "no answer": n[""], "pairs added": n["added"]}
