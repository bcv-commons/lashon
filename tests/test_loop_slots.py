"""The verb taken apart into slots, where the pieces are known."""
from lashon.loop import slots
from test_loop_grammar import learned


def rows(found, sights, place="verb beginning"):
    return [(found.features(place, h, None, x, near=near), what) for h, p, what, x, near in sights if p == place]


def test_person_tense_and_object_are_taken_apart():
    found, here, there, truth = learned(736, until=2500, verses=2900, person="front", told=True, inside=.5)
    got = slots.learn(rows(found, here))
    assert got["order"] == ["who", "when", "whom"]
    assert got["tables"]["when"] == {"past": "li", "now": "na", "later": "ta"}
    assert got["tables"]["whom"] == {"1s": "ni", "2s": "ku", "3s": "m", "1p": "tu", "2p": "wa", "3p": "zi"}
    assert all(got["tables"]["who"][p] == w for p, w in truth["person"].items())
    unread = rows(found, there)
    assert sum(slots.write(got, f) == what for f, what in unread) > .95 * len(unread)


def test_a_verb_whose_forms_hang_on_nothing_gets_no_table():
    import random
    found, here, _, _ = learned(736, until=600, person="front", told=True, inside=.5)
    mine = rows(found, here)
    said = [w for _, w in mine]
    random.Random(1).shuffle(said)
    got = slots.learn([(f, w) for (f, _), w in zip(mine, said)])
    assert got["right"] < .1


def test_nothing_to_learn():
    assert slots.learn([]) is None
