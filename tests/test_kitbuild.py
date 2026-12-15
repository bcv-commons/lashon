"""The kit builder's item table (lashon.kitbuild): derived from the verdict records, identical for the kits in hand."""
import json
from pathlib import Path

import pytest

from lashon import kitbuild as K

KITS = Path(__file__).resolve().parents[1] / "kits"
PLACES = [("AAA", "grc"), ("AAA", "tanakh"), ("BBB", "grc")]
ITEM = {"section": "repairs", "file": "repairs.yaml", "item": "r1", "basis": "found", "origin": "here",
        "licence": "CC-BY-4.0", "removable": "switch off", "places": "all",
        "records": [{"evidence": "confirmed", "verdict": "trial_v1", "carried_by": "", "places": [["AAA", "grc"]]}]}


@pytest.mark.parametrize("iso", sorted(p.name for p in KITS.iterdir() if (p / "kit.yaml").exists()))
def test_every_kit_s_item_table_is_what_its_verdict_records_give(iso):
    source = json.loads((KITS / iso / "record" / "verdicts.json").read_text(encoding="utf-8"))
    assert K.table(source, K.kit_places(KITS / iso)) == (KITS / iso / "record" / "items.tsv").read_text(encoding="utf-8")


def test_a_place_without_a_record_is_carried():
    got = K.rows({"schema": K.SCHEMA, "order": "place", "items": [ITEM]}, PLACES)
    assert [(r["text"], r["route"], r["evidence"], r["verdict"]) for r in got] == [
        ("AAA", "grc", "confirmed", "trial_v1"), ("AAA", "tanakh", "carried", ""), ("BBB", "grc", "carried", "")]


def test_order_by_item_keeps_the_item_s_own_places():
    narrow = dict(ITEM, item="r2", places=[["BBB", "grc"], ["AAA", "grc"]], records=[])
    got = K.rows({"schema": K.SCHEMA, "order": "item", "items": [ITEM, narrow]}, PLACES)
    assert [(r["item"], r["text"]) for r in got] == [("r1", "AAA"), ("r1", "AAA"), ("r1", "BBB"), ("r2", "BBB"), ("r2", "AAA")]


def test_refusals():
    with pytest.raises(K.Refused):
        K.rows({"schema": K.SCHEMA, "order": "place", "items": [dict(ITEM, places=[["CCC", "grc"]])]}, PLACES)
    twice = dict(ITEM, records=ITEM["records"] * 2)
    with pytest.raises(K.Refused):
        K.rows({"schema": K.SCHEMA, "order": "place", "items": [twice]}, PLACES)
    with pytest.raises(K.Refused):
        K.rows({"schema": "other", "order": "place", "items": []}, PLACES)


def test_a_table_and_its_source_go_round():
    source = {"schema": K.SCHEMA, "order": "place", "items": [ITEM]}
    assert K.table(K.source_from_table(K.table(source, PLACES), PLACES), PLACES) == K.table(source, PLACES)
