# SPDX-License-Identifier: MIT
"""The alignment of a language as its kit and the exceptions: what the kit's own reading of the text gives is not written down, only what differs from it.

    python -m lashon.loop.compact pack FULL_FOLDER KIT_FOLDER INDEX_FOLDER OUT_FOLDER ISO EDITION     FULL_FOLDER as written by links.py
    python -m lashon.loop.compact check OUT_FOLDER INDEX_FOLDER                                       the kit reads the text again and the full alignment must come back
OUT_FOLDER holds kit.json (the finished kit), config.yaml, exceptions/<BOOK>_<fp8>.json and compact.json (counts, versions). The exceptions are written as in
part-alignments/0.1, a string for each verse of the index: "unit:span ...". An entry says ALL words of that unit and stands in place of what the kit says about it;
"unit:" with nothing behind it: the kit links this unit and that is wrong. Units not named: the kit is followed. No word of any text is in it.

The fewer exceptions, the more the grammar carries. That alone is no proof of being right (a kit may learn a text by heart, and what it is compared with is a
statistical aligner that errs too), so the count stands beside the size of the kit and beside the same count on text neither has read (capture)."""
from __future__ import annotations

import collections
import hashlib
import json
import shutil
import sys
from pathlib import Path

from . import links as L

FORMAT = "kit+exceptions/0.1"


def entries(said: str) -> dict:
    return dict(e.split(":", 1) for e in said.split())


def pack(full: str, engine: str) -> str:
    a, b = entries(full), entries(engine)
    return " ".join(f"{u}:{a.get(u, '')}" for u in sorted(a.keys() | b.keys(), key=int) if a.get(u) != b.get(u))


def unpack(engine: str, exceptions: str) -> str:
    now = entries(engine) | entries(exceptions)
    return " ".join(f"{u}:{now[u]}" for u in sorted(now, key=int) if now[u])


def capture(full: str, engine: str) -> collections.Counter:
    """Of the units linked in the full alignment or by the kit: how many the kit has the same, differently, not at all, and where it alone has a link."""
    a, b = entries(full), entries(engine)
    return collections.Counter("same" if a.get(u) == b.get(u) else "missing" if u not in b else "extra" if u not in a else "other" for u in a.keys() | b.keys())


def version() -> str:
    """Of the programs that read a text with a kit: another version may read it otherwise, and then the exceptions have to be made again."""
    here, names = Path(__file__).parent, ("model.py", "links.py", "real.py", "persons.py", "glass.py")
    return hashlib.sha256(b"".join((here / n).read_bytes() for n in names)).hexdigest()[:12]


def reading(folder, index_folder) -> dict:
    """{book: {verse: string}}: what the kit says by itself, with no statistics."""
    import yaml
    config = yaml.safe_load((Path(folder) / "config.yaml").read_text(encoding="utf-8"))
    state = json.loads((Path(folder) / "kit.json").read_text(encoding="utf-8"))
    index = {b: json.loads((Path(index_folder) / f"{b}.json").read_text(encoding="utf-8")) for b in config["books"]}
    made, _ = L.build(config, state, {}, index, L.keys_of(config, index_folder))
    return {b: {v: r[0] for v, r in rows.items()} for b, rows in made.items()}


def write(full_folder, kit_folder, index_folder, out, iso, edition) -> dict:
    out, kit_folder, full_folder = Path(out), Path(kit_folder), Path(full_folder)
    if out.exists():
        raise SystemExit(f"{out} is there: take a new folder")
    (out / "exceptions").mkdir(parents=True)
    shutil.copyfile(kit_folder / "config.yaml", out / "config.yaml")
    state = json.loads((kit_folder / "result.json").read_text(encoding="utf-8"))["results"]["start 0"]["state"]
    (out / "kit.json").write_text(json.dumps(state, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    own, files, count = reading(out, index_folder), {}, collections.Counter()
    books = json.loads((full_folder / "manifest.json").read_text(encoding="utf-8"))["languages"][iso]["editions"][edition]["books"]
    for book, name in books.items():
        if book not in own:
            continue            # a book of the Tanakh: not yet in this form
        order = list(json.loads((Path(index_folder) / f"{book}.json").read_text(encoding="utf-8")))
        full = json.loads((full_folder / iso[0] / iso / edition / name).read_text(encoding="utf-8"))
        rows = [pack(f, own[book].get(v, "")) for v, f in zip(order, full)]
        for v, f in zip(order, full):
            if v in own[book]:
                got = capture(f, own[book][v])
                count.update(got)
                count["verses"] += 1
                count["verses the kit has whole"] += set(got) <= {"same"}
        (out / "exceptions" / name).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        files[book] = name
    n = sum(count[k] for k in ("same", "missing", "extra", "other"))
    said = {"format": FORMAT, "language": iso, "edition": edition, "books": files, "reader": version(), "kit bytes": (out / "kit.json").stat().st_size, "full": hashlib.sha256("".join(
        (full_folder / iso[0] / iso / edition / files[b]).read_text(encoding="utf-8") for b in sorted(files)).encode()).hexdigest(), "counts": dict(count), "captured": round(count["same"] / n, 4) if n else None}
    (out / "compact.json").write_text(json.dumps(said, indent=1), encoding="utf-8")
    return said


def check(folder, index_folder) -> bool:
    """True where kit and exceptions give back the very files they were made from."""
    folder = Path(folder)
    said, own, back = json.loads((folder / "compact.json").read_text(encoding="utf-8")), reading(folder, index_folder), []
    for book in sorted(said["books"]):
        order = list(json.loads((Path(index_folder) / f"{book}.json").read_text(encoding="utf-8")))
        back.append(json.dumps([unpack(own[book].get(v, ""), e) for v, e in zip(order, json.loads((folder / "exceptions" / said["books"][book]).read_text(encoding="utf-8")))], ensure_ascii=False))
    return hashlib.sha256("".join(back).encode()).hexdigest() == said["full"]


if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    if what == "pack" and len(rest) == 6:
        print(json.dumps(write(*rest), indent=1))
    elif what == "check" and len(rest) == 2:
        print("the full alignment came back exactly" if check(*rest) else "NOT the same")
    else:
        sys.exit(__doc__)
