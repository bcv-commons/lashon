"""What an edition's builder reports back on a kit (format kit-feedback/0.1): read, checked, and answered row by row. A witness, not a command.

  feedback KIT FILE.kit-feedback.json OUT [--map=VERSE_MAP.json]     the rows stand beside it in FILE.kit-feedback.tsv
    OUT/witness.tsv   the rows that may speak in the next learning: kind, row, form, source, letter, judge, for, against, other
    OUT/answer.tsv    every row as it came, with taken | not taken and why
    OUT/report.json   the counts

The WHOLE file is refused when it is for another kit, for a closed language, without its judges, or when anything in it comes from the held-back
tenth (heldback.py): then the kit could no longer be measured. A single row is not taken when the kit has no such row, when the row is about another
form or source word than the kit's, or when its judge or kind is unknown. Counts of different judges are never added up."""
import csv, json, collections as C
from pathlib import Path
from . import dictionary, heldback, onboard

KINDS = ("wrong", "missing", "open", "cut", "clash", "unused")
COLS = ["kind", "kit_row", "form", "source_lang", "source_number", "source_sub", "judge", "for", "against", "places", "other"]

def rows_of(kit):
    """{"table:row": (letters, source number or "", letter or "")}"""
    kit = Path(kit); forms = dict(l.rstrip("\n").split("\t")[:2] for l in list(open(kit / "forms.tsv", encoding="utf-8"))[1:]); out = {}
    if (kit / "shapes.lisp").exists():
        for t in ("is", "renders", "says", "unseen"):
            if (kit / f"{t}.tsv").exists():
                for r in csv.DictReader(open(kit / f"{t}.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE): out[f"{t}:{r['row']}"] = (forms[r["form"]], r.get("source", ""), r.get("letter", ""))
    for l, _ in dictionary.lines(kit, notes=False): out.setdefault(f"rules:{l[1]}", None) if not any(f"{t}:{l[1]}" in out for t in ("is", "renders")) else None
    return out

def read(kit, file, verse_map=None):
    """-> (head, [(row, why it is not taken or "")]). verse_map: {source verse: the edition's verse}, only where they differ."""
    file = Path(file); head = json.load(open(file, encoding="utf-8")); no = lambda why: SystemExit(f"{file.name} refused: {why}")
    if not str(head.get("format", "")).startswith("kit-feedback/0.1"): raise no(f"format {head.get('format')}")
    onboard.refuse(head["edition"]); card = json.load(open(Path(kit) / "kit.json", encoding="utf-8")).get("card") or {}
    if not card or head["kit"]["id"] != card["id"]: raise no(f"it is for kit {head['kit']['id']}, this is {card.get('id')}")
    if head["held_back"].get("places_from_held_back") is not False or head["held_back"].get("counts_from_held_back") is not False: raise no("it does not say that nothing in it comes from the held-back tenth")
    here = C.defaultdict(set)
    for s, e in (verse_map or {}).items(): here[e].add(s)
    moved = set(verse_map or {})
    with open(file.with_suffix(".tsv"), encoding="utf-8") as f:
        if next(f).rstrip("\n").split("\t") != COLS: raise no("other columns than the format's")
        R = [dict(zip(COLS, l.rstrip("\n").split("\t") + [""] * len(COLS))) for l in f if l.strip()]
    for r in R:
        for p in filter(None, (x.strip() for x in r["places"].split(";"))):
            v = p.split(".")[0]
            for k in here.get(v, set()) | ({v} if v not in moved else set()):      # the edition's verse, as the source counts it
                if heldback.held(k): raise no(f"the place {p} is in the held-back tenth")
    have = rows_of(kit); out = []
    for r in R:
        k = r["kit_row"]; mine = have.get(k); why = ""
        if r["kind"] not in KINDS: why = "unknown kind"
        elif r["judge"] not in head["judges"] and r["kind"] != "unused": why = "its judge is not named in the header"
        elif k and k not in have: why = "the kit has no such row"
        elif not k and r["kind"] in ("wrong", "unused"): why = "it names no kit row"
        elif mine and r["form"] and r["form"] != mine[0] and r["kind"] != "cut": why = "the kit's row is about another form"
        elif mine and mine[1] and r["source_number"] and (r["source_number"], r["source_sub"] or "0") != (mine[1], mine[2] or "0"): why = "the kit's row is about another source word"
        elif not (r["for"].isdigit() and r["against"].isdigit()): why = "no counts"
        out.append((r, why))
    return head, out

def main(kit, file, out, verse_map=None):
    out = Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    head, R = read(kit, file, verse_map); out.mkdir(parents=True); W = [c for c in COLS if c != "places"]
    with open(out / "witness.tsv", "w", encoding="utf-8") as f: f.write("\t".join(W) + "\n" + "".join("\t".join(r[c] for c in W) + "\n" for r, why in R if not why))
    with open(out / "answer.tsv", "w", encoding="utf-8") as f: f.write("\t".join(COLS + ["answer", "why"]) + "\n" + "".join("\t".join([*(r[c] for c in COLS), "not taken" if why else "taken as a witness", why]) + "\n" for r, why in R))
    rep = {"kit": head["kit"]["id"], "edition": head["edition"], "rows": len(R), "taken": sum(not w for _, w in R), "not taken": dict(C.Counter(w for _, w in R if w)), "taken by kind and judge": {f"{k} / {j}": n for (k, j), n in sorted(C.Counter((r["kind"], r["judge"]) for r, w in R if not w).items())}}
    json.dump(rep, open(out / "report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); return rep
