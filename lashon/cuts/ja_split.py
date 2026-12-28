# SPDX-License-Identifier: MIT
"""Japanese word parts: a bcv-split/0.1 file for a Japanese text, cut by a morphological analyser (2026-12-16).

WHY. The tokenizer (vendor/bibles/bcv_tokenize.py, `_split_unspaced`) has no dictionary on purpose: in Japanese it makes
every Han character a token and keeps each hiragana or katakana run whole. In running text a kana run holds okurigana,
particles and the next words together (`がだれも`, `びることなく`), so an aligner can only take or leave the whole run.

WHAT. Tokens, their positions and the text fingerprints stay as they are. This module writes a split file in the standard
format (cuts/split_format.py): a token that the analysis cuts inside is given as its parts (`がだれも` -> が + だれ + も), and
every other token is one row. The alignment chain aligns the parts and folds the links back to the written tokens.

HOW. Per verse: the analyser cuts the mark-stripped verse into short units (UniDic short units with fugashi + unidic-lite,
or Sudachi mode A). A cut point that falls strictly inside a token divides that token; parts never cross a token, so they
always rebuild it. Han characters are one token each already, so only kana runs (and the rare mixed run) are divided.

Slot of a part, from the analyser's word class of the unit the part starts in: particle (助詞), auxiliary verb (助動詞) and
suffix (接尾辞) -> `suffix`; prefix (接頭辞) -> `prefix`; anything else -> `stem`. The same rule holds for a token that is
exactly one unit: a particle standing alone (`猫 / は / 魚 / を`) is one row with slot `suffix`, as it is inside a longer
run, and only a token of another class stays one `whole` row. (anaf's chain, target_parts.load_parts, reads only tokens of two
or more parts, so there such a token is still aligned whole; the row marks it for any reader of the file.)

What it cannot do: join Han tokens into one word (永 / 遠 stay two tokens). The analyser's units are also written per verse
to units.jsonl (first token, last token, word class, lemma), for a reader that wants to group tokens into words; that file
is not part of bcv-split.

The written form of a token is the token itself: Japanese kana are precomposed after NFC. A verse that still holds a
combining mark after NFC (a stray voicing mark, for example) is kept whole, so the parts always rebuild the written word.

    python -m lashon.cuts.ja_split --usj DIR --tag TEXT --iso jpn --out DIR [--segmenter fugashi|sudachi] [--books MAT,JHN]
    python -m lashon.cuts.split_format check DIR/split --usj DIR

Needs the optional extra `ja` (pip install "lashon[ja]"); Sudachi needs `sudachipy sudachidict-core` instead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata as ud
from collections import Counter
from datetime import date
from pathlib import Path

VERSION = "0.2"
ISOS = ("jpn",)                      # the only language this producer is for
SEGMENTERS = ("fugashi", "sudachi")

# The analysers' word-class names (UniDic and Sudachi share them) -> bcv-split slot.
SUFFIX_POS = ("助詞", "助動詞", "接尾辞")
PREFIX_POS = ("接頭辞",)


def _dist_version(name: str) -> str:
    from importlib.metadata import version
    return version(name)


class Segmenter:
    """Short-unit analysis of a string: [(start, end, pos1, lemma)] covering it in order. `name` names the analyser and its
    dictionary, so a split file says exactly what cut it (another dictionary is another split)."""

    def __init__(self, kind: str = "fugashi"):
        if kind not in SEGMENTERS:
            raise SystemExit(f"[ja_split] segmenter {kind!r}: one of {SEGMENTERS}")
        self.kind = kind
        if kind == "fugashi":
            import fugashi
            import unidic_lite
            dicdir = Path(unidic_lite.DICDIR)
            self._t = fugashi.Tagger(f'-d "{dicdir}" -r "{dicdir / "mecabrc"}"')
            dic_version = (dicdir / "version").read_text(encoding="utf-8").strip()
            self.name = (f"fugashi {_dist_version('fugashi')} + unidic-lite {_dist_version('unidic-lite')} "
                         f"(UniDic {dic_version})")
        else:
            from sudachipy import Dictionary, SplitMode
            self._t = Dictionary(dict="core").create()
            self._mode = SplitMode.A
            self.name = f"SudachiPy {_dist_version('SudachiPy')} + sudachidict-core {_dist_version('sudachidict-core')} (mode A)"

    def _items(self, s: str) -> list[tuple[str, str, str]]:
        if self.kind == "fugashi":
            return [(w.surface, w.feature.pos1 or "", w.feature.lemma or "") for w in self._t(s)]
        return [(m.surface(), m.part_of_speech()[0], m.dictionary_form()) for m in self._t.tokenize(s, self._mode)]

    def units(self, s: str) -> list[tuple[int, int, str, str]]:
        out, at = [], 0
        for surface, pos, lemma in self._items(s):
            if not surface:
                continue
            i = s.find(surface, at)
            if i < 0:                              # the analyser changed the text: give up on this verse
                return []
            out.append((i, i + len(surface), pos, lemma))
            at = i + len(surface)
        return out


def slot_of(pos: str) -> str:
    return "suffix" if pos in SUFFIX_POS else "prefix" if pos in PREFIX_POS else "stem"


def token_offsets(stripped: str, toks: list[str]) -> list[tuple[int, int]] | None:
    """Where each token sits in the mark-stripped verse text (tokens are its letter runs, in order), or None."""
    out, at = [], 0
    for t in toks:
        i = stripped.find(t, at)
        if i < 0:
            return None
        out.append((i, i + len(t)))
        at = i + len(t)
    return out


def split_verse(text: str, seg) -> tuple[list[str], list[list[tuple[str, str]] | None], list]:
    """(tokens, parts per token, units).

    Parts: [(slot, text)] for every token the analysis can speak for: two or more parts where it cuts inside the token, one
    part where the token is exactly one unit of a function class (slot `suffix` or `prefix`). None for a token kept whole
    (a content unit, no analysis, or a verse with a combining mark). Units: the analyser's units as (first token, last token,
    pos1, lemma)."""
    from lashon.base.usj_source import strip_marks, tokenize
    toks = tokenize(text)
    parts: list = [None] * len(toks)
    if any(ud.combining(c) for c in ud.normalize("NFC", text)):
        return toks, parts, []
    s = strip_marks(text)
    offs = token_offsets(s, toks)
    units = seg.units(s) if offs is not None else []
    if not units:
        return toks, parts, []
    cuts = {a for a, _b, _p, _l in units} | {b for _a, b, _p, _l in units}
    for k, (a, b) in enumerate(offs):
        inner = sorted(x for x in cuts if a < x < b)
        if inner:
            bounds = [a, *inner, b]
            parts[k] = [(slot_of(next((p for ua, ub, p, _l in units if ua <= x < ub), "")), s[x:y])
                        for x, y in zip(bounds, bounds[1:])]
            continue
        same = [p for ua, ub, p, _l in units if ua == a and ub == b]
        if same and slot_of(same[0]) != "stem":                # a particle or affix standing alone: marked as inside a run
            parts[k] = [(slot_of(same[0]), s[a:b])]
    tok_units = []
    for ua, ub, pos, lemma in units:
        covered = [k for k, (a, b) in enumerate(offs) if a < ub and ua < b]
        if covered:
            tok_units.append((covered[0], covered[-1], pos, lemma))
    return toks, parts, tok_units


def export(tag: str, iso: str, usj: Path, out: Path, segmenter: str = "fugashi", books: list[str] | None = None,
           text_licence: str = "see the text's licence pointer", seg=None) -> dict:
    """Write OUT/split/words.parquet + OUT/split/_split.json (bcv-split/0.1) and OUT/units.jsonl for the text's USJ books."""
    if iso not in ISOS:
        raise SystemExit(f"[ja_split] --iso {iso}: this producer is for Japanese only ({', '.join(ISOS)})")
    import pyarrow as pa
    import pyarrow.parquet as pq
    from lashon.base.text_fingerprint import book_file_hash
    from lashon.base.usj_source import TOKENIZER_VERSION, read_verse_ranges
    seg = seg or Segmenter(segmenter)
    rows, stats, fps, done = [], Counter(), {}, []
    out = Path(out)
    (out / "split").mkdir(parents=True, exist_ok=True)
    with (out / "units.jsonl").open("w", encoding="utf-8") as uf:
        for f in sorted(Path(usj).glob("*.json")):
            num, _, rest = f.stem.partition("-")
            if not num.isdigit():
                continue
            book = rest[:3]
            if books and book not in books:
                continue
            done.append(book)
            fps[book] = book_file_hash(f)
            for (ch, vs), info in sorted(read_verse_ranges(f).items()):
                toks, parts, units = split_verse(info["text"], seg)
                if units:
                    uf.write(json.dumps({"book": book, "chapter": ch, "verse": vs, "units": units}, ensure_ascii=False) + "\n")
                for i, tok in enumerate(toks):
                    base = dict(book=book, chapter=ch, verse=vs, i=i, token=tok, word=tok)
                    stats["tokens"] += 1
                    ps = parts[i]
                    if not ps:
                        rows.append({**base, "part": 0, "slot": "whole", "text": tok, "p_split": None})
                        continue
                    stats["divided" if len(ps) > 1 else "alone"] += 1
                    for k, (slot, t) in enumerate(ps):
                        stats[slot] += 1
                        rows.append({**base, "part": k, "slot": slot, "text": t,
                                     "p_split": 1.0 if k == 0 else None})
    pq.write_table(pa.Table.from_pylist(rows), out / "split" / "words.parquet")
    sha = hashlib.sha256((out / "split" / "words.parquet").read_bytes()).hexdigest()
    head = {"spec": "bcv-split/0.1", "edition": tag, "tokenizer_version": TOKENIZER_VERSION,
            "source": f"lashon.cuts.ja_split {VERSION}: {seg.name}, {date.today().isoformat()}",
            "basis": "external",
            "numbering": "cut points of the analyser's short units inside each tokenizer token; part = order within the token",
            "segmenter": seg.name, "sha256": sha, "text_licence": text_licence, "books": done, "text_fp": fps,
            "text_fp_version": 1, "date": date.today().isoformat()}
    (out / "split" / "_split.json").write_text(json.dumps(head, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {**dict(stats), "rows": len(rows), "sha256": sha, "segmenter": seg.name}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--usj", type=Path, required=True, help="the text's USJ folder (NN-BOOK.json)")
    ap.add_argument("--tag", required=True, help="the text id, e.g. jpnm")
    ap.add_argument("--iso", required=True, help="must be jpn")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--segmenter", choices=SEGMENTERS, default="fugashi")
    ap.add_argument("--books", default=None, help="only these books (comma-separated)")
    ap.add_argument("--text-licence", default="see the text's licence pointer")
    a = ap.parse_args(argv)
    print(json.dumps(export(a.tag, a.iso, a.usj, a.out, a.segmenter, a.books.split(",") if a.books else None, a.text_licence),
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
