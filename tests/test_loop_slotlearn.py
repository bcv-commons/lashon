"""The slot learner for loaded verbs: a sound rule, one piece for two slots, a finer value, and the kit's verb rows."""
import random

from lashon.loop import slotlearn as L

WHO = {"1s": "ti", "2s": "tu", "3s": "da", "1p": "wa", "2p": "ka", "3p": "ju"}
WHEN = {"past": "ab", "now": "um", "later": "it"}
WHOM = {"1s": "aq", "2s": "ig", "3s": "uq"}
SLOTS = ("whom", "who", "when")


def join(parts, ctx, drop):
    out, vowel = "", ctx == "V"
    for p in parts:
        if drop and vowel and p[0] in "aeiou":
            p = p[1:]
        out += p
        vowel = out[-1] in "aeiou" if out else vowel
    return out


def rows(n, seed, drop=False, fused=None, two=None):
    r, out = random.Random(seed), []
    for _ in range(n):
        who, when, whom, ctx = r.choice(list(WHO)), r.choice(list(WHEN)), r.choice([""] + list(WHOM)), r.choice("VC")
        parts = [WHOM[whom]] if whom else []
        if fused and when == "later":
            parts.append(fused[who])
        else:
            parts += [WHO[who], WHEN[when]]
        key = {"who": who, "when": when, "whom": whom}
        if two and who in two and r.random() < .4:
            parts[parts.index(WHO[who])] = two[who]
            key["who"] = who + L.FINE + "2" if r.random() < .5 else who         # known for half of them only
            out.append((key, join(parts, ctx, drop), ctx, who + L.FINE + "2"))
        else:
            out.append((key, join(parts, ctx, drop), ctx, who))
    return out


def right(got, test):
    return sum(L.write(got, {**key, "who": true}, ctx) == what for key, what, ctx, true in test) / len(test)


def test_plain_pieces_and_their_order():
    got = L.learn([r[:3] for r in rows(900, 1)], SLOTS)
    assert got["order"] == ["whom", "who", "when"] and not got["drop"]
    assert got["tables"]["who"] == WHO and got["tables"]["when"] == WHEN
    assert right(got, rows(300, 2)) == 1


def test_a_sound_rule_is_found_and_only_where_there_is_one():
    got = L.learn([r[:3] for r in rows(900, 3, drop=True)], SLOTS)
    assert got["drop"] and got["tables"]["whom"] == WHOM
    assert right(got, rows(300, 4, drop=True)) == 1


def test_one_piece_for_two_slots():
    fused = {"1s": "el", "2s": "iq", "3s": "ot", "1p": "ob", "2p": "ul", "3p": "og"}
    got = L.learn([r[:3] for r in rows(1200, 5, fused=fused)], SLOTS)
    said = {vals[0]: p for (s, t), tab in got["pairs"].items() for vals, p in tab.items() if vals[1] == "later" or vals[0] == "later"}
    assert right(got, rows(300, 6, fused=fused)) == 1 and len(said) >= 1


def test_a_finer_value_gets_a_piece_only_where_the_language_has_one():
    two = {"1p": "qo", "2p": "to", "3p": "le"}
    got = L.learn([r[:3] for r in rows(1500, 7, two=two)], SLOTS)
    assert {v: p for v, p in got["tables"]["who"].items() if L.FINE in v} == {k + L.FINE + "2": p for k, p in two.items()}
    assert right(got, rows(300, 8, two=two)) == 1
    plain = L.learn([({**k, "who": k["who"] + (L.FINE + "2" if n % 5 == 0 and k["who"].endswith("p") else "")}, w, c) for n, (k, w, c, _) in enumerate(rows(900, 9))], SLOTS)
    assert not [v for v in plain["tables"]["who"] if L.FINE in v]


def test_the_kits_rows_from_either_side():
    feats = lambda who, when: {"person": who[0], "subject.number": who[1], "tense": when}
    r = random.Random(10)
    them = [(feats(a, b), WHO[a] + WHEN[b]) for a, b in ((r.choice(list(WHO)), r.choice(list(WHEN))) for _ in range(400))]
    for side in ("beginning", "ending"):
        got = L.learn_side(them, side)
        assert got["order"] == ["who", "when"] and got["tables"]["who"] == WHO and got["right"] == 1
        assert all(L.write_side(got, f) == w for f, w in them[:50])
    assert L.learn_side([], "ending") is None


def test_how_firmly_the_text_decides_an_order():
    got = L.learn([r[:3] for r in rows(900, 1)], SLOTS)
    said = {tuple(e["slots"]): e for e in got["order_evidence"]}
    assert said["whom", "who"]["mark"] == "sure" and said["who", "when"]["mark"] == "sure" and said["who", "when"]["other_way"] == 0
    few = [r[:3] for r in rows(900, 1) if not r[0]["whom"]] + [r[:3] for r in rows(900, 1) if r[0]["whom"]][:3]         # three verbs only have an object
    got = L.learn(few, SLOTS)
    assert all(e["mark"] == "open" for e in got["order_evidence"] if "whom" in e["slots"])
    assert [e["mark"] for e in got["order_evidence"] if "whom" not in e["slots"]] == ["sure"]


def test_the_kits_rows_tell_the_order_from_left_to_right():
    feats = lambda who, when: {"person": who[0], "subject.number": who[1], "tense": when}
    r = random.Random(10)
    them = [(feats(a, b), WHO[a] + WHEN[b]) for a, b in ((r.choice(list(WHO)), r.choice(list(WHEN))) for _ in range(400))]
    for side in ("beginning", "ending"):
        assert [e["slots"] for e in L.learn_side(them, side)["order_evidence"]] == [["who", "when"]]


def test_a_piece_takes_another_form_by_the_stems_sound():
    r, them = random.Random(11), []
    stems = ["kata", "soma", "gula", "tema", "bala", "pima", "bika", "pona", "laba", "lima"]
    for _ in range(900):
        who, when, st = r.choice(list(WHO)), r.choice(list(WHEN)), r.choice(stems)
        first = "m" if who == "1s" and st[0] in "bp" else "nd" if who == "1s" and st[0] == "l" else "n" if who == "1s" else WHO[who]
        key = {"who": who, "when": "", "whom": ""}
        them.append((key, first[::-1], "C" + st[0]))          # a beginning is handed over from right to left; the stem's first letter beside it
    got = L.learn(them, SLOTS, drops=(False,))
    alts = got["tables"][L.ALT]
    assert got["tables"]["who"]["1s"] in ("n", "m", "dn")
    said = lambda c: alts.get(("who", "1s", "C" + c), alts.get(("who", "1s", L.ANY), got["tables"]["who"]["1s"]))
    assert said("b") == said("p") == "m" and said("l") == "dn" and said("k") == said("s") == said("t") == "n"
    assert all(L.write(got, k, c) == w for k, w, c in them)
    assert not [k for k in alts if k[1] != "1s"]                 # the pieces that do not change get no such form
