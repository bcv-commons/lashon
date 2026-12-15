"""Formal checks, step A: rule kinds as predicates (local, TBTA line). Each kind code is the name of a function here, and a
rule's kinds are the codes whose function returns True on its normalised body (rule_keys.normalise). A rule can have several.
Tested in test_rule_kinds.py on known rules. Change a predicate = bump KINDS_VERSION.
"""
from __future__ import annotations

KINDS_VERSION = "rk-kinds/1"


def _walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def _outputs(b):
    """output lines of every structure"""
    for st in ((b.get("structures") or {}).get("structures") if isinstance(b.get("structures"), dict) else b.get("structures")) or []:
        if isinstance(st, dict):
            yield from (o for o in st.get("output") or [] if isinstance(o, dict))


def _changes(b):
    for st in ((b.get("structures") or {}).get("structures") if isinstance(b.get("structures"), dict) else b.get("structures")) or []:
        if isinstance(st, dict):
            yield from (c for c in st.get("changes") or [] if isinstance(c, dict))


def _set_features(b):
    out = set()
    for c in _changes(b):
        for s in c.get("set_features") or []:
            out.add(s.get("feature"))
    return out


def word_choice(t, b):
    """a target word is chosen: a lexical / complex-concept / pronoun-spellout rule, or a structure that sets a target word"""
    if t in ("Lexical", "ComplexConcepts"):
        return t == "ComplexConcepts" or (b.get("modification") or "").startswith("replace")
    return any(c.get("set_target_word") for c in _changes(b)) or any(o.get("target_words") and not o.get("new") for o in _outputs(b))


def insert(t, b):
    """a structure inserts a new word or phrase"""
    return any(o.get("op") == "insert" or o.get("new") for o in _outputs(b))


def delete(t, b):
    """a structure deletes a word, phrase, subclause or clause (op `delete`; not "delete target word")"""
    return any(o.get("op") == "delete" for o in _outputs(b))


def delete_target(t, b):
    """a structure deletes the target word but keeps the constituent"""
    return any(str(o.get("op") or "").startswith("delete target word") for o in _outputs(b))


def copy(t, b):
    """a structure copies a constituent"""
    return any(str(o.get("op") or "").startswith("copy") for o in _outputs(b))


def move(t, b):
    """constituents are moved: Movement / ConstituentMovement tables, or a change that moves a line"""
    return t in ("Movement", "ConstituentMovement") or any("move_into_line" in c for c in _changes(b))


def tam_set(t, b):
    """a tense / aspect / mood table rule"""
    return t == "TenseAspectMood"


def feature_copy(t, b):
    """features are copied from one node to another"""
    return t == "FeatureCopying" or any(c.get("copy_features") for c in _changes(b))


def feature_set(t, b):
    """a structure sets features on a node"""
    return bool(_set_features(b))


def spellout(t, b):
    """a form is spelled out (affix, word added, form selection)"""
    return t in ("Spellout", "PronounSpellout", "WordMorphophonemic", "AffixHopping", "Clitic")


def relative(t, b):
    """relative clauses: the relative tables, or a structure that sets a relative feature"""
    return t in ("RelativeClauses", "RelativizationRestructuring") or any("relative" in (f or "").lower() for f in _set_features(b))


def pronoun(t, b):
    """pronoun identification or spell-out"""
    return t in ("PronounIdentification", "PronounSpellout")


def lexical_form(t, b):
    """a lexical rule that builds a form of the entry (prefix, suffix, ...), not a new word"""
    return t == "Lexical" and not (b.get("modification") or "").startswith("replace")


def theta_grid(t, b):
    """a theta-grid adjustment (adpositions and arguments per verb sense)"""
    return t == "ThetaGridAdjustments"


def phrase_order(t, b):
    """phrase-structure (word order inside phrases)"""
    return t in ("PhraseStructure", "PhraseStructureTags")


def find_replace(t, b):
    """a find / replace on the generated text (orthography, sound)"""
    return t == "FindReplace"


def speech_style(t, b):
    """a speech-style rule"""
    return t == "SpeechStyles"


KINDS = {"rk.word_choice": word_choice, "rk.insert": insert, "rk.delete": delete,
         "rk.delete_target": delete_target, "rk.copy": copy, "rk.move": move, "rk.tam_set": tam_set,
         "rk.feature_copy": feature_copy, "rk.feature_set": feature_set, "rk.spellout": spellout, "rk.relative": relative,
         "rk.pronoun": pronoun, "rk.lexical_form": lexical_form, "rk.theta_grid": theta_grid,
         "rk.phrase_order": phrase_order, "rk.find_replace": find_replace, "rk.speech_style": speech_style}


def kinds_of(table, body):
    return [k for k, f in KINDS.items() if f(table, body)]
