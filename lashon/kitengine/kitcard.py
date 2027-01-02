"""What a kit says of itself, so that whoever uses it can name it and check it: written into kit.json as the last step of a run.

  card      "id": language - first 12 signs of the sum over its files: other content is another id, the same content the same id
            "format": how the files are written (2: dictionary as tables, letter beside the number; 3: what the pieces of words say beside it)
            "files": {name: {"sha256", "rows"}} of everything a user needs
            "source numbers": the published source sets its numbers come from, by name and version
            "learned from": per text: its name, how many verses and words, a fingerprint of the words as they were read, the source
            "applied by": the version of the program that lays the kit over a text (APPLY) and the sum over its files. The same kit, text and links with the
                          same sum give the same tree, byte for byte. Any change that can change a tree raises APPLY; the sum shows a change nobody named
            "twin": true for a measuring kit, with the rule by which verses were held back (heldback.py)
A row is named by the kit's id AND the row's name (form-link-12): the names are given anew by every learning, so without the id they say nothing.
  python -m lashon.kitengine kitcard KIT IN EDITION [--twin]     writes the card     kitcheck KIT     says whether the files are the card's, and whether this program is the one named"""
import hashlib, json, os, re
from pathlib import Path
from . import engine, heldback

FILES = ("rules.lisp", "shapes.lisp", "is.tsv", "renders.tsv", "says.tsv", "yes.tsv", "newforms.tsv", "when.tsv", "nouns.tsv", "agree.tsv", "doubled.tsv", "agreeing.tsv", "tries.tsv", "unseen.tsv", "outside.tsv", "forms.tsv", "classes.tsv", "patterns.tsv", "lists.tsv", "exceptions.tsv", "words.json", "words.tsv", "orders.tsv")

APPLY = "3.0"                             # 3.0: kit format 3, pieces of words (pieces.py); the trees are those of 2.2
                                          # 2.2: what a kit says of a form holds against its ending, also where the place in the word is not known (2027-01-01); 2.1: a weak link set aside stays as a weak link where the word has no other (2027-01-01)
                                          # 2.0: dictionary as tables, letter beside the number (2026-12-31)
APPLIES = ("engine.py", "dictionary.py", "sexp.py", "build.py", "data/settings.json", "data/shapes.lisp", "data/universal")
def applied_by():
    h = hashlib.sha256()
    for n in APPLIES:
        p = engine.HERE / n
        for q in sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]: h.update(f"{q.relative_to(engine.HERE)}\t{hashlib.sha256(q.read_bytes()).hexdigest()}\n".encode())
    return {"version": APPLY, "sha256": h.hexdigest()}

def files(kit):
    out = {}
    for n in FILES:
        p = Path(kit) / n
        if p.exists(): b = p.read_bytes(); out[n] = {"sha256": hashlib.sha256(b).hexdigest(), "rows": b.count(b"\n") - (n.endswith(".tsv") and bool(b))}
    return out

def fingerprint(words):
    """(verses, words, sum) of the text as it was read: verse and word, line by line, of the onboarding's words.tsv."""
    h = hashlib.sha256(); verses = set(); n = 0
    with open(words, encoding="utf-8") as f:
        ix = {c: i for i, c in enumerate(next(f).rstrip("\n").split("\t"))}
        for l in f: z = l.rstrip("\n").split("\t"); verses.add(z[ix["verse"]]); n += 1; h.update(f"{z[ix['verse']]}\t{z[ix['word']]}\n".encode())
    return len(verses), n, h.hexdigest()

def pins():
    """The source sets by name and version, as their folders are called (name@version); never a path."""
    found = {m for p in json.dumps(engine.SET["paths"]).split('"') for m in re.findall(r"([\w.-]+@[0-9a-f]{6,40})\b", p)}
    return sorted(found)

def write(kit, folder, edition, twin=False):
    kit = Path(kit); meta = json.load(open(kit / "kit.json", encoding="utf-8")); F = files(kit); v, n, s = fingerprint(Path(folder) / "words.tsv")
    total = hashlib.sha256("".join(f"{k} {x['sha256']}\n" for k, x in sorted(F.items())).encode()).hexdigest()
    meta["card"] = {"id": f"{edition[:3].lower()}-{total[:12]}", "format": meta.get("format", 1), "files": F, "applied by": applied_by(), "source numbers": pins(),
                    "learned from": [{"edition": edition, "source": engine.SET["answers"]["source_edition"], "verses": v, "words": n, "sha256 of the words read": s}], "twin": bool(twin), **({"held back": heldback.RULE} if twin else {})}
    tmp = kit / "kit.json.new"; tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(tmp, kit / "kit.json"); return meta["card"]

def check(kit, program=True):
    """[] when every file is the card's, else what differs. program=False: the files only, for what reads the kit's tables and makes no tree (lay, opinion)."""
    c = json.load(open(Path(kit) / "kit.json", encoding="utf-8")).get("card")
    if not c: return ["the kit has no card"]
    F = files(kit); now = applied_by(); was = c.get("applied by") or {}; said = [] if was.get("version") == now["version"] else [f"made for version {was.get('version')} of the applying program, this is {now['version']}"]
    if not said and was.get("sha256") != now["sha256"]: said = ["the applying program was changed since, under the same version"]
    return (said if program else []) + [f"{n}: " + ("missing" if n not in F else "not in the card" if n not in c["files"] else "changed") for n in sorted(set(F) | set(c["files"])) if F.get(n) != c["files"].get(n)]
