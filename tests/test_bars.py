"""The bar library (lashon.bars): each bar, and that it gives past verdicts from their recorded numbers."""
import pytest

from lashon import bars as B

# source_classes_v1 step C1, counted once on 2026-12-12 (gain, interval, p per build: published, fresh).
C1 = {"hbo": [{"gain": 0.0001, "interval": [-0.0005, 0.0005], "p": 0.767},
              {"gain": -0.0001, "interval": [-0.0007, 0.0004], "p": 0.668}],
      "grc": [{"gain": 0.0004, "interval": [-0.0009, 0.0010], "p": 0.896},
              {"gain": -0.0004, "interval": [-0.0011, 0.0005], "p": 0.337}]}


def test_c1_is_not_adopted_as_recorded():
    a1 = {side: B.adoption_a1(builds) for side, builds in C1.items()}
    assert [a1[s]["holds"] for s in ("hbo", "grc")] == [False, False]
    assert a1["hbo"]["p"] == 0.767 and a1["grc"]["p"] == 0.896            # the larger over the builds
    family = B.holm({side: a["p"] for side, a in a1.items()})["members"]
    assert (family["hbo"]["rank"], family["hbo"]["level"], family["hbo"]["holds"]) == (1, 0.025, False)
    assert (family["grc"]["rank"], family["grc"]["level"], family["grc"]["holds"]) == (2, 0.05, False)


def test_c1_kinds_held_as_recorded():
    # preposition, conjunction, pronoun or suffix on the Hebrew side: gains per build, the baseline's level noise
    for gains, noise, allowance in (([-0.0004, 0.0], 0.0025, 0.005), ([0.0, 0.0], 0.0157, 0.0157),
                                    ([0.0037, -0.0009], 0.0119, 0.0119)):
        got = B.a2_component(gains, noise, least_allowance=0.005)
        assert got["holds"] and got["allowance"] == allowance
    assert not B.a2_component([-0.006, 0.0], 0.0025, least_allowance=0.005)["holds"]
    assert B.a2_component([-0.0009], 0.0)["allowance"] == 0.001          # the default least allowance


def test_reach_floors_as_recorded():
    # step A changed 5 and 15 links on its halves, step C1's first draw 163: all under the floor of 200
    assert [B.reach_floor(n)["holds"] for n in (5, 15, 163, 200, 304)] == [False, False, False, True, True]
    assert B.reach_floor(60, floor=50)["holds"]
    assert not B.enough(49, 50)["holds"] and B.enough(50, 50)["holds"]


def test_two_builds_are_the_default():
    good = {"gain": 0.010, "interval": [0.004, 0.016], "p": 0.002}
    with pytest.raises(ValueError):
        B.adoption_a1([good])
    one = B.adoption_a1([good], single_build="the plan folds stored links; nothing is aligned again")
    assert one["holds"] and one["stable"] is None and one["single_build"]
    assert B.adoption_a1([good, {"gain": 0.012, "interval": [0.005, 0.02], "p": 0.001}])["holds"]
    unsteady = B.adoption_a1([good, {"gain": 0.030, "interval": [0.02, 0.04], "p": 0.001}])
    assert unsteady["interval_above_zero_in_each"] and unsteady["stable"] is False and not unsteady["holds"]


def test_stable():
    assert B.stable(0.010, 0.012) and not B.stable(0.010, 0.016) and not B.stable(0.010, -0.001)
    assert not B.stable(0.25, 0.375)                                       # exactly half the smaller is not under it


def test_paired_bootstrap_is_seeded_and_sees_a_clear_gain():
    units = [(1, 0)] * 60 + [(0, 0)] * 30 + [(0, 1)] * 10                 # per verse: (right with the change, right without)
    gain = lambda us: sum(a - b for a, b in us) / len(us)
    one, two = B.paired_bootstrap(units, gain, draws=500, seed=3), B.paired_bootstrap(units, gain, draws=500, seed=3)
    assert one == two and one["gain"] == 0.5 and B.above_zero(one["interval"]) and one["p"] == 0.0
    flat = B.paired_bootstrap([(1, 0)] * 20 + [(0, 1)] * 20, gain, draws=500, seed=3)
    assert flat["gain"] == 0 and not B.above_zero(flat["interval"]) and flat["p"] > 0.5
    with pytest.raises(ValueError):
        B.paired_bootstrap([], gain)


def test_holm_stops_at_the_first_miss():
    got = B.holm({"a": 0.010, "b": 0.040, "c": 0.030, "d": 0.005})["members"]
    assert [got[k]["rank"] for k in "dacb"] == [1, 2, 3, 4]
    assert [got[k]["holds"] for k in "dacb"] == [True, True, False, False]    # c misses .025, so b (under .05) fails too


def test_benjamini_hochberg():
    ps = dict(zip("abcdefgh", (0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205)))
    got = B.benjamini_hochberg(ps)
    assert got["held"] == 2 and [n for n, m in got["members"].items() if m["holds"]] == ["a", "b"]
    assert B.benjamini_hochberg({"a": 0.5, "b": 0.9})["held"] == 0


def test_binomial_tail():
    assert B.binomial_tail(0, 10, 0.3) == 1.0
    assert B.binomial_tail(10, 10, 0.5) == pytest.approx(0.5 ** 10)
    assert B.binomial_tail(8, 20, 0.2) == pytest.approx(0.0321427, abs=1e-6)
    with pytest.raises(ValueError):
        B.binomial_tail(11, 10, 0.5)
    assert B.binomial_tail(2600, 5000, 0.5) == pytest.approx(0.00244, abs=2e-4)     # large counts do not overflow
    assert B.binomial_tail(3, 10, 0.0) == 0.0 and B.binomial_tail(3, 10, 1.0) == 1.0


def test_above_null():
    null = [0.10 + 0.01 * i for i in range(20)]                            # 0.10 .. 0.29
    assert B.above_null(0.35, null, margin=0.05)["holds"] and not B.above_null(0.30, null, margin=0.05)["holds"]
    assert B.above_null(0.30, null)["null_quantile"] == pytest.approx(0.28)


def test_wilson_a_group_of_fifty():
    got = B.wilson(25, 50)                                                 # the plan's "50 rules give about +-.14"
    assert got["share"] == 0.5 and got["interval"][1] - 0.5 == pytest.approx(0.134, abs=0.003)
    with pytest.raises(ValueError):
        B.wilson(0, 0)


def test_two_way_is_one_test_per_candidate():
    assert B.two_way(0.01, None, 0.6) == {"p": 0.02, "directions": 1, "rate": 0.6}
    assert B.two_way(None, 0.7)["p"] == 1.0
    assert B.two_way(0.01, 0.03, 0.6, 0.5) == {"p": 0.03, "directions": 2, "rate": 0.5}
    with pytest.raises(ValueError):
        B.two_way(None, None)


def test_share_above():
    assert B.share_above(141, 143, 0.5)["holds"] and not B.share_above(20, 36, 0.5)["holds"]
    assert B.share_above(20, 36, 0.5)["share"] == pytest.approx(20 / 36)
