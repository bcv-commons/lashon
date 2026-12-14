"""The sealed runner (lashon.sealed.runner): what it refuses, and that only the registered table comes out."""
import json

import pytest

from lashon.sealed import runner as R

PROGRAM = '''
import json, sys
rules = open(sys.argv[1], encoding="utf-8").read().split()
print("SECRET", rules)                                   # a program that prints what it read
json.dump({"decoded": {"rules": len(rules), "tables": 3}, "unread": {"rules": 0, "tables": 12}}, open("table.json", "w"))
'''


def setup(tmp_path, program=PROGRAM, **changes):
    (tmp_path / "prog").mkdir()
    (tmp_path / "sealed").mkdir()
    (tmp_path / "prog" / "count.py").write_text(program, encoding="utf-8")
    (tmp_path / "sealed" / "rules.txt").write_text("alpha beta gamma delta epsilon zeta eta", encoding="utf-8")
    reg = {
        "schema": R.SCHEMA, "id": "test-run-1", "question": "decode-coverage", "plan": "plan-x sha256 0000",
        "reader_pass": "reader overview of 2026-12-14", "owner_green_light": "owner, 2026-12-14",
        "program": {"files": [{"path": "prog/count.py", "sha256": R.sha256(tmp_path / "prog" / "count.py")}],
                    "entry": "prog/count.py", "args": ["{input:rules}"]},
        "inputs": [{"name": "rules", "path": "sealed/rules.txt", "sha256": R.sha256(tmp_path / "sealed" / "rules.txt")}],
        "result_folder": "sealed/results/test-run-1",
        "table": {"rows": ["decoded", "unread"], "columns": ["rules", "tables"]},
        "error_classes": ["new_table"],
    }
    reg.update(changes)
    file = tmp_path / "registration.json"
    file.write_text(json.dumps(reg), encoding="utf-8")
    return reg, file, tmp_path / "ledger"


def test_a_registered_run_shows_only_the_registered_table(tmp_path, capfd):
    reg, file, ledger = setup(tmp_path)
    assert R.register(ledger, file) == "test-run-1"
    done, text = R.run(ledger, "test-run-1", tmp_path)
    assert done
    assert text.split("\n") == ["         rules  tables", "decoded      7      <5", "unread      <5      12"]
    seen = capfd.readouterr()
    assert "SECRET" not in seen.out + seen.err and "alpha" not in text
    out = tmp_path / "sealed" / "results" / "test-run-1"
    assert "SECRET" in (out / "stdout.txt").read_text()            # what the program printed stays in the sealed folder
    events = [e["event"] for e in R.read_log(ledger)]
    assert events == ["registered", "opening", "closed"]
    closed = R.read_log(ledger)[-1]
    assert closed["status"] == "done" and "table.json" in closed["result_files"]
    assert closed["shown"][1] == ["decoded", "7", "<5"]             # the log holds the table as shown, not the small cells


def test_one_run_per_registration_even_after_a_failure(tmp_path):
    reg, file, ledger = setup(tmp_path, program="import sys; sys.exit(3)")
    R.register(ledger, file)
    assert R.run(ledger, "test-run-1", tmp_path) == (False, "failed: program_error")
    with pytest.raises(R.Refused, match="one run per registration"):
        R.run(ledger, "test-run-1", tmp_path)


def test_unregistered_or_changed_material_is_refused_and_nothing_is_opened(tmp_path):
    reg, file, ledger = setup(tmp_path)
    with pytest.raises(R.Refused, match="no registration"):
        R.run(ledger, "test-run-1", tmp_path)
    R.register(ledger, file)
    with pytest.raises(R.Refused, match="exists"):
        R.register(ledger, file)
    (tmp_path / "prog" / "count.py").write_text(PROGRAM + "\n# changed after the freeze\n", encoding="utf-8")
    with pytest.raises(R.Refused, match="program file differs"):
        R.run(ledger, "test-run-1", tmp_path)
    (tmp_path / "prog" / "count.py").write_text(PROGRAM, encoding="utf-8")
    (tmp_path / "sealed" / "rules.txt").write_text("another file", encoding="utf-8")
    with pytest.raises(R.Refused, match="input differs"):
        R.run(ledger, "test-run-1", tmp_path)
    assert [e["event"] for e in R.read_log(ledger)] == ["registered"]   # refusals open nothing and use nothing up
    assert not (tmp_path / "sealed" / "results").exists()


def test_a_changed_registration_file_is_refused(tmp_path):
    reg, file, ledger = setup(tmp_path)
    R.register(ledger, file)
    stored = ledger / "sealed" / "registrations" / "test-run-1.json"
    reg["table"]["rows"].append("per_rule")
    stored.write_text(json.dumps(reg), encoding="utf-8")
    with pytest.raises(R.Refused, match="not the one that was registered"):
        R.run(ledger, "test-run-1", tmp_path)


def test_a_table_outside_the_registered_layout_is_not_shown(tmp_path):
    leaking = 'import json; json.dump({"decoded": {"rules": 9, "tables": 9}, "rule_17_form": {"rules": 1, "tables": 1}}, open("table.json", "w"))'
    reg, file, ledger = setup(tmp_path, program=leaking)
    R.register(ledger, file)
    assert R.run(ledger, "test-run-1", tmp_path) == (False, "failed: table_layout")
    assert R.read_log(ledger)[-1]["shown"] is None


def test_cells_must_be_whole_numbers_and_missing_table_fails(tmp_path):
    words = 'import json; json.dump({"decoded": {"rules": "alpha", "tables": 9}, "unread": {"rules": 9, "tables": 9}}, open("table.json", "w"))'
    reg, file, ledger = setup(tmp_path, program=words)
    R.register(ledger, file)
    assert R.run(ledger, "test-run-1", tmp_path) == (False, "failed: table_layout")
    reg2, file2, _ = setup(tmp_path / "b" if (tmp_path / "b").mkdir() is None else None, program="pass", id="test-run-2",
                           result_folder="sealed/results/test-run-2")
    R.register(ledger, file2)
    assert R.run(ledger, "test-run-2", tmp_path / "b") == (False, "failed: no_table")


def test_a_program_may_name_only_a_registered_error_class(tmp_path):
    named = 'import sys; open("error_class.txt", "w").write("new_table"); sys.exit(1)'
    reg, file, ledger = setup(tmp_path, program=named)
    R.register(ledger, file)
    assert R.run(ledger, "test-run-1", tmp_path) == (False, "failed: new_table")
    other = 'import sys; open("error_class.txt", "w").write("the rule says: alpha"); sys.exit(1)'
    (tmp_path / "c").mkdir()
    reg, file, _ = setup(tmp_path / "c", program=other, id="test-run-3", result_folder="sealed/results/test-run-3")
    R.register(ledger, file)
    assert R.run(ledger, "test-run-3", tmp_path / "c") == (False, "failed: program_error")


def test_a_registration_needs_the_reader_and_the_owner(tmp_path):
    for field in ("reader_pass", "owner_green_light", "question", "plan"):
        reg, file, ledger = setup(tmp_path / field if (tmp_path / field).mkdir() is None else None, **{field: " "})
        with pytest.raises(R.Refused, match=field):
            R.register(ledger, file)
    reg, file, ledger = setup(tmp_path / "x" if (tmp_path / "x").mkdir() is None else None)
    reg["program"]["args"] = ["{input:something_else}"]
    file.write_text(json.dumps(reg), encoding="utf-8")
    with pytest.raises(R.Refused, match="not registered"):
        R.register(ledger, file)


def test_a_changed_log_line_shows(tmp_path):
    reg, file, ledger = setup(tmp_path)
    R.register(ledger, file)
    R.run(ledger, "test-run-1", tmp_path)
    log = ledger / "sealed" / "log.jsonl"
    lines = log.read_text().splitlines()
    log.write_text("\n".join([lines[0], lines[2]]) + "\n")           # the opening removed
    with pytest.raises(R.Refused, match="broken"):
        R.read_log(ledger)


def test_the_command(tmp_path, capsys):
    reg, file, ledger = setup(tmp_path)
    base = ["--ledger", str(ledger), "--root", str(tmp_path)]
    assert R.main(base + ["register", str(file)]) == 0
    assert R.main(base + ["run", "test-run-1"]) == 0
    assert R.main(base + ["run", "test-run-1"]) == 2
    assert R.main(base + ["log"]) == 0
    seen = capsys.readouterr()
    assert "decoded" in seen.out and "refused" in seen.err and "SECRET" not in seen.out
