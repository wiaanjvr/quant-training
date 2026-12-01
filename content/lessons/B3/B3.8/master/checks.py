import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

KEYS = {"mean", "median", "p_loss", "growth_rate"}


def exact_ref(years, up, down, p):
    """Enumerate the binomial count of gains; take moments and the median by walking the cdf."""
    pmf = [math.comb(years, k) * p**k * (1 - p) ** (years - k) for k in range(years + 1)]
    w = [(1 + up) ** k * (1 + down) ** (years - k) for k in range(years + 1)]
    cdf, k_med = 0.0, 0
    for k, q in enumerate(pmf):
        cdf += q
        if cdf >= 0.5 - 1e-12:
            k_med = k
            break
    mean = sum(q * x for q, x in zip(pmf, w))
    second = sum(q * x * x for q, x in zip(pmf, w))
    return {"mean": mean, "median": w[k_med], "p_loss": sum(q for q, x in zip(pmf, w) if x < 1),
            "growth_rate": w[k_med] ** (1 / years) - 1, "sd": math.sqrt(second - mean**2)}


BASE = exact_ref(20, 0.5, -0.4, 0.5)


def exact(s, args, what):
    got = s.call("exact_outcomes", *args)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got


def paths(s, n, seed, years=20, up=0.5, down=-0.4, p=0.5):
    what = f"simulate_wealth({years}, {n}, {up}, {down}, {p}, rng)"
    w = s.call("simulate_wealth", years, n, up, down, p, rng=np.random.default_rng(seed))
    expect.true(isinstance(w, np.ndarray) and w.shape == (n, years + 1), f"`{what}` should be an array of shape ({n}, {years + 1}), but it is {short(w)}.")
    return w, what


@check("The expected wealth is 1.05 to the power 20", concept="prob.expectation",
       feedback="The years are independent, so the expected final wealth is the product of the expected yearly factors: "
       "(1 + p up + (1 - p) down) to the power `years`.")
def mean(s):
    expect.close(exact(s, (20, 0.5, -0.4, 0.5), "exact_outcomes(20, 0.5, -0.4, 0.5)")["mean"], BASE["mean"], kind="closed_form",
                 what='exact_outcomes(20, 0.5, -0.4, 0.5)["mean"]')


@check("The median, the chance of a loss and the median path's growth", concept="prob.when_averages_fail",
       feedback="Final wealth depends only on the number of gains K, which is Binomial(years, p), and rises with K. Its "
       "median is the wealth at K's median; it is below 1 exactly when K is small enough, so P(loss) adds those "
       "binomial probabilities. The growth rate is the median to the power 1 / years, minus 1.")
def typical(s):
    got = exact(s, (20, 0.5, -0.4, 0.5), "exact_outcomes(20, 0.5, -0.4, 0.5)")
    for key in ("median", "p_loss", "growth_rate"):
        expect.close(got[key], BASE[key], kind="closed_form", what=f'exact_outcomes(20, 0.5, -0.4, 0.5)["{key}"]')


@check("Simulated paths start at 1 and move by the two factors only", concept="prob.simulation",
       feedback="Each row starts with wealth 1, and each later column is the one before times 1 + up or 1 + down. Build "
       "the factors for all paths and years at once and take a cumulative product along each row.")
def shape(s):
    w, what = paths(s, 2_000, 20261202)
    expect.true(bool(np.all(w[:, 0] == 1.0)), f"The first column of `{what}` should be all ones.")
    ratio = w[:, 1:] / w[:, :-1]
    expect.true(bool(np.all(np.isclose(ratio, 1.5) | np.isclose(ratio, 0.6))), f"Every step of `{what}` should multiply wealth by 1.5 or 0.6.")


@check("simulate_wealth reproduces from rng and draws nothing from global state", concept="se.reproducibility",
       feedback="Draw every year's outcome from the `rng` you are given, for example `rng.random((paths, years)) < p`. "
       "Global `np.random` functions ignore the seed.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_wealth"), "`simulate_wealth` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulate_wealth", 20, 300, up=0.5, down=-0.4, p=0.5)


@check("200,000 simulated paths agree with the exact mean, median and chance of a loss", category="numerical", concept="prob.lln",
       feedback="With the right probability of a gain in every year, the simulated mean lands within a few standard "
       "errors of 2.65, the median is 0.35 and about 75% of paths end below 1. A gap means the gains are not drawn with "
       "probability p, independently each year.")
def agrees(s):
    w, what = paths(s, 200_000, 20261203)
    final = w[:, -1]
    # Final wealth is extremely skewed (a few paths end above 1,000), so its sample mean is itself slightly skewed:
    # z = 5 keeps a correct simulation's failure rate below one in 10,000 (swept over 1,000 seeds).
    expect.estimate(float(final.mean()), BASE["mean"], BASE["sd"] / math.sqrt(200_000), z=5.0, what=f"{what}[:, -1].mean()")
    expect.estimate(float((final < 1).mean()), BASE["p_loss"], math.sqrt(BASE["p_loss"] * (1 - BASE["p_loss"]) / 200_000),
                    what=f"({what}[:, -1] < 1).mean()")
    expect.close(float(np.median(final)), BASE["median"], kind="closed_form", what=f"np.median({what}[:, -1])")


@check("simulated_outcomes: the five figures from the final column", concept="prob.monte_carlo_error",
       feedback="Use the last column only. The mean's standard error is the sample standard deviation (`ddof=1`) of the "
       "final wealth over the square root of the number of paths, and the growth rate comes from the median.")
def summary(s):
    rng = np.random.default_rng(20261204)
    w = np.hstack([np.ones((5_000, 1)), np.cumprod(np.where(rng.random((5_000, 12)) < 0.55, 1.3, 0.8), axis=1)])
    got = s.call("simulated_outcomes", w)
    keys = KEYS | {"mean_se"}
    expect.true(isinstance(got, dict) and set(got) == keys, f"`simulated_outcomes(wealth)` should be a dict with the keys {sorted(keys)}, but it is {short(got)}.")
    final = w[:, -1]
    med = float(np.median(final))
    want = {"mean": final.mean(), "median": med, "p_loss": (final < 1).mean(), "growth_rate": med ** (1 / 12) - 1,
            "mean_se": final.std(ddof=1) / math.sqrt(5_000)}
    for key, value in want.items():
        expect.close(got[key], float(value), kind="closed_form", what=f'simulated_outcomes(wealth)["{key}"]')


@check("Hidden check", hidden=True, category="numerical", concept="fin.compounding",
       feedback="A hidden case uses other terms: another horizon, another probability and other gains and losses, "
       "including a strategy staked with only a fifth of the wealth. Every figure must come from the arguments.")
def other_terms(s):
    for args in ((15, 0.3, -0.25, 0.6), (20, 0.1, -0.08, 0.5), (7, 0.2, -0.1, 0.35)):
        want = exact_ref(*args)
        got = exact(s, args, f"exact_outcomes{args}")
        for key in KEYS:
            expect.close(got[key], want[key], kind="closed_form", what=f"other terms, {key}")


@check("Hidden check", hidden=True, category="edge", concept="prob.when_averages_fail",
       feedback="A hidden case uses a strategy that always gains, and the shortest possible horizon. When gains are "
       "certain the mean, the median and every path coincide and no path loses; with a single year the median follows "
       "the binomial median of a single draw.")
def certain(s):
    got = exact(s, (10, 0.04, -0.1, 1.0), "certain gains")
    for key in ("mean", "median"):
        expect.close(got[key], 1.04**10, kind="closed_form", what=f"certain gains, {key}")
    expect.close(got["p_loss"], 0.0, tol=1e-12, what="certain gains, p_loss")
    one = exact_ref(1, 0.5, -0.4, 0.5)
    got = exact(s, (1, 0.5, -0.4, 0.5), "one year")
    for key in KEYS:
        expect.close(got[key], one[key], kind="closed_form", what=f"one year, {key}")
    w, _ = paths(s, 400, 5, years=3, up=0.04, down=-0.1, p=1.0)
    expect.true(bool(np.allclose(w[:, -1], 1.04**3)), "With p = 1 every simulated path should gain every year.")
