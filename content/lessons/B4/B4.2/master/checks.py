import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

DATABASE = pd.read_csv("fund_database.csv")
DB_AVERAGE = float((DATABASE["fund_return"] - DATABASE["benchmark_return"]).mean())

# Survivors of a no-skill industry, from 40 million simulated funds per row (scratch generator b42_truth.py):
# survival probability p, mean m and variance v of a survivor's average annual active return. The standard error of
# the survivors' average in an industry of n funds is sqrt(v / (n p)). The Monte Carlo error of m is under 4e-6.
TRUTH = {
    (0.010, 0.05, -0.10, 10): (0.358591, 0.0049323, 9.3923e-05),
    (0.010, 0.05, -0.05, 10): (0.201411, 0.0090110, 8.4118e-05),
    (0.010, 0.05, -0.20, 10): (0.666087, -0.0017930, 1.26726e-04),
    (0.015, 0.06, -0.15, 5): (0.652158, -0.0005083, 3.56285e-04),
}
SPREAD_300 = 0.000939     # sd of the survivors' average across 100,000 simulated industries of 300 funds
N = 20_000


def survivors(s, n, years, fee, te, closure, seed):
    label = f"no_skill_survivors({n}, {years}, {fee}, {te}, {closure}, rng)"
    got = s.call("no_skill_survivors", n, years, fee, te, closure, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool),
                f"`{label}` should return a number, but it returned {short(got)}.")
    return float(got), label


def against_truth(s, fee, te, closure, years, seed):
    p, m, v = TRUTH[(fee, te, closure, years)]
    got, label = survivors(s, N, years, fee, te, closure, seed)
    expect.estimate(got, m, math.sqrt(v / (N * p)), what=label)


@check("The archive's facts: survivors with no skill average about +0.005 a year", category="numerical",
       concept="stat.sampling_distribution",
       feedback="Draw one (n_funds, years) array of active returns, -fee plus tracking error times a standard normal. A "
       "fund survives when every running sum of its active returns is at or above the closure level; average the "
       "survivors' fund-years only.")
def archive_facts(s):
    against_truth(s, 0.010, 0.05, -0.10, 10, 20261211)


@check("Stricter and looser closure rules", category="numerical", concept="stat.population_sample",
       feedback="The harsher the closure rule, the more of the unlucky funds are removed and the higher the survivors' "
       "average. A fund closes the first time its running sum falls below the level, whatever happens afterwards.")
def closure_rules(s):
    against_truth(s, 0.010, 0.05, -0.05, 10, 20261212)
    against_truth(s, 0.010, 0.05, -0.20, 10, 20261213)


@check("Every draw comes from rng, and a seed reproduces the industry", concept="prob.simulation",
       feedback="Draw every random number from the `rng` argument; `np.random.normal` and `random.gauss` use hidden "
       "global state, so a seed passed in would not reproduce the result.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="no_skill_survivors"),
                "`no_skill_survivors` draws from global random state instead of `rng`.")
    s.expect_reproducible("no_skill_survivors", 2_000, 10, 0.01, 0.05, -0.10)


@check("FINDINGS: the database, the no-skill benchmark and its spread", concept="stat.sampling_distribution",
       feedback="The database's figure averages its fund-years. The no-skill average should come from a very large "
       "simulated industry, and the spread from the standard deviation of the survivors' average across many separate "
       "industries (at least 500) of 300 funds. The verdict compares the first with the second, measured in spreads.")
def findings(s):
    found = s.findings({"database_average": "number", "no_skill_average": "number", "no_skill_spread": "number",
                        "explained_by_survivorship": "bool", "limitations": "text"})
    expect.close(found["database_average"], DB_AVERAGE, kind="closed_form", what='FINDINGS["database_average"]')
    p, m, v = TRUTH[(0.010, 0.05, -0.10, 10)]
    expect.estimate(found["no_skill_average"], m, math.sqrt(v / (100_000 * p)), what='FINDINGS["no_skill_average"]')
    expect.close(found["no_skill_spread"], SPREAD_300, rel=0.25, what='FINDINGS["no_skill_spread"]')
    expect.true(bool(found["explained_by_survivorship"]),
                "`FINDINGS[\"explained_by_survivorship\"]`: how many spreads separate the database's figure from what "
                "no-skill survivors average?")


@check("Hidden check", hidden=True, category="edge", concept="stat.estimators",
       feedback="A hidden case uses a closure level no fund can reach. With nobody removed, the survivors are the whole "
       "industry, and their average is simply minus the fee: an unbiased estimate of the true active return.")
def never_closes(s):
    got, label = survivors(s, N, 10, 0.012, 0.05, -1e9, 20261214)
    expect.estimate(got, -0.012, 0.05 / math.sqrt(N * 10), what="no_skill_survivors with a closure that never bites")


@check("Hidden check", hidden=True, category="edge", concept="stat.population_sample",
       feedback="A hidden case has no luck at all (a tracking error of zero): every fund earns exactly minus the fee "
       "each year. Then either every fund survives and the average is exactly -fee, or every fund closes and the "
       "answer is NaN, which must not raise an error.")
def no_luck(s):
    got, label = survivors(s, 500, 10, 0.005, 0.0, -0.10, 20261215)
    expect.close(got, -0.005, kind="closed_form", what="no_skill_survivors(500, 10, 0.005, 0.0, -0.10, rng)")
    got, label = survivors(s, 500, 10, 0.03, 0.0, -0.10, 20261216)
    expect.true(math.isnan(got), f"When no fund survives, `no_skill_survivors` should return NaN, but it returned {got}.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.sampling_distribution",
       feedback="A hidden case has a single year, where survivors are simply the funds whose one active return is at "
       "or above the closure level, and another market with a different fee, tracking error and horizon. Use every "
       "argument you are given; nothing about the archive's market may be fixed inside the function.")
def other_markets(s):
    fee, te, closure = 0.01, 0.05, -0.10
    a = (closure + fee) / te
    p = 1 - stats.norm.cdf(a)
    m = float(stats.truncnorm.mean(a, np.inf, loc=-fee, scale=te))
    v = float(stats.truncnorm.var(a, np.inf, loc=-fee, scale=te))
    got, label = survivors(s, N, 1, fee, te, closure, 20261217)
    expect.estimate(got, m, math.sqrt(v / (N * p)), what="no_skill_survivors over a single year")
    against_truth(s, 0.015, 0.06, -0.15, 5, 20261218)
