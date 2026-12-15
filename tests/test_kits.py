"""Language kits: the reader, and for every kit the check that it gives what the alignment project's switch configuration holds."""
import json

import pytest

from lashon import kits
from lashon.base.config import ANAF_ROOT


def test_every_kit_loads_and_names_a_format_the_reader_knows():
    assert "hin" in kits.available()
    for iso in kits.available():
        k = kits.load(iso)
        assert k.meta["kit"] == iso and str(k.meta["format"]) in kits.FORMATS
        for r in k.repairs:
            assert r.get("measured_on") or r.get("described_on"), (iso, r.get("id"))


def test_hindi_kit_equals_the_alignment_projects_configuration():
    cfg_file = ANAF_ROOT / "config" / "language_switches.json"
    if not cfg_file.exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    for switch, got in kits.switches("hin").items():
        want = cfg[switch]["hin"]
        assert got["value"] == want["value"], switch
        assert got["measured_on"] == sorted(want["measured_on"]), switch
        if "table" in want:
            table = json.loads((ANAF_ROOT / want["table"]).read_text(encoding="utf-8"))
            assert got["list"] == frozenset(table["aux"]), switch
            assert len(got["list"]) == 26
    # repairs.yaml beyond the switch value: the setting the builder's code fixes, and the places it was measured on
    from lashon.repairs import verb_complex as vcx
    r = kits.load("hin").repair("verb_complex")
    assert r["setting"]["max_tail"] == vcx.MAX_TAIL and r["kind"] == "move"
    assert {(m["text"], m["route"]) for m in r["measured_on"]} == {("HINIRV", "grc"), ("HINIRV", "tanakh")}
    assert "verb_complex_v1" in r["verdict"] and "verb_complex_pooled_v1" in r["verdict"]
    assert set(kits.switches("hin")) == {s for s, langs in cfg.items() if not s.startswith("_") and "hin" in langs}


def test_items_tsv_rows_have_every_column():
    for iso in kits.available():
        rows = (kits.load(iso).path / "record" / "items.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")
        n = len(rows[0].split("\t"))
        assert rows[0].split("\t")[-1] == "carried_by"
        assert all(len(r.split("\t")) == n for r in rows), iso


def test_swahili_kit_equals_the_alignment_projects_configuration():
    cfg_file = ANAF_ROOT / "config" / "language_switches.json"
    if not cfg_file.exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    got = kits.switches("swh")
    assert set(got) == {s for s, langs in cfg.items() if not s.startswith("_") and "swh" in langs}
    for switch, g in got.items():
        want = cfg[switch]["swh"]
        assert g["value"] == want["value"] and g["measured_on"] == sorted(want["measured_on"]), switch
    r = kits.load("swh").repair("kind_mismatch")
    assert r["kind"] == "remove" and r["measured_on"] == [{"text": "swh_ulb", "route": "heb_scg"}]
    assert kits.load("swh").published_as("swh_ulb", "heb_scg") == "swh-hm_ulb"
    assert kits.load("swh").published_as("swh_ulb", "grc") == "swh_ulb"


def test_switch_reader_takes_the_kit_first_and_gives_the_same_settings(monkeypatch):
    from lashon.repairs import language_switches as lsw
    if not (ANAF_ROOT / "config" / "language_switches.json").exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    for iso in kits.available():
        for name in kits.switches(iso):
            monkeypatch.delenv("ALIGNER_KITS", raising=False)
            kit = (lsw.setting(name, iso), lsw.measured_on(name, iso), lsw.source(name, iso))
            monkeypatch.setenv("ALIGNER_KITS", "0")
            cfg = (lsw.setting(name, iso), lsw.measured_on(name, iso), lsw.source(name, iso))
            assert kit[0] == cfg[0] and sorted(kit[1]) == sorted(cfg[1]), (iso, name)
            assert kit[2] == f"lashon kit {iso}" and cfg[2] == "config"
    monkeypatch.delenv("ALIGNER_KITS", raising=False)
    from lashon.repairs import kind_mismatch
    assert kind_mismatch.enabled("swh") == "drop+mark"
    monkeypatch.setenv("ALIGNER_KIND_MISMATCH", "0")
    assert kind_mismatch.enabled("swh") is None


def test_noun_tables_are_the_copied_files():
    import csv, hashlib
    for iso in kits.available():
        for n in kits.load(iso).meta.get("nouns") or []:
            if "copied_from" not in n:
                continue
            p = kits.load(iso).path / n["file"]
            assert hashlib.sha256(p.read_bytes()).hexdigest()[:12] == n["copied_from"]["sha256"], p
            head = next(csv.reader(open(p, encoding="utf-8"), delimiter="\t"))
            assert all(c in head for c in n["columns"]) and "class_agreement_filled_by" not in head


def test_swahili_fills_give_the_noun_tables_version_5_1():
    import csv
    v51 = ANAF_ROOT / "pipeline" / "work" / "noun-roles-v5.1" / "two_columns"
    if not v51.exists():
        pytest.skip("the noun tables v5.1 are not on this machine")
    k = kits.load("swh")
    assert any(o["file"] == "nouns/swh_ulb.fills.tsv" and o["licence"] == "CC-BY-SA-4.0" for o in k.meta["other_licences"])
    fills = {(r["surface"], r["arm"]): r["class_agreement"] for r in csv.DictReader(open(k.path / "nouns/swh_ulb.fills.tsv", encoding="utf-8"), delimiter="\t")}
    for arm, f in (("all", "swh_ulb.classes.tsv"), ("nosubj", "swh_ulb.classes.nosubj.tsv")):
        base = list(csv.DictReader(open(k.path / "nouns" / f, encoding="utf-8"), delimiter="\t"))
        want = list(csv.DictReader(open(v51 / f"swh_ulb.{arm}.tsv", encoding="utf-8"), delimiter="\t"))
        for r, w in zip(base, want, strict=True):
            got = fills.get((r["surface"], arm))
            assert (got or r["class_agreement"]) == w["class_agreement"] and (got is not None) == (w["class_agreement_filled_by"] == "P1")


def test_every_kit_equals_the_alignment_projects_configuration():
    cfg_file = ANAF_ROOT / "config" / "language_switches.json"
    if not cfg_file.exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    for iso in kits.available():
        got = kits.switches(iso)
        assert set(got) == {s for s, langs in cfg.items() if not s.startswith("_") and iso in langs}, iso
        for switch, g in got.items():
            want = cfg[switch][iso]
            measured = want.get("measured_on") or ([want["fitted_on"]] if want.get("fitted_on") else [])
            assert g["value"] == want["value"] and g["measured_on"] == sorted(measured), (iso, switch)
            if "table" in want:
                table = json.loads((ANAF_ROOT / want["table"]).read_text(encoding="utf-8"))
                if "aux" in table:
                    assert g["list"] == frozenset(table["aux"]), (iso, switch)
                else:
                    data = table.get("forms", {k: v for k, v in table.items() if not k.startswith("_")})
                    assert g["table"] == data, (iso, switch)


def test_english_kit_beyond_the_switch_values():
    cfg_file = ANAF_ROOT / "config" / "language_switches.json"
    if not cfg_file.exists():
        pytest.skip("the alignment project's configuration is not on this machine")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    k = kits.load("eng")
    # the trust model: every field the builder reads equals the configuration's model
    want = json.loads((ANAF_ROOT / cfg["trust_score"]["eng"]["model"]).read_text(encoding="utf-8"))
    got = json.loads((k.path / k.repair("trust_score")["setting"]["model"]).read_text(encoding="utf-8"))
    assert {f: got[f] for f in want if f != "_doc"} == {f: v for f, v in want.items() if f != "_doc"}
    assert k.repair("trust_score")["setting"]["lists"] == want["lists"] == "hand-2"
    # each reattach rule is named once, on the route of the source grammar it reads
    from lashon.repairs import small_word_reattach as swr
    rr = k.repair("reattach")["rules"]
    assert [r["rule"] for r in rr] == k.repair("reattach")["setting"]["value"] and all(r["rule"] in swr.RULES for r in rr)
    assert {r["rule"]: r["route"] for r in rr} == {"of-construct": "tanakh", "the-construct": "tanakh", "possessive-suffix": "tanakh",
                                                  "possessive-pronoun": "grc", "of-genitive-np": "grc"}
    # the described repair carries no measurement; the Hebrew-only repair names its route
    assert "measured_on" not in k.repair("shared_target_low") and k.repair("shared_target_low")["described_on"]
    assert k.repair("verb_article_drop")["acts_on"] == ["tanakh"]
    # every text has rows, and only eng_BSB is anything but carried
    rows = [r.split("\t") for r in (k.path / "record" / "items.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]]
    assert {r[3] for r in rows} == {t["id"] for t in k.meta["texts"]}
    assert {r[3] for r in rows if r[5] != "carried"} == {"eng_BSB"}


def test_every_kits_fills_give_the_noun_tables_version_5_1():
    import csv
    v51 = ANAF_ROOT / "pipeline" / "work" / "noun-roles-v5.1" / "two_columns"
    if not v51.exists():
        pytest.skip("the noun tables v5.1 are not on this machine")
    for iso in kits.available():
        k = kits.load(iso); nouns = k.meta.get("nouns") or []
        fl = next((n for n in nouns if n["file"].endswith(".fills.tsv")), None)
        if not fl:
            continue
        assert any(o["file"] == fl["file"] and o["licence"] == "CC-BY-SA-4.0" for o in k.meta["other_licences"]), iso
        fills = {(r["surface"], r["arm"]): r["class_agreement"] for r in csv.DictReader(open(k.path / fl["file"], encoding="utf-8"), delimiter="\t")}
        text = fl["text"]
        for arm, f in (("all", f"{text}.classes.tsv"), ("nosubj", f"{text}.classes.nosubj.tsv")):
            base = list(csv.DictReader(open(k.path / "nouns" / f, encoding="utf-8"), delimiter="\t"))
            want = list(csv.DictReader(open(v51 / f"{text}.{arm}.tsv", encoding="utf-8"), delimiter="\t"))
            for r, w in zip(base, want, strict=True):
                got = fills.get((r["surface"], arm))
                assert (got or r["class_agreement"]) == w["class_agreement"], (iso, r["surface"])
                assert (got is not None) == (w["class_agreement_filled_by"] == "P1"), (iso, r["surface"])


def test_record_names_the_kit_version_and_the_files_a_builder_reads():
    from lashon import kits
    got = kits.record("hin")
    assert got["version"].startswith("2026-") and got["format"] == "0.6"
    assert set(got["files"]) == {"kit.yaml", "repairs.yaml", "lists/helper_verbs.json"}
    assert all(len(v) == 64 for v in got["files"].values())
    assert "lists/grammar_words.json" in kits.record("eng")["files"]


def test_sweep_facts_are_the_held_rows_of_the_tested_list():
    import csv
    read = lambda p: list(csv.DictReader(open(p, encoding="utf-8"), delimiter="\t"))
    seen = 0
    for iso in kits.available():
        k = kits.load(iso)
        for p in sorted((k.path / "associations").glob("*.tsv")):
            seen += 1
            facts, tested = read(p), read(k.path / "record" / "associations" / f"{p.stem}.tested.tsv")
            assert "associations" in k.meta["skippable"] and str(k.meta["format"]) != "0.6"
            assert facts == [{c: v for c, v in r.items() if c != "outcome"} for r in tested if r["outcome"] == "held"]
            assert {r["evidence"] for r in tested} == {"development"} and {r["position"] for r in tested} <= {"word", "prefix", "suffix"}
            assert all((r["outcome"] == "not testable") == (int(r["verses_confirm"]) < 8) for r in tested)
            verdict = next(r["verdict"] for r in read(k.path / "record" / "items.tsv") if r["file"] == f"associations/{p.name}")
            held, n = len(facts), sum(r["outcome"] != "not testable" for r in tested)
            assert f"{n} tested, {held} held, {n - held} not held" in verdict and "not on file history" in verdict
            copy = json.loads((k.path / "record" / "verdicts" / f"{facts[0]['plan']}.json").read_text(encoding="utf-8"))
            assert copy["verdicts"]["ot_holds_on_untouched_text"] is True and len(copy["chapters"]["tanakh"]["confirming part (reserve 1)"]) == 46
            named = {o["file"]: o["licence"] for o in k.meta["other_licences"]}
            assert named[f"associations/{p.name}"] == named[f"record/associations/{p.stem}.tested.tsv"] == "CC-BY-SA-4.0"
            assert not any(f.startswith("associations/") for f in kits.record(iso)["files"])
    assert seen == 2
