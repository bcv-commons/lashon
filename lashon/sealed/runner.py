# SPDX-License-Identifier: MIT
"""The sealed runner.

Sealed material is material a check depends on staying unread: a rule table nobody here has opened, the unread part of
a reference. It is opened only through this runner, by a program that was frozen and registered beforehand, and only
counts come out.

What the runner enforces:

- a run needs a REGISTRATION made beforehand: the program's files and the inputs, each with its sha256, the layout of
  the one table that may be shown, and the folder the results go to;
- a registration needs the plan reader's pass and the owner's green light, both named in it;
- a program file or an input whose checksum differs from the registration is refused;
- ONE run per registration: the opening is logged before the program starts, so a failed run has used the
  registration up, and a new one is needed;
- everything the program writes or prints goes into the sealed result folder; the screen gets only the registered
  table, with every cell under 5 shown as "<5", or the word "failed" with one of the registered error classes;
- every registration, opening and closing is a line in an append-only log, each line carrying the checksum of the
  line before it, so a changed or removed line shows.

What it does NOT enforce: the same account holds the sealed folder and this program, so the seal is a freeze and a
log, not a lock. A registered program could still open a file it was not given, or write outside its result folder.
That is why the program is frozen by checksum and read by the plan reader before the run, and why the log is checked
against the registrations after it.

Layout under the ledger folder:  sealed/registrations/<id>.json   sealed/log.jsonl
Command:  python -m lashon.sealed register REGISTRATION.json | run ID | log
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SCHEMA = "lashon-sealed-registration/1"
FLOOR = 5                      # a cell under this is not shown
ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
RUNNER_CLASSES = ("program_error", "no_table", "table_layout", "timeout")


class Refused(Exception):
    """The runner refuses; nothing was opened."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- the log

def _log_path(ledger: Path) -> Path:
    return ledger / "sealed" / "log.jsonl"


def read_log(ledger: Path) -> list[dict]:
    """The log's events. Raises Refused if a line was changed or removed (the chain of checksums breaks)."""
    path = _log_path(ledger)
    if not path.exists():
        return []
    events, previous = [], ""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        event = json.loads(line)
        if event.get("previous") != previous:
            raise Refused(f"the sealed log is broken at line {number}")
        previous = hashlib.sha256(line.encode("utf-8")).hexdigest()
        events.append(event)
    return events


def _append(ledger: Path, event: dict) -> None:
    path = _log_path(ledger)
    path.parent.mkdir(parents=True, exist_ok=True)
    read_log(ledger)                                   # refuse to extend a broken log
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    previous = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest() if lines else ""
    line = json.dumps({"time": _now(), **event, "previous": previous}, sort_keys=True, ensure_ascii=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------- registrations

def check_registration(reg: dict) -> None:
    """The registration's form. Raises Refused with the first fault."""
    def need(condition, message):
        if not condition:
            raise Refused(f"registration: {message}")

    need(reg.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    need(isinstance(reg.get("id"), str) and ID.match(reg["id"]), "id: lower-case letters, digits, . _ -")
    for field in ("question", "plan", "reader_pass", "owner_green_light"):
        need(isinstance(reg.get(field), str) and reg[field].strip(), f"{field} is missing")
    program = reg.get("program") or {}
    files = program.get("files") or []
    need(files and all(isinstance(f.get("path"), str) and re.fullmatch(r"[0-9a-f]{64}", f.get("sha256", "")) for f in files),
         "program.files: each needs path and sha256")
    need(program.get("entry") in [f["path"] for f in files], "program.entry must be one of program.files")
    need(isinstance(program.get("args", []), list), "program.args must be a list")
    inputs = reg.get("inputs") or []
    need(all(isinstance(i.get("name"), str) and isinstance(i.get("path"), str)
             and re.fullmatch(r"[0-9a-f]{64}", i.get("sha256", "")) for i in inputs), "inputs: each needs name, path and sha256")
    need(len({i["name"] for i in inputs}) == len(inputs), "inputs: names must differ")
    need(isinstance(reg.get("result_folder"), str) and reg["result_folder"], "result_folder is missing")
    table = reg.get("table") or {}
    for field in ("rows", "columns"):
        labels = table.get(field)
        need(isinstance(labels, list) and labels and all(isinstance(x, str) for x in labels) and len(set(labels)) == len(labels),
             f"table.{field}: a list of different labels")
    need(all(isinstance(c, str) for c in reg.get("error_classes", [])), "error_classes must be words")
    names = {i["name"] for i in inputs}
    for arg in program.get("args", []):
        need(isinstance(arg, str), "program.args must be strings")
        for name in re.findall(r"\{input:([^}]*)\}", arg):
            need(name in names, f"program.args names an input that is not registered: {name}")


def register(ledger: Path, registration_file: Path) -> str:
    """Enter a registration in the ledger. Returns its id. Refuses an id that exists."""
    text = Path(registration_file).read_text(encoding="utf-8")
    reg = json.loads(text)
    check_registration(reg)
    target = ledger / "sealed" / "registrations" / f"{reg['id']}.json"
    if target.exists():
        raise Refused(f"a registration with this id exists: {reg['id']}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _append(ledger, {"event": "registered", "id": reg["id"], "registration_sha256": sha256(target),
                     "question": reg["question"], "plan": reg["plan"]})
    return reg["id"]


# ---------------------------------------------------------------- the table

def check_table(reg: dict, table) -> dict[str, dict[str, int]]:
    """The program's table against the registered layout: the same rows and columns, whole numbers >= 0, nothing else."""
    rows, columns = reg["table"]["rows"], reg["table"]["columns"]
    if not isinstance(table, dict) or set(table) != set(rows):
        raise ValueError("rows differ from the registration")
    for row in rows:
        cells = table[row]
        if not isinstance(cells, dict) or set(cells) != set(columns):
            raise ValueError("columns differ from the registration")
        for value in cells.values():
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("a cell is not a whole number")
    return {row: {column: table[row][column] for column in columns} for row in rows}


def shown(reg: dict, table: dict[str, dict[str, int]]) -> list[list[str]]:
    """The table as it may be shown: registered order, every cell under FLOOR as "<5"."""
    columns = reg["table"]["columns"]
    out = [[""] + columns]
    for row in reg["table"]["rows"]:
        out.append([row] + [str(v) if v >= FLOOR else f"<{FLOOR}" for v in (table[row][c] for c in columns)])
    return out


def _format(lines: list[list[str]]) -> str:
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(cell.ljust(widths[i]) if i == 0 else cell.rjust(widths[i]) for i, cell in enumerate(line)).rstrip()
                     for line in lines)


# ---------------------------------------------------------------- the run

def run(ledger: Path, run_id: str, root: Path, timeout: float | None = None) -> tuple[bool, str]:
    """Run a registered program once. Returns (done, text to show): the registered table, or "failed: <class>"."""
    ledger, root = Path(ledger), Path(root)
    reg_path = ledger / "sealed" / "registrations" / f"{run_id}.json"
    if not ID.match(run_id) or not reg_path.exists():
        raise Refused(f"no registration: {run_id}")
    events = read_log(ledger)
    registered = [e for e in events if e["event"] == "registered" and e["id"] == run_id]
    if len(registered) != 1 or registered[0]["registration_sha256"] != sha256(reg_path):
        raise Refused("the registration file is not the one that was registered")
    if any(e["event"] == "opening" and e["id"] == run_id for e in events):
        raise Refused("this registration has been used: one run per registration")
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    check_registration(reg)

    def resolve(relative: str) -> Path:
        return (root / relative).resolve()

    for kind, items in (("program file", reg["program"]["files"]), ("input", reg["inputs"])):
        for item in items:
            path = resolve(item["path"])
            if not path.is_file():
                raise Refused(f"{kind} is missing: {item['path']}")
            if sha256(path) != item["sha256"]:
                raise Refused(f"{kind} differs from the registration: {item['path']}")
    out = resolve(reg["result_folder"])
    if out.exists():
        raise Refused(f"the result folder exists: {reg['result_folder']}")

    # the opening is logged before anything is opened: a failed run has used the registration up
    _append(ledger, {"event": "opening", "id": run_id, "registration_sha256": registered[0]["registration_sha256"]})
    out.mkdir(parents=True)
    inputs = {i["name"]: str(resolve(i["path"])) for i in reg["inputs"]}
    args = [re.sub(r"\{input:([^}]*)\}", lambda m: inputs[m.group(1)], a).replace("{out}", str(out))
            for a in reg["program"].get("args", [])]
    command = [sys.executable, "-I", str(resolve(reg["program"]["entry"]))] + args
    error = None
    with open(out / "stdout.txt", "wb") as so, open(out / "stderr.txt", "wb") as se:
        try:
            code = subprocess.run(command, cwd=out, stdin=subprocess.DEVNULL, stdout=so, stderr=se, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code, error = None, "timeout"
    table = None
    if error is None and code != 0:
        # the program may name its error with one of the registered words; anything else is "program_error"
        named = (out / "error_class.txt").read_text(encoding="utf-8").strip() if (out / "error_class.txt").is_file() else ""
        error = named if named in reg.get("error_classes", []) else "program_error"
    if error is None:
        try:
            table = check_table(reg, json.loads((out / "table.json").read_text(encoding="utf-8")))
        except FileNotFoundError:
            error = "no_table"
        except (ValueError, TypeError):
            error = "table_layout"
    results = {str(p.relative_to(out)): sha256(p) for p in sorted(out.rglob("*")) if p.is_file()}
    lines = shown(reg, table) if table is not None else None
    _append(ledger, {"event": "closed", "id": run_id, "status": "done" if error is None else "failed",
                     "error_class": error, "shown": lines, "result_files": results})
    for path in sorted(out.rglob("*"), reverse=True):
        path.chmod(0o555 if path.is_dir() else 0o444)
    out.chmod(0o555)
    return (True, _format(lines)) if error is None else (False, f"failed: {error}")


def main(argv=None) -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="python -m lashon.sealed", description="The sealed runner.")
    parser.add_argument("--ledger", default="local/ledger", help="the ledger folder (default: local/ledger)")
    parser.add_argument("--root", default=".", help="the folder that registered paths are relative to (default: here)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("register", help="enter a registration").add_argument("registration")
    one = sub.add_parser("run", help="run a registered program, once")
    one.add_argument("id")
    one.add_argument("--timeout", type=float, default=None, help="seconds")
    sub.add_parser("log", help="list the log's events and check its chain")
    args = parser.parse_args(argv)
    ledger = Path(args.ledger)
    try:
        if args.command == "register":
            print("registered:", register(ledger, Path(args.registration)))
        elif args.command == "run":
            done, text = run(ledger, args.id, Path(args.root), args.timeout)
            print(text)
            return 0 if done else 1
        else:
            for e in read_log(ledger):
                print(e["time"], e["event"], e["id"], e.get("status") or "", e.get("error_class") or "")
    except Refused as refusal:
        print("refused:", refusal, file=sys.stderr)
        return 2
    return 0
