# SPDX-License-Identifier: MIT
"""The bars.

Each function returns a dict with `bar` (its name), `holds` (True / False) and the numbers it judged, so that a verdict
record can keep the whole answer. Standard library only; every draw is seeded.

The adoption bar is the one agreed on 2026-12-09 and revised the same day ("two builds"): two runs of the word aligner
on the same input differ in about a quarter of their links, so a gain counts only if its interval lies above 0 in EACH
of two builds and the two gains agree (their difference under half the smaller one). One build is accepted only when the
plan says why (`single_build`), and the answer then says so.
"""
import math
import random

ALPHA = 0.05
FLOOR = 200


def reach_floor(changed: int, floor: int = FLOOR) -> dict:
    """Guard 4: a change is counted only where it acts on at least `floor` units (counted without the reference)."""
    return {"bar": "reach_floor", "changed": int(changed), "floor": int(floor), "holds": changed >= floor}


def enough(count: int, least: int) -> dict:
    """A group smaller than `least` gives no claim ("not shown", stated before the count)."""
    return {"bar": "enough", "count": int(count), "least": int(least), "holds": count >= least}


def paired_bootstrap(units, statistic, draws: int = 2000, seed: int = 0, level: float = 0.95) -> dict:
    """Resample `units` (one entry per verse, holding whatever `statistic` needs) with replacement.

    `statistic(list_of_units)` returns the paired gain. Returns the gain on all units, its percentile interval and the
    two-sided p (twice the smaller share of resampled gains at or below 0 / at or above 0, at most 1)."""
    units = list(units)
    if not units:
        raise ValueError("no units to resample")
    rng = random.Random(seed)
    n = len(units)
    gains = sorted(statistic([units[rng.randrange(n)] for _ in range(n)]) for _ in range(draws))
    tail = (1 - level) / 2
    low = gains[min(draws - 1, max(0, math.floor(tail * draws)))]
    high = gains[min(draws - 1, max(0, math.ceil((1 - tail) * draws) - 1))]
    at_or_below = sum(g <= 0 for g in gains) / draws
    at_or_above = sum(g >= 0 for g in gains) / draws
    return {"gain": statistic(units), "interval": [low, high], "p": min(1.0, 2 * min(at_or_below, at_or_above)),
            "units": n, "draws": draws, "seed": seed}


def above_zero(interval) -> bool:
    return interval[0] > 0


def stable(gain_1: float, gain_2: float) -> bool:
    """Two gains agree: both above 0 and their difference under half the smaller one."""
    return min(gain_1, gain_2) > 0 and abs(gain_1 - gain_2) < min(gain_1, gain_2) / 2


def adoption_a1(builds, single_build: str | None = None) -> dict:
    """A1 of the adoption bar. `builds` = one dict per build with `gain` and `interval` (and `p` if Holm follows).

    Two builds are the default for any change to links. With one build the bar is refused unless `single_build` gives
    the plan's reason; the answer carries it."""
    builds = list(builds)
    if len(builds) < 2 and not single_build:
        raise ValueError("the adoption bar needs two builds; one build only with the plan's stated reason")
    intervals = all(above_zero(b["interval"]) for b in builds)
    gains = [b["gain"] for b in builds]
    steady = all(stable(a, b) for i, a in enumerate(gains) for b in gains[i + 1:]) if len(builds) > 1 else None
    ps = [b["p"] for b in builds if b.get("p") is not None]
    return {"bar": "adoption_a1", "builds": len(builds), "interval_above_zero_in_each": intervals, "stable": steady,
            "p": max(ps) if len(ps) == len(builds) else None, "single_build": single_build,
            "holds": intervals and steady is not False}


def a2_component(gains, noise: float, least_allowance: float = 0.001) -> dict:
    """A2: a reported component (precision, recall, a kind of link) is not worse than the run noise allows.

    `gains` = the component's change in each build; allowance = max(noise, least_allowance)."""
    allowance = max(noise, least_allowance)
    gains = list(gains)
    return {"bar": "a2_component", "gains": gains, "noise": noise, "allowance": allowance,
            "holds": all(g >= -allowance for g in gains)}


def non_inferior(interval, margin: float) -> dict:
    """A correction judged as "not worse": the interval's lower end lies above -margin."""
    return {"bar": "non_inferior", "interval": list(interval), "margin": margin, "holds": interval[0] > -margin}


def holm(pvalues: dict, alpha: float = ALPHA) -> dict:
    """Holm's step-down over a family: the smallest p at alpha / m, the next at alpha / (m - 1), ...; after the first
    miss every later member fails. Ties are ordered by name. Returns per member its rank, level and whether it holds."""
    order = sorted(pvalues, key=lambda name: (pvalues[name], name))
    m, out, open_ = len(order), {}, True
    for rank, name in enumerate(order, 1):
        level = alpha / (m - rank + 1)
        open_ = open_ and pvalues[name] <= level
        out[name] = {"rank": rank, "level": level, "p": pvalues[name], "holds": open_}
    return {"bar": "holm", "alpha": alpha, "family": m, "members": out}


def benjamini_hochberg(pvalues: dict, q: float = ALPHA) -> dict:
    """The false-discovery cut over a family (Benjamini-Hochberg): the largest rank k with p(k) <= q k / m; every
    member up to that rank holds."""
    order = sorted(pvalues, key=lambda name: (pvalues[name], name))
    m = len(order)
    cut = max((rank for rank, name in enumerate(order, 1) if pvalues[name] <= q * rank / m), default=0)
    return {"bar": "benjamini_hochberg", "q": q, "family": m, "held": cut,
            "members": {name: {"rank": rank, "level": q * rank / m, "p": pvalues[name], "holds": rank <= cut}
                        for rank, name in enumerate(order, 1)}}


def two_way(p_found_on_a: float | None, p_found_on_b: float | None,
            rate_found_on_a: float | None = None, rate_found_on_b: float | None = None) -> dict:
    """One test per candidate of a sweep over two halves, so that two halves are not two chances.

    `p_found_on_a` = the confirm probability, on half B, of a candidate found on half A (None: not found on A), and
    the other way round. Found one way only: that p times 2. Found both ways: both must confirm, so the larger p counts
    and the rate reported is the lower of the two. The family correction then runs over candidates, not directions."""
    found = [(p, r) for p, r in ((p_found_on_a, rate_found_on_a), (p_found_on_b, rate_found_on_b)) if p is not None]
    if not found:
        raise ValueError("the candidate was found on neither half")
    rates = [r for _, r in found if r is not None]
    p = min(1.0, 2 * found[0][0]) if len(found) == 1 else max(p for p, _ in found)
    return {"p": p, "directions": len(found), "rate": min(rates) if len(rates) == len(found) else None}


def binomial_tail(hits: int, places: int, base_rate: float) -> float:
    """P(at least `hits` of `places`) when each place holds with `base_rate`: the one-sided p of a presence rate
    against a base rate."""
    if not 0 <= hits <= places:
        raise ValueError("hits must lie between 0 and places")
    if hits == 0:
        return 1.0
    if base_rate <= 0:
        return 0.0
    if base_rate >= 1:
        return 1.0
    log_p, log_q = math.log(base_rate), math.log1p(-base_rate)       # in logarithms: thousands of places do not overflow
    term = lambda k: math.exp(math.lgamma(places + 1) - math.lgamma(k + 1) - math.lgamma(places - k + 1)
                              + k * log_p + (places - k) * log_q)
    return min(1.0, math.fsum(term(k) for k in range(hits, places + 1)))


def above_null(observed: float, null_values, margin: float = 0.0, quantile: float = 0.95) -> dict:
    """A figure against its null runs (the same procedure on shuffled material): it must exceed the null's `quantile`
    by `margin`."""
    null = sorted(null_values)
    if not null:
        raise ValueError("no null runs")
    cut = null[min(len(null) - 1, max(0, math.ceil(quantile * len(null)) - 1))]
    return {"bar": "above_null", "observed": observed, "null_runs": len(null), "null_quantile": cut, "margin": margin,
            "holds": observed > cut + margin}


def share_above(hits: int, total: int, least: float) -> dict:
    """A share whose whole interval (Wilson) lies above `least`."""
    w = wilson(hits, total)
    return {"bar": "share_above", **w, "least": least, "holds": w["interval"][0] > least}


def wilson(hits: int, total: int, z: float = 1.959964) -> dict:
    """A share with its Wilson interval (for a recall over a small group of rules)."""
    if total <= 0:
        raise ValueError("an empty group has no share")
    share = hits / total
    centre = (share + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return {"share": share, "interval": [max(0.0, centre - half), min(1.0, centre + half)], "hits": hits, "total": total}
