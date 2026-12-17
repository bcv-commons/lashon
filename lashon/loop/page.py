# SPDX-License-Identifier: MIT
"""The grammar of a finished run: its rules as lines and as sentences, the kinds of nouns, and how often the right form is chosen."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import forms as F, grammar as Q, invented, model as M, read, rules as R, sights as G


def gather(verses, held, state) -> tuple:
    """({chapter: sights} of the text read, the same of the chapters left out, the kernels)."""
    base = M.Base(verses)
    pairs = list(read.links_of(verses, state, base))
    kernels, out = G.kernels_of(pairs), []
    for some in (pairs, read.links_of(held, state, base)):
        by: dict = {}
        for v, links in some:
            by.setdefault(v["id"].split(":")[0], []).extend(G.in_verse(v, links, kernels))
        out.append(by)
    return out[0], out[1], kernels


def yardstick(inside, outside, kernels) -> dict:
    flat = lambda by: [s for c in sorted(by) for s in by[c]]
    kit = Q.Kit(flat(inside), kernels)
    return {"inside, each fifth from the others": F.within(inside, make=lambda some: Q.Kit(some, kernels)), "left out": F.judge(kit, flat(outside))}, kit.grammar


def sentences(found) -> list:
    """(rule as a line, places, sentence), words of the source told by a form of the language itself."""
    own = lambda m: found.kernels.get(m[0]) and "-" + found.kernels[m[0]] or found.own.get(m[0] + "|s") or found.own.get(m[0] + "|p") or m[0]
    n = [sum(c.values()) for t in found.rules.values() for _, _, c, _ in t]
    return [(R.write(r), k, re.sub(r"[a-z]{3}:\d+", own, R.say(r))) for r, k in zip(Q.lines(found.rules), n)]


def text(found, judged, few: int = 8) -> str:
    out = ["How often the right form is chosen"]
    for title, table in judged.items():
        out.append(f"  {title}")
        for place, t in table.items():
            if t.get("places"):
                out.append(f"    {place:21} {t['places']:5} places  " + "  ".join(f"{w} {t.get(w, 0) / t['places']:.0%}" for w in F.WAYS))
    out += ["", "Rules (a later one wins; the number: places in the text read)"] + [f"  {k:5}  {said}" for _, k, said in sentences(found)]
    out += ["", "Kinds of nouns"]
    for s, kinds in sorted(found.kinds.names.items()):
        for k in kinds:
            them = sorted((-sum(found.kinds.at[h].values()), found.own[h]) for h, v in found.kinds.of.items() if v == k and h[-1] == s and h in found.own and found.kinds.at.get(h))
            out.append(f"  {k} ({'one' if s == 's' else 'many'}): " + ", ".join(w for _, w in them[:12]))
    return "\n".join(out) + "\n"


def write(folder, verses, held, state) -> str:
    """grammar.txt (to read), grammar.rules (the lines), forms.json (the yardstick, with the mixed-up twin beside)."""
    inside, outside, kernels = gather(verses, held, state)
    judged, found = yardstick(inside, outside, kernels)
    twin, _, names = gather(invented.mixed(verses, 1), [], state)
    folder, page = Path(folder), text(found, judged)
    mixed = Q.Found([s for c in sorted(twin) for s in twin[c]], names)
    judged["mixed up"] = {"places": sum(p in F.PLACES for c in twin.values() for _, p, _, _ in c), "kinds": sum(map(len, mixed.kinds.names.values())), "rules": {p: max(0, len(t) - 1) for p, t in mixed.rules.items()}}
    page += f"\nMixed-up text: {judged['mixed up']}\n"
    (folder / "grammar.txt").write_text(page, encoding="utf-8")
    (folder / "grammar.rules").write_text("\n".join(line for line, _, _ in sentences(found)) + "\n", encoding="utf-8")
    (folder / "forms.json").write_text(json.dumps(judged, indent=1), encoding="utf-8")
    return page
