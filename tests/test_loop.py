"""The loop on invented languages: the number must tell true from false, and the loop must find what was planted."""
import json
import random

import pytest

from lashon.loop import invented, model as M, read, run as R

ONE = {"workers": 1, "shakes": 1}


def true_state(verses, truth):
    s = M.empty()
    seen = {w[M.X] for v in verses for w in v["src"]}
    s["rows"] = {x: {f: 20} for x, f in truth["rows"].items() if x in seen}
    if truth["of"] == "between":
        s["linkers"] = {truth["between"]: 100}
    if truth["person_side"] != "none":
        s["edges"] = {f"{truth['person_side']}|{c}": {e: 50} for c, e in truth["person"].items()}
    return s


def total(verses, links, base, lexemes):
    return M.length(verses, links, base, lexemes)["total"]


@pytest.fixture(scope="module")
def known():
    verses, truth = invented.make(301, order="SOV", verses=700)
    reader = R.Reader(verses, {**R.SETTINGS, **ONE})
    state = reader.settle(true_state(verses, truth))["state"]
    prices = M.Prices(state, seen=reader.seen)
    links = [M.encode(v, prices, reader.base)[1] for v in verses]
    return verses, truth, reader, state, links


def test_the_true_kit_is_short_and_the_twin_is_not(known):
    verses, truth, reader, state, links = known
    bare = sum(reader.base.price(w) for v in verses for w in v["tgt"])
    assert total(verses, links, reader.base, reader.lexemes) < .6 * bare
    twin = R.Reader(invented.mixed(verses), {**R.SETTINGS, **ONE})
    assert twin.settle(true_state(verses, truth))["length"]["total"] > bare


def test_links_taken_away_make_it_longer(known):
    verses, _, reader, _, links = known
    links = [[None if k == "K" else k for k in row] for row in links]     # a linker cannot stand beside a link that is gone
    rng, before = random.Random(1), total(verses, links, reader.base, reader.lexemes)
    for share in (.1, .3, .6):
        fewer = [[None if k is not None and rng.random() < share else k for k in row] for row in links]
        now = total(verses, fewer, reader.base, reader.lexemes)
        assert now > before
        before = now


def test_wrong_links_make_it_longer(known):
    verses, _, reader, _, links = known
    links = [[None if k == "K" else k for k in row] for row in links]
    rng, before = random.Random(2), total(verses, links, reader.base, reader.lexemes)
    for share in (.05, .2, .5):
        wrong = []
        for v, row in zip(verses, links):
            row = list(row)
            real = [n for n, k in enumerate(row) if isinstance(k, tuple) and rng.random() < share]
            for a, b in zip(real, real[1:]):        # two words change their source words; each then needs a row of its own
                x, y = row[a][0], row[b][0]
                row[a], row[b] = (y, v["tgt"][a], "whole", "", ""), (x, v["tgt"][b], "whole", "", "")
            wrong.append(row)
        now = total(verses, wrong, reader.base, reader.lexemes)
        assert now > before
        before = now


def test_useless_rules_make_it_longer(known):
    _, _, reader, state, _ = known
    more = json.loads(json.dumps(state))
    for x in range(20):
        more["rows"].setdefault(f"n{x}", {})["zzz"] = 1
    assert reader.read(more)["length"]["total"] > reader.read(state)["length"]["total"] + 200


def test_the_source_order_earns_nothing(known):
    """The same verses with the source's words in another order inside their clauses cost the same: the number never looks at that order."""
    verses, _, reader, _, links = known
    rng = random.Random(3)
    turned, again = [], []
    for v, row in zip(verses, links):
        order = sorted(range(len(v["src"])), key=lambda i: (v["src"][i][M.CLAUSE], rng.random()))
        to = {old: new for new, old in enumerate(order)}
        turned.append({**{k: v[k] for k in ("id", "tgt")}, "src": [(*v["src"][o][:5], tuple(to[j] for j in v["src"][o][5]), to.get(v["src"][o][6], -1)) for o in order]})
        again.append([(to[k[0]], *k[1:]) if isinstance(k, tuple) else k for k in row])
    assert total(turned, again, reader.base, reader.lexemes) == pytest.approx(total(verses, links, reader.base, reader.lexemes))


def test_the_price_while_reading_is_the_price_of_the_count(known):
    """The bits of one verse as the encoder sums them are what its links cost when priced on their own."""
    verses, _, reader, state, _ = known
    prices = M.Prices(state, seen=reader.seen)
    for v in verses[:50]:
        bits, links = M.encode(v, prices, reader.base)
        assert sum(M.price_of(v, links, prices, reader.base).values()) == pytest.approx(bits)


def test_a_stopped_loop_ends_as_one_that_ran_through(tmp_path):
    verses, _ = invented.make(302, verses=200)
    whole = R.loop(verses, tmp_path / "whole", ONE)
    parts = R.loop(verses, tmp_path / "parts", ONE, stop_after=7)
    while not parts["done"]:
        parts = R.loop(verses, tmp_path / "parts", ONE, stop_after=9)
    assert parts == whole
    assert (tmp_path / "whole/rounds.jsonl").read_text() == (tmp_path / "parts/rounds.jsonl").read_text()


def test_another_setting_needs_a_new_folder(tmp_path):
    verses, _ = invented.make(303, verses=60)
    R.loop(verses, tmp_path, ONE, stop_after=1)
    with pytest.raises(SystemExit):
        R.loop(verses, tmp_path, {**ONE, "beam": 3})


@pytest.mark.parametrize("choice, answer", [({"of": "between"}, "word between"), ({"of": "on_owner"}, "ending on the owner"), ({"of": "order", "owner_first": True}, "order alone"), ({"owners": .003}, read.NOT_YET)])
def test_the_of_card(tmp_path, choice, answer):
    verses, truth = invented.make(304, verses=700, **choice)
    r = R.loop(verses, tmp_path / "true", ONE)
    got = read.answers(verses, r["state"], M.Base(verses))
    assert got["of"]["answer"] == answer
    twin = invented.mixed(verses)
    r = R.loop(twin, tmp_path / "twin", ONE)
    assert read.answers(twin, r["state"], M.Base(twin))["of"]["answer"] == read.NOT_YET and not read.sure(r["state"])
    assert r["length"]["total"] > .96 * r["bare"]


def test_a_stem_with_something_on_both_sides():
    """Verbs that always have a mark before and an ending after: their stems stand alone in no word."""
    verses, truth = invented.make(305, order="SVO", tails=("a", "eni", "wa"), verses=700)
    r = R.loop(verses, __import__("tempfile").mkdtemp(), ONE)
    seen = M.occurrences(verses)
    often = [x for x, n in seen.items() if x[0] == "v" and n >= 10]
    lead = {x: max(t, key=lambda s: (t[s], s)) for x, t in r["state"]["rows"].items()}
    assert sum(truth["rows"][x] in lead.get(x, "") for x in often) >= .9 * len(often)
    assert r["state"]["hows"]["V"]["both"] > 200


def test_around():
    assert M.around("alisema", "sema") == {"front": "ali"} and M.around("semeni", "sem") == {"end": "eni"}
    assert M.around("msemeni", "sem") == {"front": "m", "end": "eni"} and M.around("sema", "sema") == {} and M.around("sema", "ona") is None
    assert ("sem", 2) in M.pieces("msemeni") and all(len(p) >= 3 for p, _ in M.pieces("msemeni"))
