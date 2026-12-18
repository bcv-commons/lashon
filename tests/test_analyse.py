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
    assert c["material"] == "text/abc" and c["settings"] == analyse.SETTINGS and "other" not in c and "marks" not in c
    assert c["folder"].endswith("/out/abc") and c["first"] == ["split"]
    assert analyse.configuration(tmp_path / "usj-abc", "abc", tmp_path, SOURCE, marks="drop", rounds=5)["settings"]["max_rounds"] == 5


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
    assert "| subject | before the verb |" in said and "| object | before the verb |" in said
    assert truth["between"] in said and all(w in said for w in truth["helpers"].values())
    assert 'a verb with "he, she, it"' in said and "to go" in said and "Nobody has checked it" in said


def test_without_a_command_it_explains_itself(capsys):
    assert main([]) == 2 and "analyse TEXT" in capsys.readouterr().out
