"""Cuts given per word form, as a kit of its own:  python -m lashon.kitengine given CUTS.tsv OUT_KIT [--keep-back=N] [--origin=N]

CUTS.tsv has two columns, the form and its pieces: `letters=role` separated by spaces, the roles being the values of field 540 (the role
of a piece in the word; 4 = the root or stem). The pieces must spell the form. Such a table comes from an earlier program's cut or from
a table of cut forms; whoever converts it names where it came from in the kit's `from`.

Each piece becomes one line in the kit language, `(if (form ?a F)) (then (row ?a ... (at span A B)))`, with the origin given (4 = a
cut made by an earlier program). A language's kit takes the given kit in through one line of its kit.json (`learn --given=`, `run
--given=`) and still stands when that line is taken out. With --keep-back=N every form whose checksum is 0 modulo N is NOT given: those
forms stay the judge of what the engine finds on its own. The kit holds letters of the language: it is not published as it is."""
import json, zlib
from pathlib import Path

def main(table, out, back=0, origin=4, source=None):
    out = Path(out); out.mkdir(parents=True); forms = {}; lines = []; given = kept = bad = 0
    with open(table, encoding="utf-8") as f:
        for l in f:
            z = l.rstrip("\n").split("\t")
            if len(z) < 2 or z[0] == "form": continue
            w = z[0]; ps = [x.rsplit("=", 1) for x in z[1].split(" ") if x]
            if len(ps) < 2 or "".join(p[0] for p in ps) != w or not all(len(p) == 2 and p[1].isdigit() for p in ps): bad += len(ps) != 1; continue
            if back and zlib.crc32(w.encode()) % back == 0: kept += 1; continue
            given += 1; F = forms.setdefault(w, len(forms) + 1); n = 0; root = next((k for k, p in enumerate(ps) if p[1] == "4"), None)
            for k, (p, role) in enumerate(ps):
                a, b = n + 1, n + len(p); n = b; part = 1 if k == root else 2 if root is None or k < root else 3
                vals = f"(40 1) (540 {role})" if part == 1 else f"(8 92) (40 {part}) (540 {role})"
                lines.append(f"; given: piece {k + 1} of form {F}, role {role}\n(rule given-{len(lines) + 1} (block 1) (if (form ?a {F})) (then (row ?a {vals} (at span {a} {b}))) (weight 800) (sure 1) (origin {origin}))\n")
    open(out / "rules.lisp", "w", encoding="utf-8").write("".join(lines))
    open(out / "forms.tsv", "w", encoding="utf-8").write("form\tletters\n" + "".join(f"{i}\t{l}\n" for l, i in forms.items()))
    rep = {"what": f"given lines: cuts per word form (origin {origin}), a part of its own, removable in one step", "from": source or Path(table).name, "forms given": given,
           "forms kept back as the judge": kept, "keep-back": back, "forms left out (pieces do not spell the form)": bad, "lines": {"rules": len(lines)}, "not published": True}
    json.dump(rep, open(out / "kit.json", "w"), indent=1); return rep
