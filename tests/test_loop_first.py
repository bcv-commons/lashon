"""Starting from something: names by their sound, an earlier kit."""
import json
import random

from lashon.loop import fast, first, invented, model as M, run as R, sounds

ONE = {"workers": 1, "shakes": 0}


def test_names_by_sound():
    assert sounds.sound("Petro") == sounds.sound("Петро") and sounds.sound("Yohana") == "ioana"     # Cyrillic
    verses = [{"src": [("a", "S", "n:s:", 0, "0S", (), -1)], "tgt": t} for t in (["petro", "ali"], ["na", "petro"], ["wote", "petro"])]
    assert sounds.names(verses, {"a": "Petros"}) == {"a": {"petro": 3}}


def test_a_loop_goes_on_from_an_earlier_kit_and_can_be_stopped(tmp_path):
    verses, truth = invented.make(310, verses=400)
    R.loop(verses[:250], tmp_path / "small", {**ONE, "max_rounds": 20})
    at = json.loads((tmp_path / "small/state.json").read_text())
    at["best"] = at["best"] or {"state": at["state"]}
    (tmp_path / "kit.json").write_text(json.dumps(at))
    start = first.state(verses, [tmp_path / "kit.json"])
    whole = R.loop(verses, tmp_path / "whole", {**ONE, "max_rounds": 8}, first=start)
    R.loop(verses, tmp_path / "parts", {**ONE, "max_rounds": 8}, first=start, stop_after=1)
    assert R.loop(verses, tmp_path / "parts", {**ONE, "max_rounds": 8}, first=start) == whole
    rows = whole["state"]["rows"]
    assert len(rows) > 40 and sum(truth["rows"][x] in t for x, t in rows.items()) >= .9 * len(rows)


def test_wrong_guesses_are_dropped(tmp_path):
    verses, truth = invented.make(311, verses=400)
    xs = sorted(truth["rows"])
    wrong = R.changed(M.empty(), [("row", x, truth["rows"][y], 5) for x, y in zip(xs, xs[7:] + xs[:7])])
    rows = R.loop(verses, tmp_path / "w", ONE, first=wrong)["state"]["rows"]
    lead = {x: max(t, key=lambda s: (t[s], s)) for x, t in rows.items()}
    assert sum(lead[x] != truth["rows"][x] for x in lead) <= 3


def test_names_by_sound_are_cheap_and_found_though_rare(tmp_path):
    verses, truth = invented.make(312, verses=300)
    seen = M.occurrences(verses)
    lemmas = {x: w + "s" for x, w in truth["rows"].items() if x[0] == "n" and len(w) > 4}
    rare = [x for x in lemmas if 2 <= seen[x] <= 4]
    ends = [R.loop(verses, tmp_path / name, ONE, lemmas=given)["state"]["rows"] for name, given in (("with", lemmas), ("without", None))]
    right = [sum(truth["rows"][x] in rows.get(x, {}) for x in rare) for rows in ends]
    assert right[0] >= .7 * len(rare) and right[0] > right[1] + 5
    if fast.program():
        slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e}, lemmas) for e in ("python", "rust"))
        state = R.changed(slow.trial(M.empty(), 0), [("row", x, w, 5) for x, w in truth["rows"].items()])
        assert slow.settle(state, False) == quick.settle(state, False)


def test_a_whole_kit_from_links():
    """Right links for half of the words: the stems and the person marks are read from them."""
    import random
    verses, truth = invented.make(313, verses=500, tails=("a", "eni", "wa"))
    rng, found = random.Random(0), {}
    for n, v in enumerate(verses):
        for i, w in enumerate(v["src"]):
            js = [j for j, f in enumerate(v["tgt"]) if truth["rows"][w[M.X]] in f]
            if len(js) == 1 and rng.random() < .5 and js[0] not in {j for (m, _), j in found.items() if m == n}:
                found[n, i] = js[0]
    kit = first.from_links(verses, found)
    verbs = {x: max(t, key=t.get) for x, t in kit["rows"].items() if x[0] == "v" and sum(t.values()) >= 5}
    assert len(verbs) >= 8 and sum(truth["rows"][x] in s for x, s in verbs.items()) >= .9 * len(verbs)
    assert sum(any(e and (p.startswith(e) or e.startswith(p)) for e in kit["edges"].get(f"front|{c}", {})) for c, p in truth["person"].items()) >= 5


def test_split_by_the_word_list_alone():
    from lashon.loop import split
    verses, truth = invented.make(314, verses=500, tails=("a", "eni", "wa"))
    of, marks = split.stems({w for v in verses for w in v["tgt"]})
    verbs = {s for x, s in truth["rows"].items() if x[0] == "v"}
    forms = [(w, s) for w in of for s in verbs if s in w and len(w) > len(s) + 3]
    assert len(forms) > 150 and sum(s in of[w][1] or of[w][1] in s for w, s in forms) > .9 * len(forms)
    assert sum(of[w][1] == s for w, s in forms) > .6 * len(forms) and {"a", "wa", "eni"} <= set(marks["end"])
    assert split.stems({"petro", "na", "mtu"})[0] == {"petro": ("", "petro", ""), "na": ("", "na", ""), "mtu": ("", "mtu", "")}


def test_a_sister_language_helps_and_a_wrong_one_is_dropped(tmp_path):
    verses, truth = invented.make(315, verses=220)
    xs = [x for x in truth["rows"] if len(truth["rows"][x]) > 4]
    alike = {x: truth["rows"][x].replace("a", "e", 1) for x in xs}
    wrong = {x: truth["rows"][y].replace("a", "e", 1) for x, y in zip(xs, xs[9:] + xs[:9])}
    seen, right = M.occurrences(verses), {}
    for name, given in (("none", None), ("alike", alike), ("wrong", wrong)):
        rows = R.loop(verses, tmp_path / name, ONE, sister=given)["state"]["rows"]
        lead = {x: max(t, key=lambda s: (t[s], s)) for x, t in rows.items()}
        right[name] = sum(truth["rows"][x] in lead.get(x, "") for x in xs if seen[x])
        assert sum(truth["rows"][x] not in lead[x] for x in lead) <= .08 * len(lead), name
    assert right["alike"] > right["none"] and right["wrong"] >= right["none"] - 3


def test_habits_of_a_sister_save_a_small_text(tmp_path):
    """A small text with the tables of a language that puts its words in the same way, and with those of one that does not."""
    ends, big = {}, {}
    for order in ("SOV", "VOS"):
        sister, _ = invented.make(316, verses=900, order=order)
        s = R.loop(sister, tmp_path / f"big {order}", ONE)["state"]
        big[order] = {"events": s["events"], "hows": s["hows"]}
    verses, truth = invented.make(317, verses=90, order="SOV")
    for name, given in (("none", None), ("alike", big["SOV"]), ("other", big["VOS"])):
        ends[name] = R.loop(verses, tmp_path / name, ONE, habits=given)
    assert ends["alike"]["length"]["total"] < ends["none"]["length"]["total"] - 100
    assert ends["other"]["length"]["total"] < ends["none"]["length"]["total"] + 100
    assert ends["alike"]["state"]["given"] and not ends["none"]["state"]["given"]
    if fast.program():
        slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e}, None, None, big["SOV"]) for e in ("python", "rust"))
        state = ends["alike"]["state"]
        a, b = slow.settle(state, False), quick.settle(state, False)
        assert a == b and R.propose("habits", slow, a, None) == R.propose("habits", quick, b, None)


def test_a_rare_word_takes_the_stem_of_one_of_like_meaning(tmp_path):
    """Two uses each of twenty frequent source words are given another number: rare words that share a stem with a frequent one."""
    verses, truth = invented.make(318, verses=300)
    seen, rng = M.occurrences(verses), random.Random(1)
    some = [x for x, n in sorted(seen.items()) if n >= 12 and len(truth["rows"].get(x, "")) >= 4][:20]
    places = {x: rng.sample([(n, i) for n, v in enumerate(verses) for i, w in enumerate(v["src"]) if w[M.X] == x], 2) for x in some}
    new = {p: x + "0000" for x, t in places.items() for p in t}
    verses = [{**v, "src": [(new.get((n, i), w[M.X]), *w[1:]) for i, w in enumerate(v["src"])]} for n, v in enumerate(verses)]
    right = {x + "0000": truth["rows"][x] for x in some}
    good, bad = {x + "0000": {x: .3} for x in some}, {x + "0000": {y: .3} for x, y in zip(some, some[7:] + some[:7])}
    found, wrong = {}, {}
    for name, given in (("none", None), ("good", good), ("bad", bad)):
        rows = R.loop(verses, tmp_path / name, ONE, alike=given)["state"]["rows"]
        found[name] = sum(right[x] in rows.get(x, {}) for x in right)
        wrong[name] = sum(right[x] not in rows[x] for x in right if x in rows)
    assert found["good"] >= found["none"] + 5 and wrong["good"] <= wrong["none"] + 1 and wrong["bad"] <= wrong["none"] + 2, (found, wrong)
    if fast.program():
        slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e}, alike=good) for e in ("python", "rust"))
        state = M.empty() | {"rows": {x: {truth["rows"][x]: 9} for x in some} | {x: {s: 2} for x, s in right.items()}}
        a, b = slow.settle(state), quick.settle(state)
        assert a == b and R.propose("alike", slow, a, None) == R.propose("alike", quick, b, None)


def test_tables_of_like_meaning(tmp_path):
    (tmp_path / "one.tsv").write_text("A\tB\tDistance\nG1\tG2\t0.4\nG1\tG3\t0.7\nH1\tG4\t0.1\nG5\tG6\t0.2\nG7\tG7a\t0.1\n")
    head = "strong_a\tstrong_b\tnear\topposite\tchecked\tchecked_native\n"
    (tmp_path / "two.tsv").write_text(head + "G0001\tG0002\t0.9\t\tcross_signal\t1\nG0005\tG0006\t0.8\tllm\t\t0\nG0001\tG0008\t0.2\t\tllm\t0\nG0001\tG0009\t0.3\t\t\t0\nG0002\tG0010\t0.3\t\tcross_signal\t1\n")
    both = [str(tmp_path / n) for n in ("one.tsv", "two.tsv")]
    assert first.alike(both[0]) == {"grc:1": {"grc:2": .4}, "grc:2": {"grc:1": .4}, "grc:5": {"grc:6": .2}, "grc:6": {"grc:5": .2}}
    got = first.alike(both)
    assert got["grc:1"] == {"grc:2": .3, "grc:8": .6} and got["grc:10"] == {"grc:2": .6} and "grc:5" not in got
    assert "grc:8" not in first.alike(both, native=True)


def test_a_word_takes_only_from_what_may_stand_for_it(tmp_path):
    table = tmp_path / "verdicts.tsv"
    table.write_text("word_a\tword_b\tagreed\nG0001\tG0002\tusable\nG0002\tG0001\tnot_usable\nG0003\tG0001\tdisputed\nG0004\tG0001\tusable\n")
    got = first.directed({"grc:1": {"grc:2": .5, "grc:3": .2}, "grc:2": {"grc:1": .5}, "grc:3": {"grc:1": .2}}, table)
    assert sorted(got["grc:1"], key=got["grc:1"].get) == ["grc:2", "grc:3"] and "grc:2" not in got
    assert got["grc:3"] == {"grc:1": .2} and list(got["grc:4"]) == ["grc:1"]
