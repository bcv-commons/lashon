"""A word form that is left unexplained pays for its letters: so a stem whose forms are rich and rare is learned."""
from lashon.loop import invented, model as M, run as R


def test_the_list_of_forms_is_paid_once():
    verses = [{"id": "1", "src": [], "tgt": ["tuliwapenda", "na", "na", "na"]}]
    free, paid = M.Base(verses), M.Base(verses, listed=True)
    whole = lambda b: sum(b.price(w) for w in verses[0]["tgt"])
    assert abs(whole(paid) - whole(free) - free.spelt("na") - free.spelt("tuliwapenda")) < 1e-9
    assert paid.plain().price("na") == free.price("na") and paid.price("pendo") == free.price("pendo") and free.plain() is free


def test_both_readers_take_the_price():
    verses, _ = invented.make(5, verses=60)
    slow, quick = (R.Reader(verses, {**R.SETTINGS, "workers": 1, "engine": e, "listed": True}) for e in ("python", "rust"))
    a, b = slow.read(M.empty()), quick.read(M.empty())
    slow.close(), quick.close()
    assert a["length"] == b["length"]
