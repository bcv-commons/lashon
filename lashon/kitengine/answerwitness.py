"""What the answers say of each pair, as WITNESSES of the intake:  python -m lashon.kitengine answerwitness INTAKE_IN ANSWERS RUN OUT_INTAKE_IN

Two more witness columns beside the intake's input (settings "answers" / "witnesses"):
  class-fits            the word's broad class (words.tsv of the answer command: by its pieces, its stem or the free word beside it) against
                        the class of the pair's source word: for, against, or silent (no class found, or a source word of neither kind)
  left-over-in-clause   a clause of the language with its source clause(s) (groups.tsv, group_ties.tsv): when only a few words of the span
                        and a few content words under the source clause(s) have no sure tie, a proposed pair between two of them is
                        confirmed; a pair from such a word to a source word OUTSIDE its clause's left-overs is spoken against
Both are made from the run's own sure ties, so they are entered as dependent witnesses: the intake measures in the text how far each is to
be believed and lets it move the chance less. RUN is the run folder with language.duckdb (the sure ties, the source's groups).
With --sure=SURENESS.tsv the sure ties are taken from a later intake instead: a second pass, in which every word the first pass raised
shrinks what is left over in its clause."""
import json, shutil, collections as C
from pathlib import Path
from .engine import SET, DATA

def main(folder, answers, run, out, sure=None):
    A = SET["answers"]["witnesses"]; folder, answers, run, out = Path(folder), Path(answers), Path(run), Path(out); out.mkdir(parents=True)
    import duckdb
    con = duckdb.connect(str(run / "language.duckdb"), read_only=True); meta = json.load(open(folder / "witnesses.json"))
    NC, NL = A["class"], A["clause"]; assert NC not in meta["witnesses"] and NL not in meta["witnesses"]
    books = {l.split("\t")[1].strip(): int(l.split("\t")[0]) for l in list(open(DATA / "books.tsv"))[1:]}; uid = {}; verse_of = {}
    with open(folder / "words.tsv", encoding="utf-8") as f:
        next(f)
        for l in f:
            z = l.split("\t"); b, cv = z[1].split(" "); ch, vs = cv.split(":")
            uid[z[0], z[3]] = (((books[b] * 1000 + int(ch)) * 1000 + int(vs)) * 1000 + int(z[3]) + 1) * 100
    cls = {}
    with open(answers / "words.tsv", encoding="utf-8") as f:
        h = next(f).rstrip("\n").split("\t"); i546 = h.index("546")
        for l in f: x = l.rstrip("\n").split("\t"); cls[int(x[0])] = int(x[i546])
    NOM, VERB = set(A["names"]), set(A["verbs"]); CONTENT = set(A["content"])
    # the left-overs of every clause of the language
    par = dict(con.execute("select f1, f3 from s_group where ed = ?", (SET["answers"]["source_edition"],)).fetchall()); under = C.defaultdict(list); f8 = {}
    for w, p, k in con.execute("select f1, f3, f8 from s_word where ed = ?", (SET["answers"]["source_edition"],)).fetchall():
        f8[w] = k
        while p: under[p].append(w); p = par.get(p)
    sure_w, sure_s = C.defaultdict(set), set()
    if sure:                                 # a later pass: the sure ties of an intake made after the database (its sureness.tsv)
        with open(sure, encoding="utf-8") as f:
            next(f)
            for l in f:
                x = l.rstrip("\n").split("\t")
                if int(x[-1]) >= 2: sure_w[int(x[1])].add(int(x[2])); sure_s.add(int(x[2]))
    else:
        for w, s_ in con.execute("select distinct word_id, source_id from tie where sure >= 2").fetchall(): sure_w[w].add(s_); sure_s.add(s_)
    byv = C.defaultdict(list); at = {}
    for w, b, ch, v in con.execute("select word_id, book, chapter, verse from word order by book, chapter, verse, n").fetchall(): at[w] = ((b, ch, v), len(byv[b, ch, v])); byv[b, ch, v].append(w)
    gt = C.defaultdict(list)
    with open(answers / "group_ties.tsv", encoding="utf-8") as f:
        next(f)
        for l in f: g, s_ = l.split("\t"); gt[int(g)].append(int(s_))
    # A surely tied word is asked too, as if its own tie were not there (the word and its source words put back among the left-overs): so the
    # witness also votes on the pairs the intake holds for right, and the intake can measure how it answers a right pair.
    left = {}                                # word -> the content source words left over in its clause (the smallest such clause)
    with open(answers / "groups.tsv", encoding="utf-8") as f:
        h = next(f).rstrip("\n").split("\t"); i8, ia, ib = h.index("8"), *((h.index("23"), h.index("24")) if "23" in h else (h.index("542"), h.index("543")))      # 542 543: a folder written before 2026-12-31
        for l in f:
            x = l.rstrip("\n").split("\t")
            if x[i8] != "200": continue
            a, b = int(x[ia]), int(x[ib]); ws = byv[at[a][0]][at[a][1]:at[b][1] + 1]
            U = [w for w in ws if w not in sure_w]; V = {s_ for g in gt[int(x[0])] for s_ in under[g] if s_ not in sure_s and f8.get(s_) in CONTENT}
            if 0 < len(U) <= A["max_left"] and 0 < len(V) <= A["max_left"]:
                for w in U:
                    if w not in left or len(V) < len(left[w]): left[w] = V
            if len(U) < A["max_left"]:
                all_ = {s_ for g in gt[int(x[0])] for s_ in under[g]}
                for w in ws:
                    if w in sure_w:
                        V2 = V | {s_ for s_ in sure_w[w] if s_ in all_ and f8.get(s_) in CONTENT}
                        if 0 < len(V2) <= A["max_left"] and (w not in left or len(V2) < len(left[w])): left[w] = V2
    n = C.Counter()
    with open(folder / "pairs.tsv", encoding="utf-8") as f, open(out / "pairs.tsv", "w", encoding="utf-8") as o:
        o.write(next(f).rstrip("\n") + "\t" + NC + "\t" + NL + "\n")
        for l in f:
            z = l.rstrip("\n").split("\t"); u = uid[z[0], z[1]]; g = int(z[3]); sc = int(z[4]); c = cls.get(u, 0)
            vc = "" if not c or not (sc in NOM or sc in VERB) else "1" if (c == 1) == (sc in NOM) else "-1"
            vl = "" if u not in left else "1" if g in left[u] else "-1"
            n[NC, vc] += 1; n[NL, vl] += 1
            o.write(l.rstrip("\n") + "\t" * (8 + len(meta["witnesses"]) - len(z)) + "\t" + vc + "\t" + vl + "\n")
    for x in folder.iterdir():
        if x.name not in ("pairs.tsv", "witnesses.json") and x.is_file(): shutil.copy(x, out / x.name)
    meta["witnesses"] += [NC, NL]; meta.setdefault("dependent", []).extend([NC, NL]); meta["answers"] = str(answers.name)
    json.dump(meta, open(out / "witnesses.json", "w"), indent=1, ensure_ascii=False)
    return {NC: {"for": n[NC, "1"], "against": n[NC, "-1"], "silent": n[NC, ""]}, NL: {"for": n[NL, "1"], "against": n[NL, "-1"], "silent": n[NL, ""]}, "words with left-overs in their clause": len(left)}
