"""The learner: python -m lashon.kitengine learn TREE_IN KIT_FOLDER [HIDE] [STEPFILE]
ONE program for every language and every step. It reads steps.lisp (what may be tried), fills each step's holes from the text,
counts the evidence with the engine's own solver, lets the judge of settings.json decide, and writes the kit lines.
It reads the written words, the aligner's links and the source tree; no row made by a rule."""
import hashlib
import re, sys, os, time
import json, zlib, collections as C
from pathlib import Path
from . import engine, sexp, names, build, dictionary

J = engine.SET["judge"]

class Scratch:                               # an empty kit: the solver needs one
    forms = {}; rules = []; exceptions = []; lists = C.defaultdict(set); patterns = {}

def subst(x, env):
    if isinstance(x, list): return [subst(y, env) for y in x]
    return env.get(x, x) if isinstance(x, str) else x

PART_OPS = ("part", "stem-part", "inner-part", "front-part")       # the relations that read the ties of the part view
def reads_parts(x): return isinstance(x, list) and (x[:1] and x[0] in PART_OPS or any(reads_parts(y) for y in x))

def filled(x, env):
    """A body with the known variables written in."""
    return [filled(y, env) for y in x] if isinstance(x, list) else env.get(x, x) if isinstance(x, str) else x

def main(tree, kitdir, hide=None, stepfile=None, parts=None, after=None, given=()):
    """after: the folder of a kit learned from the same text and links WITHOUT the part ties. A step that does not read the part ties
    finds the same lines again, so its lines are taken from there (learned.json) and only the steps that read the part ties are run."""
    kitdir = Path(kitdir); assert not kitdir.exists(), kitdir
    before = json.load(open(Path(after) / "learned.json", encoding="utf-8")) if after else None
    if before: assert before["text and links"] == str(Path(tree).resolve()) and before["steps file"] == hashlib.sha256(open(stepfile or engine.DATA / "steps.lisp", "rb").read()).hexdigest() and before["settings"] == hashlib.sha256(json.dumps(engine.SET, sort_keys=True, default=str).encode()).hexdigest(), "the earlier kit was learned from another text, steps file or settings"
    SRC = engine.Source(build.SRC); t = engine.Text(tree, hide=hide, parts=parts); tbl = names.load_names()
    run = engine.Run(t, Scratch(), SRC); units = t.units; side = {v: zlib.crc32(repr(v).encode()) % 2 for v in {u[2] for u in units}}; HALF = [side[u[2]] for u in units]      # two halves of the text, by verse
    from . import fast as fast_
    fast = fast_.Fast(t, SRC, run) if fast_.program() else None       # the same answers, faster; Python where the program does not know a body
    def solve_all(bs):                       # every binding of every body, in order
        got = fast.solve(bs) if fast and bs else [None] * len(bs)
        for b, g in zip(bs, got): yield from (g if g is not None else run.solve(b, {}))
    fid = {}; learned = {}; newf = []
    def F(x):
        if x not in fid: fid[x] = len(fid) + 1; newf.append(x)
        return fid[x]
    out = []; report = {}; took = {}; pending = None
    stepfile = stepfile or engine.DATA / "steps.lisp"
    decl = [x for x, _ in sexp.parse(open(stepfile, encoding="utf-8").read())]
    steps = [x for x in decl if x[0] == "step"]
    # (feature NAME (needs (STEP N) ...)): a question to the language as a whole. A step tagged (feature NAME) has its lines written only
    # when every step named there found at least N lines; the answer and its counts go into the kit.
    features = {x[1]: [(y[0], y[1], y[2] if len(y) > 2 else None) for y in next(z[1:] for z in x[2:] if z[0] == "needs")] for x in decl if x[0] == "feature"}
    tagged = {}
    stage_of = lambda x: next((y[1] for y in x[2:] if y[0] == "stage"), 1)
    stage = 1
    for x in sorted(steps, key=stage_of):    # the file's order within a stage
        if stage_of(x) != stage:             # a later stage sees what the lines found so far give: build with them, then go on counting
            stage = stage_of(x); pending = (dict(fid), list(out))            # built only when a step of this stage is really run
        name = x[1]; d = {y[0]: y[1:] for y in x[2:]}; jd = J[d["judge"][0]]; took[name] = -time.time()
        if "feature" in d: tagged[name] = d["feature"][0]
        if before and name in before["steps"] and not reads_parts(x):         # the same lines as without the part ties: taken, not found again
            b = before["steps"][name]
            for l in b["forms"]: F(l)
            out.extend((note_, line) for note_, line in b["lines"]); report[name] = b["n"]; learned[name] = b; newf.clear(); took[name] = 0; continue
        if pending:
            kit = Scratch(); kit.forms = {b: a for a, b in pending[0].items()}
            kit.rules = sorted((r for note_, line in pending[1] for r in engine.Kit.compile(None, line, note_)), key=lambda r: (r["block"], str(r["id"])))
            run = engine.Run(t, kit, SRC).run(); pending = None
            if fast: fast.state(run)
        newf.clear(); n_out = len(out)
        shape = [h[0] for h in d["holes"] if h[1] == "form" or (isinstance(h[1], list) and h[1][0] in ("ending", "beginning", "inside"))]
        value = [h for h in d["holes"] if isinstance(h[1], list) and h[1][0] == "value"]; values = {h[0] for h in value}
        run.hole_len = {h[0]: (h[1][1], h[1][2]) for h in d["holes"] if isinstance(h[1], list) and h[1][0] in ("ending", "beginning", "inside")}
        skip = {h[0]: {str(v) for v in h[1][2][1:]} for h in value if len(h[1]) > 2}
        stemvar = d["stem"][0] if "stem" in d else None
        cv = d.get("count", ["?a", "?g"])     # what is counted: these variables; (count verse) = the verses of ?a
        one = list(cv); inst = (lambda e: units[e["?a"]][2]) if cv == ["verse"] else (lambda e: (e.get(one[0]), e.get(one[1]))) if len(one) == 2 else (lambda e: tuple(e.get(v) for v in one))
        half = lambda e: HALF[e["?a"]]
        def bodies(atoms):                   # (or A B) in a body: one body per alternative
            outs = [[]]
            for a in atoms: outs = [o + [list(alt)] for o in outs for alt in (a[1:] if a[0] == "or" else [a])]
            return outs
        halves = C.defaultdict(lambda: [C.defaultdict(set), C.defaultdict(set)])      # per half of the text: the instances of each value (an instance may have several values, e.g. a verse)
        cnt = C.defaultdict(lambda: C.defaultdict(set)); stems = C.defaultdict(set); allv = C.defaultdict(set); wforms = C.defaultdict(set)
        if fast: fast.run = run
        for e in solve_all(bodies(d["evidence"])):
            sk = tuple(e[h] for h in shape); vk = tuple(e[h[0]] for h in value)
            halves[sk][half(e)][vk].add(inst(e))
            if stemvar and e[stemvar] in t.by_letters: stems[sk, vk].add(e[stemvar])
            if "words" in jd or "max_words" in jd: wforms[sk, vk].add(units[e["?a"]][1])
        for sk, two in halves.items():       # the two halves together
            for h in two:
                for vk, z in h.items(): cnt[sk][vk] |= z; allv[vk] |= z
        agn = C.defaultdict(set)
        if "against" in d:
            for e in solve_all(bodies(d["against"])):
                sk = tuple(e[h] for h in shape)
                halves[sk][half(e)][None].add(inst(e))
                agn[sk].add(inst(e))
        nall = len(set().union(*allv.values())) if allv else 0
        def second_look(body, envs):
            """Per candidate the instances its second look finds. The holes are filled before asking, so the solver program gets plain bodies; where letters could be read as
            something else (a number, a sign), and for what the program does not know, Python answers."""
            out = [set() for _ in envs]; plain = [bool(fast) and all(isinstance(v, str) and (v.isalpha() or h in values and v.isdigit()) for h, v in e.items()) for e in envs]; bds = bodies(body)
            for at in range(0, len(envs), 400):
                part = range(at, min(at + 400, len(envs))); ask = [(k, bd) for k in part if plain[k] for bd in bds]
                got = fast.solve([filled(bd, envs[k]) for k, bd in ask]) if ask else []
                for (k, bd), g in zip(ask, got): out[k] |= {inst({**envs[k], **e}) for e in (g if g is not None else run.solve(bd, dict(envs[k])))}
                for k in part:
                    if not plain[k]: out[k] |= {inst(e) for bd in bds for e in run.solve(bd, dict(envs[k]))}
            return out
        found = {}; lines = []
        again = []                           # the candidates that get a second look: asked together, not one by one
        for sk in sorted(cnt, key=lambda k: (sum(len(z) for z in k), k)):
            tot = len(set().union(*cnt[sk].values())) + len(agn.get(sk, ()))
            for vk, ins in sorted(cnt[sk].items(), key=lambda z: (-len(z[1]), z[0])):
                n = len(ins); hold = n / tot
                if n < jd["min"] or hold < jd["hold"]: continue
                if any(v in skip.get(h[0], ()) for h, v in zip(value, vk)): continue
                if "stems" in jd and stemvar and len(stems[sk, vk]) < jd["stems"]: continue
                if "words" in jd and len(wforms[sk, vk]) < jd["words"]: continue
                if "max_words" in jd and len(wforms[sk, vk]) > jd["max_words"]: continue      # the opposite: it stands on a few words only (a frequent word cut wrongly)      # a piece must stand on this many different words: one frequent word is not an ending
                if "lift" in jd and value and hold / (len(allv[vk]) / nall) < jd["lift"]: continue
                if "split_hold" in jd and any(len(set().union(*h.values())) >= jd["min"] and len(h[vk]) / len(set().union(*h.values())) < jd["split_hold"] for h in halves[sk]): continue      # it must hold in each half of the text that has enough
                again.append((sk, vk, ins, n, tot))
        against = second_look(d["recheck"], [{**dict(zip(shape, sk)), **{h[0]: v for h, v in zip(value, vk)}} for sk, vk, *_ in again]) if "recheck" in d else None
        for at, (sk, vk, ins, n, tot) in enumerate(again):
            hold = n / tot
            if against is not None:      # counted only now, with the holes filled: what else speaks against this very line
                tot += len(against[at] - ins); hold = n / tot
                if hold < jd["hold"]: continue
            if "prefer" in d and len(sk) == 1 and any(found.get(sk[0][k:]) == vk or found.get(sk[0][:-k]) == vk for k in range(1, len(sk[0]))): continue
            if "prefer" in d: found[sk[0]] = vk
            env = {**{h: F(l) for h, l in zip(shape, sk)}, **{h[0]: int(v) for h, v in zip(value, vk)}}
            line = dictionary.parted(subst(d["propose"][0], env)); head = dict((str(a), str(b)) for a, b in ((v[0], v[1]) for v in (next(y for y in line if isinstance(y, list) and y[0] == "values")[1:] if line[0] == "piece" else next(y for y in line if isinstance(y, list) and y[0] == "then")[1][2:]) if v[0] != "at"))
            say = names.say([(f, v) for f, v in head.items() if not v.startswith("?") and f != "60"], tbl)
            lines.append((-n, sk, f"; {name} '{' '.join(sk)}': {say}{' + a link' if '60' in head else ''} ({n} of {tot}, holds {hold:.0%})",
                          [line[0], None] + line[1:] + [["weight", round(1000 * hold)], ["seen", n], ["sure", 1], ["origin", 1]]))      # seen: on how many uses the line rests
        run.hole_len = {}
        for k, (_, _, note_, line) in enumerate(sorted(lines, key=lambda z: (z[0], z[1])), 1):
            line[1] = f"{name}-{k}"; out.append((note_, line))
        report[name] = len(lines); took[name] += time.time()
        learned[name] = {"forms": list(newf), "lines": [[note_, line] for note_, line in out[n_out:]], "n": len(lines)}
    def has(x, pair): return x == pair or (isinstance(x, list) and any(has(y, pair) for y in x))
    def found(st, cond):                     # (STEP N), ((STEP STEP ...) N): those steps together; (... N (F V V ...)): only their lines that say field F = one of V
        names_ = st if isinstance(st, list) else [st]
        if cond is None: return sum(report.get(x, 0) for x in names_)
        mine = [line for _, line in out if re.sub(r"-\d+$", "", line[1]) in names_]
        if cond[0] == "seen": return sum(1 for line in mine if any(isinstance(y, list) and y[:1] == ["seen"] and y[1] >= cond[1] for y in line))      # (seen N): only lines that rest on at least N uses
        return sum(1 for line in mine if any(has(line, [cond[0], v]) for v in cond[1:]))
    label = lambda st, cond: (" + ".join(st) if isinstance(st, list) else st) + ((f" on {cond[1]} uses or more" if cond[0] == "seen" else f" with {cond[0]} = {' or '.join(str(v) for v in cond[1:])}") if cond else "")
    answers = {f: {"yes": all(found(st, c) >= n for st, n, c in need), "lines found": {label(st, c): found(st, c) for st, n, c in need}, "needed": {label(st, c): n for st, n, c in need}} for f, need in features.items()}
    no = {st for st, f in tagged.items() if not answers[f]["yes"]}
    out = [(note_, line) for note_, line in out if re.sub(r"-\d+$", "", line[1]) not in no]
    kitdir.mkdir(parents=True)
    json.dump({"what": "what each step found, in the order found: lets a later learning with the part ties take the lines of the steps that do not read them",
               "text and links": str(Path(tree).resolve()), "steps file": hashlib.sha256(open(stepfile, "rb").read()).hexdigest(),
               "settings": hashlib.sha256(json.dumps(engine.SET, sort_keys=True, default=str).encode()).hexdigest(), "steps": learned}, open(kitdir / "learned.json", "w", encoding="utf-8"), ensure_ascii=False)
    with open(kitdir / "forms.tsv", "w", encoding="utf-8") as f:
        f.write("form\tletters\n" + "".join(f"{b}\t{a}\n" for a, b in sorted(fid.items(), key=lambda z: z[1])))
    rows = dictionary.write(kitdir, out, engine.SET.get("dictionary", {}))      # rules.lisp, and the dictionary as tables
    rel = os.path.relpath(engine.DATA / "universal", kitdir)
    json.dump({"format": 2, "made by": "lashon.kitengine learn with steps.lisp (text, aligner's links, source tree; no reference tree read)", "text and links": str(tree), "links kept back": hide,
               "inherits": [rel] + [os.path.relpath(Path(g).resolve(), Path(kitdir).resolve()) for g in given], "lines per step": report, "table rows": rows, "features of the language": answers, "judge": J}, open(kitdir / "kit.json", "w"), indent=1)
    if fast: fast.close()
    print(Path(tree).name, report)
    print("seconds, the slowest steps:", {k: round(v) for k, v in sorted(took.items(), key=lambda z: -z[1])[:8]}, file=sys.stderr)

if __name__ == "__main__": main(sys.argv[1], sys.argv[2], hide=int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != "-" else None, stepfile=sys.argv[4] if len(sys.argv) > 4 else None)
