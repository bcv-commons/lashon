"""The Septuagint as a bridge: what its Greek marks on a word and Hebrew does not, laid on the Hebrew or Aramaic word it is tied to. So a question that only a Greek tree can answer (which
tense, which case) is asked of the Tanakh too.

  septuagint OUT.tsv --source=hbo     a layer of the source words (settings "source_layers" of that source), read by the questions as (asks layer 560)

  560 tense   561 voice   562 mood    where both words are verbs        563 case    where both are nouns
The values are those of the Greek fields 15, 16, 17 and 14. A Hebrew word tied to several Greek words gets nothing: nobody can say which of them speaks for it. The tree is share-alike: the
layer stays a local tool, and a kit holds what a language's own pieces say, no value of a single word."""
import collections as C
from pathlib import Path
from . import engine, slots

NOUN = "10"
def layer(rows):
    """[(Hebrew word, its class, the Greek word's class, tense, voice, mood, case)] -> {Hebrew word: (560, 561, 562, 563)}"""
    often = C.Counter(r[0] for r in rows); out = {}; x = lambda v: str(v) if str(v) not in ("0", "None", "") else ""
    for g, a, b, *v in rows:
        t, o, m, c = map(x, v)
        if often[g] > 1 or str(a) != str(b): continue
        if str(a) == slots.VERB and t: out[str(g)] = t, o, m, ""
        elif str(a) == NOUN and c: out[str(g)] = "", "", "", c
    return out

def main(out):
    import duckdb
    P = engine.SET["paths"]; s = P.get("second_source") or {}
    if not s.get("old_translation"): raise SystemExit("no Septuagint for this source: --source=hbo, and the settings' second_source")
    if Path(out).exists(): raise SystemExit(f"exists: {out}")
    D = layer(duckdb.connect().execute(f'''select t."60", h."8", w."8", w."15", w."16", w."17", w."14" from '{s["ties"]}' t join '{s["old_translation"]}' w on w."1"=t."1"
        join '{P["source_tree"]}' h on h."1"=t."60" order by t."60", t."1"''').fetchall())
    Path(out).write_text("1\t560\t561\t562\t563\n" + "".join(f"{g}\t" + "\t".join(v) + "\n" for g, v in sorted(D.items())), encoding="utf-8"); return {"words": len(D), "verbs": sum(1 for v in D.values() if v[0])}
