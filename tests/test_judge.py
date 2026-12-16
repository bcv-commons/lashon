# SPDX-License-Identifier: MIT
"""The judge on made-up verses, with a made-up answerer: no service is asked."""
import json

import pytest

from lashon.judge import claude_cli, run as R, verse as V

VERSE = {"ref": "MAT 1:1", "parts": [["p1", "ו"], ["p2", "אמר"], ["p3", "דוד"]], "words": ["tolu", "mika"], "source": "x", "target": "Tolu mika."}
H, T = "0>none:0.8 1>0:0.95 2>1:1", "0>1:0.9 1>none:.6"


def verses(tmp_path, **more):
    path = tmp_path / "verses.json"
    path.write_text(json.dumps({"made_up": True, "verses": [VERSE, {**VERSE, "ref": "MAT 1:2"}], **more}), encoding="utf-8")
    return path


def answerer(system, message, *, model, effort):
    return {"text": H if system == V.system("h") else T, "in": 5, "out": 5}


def test_the_reference_and_the_ids_are_not_sent():
    assert "MAT" not in V.state(VERSE) and "p1" not in V.state(VERSE) and V.system("h") != V.system("t")


def test_links_join_both_directions():
    got = V.links(VERSE, V.parse(H, "h", VERSE), V.parse(T, "t", VERSE))
    assert got == {"links": [["p2", 0, "both", 0.95], ["p3", 1, "h", 1.0]], "h_none": ["p1"], "t_none": [1]}


@pytest.mark.parametrize("bad", ["", "0>none:0.8 1>0:0.9", "0>none:1 1>0:1 2>5:1", "0>0:1 0>1:1 1>0:1 2>0:1", "Here: " + H, H + " 3>0:0.5", "0>none:0.8 1>0:0.95 2>1:7"])
def test_only_a_complete_clean_answer_is_read(bad):
    with pytest.raises(V.Unreadable):
        V.parse(bad, "h", VERSE)


def test_run_goes_on_after_a_stop_and_builds_once(tmp_path):
    path, out = verses(tmp_path), tmp_path / "out"
    assert R.ask(path, out, model="m", effort="low", limit=1, asker=answerer, client="c")["held"] == 1
    with pytest.raises(SystemExit):
        R.build(path, out)
    with open(out / "answers.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"ref": "MAT 1:1", "si')                                   # cut off by a crash
    got = R.ask(path, out, model="m", effort="low", asker=answerer, client="c")
    assert got["to ask"] == 3 and got["held"] == 4
    assert R.build(path, out)["verses"] == 2 and R.agree(out, out)["h"]["same"] == 6
    with pytest.raises(FileExistsError):
        R.build(path, out)


def test_other_settings_are_refused(tmp_path):
    path, out = verses(tmp_path), tmp_path / "out"
    R.ask(path, out, model="m", effort="low", limit=1, asker=answerer, client="c")
    with pytest.raises(SystemExit):
        R.ask(path, out, model="m", effort="high", asker=answerer, client="c")


def test_a_bad_answer_is_asked_once_more_then_counted(tmp_path):
    calls = []

    def bad(system, message, **_):
        calls.append(1)
        return {"text": "no", "in": 1, "out": 1}
    path, out = verses(tmp_path), tmp_path / "out"
    got = R.ask(path, out, model="m", effort="low", asker=bad, client="c", workers=1)
    assert len(calls) == 8 and got["not answered"] == 4
    assert R.build(path, out)["verses left out, not answered"] == 2


def test_the_run_stops_at_a_limit_and_keeps_nothing_false(tmp_path):
    def limit(*_, **__):
        raise claude_cli.Stopped("limit")
    path, out = verses(tmp_path), tmp_path / "out"
    got = R.ask(path, out, model="m", effort="low", asker=limit, client="c", workers=1)
    assert got["stopped"] and got["held"] == 0


def test_a_real_text_needs_a_ledger_and_its_chapters(tmp_path):
    path = verses(tmp_path, made_up=False, material="text/x", tag="t", chapters=["MAT.1"])
    with pytest.raises(SystemExit):
        R.ask(path, tmp_path / "out", model="m", effort="low", asker=answerer, client="c")
    assert not (tmp_path / "out").exists()
    with pytest.raises(SystemExit):
        R.load(verses(tmp_path, made_up=False, material="text/x", tag="t", chapters=["MAT.2"]))


def test_report_of_the_program():
    good = {"subtype": "success", "result": "a", "usage": {"input_tokens": 2, "cache_creation_input_tokens": 3, "output_tokens": 4}, "modelUsage": {"m": {"outputTokens": 4}}}
    assert claude_cli.read(json.dumps(good), "m") == {"text": "a", "in": 5, "out": 4}
    with pytest.raises(claude_cli.OtherModel):
        claude_cli.read(json.dumps(good), "n")
    with pytest.raises(claude_cli.Stopped):
        claude_cli.read(json.dumps({**good, "is_error": True}), "m")


def test_keys_are_taken_out_of_the_environment():
    assert claude_cli.environment({"ANTHROPIC_API_KEY": "x", "CLAUDE_CODE_USE_BEDROCK": "1", "PATH": "p"}) == {"PATH": "p"}
