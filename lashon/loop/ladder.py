# SPDX-License-Identifier: MIT
"""The loop on a ladder: the same number and the same kinds of change as run.py, but opened step by step (ladder.yaml).

    python -m lashon.loop.ladder test FOLDER ALIGNER [HOW MANY [FIRST SEED]]
    python -m lashon.loop.ladder run CONFIG.yaml

Each step ends when nothing it may propose helps any more. What it found opens the steps named under `again` once more.
Every round writes the state; started again, it goes on.
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import sys
from pathlib import Path

import yaml

from . import anchors as A, invented, model as M, read, run as R

HERE = Path(__file__).parent
SETTINGS = {**R.SETTINGS, "max_rounds": 600, "climb_turns": 2, "anchors": True}
VERSION = hashlib.sha256(b"".join((HERE / n).read_bytes() for n in ("model.py", "run.py", "fast.py", "sounds.py", "rust/src/main.rs", "anchors.py", "ladder.py", "ladder.yaml"))).hexdigest()[:12]


def plan() -> list:
    steps = yaml.safe_load((HERE / "ladder.yaml").read_text(encoding="utf-8"))["steps"]
    ids = [s["id"] for s in steps]
    for n, s in enumerate(steps):
        if any(a not in ids[:n] for a in s.get("again", [])):
            raise ValueError(f"step {s['id']} opens a step that does not come before it")
    return steps


def cell_kind(cell: str) -> str:
    return "verb" if cell[:1] in "123" or cell in ("participle", "infinitive") else "noun" if cell.startswith("n:") else "other"


def propose(kind, reader, now, rng, words, edges, kinds, table) -> list:
    """What run.py proposes, with closed source words taken out of the text first, so that they do not crowd out the open ones."""
    open_ = lambda x: kinds.get(x, "other") in words
    if kind == "anchors":
        out = []
        for x, t in sorted(table.items()):
            for form, n in sorted(t.items(), key=lambda kv: (-kv[1], kv[0]))[:6]:
                if open_(x) and n >= 3 and n >= .1 * sum(t.values()) and form not in now["state"]["rows"].get(x, {}):
                    out.append(("row", x, form, n))
        return out
    if kind in ("rows", "common", "rows again"):
        left = []
        for (n, u, used), v in zip(now["left"], reader.verses):
            shut = [i for i, w in enumerate(v["src"]) if not open_(w[M.X])]
            left.append((n, range(len(v["tgt"])), shut) if kind == "rows again" else (n, u, sorted({*used, *shut})))
        return R.propose_common(reader, now["state"], left) if kind == "common" else R.propose_rows(reader, now["state"], left, False, rng)
    batch = R.propose(kind, reader, now, rng)
    if kind in ("edges", "longer edges"):
        return [b for b in batch if cell_kind(b[1].split("|")[1]) in edges]
    if kind in ("regroup", "drop"):
        return [b for b in batch if open_(b[1])]
    return batch


def climb(verses, kinds, folder, settings=None, *, aligner=None, stop_after=None, say=lambda line: None) -> dict:
    """The whole ladder on one text. Returns the end state, and the state after each step."""
    opts, folder, steps = {**SETTINGS, **(settings or {})}, Path(folder), plan()
    folder.mkdir(parents=True, exist_ok=True)
    text = hashlib.sha256(json.dumps([[v["id"], v["src"], v["tgt"]] for v in verses], ensure_ascii=False).encode()).hexdigest()[:12]
    kept, where = {k: v for k, v in opts.items() if k not in ("workers", "max_rounds", "engine")}, folder / "state.json"
    table = A.forms(verses, A.links(verses, aligner, folder / "aligner")) if opts["anchors"] else {}
    if where.exists():
        at = json.loads(where.read_text(encoding="utf-8"))
        if (at["version"], at["text"], at["settings"]) != (VERSION, text, kept):
            raise SystemExit(f"{folder} was made by another program version, text or setting: take a new folder")
    else:
        at = {"version": VERSION, "text": text, "settings": kept, "round": 0, "queue": [[n, False] for n in range(len(steps))], "turn": 0, "idle": 0, "size": None, "free": opts["climb_turns"], "from": None, "state": None, "steps": []}
    reader, done = R.Reader(verses, opts), 0
    try:
        bare = sum(reader.base.price(w) for v in verses for w in v["tgt"])
        at["state"] = at["state"] or reader.trial(M.empty(), 0)
        now = reader.read(at["state"])
        while at["queue"] and at["round"] < opts["max_rounds"] and (stop_after is None or done < stop_after):
            number, again = at["queue"][0]
            step, reach = steps[number], max([number, *(s["step"] for s in at["steps"])])
            words = {k for s in steps[:reach + 1] for k in s["words"]} if not again else set(step["words"]) or {k for s in steps[:number + 1] for k in s["words"]}
            edges = {k for s in steps[:reach + 1] for k in s.get("edges", [])}
            may = [k for k in step["may"] if not (k == "anchors" and (again or not table))]
            if at["from"] is None:
                at["from"], at["size"] = {"state": at["state"], "total": now["length"]["total"]}, {k: opts["batch"] for k in may}
                at["free"] = 0 if again else opts["climb_turns"] * len(may)
            kind, before = may[at["turn"] % len(may)], now["length"]["total"]
            batch = propose(kind, reader, now, random.Random(f"{opts['seed']} {at['round']}"), words, edges, kinds, table)[:at["size"][kind]]
            free, keep, new = at["free"] > 0, False, None
            if batch:
                new = reader.settle(R.changed(now["state"], batch), hot=free)
                keep = free and kind != "regroup" or new["length"]["total"] < before - opts["least_gain"] * before
            line = {"round": at["round"], "step": step["id"], "again": again, "kind": kind, "tried": len(batch), "kept": keep, "before": round(before, 1), "after": round(new["length"]["total"], 1) if new else None, "version": VERSION}
            at["free"] = max(0, at["free"] - 1)
            at["turn"] += 1
            if keep:
                now, at["state"], at["idle"] = new, new["state"], 0
                at["size"][kind] = min(opts["batch"], at["size"][kind] * 2)
            elif len(batch) > 40 and not free:
                at["size"][kind] = len(batch) // 4
                at["turn"] -= 1
            else:
                at["idle"] += 1
                at["size"][kind] = opts["batch"]
            if at["idle"] >= len(may) and not at["free"]:
                start, total = at["from"], now["length"]["total"]
                if total > start["total"] and not step.get("provisional"):
                    now, at["state"] = reader.read(start["state"]), start["state"]
                sure = [x for x in read.sure(at["state"]) if kinds.get(x, "other") in (step["words"] or words)]
                better = now["length"]["total"] < start["total"] - opts["least_gain"] * start["total"]
                at["steps"].append({"step": number, "id": step["id"], "again": again, "round": at["round"], "before": start["total"], "total": now["length"]["total"], "sure": len(sure),
                                    "answer": ("more found" if better else "nothing new") if again else "found" if len(sure) >= step["needs"] and (better or step.get("provisional")) else read.NOT_YET, "state": at["state"]})
                at["queue"].pop(0)
                if better and not again:
                    at["queue"] = [[steps.index(s), True] for s in steps if s["id"] in step.get("again", [])] + at["queue"]
                at["from"], at["turn"], at["idle"] = None, 0, 0
                line["step ends"] = at["steps"][-1]["answer"]
            at["round"] += 1
            done += 1
            R.save(where, at)
            with open(folder / "rounds.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
            say(json.dumps(line))
        if not at["queue"] and now["length"]["total"] >= bare:
            now = reader.read(reader.trial(M.empty(), 0))       # nothing found that pays
        return {"state": now["state"], "length": now["length"], "rounds": at["round"], "done": not at["queue"], "bare": bare, "steps": at["steps"]}
    finally:
        reader.close()


def report(r, data, unread, base, kinds, table) -> dict:
    seen = M.occurrences(data)
    out = {"rounds": r["rounds"], "finished": r["done"], "share of bare": r["length"]["total"] / r["bare"], "bits": r["length"], "unread saved": R.fit(unread, r["state"], base, seen)["saved"],
           "unread saved, mixed up": R.fit(invented.mixed(unread, 1), r["state"], base, seen)["saved"], "sure": len(read.sure(r["state"])), "answers": read.answers(data, r["state"], base), "with the aligner": A.witness(table, r["state"], kinds), "steps": []}
    for s in r["steps"]:
        out["steps"].append({k: v for k, v in s.items() if k != "state"} | {"share of bare": s["total"] / r["bare"], "unread saved": R.fit(unread, s["state"], base, seen)["saved"]})
    return out


def invented_kinds(verses) -> dict:
    """Nouns 5 to 24 play the names."""
    of = {"n": "noun", "v": "verb"}
    return {x: "name" if x[0] == "n" and 5 <= int(x[1:]) < 25 else of.get(x[0], "other") for x in M.occurrences(verses)}


def test(folder, aligner, seeds) -> int:
    from .__main__ import LANGUAGES, against
    Path(folder).mkdir(parents=True)
    rows = []
    for seed in seeds:
        for name, choice in LANGUAGES.items():
            verses, truth = invented.make(seed, **choice)
            cut, kinds = len(verses) * 8 // 9, invented_kinds(verses)
            base, where = M.Base(verses[:cut]), Path(folder) / f"{name}-{seed}"
            for title, data, use in (("with anchors", verses[:cut], True), ("without", verses[:cut], False), ("mixed up", invented.mixed(verses[:cut]), True)):
                r = climb(data, kinds, where / title.replace(" ", "-"), {"anchors": use}, aligner=aligner)
                unread = invented.mixed(verses[cut:]) if title == "mixed up" else verses[cut:]
                got = report(r, data, unread, base, kinds, A.forms(data, A.links(data, aligner, where / "witness" / title.replace(" ", "-"))))
                person = got["answers"]["person on the verb"]["answer"]
                said = person if person != read.NOT_YET else {}
                row = {"seed": seed, "language": name, "start": title, "rounds": r["rounds"], **({} if title == "mixed up" else against(truth, r["state"], data)), "sure": got["sure"], "of": got["answers"]["of"]["answer"],
                       "persons right": sum(list(said[c]) == [choice.get("person", "front"), e] for c, e in truth["person"].items() if c in said), "persons said": len(said), "share of bare": round(got["share of bare"], 3), "unread saved": round(got["unread saved"], 3),
                       "steps": [[s["id"] + (" again" if s["again"] else ""), s["answer"], s["sure"], round(s["share of bare"], 3)] for s in got["steps"]]}
                rows.append(row)
                print(json.dumps(row), flush=True)
    (Path(folder) / "result.json").write_text(json.dumps({"version": VERSION, "rows": rows}, indent=1))
    return 0


def real(path) -> int:
    """The ladder on one language: starts with and without the aligner's anchors, the mixed-up twin, all measured on the chapters left out."""
    from . import real as T
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    folder, own = Path(config["folder"]), dict(config.get("settings", {}))
    folder.mkdir(parents=True, exist_ok=True)
    starts = own.pop("starts", 1)
    verses, held = T.load(config, HERE / "real.py")
    kinds, base, twin = T.kinds(config), M.Base(verses), invented.mixed(verses)
    print(f"{len(verses)} verses for the loop, {len(held)} left out", flush=True)
    table = A.forms(verses, A.links(verses, config["aligner"], folder / "witness"))
    jobs = [(f"{title} {s}", verses, held, use, s) for s in range(starts) for title, use in (("with anchors", True), ("without", False))] + [("mixed up", twin, invented.mixed(held), True, 0)]
    out = {}
    for title, data, unread, use, seed in jobs:
        r = climb(data, kinds, folder / title.replace(" ", "-"), {**own, "anchors": use, "seed": seed}, aligner=config["aligner"], say=lambda line, t=title: print(t, line, flush=True))
        out[title] = {**report(r, data, unread, base, kinds, table), "state": r["state"]}
        R.save(folder / "result.json", {"config": config, "version": VERSION, "verses": len(verses), "left out": len(held), "results": out})
        print(title, json.dumps({k: v for k, v in out[title].items() if k not in ("state", "answers")}, ensure_ascii=False), flush=True)
    return 0


def main(argv) -> int:
    if len(argv) == 2 and argv[0] == "run":
        return real(argv[1])
    if len(argv) in (3, 4, 5) and argv[0] == "test":
        many, first = int(argv[3]) if len(argv) > 3 else 1, int(argv[4]) if len(argv) > 4 else 1
        return test(argv[1], argv[2], range(first, first + many))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
