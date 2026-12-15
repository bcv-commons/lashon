# SPDX-License-Identifier: MIT
"""The kit builder, first part: a kit's item table derived from its verdict records.

`kits/<iso>/record/verdicts.json` is the source a person (or a count's verdict record) fills: per item of the kit, what
it is, and its RECORDS: each a level of evidence with the verdict that gave it and the material it was read on, as
(text, route) places. `record/items.tsv`, one row per item and place, is DERIVED from it and never edited by hand:

- a place named in a record gets that record's evidence, verdict and other stated cells;
- every other place the item applies at gets `carried` with no verdict: the item is used there without having been
  measured there (the principle that a repair adopted for a language is used in every edition and route of it);
- the places are the kit's own (kit.yaml `texts`, each with its routes), unless the item names a narrower list.
  Rows are ordered by place and then item (order "place"), or by item and then the item's own places (order "item").

    python -m lashon.kitbuild items <iso> [--kits kits] [--check]     write the table, or only say whether it is current
    python -m lashon.kitbuild source <iso> [--kits kits]              print a verdicts.json made from an existing table

verdicts.json: {"schema": "lashon-kit-verdicts/1", "order": "place" | "item",
  "items": [{"section", "file", "item", "basis", "origin", "licence", "removable", "places": "all" | [[text, route], ...],
             "records": [{"evidence", "verdict", "carried_by", "places": [[text, route], ...], + any column to override}]}]}
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

import yaml

SCHEMA = "lashon-kit-verdicts/1"
COLUMNS = ["section", "file", "item", "text", "route", "evidence", "basis", "origin", "licence", "verdict", "removable",
           "carried_by"]
CONSTANT = ["section", "file", "item", "basis", "origin", "licence", "removable"]


class Refused(Exception):
    pass


def kit_places(kit_folder) -> list[tuple[str, str]]:
    kit = yaml.safe_load((Path(kit_folder) / "kit.yaml").read_text(encoding="utf-8"))
    return [(t["id"], route) for t in kit["texts"] for route in t["routes"]]


def rows(source: dict, places: list[tuple[str, str]]) -> list[dict]:
    """The item table's rows from the verdict records."""
    if source.get("schema") != SCHEMA or source.get("order") not in ("place", "item"):
        raise Refused(f"verdicts.json: schema {SCHEMA} and order place | item")
    known = set(places)
    cells = {}
    for number, item in enumerate(source["items"]):
        applies = places if item["places"] == "all" else [tuple(p) for p in item["places"]]
        if set(applies) - known:
            raise Refused(f"{item['item']}: places outside the kit's texts: {sorted(set(applies) - known)[:3]}")
        measured = {}
        for record in item["records"]:
            for place in map(tuple, record["places"]):
                if place not in applies or place in measured:
                    raise Refused(f"{item['item']}: a record's place is outside the item or named twice: {place}")
                measured[place] = record
        for place in applies:
            record = measured.get(place, {"evidence": "carried", "verdict": "", "carried_by": ""})
            row = {**{c: item[c] for c in CONSTANT}, "text": place[0], "route": place[1],
                   **{c: v for c, v in record.items() if c != "places"}}
            # order "place": the kit's places, then the items; order "item": the items, each in its own places' order
            key = (places.index(place), number) if source["order"] == "place" else (number, applies.index(place))
            cells[key] = {c: row.get(c, "") for c in COLUMNS}
    return [cells[key] for key in sorted(cells)]


def table(source: dict, places) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writeheader()
    writer.writerows(rows(source, places))
    return out.getvalue()


def source_from_table(text: str, places) -> dict:
    """A verdicts.json from an existing item table (used once per kit that was written before the builder)."""
    found = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
    index = {p: i for i, p in enumerate(places)}
    keys = list(dict.fromkeys(tuple(r[c] for c in ("section", "file", "item")) for r in found))
    place_major = found == sorted(found, key=lambda r: (index[(r["text"], r["route"])],
                                                        keys.index(tuple(r[c] for c in ("section", "file", "item")))))
    items = []
    for key in keys:
        mine = [r for r in found if tuple(r[c] for c in ("section", "file", "item")) == key]
        carried = [r for r in mine if r["evidence"] == "carried" and not r["verdict"] and not r["carried_by"]]
        base = carried[0] if carried else mine[0]
        item = {c: base[c] for c in CONSTANT}
        applies = [[r["text"], r["route"]] for r in mine]
        item["places"] = "all" if [tuple(p) for p in applies] == list(places) else applies
        records = {}
        for r in mine:
            if r in carried and all(r[c] == base[c] for c in CONSTANT):
                continue
            cells = {"evidence": r["evidence"], "verdict": r["verdict"], "carried_by": r["carried_by"],
                     **{c: r[c] for c in CONSTANT if r[c] != base[c]}}
            records.setdefault(json.dumps(cells, sort_keys=True), {**cells, "places": []})["places"].append([r["text"], r["route"]])
        item["records"] = list(records.values())
        items.append(item)
    return {"schema": SCHEMA, "order": "place" if place_major else "item", "items": items}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lashon.kitbuild", description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["items", "source"])
    parser.add_argument("iso")
    parser.add_argument("--kits", default="kits")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if the table is not current")
    args = parser.parse_args(argv)
    folder = Path(args.kits) / args.iso
    target = folder / "record" / "items.tsv"
    try:
        places = kit_places(folder)
        if args.command == "source":
            print(json.dumps(source_from_table(target.read_text(encoding="utf-8"), places), ensure_ascii=False, indent=1))
            return 0
        made = table(json.loads((folder / "record" / "verdicts.json").read_text(encoding="utf-8")), places)
    except (Refused, OSError, KeyError, ValueError) as refusal:
        print("refused:", refusal, file=sys.stderr)
        return 2
    current = target.exists() and target.read_text(encoding="utf-8") == made
    if args.check:
        print(f"{target}: {'current' if current else 'NOT current'}")
        return 0 if current else 1
    if not current:
        target.write_text(made, encoding="utf-8")
    print(f"{target}: {'unchanged' if current else 'written'} ({made.count(chr(10)) - 1} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
