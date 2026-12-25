"""What a kit is sure of, as starting knowledge for the aligner: its lines "this form renders this dictionary word" above a bar, one per line in the
aligner's own format (LEX, source word, form, count). The count is the number of uses the line rests on. Only lines that passed the judge go; the
bar (settings.json, "priors") is the handle to feed more as the measured steadiness grows.
python -m lashon.kitengine priors KIT_FOLDER OUT_FILE SOURCE_PREFIX [--min-weight=N]"""
import collections as C
from pathlib import Path
from .engine import SET
from . import sexp

def main(kit, out, prefix, min_weight=None):
    P = SET["priors"]; lo = P["min_weight"] if min_weight is None else min_weight; kit, out = Path(kit), Path(out); assert not out.exists(), out
    forms = dict(l.rstrip("\n").split("\t")[:2] for l in list(open(kit / "forms.tsv", encoding="utf-8"))[1:]); got = C.Counter()
    for x, _ in sexp.parse(open(kit / "rules.lisp", encoding="utf-8").read()):
        if x[0] != "rule": continue
        d = {y[0]: y[1:] for y in x[2:] if isinstance(y, list)}; body, head = d["if"], d["then"][0]
        if len(body) != 1 or body[0][0] != "form" or head[0] != "row": continue      # only: a form, whole, renders one dictionary word
        vals = {str(v[0]): v[1] for v in head[2:] if isinstance(v, list)}
        if "6" not in vals or "60" in vals or d.get("weight", [0])[0] < lo or d.get("seen", [0])[0] < P["min_seen"]: continue
        got[f"{prefix}{vals['6']}", forms[str(body[0][2])]] = max(got[f"{prefix}{vals['6']}", forms[str(body[0][2])]], d["seen"][0])
    out.write_text("".join(f"LEX\t{s}\t{w}\t{c}\n" for (s, w), c in sorted(got.items())), encoding="utf-8")
    print(kit.name, {"lines fed": len(got), "bar": lo, "uses behind them": sum(got.values())})
