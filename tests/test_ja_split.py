"""Japanese word parts (lashon.cuts.ja_split): tokens untouched, kana runs divided, Han tokens never, and a particle standing
alone marked as one inside a run.

The sentence here is everyday Japanese written for this test; it is not quoted from any book. The rule tests use a fixed stand-in analyser and always run.
The analyser tests need the optional extra `ja` (fugashi + unidic-lite): without it they FAIL with the install line, so a
missing analyser is never a silent skip. Set LASHON_SKIP_JA=1 to skip them on purpose; the skip then names the reason.
"""
import json
import os

import pytest

from lashon.base.usj_source import tokenize
from lashon.cuts import ja_split

SENTENCE = "猫は魚を食べ、だれも忘れることなく"        # everyday words written for this test, not from any book


class FixedUnits:
    """A stand-in analyser: the short units of SENTENCE as UniDic gives them, fixed here so the rules are tested alone."""
    name = "fixed units (test)"
    UNITS = [("猫", "名詞"), ("は", "助詞"), ("魚", "名詞"), ("を", "助詞"), ("食べ", "動詞"), ("、", "補助記号"),
             ("だれ", "代名詞"), ("も", "助詞"), ("忘れる", "動詞"), ("こと", "名詞"), ("なく", "形容詞")]

    def units(self, s):
        out, at = [], 0
        for surface, pos in self.UNITS:
            i = s.find(surface, at)
            assert i >= 0, (surface, s)
            out.append((i, i + len(surface), pos, surface))
            at = i + len(surface)
        return out


def _parts(text, seg):
    toks, parts, units = ja_split.split_verse(text, seg)
    return toks, dict(zip(toks, parts)), units


def test_tokens_stay_as_they_are_and_only_kana_runs_are_divided():
    toks, parts, _ = _parts(SENTENCE, FixedUnits())
    assert toks == tokenize(SENTENCE)
    assert parts["だれも"] == [("stem", "だれ"), ("suffix", "も")]
    assert [t for _s, t in parts["れることなく"]] == ["れる", "こと", "なく"]
    for t, p in parts.items():
        if p:
            assert "".join(x for _s, x in p) == t                 # the parts rebuild the token
    assert parts["猫"] is None and parts["魚"] is None             # a Han character is never divided


def test_a_particle_standing_alone_is_marked_as_one_inside_a_run():
    _toks, parts, _ = _parts(SENTENCE, FixedUnits())
    assert parts["は"] == [("suffix", "は")]                       # alone: the token is exactly one particle unit
    assert parts["を"] == [("suffix", "を")]
    assert ("suffix", "も") in parts["だれも"]                     # inside a run: the same slot
    rows = {t: p for t, p in parts.items() if p and len(p) == 1}
    assert set(rows) == {"は", "を"}
    assert parts["べ"] is None                                     # a content unit's tail is not a function token


def test_units_name_the_tokens_a_word_spans():
    toks, _parts_, units = _parts(SENTENCE, FixedUnits())
    k = toks.index("忘")
    assert (k, k + 1, "動詞", "忘れる") in units                   # 忘れる = 忘 + the start of れることなく


def test_a_verse_with_a_combining_mark_is_kept_whole():
    toks, parts, units = ja_split.split_verse("を́", FixedUnits())    # a stray combining mark stays after NFC
    assert parts == [None] * len(toks) and units == []


def _usj(path, verses):
    content = [{"type": "book", "marker": "id", "code": "JHN", "content": []}, {"type": "chapter", "marker": "c", "number": "1"},
               {"type": "para", "marker": "p",
                "content": [x for v, t in verses for x in ({"type": "verse", "marker": "v", "number": v}, t)]}]
    path.write_text(json.dumps({"type": "USJ", "version": "3.0", "content": content}, ensure_ascii=False), encoding="utf-8")


def test_export_with_fixed_units_passes_the_split_check(tmp_path):
    pytest.importorskip("pyarrow", reason="pyarrow (extra `tables`) writes the split file")
    from lashon.cuts import split_format
    usj = tmp_path / "usj"
    usj.mkdir()
    _usj(usj / "43-JHN.json", [("1", SENTENCE)])
    stats = ja_split.export("t_jpn", "jpn", usj, tmp_path / "out", seg=FixedUnits())
    assert stats["divided"] == 2 and stats["alone"] == 2
    head = json.loads((tmp_path / "out" / "split" / "_split.json").read_text(encoding="utf-8"))
    assert head["spec"] == "bcv-split/0.1" and set(head["text_fp"]) == {"JHN"}
    assert split_format.check(tmp_path / "out" / "split", usj) == 0


def test_only_for_japanese(tmp_path):
    with pytest.raises(SystemExit):
        ja_split.export("eng_x", "eng", tmp_path, tmp_path / "out", seg=FixedUnits())


@pytest.fixture(scope="module")
def analyser():
    if os.environ.get("LASHON_SKIP_JA") == "1":
        pytest.skip("LASHON_SKIP_JA=1: the Japanese analyser tests were skipped on purpose")
    try:
        return ja_split.Segmenter("fugashi")
    except ImportError as e:
        pytest.fail(f"the Japanese analyser is not installed ({e}): pip install 'lashon[ja]', "
                    "or set LASHON_SKIP_JA=1 to skip these tests on purpose", pytrace=False)


def test_the_analyser_gives_the_same_parts(analyser):
    _toks, parts, _ = _parts(SENTENCE, analyser)
    assert parts["だれも"] == [("stem", "だれ"), ("suffix", "も")]
    assert parts["は"] == [("suffix", "は")] and parts["を"] == [("suffix", "を")]
    assert [t for _s, t in parts["れることなく"]] == ["れる", "こと", "なく"]
    assert "UniDic" in analyser.name
