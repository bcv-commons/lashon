# SPDX-License-Identifier: MIT
"""Reader of language kits (`kits/<iso>/`, format `docs/kit-format.md`).

A builder reads a kit through this module; nothing here opens a section a kit marks `skippable` (`greek/`, `associations/`).

    from lashon import kits
    k = kits.load("hin")
    k.repair("verb_complex")            # the repair's entry of repairs.yaml
    k.list_items("helper_verbs")        # frozenset of the list's items
    kits.switches("hin")                # the repairs in the shape of the alignment project's switch configuration

`switches()` exists so that the alignment builder can read a kit in place of its own configuration: it gives, per switch, the
fields that configuration holds (`value`, `measured_on`, the list), and a test compares the two for every kit.
"""
from __future__ import annotations

import functools
import json
import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from lashon.base.config import LASHON_ROOT

FORMATS = ("0.6", "0.7")


def root() -> Path:
    return Path(os.environ.get("LASHON_KITS", LASHON_ROOT / "kits"))


@dataclass(frozen=True)
class Kit:
    iso: str
    path: Path
    meta: dict
    repairs: tuple

    def repair(self, rid: str) -> dict | None:
        return next((r for r in self.repairs if r.get("id") == rid), None)

    def list_items(self, name: str) -> frozenset:
        return frozenset(json.loads((self.path / "lists" / f"{name}.json").read_text(encoding="utf-8"))["list"])

    def measured_on(self, rid: str) -> list[dict]:
        r = self.repair(rid) or {}
        return list(r.get("measured_on") or [])

    def published_as(self, text: str, route: str) -> str:
        """The alignment project's edition for a place (kit.yaml `texts[].published_as`); the text id where none is named."""
        t = next((x for x in self.meta.get("texts") or [] if x.get("id") == text), {})
        return (t.get("published_as") or {}).get(route, text)


def _yaml(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None


@functools.lru_cache(maxsize=None)
def load(iso: str) -> Kit:
    path = root() / iso
    meta = _yaml(path / "kit.yaml")
    if meta is None:
        raise FileNotFoundError(f"kits: no kit for {iso} at {path}")
    if meta.get("kit") != iso or str(meta.get("format")) not in FORMATS:
        raise ValueError(f"kits: {path}/kit.yaml names kit {meta.get('kit')!r}, format {meta.get('format')!r} (read: {FORMATS})")
    reps = (_yaml(path / "repairs.yaml") or {}).get("repairs") or []
    return Kit(iso, path, meta, tuple(reps))


def record(iso: str) -> dict:
    """What a run record names of a kit: its version and format, and the checksum of every file a builder reads from it
    (the files directly in the kit's folder, and each list or table a repair's setting names)."""
    import hashlib
    k = load(iso)
    names = sorted(p.name for p in k.path.iterdir() if p.is_file())
    for r in k.repairs:
        s = r.get("setting") or {}
        names += [s[key] for key in ("list", "table", "model") if isinstance(s.get(key), str) and (k.path / s[key]).is_file()]
    return {"kit": iso, "path": str(k.path), "version": str(k.meta.get("version")), "format": str(k.meta.get("format")),
            "files": {name: hashlib.sha256((k.path / name).read_bytes()).hexdigest() for name in dict.fromkeys(names)}}


def available() -> list[str]:
    r = root()
    return sorted(p.name for p in r.iterdir() if (p / "kit.yaml").exists()) if r.is_dir() else []


# repair id -> how its setting reads in the alignment project's switch configuration
_SWITCH_VALUE = {"verb_complex": lambda s: f"arm {s['arm']}",
                 **{k: (lambda s: s["value"]) for k in ("kind_mismatch", "grammar_words", "verb_article_drop", "shared_target_low",
                                                        "reattach", "trust_score")}}


def switches(iso: str) -> dict:
    """{switch: {"value", "measured_on" (texts), "list" (frozenset), "table" (a word table's data)}} for the kit's repairs the
    alignment builder knows. A repair that was only described (`described_on`, no bar) has no `measured_on`."""
    k = load(iso); out = {}
    for r in k.repairs:
        rid = r.get("id")
        if rid not in _SWITCH_VALUE:
            continue
        s = r.get("setting") or {}
        texts = sorted({k.published_as(m["text"], m.get("route", "")) for m in r.get("measured_on") or []})
        out[rid] = {"value": _SWITCH_VALUE[rid](s), "measured_on": texts,
                    **({"list": k.list_items(Path(s["list"]).stem)} if s.get("list") else {}),
                    **({"table": json.loads((k.path / s["table"]).read_text(encoding="utf-8"))["table"]} if s.get("table") else {})}
    return out
