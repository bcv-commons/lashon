# SPDX-License-Identifier: MIT
"""Ask a judge about every verse of a verses file, and build the links file.

  python -m lashon.judge.run ask VERSES OUT_FOLDER --model claude-opus-5-5 --effort low [--workers 2] [--limit N] [--ledger local/ledger]
  python -m lashon.judge.run links VERSES OUT_FOLDER
  python -m lashon.judge.run agree OUT_FOLDER_A OUT_FOLDER_B         counts only

A verses file is JSON: {"material", "tag", "plan", "chapters", "made_up", "verses": [verse, ...]}. A run on anything that is not
marked `made_up` writes its own entry in the ledger before the first request: no entry, no run. Answers are added to
answers.jsonl one by one, so a run that stopped goes on where it was; its settings may not change in between. An answer that
is not complete is asked once more, then counted as not answered. Shows counts, never a word of a text or an answer.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lashon.judge import claude_cli, verse as V

TRIES, FAILURES = 2, 3


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    refs = [v["ref"] for v in d["verses"]]
    if len(set(refs)) != len(refs) or any(not v["parts"] or not v["words"] for v in d["verses"]):
        raise SystemExit("refused: a verse twice, or one without parts or words")
    if not d.get("made_up"):
        named = {r.rsplit(":", 1)[0].replace(" ", ".") for r in refs}
        if not d.get("material") or not d.get("tag") or not named <= set(d.get("chapters") or ()):
            raise SystemExit("refused: the file does not name its material, its tag and every chapter it holds")
    return d


def answers(folder) -> dict:
    """{(ref, side): entry}; a last line cut off by a stop is left out."""
    path, out = Path(folder) / "answers.jsonl", {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        out[e["ref"], e["side"]] = e
    return out


def settings(verses_path, model, effort, client) -> dict:
    return {"judge": V.VERSION, "model": model, "effort": effort, "client": client, "verses_per_request": 1, "verses_sha256": sha(verses_path),
            "system": {s: V.system(s) for s in V.SIDES}, "programs": {n: sha(Path(__file__).with_name(n)) for n in ("verse.py", "claude_cli.py", "run.py")}}


def ask(verses_path, folder, *, model, effort, workers=2, limit=0, ledger=None, asker=claude_cli.ask, client=None) -> dict:
    data, folder = load(verses_path), Path(folder)
    now = settings(verses_path, model, effort, client or claude_cli.version())
    kept = folder / "settings.json"
    if kept.exists():
        if json.loads(kept.read_text(encoding="utf-8")) != now:
            raise SystemExit("refused: this folder was begun with other settings, another program or another verses file")
    elif folder.exists():
        raise SystemExit("refused: the folder exists and holds no settings")
    done = answers(folder)
    todo = [(v, s) for v in data["verses"] for s in V.SIDES if (v["ref"], s) not in done][: limit or None]
    if not data.get("made_up") and todo:
        from lashon.ledger import run as own
        if ledger is None:
            raise SystemExit("refused: a text is read only with a ledger")
        chapters = {v["ref"].rsplit(":", 1)[0].replace(" ", ".") for v, _ in todo}
        own.log_run(ledger, data["material"], data["tag"], __file__, sorted(chapters), by="lashon session (judge/run.py)", plan=data.get("plan"),
                    kind=data.get("kind", "development"), note=f"{len(todo)} requests to the judge {model}, effort {effort}")
    folder.mkdir(parents=True, exist_ok=True)
    if not kept.exists():
        kept.write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
    count, lock, stop = collections.Counter(), threading.Lock(), threading.Event()
    path = folder / "answers.jsonl"
    cut = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
    with open(path, "a", encoding="utf-8") as fh:
        if cut:
            fh.write("\n")

        def one(job):
            v, side = job
            entry = {"ref": v["ref"], "side": side, "answer": None, "tries": 0, "in": 0, "out": 0}
            while entry["answer"] is None and entry["tries"] < TRIES:
                if stop.is_set():
                    return
                try:
                    got = asker(V.system(side), V.state(v), model=model, effort=effort)
                except claude_cli.OtherModel as e:
                    with lock:
                        count["other model"] += 1
                    print("stopped:", e, file=sys.stderr, flush=True)
                    stop.set()
                    return
                except claude_cli.Stopped as e:
                    with lock:
                        count["failed"] += 1
                        if count["failed"] >= FAILURES:
                            stop.set()
                    print("failed:", e, file=sys.stderr, flush=True)
                    return
                entry["tries"] += 1
                entry["in"] += got["in"]
                entry["out"] += got["out"]
                try:
                    entry["answer"] = V.parse(got["text"], side, v)
                except V.Unreadable:
                    with lock:
                        count["unreadable"] += 1
            with lock:
                fh.write(json.dumps(entry) + "\n")
                fh.flush()
                count["asked"] += 1
                count["not answered"] += entry["answer"] is None
                count["tokens in"] += entry["in"]
                count["tokens out"] += entry["out"]
                if count["asked"] % 100 == 0:
                    print(dict(count), flush=True)

        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(one, todo))
    return {**count, "to ask": len(todo), "held": len(answers(folder)), "of": len(data["verses"]) * 2, "stopped": stop.is_set()}


def build(verses_path, folder) -> dict:
    """The links file, once, from a finished run; a verse with one direction unanswered is left out and counted."""
    data, folder = load(verses_path), Path(folder)
    if json.loads((folder / "settings.json").read_text(encoding="utf-8"))["verses_sha256"] != sha(verses_path):
        raise SystemExit("refused: another verses file")
    got = answers(folder)
    if len(got) != 2 * len(data["verses"]):
        raise SystemExit(f"refused: {len(got)} of {2 * len(data['verses'])} requests are there")
    out, count = {}, collections.Counter()
    for v in data["verses"]:
        h, t = (got[v["ref"], s]["answer"] for s in V.SIDES)
        if h is None or t is None:
            count["verses left out, not answered"] += 1
            continue
        out[v["ref"]] = V.links(v, h, t)
        count.update("links " + l[2] for l in out[v["ref"]]["links"])
    with open(folder / "links.json", "x", encoding="utf-8") as fh:
        json.dump({"format": "links [part id, target word number, side both|h|t, p]; h_none [part id]; t_none [word number]", "settings_sha256": sha(folder / "settings.json"),
                   "counts": dict(count), "verses": out}, fh)
    return {"verses": len(out), **count, "links.json": sha(folder / "links.json")}


def agree(a, b) -> dict:
    """How often two judges (or two runs) give the same answer to the same question, per direction; says nothing about who is right."""
    A, B, out = answers(a), answers(b), {}
    for side in V.SIDES:
        c = collections.Counter()
        for key in A.keys() & B.keys():
            x, y = A[key]["answer"], B[key]["answer"]
            if key[1] != side or x is None or y is None:
                continue
            if len(x) != len(y):
                raise SystemExit("refused: the two runs had different verses")
            c["asked"] += len(x)
            c["same"] += sum(p[0] == q[0] for p, q in zip(x, y))
            c["none a"] += sum(p[0] is None for p in x)
            c["none b"] += sum(q[0] is None for q in y)
        out[side] = dict(c)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ask")
    p.add_argument("verses"), p.add_argument("folder"), p.add_argument("--model", required=True), p.add_argument("--effort", required=True)
    p.add_argument("--workers", type=int, default=2), p.add_argument("--limit", type=int, default=0), p.add_argument("--ledger")
    p = sub.add_parser("links")
    p.add_argument("verses"), p.add_argument("folder")
    p = sub.add_parser("agree")
    p.add_argument("a"), p.add_argument("b")
    a = ap.parse_args()
    if a.cmd == "ask":
        got = ask(a.verses, a.folder, model=a.model, effort=a.effort, workers=a.workers, limit=a.limit, ledger=a.ledger)
        print(json.dumps(got))
        sys.exit(1 if got["stopped"] else 0)
    print(json.dumps(build(a.verses, a.folder) if a.cmd == "links" else agree(a.a, a.b)))


if __name__ == "__main__":
    main()
