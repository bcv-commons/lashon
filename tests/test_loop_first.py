"""Starting from something: names by their sound, an earlier kit."""
import json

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
