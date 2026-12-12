# SPDX-License-Identifier: MIT
"""Reader of the source project's class table (`source-lexeme-classes`): one row per source lexeme id with its class and function.

The table is geza's (CC BY 4.0, identifiers only). It is pinned here by version, path and checksum; a file whose checksum differs
is refused, so a count always names the table it read. `function` is the rule; a second function is read only where the caller
names it (`second=True`).

    from lashon.base import source_classes as SC
    SC.function_set({"negation"})                 # lexeme ids whose first function is negation, pinned version
"""
from __future__ import annotations

import csv
import functools
import hashlib
import os
from pathlib import Path

from lashon.base.config import GEZA_ROOT

# version -> (folder under geza's datasets/macula/data, sha256 of classes.tsv)
PINS = {
    "0.2": ("source-lexeme-classes-2026-12-12c", "7dfde2a91671bf60326a40091f4d7504778f5be21378f83881235d6160f3172a"),
    "0.3": ("source-lexeme-classes-2026-12-12d", "6b649ad24399e2d43646de9395f6c0202f4b4009a3b7a7c2a88015d560c06fc9"),
}
PINNED = "0.2"          # the version registered for source_classes_v1 (first-function columns are the same in 0.3)


def table_path(version: str = PINNED) -> Path:
    """The pinned file; `LASHON_SOURCE_CLASSES_DIR` names another folder holding the versions' folders."""
    base = os.environ.get("LASHON_SOURCE_CLASSES_DIR")
    return (Path(base) if base else GEZA_ROOT / "datasets" / "macula" / "data") / PINS[version][0] / "classes.tsv"


@functools.lru_cache(maxsize=None)
def load(version: str = PINNED) -> dict[str, dict]:
    """{lexeme id: row} of the pinned table; raises when the file is missing or is not the pinned file."""
    path = table_path(version)
    data = path.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != PINS[version][1]:
        raise ValueError(f"source_classes: {path} has sha256 {got[:12]}, the pin for version {version} is {PINS[version][1][:12]}")
    return {r["lexeme"]: r for r in csv.DictReader(data.decode("utf-8").splitlines(), delimiter="\t")}


def function_set(functions, version: str = PINNED, second: bool = False, side: str | None = None) -> frozenset[str]:
    """Lexeme ids whose function is one of `functions` (the first function; with `second` also the second one).
    `side` keeps one scheme: "hbo" or "grc"."""
    functions = set(functions)
    return frozenset(l for l, r in load(version).items()
                     if (r["function"] in functions or (second and r.get("function_2") in functions))
                     and (side is None or l.startswith(side + ":")))
