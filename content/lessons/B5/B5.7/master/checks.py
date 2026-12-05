import numpy as np
import pandas as pd

from qcheck import check, expect, short

_feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
FEED = _feed.pivot(index="date", columns="ticker", values="close").pct_change(fill_method=None).iloc[1:]
MARKET = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_p = pd.read_csv("prices.csv", parse_dates=["date"])
CLEAN = _p.pivot(index="date", columns="ticker", values="close").pct_change()
FIELDS = {"sbt_ols_feed": "number", "sbt_ols_clean": "number", "sbt_robust_feed": "number",
          "largest_gap": tuple(sorted(FEED.columns)), "note": "text"}


def ols(asset, market):
    """Least squares on the shared dates, from sums: an independent route."""
    joined = asset.to_frame("y").join(market.rename("x"), how="inner").dropna()
    x, y = joined["x"].to_numpy(float), joined["y"].to_numpy(float)
    b = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return y.mean() - b * x.mean(), b


def simulated(seed, n=750, beta=1.2):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2023-01-02", periods=n)
    m = rng.normal(0.0004, 0.01, n)
    a = 0.0002 + beta * m + rng.normal(0.0, 0.012, n)
    return pd.Series(a, index=dates), pd.Series(m, index=dates)


def beta_of(s, asset, market, label):
    got = s.call("robust_beta", asset, market)
    expect.true(isinstance(got, dict) and {"alpha", "beta"} <= set(got),
                f"`robust_beta({label})` should return a dict with \"alpha\" and \"beta\", but it returned {short(got)}.")
    value = got["beta"]
    expect.true(isinstance(value, (float, int, np.floating)) and np.isfinite(value),
                f'`robust_beta({label})["beta"]` should be a finite number, but it is {short(value)}.')
    return float(value)


@check("Well-behaved data: close to least squares", concept="stat.ols",
       feedback="On normal returns a robust beta should estimate the same slope as least squares. Measure the residuals' "
       "scale robustly, and make sure the weights only bite on unusually large residuals.")
def clean_data(s):
    asset, market = simulated(20261231)
    got = beta_of(s, asset, market, "750 normal days")
    want = ols(asset, market)[1]
    expect.true(abs(got - want) < 0.1, f"`robust_beta` gave {got:.3f} where least squares gives {want:.3f}; on well-behaved data they should agree within 0.1.")


@check("One bad print in the asset", concept="stat.breakdown_point",
       feedback="A decimal-point error gives one huge return and its reversal the next day. Least squares follows it; an "
       "estimator that caps each day's pull, or ignores the size of the residual, does not.")
def one_print(s):
    asset, market = simulated(20261232)
    before = beta_of(s, asset, market, "750 normal days")
    asset = asset.copy()
    asset.iloc[300], asset.iloc[301] = 9.0, -0.9
    after = beta_of(s, asset, market, "the same days with one bad print")
    expect.true(abs(after - before) < 0.1, f"One bad print moved the beta from {before:.3f} to {after:.3f}; it should move by less than 0.1.")


@check("One day in fifty is garbage", concept="stat.robust_estimators",
       feedback="With 2% of the asset's days replaced by large random values, the beta should stay within 0.2 of the "
       "good days' slope.")
def garbage(s):
    asset, market = simulated(20261233)
    good = ols(asset, market)[1]
    rng = np.random.default_rng(20261234)
    bad = rng.choice(len(asset), 15, replace=False)
    asset = asset.copy()
    asset.iloc[bad] = rng.normal(0, 0.5, 15)
    got = beta_of(s, asset, market, "750 days, 15 of them garbage")
    expect.true(abs(got - good) < 0.2, f"`robust_beta` gave {got:.3f} where the good days' slope is {good:.3f}.")


@check("It is equivariant like a regression", category="edge", concept="stat.ols",
       feedback="Doubling the asset's returns should double the beta, and adding c times the market's returns to the "
       "asset should add c, exactly (to 1e-6). Iterate to a tight tolerance, and make the residual scale move with the data.")
def equivariant(s):
    asset, market = simulated(20261235)
    base = beta_of(s, asset, market, "asset, market")
    expect.close(beta_of(s, 2.0 * asset, market, "2 * asset, market"), 2.0 * base, tol=1e-6, what='robust_beta(2 * asset, market)["beta"]')
    expect.close(beta_of(s, asset + 0.5 * market, market, "asset + 0.5 * market, market"), base + 0.5, tol=1e-6,
                 what='robust_beta(asset + 0.5 * market, market)["beta"]')


@check("FINDINGS: the feed's betas", concept="stat.robust_estimators",
       feedback="SBT's least-squares betas come from its feed returns and from the clean prices on the same days, each on "
       "the index's daily returns. The robust figure is your own function's on the feed, and the largest gap compares "
       "your robust beta with least squares for every feed ticker.")
def findings(s):
    found = s.findings(FIELDS)
    sbt = FEED["SBT"].dropna()
    expect.close(found["sbt_ols_feed"], ols(sbt, MARKET)[1], kind="numerical", what='FINDINGS["sbt_ols_feed"]')
    clean = ols(CLEAN["SBT"].loc[sbt.index], MARKET)[1]
    expect.close(found["sbt_ols_clean"], clean, kind="numerical", what='FINDINGS["sbt_ols_clean"]')
    mine = beta_of(s, FEED["SBT"], MARKET, "SBT on the feed, market")
    expect.close(found["sbt_robust_feed"], mine, tol=1e-9, what='FINDINGS["sbt_robust_feed"]')
    expect.true(abs(mine - clean) < 0.15, f"Your robust beta for SBT on the feed is {mine:.3f}, far from the clean {clean:.3f}.")
    gaps = {t: abs(ols(FEED[t], MARKET)[1] - beta_of(s, FEED[t], MARKET, f"{t} on the feed, market")) for t in FEED.columns}
    expect.equal(found["largest_gap"], max(gaps, key=gaps.get), what='FINDINGS["largest_gap"]')


@check("Nothing passed in is changed", category="quality", concept="stat.robust_estimators",
       feedback="Align into a new frame; never drop rows from, fill or overwrite the caller's Series.")
def no_mutation(s):
    s.expect_no_mutation("robust_beta", FEED["SBT"].copy(), MARKET.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.breakdown_point",
       feedback="A hidden asset with a negative beta and several bad prints was not handled: the robustness tests apply "
       "whatever the sign of the slope.")
def negative(s):
    asset, market = simulated(20261236, beta=-0.4)
    good = ols(asset, market)[1]
    asset = asset.copy()
    asset.iloc[[50, 51, 400, 401, 600]] = [8.0, -0.9, -0.9, 9.0, 4.0]
    got = beta_of(s, asset, market, "a hidden asset")
    expect.true(abs(got - good) < 0.2, "The robust beta should stay near the good days' slope.")


@check("Hidden check", hidden=True, category="edge", concept="stat.ols",
       feedback="A hidden asset starts later than the market, has missing days of its own, and the market has gaps too. "
       "Use only the dates on which both have a value, matched by date, never by position.")
def dates(s):
    asset, market = simulated(20261237)
    asset = asset.iloc[80:].copy()
    asset.iloc[[10, 200]] = np.nan
    market = market.copy()
    market.iloc[[5, 300, 301]] = np.nan
    joined = pd.concat([asset, market], axis=1).dropna()
    want = beta_of(s, joined.iloc[:, 0], joined.iloc[:, 1], "the aligned days")
    got = beta_of(s, asset, market, "a later, gappy asset and a gappy market")
    expect.close(got, want, tol=1e-9, what='robust_beta(a later, gappy asset, a gappy market)["beta"]')
    expect.true(abs(got - ols(asset, market)[1]) < 0.1, "On well-behaved aligned days the robust beta should be close to least squares.")
