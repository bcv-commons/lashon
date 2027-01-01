# SPDX-License-Identifier: MIT
"""A program's own entry in the ledger, written before it opens a text.

A program that reads a text calls `log_run` first. It takes the program file's checksum, keeps a copy of the file as it
ran (`<ledger>/programs/<sha256, 12 digits>-<name>`, never overwritten), and enters the read with the chapters the run
will open and the program's checksum. If any of this fails the program stops: no entry, no run.
"""
from __future__ import annotations

import datetime
import hashlib
import os
import shutil
import threading
from pathlib import Path

from lashon.ledger.ledger import Ledger


def keep(ledger_folder, program) -> dict:
    """Keep the program file as it is now; returns {"path", "sha256", "kept"}."""
    program = Path(program).resolve()
    digest = hashlib.sha256(program.read_bytes()).hexdigest()
    folder = Path(ledger_folder) / "programs"
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / f"{digest[:12]}-{program.name}"
    if not kept.exists():
        own = kept.with_name(f".{os.getpid()}-{threading.get_ident()}-{kept.name}")      # whole before it gets its name: several runs, or threads of one, may start at once
        shutil.copyfile(program, own)
        own.chmod(0o444)
        os.replace(own, kept)
    if hashlib.sha256(kept.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f"the kept copy differs from the program: {kept}")
    return {"path": str(program), "sha256": digest, "kept": str(kept)}


def log_run(ledger_folder, material: str, question: str, program, chapters, *, by: str, kind: str = "development",
            plan: str | None = None, note: str = "", when: str | None = None) -> dict:
    """Enter this run's read (the chapters it will open) and keep the program. Call before any text is opened."""
    chapters = sorted(set(chapters))
    if not chapters:
        raise RuntimeError("a run names the chapters it opens")
    record = keep(ledger_folder, program)
    Ledger(ledger_folder).add_read(material, question, by, when or datetime.date.today().isoformat(), kind=kind,
                                   chapters=chapters, plan=plan, note=note, program=record)
    return record
