import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_h = pd.read_csv("holdings.csv")
_b = _h[_h["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
_w = _b / _b.sum()
OKAFOR = (_p.pivot(index="date", columns="ticker", values="close")[_w.index].pct_change().dropna() @ _w).to_numpy()
H = 0.0032
MEAN, VAR = OKAFOR.mean(), OKAFOR.var()
D = OKAFOR - MEAN
FIELDS = {"sd_inflation": "number", "median_outcome": "number", "outcome_5pct": "number",
          "p_loss_over_10pct": "number", "what_it_is_not": "text"}

# One-year outcomes under matched draws: exact moments (independent days with the data's mean and variance on n)
YEAR_MEAN = (1 + MEAN) ** 252 - 1
YEAR_VAR = ((1 + MEAN) ** 2 + VAR) ** 252 - (1 + MEAN) ** 504
# Quantiles from 8,000,000 paths (content/datasets/generators/lesson_files/b5b/b5_6_figures.py), with the outcome's
# density at each, for the standard error of a sample quantile from N paths: sqrt(p (1 - p) / N) / density.
# (400,000 paths put the loss share 2 standard errors low, which a sweep over seeds showed as a bias in z.)
TRUE_MEDIAN, DENSITY_MEDIAN = 0.075504, 2.4625
TRUE_Q05, DENSITY_Q05 = -0.161648, 0.8069
TRUE_P10 = 0.119410
REF_PATHS = 8_000_000


def quantile_se(p, density, n):
    return math.sqrt(p * (1 - p) / n + p * (1 - p) / REF_PATHS) / density


def mixture_moments(h, shrink=1.0):
    """Variance and fourth central moment of draws m + shrink (x_I + h Z - m)."""
    var = (VAR + h**2) * shrink**2
    mu4 = (np.mean(D**4) + 6 * h**2 * VAR + 3 * h**4) * shrink**4
    return var, mu4


def draws(s, name, data, h, size, seed):
    got = s.call(name, data, h, size, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, np.ndarray), f"`{name}(...)` should return a NumPy array, but it returned {short(got)}.")
    expect.true(got.shape == (size,), f"`{name}(okafor, {h}, {size}, rng)` should return {size} draws, but its shape is {got.shape}.")
    return got


@check("Every draw comes from rng, and a seed reproduces it", concept="se.reproducibility",
       feedback="Draw every random number from the `rng` argument (rng.integers, rng.standard_normal or rng.normal), "
       "never from np.random's global functions or from a generator made inside the function.")
def reproducible(s):
    for name in ("kde_sample", "matched_sample", "one_year_outcomes"):
        expect.true(not s.uses_global_random(within=name), f"`{name}` draws from global random state instead of `rng`.")
    s.expect_reproducible("kde_sample", OKAFOR, H, 50)
    s.expect_reproducible("matched_sample", OKAFOR, H, 50)
    s.expect_reproducible("one_year_outcomes", OKAFOR, H, 20)


@check("KDE draws: the data's mean, and its variance plus h squared", concept="stat.kde",
       feedback="A draw from a Gaussian KDE is one observation, chosen with equal probability, plus an independent "
       "normal step whose standard deviation is the bandwidth. Its variance is the data's (on n) plus h squared.")
def kde_moments(s):
    n = 200_000
    got = draws(s, "kde_sample", OKAFOR, H, n, 20261212)
    var, mu4 = mixture_moments(H)
    expect.estimate(float(got.mean()), MEAN, math.sqrt(var / n), what="kde_sample(okafor, 0.0032, 200_000, rng).mean()")
    expect.estimate(float(got.var()), var, math.sqrt((mu4 - var**2) / n), what="kde_sample(okafor, 0.0032, 200_000, rng).var()")


@check("Matched draws: the data's mean and variance", concept="stat.bandwidth",
       feedback="Remove the smoothing's extra variance without moving the mean: shrink each KDE draw's distance from the "
       "data's mean by 1 / sqrt(1 + h^2 / variance), the variance taken on n.")
def matched_moments(s):
    n = 200_000
    got = draws(s, "matched_sample", OKAFOR, H, n, 20261213)
    shrink = 1 / math.sqrt(1 + H**2 / VAR)
    var, mu4 = mixture_moments(H, shrink)
    expect.estimate(float(got.mean()), MEAN, math.sqrt(var / n), what="matched_sample(okafor, 0.0032, 200_000, rng).mean()")
    expect.estimate(float(got.var()), VAR, math.sqrt((mu4 - var**2) / n), what="matched_sample(okafor, 0.0032, 200_000, rng).var()")


@check("A year compounds 252 matched days", concept="stat.kde",
       feedback="Each path is the product of (1 + r) over 252 independent matched daily draws, minus one. Its mean is "
       "(1 + mean daily return)^252 - 1 exactly, whatever the shape of the days; adding the daily returns instead of "
       "compounding them falls short of that.")
def year_mean(s):
    n = 20_000
    for shift, seed in ((0.0, 20261214), (0.002, 20261218)):
        data = OKAFOR + shift
        mean = MEAN + shift
        want = (1 + mean) ** 252 - 1
        var = ((1 + mean) ** 2 + VAR) ** 252 - (1 + mean) ** 504
        label = "okafor" if shift == 0 else f"okafor + {shift}"
        got = s.call("one_year_outcomes", data, H, n, rng=np.random.default_rng(seed))
        expect.true(isinstance(got, np.ndarray) and got.shape == (n,),
                    f"`one_year_outcomes({label}, 0.0032, 20_000, rng)` should return 20,000 outcomes, but it returned {short(got)}.")
        expect.estimate(float(got.mean()), want, math.sqrt(var / n), what=f"one_year_outcomes({label}, 0.0032, 20_000, rng).mean()")


@check("FINDINGS for the Okafor trust", concept="stat.quantiles",
       feedback="sd_inflation is sqrt(1 + h^2 / variance) with the variance on n. The median, the 5% quantile and the "
       "share of paths losing more than 10% come from 20,000 one-year outcomes of matched draws at bandwidth 0.0032.")
def findings(s):
    found = s.findings(FIELDS)
    n = 20_000
    expect.close(found["sd_inflation"], math.sqrt(1 + H**2 / VAR), kind="closed_form", what='FINDINGS["sd_inflation"]')
    expect.estimate(found["median_outcome"], TRUE_MEDIAN, quantile_se(0.5, DENSITY_MEDIAN, n), what='FINDINGS["median_outcome"]')
    expect.estimate(found["outcome_5pct"], TRUE_Q05, quantile_se(0.05, DENSITY_Q05, n), what='FINDINGS["outcome_5pct"]')
    expect.estimate(found["p_loss_over_10pct"], TRUE_P10,
                    math.sqrt(TRUE_P10 * (1 - TRUE_P10) * (1 / n + 1 / REF_PATHS)), what='FINDINGS["p_loss_over_10pct"]')


@check("Nothing passed in is changed", category="quality", concept="stat.kde",
       feedback="Draw into new arrays; never shuffle, centre or rescale the caller's data in place.")
def no_mutation(s):
    s.expect_no_mutation("kde_sample", OKAFOR.copy(), H, 100, rng=np.random.default_rng(1))
    s.expect_no_mutation("matched_sample", OKAFOR.copy(), H, 100, rng=np.random.default_rng(1))


@check("Hidden check", hidden=True, category="correctness", concept="stat.kde",
       feedback="Draws from a KDE must keep the data's shape: from two well-separated clusters they must come out in two "
       "clusters. A single normal with the right mean and variance has the moments of the KDE but not its shape.")
def two_clusters(s):
    n, data, h = 20_000, np.array([-1.0, 1.0]), 0.1
    near = lambda x: float(np.mean(np.abs(np.abs(x) - 1.0) < 0.3))
    p = 1 - 2 * stats.norm.sf(3.0)
    got = draws(s, "kde_sample", data, h, n, 20261215)
    expect.estimate(near(got), p, math.sqrt(p * (1 - p) / n), what="share of kde_sample([-1, 1], 0.1, ...) within 0.3 of a cluster")
    shrink = 1 / math.sqrt(1 + h**2)
    p = stats.norm.cdf((1.3 / shrink - 1) / h) - stats.norm.cdf((0.7 / shrink - 1) / h)
    got = draws(s, "matched_sample", data, h, n, 20261216)
    expect.estimate(near(got), p, math.sqrt(p * (1 - p) / n), what="share of matched_sample([-1, 1], 0.1, ...) within 0.3 of a cluster")


@check("Hidden check", hidden=True, category="correctness", concept="stat.bandwidth",
       feedback="With a bandwidth as large as the data's own standard deviation, the spread of the one-year outcomes was "
       "wrong. Each simulated day must be a matched draw, whose variance is the data's however wide the bandwidth, and "
       "the 252 days must compound.")
def year_spread(s):
    n, h = 20_000, float(np.sqrt(VAR))
    got = s.call("one_year_outcomes", OKAFOR, h, n, rng=np.random.default_rng(20261217))
    sd = math.sqrt(YEAR_VAR)
    expect.estimate(float(np.std(got)), sd, sd * math.sqrt((6 - 1) / (4 * n)), what="the spread of one_year_outcomes at a wide bandwidth")
