import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BUY = pd.read_csv("buy_list.csv")
MANAGERS = pd.read_csv("managers.csv")
FEES = MANAGERS.set_index("manager")["fee"]
NAMES = sorted(BUY["manager"].unique())
COLUMNS = ["months", "alpha", "t", "p", "holm", "sign_flip_p", "posterior_prob", "years_needed", "verdict"]
# Shares of 1,000,000 sign patterns (the author's reference; standard error at most 0.0005).
FLIP = {"Greenshank Equity Income": 0.001111, "Shearwater Global Growth": 0.019241, "Halberd Active Equity": 0.79817,
        "Dotterel Income Builder": 0.440806}


def regression(y, x):
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    e = y - X @ coef
    S = np.zeros((2, 2))
    for t in range(n):
        S += e[t] ** 2 * np.outer(X[t], X[t])
    for lag in (1, 2, 3):
        for t in range(lag, n):
            S += (1 - lag / 4) * e[t] * e[t - lag] * (np.outer(X[t], X[t - lag]) + np.outer(X[t - lag], X[t]))
    r_inv = np.linalg.inv(r)
    bread = r_inv @ r_inv.T
    se = math.sqrt((bread @ S @ bread)[0, 0])
    return {"alpha": 12 * coef[0], "se": 12 * se, "t": coef[0] / se, "p": 2 * stats.t.sf(abs(coef[0] / se), n - 2),
            "vol": math.sqrt(e @ e / (n - 2) * 12), "months": n}


def reference(buy):
    out = {}
    for name in sorted(buy["manager"].unique()):
        g = buy[buy["manager"] == name]
        out[name] = regression(g["fund_return"].to_numpy(float), g["benchmark_return"].to_numpy(float))
    ps = sorted(v["p"] for v in out.values())
    m, cut = len(ps), -1.0
    for k, p in enumerate(ps):
        if p > 0.05 / (m - k):
            break
        cut = p
    for v in out.values():
        v["holm"] = v["p"] <= cut
        v["verdict"] = "skill" if v["alpha"] > 0 and v["holm"] else "luck" if v["alpha"] > 0 and v["p"] < 0.05 else "cannot tell"
    return out


REF = reference(BUY)


def table(s, buy, managers, seed, label):
    got = s.call("review", buy, managers, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, pd.DataFrame), f"`review({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.index), sorted(buy["manager"].unique()), what=f"list(review({label}).index)")
    missing = [c for c in COLUMNS if c not in got.columns]
    expect.true(not missing, f"`review({label})` is missing the columns {missing}.")
    return got


@check("One row per manager, the briefing's regression", concept="stat.ols",
       feedback="For every manager, alphabetically: the regression of fund on benchmark with an intercept, alpha the "
       "intercept times 12, t from Newey-West with 3 lags, p two-sided on n - 2 degrees of freedom.")
def regressions(s):
    got = table(s, BUY, MANAGERS, 20261421, "buy_list, managers, rng")
    for name in NAMES:
        for key, col in (("alpha", "alpha"), ("t", "t"), ("p", "p")):
            expect.close(got.loc[name, col], REF[name][key], kind="numerical", what=f'review(...).loc["{name}", "{col}"]')
        expect.equal(int(got.loc[name, "months"]), REF[name]["months"], what=f'review(...).loc["{name}", "months"]')


@check("Holm across the twenty", concept="stat.multiple_testing",
       feedback="Sort the twenty p-values; the k-th smallest (from 0) must be at most 0.05 / (20 - k), and the procedure "
       "stops at the first that is not. Only one manager passes.")
def holm_column(s):
    got = table(s, BUY, MANAGERS, 20261422, "buy_list, managers, rng")
    for name in NAMES:
        expect.true(bool(got.loc[name, "holm"]) == REF[name]["holm"], f'review(...).loc["{name}", "holm"] should be {REF[name]["holm"]}.')


@check("The sign-flip p-values", category="numerical", concept="stat.permutation_tests",
       feedback="Flip the signs of each manager's monthly active returns (fund minus benchmark) 10,000 times and count the "
       "flipped means at least as far from zero as the real one, plus one, over 10,001.")
def flips(s):
    got = table(s, BUY, MANAGERS, 20261423, "buy_list, managers, rng")
    for name, truth in FLIP.items():
        se = math.sqrt(truth * (1 - truth) / 10_000 + 0.0005**2) + 1 / 10_001
        expect.estimate(got.loc[name, "sign_flip_p"], truth, se, what=f'review(...).loc["{name}", "sign_flip_p"]')
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")


@check("The posterior probability of adding value after fees", concept="stat.shrinkage",
       feedback="Combine the prior N(0, 0.02^2) with alpha and its Newey-West standard error (both annual): the posterior "
       "mean is the alpha times 0.02^2 / (0.02^2 + se^2); report its upper tail above zero. The returns are NAV returns, "
       "already net of the fee, so comparing alpha with the fee would charge it twice.")
def posterior(s):
    got = table(s, BUY, MANAGERS, 20261424, "buy_list, managers, rng")
    for name in NAMES:
        a, se = REF[name]["alpha"], REF[name]["se"]
        k = 0.0004 / (0.0004 + se**2)
        want = 0.5 * math.erfc((0.0 - k * a) / (math.sqrt((1 - k) * 0.0004) * math.sqrt(2)))
        expect.close(got.loc[name, "posterior_prob"], want, kind="numerical", what=f'review(...).loc["{name}", "posterior_prob"]')


@check("Years needed to detect an alpha equal to the fee", concept="stat.power",
       feedback="The briefing's formula with the manager's fee as the edge and the regression's residual volatility, the "
       "square root of RSS over n - 2 times sqrt(12), as the tracking error.")
def years(s):
    got = table(s, BUY, MANAGERS, 20261425, "buy_list, managers, rng")
    z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
    for name in NAMES:
        expect.close(got.loc[name, "years_needed"], (z * REF[name]["vol"] / FEES[name]) ** 2, kind="numerical", what=f'review(...).loc["{name}", "years_needed"]')


@check("The verdicts", concept="stat.multiple_testing",
       feedback="Skill: positive alpha, significant after Holm. Luck: positive alpha, p below 0.05, not significant after "
       "Holm. Everything else cannot tell.")
def verdicts(s):
    got = table(s, BUY, MANAGERS, 20261426, "buy_list, managers, rng")
    for name in NAMES:
        expect.equal(got.loc[name, "verdict"], REF[name]["verdict"], what=f'review(...).loc["{name}", "verdict"]')


@check("Nothing passed in is changed", category="quality", concept="se.reproducibility",
       feedback="Select each manager's rows into new objects; never sort, filter or add columns to the caller's tables.")
def no_mutation(s):
    buy, managers = BUY.copy(), MANAGERS.copy()
    s.fn("review")(buy, managers, np.random.default_rng(5))
    expect.true(buy.equals(BUY) and managers.equals(MANAGERS), "`review` changed the tables it was given.")


@check("Hidden check", hidden=True, category="correctness", concept="stat.multiple_testing",
       feedback="A hidden case reviews a shorter list. Holm's thresholds depend on how many managers are on the list being "
       "reviewed, and each step's threshold is alpha over the number of hypotheses still standing, not alpha over the "
       "whole list (that is Bonferroni, which is stricter).")
def short_list(s):
    names = ["Dotterel Income Builder", "Greenshank Equity Income", "Shearwater Global Growth"]
    buy = BUY[BUY["manager"].isin(names)].reset_index(drop=True)
    got = table(s, buy, MANAGERS, 20261427, "a list of three managers, managers, rng")
    ref = reference(buy)
    for name in names:
        expect.equal(got.loc[name, "verdict"], ref[name]["verdict"], what=f'review(a list of three).loc["{name}", "verdict"]')


@check("Hidden check", hidden=True, category="edge", concept="stat.p_values",
       feedback="A hidden case adds a manager whose alpha is strongly negative. The briefing's rule gives skill and luck only "
       "to positive alphas; a significantly negative one is 'cannot tell' for this review.")
def negative(s):
    rng = np.random.default_rng(20261428)
    x = rng.normal(0.007, 0.045, 120).round(4)
    y = (x - 0.004 + rng.normal(0, 0.004, 120)).round(4)
    extra = pd.DataFrame({"manager": "Zz Underperformer", "month": [f"m{i:03d}" for i in range(120)], "fund_return": y, "benchmark_return": x})
    buy = pd.concat([BUY[BUY["manager"].isin(["Pintail Multi-Cap UK", "Shelduck Balanced Equity"])], extra], ignore_index=True)
    managers = pd.concat([MANAGERS, pd.DataFrame({"manager": ["Zz Underperformer"], "benchmark": ["Wealdmoor World Equity"], "fee": [0.01]})], ignore_index=True)
    got = table(s, buy, managers, 20261429, "a list with a strongly negative alpha")
    expect.equal(got.loc["Zz Underperformer", "verdict"], "cannot tell", what='review(...).loc["Zz Underperformer", "verdict"]')
