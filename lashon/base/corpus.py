# SPDX-License-Identifier: MIT
# Moved from anaf (lexeme_aligner.run_pilot, GPL-3.0-or-later) on 2026-12-11 and relicensed MIT by its author.
"""The paired corpus: book lists, and each source verse (or pooled verse range) with its target text and tokens."""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

from lashon.base.hebrew_source import HebToken, HebrewSource
from lashon.base.usj_source import read_verse_ranges, tokenize

_BOOK_FILE_NUM = {"GEN": "01", "EXO": "02", "LEV": "03", "NUM": "04", "DEU": "05",
                  "JOS": "06", "JDG": "07", "RUT": "08", "1SA": "09", "2SA": "10",
                  "1KI": "11", "2KI": "12", "1CH": "13", "2CH": "14", "EZR": "15",
                  "NEH": "16", "EST": "17", "JOB": "18", "PSA": "19", "PRO": "20",
                  "ECC": "21", "SNG": "22", "ISA": "23", "JER": "24", "LAM": "25",
                  "EZK": "26", "DAN": "27", "HOS": "28", "JOL": "29", "AMO": "30",
                  "OBA": "31", "JON": "32", "MIC": "33", "NAM": "34", "HAB": "35",
                  "ZEP": "36", "HAG": "37", "ZEC": "38", "MAL": "39"}
OT_BOOKS = list(_BOOK_FILE_NUM)          # 39 OT (Hebrew spine) — captured before NT is merged in
# NT (Greek spine). Clear-Bible gold attestations are NT/SBLGNT-based, so the gold benchmark
# runs here. Numbering continues the internal sequential scheme (filenames are ours).
_NT_FILE_NUM = {"MAT": "40", "MRK": "41", "LUK": "42", "JHN": "43", "ACT": "44", "ROM": "45",
                "1CO": "46", "2CO": "47", "GAL": "48", "EPH": "49", "PHP": "50", "COL": "51",
                "1TH": "52", "2TH": "53", "1TI": "54", "2TI": "55", "TIT": "56", "PHM": "57",
                "HEB": "58", "JAS": "59", "1PE": "60", "2PE": "61", "1JN": "62", "2JN": "63",
                "3JN": "64", "JUD": "65", "REV": "66"}
NT_BOOKS = list(_NT_FILE_NUM)
_BOOK_FILE_NUM.update(_NT_FILE_NUM)       # full map used for target-USJ filename lookup


@dataclass
class VerseRec:
    book: str
    ch: int
    v: int
    heb: list[HebToken]
    text: str
    toks: list[str] = field(default_factory=list)
    tref: tuple[int, int] | None = None     # (chapter, verse) of the edition's own verse `text` is (the first verse of a range)


def _range_coverage(ranges: dict) -> dict[tuple[int, int], tuple[int, int]]:
    """Expand {(ch, verse_start): {..., verse_end}} into {(ch, v): (verse_start, verse_end)} for
    EVERY v in [verse_start, verse_end] — a lookup on any individual verse tells you which range (if
    any) it belongs to. Mirrors reverse_align_check.py's helper of the same name/shape."""
    coverage: dict[tuple[int, int], tuple[int, int]] = {}
    for (ch, vs), info in ranges.items():
        for v in range(vs, info["verse_end"] + 1):
            coverage[(ch, v)] = (vs, info["verse_end"])
    return coverage


def pooled_verse_groups(book: str, ch: int, heb: HebrewSource, ranges: dict, remap=None):
    """Yield one group per ANCHOR verse in this chapter: (anchor_v, vs, ve, text, members), where
    `members` is [(original_verse, HebToken), ...] in verse order, with each token's `.idx` RENUMBERED
    to its 0-based POSITION within the pooled group.

    Renumbering matters: spine `idx` resets to 0 at the start of EVERY verse (verified against
    lexeme-spine.db directly) — concatenating verses 10-14's tokens naively would give duplicate
    idx values (verse 10's token 0 and verse 11's token 0 would collide), making the alignment
    output's `h_idx` ambiguous. After renumbering, `h_idx` means "position within this pooled
    group" — the same thing it already meant for an ordinary (unpooled) single-verse group, so no
    downstream pair-writing code needs to change, only the source of the groups.

    SINGLE SOURCE OF TRUTH for range-pooling: `build_corpus()` (production alignment) and
    reverse_align_check.py (QA) both call this, so their notion of "which verses are pooled
    together, and what h_idx means" can't drift apart — a bug here always affects (and gets caught
    by) both, not just alignment output."""
    verses = heb.verses(book, ch)
    coverage = _range_coverage(ranges)
    target_verse_of = {v: (remap(book, ch, v)[1:] if remap else (ch, v)) for v in verses}
    emitted_anchors: set[tuple[int, int]] = set()
    for v in verses:
        tc, tv = target_verse_of[v]
        vs, ve = coverage.get((tc, tv), (tv, tv))
        if tv != vs:
            continue   # non-anchor range member — folded into its anchor's group below
        if (tc, vs) in emitted_anchors:
            continue
        emitted_anchors.add((tc, vs))
        info = ranges.get((tc, vs))
        text = info["text"] if info else ""
        members: list[tuple[int, HebToken]] = []
        # M5 fix (2026-09-27): `head_idx` (this token's syntactic head's OWN spine idx, Hebrew/OT
        # only — see hebrew_source.py) is populated BEFORE this renumbering and means "position
        # within the head's OWN VERSE" (spine idx resets to 0 per verse), never "position within
        # this pooled group" — the same ambiguity `tok.idx` itself has before renumbering. Left
        # unfixed, a token's OLD head_idx value can coincidentally collide with some OTHER token's
        # NEW pooled idx (0..N-1 spans every verse in the group, not just this token's own verse),
        # silently pointing `llm_prompt.clause_verb_hint` at the wrong word instead of the intended
        # one or safely finding nothing. Recorded here BEFORE the idx rewrite below, keyed on
        # (this token's own verse, its original idx) -> its new pooled position, then every member's
        # head_idx is remapped through the same table (a head is always in the same source verse as
        # its dependent, per BHSA clause structure) — `None` when the head's original idx isn't in
        # this table at all (should not happen for a genuine intra-verse head, but fails safe rather
        # than guessing if it ever does).
        idx_remap: dict[tuple[int, int], int] = {}
        i = 0
        for v2 in verses:
            tc2, tv2 = target_verse_of[v2]
            if tc2 == tc and vs <= tv2 <= ve:
                for tok in heb.verse_tokens(book, ch, v2):
                    idx_remap[(v2, tok.idx)] = i
                    tok.idx = i
                    i += 1
                    members.append((v2, tok))
        for v2, tok in members:
            if tok.head_idx is not None:
                tok.head_idx = idx_remap.get((v2, tok.head_idx))
        yield v, vs, ve, text, members


def build_corpus(books: list[str], usj_dir: Path, heb: HebrewSource, remap=None) -> list[VerseRec]:
    """`remap`: versification map (spine ref → target scheme ref; the spine's OT is Hebrew-numbered, see
    versification.py) so every target is fetched at the right verse. None → identity (a Hebrew-numbered target).

    Target verse RANGE markers ("3-4", "10-14", ...) pool several source verses' translation into one
    combined block, keyed at the range's FIRST verse (`read_verse_ranges`/`usj_source.py`). Naively
    fetching text per individual source verse (the old behaviour) left every NON-ANCHOR verse in a
    range with empty text — structurally unalignable, not a real translation gap (reverse_align_check.py
    quantified this: ~85% of what looked like "skipped verses" in PKF ind were actually this). Fixed
    via `pooled_verse_groups()`: the anchor verse's VerseRec pools ALL spine tokens from every source
    verse whose (remapped) target falls in [verse_start, verse_end], paired against the range's full
    combined text; non-anchor verses emit no separate rec (their tokens are already in the anchor's)."""
    recs: list[VerseRec] = []
    for book in books:
        usj_path = usj_dir / f"{_BOOK_FILE_NUM[book]}-{book}.json"
        if not usj_path.exists():
            print(f"[pilot] skip {book}: no target USJ at {usj_path}", file=sys.stderr)
            continue
        ranges = read_verse_ranges(usj_path)
        for ch in heb.chapters(book):
            for v, vs, _ve, text, members in pooled_verse_groups(book, ch, heb, ranges, remap):
                toks = [tok for _orig_v, tok in members]
                tch = remap(book, ch, v)[1] if remap else ch
                recs.append(VerseRec(book, ch, v, toks, text, tokenize(text) if text else [], (tch, vs)))
    return recs


ALL_BOOKS = OT_BOOKS + NT_BOOKS


def _book_file(usj_dir: Path, book: str) -> Path:
    """An edition's USJ file for one book (the ingest cache's file naming)."""
    return usj_dir / f"{_BOOK_FILE_NUM[book]}-{book}.json"
