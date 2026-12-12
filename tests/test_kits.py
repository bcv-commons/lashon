"""Language kits: the reader, and for every kit the check that it gives what the alignment project's switch configuration holds."""
import json

import pytest

from lashon import kits
from lashon.base.config import ANAF_ROOT


def test_every_kit_loads_and_names_format_0_6():
    assert "hin" in kits.available()
    for iso in kits.available():
        k = kits.load(iso)
        assert k.meta["kit"] == iso and str(k.meta["format"]) == "0.6"
        for r in k.repairs:
            assert r.get("measured_on"), (iso, r.get("id"))


def test_hindi_kit_equals_the_alignment_projects_configuration():
    cfg_file = ANAF_ROOT / "config" / "language_switches.json"
    if not cfg_file.exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    for switch, got in kits.switches("hin").items():
        want = cfg[switch]["hin"]
        assert got["value"] == want["value"], switch
        assert got["measured_on"] == sorted(want["measured_on"]), switch
        if "table" in want:
            table = json.loads((ANAF_ROOT / want["table"]).read_text(encoding="utf-8"))
            assert got["list"] == frozenset(table["aux"]), switch
            assert len(got["list"]) == 26
    # repairs.yaml beyond the switch value: the setting the builder's code fixes, and the places it was measured on
    from lashon.repairs import verb_complex as vcx
    r = kits.load("hin").repair("verb_complex")
    assert r["setting"]["max_tail"] == vcx.MAX_TAIL and r["kind"] == "move"
    assert {(m["text"], m["route"]) for m in r["measured_on"]} == {("HINIRV", "grc"), ("HINIRV", "tanakh")}
    assert "verb_complex_v1" in r["verdict"] and "verb_complex_pooled_v1" in r["verdict"]
    assert set(kits.switches("hin")) == {s for s, langs in cfg.items() if not s.startswith("_") and "hin" in langs}


def test_items_tsv_rows_have_every_column():
    for iso in kits.available():
        rows = (kits.load(iso).path / "record" / "items.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")
        n = len(rows[0].split("\t"))
        assert rows[0].split("\t")[-1] == "carried_by"
        assert all(len(r.split("\t")) == n for r in rows), iso
