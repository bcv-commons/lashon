# SPDX-License-Identifier: MIT
"""lashon.greek: the tools that work with Greek words.

This is the one part of lashon where Greek may be written as a word. Nothing outside this package imports from it, and the
alignment project (anaf) never loads it: the rest of lashon is shared with anaf and names Greek only by identifier
(`grc:` ids, ending codes, meaning codes). The rule is `docs/scope.md`, principle 8; `lashon/greek_rule.py` checks it.
"""
