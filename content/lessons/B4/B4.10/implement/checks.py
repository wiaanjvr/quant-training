import math
from itertools import combinations, product

import numpy as np

from qcheck import check, expect, short

MEAN_GAP = lambda A, B: np.asarray(A).mean(axis=1) - np.asarray(B).mean(axis=1)  # noqa: E731
MEDIAN_GAP = lambda A, B: np.median(np.asarray(A), axis=1) - np.median(np.asarray(B), axis=1)  # noqa: E731
MEAN = lambda X: np.asarray(X).mean(axis=1)  # noqa: E731
A = [0.12, 0.08, 0.15, 0.11, 0.02]
B = [0.02, 0.05, -0.01, 0.04, 0.03, 0.09, 0.10]
X = [0.021, -0.004, 0.013, 0.030, -0.011, 0.008, 0.017, -0.002, 0.025, 0.006]


def exact_two(a, b, stat):
    pooled = np.array(a + b)
    obs = stat(np.array([a]), np.array([b]))[0]
    hits = total = 0
    for group in combinations(range(len(pooled)), len(a)):
        mask = np.zeros(len(pooled), bool)
        mask[list(group)] = True
        hits += abs(stat(pooled[mask][None, :], pooled[~mask][None, :])[0]) >= abs(obs) - 1e-12
        total += 1
    return obs, hits / total


def exact_flip(x, stat):
    x = np.array(x)
    obs = stat(x[None, :])[0]
    signs = np.array(list(product([-1.0, 1.0], repeat=len(x))))
    return obs, np.mean(np.abs(stat(signs * x)) >= abs(obs) - 1e-12)


def pair(s, name, args, label):
    got = s.call(name, *args)
    ok = isinstance(got, tuple) and len(got) == 2 and all(isinstance(v, (int, float, np.floating)) for v in got)
    expect.true(ok, f"`{name}({label})` should return (observed, p), but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("Both tests reproduce from rng, and nothing is global", concept="se.reproducibility",
       feedback="Draw every shuffle and every sign from the `rng` you are given: the same seed must give the same p-value.")
def reproducible(s):
    s.expect_reproducible("permutation_test", A, B, MEAN_GAP, 400)
    s.expect_reproducible("sign_flip_test", X, MEAN, 400)
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")


@check("permutation_test agrees with the exact answer", category="numerical", concept="stat.permutation_tests",
       feedback="Shuffle the pooled values of both groups, split each shuffle at the size of the first group, and count "
       "shuffles at least as far from zero as the observed gap. With 20,000 shuffles the p-value is within a few "
       "hundredths of the exact share over all 792 relabellings.")
def two_exact(s):
    obs, want = exact_two(A, B, MEAN_GAP)
    got = pair(s, "permutation_test", (A, B, MEAN_GAP, 20_000, np.random.default_rng(20261321)), "a, b, mean gap, 20000, rng")
    expect.close(got[0], obs, kind="closed_form", what="permutation_test(a, b, ...)[0]")
    expect.estimate(got[1], want, math.sqrt(want * (1 - want) / 20_000) + 1 / 20_001, what="permutation_test(a, b, ...)[1]")


@check("Any statistic: a difference in medians", category="numerical", concept="stat.permutation_tests",
       feedback="Pass each shuffle's two groups to the statistic you were given, as 2-D arrays, and use its values; do not "
       "assume the statistic is a difference in means.")
def two_median(s):
    obs, want = exact_two(A, B, MEDIAN_GAP)
    got = pair(s, "permutation_test", (A, B, MEDIAN_GAP, 20_000, np.random.default_rng(20261322)), "a, b, median gap, 20000, rng")
    expect.close(got[0], obs, kind="closed_form", what="permutation_test(a, b, median gap, ...)[0]")
    expect.estimate(got[1], want, math.sqrt(want * (1 - want) / 20_000) + 1 / 20_001, what="permutation_test(a, b, median gap, ...)[1]")


@check("sign_flip_test agrees with the exact answer", category="numerical", concept="stat.exchangeability",
       feedback="Flip each value's sign independently with probability one half; compare the statistic of each flipped "
       "sample with the observed one. All 1,024 sign patterns of ten values give the exact p-value.")
def flip_exact(s):
    obs, want = exact_flip(X, MEAN)
    got = pair(s, "sign_flip_test", (X, MEAN, 20_000, np.random.default_rng(20261323)), "x, mean, 20000, rng")
    expect.close(got[0], obs, kind="closed_form", what="sign_flip_test(x, ...)[0]")
    expect.estimate(got[1], want, math.sqrt(want * (1 - want) / 20_000) + 1 / 20_001, what="sign_flip_test(x, ...)[1]")


@check("Never zero; one when nothing could be more ordinary", category="edge", concept="stat.p_values",
       feedback="The p-value is (1 + count) / (n_perm + 1): when no shuffle is as extreme it is 1 / (n_perm + 1), never 0, "
       "and when the observed statistic is 0 every shuffle counts and it is exactly 1.")
def bounds(s):
    # Fifteen against fifteen: a shuffle reproduces the split (or its mirror) with probability 2 / C(30, 15), so a
    # correct test reports 1/1000 except about once in 78,000 draw orders.
    far = pair(s, "permutation_test", (list(np.arange(15.0) + 20), list(np.arange(15.0)), MEAN_GAP, 999, np.random.default_rng(5)), "groups far apart, 999 shuffles")
    expect.true(abs(far[1] - 1 / 1000) < 1e-12,
                f"Two groups of fifteen that do not overlap gave p = {far[1]}; with 999 shuffles it should be 1/1000, never 0.")
    expect.true(far[1] > 0, "A permutation p-value can never be 0.")
    same = pair(s, "sign_flip_test", ([0.01, -0.01, 0.02, -0.02], MEAN, 500, np.random.default_rng(6)), "a sample whose mean is 0")
    expect.close(same[1], 1.0, kind="closed_form", what="sign_flip_test(a sample whose mean is 0, ...)[1]")


@check("Nothing passed in is changed", category="quality", concept="stat.permutation_tests",
       feedback="Shuffle a pooled copy, never the caller's arrays; `rng.shuffle(a)` rearranges `a` itself.")
def no_mutation(s):
    a, b, x = np.array(A), np.array(B), np.array(X)
    s.fn("permutation_test")(a, b, MEAN_GAP, 50, np.random.default_rng(7))
    s.fn("sign_flip_test")(x, MEAN, 50, np.random.default_rng(8))
    expect.true(np.array_equal(a, A) and np.array_equal(b, B) and np.array_equal(x, X), "A test changed the samples it was given.")


@check("FY2023's cohort", concept="stat.permutation_tests",
       feedback="The raisers' mean next-year return minus the others', and its permutation p-value: about 0.48.")
def cohort(s):
    import pandas as pd
    c = pd.read_csv("dividend_cohorts.csv")
    c = c[c["fiscal_year"] == 2023]
    a, b = c.loc[c["raised"], "next_year_return"].to_numpy(), c.loc[~c["raised"], "next_year_return"].to_numpy()
    got = pair(s, "permutation_test", (a, b, MEAN_GAP, 20_000, np.random.default_rng(20261324)), "fy2023 raisers, others, mean gap, 20000, rng")
    expect.close(got[0], a.mean() - b.mean(), kind="closed_form", what="permutation_test(fy2023 ...)[0]")
    # 0.4780 is the share of 1,000,000 shuffles (the author's reference), standard error 0.0005.
    expect.estimate(got[1], 0.4780, math.sqrt(0.478 * 0.522 / 20_000 + 0.0005**2), what="permutation_test(fy2023 ...)[1]")
