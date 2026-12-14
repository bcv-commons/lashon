# SPDX-License-Identifier: MIT
"""The deal: which chapters a script may choose on, and which it confirms on.

Holding text back is needed only where a script chooses among candidates by their score. There a candidate found on one
half is confirmed on the other half, and both halves are used in turn. This module divides chapters, the same way for
every program that follows the rule, so that two sides never have to exchange a list.

The rule (fixed 2026-12-14; geza divides by the same rule):

- key: ``BOOK.chapter``, the USFM book code and the chapter as a plain integer (``MAT.5``, ``PSA.119``). Chapters of the
  Hebrew Bible are numbered as in the Hebrew source, chapters of the New Testament as in the Greek source, also for a
  Hebrew New Testament.
- hash: sha256 of ``seed|key`` as UTF-8; the first 8 bytes read as a big-endian integer.
- strata: seven groups of books (``STRATA``), because narrative, poetry, letters and Revelation clump differently.
- within a stratum: remove the closed chapters, sort the remaining n chapters by (hash, key), cut by position.
- cuts are cumulative, with R(x) = floor(x + 0.5) and never "round half to even", so the parts always sum to n:
  deal D (a language the method is developed on): A = [0, R(.45 n)), B = [R(.45 n), R(.90 n)),
  reserve 1 = [R(.90 n), R(.95 n)), reserve 2 = the rest;
  deal N (every other language): A = [0, R(.50 n)), B = the rest.
- no minimum per stratum: a part may get no chapter in a small stratum; ``counts`` shows it.

Both deals use one hash order, so deal D's half A lies inside deal N's half A. They are meant for different languages
and are not two independent draws.
"""
from __future__ import annotations

import hashlib
from fractions import Fraction

from lashon.base.refs import BOOK_NUMBERS

SEED = "lashon-split-1"

# (name, first book number, last book number); the numbers are BOOK_NUMBERS' (GEN = 1 ... REV = 66)
STRATA = (
    ("law", 1, 5),
    ("history", 6, 17),
    ("poetry", 18, 22),
    ("prophets", 23, 39),
    ("gospels_acts", 40, 44),
    ("letters", 45, 65),
    ("revelation", 66, 66),
)

# cumulative shares; the last part takes the rest
DEALS = {
    "D": (("A", Fraction(45, 100)), ("B", Fraction(90, 100)), ("reserve1", Fraction(95, 100)), ("reserve2", None)),
    "N": (("A", Fraction(50, 100)), ("B", None)),
}


def key(book: str, chapter: int) -> str:
    """The chapter's key, ``BOOK.chapter``."""
    book = book.upper()
    if book not in BOOK_NUMBERS:
        raise ValueError(f"unknown book code: {book}")
    if isinstance(chapter, bool) or not isinstance(chapter, int) or chapter < 1:
        raise ValueError(f"chapter must be a positive integer: {chapter!r}")
    return f"{book}.{chapter}"


def chapter_hash(chapter_key: str, seed: str = SEED) -> int:
    """sha256 of ``seed|key``, the first 8 bytes as a big-endian integer."""
    return int.from_bytes(hashlib.sha256(f"{seed}|{chapter_key}".encode("utf-8")).digest()[:8], "big")


def stratum(book: str) -> str:
    """The stratum a book belongs to."""
    number = BOOK_NUMBERS[book.upper()]
    for name, first, last in STRATA:
        if first <= number <= last:
            return name
    raise ValueError(f"no stratum for book: {book}")


def _cut(share: Fraction, n: int) -> int:
    """R(share * n) with R(x) = floor(x + 0.5), in exact arithmetic."""
    return (2 * share.numerator * n + share.denominator) // (2 * share.denominator)


def deal(chapters, kind: str, closed=(), seed: str = SEED) -> dict[str, str]:
    """Deal chapters into parts.

    ``chapters``: (book, chapter) pairs, the chapters the text has. ``kind``: "D" or "N". ``closed``: (book, chapter)
    pairs never read by the method; they are removed before the deal and get no part.
    Returns {key: part}, the part being "A", "B", and for deal D also "reserve1" or "reserve2".
    """
    if kind not in DEALS:
        raise ValueError(f"unknown deal: {kind!r}")
    closed_keys = {key(b, c) for b, c in closed}
    by_stratum: dict[str, set[str]] = {name: set() for name, _, _ in STRATA}
    for book, chapter in chapters:
        k = key(book, chapter)
        if k not in closed_keys:
            by_stratum[stratum(book)].add(k)
    parts: dict[str, str] = {}
    for name, _, _ in STRATA:
        order = sorted(by_stratum[name], key=lambda k: (chapter_hash(k, seed), k))
        n = len(order)
        start = 0
        for part, share in DEALS[kind]:
            end = n if share is None else _cut(share, n)
            for k in order[start:end]:
                parts[k] = part
            start = end
    return parts


def counts(parts: dict[str, str]) -> dict[str, dict[str, int]]:
    """Chapters per stratum and part, for a manifest."""
    table: dict[str, dict[str, int]] = {name: {} for name, _, _ in STRATA}
    for k, part in parts.items():
        row = table[stratum(k.split(".")[0])]
        row[part] = row.get(part, 0) + 1
    return table
