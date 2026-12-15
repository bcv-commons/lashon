# SPDX-License-Identifier: MIT
"""The source-feature pack: which released table holds each source feature, per route, and a local copy of each.

The source-side project delivers a vocabulary file (`vocab.json`): for every feature path (e.g. `clause.kind`) and every
route (tanakh, heb_scg, heb_mod, grc) the release, its revision and the file and column that hold it. This module turns
that into files on disk without reading any neighbour's folder:

- a file of a published release is fetched from its public repository AT THE PINNED REVISION into a store, and its
  checksum is compared with the one the repository states for that revision; a later read checks the store's own list;
- a file that came with the delivery itself (the Greek route's tables) is read from the delivery folder.

    python -m lashon.sources.pack VOCAB_JSON --store DIR --delivery DIR [--route R ...] [--fetch]
        lists each route's files and whether they are in the store; with --fetch, fetches the missing ones
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

HUB = "https://huggingface.co"
OWNER = "bcv-commons"
RELEASE = re.compile(r"^releases-[^/]+/(?P<name>.+?)-v\d[\w.]*?(?:-final)?/(?P<path>.+)$")
DELIVERED = re.compile(r"^lashon-delivery-[^/]+/[^/]+/(?P<path>.+)$")


class Refused(Exception):
    pass


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "lashon-pack"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


class Pack:
    def __init__(self, vocab, store, delivery=None, get=_get):
        self.vocab = json.loads(Path(vocab).read_text(encoding="utf-8"))
        self.store, self.delivery, self.get = Path(store), (Path(delivery) if delivery else None), get

    def routes(self) -> list[str]:
        return list(self.vocab["routes"])

    def column(self, path: str, route: str) -> dict | None:
        """Where a feature path is held on a route: {file, column, ...}, or None where the route does not fill it."""
        entry = (self.vocab["paths"][path].get("routes") or {}).get(route)
        return entry if entry and entry.get("file") else None

    def files(self, route: str) -> list[dict]:
        """The distinct files the route's paths read, each with where it comes from and where it lies locally."""
        out = {}
        for path, spec in self.vocab["paths"].items():
            entry = (spec.get("routes") or {}).get(route)
            if not entry or not entry.get("file") or entry["file"] in out:
                continue
            name = entry["file"]
            released, delivered = RELEASE.match(name), DELIVERED.match(name)
            if released and released["name"] in self.vocab["pins"]:
                revision = self.vocab["pins"][released["name"]]["revision"]
                repo = f"{OWNER}/{released['name']}"
                out[name] = {"file": name, "repo": repo, "revision": revision, "path": released["path"],
                             "local": self.store / f"{released['name']}@{revision}" / released["path"]}
            elif delivered and self.delivery is not None:
                out[name] = {"file": name, "repo": None, "revision": None, "path": delivered["path"],
                             "local": self.delivery / delivered["path"]}
            else:
                raise Refused(f"the vocabulary names a file this reader cannot place: {name}")
        return list(out.values())

    # ------------------------------------------------------------ the store

    def _sums(self) -> dict[str, str]:
        listing = self.store / "SHA256SUMS"
        if not listing.exists():
            return {}
        return {name: digest for digest, name in (line.split("  ", 1) for line in listing.read_text().splitlines() if line)}

    def stated(self, entry: dict) -> str:
        """The checksum the repository states for the file at the pinned revision."""
        folder = entry["path"].rsplit("/", 1)[0] if "/" in entry["path"] else ""
        listing = json.loads(self.get(f"{HUB}/api/datasets/{entry['repo']}/tree/{entry['revision']}/{folder}"))
        for item in listing:
            if item.get("path") == entry["path"] and (item.get("lfs") or {}).get("oid"):
                return item["lfs"]["oid"]
        raise Refused(f"{entry['repo']}@{entry['revision']} states no checksum for {entry['path']}")

    def fetch(self, route: str) -> list[dict]:
        """Fetch the route's released files that the store lacks; every file is checked against the stated checksum."""
        done = []
        for entry in self.files(route):
            if entry["repo"] is None or entry["local"].exists():
                continue
            want = self.stated(entry)
            data = self.get(f"{HUB}/datasets/{entry['repo']}/resolve/{entry['revision']}/{entry['path']}")
            got = hashlib.sha256(data).hexdigest()
            if got != want:
                raise Refused(f"{entry['repo']}@{entry['revision']} {entry['path']}: fetched {got[:12]}, stated {want[:12]}")
            entry["local"].parent.mkdir(parents=True, exist_ok=True)
            entry["local"].write_bytes(data)
            with open(self.store / "SHA256SUMS", "a", encoding="utf-8") as listing:
                listing.write(f"{got}  {entry['local'].relative_to(self.store)}\n")
            done.append(entry)
        return done

    def local(self, path: str, route: str) -> tuple[Path, str]:
        """(file, column) of a feature path on a route, the file checked against the store's list. Fetches nothing."""
        entry = self.column(path, route)
        if entry is None:
            raise Refused(f"{path} is not filled on {route}")
        placed = next(f for f in self.files(route) if f["file"] == entry["file"])
        if not placed["local"].exists():
            raise Refused(f"not in the store: {placed['local']} (fetch the route first)")
        if placed["repo"] is not None:
            listed = self._sums().get(str(placed["local"].relative_to(self.store)))
            if listed is None or sha256(placed["local"]) != listed:
                raise Refused(f"the store's file does not match its listed checksum: {placed['local']}")
        return placed["local"], entry["column"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lashon.sources.pack", description="The source-feature pack's files.")
    parser.add_argument("vocab")
    parser.add_argument("--store", required=True)
    parser.add_argument("--delivery")
    parser.add_argument("--route", action="append")
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args(argv)
    pack = Pack(args.vocab, args.store, args.delivery)
    try:
        for route in args.route or pack.routes():
            fetched = {e["file"] for e in pack.fetch(route)} if args.fetch else set()
            for entry in pack.files(route):
                state = "fetched" if entry["file"] in fetched else "present" if entry["local"].exists() else "MISSING"
                source = f"{entry['repo']}@{entry['revision']}" if entry["repo"] else "delivery"
                print(f"{route:8} {state:8} {source:48} {entry['path']}")
    except (Refused, OSError) as refusal:
        print("refused:", refusal, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
