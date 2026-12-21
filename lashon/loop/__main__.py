# SPDX-License-Identifier: MIT
"""python -m lashon.loop run CONFIG.yaml        the loop on one language, its twin, and the measurements; started again, it goes on
python -m lashon.loop test FOLDER [HOW MANY [FIRST SEED]]      the same on invented languages whose kit is known
python -m lashon.loop account CONFIG.yaml    what every letter of the text is, where every source word went, which clauses are closed
python -m lashon.loop pieces CONFIG.yaml     words written onto another word: which the kit has, which it has not, and why (why.py)
python -m lashon.loop grammar CONFIG.yaml    the grammar found in a finished run, and how often it chooses the right form"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

from . import first as F, invented, model as M, page, read, run as R


def twin_and_true(name, verses, held, folder, settings, say, first=None, lemmas=None, sister=None, guesses=None, habits=None, alike=None):
    """Every start on the true text and one on mixed-up verses; the kits measured on text they have not read."""
    base, out = M.Base(verses), {}
    jobs = [(f"start {s}", verses, held, s) for s in range(settings.get("starts", 1))] + ([("mixed up", invented.mixed(verses), invented.mixed(held), 0)] if settings.get("twin", True) else [])
    for title, data, unread, seed in jobs:
        own = {k: v for k, v in settings.items() if k not in ("starts", "twin")}
        r = R.loop(data, Path(folder) / title.replace(" ", "-"), {**own, "seed": seed}, lemmas=lemmas, sister=sister, habits=habits, alike=alike, first=first(data, Path(folder) / "first" / title.replace(" ", "-")) if first else None, say=lambda line, t=title: say(f"{name} {t} {line}"))
        out[title] = {"rounds": r["rounds"], "finished": r["done"], "bits": r["length"], "bare": r["bare"], "share of bare": r["length"]["total"] / r["bare"],
                      "unread text": R.fit(unread, r["state"], base, M.occurrences(data)), "unread text, mixed up": R.fit(invented.mixed(unread, 1), r["state"], base, M.occurrences(data)),
                      "answers": read.answers(data, r["state"], base), "rows": sum(map(len, r["state"]["rows"].values())), "source words with rows": len(r["state"]["rows"]), "sure": len(read.sure(r["state"])), "state": r["state"]}
        if guesses:
            reader = R.Reader(data, {**R.SETTINGS, **own}, lemmas, sister, habits, alike)
            wide = R.widen(reader, r["state"], guesses(data, Path(folder) / "first" / title.replace(" ", "-")))
            reader.close()
            out[title] |= {"wide state": wide, "unread text, with guesses": R.fit(unread, wide, base, M.occurrences(data)), "guessed rows": sum(s not in r["state"]["rows"].get(x, {}) for x, t in wide["rows"].items() for s in t)}
    return out


def agreement(results) -> dict:
    """How far the starts end in the same kit: of the source words with a row in both, the share with the same leading stem."""
    lead = [{x: max(t, key=lambda s: (t[s], s)) for x, t in r["state"]["rows"].items()} for k, r in results.items() if k.startswith("start")]
    out = {}
    for a in range(len(lead)):
        for b in range(a + 1, len(lead)):
            both = lead[a].keys() & lead[b].keys()
            out[f"{a} and {b}"] = [sum(lead[a][x] == lead[b][x] for x in both), len(both), len(lead[a].keys() | lead[b].keys())]
    return out


def against(truth, state, verses) -> dict:
    """An invented language's kit against what was planted."""
    seen = collections.Counter(w[M.X] for v in verses for w in v["src"])
    lead = {x: max(t, key=lambda s: (t[s], s)) for x, t in state["rows"].items()}
    often = [x for x, n in seen.items() if n >= 10]
    return {"often seen words": len(often), "found": sum(lead.get(x) == truth["rows"][x] for x in often), "rows": len(lead), "wrong": sum(s != truth["rows"][x] for x, s in lead.items())}


LANGUAGES = {"between": {"of": "between", "order": "SOV"}, "on_owner": {"of": "on_owner", "order": "SVO"}, "on_owned": {"of": "on_owned", "order": "VSO", "person": "end"},
             "order": {"of": "order", "order": "SOV", "owner_first": True}, "no_person": {"of": "between", "order": "SVO", "person": "none"},
             "few_pairs": {"of": "between", "order": "SVO", "owners": .01}}


def test(folder, seeds) -> int:
    Path(folder).mkdir(parents=True)
    rows = []
    for seed in seeds:
        for name, choice in LANGUAGES.items():
            verses, truth = invented.make(seed, **choice)
            cut = len(verses) * 8 // 9
            got = twin_and_true(name, verses[:cut], verses[cut:], Path(folder) / f"{name}-{seed}", {}, lambda line: None)
            one, two = got["start 0"], got["mixed up"]
            person = one["answers"]["person on the verb"]["answer"]
            persons = sum(list(person[c]) == [choice.get("person", "front"), e] for c, e in truth["person"].items() if c in person) if person != read.NOT_YET else 0
            row = {"seed": seed, "language": name, **against(truth, one["state"], verses[:cut]), "of": one["answers"]["of"]["answer"], "side": one["answers"]["of"]["side"], "linkers": one["state"]["linkers"], "true linker": truth["between"],
                   "subject": one["answers"]["order: subject"]["answer"], "object": one["answers"]["order: object"]["answer"], "persons right": persons, "persons said": len(person) if person != read.NOT_YET else 0,
                   "share of bare": round(one["share of bare"], 3), "unread saved": round(one["unread text"]["saved"], 3), "twin: share of bare": round(two["share of bare"], 3), "twin: rows": two["rows"], "twin: sure": two["sure"], "twin: unread saved": round(two["unread text"]["saved"], 3), "twin: of": two["answers"]["of"]["answer"]}
            rows.append(row)
            print(json.dumps(row), flush=True)
    (Path(folder) / "result.json").write_text(json.dumps({"version": R.VERSION, "rows": rows}, indent=1))
    return 0


def real(path) -> int:
    import yaml
    from . import real as T
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    folder = Path(config["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    verses, held = T.load(config, Path(__file__).parent / "real.py")
    print(f"{len(verses)} verses for the loop, {len(held)} left out", flush=True)
    names = T.names(config) if "names" in config.get("first", []) or config.get("names") else None
    start = (lambda data, where: F.state(data, config["first"], lemmas=names, aligner=config.get("aligner"), folder=where)) if config.get("first") else None
    sister = F.sister(config["family"], names or T.names(config)) if config.get("family") else None
    guesses = (lambda data, where: F.state(data, ["split"], lemmas=names, aligner=config["aligner"], folder=where)) if config.get("guess") else None
    meant = F.alike(config["alike"], native=bool(config.get("alike_native"))) if config.get("alike") else None
    if config.get("substitutes"):
        meant = F.directed(meant or {}, config["substitutes"])
    got = twin_and_true(config["name"], verses, held, folder, config.get("settings", {}), lambda line: print(line, flush=True), start, names if config.get("names") else None, sister, guesses, F.habits(config["habits"]) if config.get("habits") else None, meant)
    if config.get("apart"):              # marks set apart (apart.py): the text pays for putting them back, in every start's total
        from . import apart
        wanted = sorted({v["id"].split(":")[0].replace(" ", ".") for v in verses})
        raw = T.text({**config, "apart": None}, wanted)
        cost = apart.price([w for v in verses for w in raw.get(v["id"], [])], set(config["apart"]))
        for r in got.values():
            r["bits"] = {**r["bits"], "marks put back": cost, "total": r["bits"]["total"] + cost}
        print(f"marks set apart: {' '.join(sorted(config['apart']))}; putting them back costs {cost:.0f} bits", flush=True)
    result = {"config": config, "version": R.VERSION, "verses": len(verses), "left out": len(held), "starts agree (same, both, either)": agreement(got), "results": got}
    R.save(folder / "result.json", result)
    print(json.dumps({k: {a: b for a, b in r.items() if a not in ("state", "wide state")} for k, r in got.items()}, ensure_ascii=False, indent=1))
    return 0


def grammar(path) -> int:
    import yaml
    from . import real as T
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    results = json.loads((Path(config["folder"]) / "result.json").read_text(encoding="utf-8"))["results"]
    verses, held = T.load(config, Path(__file__).parent / "real.py")
    print(page.write(config["folder"], *T.with_forms(config, verses, held), results["start 0"]["state"]))
    return 0


def account(path) -> int:
    """The account of a finished run: its own chapters, the chapters left out, and a mixed-up text beside. Written into the run's folder as account.json."""
    import yaml
    from . import account as A, real as T
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    state = json.loads((Path(config["folder"]) / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["state"]
    verses, held = T.load(config, Path(__file__).parent / "real.py")
    base, seen = M.Base(verses), M.occurrences(verses)
    where, lines = Path(config["folder"]) / "account.json", {"read": [], "left out": [], "mixed up": []}
    if where.exists():
        raise SystemExit(f"{where} is there: move it away first")
    own = A.account(verses, state, base, seen, each=lines["read"])
    quiet = set(own["silent lexemes"])
    out = {"read": own, "left out": A.account(held, state, base, seen, quiet=quiet, each=lines["left out"]), "mixed up": A.account(invented.mixed(held, 1), state, base, seen, quiet=quiet, each=lines["mixed up"])}
    R.save(where, out)
    with open(where.with_name("clauses.tsv"), "w", encoding="utf-8") as f:
        f.write("\t".join(("text", "verse", "clause", "closed", *A.FIELDS)) + "\n")
        f.writelines("\t".join(map(str, (name, *line))) + "\n" for name in lines for line in lines[name])
    for name, a in out.items():
        print(f"{name}: letters {a['letters, shares']}  source words {a['source words, shares']}  clauses closed {a['clauses closed']} of {a['clauses']} ({a['clauses closed, share']:.1%})")
    return 0


def pieces(path) -> int:
    """Why each piece that is another source word is in a finished kit or is not (why.py). Written into the run's folder as pieces.json."""
    import yaml
    from . import real as T, why
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    state = json.loads((Path(config["folder"]) / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["state"]
    verses, _ = T.load(config, Path(__file__).parent / "real.py")
    own = {k: v for k, v in config.get("settings", {}).items() if k not in ("starts", "twin")}
    reader = R.Reader(verses, {**R.SETTINGS, **own, "joined": True}, T.names(config) if config.get("names") else None, None, F.habits(config["habits"]) if config.get("habits") else None,
                      F.alike(config["alike"], native=bool(config.get("alike_native"))) if config.get("alike") else None)
    rows = why.pieces(reader, state)
    reader.close()
    R.save(Path(config["folder"]) / "pieces.json", rows)
    for r in rows:
        print("\t".join(str(r[k]) for k in why.FIELDS))
    return 0


def main(argv) -> int:
    if len(argv) == 2 and argv[0] == "pieces":
        return pieces(argv[1])
    if len(argv) == 2 and argv[0] == "account":
        return account(argv[1])
    if len(argv) == 2 and argv[0] == "grammar":
        return grammar(argv[1])
    if len(argv) == 2 and argv[0] == "run":
        return real(argv[1])
    if len(argv) in (2, 3, 4) and argv[0] == "test":
        return test(argv[1], range(int(argv[3] if len(argv) == 4 else 101), int(argv[3] if len(argv) == 4 else 101) + int(argv[2] if len(argv) > 2 else 3)))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
