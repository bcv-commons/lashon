"""The single command: its configuration, its refusals, and the report made from the parts of a finished analysis."""
import json

import pytest

from lashon import analyse
from lashon.__main__ import main
from lashon.loop import account as A, invented, model as M, run as R
from test_loop import ONE, true_state

SOURCE = {"name": "x", "trees": "t", "spine": "s", "pairs": "p", "split": "d", "ledger": "l", "tag": "g", "books": ["MAT"], "unread": ["MAT 2"], "aligner": "a", "other": 1}


def text(tmp_path):
    folder = tmp_path / "usj-abc"
    folder.mkdir()
    (folder / "41-MAT.json").write_text("{}")
    return folder


def test_the_configuration_needs_only_the_text_and_a_name(tmp_path):
    c = analyse.configuration(text(tmp_path), "abc", tmp_path / "out", SOURCE)
    assert c["material"] == "text/abc" and c["settings"] == {**analyse.SETTINGS, "listed": True} and "other" not in c and "marks" not in c
    assert c["folder"].endswith("/out/abc") and c["first"] == ["split"]
    assert analyse.configuration(tmp_path / "usj-abc", "abc", tmp_path, SOURCE, marks="drop", rounds=5)["settings"]["max_rounds"] == 5
    assert "listed" not in analyse.configuration(tmp_path / "usj-abc", "abc", tmp_path, {**SOURCE, "listed": False})["settings"]


@pytest.mark.parametrize("name, source, said", [("a/b", SOURCE, "name"), ("abc", {k: v for k, v in SOURCE.items() if k != "unread"}, "unread")])
def test_it_refuses(tmp_path, name, source, said):
    with pytest.raises(SystemExit, match=said):
        analyse.configuration(text(tmp_path), name, tmp_path, source)


def test_no_books_and_no_source_file(tmp_path):
    with pytest.raises(SystemExit, match="no books"):
        analyse.configuration(tmp_path, "abc", tmp_path, SOURCE)
    with pytest.raises(SystemExit, match="no source file"):
        analyse.source_file(tmp_path / "none.yaml")


def test_other_settings_under_the_same_name_are_refused(tmp_path):
    import yaml
    where, folder = tmp_path / "source.yaml", text(tmp_path)
    where.write_text(yaml.safe_dump(SOURCE))
    (tmp_path / "abc").mkdir()
    (tmp_path / "abc/config.yaml").write_text("name: something else\n")
    with pytest.raises(SystemExit, match="other settings"):
        analyse.run(folder, "abc", out=tmp_path, source=where)


def test_the_report_says_what_was_found(tmp_path):
    verses, truth = invented.make(411, order="SOV", verses=500, helper=.8)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    now = reader.settle(true_state(verses, truth))
    now = reader.settle(R.changed(now["state"], R.propose_company(reader, now)), hot=False)
    reader.close()
    fit = {"saved": .5}
    (tmp_path / "result.json").write_text(json.dumps({"left out": 5, "results": {"start 0": {"state": now["state"], "unread text": fit}, "mixed up": {"unread text": {"saved": 0.0}}}}))
    a = A.account(verses, now["state"], reader.base, reader.seen)
    (tmp_path / "account.json").write_text(json.dumps({"read": a, "left out": a, "mixed up": A.account(invented.mixed(verses, 1), now["state"], reader.base, reader.seen)}))
    said = analyse.write("abc", tmp_path, verses, {"v0": "to go"})
    assert "said as a word of its own\n\nWhere" not in said
    assert "| subject | before the verb |" in said and "| object | before the verb |" in said
    assert truth["between"] in said and all(w in said for w in truth["helpers"].values())
    assert 'a verb with "he, she, it"' in said and "to go" in said and "Nobody has checked it" in said


def test_the_report_shows_the_words_for_a_person():
    import pathlib, tempfile
    state = M.empty()
    state["rows"] = {"n0": {"abc": 9}, "@3p!": {"x": 1}, "@1s": {"mei": 7, "ne": 2}}
    kit = {"letters, shares": {}, "source words, shares": {}, "clauses closed, share": 0.0, "silent lexemes": [], "open words, commonest": [], "gaps by lexeme, commonest": []}
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        (folder / "result.json").write_text(json.dumps({"left out": 5, "results": {"start 0": {"state": state, "unread text": {"saved": .5}}}}))
        (folder / "account.json").write_text(json.dumps({"read": kit, "left out": kit, "mixed up": kit}))
        said = analyse.write("abc", folder, [{"id": "1", "src": [("n0", "S", "n:s:", "a", "aS", (), -1)], "tgt": ["abc"]}], {})
    assert "| I | mei (7), ne (2) |\n| they, as a command | x (1) |" in said and "| n0 | abc (9) |" in said and "@" not in said


def test_without_a_command_it_explains_itself(capsys):
    assert main([]) == 2 and "analyse TEXT" in capsys.readouterr().out


@pytest.mark.parametrize("after, kept", [(90, True), (110, False)])
def test_the_second_stage_is_kept_only_where_the_text_gets_shorter(tmp_path, monkeypatch, capsys, after, kept):
    import yaml
    say = lambda folder, bits: (folder / "result.json").write_text(json.dumps({"results": {"start 0": {"bits": {"total": bits}}}}))
    folder, config = tmp_path / "abc", {"folder": str(tmp_path / "abc"), "settings": {"company": True}, "first": ["split"], "guess": True}
    (folder / "first").mkdir(parents=True)
    say(folder, 100)
    asked = []
    monkeypatch.setattr(analyse.loop, "real", lambda where: (asked.append(yaml.safe_load(where.read_text())), say(where.parent, after)))
    then, where, file = analyse.second_stage(config, folder, folder / "config.yaml", ["persons"])
    assert (where == folder / "inside") is kept and file == where / "config.yaml" and then["folder"] == str(where)
    assert asked[0]["first"] == [str(folder / "start-0/state.json")] and asked[0]["silent"] == ["persons"] and asked[0]["settings"] == {"company": True, "climb": 0, "twin": False}
    assert (folder / "inside/first").is_dir() and config["first"] == ["split"]
    analyse.second_stage(config, folder, folder / "config.yaml", ["persons"])
    assert len(asked) == 1 and "room with them" in capsys.readouterr().out


@pytest.mark.parametrize("after, pieces, kept", [(90, {"": 5, "wa": 3}, True), (90, {"": 5}, False), (110, {"": 5, "wa": 3}, False)])
def test_the_third_stage_is_kept_only_where_pieces_are_in_use_and_the_text_gets_shorter(tmp_path, monkeypatch, after, pieces, kept):
    say = lambda folder, bits: (folder / "result.json").write_text(json.dumps({"results": {"start 0": {"bits": {"total": bits}, "state": {"mids": {"front|v": {"li": 9}, "front|v+": pieces}}}}}))
    folder = tmp_path / "abc"
    folder.mkdir()
    say(folder, 100)
    monkeypatch.setattr(analyse.loop, "real", lambda where: say(where.parent, after))
    config = {"folder": str(folder), "settings": {"company": True}, "silent": ["persons"]}
    then, where, _ = analyse.third_stage(config, folder, folder / "config.yaml")
    assert (where == folder / "rows") is kept and (then["settings"].get("chain") is True) is kept and then["silent"] == ["persons"]


def test_a_cut_made_elsewhere_is_the_first_guess(tmp_path):
    import json
    from lashon.loop import first
    cut = tmp_path / "cut.json"
    cut.write_text(json.dumps({"walked": ["", "walk", "ed"], "odd": ["", "", ""]}), encoding="utf-8")
    verses = [{"tgt": ["walked", "odd", "home"], "src": []}]
    assert first.given(verses, cut)[0]["tgt"] == ["walk", "odd", "home"] and verses[0]["tgt"][0] == "walked"
