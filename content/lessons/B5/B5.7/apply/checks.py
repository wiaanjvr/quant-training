import numpy as np
import pandas as pd

from qcheck import check, expect, short

_feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
FEED = _feed.pivot(index="date", columns="ticker", values="close")[["AMM", "GRB"]].pct_change(fill_method=None).dropna()
_p = pd.read_csv("prices.csv", parse_dates=["date"])
CLEAN = _p.pivot(index="date", columns="ticker", values="close")[["AMM", "GRB"]].pct_change().loc[FEED.index]
FIELDS = {"pearson_feed": "number", "pearson_clean": "number", "robust_feed": "number", "robust_clean": "number",
          "robust_moves_less": "bool", "advice": "text"}


def normal_pair(n, rho, seed):
    z = np.random.default_rng(seed).multivariate_normal([0.0, 0.0], [[1.0, rho], [rho, 1.0]], n)
    return 0.01 * z[:, 0], 0.012 * z[:, 1] + 0.0003


def corr(s, x, y, label):
    got = s.call("robust_correlation", x, y)
    expect.true(isinstance(got, (float, np.floating)) and -1.0 - 1e-12 <= float(got) <= 1.0 + 1e-12,
                f"`robust_correlation({label})` should return a float between -1 and 1, but it returned {short(got)}.")
    return float(got)


@check("Well-behaved data: close to the ordinary correlation", concept="stat.robust_estimators",
       feedback="On clean normal returns a robust correlation should estimate the same number as Pearson's. A rank "
       "correlation needs no correction to come within the tolerance; Kendall's tau needs turning into a correlation, "
       "sin(pi tau / 2).")
def clean_normal(s):
    x, y = normal_pair(4000, 0.6, 20261223)
    got = corr(s, x, y, "4,000 normal days with correlation 0.6")
    expect.true(abs(got - 0.6) < 0.07, f"`robust_correlation` gave {got:.3f} on 4,000 normal days whose correlation is 0.6; it should be within 0.07.")


@check("One bad day barely moves it", concept="stat.breakdown_point",
       feedback="A single absurd value has unbounded influence on Pearson's correlation. Build the estimate from "
       "summaries with a high breakdown point (medians, the MAD, ranks) so that one day cannot carry it away.")
def one_bad_day(s):
    x, y = normal_pair(250, 0.5, 20261224)
    before = corr(s, x, y, "250 normal days")
    x = x.copy()
    x[100], x[101] = 9.0, -0.9
    after = corr(s, x, y, "the same days with one bad print")
    expect.true(abs(after - before) < 0.05, f"One bad print moved `robust_correlation` from {before:.3f} to {after:.3f}; it should move by less than 0.05.")


@check("A twentieth of the days are garbage", concept="stat.breakdown_point",
       feedback="With one day in twenty replaced by huge random values in both series, the estimate should stay within "
       "0.2 of the good days' correlation. An estimator that tolerates only a sliver of bad data (a breakdown point of zero, or "
       "a winsorisation at 1%) cannot.")
def contaminated(s):
    x, y = normal_pair(4000, 0.6, 20261225)
    rng = np.random.default_rng(20261226)
    bad = rng.choice(4000, 200, replace=False)
    x, y = x.copy(), y.copy()
    x[bad], y[bad] = rng.normal(0, 0.3, 200), rng.normal(0, 0.3, 200)
    got = corr(s, x, y, "4,000 days, 200 of them garbage")
    expect.true(abs(got - 0.6) < 0.2, f"With 5% of the days garbage, `robust_correlation` gave {got:.3f}; it should stay within 0.2 of 0.6.")


@check("It behaves like a correlation", category="edge", concept="stat.robust_estimators",
       feedback="A correlation is symmetric, ignores the units and the level of each series, changes sign when one "
       "series is negated, and is 1 for an exact positive straight line.")
def properties(s):
    x, y = normal_pair(300, 0.4, 20261227)
    base = corr(s, x, y, "x, y")
    expect.close(corr(s, y, x, "y, x"), base, tol=1e-9, what="robust_correlation(y, x)")
    expect.close(corr(s, 3.0 * x + 0.02, y, "3 * x + 0.02, y"), base, tol=1e-9, what="robust_correlation(3 * x + 0.02, y)")
    expect.close(corr(s, -x, y, "-x, y"), -base, tol=1e-9, what="robust_correlation(-x, y)")
    expect.close(corr(s, x, 2.0 * x + 0.001, "x, 2 * x + 0.001"), 1.0, tol=1e-9, what="robust_correlation(x, 2 * x + 0.001)")


@check("FINDINGS: AMM and Garrowby Bank", concept="stat.pearson_spearman",
       feedback="Both Pearson figures come from the same days: those on which the feed has a return for both. Your two "
       "robust figures must come from your own robust_correlation on those days, feed and clean.")
def findings(s):
    found = s.findings(FIELDS)
    pf, pc = FEED["AMM"].corr(FEED["GRB"]), CLEAN["AMM"].corr(CLEAN["GRB"])
    expect.close(found["pearson_feed"], pf, tol=1e-9, what='FINDINGS["pearson_feed"]')
    expect.close(found["pearson_clean"], pc, tol=1e-9, what='FINDINGS["pearson_clean"]')
    rf = corr(s, FEED["AMM"].to_numpy(), FEED["GRB"].to_numpy(), "AMM and GRB on the feed")
    rc = corr(s, CLEAN["AMM"].to_numpy(), CLEAN["GRB"].to_numpy(), "AMM and GRB on clean prices")
    expect.close(found["robust_feed"], rf, tol=1e-9, what='FINDINGS["robust_feed"]')
    expect.close(found["robust_clean"], rc, tol=1e-9, what='FINDINGS["robust_clean"]')
    expect.true(bool(found["robust_moves_less"]) == (abs(rf - rc) < abs(pf - pc)),
                '`FINDINGS["robust_moves_less"]` should compare how far each estimate moved between the clean prices and the feed.')


@check("Nothing passed in is changed", category="quality", concept="stat.robust_estimators",
       feedback="Work on new arrays; never sort, standardise or overwrite the caller's series in place.")
def no_mutation(s):
    s.expect_no_mutation("robust_correlation", FEED["AMM"].copy(), FEED["GRB"].copy())
    x, y = normal_pair(100, 0.3, 1)
    s.expect_no_mutation("robust_correlation", x.copy(), y.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.breakdown_point",
       feedback="On a hidden pair with a negative correlation and a few bad prints in each series, the estimate was "
       "carried away. The robust tests apply to negative correlations as much as positive ones.")
def negative(s):
    x, y = normal_pair(1500, -0.5, 20261228)
    x, y = x.copy(), y.copy()
    x[[10, 500, 900]] = [8.0, -0.9, 5.0]
    y[[11, 501, 1200]] = [-0.9, 9.0, 7.5]
    got = corr(s, x, y, "a hidden pair")
    expect.true(abs(got + 0.5) < 0.1, "The estimate should stay near the good days' correlation.")


@check("Hidden check", hidden=True, category="edge", concept="stat.robust_estimators",
       feedback="A hidden case passes two pandas Series with different date indexes but the same length, already aligned "
       "by the caller. Work on their values, not their labels.")
def series(s):
    a = FEED["AMM"].iloc[:120].reset_index(drop=True)
    b = FEED["GRB"].iloc[:120]
    want = corr(s, a.to_numpy(), b.to_numpy(), "two arrays")
    got = corr(s, a, b, "two Series with different indexes")
    expect.close(got, want, tol=1e-9, what="robust_correlation(two Series with different indexes)")
