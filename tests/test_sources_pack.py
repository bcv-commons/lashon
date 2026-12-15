"""The source-feature pack reader (lashon.sources.pack): files placed by revision, fetched and checked by checksum."""
import hashlib
import json

import pytest

from lashon.sources import pack as P

DATA = b"table bytes"
SUM = hashlib.sha256(DATA).hexdigest()
VOCAB = {"routes": ["tanakh", "grc"], "pins": {"clause-scheme": {"version": "v0.5", "revision": "abc12345"}},
         "paths": {
             "clause.kind": {"routes": {
                 "tanakh": {"file": "releases-2026-12-02/clause-scheme-v0.5/data/clauses.parquet", "column": "kind"},
                 "grc": {"file": "lashon-delivery-2026-12/part1-final/grc/clauses.parquet", "column": "kind"}}},
             "clause.rule": {"routes": {
                 "tanakh": {"file": "releases-2026-12-02/clause-scheme-v0.5/data/clauses.parquet", "column": "rule"},
                 "grc": None}}}}


def make(tmp_path, data=DATA, stated=SUM):
    (tmp_path / "vocab.json").write_text(json.dumps(VOCAB), encoding="utf-8")
    (tmp_path / "delivery" / "grc").mkdir(parents=True)
    (tmp_path / "delivery" / "grc" / "clauses.parquet").write_bytes(b"greek")
    asked = []

    def get(url):
        asked.append(url)
        if "/api/" in url:
            return json.dumps([{"path": "data/clauses.parquet", "lfs": {"oid": stated}}]).encode()
        return data
    return P.Pack(tmp_path / "vocab.json", tmp_path / "store", tmp_path / "delivery", get=get), asked


def test_files_are_placed_by_release_and_revision(tmp_path):
    pack, _ = make(tmp_path)
    (one,) = pack.files("tanakh")
    assert (one["repo"], one["revision"], one["path"]) == ("bcv-commons/clause-scheme", "abc12345", "data/clauses.parquet")
    assert one["local"] == tmp_path / "store" / "clause-scheme@abc12345" / "data" / "clauses.parquet"
    assert pack.files("grc")[0]["local"] == tmp_path / "delivery" / "grc" / "clauses.parquet"
    assert pack.column("clause.rule", "grc") is None


def test_fetch_at_the_pinned_revision_then_read_without_the_network(tmp_path):
    pack, asked = make(tmp_path)
    with pytest.raises(P.Refused, match="fetch the route first"):
        pack.local("clause.kind", "tanakh")
    assert len(pack.fetch("tanakh")) == 1 and all("abc12345" in url for url in asked)
    asked.clear()
    file, column = pack.local("clause.rule", "tanakh")
    assert file.read_bytes() == DATA and column == "rule" and not asked
    assert pack.fetch("tanakh") == [] and pack.local("clause.kind", "grc")[0].read_bytes() == b"greek"


def test_a_fetched_file_that_differs_from_the_stated_checksum_is_refused(tmp_path):
    pack, _ = make(tmp_path, stated="0" * 64)
    with pytest.raises(P.Refused, match="stated"):
        pack.fetch("tanakh")
    assert not (tmp_path / "store").exists()


def test_a_store_file_changed_afterwards_is_refused(tmp_path):
    pack, _ = make(tmp_path)
    pack.fetch("tanakh")
    pack.files("tanakh")[0]["local"].write_bytes(b"edited")
    with pytest.raises(P.Refused, match="does not match"):
        pack.local("clause.kind", "tanakh")
