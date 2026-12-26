"""The kit engine: ONE program for every language. Text + frozen links + kit -> rows of the numbered target tree.

Kit folder: rules.lisp (rules and pieces), tables in the shapes of data/shapes.lisp, forms.tsv (id, letters: the only text),
classes.tsv, patterns.tsv, lists.tsv, exceptions.tsv, kit.json. Design: docs/architecture/kit-engine.md.
Blocks are evaluated in rising order; a rule sees the input and the rows of LOWER blocks only, so every kit has one meaning and ends."""
import sys, os
import re, json, csv, zlib, collections as C
from pathlib import Path
from . import sexp

HERE = Path(__file__).parent; DATA = HERE / "data"
SET = json.load(open(DATA / "settings.json"))
_local = os.environ.get("LASHON_KITENGINE_PATHS") or str(HERE.parent.parent / "local" / "kitengine-paths.json")
if os.path.exists(_local): SET["paths"].update(json.load(open(_local)))      # where the source tree lies: said locally, never here
BOOK = {str(x) for x in SET["bookkeeping_fields"]}
RID = str(SET["rule_id_field"])
SHAPES = sexp.parse(open(DATA / "shapes.lisp", encoding="utf-8").read())

SPECIFIC = set(SET.get("specific_wins_fields", ()))      # settings: the fields in which a whole-word row holds against a piece row of the same word
MARKS = {f["name"] for f in SET.get("view", {}).get("field_tokens", ())}; CLOSED = set(SET.get("view", {}).get("closed_classes", ()))
def is_var(x): return isinstance(x, str) and x.startswith("?")

class Text:
    """A tree folder read as INPUT: the written words in order and the frozen links (rows with field 60)."""
    def __init__(self, folder, own=False, input_links="aligner", hide=None, parts=None):
        """input_links: "aligner" = only the aligner's links (field 65 = 1) are input, rule-made links are reference; "all" = every live link is input."""
        folder = Path(folder); self.hidden = C.defaultdict(list)      # hide = n: the links of a tenth of the words (by a checksum of the word's id) are kept back (for the self-check)
        self.forms = {}
        with open(folder / "forms.tsv", encoding="utf-8") as f:
            next(f)
            for l in f:
                z = l.rstrip("\n").split("\t")
                if len(z) > 1: self.forms[z[0]] = z[1]
        with open(folder / "words.tsv", encoding="utf-8") as f:
            self.head = next(f).rstrip("\n").split("\t"); had = len(self.head)
            self.head += [h for h in SET["tree_fields"] if h not in self.head]; pad = ["0"] * (len(self.head) - had)      # a tree without a field: the field is empty
            ix = {h: i for i, h in enumerate(self.head)}; self.ix = ix
            self.units, self.word_line, self.links, self.own, self.dead, self.rlinks = [], {}, C.defaultdict(list), C.defaultdict(list), C.defaultdict(list), C.defaultdict(list)
            vf = [h for h in self.head if h not in BOOK]; self.value_fields = vf; share = sys.intern; self.pad = pad
            for l in f:
                r = [share(c) for c in l.rstrip("\n").split("\t")] + pad      # equal cells are one string: a tree is mostly "0", and memory is what limits runs side by side
                if not r[0]: continue
                u = r[ix["98"]]
                if r[0] == u:
                    self.units.append((u, self.forms.get(r[ix["67"]], ""), (r[ix["78"]], r[ix["79"]], r[ix["80"]]), r[ix["110"]] not in ("0", "") if "110" in ix else False))
                    self.word_line[u] = r
                elif r[ix["60"]] not in ("0", ""):
                    if r[ix["64"]] in ("0", ""): self.dead[u].append(l)      # kept as the line it came in: most links of an intake are set aside, and a row of cells is four times the line
                    elif (r[ix["65"]] == "1" or input_links == "all") and hide is not None and zlib.crc32(u.encode()) % 10 == hide: self.hidden[u].append(r)
                    elif r[ix["65"]] == "1" or input_links == "all": self.links[u].append(r)
                    elif own: self.rlinks[u].append(r)
                elif r[ix["76"]] not in ("0", ""):
                    self.dead[u].append(r)          # a word hanging on a word: input for now, written through
                elif own and r[ix["64"]] not in ("0", ""):
                    self.own[u].append(r)
        self.pos = {u[0]: i for i, u in enumerate(self.units)}
        self.parts = C.defaultdict(list)     # the ties of the part view (view.py): per word (from, to, part of word, source word, kind, runs)
        if parts:
            with open(parts, encoding="utf-8") as f:
                next(f)
                for l in f:
                    z = l.rstrip("\n").split("\t")
                    if z[0] in self.pos and (int(z[6]) >= SET["view"]["min_runs"] or (len(z) > 7 and int(z[7]) >= SET["view"]["one_runs"] and z[3] != "0")): self.parts[self.pos[z[0]]].append((int(z[1]), int(z[2]), z[3], z[4], z[5], int(z[6])))
        self.by_letters = C.defaultdict(list)
        for i, u in enumerate(self.units): self.by_letters[u[1]].append(i)
        self.rev = C.defaultdict(list)
        for u, rs in self.links.items():
            for r in rs: self.rev[r[ix["60"]]].append(self.pos[u])

    def cells(self, r):
        """A row kept as its line, as cells."""
        return r.rstrip("\n").split("\t") + self.pad if isinstance(r, str) else r

    def link_fields(self, i):
        """Per live link row of unit i: {field: value} of the value fields that are set."""
        ix = self.ix
        return [{h: r[ix[h]] for h in self.value_fields if r[ix[h]] not in ("0", "")} for r in self.links.get(self.units[i][0], [])]

class Source:
    def __init__(self, parquet):
        import duckdb
        c = duckdb.connect(); d = c.execute(f"select * from '{parquet}'")
        cols = [x[0] for x in d.description]; self.w = {}
        self.byverse = C.defaultdict(list)
        for r in d.fetchall():
            g = str(r[0]); self.w[g] = {k: sys.intern(str(v)) for k, v in zip(cols, r) if v not in (0, None)}
            self.byverse[str(int(g[1:3])), str(int(g[3:6])), str(int(g[6:9]))].append(g)   # the id holds book, chapter, verse
        for p in SET["paths"].get("source_layers", ()):      # more fields of the source words, each a TSV: source word id, then one column per field number
            with open(p, encoding="utf-8") as f:
                h = next(f).rstrip("\n").split("\t")
                for l in f:
                    r = l.rstrip("\n").split("\t"); w = self.w.get(r[0])
                    if w is not None: w.update({k: v for k, v in zip(h[1:], r[1:]) if v not in ("", "0")})

class Kit:
    def __init__(self, folder):
        folder = Path(folder); self.folder = folder
        rd = lambda n: [r for r in csv.reader(open(folder / n, encoding="utf-8"), delimiter="\t")][1:] if (folder / n).exists() else []
        self.forms = {int(r[0]): r[1] for r in rd("forms.tsv")}
        self.classes = {int(r[0]): r[1] for r in rd("classes.tsv")}
        self.patterns = {int(r[0]): re.compile(re.sub(r"\{(\d+)\}", lambda m: "[" + re.escape(self.classes[int(m.group(1))]) + "]", r[1])) for r in rd("patterns.tsv")}
        self.lists = C.defaultdict(set)
        for r in rd("lists.tsv"): self.lists[int(r[0])].add(r[1])
        self.rules = []
        if (folder / "rules.lisp").exists():
            for x, note in sexp.parse(open(folder / "rules.lisp", encoding="utf-8").read()): self.rules += self.compile(x, note)
        for x, _ in SHAPES:                  # the kit's tables: each row a short writing of one rule (shapes.lisp)
            d = {y[0]: y[1:] for y in x[2:]}; cols = d["columns"]
            for r in rd(d["file"][0]):
                c = dict(zip(cols, r)); vals = [tuple(v.split("=")) for v in c["values"].split()]
                srcv = [[int(f), f"?s{f}"] for f, v in vals if v == "src"]; at = c["at"].split(":")
                def fill(y):
                    if isinstance(y, list):
                        out = []
                        for z in y:
                            if z == "srcvalues": out += srcv
                            elif z == "values": out += [[f, f"?s{f}" if v == "src" else v] for f, v in vals]
                            else: out.append(fill(z))
                        return out
                    return int(c[y]) if y in ("F", "D") else y
                body = [a_ for a_ in fill([list(a_) for a_ in d["if"]]) if not (a_[0] == "src" and len(a_) == 2)]
                head = fill(list(d["then"][0]))
                self.rules.append(dict(id=c["id"], block=int(c["block"]), body=body, var=head[1], vals=[(str(v[0]), v[1]) for v in head[2:] if v[0] != "at"],
                                       at=None if at[0] == "none" else at[0] if len(at) == 1 else ["span", int(at[1]), int(at[2])],
                                       weight=int(c["weight"]), origin=int(c["origin"]), sure=int(c["sure"]) if c.get("sure") else 1, note=""))
        self.exceptions = [(r[0], (int(r[1]), int(r[2])), tuple(tuple(x.split("=")) for x in r[3].split()), int(r[4]), int(r[5])) for r in rd("exceptions.tsv")]
        meta = json.load(open(folder / "kit.json")) if (folder / "kit.json").exists() else {}
        self.inherits = meta.get("inherits", []); self.inherits_open = meta.get("inherits_open", [])
        def shift(x, off, poff=0, loff=0):   # the form, pattern and list numbers of another kit, moved behind ours
            if isinstance(x, list):
                o = off if x and x[0] in ("form", "starts", "ends", "also", "inside") else poff if x and x[0] == "match" else loff if x and x[0] == "in" else None
                return [x[0], x[1], x[2] + o] + [shift(y, off, poff, loff) for y in x[3:]] if o is not None and len(x) > 2 and isinstance(x[2], int) else [shift(y, off, poff, loff) for y in x]
            return x
        top = max([r["block"] for r in self.rules] + [0])
        only = {}                            # an entry may be [path, letters]: only the lines whose id begins with one of these letters (K, S = link lines)
        norm = lambda L_: [x if isinstance(x, str) else (only.__setitem__(x[0], x[1]) or x[0]) for x in L_]
        self.inherits, self.inherits_open = norm(self.inherits), norm(self.inherits_open)
        for p in self.inherits + self.inherits_open:      # another kit (a higher level, or a kit that fills what is still open): its rules under its name
            k = Kit((folder / p).resolve()); off = max(list(self.forms) + [0]); name = "/".join(Path(p).parts[-2:]); opn = p in self.inherits_open
            poff = max(list(self.patterns) + [0]); loff = max(list(self.lists) + [0])
            self.forms.update({i + off: l for i, l in k.forms.items()}); self.exceptions += k.exceptions
            self.patterns.update({i + poff: x for i, x in k.patterns.items()})
            for i, x in k.lists.items(): self.lists[i + loff] |= x
            top = max([top] + [r["block"] for r in self.rules])
            for r in k.rules:
                if p in only and not (str(r["id"]).startswith(tuple(only[p])) if isinstance(only[p], list) else str(r["id"])[0] in only[p]): continue
                body = shift(r["body"], off, poff, loff)
                if opn: body = body + [["not", ["tie", r["var"], "?x_"]]]      # only on a word that has no link yet
                self.rules.append({**r, "id": f"{name}:{r['id']}", "body": body, "block": r["block"] + (top + 1 if opn else 0)})
        self.rules.sort(key=lambda r: (r["block"], str(r["id"])))

    def compile(self, x, note):
        kind, rid = x[0], x[1]; d = {y[0]: y[1:] for y in x[2:] if isinstance(y, list)}
        if kind == "piece":
            side = "end" if "end" in d else "start"
            body = [["ends" if side == "end" else "starts", "?w", d[side][0], "?s"]] + [list(a) for a in d.get("env", [])]
            if "class" in d: body.append(["row", "?w", [8, d["class"][0]]])
            head = ["row", "?w"] + [list(v) for v in d["values"]] + [[97, 1], ["at", "piece"]]
        else:
            body, head = [list(a) for a in d["if"]], list(d["then"][0])
        drop = head[2] if head[0] == "drop" else None      # (then (drop ?a ?g)): the link from ?a to ?g is set aside (sureness 0); lower blocks only see it
        if drop: head = head[:2]
        vals = [(str(v[0]), v[1] if is_var(v[1]) else str(v[1])) for v in head[2:] if v[0] != "at"]
        at = next((v[1] if len(v) == 2 else ["span", v[2], v[3]] for v in head[2:] if v[0] == "at"), None)
        base = dict(drop=drop, id=rid, block=d.get("block", [1])[0], var=head[1], vals=vals, at=at, weight=d.get("weight", [0])[0], origin=d.get("origin", [1])[0], sure=d.get("sure", [1])[0], note=note)
        outs = [[]]
        for a in body:                       # (or A B) -> one rule per alternative
            outs = [o + [alt] for o in outs for alt in (a[1:] if a[0] == "or" else [a])]
        return [dict(base, body=b) for b in outs]

class Run:
    def __init__(self, text, kit, source=None):
        self.t, self.k, self.s = text, kit, source
        self.rows = C.defaultdict(dict)      # unit index -> {(a, b, values): [(rule, weight, origin)]}
        self.idx = C.defaultdict(set)        # (field, value) -> unit indexes with a live row (links and derived of lower blocks)
        self.fields = C.defaultdict(list)    # unit index -> list of {field: value} of its live rows
        for i in range(len(text.units)):
            for fs in text.link_fields(i): self._index(i, fs)
        self._piece_cache = {}
        self.ties = C.defaultdict(list); self.trev = C.defaultdict(list)     # links: the input's and those of lower blocks
        self.order = {}; self.tsure = {}; self.linkrows = C.defaultdict(list)      # per word: (source word, fields of that link row)
        for u, rs in text.links.items():
            for r, fs in zip(rs, text.link_fields(text.pos[u])):
                i, g = text.pos[u], r[text.ix["60"]]; self.tsure[i, g] = max(self.tsure.get((i, g), 0), int(r[text.ix["64"]] or 0)); self.linkrows[i].append((g, fs))
                if g not in self.ties[i]: self.ties[i].append(g); self.trev[g].append(i)
        self.formcount = C.Counter((u[2], u[1]) for u in text.units); self.dropped = {}
        self.drops = C.defaultdict(list)     # links the aligner made and then dropped (sureness 0): never rows, only what a rule may raise
        for u, rs in ((u, [text.cells(r) for r in rs]) for u, rs in text.dead.items()):
            for r in rs:
                if r[text.ix["65"]] == "1" and r[text.ix["60"]] not in ("0", "") and r[text.ix["60"]] not in self.drops[text.pos[u]]: self.drops[text.pos[u]].append(r[text.ix["60"]])

    hole_len = {}; min_stem = SET["min_stem_len"]; _verse_units = None
    def form_of(self, x): return x if isinstance(x, str) else self.k.forms[x]      # letters (a learner's hole) or a form number of the kit

    def _index(self, i, fs):
        self.fields[i].append(fs)
        for f, v in fs.items(): self.idx[f, v].add(i)

    def piece(self, side, L):
        key = (side, L)
        if key not in self._piece_cache:
            n = len(L); out = []
            for let, us in self.t.by_letters.items():
                if len(let) > n and (let.endswith(L) if side == "ends" else let.startswith(L)): out += us
            self._piece_cache[key] = sorted(out)
        return self._piece_cache[key]

    @staticmethod
    def ending_row(vals):
        """A row that cuts letters off after the stem: part of word 'after', or a piece of a word that is not said to belong to the stem."""
        d = dict(vals); k = d.get("40")
        return k == "3" or (d.get("8") == "92" and k in (None, "0"))

    def fronts(self, i, n):
        """Where the endings already cut of word i begin: the starts of rows that cut after the stem and reach the end of the word, one after the other."""
        sp = [s for (s, vals) in self.rows.get(i, {}) if s[0] > 1 and self.ending_row(vals)]; F = {n + 1}; more = True
        while more:
            more = False
            for f, e in sp:
                if e + 1 in F and f not in F: F.add(f); more = True
        return sorted(F - {n + 1}, reverse=True)

    def has_row(self, i, pairs, env):
        """Does unit i have ONE live row with all the pairs? Variables bind. Yields the extended bindings."""
        for fs in self.fields.get(i, ()):
            e = dict(env); ok = True
            for f, v in pairs:
                got = fs.get(f)
                if got is None: ok = False; break
                if is_var(v):
                    if v in e and e[v] != got: ok = False; break
                    e[v] = got
                elif got != v: ok = False; break
            if ok: yield e

    def solve(self, atoms, env):
        if not atoms: yield env; return
        t = self.t
        def ready(a):                        # cost of evaluating atom a now; None = not yet possible
            op = a[0]; b = lambda x: (not is_var(x)) or x in env
            if op == "sameverse": return 3 if b(a[1]) else None
            if op == "not":                  # ready when every variable it shares with the atoms still to come is bound; the rest are its own
                later = {x for o in atoms if o is not a for x in flat(o[1:]) if is_var(x)}
                return 0 if not any(is_var(x) and x not in env and x in later for x in flat(a[1:])) else None
            if op == "also" and b(a[1]) and not b(a[2]): return 2      # the learner's hole: every other ending the stem is written with
            if op in (">=", "written", "also", "in", "joined", "once", "alone", "sure", "differs", "known-ending"): return 0 if all(b(x) for x in flat(a[1:])) else None
            if op == "match": return 0 if b(a[1]) else None
            if op == "word": return 0 if b(a[1]) else 6
            if op == "form": return 0 if b(a[1]) else (2 if b(a[2]) else None)
            if op in ("starts", "ends"): return (0 if b(a[2]) else 2) if b(a[1]) else (3 if b(a[2]) else None)
            if op == "ends-left": return (0 if b(a[2]) else 2) if b(a[1]) else None
            if op == "cut-ending": return 0 if b(a[1]) else None
            if op == "inside": return (0 if b(a[2]) else 3) if b(a[1]) else None
            if op in ("part", "stem-part", "inner-part", "front-part"): return 1 if b(a[1]) else 6
            if op == "row": return 0 if b(a[1]) else (4 if all(not is_var(v[1]) for v in a[2:]) else None)
            if op in ("next", "within"): return 1 if b(a[1]) or b(a[2]) else None
            if op == "tie": return 1 if b(a[1]) or b(a[2]) else 5
            if op == "link": return 1 if b(a[1]) else 5
            if op == "dropped": return 1 if b(a[1]) else 5
            if op in ("src", "hangs", "free"): return 1 if b(a[1]) else None
            if op == "verse": return 2 if b(a[1]) else None
            raise ValueError(a)
        def flat(xs):
            for x in xs:
                if isinstance(x, list): yield from flat(x)
                else: yield x
        def free_needed(a): return [a[1]] if a[0] in ("row", "tie", "link", "dropped", "joined", "form", "starts", "ends", "verse") else list(flat(a[1:]))
        # which atom comes next depends only on the atoms and on WHICH variables are bound: remembered (the atoms are kept with the answer, so that
        # an identity stands for the same atom as long as it is remembered)
        key = (tuple(map(id, atoms)), frozenset(env)); hit = self.order.get(key)
        if hit is None:
            best = None
            for n, a in enumerate(atoms):
                c = ready(a)
                if c is not None and (best is None or c < best[0]): best = (c, n)
            assert best is not None, f"cannot order {atoms}"
            if len(self.order) > 30000: self.order.clear()      # kept small: the answers are cheap to find again, memory is not
            hit = self.order[key] = (best[1], atoms)
        bn = hit[0]
        a = atoms[bn]; rest = atoms[:bn] + atoms[bn + 1:]; op = a[0]
        val = lambda x: env[x] if is_var(x) else x
        if op == "not":
            if next(self.solve(a[1:], env), None) is None: yield from self.solve(rest, env)      # (not A B ...): no way to hold them all
        elif op == "differs":
            if val(a[1]) != val(a[2]): yield from self.solve(rest, env)
        elif op == "sameverse":              # ?b is a word of the verse of ?a (also ?a itself)
            if self._verse_units is None:
                self._verse_units = C.defaultdict(list)
                for i, u in enumerate(t.units): self._verse_units[u[2]].append(i)
            for j in self._verse_units[t.units[env[a[1]]][2]]:
                if a[2] in env and env[a[2]] != j: continue
                yield from self.solve(rest, {**env, a[2]: j})
        elif op == ">=":
            if int(val(a[1])) >= int(val(a[2])): yield from self.solve(rest, env)
        elif op == "written":
            if len(t.by_letters.get(val(a[1]), ())) >= (SET["written_often"] if a[2] == "often" else a[2]): yield from self.solve(rest, env)      # 'often': settings.json
        elif op == "also" and is_var(a[2]) and a[2] not in env:      # the learner's hole: every other ending (within the hole's lengths) the stem is written with
            lo, hi = self.hole_len.get(a[2], (1, 4))
            if getattr(self, "_also", None) is None or self._also_len != (lo, hi):
                self._also = C.defaultdict(set); self._also_len = (lo, hi)
                for w in t.by_letters:
                    for n in range(lo, min(hi, len(w) - self.min_stem) + 1): self._also[w[:-n]].add(w[-n:])
            for q in sorted(self._also.get(val(a[1]), ())):
                if env.get("@ending") != q: yield from self.solve(rest, {**env, a[2]: q})
        elif op == "also":                   # the letters ?s are also written with this ending: (also ?s F)
            if val(a[1]) + self.form_of(val(a[2])) in t.by_letters: yield from self.solve(rest, env)
        elif op == "in":
            if val(a[1]) in self.k.lists[a[2]]: yield from self.solve(rest, env)
        elif op == "sure":                   # the link from ?a to ?g has at least this sureness (a link made by a rule counts as 1)
            if self.tsure.get((val(a[1]), val(a[2])), 1) >= (SET["evidence_link_sureness"] if a[3] == "evidence" else a[3]): yield from self.solve(rest, env)
        elif op == "once":                   # the word's form stands once in its verse
            u = t.units[val(a[1])]
            if self.formcount[u[2], u[1]] == 1: yield from self.solve(rest, env)
        elif op == "alone":                  # the only source word of its dictionary word in the verse that has no link
            g = val(a[1]); d = self.s.w.get(g, {}).get("6"); key = (str(int(g[1:3])), str(int(g[3:6])), str(int(g[6:9])))
            if sum(1 for x in self.s.byverse.get(key, ()) if self.s.w[x].get("6") == d and not self.trev.get(x)) == 1 and not self.trev.get(g): yield from self.solve(rest, env)
        elif op == "joined":
            if t.units[val(a[1])][3]: yield from self.solve(rest, env)
        elif op == "match":
            x = val(a[1]); x = t.units[x][1] if isinstance(x, int) else x
            if self.k.patterns[a[2]].fullmatch(x): yield from self.solve(rest, env)
        elif op == "word":                   # every written word (a generator, for the learner)
            if a[1] in env: yield from self.solve(rest, env)
            else:
                for i in range(len(t.units)): yield from self.solve(rest, {**env, a[1]: i})
        elif op == "form" and is_var(a[2]) and a[2] not in env:      # the learner's hole: the word's form, as letters
            if t.units[env[a[1]]][1]: yield from self.solve(rest, {**env, a[2]: t.units[env[a[1]]][1]})
        elif op in ("starts", "ends") and is_var(a[2]) and a[2] not in env:      # the learner's hole: every beginning / ending within the hole's lengths
            let = t.units[env[a[1]]][1]; lo, hi = self.hole_len.get(a[2], (1, 4))
            for n in range(lo, hi + 1):
                if len(let) - n < self.min_stem: break
                P, st = (let[-n:], let[:-n]) if op == "ends" else (let[:n], let[n:])
                e = {**env, a[2]: P}
                if len(a) > 3:
                    if a[3] in e and e[a[3]] != st: continue
                    e[a[3]] = st
                yield from self.solve(rest, e)
        # inner-part: a piece after the stem that is not the last; front-part: a piece before the stem; both with the piece's own letters
        elif op in ("part", "inner-part", "front-part"):                   # (part ?a ?P ?g KIND): the LAST piece of word ?a, letters ?P, is tied by the part view to a part of that kind of source word ?g
            for i in ([env[a[1]]] if a[1] in env else list(t.parts)):
                let = t.units[i][1]
                for fr, to, k, g, gk, n in t.parts.get(i, ()):
                    if op == "part" and (k != "3" or to != len(let) or fr < 2): continue
                    if op == "inner-part" and (k != "3" or to >= len(let) or fr < 2): continue
                    if op == "front-part" and (k != "2" or fr != 1 or to >= len(let)): continue
                    e = {**env, a[1]: i}; ok = True
                    if not is_var(a[4]) and a[4] in ("mark", "closed", "open"):      # kinds read off the tie: a token of a marked field; a dictionary word of a closed class, of an open one
                        cl = self.s.w.get(g, {}).get("8") if gk in ("word", "stem") else None
                        gk = a[4] if (gk in MARKS if a[4] == "mark" else cl is not None and (a[4] == "closed") == (cl in CLOSED)) else None
                    for var, val in ((a[2], let[fr - 1:to]), (a[3], g), (a[4], gk)):
                        if is_var(var):
                            if var in e and e[var] != val: ok = False; break
                            e[var] = val
                        elif var != val: ok = False; break
                    if ok: yield from self.solve(rest, e)
        elif op == "stem-part":              # (stem-part ?a ?F ?g): what the part view left of word ?a before its pieces, letters ?F, is tied to the stem (or the whole) of source word ?g
            for i in ([env[a[1]]] if a[1] in env else list(t.parts)):
                let = t.units[i][1]
                for fr, to, k, g, gk, n in t.parts.get(i, ()):
                    if k != "0" or fr != 1 or to >= len(let) or to < self.min_stem or gk not in ("stem", "word"): continue
                    e = {**env, a[1]: i}; ok = True
                    for var, val in ((a[2], let[:to]), (a[3], g)):
                        if is_var(var):
                            if var in e and e[var] != val: ok = False; break
                            e[var] = val
                        elif var != val: ok = False; break
                    if ok: yield from self.solve(rest, e)
        elif op == "known-ending":           # (known-ending ?Q (F V)): the letters ?Q are an ending the kit already has a piece line for, with that value
            if getattr(self, "_known", None) is None:
                self._known = set()
                for r in self.k.rules:
                    b0 = r["body"][0] if r.get("body") else None
                    if b0 and b0[0] == "ends" and not is_var(b0[2]):
                        for f, v in r["vals"]: self._known.add((self.form_of(b0[2]), str(f), str(v)))
            if (val(a[1]), str(a[2][0]), str(a[2][1])) in self._known: yield from self.solve(rest, env)
        elif op == "ends-left":              # (ends-left ?a ?P ?s): what is LEFT of word ?a before the endings already cut (rows of lower blocks, one after the other up to the
            i = env[a[1]]; let = t.units[i][1]    # end of the word) ends in the letters ?P; ?s = the letters before them. The row's place is that of ?P.
            for f in self.fronts(i, len(let)):
                left = let[:f - 1]
                if is_var(a[2]) and a[2] not in env: ns = range(1, min(SET["left_ending_max_len"], len(left) - self.min_stem) + 1)
                else: L = self.form_of(val(a[2])); ns = [len(L)] if left.endswith(L) and len(left) - len(L) >= self.min_stem else []
                for n in ns:
                    e = {**env, "@piece": (f - n, f - 1)}
                    if is_var(a[2]) and a[2] not in env: e[a[2]] = left[-n:]
                    if len(a) > 3:
                        if a[3] in e and e[a[3]] != left[:-n]: continue
                        e[a[3]] = left[:-n]
                    yield from self.solve(rest, e)
        elif op == "cut-ending":             # (cut-ending ?P): the kit cuts the letters ?P off the end of some word (a row of a lower block)
            if getattr(self, "_cut_key", "-") != getattr(self, "_block", None):
                self._cut_key = getattr(self, "_block", None); self._cut = set()
                for i, d in self.rows.items():
                    let = t.units[i][1]
                    for (sp, vals) in d:
                        if sp[0] > 1 and sp[1] == len(let) and self.ending_row(vals): self._cut.add(let[sp[0] - 1:])
            if self.form_of(val(a[1])) in self._cut: yield from self.solve(rest, env)
        elif op == "inside":                 # (inside ?a F): the letters F stand in the word after its first letters and before its last one; as a hole: every such stretch
            let = t.units[env[a[1]]][1]; m = self.min_stem
            if is_var(a[2]) and a[2] not in env:
                lo, hi = self.hole_len.get(a[2], (2, 4)); seen_ = set()
                for n in range(lo, hi + 1):
                    for k in range(m, len(let) - n):
                        P = let[k:k + n]
                        if len(a) > 3: yield from self.solve(rest, {**env, a[2]: P, a[3]: let[:k]})      # with the letters before it: every place
                        elif P not in seen_: seen_.add(P); yield from self.solve(rest, {**env, a[2]: P})
            else:
                L = self.form_of(val(a[2])); k = let.find(L, m)
                while 0 <= k < len(let) - len(L):
                    e = dict(env); e.setdefault("@piece", (k + 1, k + len(L)))
                    if len(a) > 3: e[a[3]] = let[:k]
                    yield from self.solve(rest, e)
                    if len(a) <= 3: break
                    k = let.find(L, k + 1)
        elif op == "form":
            L = self.form_of(val(a[2]))
            if a[1] in env:
                if t.units[env[a[1]]][1] == L: yield from self.solve(rest, env)
            else:
                for i in t.by_letters.get(L, ()): yield from self.solve(rest, {**env, a[1]: i})
        elif op in ("starts", "ends"):
            L = self.form_of(val(a[2])); n = len(L)
            cand = [env[a[1]]] if a[1] in env else self.piece(op, L)
            for i in cand:
                let = t.units[i][1]
                if len(let) > n and (let.endswith(L) if op == "ends" else let.startswith(L)):
                    s = let[:-n] if op == "ends" else let[n:]; sp = (len(let) - n + 1, len(let)) if op == "ends" else (1, n)
                    e = {**env, a[1]: i}
                    if len(a) > 3:
                        if a[3] in e and e[a[3]] != s: continue
                        e[a[3]] = s
                    e.setdefault("@piece", sp)
                    yield from self.solve(rest, e)
        elif op == "row":
            spv = next((v[1] for v in a[2:] if v[0] == "at"), None)      # (at ?sp): a row a line made, with its place in the word bound to ?sp
            pairs = [(str(v[0]), v[1] if is_var(v[1]) else str(v[1])) for v in a[2:] if v[0] != "at"]
            if spv is not None:
                for i in ([env[a[1]]] if a[1] in env else sorted(self.rows)):
                    for (sp, vals) in sorted(self.rows.get(i, {})):
                        if sp == (0, 0): continue
                        d = dict(vals); e = {**env, a[1]: i, spv: sp}; ok = True
                        for f, v in pairs:
                            got = d.get(f)
                            if got is None or (not is_var(v) and got != v) or (is_var(v) and v in e and e[v] != got): ok = False; break
                            if is_var(v): e[v] = got
                        if ok: yield from self.solve(rest, e)
                return
            if a[1] in env: cand = [env[a[1]]]
            else: cand = sorted(set.intersection(*[self.idx.get(p, set()) for p in pairs]))
            for i in cand:
                for e in self.has_row(i, pairs, {**env, a[1]: i}): yield from self.solve(rest, e)
        elif op in ("next", "within"):
            n = a[3] if op == "within" else 1
            if a[1] in env:
                i = env[a[1]]
                for j in range(i + 1, min(i + n + 1, len(t.units))):
                    if t.units[j][2] != t.units[i][2]: break
                    if a[2] in env and env[a[2]] != j: continue
                    yield from self.solve(rest, {**env, a[2]: j})
            else:
                j = env[a[2]]
                for i in range(j - 1, max(j - n - 1, -1), -1):
                    if t.units[i][2] != t.units[j][2]: break
                    yield from self.solve(rest, {**env, a[1]: i})
        elif op == "tie":
            if a[1] in env:
                for g in list(self.ties.get(env[a[1]], ())):
                    if a[2] in env and env[a[2]] != g: continue
                    yield from self.solve(rest, {**env, a[2]: g})
            elif a[2] in env:
                for i in list(self.trev.get(env[a[2]], ())): yield from self.solve(rest, {**env, a[1]: i})
            else:
                for i in sorted(self.ties):
                    for g in list(self.ties[i]): yield from self.solve(rest, {**env, a[1]: i, a[2]: g})
        elif op == "dropped":                # the aligner linked ?a to ?g and dropped it (sureness 0)
            for i in ([env[a[1]]] if a[1] in env else sorted(self.drops)):
                for g in self.drops.get(i, ()):
                    if a[2] in env and env[a[2]] != g: continue
                    yield from self.solve(rest, {**env, a[1]: i, a[2]: g})
        elif op == "link":                   # a link row from ?a to ?g that has these fields
            for i in ([env[a[1]]] if a[1] in env else sorted(self.linkrows)):
                for g, fs in list(self.linkrows.get(i, ())):
                    if a[2] in env and env[a[2]] != g: continue
                    if all(fs.get(str(v[0])) == str(v[1]) for v in a[3:]): yield from self.solve(rest, {**env, a[1]: i, a[2]: g})
        elif op == "src":
            w = self.s.w.get(env[a[1]], {}); e = dict(env); ok = True
            for v in a[2:]:
                got = w.get(str(v[0]))
                if v[1] == "none":           # (F none): the source word has no value in this field
                    if got in (None, "", "0"): continue
                    ok = False; break
                if got is None: ok = False; break
                if isinstance(v[1], list):   # (F (in a b c)) or (F (not a b)); a variable stands for its value
                    hit = got in [str(e.get(x, x)) for x in v[1][1:]]
                    if hit != (v[1][0] == "in"): ok = False; break
                elif is_var(v[1]):
                    if v[1] in e and e[v[1]] != got: ok = False; break
                    e[v[1]] = got
                elif got != str(v[1]): ok = False; break
            if ok: yield from self.solve(rest, e)
        elif op == "verse":                  # ?g is a source word of the verse of word ?a
            for g in self.s.byverse.get(t.units[env[a[1]]][2], ()):
                if a[2] in env and env[a[2]] != g: continue
                yield from self.solve(rest, {**env, a[2]: g})
        elif op == "free":                   # no live link of this text goes to the source word
            if not self.trev.get(env[a[1]]): yield from self.solve(rest, env)
        elif op == "hangs":
            h = self.s.w.get(env[a[1]], {}).get("76")
            if h and (a[2] not in env or env[a[2]] == h): yield from self.solve(rest, {**env, a[2]: h})

    def run(self):
        t = self.t; blocks = C.defaultdict(list)
        for r in self.k.rules: blocks[r["block"]].append(r)
        for u, sp, vals, sr, wt in self.k.exceptions:      # rows kept by place: input, seen by every block
            i = t.pos[u]; self.rows[i].setdefault((sp, vals), []).append(("X", wt, 9, sr))
            d = dict(vals); g = d.pop("60", None); self._index(i, d)
            if g:
                self.linkrows[i].append((g, d))
                if g not in self.ties[i]: self.ties[i].append(g); self.trev[g].append(i)
        for b in sorted(blocks):
            made = []; drops = []; self._block = b
            for r in blocks[b]:
                seen = set()
                for env in self.solve(r["body"], {}):
                    i = env[r["var"]]; let = t.units[i][1]
                    if r.get("drop"): drops.append((i, env[r["drop"]], r["id"])); continue
                    at = r["at"]
                    sp = (0, 0) if at is None else (1, len(let)) if at == "whole" else env["@piece"] if at == "piece" else env[at] if isinstance(at, str) else (at[1], at[2])
                    vals = tuple(sorted((f, env[v] if is_var(v) else v) for f, v in r["vals"]))
                    key = (i, sp, vals)
                    if key in seen: continue
                    seen.add(key); made.append((key, (r["id"], r["weight"], r["origin"], r["sure"])))
            for (i, sp, vals), sup in made:      # rows of this block become visible to the next block
                new = (sp, vals) not in self.rows[i]
                self.rows[i].setdefault((sp, vals), []).append(sup)
                if new:
                    d = dict(vals); g = d.pop("60", None); self._index(i, d)
                    if g: self.linkrows[i].append((g, d))
                    if g and g not in self.ties[i]: self.ties[i].append(g); self.trev[g].append(i)
            for i, g, rid in drops:              # links set aside by this block: gone for the blocks above
                if g in self.ties.get(i, ()):
                    self.ties[i].remove(g); self.trev[g].remove(i); self.dropped[i, g] = rid
                    if g not in self.drops[i]: self.drops[i].append(g)      # a rule above may raise it again (relation `dropped`)
                    self.linkrows[i] = [x for x in self.linkrows[i] if x[0] != g]
        self._block = "end"
        return self

    def weight(self, sups):
        assert SET["combine"] == {"within_origin": "max", "across_origins": "noisy-or"}, "the only combination the engine knows"
        by = C.defaultdict(int)
        for _, w, o, _ in sups: by[o] = max(by[o], w)
        p = 1.0
        for w in by.values(): p *= 1 - w / 1000
        return round(1000 * (1 - p))

    def write(self, out):
        """A tree folder in the form of the reference: word rows and link rows as they came in, then the kit's rows."""
        t = self.t; out = Path(out); assert not out.exists(), out; out.mkdir(parents=True)
        head = list(t.head) + [str(x) for x in SET["local_fields"] if str(x) not in t.head]; ix = {h: i for i, h in enumerate(head)}
        pad = lambda r: r + ["0"] * (len(head) - len(r))
        with open(out / "words.tsv", "w", encoding="utf-8") as f:
            f.write("\t".join(head) + "\n")
            for i, (u, let, verse, joined) in enumerate(t.units):
                w = t.word_line[u]; f.write("\t".join(pad(w)) + "\n"); k = int(u)
                for r in list(t.links.get(u, ())) + [t.cells(r) for r in t.dead.get(u, ())]:
                    r = pad(list(r)); rid = self.dropped.get((t.pos[u], r[t.ix["60"]]))
                    if rid and r[t.ix["64"]] != "0": r[ix["64"]] = "0"; r[ix[RID]] = str(rid)      # set aside by a kit line, named in the rule field
                    f.write("\t".join(r) + "\n"); k = max(k, int(r[0]))
                mine = self.rows.get(i, {}); whole = (1, len(let)); held = set()
                said = C.defaultdict(set)      # the specific wins: what a line says of the WHOLE word in these fields holds against a piece of it that says another value
                for (sp, vals), sups in mine.items():
                    if sp == whole:
                        for q, v in vals:
                            if q in SPECIFIC and str(v) != "0": said[q].add(str(v))
                for (sp, vals), sups in mine.items():
                    if sp != whole and sp != (0, 0) and any(q in said and str(v) != "0" and str(v) not in said[q] for q, v in vals): held.add((sp, vals))
                for (sp, vals), sups in sorted(mine.items()):
                    k += 1; x = ["0"] * len(head); wt = self.weight(sups)
                    for q, v in {"1": k, "98": u, "100": sp[0], "101": sp[1], "64": 0 if (sp, vals) in held else max(s[3] for s in sups), "65": 3, "502": wt, RID: sorted(str(s[0]) for s in sups)[0],
                                 "510": int(any(s[2] in (2, 3) for s in sups)), **{q: w[t.ix[q]] for q in ("71", "78", "79", "80", "81")}, **dict(vals)}.items():
                        if q in ix: x[ix[q]] = str(v)
                    f.write("\t".join(x) + "\n")
        with open(out / "forms.tsv", "w", encoding="utf-8") as f:
            f.write("form\tletters\n"); f.write("".join(f"{a}\t{b}\n" for a, b in t.forms.items()))
        return out
