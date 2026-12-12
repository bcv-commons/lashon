# SPDX-License-Identifier: MIT
"""The sets of source lexeme ids that shared modules read, by consumer and by version: one place in stead of a list in each module.

A version is a fixed membership. Changing what a consumer reads means naming another version, never editing one in place: a fitted
model and a measured repair name the version they were fitted or measured with (registration source_classes_v1, 2026-12-12).

    hand-1     the lists as the modules carried them until 2026-12-12 (written by hand, the frequent words)
    hand-2     hand-1 with its confirmed faults corrected (step A of source_classes_v1); only where a consumer has one
    table-0.2  the trust score's sets taken from the source project's class table 0.2 (first function) with the hand lists' named
               additions (step C1 of source_classes_v1, a CANDIDATE under reading); read from the table when asked for

Sets taken from the source project's class table (`lashon.base.source_classes`) come as further versions when their steps are
measured; until then every consumer reads hand-1 unless it is told otherwise.
"""
from __future__ import annotations

DEFAULT = "hand-1"


def _ids(scheme: str, numbers: str) -> set[str]:
    return {f"{scheme}:{x}" for x in numbers.split()}


_HAND_1 = {
    "trust_score": {
        "ART": {"hbo:1886a", "grc:3588"},
        "PREP": _ids("hbo", "3807a 0871a 4480 0413 5921 5973 5704 0854 8478 1157 0310 6440 5048 3644")
                | _ids("grc", "1722 1519 1537 1909 4314 1223 2596 3326 5259 575 3844 5228 4012 4253 1715 3694 891 3360 4862 473 5228 1799 1715 3844"),
        "CONJ": _ids("hbo", "2050a 2050b 3588 0518 0834 0176 1571 3651 6435 0389")
                | _ids("grc", "2532 1161 1063 3754 3767 235 2443 5613 1487 2228 3739 5037 1437 3704 2531 3305 3761 3777 4133"),
        "PRON": _ids("grc", "846 1473 4771 2249 5210 1438 4572 1683 3778 1565 5101 5100")
                | _ids("hbo", "2967a 3509a 3509b 3509c 3641b 3963a 5105a 5204a 1930a 2050c 1886d 0859 1931 0589 0595 0587 1992"),
    },
    "small_word_reattach": {
        "ART": {"hbo:1886a", "grc:3588"},
        "PRON": _ids("grc", "846 1473 4771 2249 5210 1438 4572 1683"),
    },
    # cuts/split_gen.py held these two as Greek WORDS compared with the source word's lemma; here they are the lexemes of those words
    # (step D of source_classes_v1). On the word spine the ids select the same source words, but for one more negation (grc:3361).
    "split_gen": {
        "NEG_GRC": _ids("grc", "3756 3361 3761 3366 3780 3777 3383 3762 3367 3765 3371 3768 3380"),
        "PRON_GRC": _ids("grc", "846 1473 4771 1438 4572 1683"),
    },
}


def _hand_2() -> dict:
    """Step A: the faults the class table showed, each confirmed by the source project (2026-12-12).
    hbo:2050a is one content word, the conjunction's second lexeme is hbo:2050d; hbo:3509a is the preposition "like", filed among
    the pronoun suffixes 3509b / 3509c by mistake; grc:2249 and grc:5210 are not lexemes (plural forms of grc:1473 / grc:4771).
    hbo:3509a enters as PREP_LATE, a preposition tested AFTER the conjunctions (research's ruling, variant iii): the written word
    "as / when" (hbo:3509a joined to hbo:0834, 510 source words) keeps the kind conjunction it has today, and only a word that held
    hbo:3509a without a conjunction changes, from pronoun to preposition. The order of the tests as such is settled in step C1."""
    t = {k: set(v) for k, v in _HAND_1["trust_score"].items()}
    t["CONJ"] = t["CONJ"] - {"hbo:2050a"} | {"hbo:2050d"}
    t["PRON"] = t["PRON"] - {"hbo:3509a", "grc:2249", "grc:5210"}
    t["PREP_LATE"] = {"hbo:3509a"}
    return {"trust_score": t}


_VERSIONS = {"hand-1": _HAND_1, "hand-2": _hand_2()}

# step C1: the table's classes for the trust score. The named additions are the hand lists' own choices (PROPOSAL section 4), kept by
# name; hbo:3509a stays a preposition tested after the conjunctions, as in hand-2.
TABLE_FUNCTIONS = {"ART": {"article"}, "PREP": {"preposition"},
                   "CONJ": {"conjunction_coord", "conjunction_subord", "conjunction_other"},
                   "PRON": {"personal_pronoun", "demonstrative", "interrogative", "reflexive_pronoun", "indefinite_pronoun"}}
TABLE_ADDITIONS = {"PREP": {"hbo:6440"},                                    # a noun, used as "before"
                   "CONJ": {"hbo:3651", "hbo:0389", "hbo:0834", "grc:3739"}}   # two adverbs, two relative words


def _table_trust(version: str) -> dict:
    from lashon.base import source_classes
    s = {k: set(source_classes.function_set(f, version=version)) | TABLE_ADDITIONS.get(k, set()) for k, f in TABLE_FUNCTIONS.items()}
    late = set(_hand_2()["trust_score"]["PREP_LATE"])
    s["PREP"] -= late
    s["PREP_LATE"] = late
    return {"trust_score": s}


_LAZY = {"table-0.2": lambda: _table_trust("0.2")}           # read from the pinned table only when asked for


def versions(consumer: str) -> list[str]:
    return [v for v, d in _VERSIONS.items() if consumer in d] + (["table-0.2"] if consumer == "trust_score" else [])


def lists(consumer: str, version: str = DEFAULT) -> dict[str, frozenset[str]]:
    """The named sets one consumer reads, in one version."""
    try:
        d = _LAZY[version]() if version in _LAZY else _VERSIONS[version]
        return {name: frozenset(ids) for name, ids in d[consumer].items()}
    except KeyError:
        raise KeyError(f"source_lists: no version {version!r} of the lists of {consumer!r} (there is: {versions(consumer)})") from None
