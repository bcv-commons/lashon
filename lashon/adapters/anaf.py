# SPDX-License-Identifier: MIT
"""The one place lashon reaches into anaf (github.com/bcv-commons/anaf, GPL-3.0-or-later), and only when it is installed.

Used for anaf's catalogue of Bible editions (which USJ folder belongs to a language). Names are looked up on first use, so
importing lashon never imports anaf; without anaf a caller gets ImportError and falls back (target_stopwords does).
The splitter's `family_split.words.dump`, which reads anaf's alignment output, imports anaf itself (that file is part of the
cut's delivery id and is kept byte for byte).
"""
from importlib import import_module

_WHERE = {"allowed_testaments": "lexeme_aligner.onboard", "editions_for": "lexeme_aligner.onboard", "_tag": "lexeme_aligner.onboard"}


def __getattr__(name):
    if name not in _WHERE:
        raise AttributeError(name)
    return getattr(import_module(_WHERE[name]), name)
