import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_prices = pd.read_csv("prices.csv", parse_dates=["date"])
_closes = _prices.pivot(index="date", columns="ticker", values="close").sort_index()


def returns_of(ticker):
    x = _closes[ticker].to_numpy()
    return x[1:] / x[:-1] - 1


JNF, KMP = returns_of("JNF"), returns_of("KMP")
KEYS = ["days", "observed", "p_normal", "p_t", "at_least_normal", "at_least_t", "normal_plausible", "t_plausible"]
YEARS = 20_000


def reference(r, threshold):
    """Independent route: the normal cdf through erfc, the binomial tail by summing terms."""
    r = np.asarray(r, dtype=float)
    n, k = len(r), int((r <= threshold).sum())
    mean = r.sum() / n
    sd = math.sqrt(((r - mean) ** 2).sum() / (n - 1))
    p_normal = 0.5 * math.erfc(-((threshold - mean) / sd) / math.sqrt(2))
    df, loc, scale = stats.t.fit(r)
    p_t = float(stats.t.cdf((threshold - loc) / scale, df))

    def at_least(p):
        return 1.0 if k == 0 else sum(math.comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(k, n + 1))

    return {"days": n, "observed": k, "p_normal": p_normal, "p_t": p_t,
            "at_least_normal": at_least(p_normal), "at_least_t": at_least(p_t),
            "normal_plausible": at_least(p_normal) >= 0.01, "t_plausible": at_least(p_t) >= 0.01}


def report(s, r, threshold, label):
    got = s.call("tail_report", r, threshold)
    expect.true(isinstance(got, dict) and set(got) == set(KEYS),
                f"`tail_report({label})` should be a dict with the keys {KEYS}, but it is {short(got)}.")
    return got


def compare(got, want, label):
    expect.equal(int(got["days"]), want["days"], what=f'tail_report({label})["days"]')
    expect.equal(int(got["observed"]), want["observed"], what=f'tail_report({label})["observed"]')
    expect.close(got["p_normal"], want["p_normal"], tol=1e-15, rel=1e-9, what=f'tail_report({label})["p_normal"]')
    expect.close(got["p_t"], want["p_t"], tol=1e-12, rel=1e-6, what=f'tail_report({label})["p_t"]')
    expect.close(got["at_least_normal"], want["at_least_normal"], tol=1e-15, rel=1e-6, what=f'tail_report({label})["at_least_normal"]')
    expect.close(got["at_least_t"], want["at_least_t"], tol=1e-12, rel=1e-5, what=f'tail_report({label})["at_least_t"]')
    for key in ("normal_plausible", "t_plausible"):
        expect.true(bool(got[key]) == want[key], f'`tail_report({label})["{key}"]` should be {want[key]}.')


@check("The report for Juniper Foods at -5%", concept="prob.fat_tails",
       feedback="Count the days at or below the threshold, fit each model, take its cdf at the threshold, and turn each "
       "daily probability into P(at least that many days) with a binomial over the number of days.")
def juniper(s):
    compare(report(s, JNF, -0.05, "jnf, -0.05"), reference(JNF, -0.05), "jnf, -0.05")


@check("The report for the index's bad day reaches the same verdict", concept="prob.common_distributions",
       feedback="The same report must work for any series. For the index at the 12 March 2024 loss, three days were "
       "observed: nearly impossible under the normal, unremarkable under the t.")
def index(s):
    levels = pd.read_csv("index.csv")["level"].to_numpy()
    r = levels[1:] / levels[:-1] - 1
    march = -0.04554971828841181              # 12 March 2024
    compare(report(s, r, march, "index returns, the 12 March 2024 loss"), reference(r, march),
            "index returns, the 12 March 2024 loss")


@check("simulate_bad_years: one integer count per year, reproducible from rng", concept="prob.simulation",
       feedback="Return an integer array with one entry per simulated year. Draw from the fitted t with your own "
       "generator: `stats.t.rvs(..., random_state=rng)` or `rng.standard_t`. Without `random_state`, scipy uses "
       "hidden global state and a seed no longer reproduces the result.")
def sim_shape(s):
    expect.true(not s.uses_global_random(within="simulate_bad_years"),
                "`simulate_bad_years` draws from global random state instead of `rng`.")
    counts = s.call("simulate_bad_years", JNF, -0.05, 50, rng=np.random.default_rng(20261202))
    expect.true(isinstance(counts, np.ndarray) and counts.shape == (50,) and np.issubdtype(counts.dtype, np.integer),
                f"`simulate_bad_years(jnf, -0.05, 50, rng)` should be an integer array of 50 counts, but it is {short(counts)}.")
    expect.true(int(counts.min()) >= 0 and int(counts.max()) <= 252, "Each count must lie between 0 and 252 days.")
    s.expect_reproducible("simulate_bad_years", JNF, -0.05, 200)


@check("The simulated years agree with the t's daily probability", category="numerical", concept="prob.simulation",
       feedback="With independent days, a year's count is binomial with 252 days and the t's daily probability: on "
       "average 252 p bad days, and at least one in a share 1 - (1 - p)^252 of years. Draw from the t fitted to the "
       "returns you were given, with all three of its parameters.")
def sim_rates(s):
    counts = np.asarray(s.call("simulate_bad_years", JNF, -0.05, YEARS, rng=np.random.default_rng(20261203)))
    p = reference(JNF, -0.05)["p_t"]
    expect.estimate(counts.mean(), 252 * p, math.sqrt(252 * p * (1 - p) / YEARS), what="simulate_bad_years(...).mean()")
    some = 1 - (1 - p) ** 252
    expect.estimate((counts >= 1).mean(), some, math.sqrt(some * (1 - some) / YEARS), what="(simulate_bad_years(...) >= 1).mean()")


@check("Hidden check", hidden=True, category="edge", concept="prob.fat_tails",
       feedback="A hidden case is a holding whose left tail, at the threshold used, is not unusually fat for a normal. "
       "The verdict must follow from the probabilities, not from an expectation that the normal always fails.")
def kimber(s):
    compare(report(s, KMP, -0.05, "hidden"), reference(KMP, -0.05), "hidden")


@check("Hidden check", hidden=True, category="edge", concept="prob.pmf_pdf_cdf",
       feedback="A hidden case uses a threshold no day reached. At least zero bad days is certain, P(K >= 0) = 1, so "
       "both models are plausible. Another uses a threshold equal to an actual return, which must be counted.")
def no_days(s):
    compare(report(s, JNF, -0.5, "hidden"), reference(JNF, -0.5), "hidden")
    worst = float(JNF.min())
    got = report(s, JNF, worst, "hidden")
    expect.equal(int(got["observed"]), 1, what="observed at the worst day")


@check("Hidden check", hidden=True, category="edge", concept="ds.scipy_stats",
       feedback="A hidden case passes the returns as a list and as a pandas Series. Convert them to a float array "
       "first: a Series' `std()` already uses ddof=1 and a list has no `std()` at all.")
def inputs(s):
    want = reference(JNF, -0.05)
    compare(report(s, JNF.tolist(), -0.05, "hidden"), want, "hidden")
    compare(report(s, pd.Series(JNF), -0.05, "hidden"), want, "hidden")
