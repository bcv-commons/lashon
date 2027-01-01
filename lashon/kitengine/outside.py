"""Facts about a language that do not come from its text, in ONE file of a kit: outside.tsv. A public list's answer, what a grammar book says of a piece
of a word, a model's yes or no to what the kit itself found. Nothing else of the kit rests on them: taking the file out takes them out (`--take-out`).

  row, kind, question, answer, form, slot, values, name, origin, for, of, text, page
  kind    answer  an answer to a question of a list or a questionnaire (question GB..., WALS..., as the list names it; answer as the list writes it)
          piece   a piece of a word and what it says: values as field=value pairs of the numbered trees; where these have no number for it, `name` keeps the reader's code
          check   a yes or a no to a line of says.tsv, named in `question` (says:says-12)
  origin  where it is from: grambank, wals, relative:<codes> (a guess from related languages), book:<name>, model
  for, of votes, where there were several
  text    what the kit's own text says to it: 2 the same value was found for this piece by the programs; 1 the piece stands in the text; 0 not seen; -1 the programs found
          another value of the same field for it; empty where nobody looked. A contradiction is kept, never written over
A twin (a kit for measuring) takes none of it.

  outside KIT [--sheet=FILE] [--book=NAME=FOLDER]... [--checks=FILE]     adds them; the kit gets its card anew by `kitcard`
  outside KIT --take-out [ORIGIN]                                         takes all of them out, or those of one origin ("relative" and "book" name all of their kind)"""
import collections as C, csv, json, os, re, unicodedata
from pathlib import Path
from . import engine

COLS = ["row", "kind", "question", "answer", "form", "slot", "values", "name", "origin", "for", "of", "text", "page"]
table = lambda p: csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
norm = lambda s: re.sub(r"[^\w']", "", unicodedata.normalize("NFC", s.lower()))
CODES = {"many=2": "12=2", "case=2": "14=2", "case=3": "14=3", "case=4": "14=4", "tense=present": "15=1", "tense=future": "15=3", "mood=command": "17=4"}

def values(code):
    """A reader's code -> (field=value pairs, what has no number here)."""
    got, rest = [], []
    for c in re.split(r"[ ,;]+", code.strip()):
        m = re.fullmatch(r"who=([123])\.([12])", c)
        if m: got.append(f"11={m[1]} 12={m[2]}")
        elif c == "neg": got.append(f"6={engine.SET['headpiece']['one_word'][0][0]}")
        elif c in CODES: got.append(CODES[c])
        elif c: rest.append(c)
    return " ".join(got), " ".join(rest)

def books(folder):
    """What a reader wrote of one book: (pieces {(letters, slot, code): page}, answers {question: [(answer, page)]}). Lines: PIECE letters slot of-what label code page; ANSWER question answer page."""
    P, A = {}, C.defaultdict(list)
    for f in sorted(Path(folder).glob("lot??.tsv")):
        for l in open(f, encoding="utf-8"):
            r = l.rstrip("\n").split("\t")
            if r[0] == "PIECE" and len(r) >= 6 and norm(r[1]): P.setdefault((norm(r[1]), r[2], r[5]), r[6] if len(r) > 6 else "")
            elif r[0] == "ANSWER" and len(r) >= 3: A[r[1]].append((r[2], r[3] if len(r) > 3 else ""))
    return P, A

def add(kit, sheet=None, read=(), checks=None):
    kit = Path(kit); meta = json.load(open(kit / "kit.json", encoding="utf-8"))
    if meta.get("format") != 3: raise SystemExit(f"{kit}: outside facts go into a kit of format 3")
    if (meta.get("card") or {}).get("twin"): raise SystemExit(f"{kit}: a twin is for measuring; it takes no outside facts")
    if (kit / "outside.tsv").exists(): raise SystemExit(f"{kit}: has outside facts already; take them out first")
    lines = open(kit / "forms.tsv", encoding="utf-8").read().rstrip("\n").split("\n"); F = {}; letters = {}; new = []
    for l in lines[1:]: z = l.split("\t"); F.setdefault(z[1], int(z[0])); letters[z[0]] = z[1]
    text = {norm(x) for x in F}; free = max(F.values(), default=0); own = C.defaultdict(set); S = {}
    for r in table(kit / "says.tsv"):
        S[r["row"]] = r
        if r["where"] == "0": own[norm(letters[r["form"]]), {"whole": "word"}.get(r["slot"], r["slot"])] |= {tuple(y.split("=")) for y in r["values"].split()}
    def form(x):
        nonlocal free
        if x not in F: free += 1; F[x] = free; new.append(f"{free}\t{x}")
        return F[x]
    rows = []; put = lambda **k: rows.append({"row": f"outside-{len(rows) + 1}", **k})
    if sheet:
        for r in table(sheet): put(kind="answer", question=r["question"], answer=r["answer"], origin=r["origin"], **{"for": r["for"], "of": r["of"]})
    for name, folder in read:
        P, A = books(folder)
        for (x, slot, code), page in P.items():
            v, rest = values(code); mine = own.get((x, slot), set()); its = {tuple(y.split("=")) for y in v.split()}
            seen = 2 if its & mine else -1 if {f for f, _ in its} & {f for f, _ in mine} else int(x in text if slot == "word" else any(w != x and (w.startswith(x) if slot == "prefix" else w.endswith(x) if slot == "suffix" else x in w[1:-1]) for w in text))
            put(kind="piece", form=form(x), slot="whole" if slot == "word" else slot, values=v, name=rest, origin=f"book:{name}", text=seen, page=page)
        for q, a in A.items():
            (best, n), = C.Counter(x for x, _ in a).most_common(1); put(kind="answer", question=q, answer=best, origin=f"book:{name}", page=next(p for x, p in a if x == best), **{"for": n, "of": len(a)})
    if checks:
        for r in table(checks):
            hit = [n for n, s in S.items() if s["where"] == "0" and (letters[s["form"]], s["slot"], s["values"]) == (r["letters"], r["slot"], r["values"])]
            for n in hit: put(kind="check", question=f"says:{n}", answer=r["answer"], form=int(S[n]["form"]), slot=r["slot"], values=r["values"], origin=r["origin"])
    write(kit, rows, meta)
    if new: (kit / "forms.tsv.new").write_text("\n".join(lines + new) + "\n", encoding="utf-8"); os.replace(kit / "forms.tsv.new", kit / "forms.tsv")
    return meta["outside"]

def write(kit, rows, meta):
    if rows: (kit / "outside.tsv.new").write_text("\n".join(["\t".join(COLS)] + ["\t".join(str(r.get(c, "")) for c in COLS) for r in rows]) + "\n", encoding="utf-8"); os.replace(kit / "outside.tsv.new", kit / "outside.tsv")
    elif (kit / "outside.tsv").exists(): (kit / "outside.tsv").unlink()
    meta["outside"] = dict(sorted(C.Counter(f"{r['origin'].split(':')[0]} {r['kind']}" for r in rows).items())); meta.pop("card", None)      # another content is another kit: the card is written anew
    (kit / "kit.json.new").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(kit / "kit.json.new", kit / "kit.json")

def take_out(kit, origin=None):
    kit = Path(kit); meta = json.load(open(kit / "kit.json", encoding="utf-8")); rows = list(table(kit / "outside.tsv")) if (kit / "outside.tsv").exists() else []
    write(kit, [r for r in rows if origin and r["origin"] != origin and not r["origin"].startswith(origin + ":")], meta); return meta["outside"]
