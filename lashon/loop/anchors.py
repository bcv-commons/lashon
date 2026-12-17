# SPDX-License-Identifier: MIT
"""Eflomal beside the loop: anchors to start from, and a witness to compare with. Its own default settings, whole words; it sees only the loop's verses.

As a witness it counts only for a loop that started without it. Agreement is not proof: both read the same text.
"""
from __future__ import annotations

import collections
import json
import subprocess
from pathlib import Path

from . import model as M

KINDS = ("name", "noun", "verb", "other")


def links(verses, program, folder, runs: int = 3, need=None) -> dict:
    """{(verse number, source place): target place} given by both directions in every run. Kept in `folder`, so that a loop started again has the same ones.
    `need`: a function of a source word that says in how many runs its link has to be there."""
    folder = Path(folder)
    kept = folder / "steady.json"
    if kept.exists():
        return {(n, i): j for n, i, j in json.loads(kept.read_text())}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "s").write_text("".join(" ".join(w[M.X] for w in v["src"]) + "\n" for v in verses), encoding="utf-8")
    (folder / "t").write_text("".join(" ".join(v["tgt"]) + "\n" for v in verses), encoding="utf-8")
    seen: collections.Counter = collections.Counter()
    for k in range(runs):
        one, two = folder / f"{k}.forward", folder / f"{k}.reverse"
        subprocess.run([str(program), "--overwrite", "-m", "3", "-s", str(folder / "s"), "-t", str(folder / "t"), "-f", str(one), "-r", str(two)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        a, b = (p.read_text().split("\n")[:len(verses)] for p in (one, two))
        if len(a) != len(verses) or len(b) != len(verses):
            raise RuntimeError("the aligner gave another number of lines than there are verses")
        for n, (x, y) in enumerate(zip(a, b)):
            for pair in set(x.split()) & set(y.split()):
                i, j = map(int, pair.split("-"))
                seen[n, i, j] += 1
    steady = sorted((n, i, j) for (n, i, j), c in seen.items() if c >= (need(verses[n]["src"][i]) if need else runs))
    per_source, per_target = collections.Counter((n, i) for n, i, _ in steady), collections.Counter((n, j) for n, _, j in steady)
    out = [(n, i, j) for n, i, j in steady if per_source[n, i] == 1 and per_target[n, j] == 1]
    kept.write_text(json.dumps(out))
    return {(n, i): j for n, i, j in out}


def forms(verses, found) -> dict:
    """{source word: {form: links}}"""
    out: dict = collections.defaultdict(collections.Counter)
    for (n, i), j in found.items():
        out[verses[n]["src"][i][M.X]][verses[n]["tgt"][j]] += 1
    return out


def witness(table, state, kinds, least: int = 5, lead: float = .67) -> dict:
    """Per kind of word, where the aligner is steady (one form has `lead` of at least `least` links): how many have a row in the state, and how many the same main form (a stem counts when it is a part of the form of three letters or more)."""
    out = {k: {"steady": 0, "with a row": 0, "same": 0} for k in KINDS}
    for x, t in table.items():
        form, n = max(t.items(), key=lambda kv: (kv[1], kv[0]))
        if sum(t.values()) < least or n < lead * sum(t.values()):
            continue
        row = out[kinds.get(x, "other")]
        row["steady"] += 1
        rows = state["rows"].get(x)
        if rows:
            stem = max(rows, key=lambda s: (rows[s], s))
            row["with a row"] += 1
            row["same"] += stem == form or len(stem) >= 3 and stem in form
    return out
