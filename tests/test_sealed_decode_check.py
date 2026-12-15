"""lashon.sealed.programs.decode_check: a decoding checked by counts, with its refusals, through the sealed runner."""
import json
import sqlite3

import pytest

from lashon.sealed import runner as R
from lashon.sealed.programs import decode_check as P

BASE = {"rows_per_table": {"Rules_A": 10, "Rules_B": 7, "Rules_C": 0}, "rule_rows": 17, "encoded_values": 1000,
        "complete": 990, "with_residue": 10, "with_open_points": 6, "residue_examples": {"x": ["a rule's text"]}}

DECODER = '''
import json, sys
new = json.load(open(sys.argv[1]))                      # the "project" of the test is the statistics to produce
assert sys.argv[2] == "--ontology"
json.dump({"tables": "RULE CONTENT"}, open("Proj.rules.json", "w"))
json.dump(new, open("Proj.stats.json", "w"))
print("RULE CONTENT printed by the decoder")
'''


def new_stats(**changes):
    out = json.loads(json.dumps(BASE))
    out.update(changes)
    return out


@pytest.mark.parametrize("new, word", [
    (new_stats(), None),
    (new_stats(rows_per_table={"Rules_A": 12, "Rules_B": 7, "Rules_C": 0}, rule_rows=19), None),
    (new_stats(rows_per_table={"Rules_A": 10, "Rules_B": 7, "Rules_C": 0, "Rules_New": 1}), "new_table"),
    (new_stats(rows_per_table={"Rules_A": 10, "Rules_B": 0, "Rules_C": 0}), "table_emptied"),
    (new_stats(rows_per_table={"Rules_A": 10, "Rules_C": 0}), "table_emptied"),
    (new_stats(complete=984), "complete_share_fell"),
    (new_stats(complete=986), None),
])
def test_the_refusal_rule(new, word):
    assert P.refusal(BASE, new) == word


def run(tmp_path, new, decoder=DECODER):
    for name, text in (("decoder.py", decoder), ("project.json", json.dumps(new)), ("base.json", json.dumps(BASE))):
        (tmp_path / name).write_text(text, encoding="utf-8")
    sqlite3.connect(tmp_path / "concepts.sqlite").close()
    (tmp_path / "concepts.sqlite").write_bytes(b"")
    files = {"decoder": "decoder.py", "project": "project.json", "concepts": "concepts.sqlite", "baseline": "base.json"}
    reg = {
        "schema": R.SCHEMA, "id": "decode-test", "question": "decode-coverage", "plan": "test", "reader_pass": "test",
        "owner_green_light": "test",
        "program": {"files": [{"path": "decode_check.py", "sha256": R.sha256(P.__file__)}], "entry": "decode_check.py",
                    "args": ["{input:decoder}", "{input:project}", "{input:concepts}", "{input:baseline}"]},
        "inputs": [{"name": n, "path": p, "sha256": R.sha256(tmp_path / p)} for n, p in files.items()],
        "result_folder": "sealed-out", "table": {"rows": list(P.ROWS), "columns": ["baseline", "new"]},
        "error_classes": ["new_table", "table_emptied", "complete_share_fell", "decoder_error"],
    }
    (tmp_path / "decode_check.py").write_bytes(open(P.__file__, "rb").read())
    (tmp_path / "reg.json").write_text(json.dumps(reg), encoding="utf-8")
    R.register(tmp_path / "ledger", tmp_path / "reg.json")
    return R.run(tmp_path / "ledger", "decode-test", tmp_path)


def test_through_the_runner_only_counts_come_out(tmp_path, capfd):
    done, text = run(tmp_path, new_stats(rule_rows=21, with_open_points=3))
    assert done
    lines = text.split("\n")
    assert lines[0].split() == ["baseline", "new"] and lines[2].split() == ["rule_rows", "17", "21"]
    assert lines[-1].split() == ["with_open_points", "6", "<5"]
    assert "RULE CONTENT" not in text + "".join(capfd.readouterr())
    out = tmp_path / "sealed-out"
    assert (out / "Proj.rules.json").exists() and "RULE CONTENT" in (out / "decoder.stdout.txt").read_text()
    assert "Proj.rules.json" in R.read_log(tmp_path / "ledger")[-1]["result_files"]     # its checksum is in the log


def test_a_refused_decoding_says_one_word(tmp_path):
    assert run(tmp_path, new_stats(complete=900)) == (False, "failed: complete_share_fell")


def test_a_failing_decoder(tmp_path):
    assert run(tmp_path, new_stats(), decoder="import sys; sys.exit(4)") == (False, "failed: decoder_error")
