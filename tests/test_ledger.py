"""The ledger (lashon.ledger): materials, their states, and every read with its question."""
import pytest

from lashon.ledger import chain
from lashon.ledger import ledger as L

JHN = [f"JHN.{c}" for c in range(1, 22)]
SHA = "a" * 64


def fresh(tmp_path):
    led = L.Ledger(tmp_path / "ledger")
    led.add_tag("link-precision", "are the links right", "plan reader, 2026-12-14")
    led.add_tag("cut-quality", "is the cut right", "plan reader, 2026-12-14")
    led.add_tag(L.PAST, "what another session read before the ledger existed", "plan reader, 2026-12-15")
    led.add_material("ref/swh_ulb/john", "reference", "worn", text="swh_ulb", route="heb_scg", chapters=JHN)
    led.add_material("ref/sna_bib/sample", "reference", "fresh", text="sna_bib", route="grc", chapters=["MAT.1", "MAT.2"])
    led.add_material("tbta/tgl/2026-12-05", "rule_table", "sealed", origin="tbta", sha256=SHA)
    led.add_material("closed/swh/mrk", "text", "closed", text="swh_ulb", chapters=["MRK.1"])
    led.add_material("lexicon/tbta/swh", "lexicon", "worn", origin="tbta")
    return led


def test_was_it_read_and_for_which_question(tmp_path):
    led = fresh(tmp_path)
    assert led.reads("ref/swh_ulb/john") == [] and led.unread("ref/swh_ulb/john") == JHN
    led.add_read("ref/swh_ulb/john", L.PAST, "research", "2026-11-28", chapters=["JHN.2", "JHN.4"], source="research RUN.md, John")
    led.add_read("ref/swh_ulb/john", L.PAST, "research", "2026-12-01", chapters=["JHN.2"], source="research RUN.md, John")
    led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14", chapters=["JHN.3"])
    assert led.exposure("ref/swh_ulb/john") == {L.PAST: 2, "cut-quality": 1}
    assert led.exposure("ref/swh_ulb/john", ["JHN.2"]) == {L.PAST: 2}
    assert led.exposure("ref/swh_ulb/john", ["JHN.4", "JHN.3"]) == {L.PAST: 1, "cut-quality": 1}
    assert led.reads("ref/swh_ulb/john", ["JHN.21"]) == []
    assert led.unread("ref/swh_ulb/john") == [c for c in JHN if c not in ("JHN.2", "JHN.3", "JHN.4")]


def test_a_read_of_the_whole_touches_every_chapter(tmp_path):
    led = fresh(tmp_path)
    led.add_read("ref/swh_ulb/john", "link-precision", "lashon", "2026-12-14")
    assert led.unread("ref/swh_ulb/john") == [] and len(led.reads("ref/swh_ulb/john", ["JHN.7"])) == 1
    assert led.unread("lexicon/tbta/swh") is None
    led.add_read("lexicon/tbta/swh", L.PAST, "research", "2026-11-02", source="research register, lexicon")
    assert led.unread("lexicon/tbta/swh") == []


def test_fresh_sealed_and_closed_material(tmp_path):
    led = fresh(tmp_path)
    with pytest.raises(L.Refused, match="fresh material"):
        led.add_read("ref/sna_bib/sample", "link-precision", "lashon", "2026-12-14")
    led.add_read("ref/sna_bib/sample", "link-precision", "research", "2026-12-15", owner_word="the owner, 2026-12-15")
    led.add_read("ref/sna_bib/sample", "link-precision", "lashon", "2026-12-20", plan="phase4-shona", kind="count")
    with pytest.raises(L.Refused, match="sealed material"):
        led.add_read("tbta/tgl/2026-12-05", "cut-quality", "lashon", "2026-12-14")
    led.add_read("tbta/tgl/2026-12-05", "cut-quality", "lashon", "2026-12-14", sealed_run="tgl-decode-1", kind="inventory")
    with pytest.raises(L.Refused, match="closed material"):
        led.add_read("closed/swh/mrk", L.PAST, "lashon", "2026-12-14", owner_word="x", source="y")


def test_an_older_read_is_entered_as_it_happened(tmp_path):
    led = fresh(tmp_path)
    led.add_read("ref/sna_bib/sample", L.PAST, "research", "2026-12-03", source="research ledger, carry check")
    assert led.reads("ref/sna_bib/sample")[0]["when"] == "2026-12-03"


def test_a_source_does_not_open_fresh_or_sealed_material_under_another_tag(tmp_path):
    led = fresh(tmp_path)
    with pytest.raises(L.Refused, match="past-record"):         # a source under another tag: refused, whatever the state
        led.add_read("ref/sna_bib/sample", "link-precision", "lashon", "2026-12-03", source="some record")
    with pytest.raises(L.Refused, match="past-record"):
        led.add_read("tbta/tgl/2026-12-05", "cut-quality", "lashon", "2026-12-03", source="some record")
    with pytest.raises(L.Refused, match="names its source"):    # the tag without a record
        led.add_read("ref/swh_ulb/john", L.PAST, "research", "2026-12-03")
    with pytest.raises(L.Refused, match="names the record"):
        led.add_read("ref/swh_ulb/john", L.PAST, "research", "2026-12-03", source="  ")
    with pytest.raises(L.Refused, match="dated before"):        # nothing read from the ledger's first day on is "past"
        led.add_read("ref/sna_bib/sample", L.PAST, "research", "2026-12-15", source="research RUN.md")
    assert led.reads("ref/sna_bib/sample") == [] and led.reads("tbta/tgl/2026-12-05") == []


def test_a_fresh_piece_becomes_worn_with_a_reason(tmp_path):
    led = fresh(tmp_path)
    with pytest.raises(L.Refused, match="reason"):
        led.set_state("ref/sna_bib/sample", "worn", " ")
    led.set_state("ref/sna_bib/sample", "worn", "phase 4 has counted on it")
    assert led.materials()["ref/sna_bib/sample"]["state"] == "worn"
    led.add_read("ref/sna_bib/sample", "link-precision", "research", "2026-12-21")
    assert [e["event"] for e in led.events()][-2:] == ["state", "read"]


def test_what_is_refused(tmp_path):
    led = fresh(tmp_path)
    for call in (
        lambda: led.add_read("no/such", "cut-quality", "lashon", "2026-12-14"),
        lambda: led.add_read("ref/swh_ulb/john", "a-new-question", "lashon", "2026-12-14"),
        lambda: led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "14 December"),
        lambda: led.add_read("ref/swh_ulb/john", "cut-quality", " ", "2026-12-14"),
        lambda: led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14", chapters=["MAT.1"]),
        lambda: led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14", chapters=["John 3"]),
        lambda: led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14", kind="peek"),
        lambda: led.add_material("ref/swh_ulb/john", "reference", "worn"),
        lambda: led.add_material("x/y", "reference", "unseen"),
        lambda: led.add_material("x/y", "poem", "open"),
        lambda: led.add_tag("cut-quality", "again", "reader"),
        lambda: led.add_tag("new-tag", "meaning", ""),
        lambda: led.set_state("no/such", "worn", "reason"),
        lambda: led.add_seen("no-plan", "a reach count"),
    ):
        before = len(led.events())
        with pytest.raises(L.Refused):
            call()
        assert len(led.events()) == before


def test_a_plan_history_is_what_the_reader_gets(tmp_path):
    led = fresh(tmp_path)
    led.add_plan_version("phase2-sweep", SHA, "first version")
    led.add_seen("phase2-sweep", "reach on swh_ulb half A: 412 places")
    led.add_plan_version("phase2-sweep", "b" * 64, "bar moved")
    history = led.plan_history("phase2-sweep")
    assert [e["event"] for e in history] == ["plan", "seen", "plan"]
    assert history[1]["what"].startswith("reach")


def test_a_changed_line_shows(tmp_path):
    led = fresh(tmp_path)
    led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14")
    lines = led.path.read_text().splitlines()
    led.path.write_text("\n".join(lines[:-1]).replace("worn", "open", 1) + "\n" + lines[-1] + "\n")
    with pytest.raises(chain.Broken):
        led.events()
    with pytest.raises(chain.Broken):
        led.add_tag("another", "meaning", "reader")


def test_the_command(tmp_path, capsys):
    led = fresh(tmp_path)
    led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-14", chapters=["JHN.3"])
    base = ["--ledger", str(tmp_path / "ledger")]
    assert L.main(base + ["reads", "ref/swh_ulb/john"]) == 0
    assert L.main(base + ["reads", "ref/swh_ulb/john", "--chapters", "JHN.9"]) == 0
    assert L.main(base + ["materials"]) == 0 and L.main(base + ["tags"]) == 0 and L.main(base + ["check"]) == 0
    assert L.main(base + ["reads", "no/such"]) == 2
    seen = capsys.readouterr()
    assert "cut-quality" in seen.out and "not read" in seen.out and "sealed" in seen.out and "refused" in seen.err


def test_a_text_read_states_its_chapters(tmp_path):
    led = fresh(tmp_path)
    led.add_material("text/swh_ulb", "text", "open", text="swh_ulb")
    led.add_tag("peer-report", "what a peer says it read", "reader")
    with pytest.raises(L.Refused, match="states its chapters"):
        led.add_read("text/swh_ulb", "cut-quality", "lashon", "2026-12-15")
    with pytest.raises(L.Refused, match="not both"):
        led.add_read("text/swh_ulb", "cut-quality", "lashon", "2026-12-15", chapters=["MAT.5"], whole=True)
    led.add_read("text/swh_ulb", "cut-quality", "lashon", "2026-12-15", chapters=["MAT.5"])
    led.add_read("text/swh_ulb", "cut-quality", "lashon", "2026-12-15", whole=True)
    led.add_read("text/swh_ulb", "cut-quality", "lashon", "2026-12-15", kind="inventory")      # no text is opened
    led.add_read("text/swh_ulb", "peer-report", "anaf", "2026-12-15")                           # entered as stated
    led.add_read("ref/swh_ulb/john", "cut-quality", "lashon", "2026-12-15")                      # not a text
    assert [bool(e["whole"]) for e in led.reads("text/swh_ulb")] == [False, True, False, False]


def test_a_program_keeps_itself_and_writes_its_own_entry(tmp_path):
    from lashon.ledger import run as R
    led = fresh(tmp_path)
    led.add_material("text/swh_ulb", "text", "open", text="swh_ulb")
    program = tmp_path / "prog.py"
    program.write_text("print(1)\n")
    first = R.log_run(tmp_path / "ledger", "text/swh_ulb", "cut-quality", program, ["MAT.6", "MAT.5"], by="prog")
    program.write_text("print(2)\n")                                         # the program grows
    second = R.log_run(tmp_path / "ledger", "text/swh_ulb", "cut-quality", program, ["MAT.5"], by="prog")
    assert first["sha256"] != second["sha256"]
    assert open(first["kept"]).read() == "print(1)\n" and open(second["kept"]).read() == "print(2)\n"
    reads = led.reads("text/swh_ulb")
    assert [e["program"]["sha256"] for e in reads] == [first["sha256"], second["sha256"]]
    assert reads[0]["chapters"] == ["MAT.5", "MAT.6"]
    with pytest.raises(RuntimeError, match="names the chapters"):
        R.log_run(tmp_path / "ledger", "text/swh_ulb", "cut-quality", program, [], by="prog")
    with pytest.raises(L.Refused):                                           # no entry, no run
        R.log_run(tmp_path / "ledger", "text/swh_ulb", "no-such-tag", program, ["MAT.5"], by="prog")
    with pytest.raises(L.Refused, match="program"):
        led.add_read("text/swh_ulb", "cut-quality", "x", "2026-12-15", chapters=["MAT.5"], program={"path": "p"})


def test_threads_of_one_program_may_keep_it_at_the_same_time(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path
    from threading import Barrier

    from lashon.ledger.run import keep
    program = tmp_path / "p.py"; program.write_text("x = 1\n" * 20000, encoding="utf-8")
    for n in range(20):
        b = Barrier(8)
        def one(_): b.wait(); return keep(tmp_path / f"ledger{n}", program)["kept"]
        with ThreadPoolExecutor(8) as x: assert len(set(x.map(one, range(8)))) == 1
        assert [q.name for q in (tmp_path / f"ledger{n}" / "programs").iterdir()] == [Path(keep(tmp_path / f"ledger{n}", program)["kept"]).name]
