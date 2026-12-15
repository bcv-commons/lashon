# SPDX-License-Identifier: MIT
"""The ledger of material and reads.

A check is only worth something on material that was not looked at while the method was written. So the ledger
records, as data: which material exists, in which state it is, and every read of it with the QUESTION it was read for.
A script, not a memory, then answers "was this read, and for which question".

Events (one line each in `<ledger>/events.jsonl`, an append-only chained log; the state is the replay of the lines):

- tag        a question tag is added to the controlled list (a new tag needs the plan reader's yes, named in it)
- material   a piece of material is declared: its kind, the text (edition) and route it belongs to, its chapters where
             it is part of a text, its state, its origin where that must stay visible (e.g. "tbta"), a note
- state      a material's state changes, with the reason (e.g. fresh -> worn once a plan has counted on it)
- read       someone read a material, or some chapters of it: who, when, for which question tag, under which plan,
             and what kind of read it was
- plan       a version of a plan, by checksum
- seen       an output that was seen while a plan was written (a reach count, a development figure)
- budget     a language's confirm budget, in held-back verses (set once, with its basis)
- debit      a plan takes verses from a language's budget, at its registration
- verdict    a count's verdict record: the plan, the material as (text, route, chapters, link source), the bars' answers

States of a material:
  open     nothing is held back (a development text)
  worn     read many times; a development measure, never a blind check
  fresh    a plan depends on it staying unread: a read needs the plan that counts on it or the owner's word
  sealed   opened only by the sealed runner: a read must name the sealed run
  closed   never read by the method at all (closed chapters): every read is refused

Chapters are keys of the form BOOK.chapter, as in `lashon.split.deal`. A material without chapters is a whole (a
lexicon, a rule table); a read without chapters is a read of the whole material.
"""
from __future__ import annotations

import re
from pathlib import Path

from lashon.ledger import chain

STATES = ("open", "worn", "fresh", "sealed", "closed")
KINDS = ("text", "reference", "key", "rule_table", "lexicon", "split_part", "other")
READ_KINDS = ("development", "reach", "count", "inventory")
NAME = re.compile(r"^[a-z0-9][a-z0-9._:/-]{1,119}$")
CHAPTER = re.compile(r"^[A-Z0-9]{3}\.[1-9][0-9]{0,2}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


PAST = "past-record"            # the one tag for reads taken over from records older than the ledger
PAST_BEFORE = "2026-12-15"
REPORTED = "peer-report"                 # what a peer says it read: entered as stated
AS_STATED = (PAST, REPORTED)
PARTED = ("text", "split_part")          # kinds of material whose reads state their chapters


class Refused(Exception):
    """The ledger refuses the entry; nothing was written."""


class Ledger:
    def __init__(self, folder):
        self.path = Path(folder) / "events.jsonl"

    # ------------------------------------------------------------ state, by replay

    def events(self) -> list[dict]:
        return chain.read(self.path)

    def tags(self) -> dict[str, dict]:
        return {e["tag"]: e for e in self.events() if e["event"] == "tag"}

    def materials(self) -> dict[str, dict]:
        """Every material with its present state."""
        out: dict[str, dict] = {}
        for e in self.events():
            if e["event"] == "material":
                out[e["material"]] = dict(e)
            elif e["event"] == "state":
                out[e["material"]]["state"] = e["state"]
        return out

    def reads(self, material: str, chapters=None) -> list[dict]:
        """The reads of a material. With chapters: the reads that touch any of them (a read of the whole touches all)."""
        wanted = set(_chapters(chapters) or [])
        out = []
        for e in self.events():
            if e["event"] == "read" and e["material"] == material:
                if not wanted or e.get("chapters") is None or wanted & set(e["chapters"]):
                    out.append(e)
        return out

    def exposure(self, material: str, chapters=None) -> dict[str, int]:
        """How often the material was read, per question tag."""
        counts: dict[str, int] = {}
        for e in self.reads(material, chapters):
            counts[e["question"]] = counts.get(e["question"], 0) + 1
        return counts

    def unread(self, material: str) -> list[str]:
        """The chapters of a material that no read has touched. For a material without chapters: [] if read, else None."""
        declared = self.materials()[material].get("chapters")
        reads = self.reads(material)
        if declared is None:
            return [] if reads else None
        if any(e.get("chapters") is None for e in reads):
            return []
        touched = {c for e in reads for c in e["chapters"]}
        return [c for c in declared if c not in touched]

    # ------------------------------------------------------------ entries

    def add_tag(self, tag: str, meaning: str, approved_by: str) -> None:
        _need(NAME.match(tag or ""), "tag: lower-case letters, digits, . _ : / -")
        _need(_text(meaning) and _text(approved_by), "a tag needs its meaning and who approved it")
        _need(tag not in self.tags(), f"the tag exists: {tag}")
        chain.append(self.path, {"event": "tag", "tag": tag, "meaning": meaning, "approved_by": approved_by})

    def add_material(self, material: str, kind: str, state: str, *, text: str | None = None, route: str | None = None,
                     chapters=None, origin: str | None = None, sha256: str | None = None, note: str = "") -> None:
        _need(NAME.match(material or ""), "material: lower-case letters, digits, . _ : / -")
        _need(kind in KINDS, f"kind must be one of {KINDS}")
        _need(state in STATES, f"state must be one of {STATES}")
        _need(material not in self.materials(), f"the material exists: {material}")
        _need(sha256 is None or re.fullmatch(r"[0-9a-f]{64}", sha256), "sha256 must be 64 hex digits")
        chain.append(self.path, {"event": "material", "material": material, "kind": kind, "state": state, "text": text,
                                 "route": route, "chapters": _chapters(chapters), "origin": origin, "sha256": sha256,
                                 "note": note})

    def set_state(self, material: str, state: str, reason: str) -> None:
        _need(material in self.materials(), f"unknown material: {material}")
        _need(state in STATES, f"state must be one of {STATES}")
        _need(_text(reason), "a change of state needs its reason")
        chain.append(self.path, {"event": "state", "material": material, "state": state, "reason": reason})

    def add_read(self, material: str, question: str, by: str, when: str, *, kind: str = "development", chapters=None,
                 plan: str | None = None, owner_word: str | None = None, sealed_run: str | None = None,
                 source: str | None = None, note: str = "", whole: bool = False, program: dict | None = None) -> None:
        """Enter a read. `when` is the day of the read (YYYY-MM-DD), which may lie before the day of the entry;
        `source` says whose record an older read comes from. A read of fresh material needs `plan` or `owner_word`;
        of sealed material `sealed_run`; of closed material it is refused.
        A development or count read of a TEXT states which chapters it opened, or `whole=True` on purpose (reads taken
        over from older records and reads reported by peers are entered as they are stated). `program` names the
        program that made the read: {"path", "sha256"} and, where a copy was kept, "kept"."""
        materials = self.materials()
        _need(material in materials, f"unknown material: {material}")
        _need(question in self.tags(), f"unknown question tag: {question}")
        _need(_text(by), "a read needs who read")
        _need(DAY.match(when or ""), "when: YYYY-MM-DD")
        _need(kind in READ_KINDS, f"kind must be one of {READ_KINDS}")
        chapters = _chapters(chapters)
        declared = materials[material].get("chapters")
        if chapters is not None and declared is not None:
            outside = [c for c in chapters if c not in declared]
            _need(not outside, f"chapters outside the material: {outside[:5]}")
        _need(isinstance(whole, bool) and not (whole and chapters is not None), "whole, or chapters: not both")
        if (materials[material]["kind"] in PARTED and kind in ("development", "count") and question not in AS_STATED):
            _need(chapters is not None or whole,
                  f"a {kind} read of a text states its chapters, or whole=True on purpose: {material}")
        if program is not None:
            _need(isinstance(program, dict) and _text(program.get("path"))
                  and re.fullmatch(r"[0-9a-f]{64}", str(program.get("sha256") or "")), "program: its path and sha256")
        state = materials[material]["state"]
        _need(state != "closed", f"closed material is never read: {material}")
        # A read taken over from an older record: only under the tag PAST, always naming its record, and dated before
        # the ledger's first day. Only that pair is entered "as it happened", past the fresh and sealed refusals.
        _need((source is not None) == (question == PAST),
              f"a read with a source is entered under the tag {PAST}, and a {PAST} read names its source")
        if source is not None:
            _need(_text(source), "the source names the record and the entry in it")
            _need(when < PAST_BEFORE, f"a {PAST} read is dated before {PAST_BEFORE}")
        if source is None:                      # an older read taken over from a record is entered as it happened
            _need(state != "sealed" or _text(sealed_run), f"sealed material is read only by a sealed run: {material}")
            _need(state != "fresh" or _text(plan) or _text(owner_word),
                  f"fresh material is read only under the plan that counts on it or with the owner's word: {material}")
        chain.append(self.path, {"event": "read", "material": material, "question": question, "by": by, "when": when,
                                 "kind": kind, "chapters": chapters, "plan": plan, "owner_word": owner_word,
                                 "sealed_run": sealed_run, "source": source, "note": note, "whole": whole,
                                 "program": program})

    def add_plan_version(self, plan: str, sha256: str, note: str = "") -> None:
        _need(NAME.match(plan or ""), "plan: lower-case letters, digits, . _ : / -")
        _need(re.fullmatch(r"[0-9a-f]{64}", sha256 or ""), "sha256 must be 64 hex digits")
        chain.append(self.path, {"event": "plan", "plan": plan, "sha256": sha256, "note": note})

    def add_seen(self, plan: str, what: str) -> None:
        _need(any(e["event"] == "plan" and e["plan"] == plan for e in self.events()), f"unknown plan: {plan}")
        _need(_text(what), "say what was seen")
        chain.append(self.path, {"event": "seen", "plan": plan, "what": what})

    def add_budget(self, language: str, verses: int, basis: str) -> None:
        """Set a language's confirm budget: how many held-back verses its plans may count on in all."""
        _need(NAME.match(language or ""), "language: lower-case letters, digits, . _ : / -")
        _need(isinstance(verses, int) and verses > 0 and _text(basis), "a budget needs its verses and its basis")
        _need(not any(e["event"] == "budget" and e["language"] == language for e in self.events()),
              f"the budget exists: {language}")
        chain.append(self.path, {"event": "budget", "language": language, "verses": verses, "basis": basis})

    def budget(self, language: str) -> dict:
        total = sum(e["verses"] for e in self.events() if e["event"] == "budget" and e["language"] == language)
        spent = sum(e["verses"] for e in self.events() if e["event"] == "debit" and e["language"] == language)
        return {"total": total, "spent": spent, "left": total - spent}

    def debit(self, language: str, plan: str, verses: int) -> None:
        _need(isinstance(verses, int) and verses > 0, "a debit needs its verses")
        left = self.budget(language)["left"]
        _need(verses <= left, f"the confirm budget of {language} has {left} verses left, the plan asks for {verses}")
        chain.append(self.path, {"event": "debit", "language": language, "plan": plan, "verses": verses})

    def add_verdict(self, plan: str, record: dict) -> None:
        """Enter a verdict record. Its material must be structured: text, route, chapters and link source each stated."""
        _need(any(e["event"] == "plan" and e["plan"] == plan for e in self.events()), f"unknown plan: {plan}")
        material = record.get("material")
        _need(isinstance(material, list) and material, "a verdict record states its material")
        for m in material:
            _need(isinstance(m, dict) and all(k in m for k in ("text", "route", "chapters", "link_source"))
                  and _text(m["text"]) and _text(m["route"]) and _text(m["link_source"]),
                  "each material of a verdict record states text, route, chapters and link source")
        _need("verdicts" in record and "bars" in record, "a verdict record holds the bars' answers and the verdicts")
        chain.append(self.path, {"event": "verdict", "plan": plan, "record": record})

    def verdicts(self, plan: str | None = None) -> list[dict]:
        return [e for e in self.events() if e["event"] == "verdict" and (plan is None or e["plan"] == plan)]

    def plan_versions(self, plan: str) -> list[dict]:
        return [e for e in self.events() if e["event"] == "plan" and e["plan"] == plan]

    def plan_history(self, plan: str) -> list[dict]:
        """A plan's versions and the outputs seen, in order: what the plan reader is given."""
        return [e for e in self.events() if e["event"] in ("plan", "seen", "debit", "verdict") and e["plan"] == plan]


def _need(condition, message: str) -> None:
    if not condition:
        raise Refused(message)


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _chapters(chapters):
    if chapters is None:
        return None
    chapters = list(dict.fromkeys(chapters))
    _need(chapters and all(isinstance(c, str) and CHAPTER.match(c) for c in chapters), "chapters: keys like MAT.5")
    return chapters


def main(argv=None) -> int:
    import argparse
    import sys
    parser = argparse.ArgumentParser(prog="python -m lashon.ledger", description="Ask the ledger.")
    parser.add_argument("--ledger", default="local/ledger", help="the ledger folder (default: local/ledger)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("materials", help="every material and its state")
    sub.add_parser("tags", help="the question tags")
    sub.add_parser("check", help="check the log's chain")
    one = sub.add_parser("reads", help="was this material read, and for which question")
    one.add_argument("material")
    one.add_argument("--chapters", nargs="*", default=None)
    args = parser.parse_args(argv)
    ledger = Ledger(args.ledger)
    try:
        if args.command == "materials":
            for name, m in ledger.materials().items():
                print(f"{m['state']:7} {m['kind']:11} {name}  {m.get('text') or ''} {m.get('route') or ''}".rstrip())
        elif args.command == "tags":
            for name, t in ledger.tags().items():
                print(f"{name}  {t['meaning']}\n    approved by: {t['approved_by']}")
        elif args.command == "check":
            print("events:", len(ledger.events()), "- the chain holds")
        else:
            _need(args.material in ledger.materials(), f"unknown material: {args.material}")
            reads = ledger.reads(args.material, args.chapters or None)
            if not reads:
                print("not read")
            for e in reads:
                where = (f"{len(e['chapters'])} chapters" if e.get("chapters") is not None
                         else "whole" if e.get("whole") else "whole (chapters not stated)")
                if e.get("program"):
                    where += f"  program {e['program']['sha256'][:12]}"
                source = f"  source: {e['source']}" if e.get("source") else ""
                print(f"{e['when']}  {e['question']}  {e['kind']}  {where}  by {e['by']}{source}")
            for tag, n in sorted(ledger.exposure(args.material, args.chapters or None).items()):
                print(f"  {tag}: {n}")
    except (Refused, chain.Broken) as refusal:
        print("refused:", refusal, file=sys.stderr)
        return 2
    return 0
