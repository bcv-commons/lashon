# SPDX-License-Identifier: MIT
# Moved from anaf (lexeme_aligner.gloss_align.Normalizer, GPL-3.0-or-later) on 2026-12-11 and relicensed MIT by its author.
"""The plug-point for word normalisation: a language's normaliser gives a token's forms, token first, then its stems."""


class Normalizer:
    """Default: lowercase only. Subclass per language."""
    def forms(self, token: str) -> list[str]:
        return [token.lower()]

    def stem(self, token: str) -> str:
        """Single canonical stem (the most-reduced form) — for eflomal's stemmed input. Default = the
        lowercased token (no-op); LearnedNormalizer returns the affix-stripped stem so inflected variants
        collapse to one type."""
        return self.forms(token)[-1]
