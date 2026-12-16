# SPDX-License-Identifier: MIT
"""The question put to a judge, and the reading of its answer. Pure: nothing here opens a file or asks anybody.

A verse is {"ref", "parts": [[part id, text], ...], "words": [text, ...], "source": text, "target": text}. Two requests
are made per verse, one per direction, so that neither sees the other's answer:
  h   for each source part: which target word renders it, or none
  t   for each target word: which source part it renders, or none
The wording of the two questions is that of the drafting project's earlier judge (its jev_align.py, 2026-11-26). One verse
per request: several verses together would let a judge find a word's meaning from its coming back beside the same source
word, which is how our own sweep finds its facts. The reference of the verse is never sent.
"""
from __future__ import annotations

import json
import re

VERSION = "lashon-judge-verse/1"
SIDES = ("h", "t")
TASK = ("`hebrew_parts` are the numbered word parts of one verse of a Hebrew translation of the New Testament, in order "
        "(prefixes such as ו ה ב ל and pronoun suffixes are parts of their own); `hebrew_verse` is the verse as written. "
        "`target_words` are the numbered words of the same verse in another language's Bible translation (`target_verse`). "
        "The two are translations of the same Greek verse, so they correspond closely but not word for word.")
ASK = {
    "h": ("Which target word renders Hebrew part N in this verse: its meaning, or its grammatical function (a preposition, "
          "conjunction, article, pronoun and the like)? If one target word renders several Hebrew parts together (for example a "
          "verb with its subject or object pronoun, or a noun with its preposition), choose that word for each of them. But where "
          "the target writes a separate word for it (a possessive such as 'his' / 'their' for a Hebrew pronoun suffix, a separate "
          "pronoun, a separate preposition), choose that separate word, not the noun or verb beside it. Choose 'none' if no target "
          "word renders it."),
    "t": ("Which Hebrew part does target word N render in this verse: its meaning, or its grammatical function? If it renders "
          "several parts together, choose the main one (the noun or verb rather than its prefix). A possessive or pronoun word "
          "renders the Hebrew pronoun or pronoun suffix it stands for; a preposition or conjunction renders the Hebrew prefix or "
          "particle it stands for. Choose 'none' only if it renders no Hebrew part at all: a word the target language's grammar "
          "needs, or an addition of the translation."),
}
NAMES = {"h": ("Hebrew part", "target word"), "t": ("target word", "Hebrew part")}
ANSWER = ("You get one verse as a JSON object. For EVERY {what}, in order, give its answer and the probability (0 to 1) that this "
          "answer is right. Output one line and nothing else: for each {what} NUMBER>ANSWER:PROBABILITY, separated by spaces; "
          "ANSWER is the number of the {other} or 'none'. Example: 0>2:0.95 1>none:0.7 2>0:0.6")
_ONE = re.compile(r"(\d+)>(none|\d+):(1(?:\.0+)?|0?\.\d+|0)")


class Unreadable(ValueError):
    """The answer does not give exactly one valid choice for every question."""


def system(side: str) -> str:
    what, other = NAMES[side]
    return f"{TASK}\n\nThe question for each {what} N: {ASK[side]}\n\n{ANSWER.format(what=what, other=other)}"


def state(verse: dict) -> str:
    """The user's message: the verse, without its reference."""
    return json.dumps({"hebrew_verse": verse["source"], "hebrew_parts": {str(i): t for i, (_, t) in enumerate(verse["parts"])},
                       "target_verse": verse["target"], "target_words": {str(j): w for j, w in enumerate(verse["words"])}}, ensure_ascii=False)


def parse(text: str, side: str, verse: dict) -> list:
    """[[choice or None, probability], ...] in the order of the questions. Anything but a complete, clean answer is refused."""
    asked, choices = len(verse["parts"]), len(verse["words"])
    if side == "t":
        asked, choices = choices, asked
    pieces = text.split()
    found = {}
    for piece in pieces:
        m = _ONE.fullmatch(piece)
        if not m:
            raise Unreadable("a piece that is no answer")
        n, choice = int(m[1]), None if m[2] == "none" else int(m[2])
        if n in found or n >= asked or (choice is not None and choice >= choices):
            raise Unreadable("a number twice or out of range")
        found[n] = [choice, round(float(m[3]), 3)]
    if len(found) != asked:
        raise Unreadable("not every question answered")
    return [found[n] for n in range(asked)]


def links(verse: dict, h: list, t: list) -> dict:
    """Both directions as one entry, in the layout of the earlier links files: [part id, word number, both | h | t, p]."""
    got = {(i, j): ["h", p] for i, (j, p) in enumerate(h) if j is not None}
    for j, (i, p) in enumerate(t):
        if i is not None:
            got[i, j] = ["both", max(p, got[i, j][1])] if (i, j) in got else ["t", p]
    ids = [part for part, _ in verse["parts"]]
    return {"links": [[ids[i], j, side, p] for (i, j), (side, p) in sorted(got.items())],
            "h_none": [ids[i] for i, (j, _) in enumerate(h) if j is None], "t_none": [j for j, (i, _) in enumerate(t) if i is None]}
