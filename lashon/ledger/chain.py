# SPDX-License-Identifier: MIT
"""An append-only log whose lines are chained by checksum.

One JSON object per line. Each line carries the sha256 of the line before it (`previous`; empty for the first), so a
changed or removed line shows when the log is read. Nothing in a log is ever edited: a correction is a new line.
"""
from __future__ import annotations

import datetime
import fcntl
import hashlib
import json
from pathlib import Path


class Broken(Exception):
    """The log's chain of checksums does not hold."""


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(path: Path) -> list[dict]:
    """The log's events, in order. Raises Broken if a line was changed or removed."""
    path = Path(path)
    if not path.exists():
        return []
    events, previous = [], ""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        event = json.loads(line)
        if event.get("previous") != previous:
            raise Broken(f"the log is broken at line {number}: {path}")
        previous = hashlib.sha256(line.encode("utf-8")).hexdigest()
        events.append(event)
    return events


def append(path: Path, event: dict) -> dict:
    """Add one event; returns it as written. Refuses to extend a broken log."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)           # two programs at once would both continue from the same line; freed when the file is closed
        read(path)
        lines = path.read_text(encoding="utf-8").splitlines()
        previous = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest() if lines else ""
        written = {"time": now(), **event, "previous": previous}
        f.write(json.dumps(written, sort_keys=True, ensure_ascii=True) + "\n")
    return written
