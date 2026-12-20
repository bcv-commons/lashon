"""Kit and exceptions: the full alignment must come back, and what the kit says is not written twice."""
from lashon.loop import compact as K


def test_there_and_back():
    for full, engine in (("0:1 2:3-4", "0:1 2:3"), ("0:1", "0:1 5:2"), ("", "1:1"), ("10:1 9:2", ""), ("3:0", "3:0")):
        e = K.pack(full, engine)
        assert K.entries(K.unpack(engine, e)) == K.entries(full)


def test_only_what_differs_is_written():
    assert K.pack("0:1 2:3-4 7:9", "0:1 2:3 5:6") == "2:3-4 5: 7:9"
    assert K.pack("0:1 2:3", "2:3 0:1") == ""


def test_what_the_kit_captures():
    assert K.capture("0:1 2:3-4 7:9", "0:1 2:3 5:6") == {"same": 1, "other": 1, "extra": 1, "missing": 1}
