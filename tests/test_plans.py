"""Plan files and the seven guards (lashon.plans): each guard fails when it is broken; a past trial as a plan file
gives its recorded verdict."""
import copy
import json

import pytest

from lashon import plans as P
from lashon.ledger.ledger import Ledger

A, B_ = ["MAT.1", "MAT.2"], ["MAT.3", "MAT.4"]


def base_plan():
    return {
        "schema": P.SCHEMA, "id": "trial-1", "question": "does-it-gain", "kind": "adoption",
        "statement": "does the change raise precision", "reading": "strict",
        "material": [
            {"name": "ref/half-a", "text": "xxx_ed", "route": "heb_scg", "chapters": A, "link_source": "run:1", "use": "find"},
            {"name": "ref/half-b", "text": "xxx_ed", "route": "heb_scg", "chapters": B_, "link_source": "run:1", "use": "confirm"}],
        "reach": {"floor": 200, "counted": {"heb_scg/negation": 340, "heb_scg/article": 12}},
        "edits": ["rule-7"], "budget": {"language": "xxx", "verses": 100},
        "bars": [{"name": "a1", "bar": "adoption_a1", "args": {"builds": "$builds"}},
                 {"name": "reach", "bar": "reach_floor", "args": {"changed": "$changed"}}],
        "verdicts": {"adopted": ["a1", "reach"]}, "outcomes": {"adopted": "true: the switch is offered; false: dropped"},
    }


GOOD = {"builds": [{"gain": 0.010, "interval": [0.004, 0.016], "p": 0.002},
                   {"gain": 0.012, "interval": [0.005, 0.020], "p": 0.001}], "changed": 340,
        "changed_by_cause": {"rule-7": 340}}


@pytest.fixture
def world(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    ledger.add_tag("does-it-gain", "does a change raise precision on held-back verses", "the plan reader")
    ledger.add_tag("other", "another question", "the plan reader")
    ledger.add_material("ref/half-a", "reference", "open", text="xxx_ed", route="heb_scg", chapters=A)
    ledger.add_material("ref/half-b", "reference", "fresh", text="xxx_ed", route="heb_scg", chapters=B_)
    ledger.add_budget("xxx", 150, "the held-back verses of xxx_ed")

    def write(plan, name="plan.json"):
        path = tmp_path / name
        path.write_text(json.dumps(plan), encoding="utf-8")
        return path
    return ledger, write, tmp_path


def refused(guard, call, *args, **kwargs):
    with pytest.raises(P.Refused, match=f"guard {guard}:"):
        call(*args, **kwargs)


def test_a_plan_counts_once_and_leaves_a_structured_record(world):
    ledger, write, root = world
    path = write(base_plan())
    P.register(ledger, path)
    record = P.record_count(ledger, path, GOOD, "the counter", "2026-12-15", root)
    assert record["verdicts"] == {"adopted": True} and record["countable"] == ["heb_scg/negation"]
    assert all(set(m) >= {"text", "route", "chapters", "link_source"} for m in record["material"])       # guard 6
    assert ledger.budget("xxx") == {"total": 150, "spent": 100, "left": 50}
    assert [e["kind"] for e in ledger.reads("ref/half-b")] == ["count"]
    assert [e["event"] for e in ledger.plan_history("trial-1")] == ["debit", "plan", "verdict"]
    refused(3, P.record_count, ledger, path, GOOD, "the counter", "2026-12-15", root)                    # a second count
    refused(3, P.register, ledger, write(dict(base_plan(), reading="lenient")))                          # a change after it


def test_guard_1_held_back_material_was_read(world):
    ledger, write, root = world
    ledger.add_read("ref/half-b", "other", "someone", "2026-12-01", chapters=["MAT.3"], owner_word="yes")
    path = write(base_plan())
    P.register(ledger, path)
    refused(1, P.before_count, ledger, path, root)


def test_guard_1_find_and_confirm_overlap_or_confirm_missing(world):
    _, write, _ = world
    plan = base_plan()
    plan["material"][1]["chapters"] = ["MAT.2", "MAT.3"]
    refused(1, P.load, write(plan))
    sweep = dict(base_plan(), kind="sweep", family={"correction": "holm", "alpha": 0.05, "over": "all candidates"})
    sweep["material"] = sweep["material"][:1]
    refused(1, P.load, write(sweep))


def test_guard_1_the_program_names_what_it_may_not(world):
    ledger, write, root = world
    (root / "method.py").write_text("open('local/family-internal/grammar/xxx.json')\n", encoding="utf-8")
    plan = dict(base_plan(), program={"files": [{"path": "method.py", "sha256": P.sha256(root / "method.py")}]})
    path = write(plan)
    P.register(ledger, path)
    refused(1, P.before_count, ledger, path, root)
    plan["may_name"] = [{"name": "family-internal/grammar", "reason": "the plan checks this grammar file's own rows"}]
    path2 = write(plan)
    P.register(ledger, path2)                                    # the one revision
    assert P.before_count(ledger, path2, root)["id"] == "trial-1"


def test_guard_1_sealed_and_closed_material(world):
    ledger, write, root = world
    ledger.set_state("ref/half-b", "sealed", "the test")
    path = write(base_plan())
    P.register(ledger, path)
    refused(1, P.before_count, ledger, path, root)
    assert P.before_count(ledger, path, root, sealed_registration="run-1")
    ledger.set_state("ref/half-b", "closed", "the test")
    refused(1, P.before_count, ledger, path, root, sealed_registration="run-1")


def test_guard_2_the_plan_changed_after_registration(world):
    ledger, write, root = world
    path = write(base_plan())
    refused(2, P.before_count, ledger, path, root)               # never registered
    P.register(ledger, path)
    write(dict(base_plan(), reading="lenient"))                  # the same file, edited afterwards
    refused(2, P.before_count, ledger, path, root)


def test_guard_3_one_revision_at_most(world):
    ledger, write, _ = world
    P.register(ledger, write(base_plan()))
    refused(3, P.register, ledger, write(base_plan()))           # the same version again
    P.register(ledger, write(dict(base_plan(), reading="lenient")))
    refused(3, P.register, ledger, write(dict(base_plan(), reading="unordered")))
    assert ledger.budget("xxx")["spent"] == 100                  # debited once, not per version


def test_guard_4_reach(world):
    _, write, _ = world
    plan = base_plan()
    del plan["reach"]
    refused(4, P.load, write(plan))
    plan["reach"] = {"floor": 200, "counted": {"heb_scg/negation": 150}}
    refused(4, P.load, write(plan))


def test_guard_5_an_undeclared_cause(world):
    ledger, write, root = world
    path = write(base_plan())
    P.register(ledger, path)
    refused(5, P.record_count, ledger, path, dict(GOOD, changed_by_cause={"rule-7": 338, "a new tokenizer": 2}),
            "the counter", "2026-12-15", root)
    assert not ledger.verdicts("trial-1") and not ledger.reads("ref/half-b")       # nothing was entered


def test_guard_6_material_without_its_link_source(world):
    _, write, _ = world
    plan = base_plan()
    del plan["material"][0]["link_source"]
    refused(6, P.load, write(plan))


def test_guard_7_family_and_budget(world):
    ledger, write, _ = world
    sweep = dict(base_plan(), kind="sweep")
    refused(7, P.load, write(sweep))                             # many candidates, no correction stated
    plan = base_plan()
    del plan["budget"]
    refused(7, P.load, write(plan))
    refused(7, P.register, ledger, write(dict(base_plan(), budget={"language": "xxx", "verses": 151})))


def test_a_past_trial_as_a_plan_file_gives_its_recorded_verdict(world):
    """source_classes_v1 step C1 (counted once, 2026-12-12): two sides, Holm over both, kinds within the allowance."""
    ledger, write, root = world
    for side in ("hbo", "grc"):
        ledger.add_material(f"clear/eng/c1-{side}", "reference", "fresh", text="eng_BSB", route=side, chapters=["LUK.1"])
    ledger.add_tag("trust-lists", "does a trust model with the table's lists score links better", "the plan reader")
    side = lambda s: {"name": f"clear/eng/c1-{s}", "text": "eng_BSB", "route": s, "chapters": ["LUK.1"],
                      "link_source": "published + one fresh run", "use": "whole"}
    plan = {
        "schema": P.SCHEMA, "id": "source-classes-c1", "question": "trust-lists", "kind": "given_rule",
        "statement": "the table's lists against the hand lists", "reading": "precision at the build's recall - .01",
        "material": [side("hbo"), side("grc")],
        "reach": {"floor": 200, "counted": {"hbo": 304, "grc": 203}},
        "bars": [{"name": "t1_hbo", "bar": "adoption_a1", "args": {"builds": "$hbo.builds"}},
                 {"name": "t1_grc", "bar": "adoption_a1", "args": {"builds": "$grc.builds"}},
                 {"name": "holm", "bar": "holm", "args": {"pvalues": {"hbo": "@t1_hbo.p", "grc": "@t1_grc.p"}}},
                 {"name": "t2_hbo", "bar": "a2_component",
                  "args": {"gains": "$hbo.preposition", "noise": 0.0025, "least_allowance": 0.005}}],
        "verdicts": {"hbo": ["t1_hbo", "holm.members.hbo", "t2_hbo"], "grc": ["t1_grc", "holm.members.grc"]},
        "outcomes": {"hbo": "adopted alone if it holds", "grc": "adopted alone if it holds"},
    }
    results = {"hbo": {"builds": [{"gain": 0.0001, "interval": [-0.0005, 0.0005], "p": 0.767},
                                  {"gain": -0.0001, "interval": [-0.0007, 0.0004], "p": 0.668}],
                       "preposition": [-0.0004, 0.0]},
               "grc": {"builds": [{"gain": 0.0004, "interval": [-0.0009, 0.0010], "p": 0.896},
                                  {"gain": -0.0004, "interval": [-0.0011, 0.0005], "p": 0.337}]}}
    path = write(plan, "c1.json")
    P.register(ledger, path)
    record = P.record_count(ledger, path, results, "the counter", "2026-12-12", root)
    assert record["verdicts"] == {"hbo": False, "grc": False}                       # as recorded: not adopted
    assert record["bars"]["t2_hbo"]["holds"] and record["bars"]["holm"]["members"]["grc"]["level"] == 0.05
    assert copy.deepcopy(ledger.verdicts("source-classes-c1")[0]["record"]) == record
