"""What a reference tree says per written word, for the extractor and the comparison (never used by the engine itself)."""
import sys, os
import collections as C

import csv
from . import engine
SOFT = tuple(str(x) for x in engine.SET["soft_fields"])   # place code and 'whose person': not asked of a link row that carries the same value
KINDS = [r for r in csv.reader(open(engine.DATA / "row_kinds.tsv", encoding="utf-8"), delimiter="\t")][1:]   # ordered: the first that fits says what a row is about

class Ref:
    def __init__(self, text, source=None):
        t = self.t = text; ix = t.ix; vf = t.value_fields
        self.own = [set() for _ in t.units]; self.allv = [C.defaultdict(set) for _ in t.units]; self.linkfs = [t.link_fields(i) for i in range(len(t.units))]
        if source is not None:                   # a link says its source word's dictionary word too
            for i, (u, _, _, _) in enumerate(t.units):
                for fs, r in zip(self.linkfs[i], t.links.get(u, ())):
                    dw = source.w.get(r[ix["60"]], {}).get("6")
                    if dw and "6" not in fs: fs["6"] = dw
        for i, (u, _, _, _) in enumerate(t.units):       # every link says which source word it goes to
            for fs, r in zip(self.linkfs[i], t.links.get(u, ())): fs["60"] = r[ix["60"]]
        self.tool = {}; self.meta = {}; self.sets = [[frozenset((f, v) for f, v in fs.items() if f not in SOFT) for fs in self.linkfs[i]] for i in range(len(t.units))]
        for i, (u, let, _, _) in enumerate(t.units):
            for fs in self.linkfs[i]:
                for f, v in fs.items(): self.allv[i][f].add(v)
            for r in list(t.own.get(u, ())) + list(t.rlinks.get(u, ())):       # rule-made links are reference rows too, with their source word
                vals = tuple(sorted([(h, r[ix[h]]) for h in vf if r[ix[h]] not in ("0", "")] + ([("60", r[ix["60"]])] if r[ix["60"]] not in ("0", "") else [])))
                sp = (int(r[ix["100"]] or 0), int(r[ix["101"]] or 0))
                self.own[i].add((sp, vals)); self.sets[i].append(frozenset(x for x in vals if x[0] not in SOFT)); self.tool[i, sp, vals] = r[ix["510"]] not in ("0", "") if "510" in ix else False; self.meta[i, sp, vals] = (int(r[ix["64"]] or 0), int(r[ix["502"]] or 0) if "502" in ix else 0)
                for f, v in vals: self.allv[i][f].add(v)

    @staticmethod
    def kind(d):
        """What a row is about. Field 8 is the word's class only on a row that says nothing else of these."""
        for _, f, n, split, notv in KINDS:
            if f in d and d[f] != notv: return (n, d.get(split, "")) if split != "-" else (n,)
        return ("other",) + tuple(sorted(f for f in d if f not in ("60", "8")))

    def cat(self, i, sp, vals):
        if (sp, vals) in self.own[i]: return "own"
        hard = [(f, v) for f, v in vals if f not in SOFT]; h = frozenset(hard)
        if hard and any(h <= x for x in self.sets[i]): return "agree"      # a link, or an own row of another shape, says all of it
        d = dict(vals)
        if "60" in d: return "new"           # a link is no claim about the word's own class: links are judged one by one (bystep)
        k = self.kind(d); skip = ("60",) + SOFT + (() if k == ("class",) else ("8", "6"))
        for x in self.sets[i]:                   # another value on a row of the same kind
            e = dict(x)
            if self.kind(e) == k and any(f in e and e[f] != v for f, v in d.items() if f not in skip): return "conflict"
        return "new"
