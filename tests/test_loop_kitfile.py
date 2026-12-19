"""The kit as one file: its marks, what they are worth, and that it holds no more than was found."""
import re

import pytest
import yaml

from lashon.loop import invented, kitfile as K, model as M, persons, run as R
from test_loop import ONE, true_state


@pytest.fixture(scope="module")
def made():
    verses, truth = invented.make(431, order="SOV", person="none", verses=900, pronoun=.9, groups=3, adjs=12, adjs_owned=.3, helper=.8)
    verses = [{**v, "id": f"MAT {n // 30 + 1}:{n % 30 + 1}"} for n, v in enumerate(persons.with_persons(verses))]
    read, held = verses[:720], verses[720:]
    reader = R.Reader(read, {**R.SETTINGS, **ONE})
    state = true_state(read, truth)
    state["rows"] |= {"@" + c: {w: 20} for c, w in truth["pronouns"].items()}
    state["rows"]["n0"]["zzz"] = 1
    now = reader.settle(state)
    state = reader.settle(R.changed(now["state"], R.propose_company(reader, now)), hot=False)["state"]
    reader.close()
    state["rows"]["n1"]["qqqq"] = 1             # an entry that no text bears out
    return K.make("invented", read, held, state, kinds={"n0": "noun"}), truth


def test_the_kit_says_what_the_language_is(made):
    kit, truth = made
    best = {x: w["said"][0]["stem"] for x, w in kit["words"].items()}
    assert sum(best[x] == truth["rows"][x] for x in best) > .95 * len(best)
    assert {c: r[0]["stem"] for c, r in kit["person_words"].items()} == truth["pronouns"]
    assert kit["order"]["subject"]["side"] == "before" and kit["order"]["object"]["mark"] == "sure"
    assert kit["words"]["n0"]["kind"] == "noun" and not any(x.startswith("@") for x in kit["words"])


def test_the_marks_hold_on_unread_text(made):
    sure = made[0]["how_sure"]
    w = sure["words"]["sure"]
    assert w["found again"] > .8 and w["by chance"] < .5 * w["found again"] and abs(w["found again"] - w["foretold"]) < .1
    assert sure["order"]["sure"]["the same in unread text"] > .9
    assert next(e for e in made[0]["words"]["n1"]["said"] if e["stem"] == "qqqq")["mark"] == "guess"


@pytest.mark.parametrize("uses, share, mark", [(1, 1, "guess"), (2, .15, "likely"), (4, .9, "likely"), (5, .15, "sure"), (5, .1, "guess"), (10, .05, "likely"), (500, .04, "guess")])
def test_marks_of_words(uses, share, mark):
    assert K.word_mark(uses, share) == mark


def test_both_files(made, tmp_path):
    kit, _ = made
    K.write(tmp_path, kit, {"n0": "LEMMA"}, {"n0": "a help"})
    again = yaml.safe_load((tmp_path / "kit.yaml").read_text())
    assert again["words"] == kit["words"] and again["format"] == K.FORMAT
    page = (tmp_path / "kit.md").read_text()
    assert "LEMMA" in page and "a help" in page and "LEMMA" not in (tmp_path / "kit.yaml").read_text()       # the source's own words stay out of the kit
    assert "qqqq" not in page or "guess" in page
    assert not re.search(r"\| (front|end)\|", page)


def test_the_verb_table_is_in_the_kit_only_where_there_is_one():
    from test_loop_grammar import learned
    found, here, there, truth = learned(736, until=2500, verses=2900, person="front", told=True, inside=.5)
    table = K.verb_tables(found, here, there)
    assert [s["slot"] for s in table["beginning"]["slots"]] == ["who", "when", "whom"] and table["beginning"]["right_in_unread_text"] > .95
    assert {p["for"]: p["form"] for p in table["beginning"]["slots"][0]["pieces"]}["1s"] == truth["person"]["1s"]
    assert K.slot_shown("who", {"for": "1s", "form": "ni", "uses": 40, "mark": "sure"}) == "I: ni (40)"
    plain, here, there, _ = learned(736, person="none", told=False)
    assert K.verb_tables(plain, here, there) == {}


def test_beginnings_by_tense_only_where_learned():
    assert K.by_tense({}) == {}
    assert K.by_tense({"front|v|future": {"ata": 12, "": 3, "uta": 2}, "front|v|aorist": {"": 4}}) == {"front": {"future": [{"form": "ata", "uses": 12, "mark": K.uses_mark(12)}, {"form": "uta", "uses": 2, "mark": K.uses_mark(2)}]}}
