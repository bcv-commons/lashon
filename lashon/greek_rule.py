# SPDX-License-Identifier: MIT
"""The check behind `docs/scope.md` principle 8: Greek words have one place.

Shared files (everything under `lashon/` except `lashon/greek/`, the tests except `tests/greek/`, and every kit file outside a
kit's `greek/` section) hold no character of the Greek script and import nothing from `lashon.greek`. What the check cannot see:
a Greek word written in Latin letters (the rule forbids it too; review covers it).

    python -m lashon.greek_rule            every shared file of this repository
    python -m lashon.greek_rule FILE ...   these files (a file that is not a shared file of this repository passes)

Exit status 1 when anything is found. The two exceptions below are fixed: one file keeps two lines it had before the rule
(by checksum, so they cannot change or grow), one file maps a phonetic letter of a target language's spelling.
"""
from __future__ import annotations

import ast
import gzip
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GREEK = re.compile("[\u0370-\u03ff\u1f00-\u1fff]")        # Greek and Coptic, Greek Extended
GREEK_PART = "lashon.greek"
SCANNED = ("lashon", "tests", "kits", "kits-draft")
SKIP_DIRS = {"__pycache__", ".git"}
BINARY = {".parquet", ".db", ".pyc", ".png", ".jpg", ".pdf", ".zip", ".pkl"}

# lines kept from before the rule (2026-12-12): sha256 of the line, first 16 characters. Converting them to identifiers changes
# what a production cut gate reads, so that waits for its own decision; until then they may not change.
PINNED_LINES = {"lashon/cuts/split_gen.py": {"50935ef3488550be", "2f532f364a634f85"}}
# single letters of the Greek block that a target language's spelling uses as phonetic letters
LETTERS = {"lashon/cuts/family_split/nouncut/number.py": {"\u03b2"}}


def _rel(path: Path) -> str | None:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def is_shared(path: Path) -> bool:
    """True for a file the rule covers."""
    rel = _rel(path)
    if rel is None:
        return False
    parts = rel.split("/")
    if parts[0] not in SCANNED or SKIP_DIRS & set(parts) or Path(rel).suffix in BINARY:
        return False
    if parts[:2] in (["lashon", "greek"], ["tests", "greek"]):
        return False
    if parts[0] in ("kits", "kits-draft") and len(parts) > 2 and parts[2] == "greek":
        return False                                     # a kit's Greek section: kits/<iso>/greek/
    return True


def _text(path: Path) -> str | None:
    data = path.read_bytes()
    if path.suffix == ".gz":
        try:
            data = gzip.decompress(data)
        except OSError:
            return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _line_sum(line: str) -> str:
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:16]


def _imports(tree: ast.AST, module: str):
    """(line, name) for every import of the Greek part, and every string that names it (importlib)."""
    pkg = module.split(".")
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = ".".join(pkg[:len(pkg) - node.level] + ([node.module] if node.module else [])) if node.level else (node.module or "")
            names = [base] + [f"{base}.{a.name}" for a in node.names]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"lashon\.greek(\.\w+)*", node.value):
            names = [node.value]                         # a module name handed to importlib
        for n in names:
            if n == GREEK_PART or n.startswith(GREEK_PART + "."):
                yield node.lineno, n


def findings(path: Path) -> list[str]:
    """What breaks the rule in one file; an empty list for a file the rule does not cover."""
    path = Path(path)
    if not is_shared(path) or not path.is_file():
        return []
    rel, text = _rel(path), _text(path)
    if text is None:
        return []
    out = []
    pinned, letters = PINNED_LINES.get(rel, set()), LETTERS.get(rel, set())
    for no, line in enumerate(text.split("\n"), 1):
        found = set(GREEK.findall(line)) - letters
        if found and _line_sum(line) not in pinned:
            out.append(f"{rel}:{no}: Greek script in a shared file ({len(found)} different characters)")
    if path.suffix == ".py" and rel != "lashon/greek_rule.py":
        module = rel[:-3].replace("/", ".")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None
        for no, name in (_imports(tree, module) if tree else ()):
            out.append(f"{rel}:{no}: a shared file imports the Greek part ({name})")
    return out


def shared_files():
    for top in SCANNED:
        for p in sorted((ROOT / top).rglob("*")) if (ROOT / top).is_dir() else ():
            if p.is_file() and is_shared(p):
                yield p


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    out = [m for p in (map(Path, args) if args else shared_files()) for m in findings(p)]
    for m in out:
        print(m, file=sys.stderr)
    if out:
        print("Greek words have one place (docs/scope.md, principle 8): write them under lashon/greek/, a kit's greek/ section, "
              "or use the identifier (grc: id, ending code, meaning code).", file=sys.stderr)
    return 1 if out else 0


if __name__ == "__main__":
    raise SystemExit(main())
