"""The Context Fabric side of the questions: `python -m lashon.kitengine questions CACHE_FOLDER [QUESTIONS]`.

It runs in an environment that has Context Fabric (the engine itself never imports it); the data's place is said locally (paths:
context_fabric). For every entry (asks context-fabric "LINE" ...) of the questions it runs the query ONCE and keeps the numbered id
of each word at or under the last node of every result: one file per query in the cache, named by the query's checksum. The source
texts do not change, so every language reads the same file. A file that exists is not made again."""
import time
from pathlib import Path
from . import sexp, engine, answer

def main(cache, cat=None, data=None):
    cache = Path(cache); cache.mkdir(parents=True, exist_ok=True); cat = Path(cat) if cat else engine.DATA / "questions.lisp"; rep = {}
    todo = []
    for e, _ in sexp.parse(cat.read_text(encoding="utf-8")):
        if e[0] == "entry":
            asks = next(x for x in e[2:] if x[0] == "asks")
            if asks[1] == "context-fabric":
                if (cache / (answer.key(asks[2:]) + ".tsv")).exists(): rep[e[1]] = "in the cache"
                else: todo.append((e[1], asks[2:]))
        if e[0] == "when":
            for v, *q in (x[1:] for x in e[2:] if x[0] == "kind"):
                if (cache / (answer.key(q) + ".tsv")).exists(): rep[f"{e[1]} 556={v}"] = "in the cache"
                else: todo.append((f"{e[1]} 556={v}", q))
    if todo:
        import cfabric
        CF = cfabric.Fabric(locations=data or engine.SET["paths"]["context_fabric"], silent="deep"); api = CF.loadAll(silent="deep"); F, L, S = api.F, api.L, api.S
        for name, q in todo:
            t = time.time(); ws = set(); res = list(S.search(answer.template(q)))
            for tup in res:
                n = tup[-1]
                for w in ([n] if F.otype.v(n) == "word" else L.d(n, otype="word")):
                    v = F.nid.v(w)
                    if v is not None: ws.add(int(v))
            tmp = cache / (answer.key(q) + ".tmp")
            with open(tmp, "w", encoding="utf-8") as f: f.write("# " + " | ".join(q) + "\n" + "".join(f"{w}\n" for w in sorted(ws)))
            tmp.rename(cache / (answer.key(q) + ".tsv")); rep[name] = {"results": len(res), "words": len(ws), "seconds": round(time.time() - t, 1)}
    return rep
