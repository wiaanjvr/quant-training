import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
MARKET = INDEX.pct_change()
HAEF, MWEF = _navs["HAEF"].pct_change(), _navs["MWEF"].pct_change()
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
SECURITIES = pd.read_csv("securities.csv")
KEYS = {"alpha", "alpha_se", "beta", "beta_se", "r2", "residual_vol", "n"}
COLUMNS = ["vendor_beta", "beta", "beta_se", "low", "high", "vendor_inside"]


def reference(asset, market):
    """Normal equations written out with sums, on the shared dates."""
    joined = asset.to_frame("y").join(market.rename("x"), how="inner").dropna()
    y, x = joined["y"].to_numpy(float), joined["x"].to_numpy(float)
    n = len(y)
    sxx = ((x - x.mean()) ** 2).sum()
    b = ((x - x.mean()) * (y - y.mean())).sum() / sxx
    a = y.mean() - b * x.mean()
    e = y - a - b * x
    s2 = (e**2).sum() / (n - 2)
    return {"alpha": 252 * a, "alpha_se": 252 * math.sqrt(s2 * (1 / n + x.mean() ** 2 / sxx)), "beta": b,
            "beta_se": math.sqrt(s2 / sxx), "r2": 1 - (e**2).sum() / ((y - y.mean()) ** 2).sum(),
            "residual_vol": math.sqrt(s2 * 252), "n": n}


def model(s, asset, market, label):
    got = s.call("market_model", asset, market)
    expect.true(isinstance(got, dict) and set(got) == KEYS,
                f"`market_model({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def agree(got, ref, label):
    expect.equal(int(got["n"]), ref["n"], what=f'market_model({label})["n"]')
    for key in ("alpha", "alpha_se", "beta", "beta_se", "r2", "residual_vol"):
        expect.close(got[key], ref[key], kind="numerical", what=f'market_model({label})["{key}"]')


@check("Halberd's market model", concept="stat.coefficient_inference",
       feedback="Regress Halberd's daily returns on the index's with an intercept; annualise the intercept and its "
       "standard error by multiplying by 252, and the residual standard deviation, on n - 2 degrees of freedom, by sqrt(252).")
def halberd(s):
    agree(model(s, HAEF, MARKET, "haef_returns, market_returns"), reference(HAEF, MARKET), "haef_returns, market_returns")


@check("The index fund: its fee, measured precisely", concept="stat.coefficient_inference",
       feedback="The same regression for MWEF. Its intercept is small and negative, and its standard error smaller still.")
def index_fund(s):
    got = model(s, MWEF, MARKET, "mwef_returns, market_returns")
    agree(got, reference(MWEF, MARKET), "mwef_returns, market_returns")


@check("A bond fund: a negative beta", concept="stat.ols",
       feedback="Nothing in the regression assumes a positive beta: the government bond ETF (SGBE) tends to rise when "
       "shares fall, so its slope on the index is negative.")
def bond_fund(s):
    sgbe = _navs["SGBE"].pct_change()
    agree(model(s, sgbe, MARKET, "sgbe_returns, market_returns"), reference(sgbe, MARKET), "sgbe_returns, market_returns")


@check("An asset that is exactly the market, levered", category="edge", concept="stat.coefficient_inference",
       feedback="When the asset is an exact straight line in the market, the fit is perfect: R-squared 1, no residual "
       "volatility, and the line's own intercept and slope.")
def exact(s):
    asset = 0.0001 + 1.3 * MARKET
    got = model(s, asset, MARKET, "0.0001 + 1.3 * market_returns, market_returns")
    expect.close(got["beta"], 1.3, kind="numerical", what='market_model(...)["beta"]')
    expect.close(got["alpha"], 0.0252, kind="numerical", what='market_model(...)["alpha"]')
    expect.close(got["r2"], 1.0, kind="numerical", what='market_model(...)["r2"]')
    expect.close(got["residual_vol"], 0.0, tol=1e-9, what='market_model(...)["residual_vol"]')


@check("Only the dates both series have", category="edge", concept="stat.ols",
       feedback="Pair the two series by date before fitting: an asset that starts later, has a missing day, or ends "
       "earlier must be matched with the market's returns on the same days, never by position.")
def alignment(s):
    asset = HAEF.iloc[120:700].copy()
    asset.iloc[40] = np.nan
    agree(model(s, asset, MARKET, "a shorter asset with a gap, market_returns"), reference(asset, MARKET),
          "a shorter asset with a gap, market_returns")


def table(s):
    got = s.call("beta_table", PRICES, INDEX, SECURITIES)
    expect.true(isinstance(got, pd.DataFrame), f"`beta_table(prices, index_levels, securities)` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.index), sorted(SECURITIES["ticker"]), what="list(beta_table(...).index)")
    expect.equal(list(got.columns), COLUMNS, what="list(beta_table(...).columns)")
    return got


@check("beta_table: one regression per share", concept="stat.ols",
       feedback="Each share's daily simple returns in its own currency, regressed on the index's daily returns; the "
       "vendor's figure comes from the `beta` column of securities.csv.")
def betas(s):
    got = table(s)
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    vendor = SECURITIES.set_index("ticker")["beta"]
    for ticker in ("ABE", "BWS", "STC", "YRP"):
        ref = reference(closes[ticker].pct_change(), MARKET)
        expect.close(got.loc[ticker, "beta"], ref["beta"], kind="numerical", what=f'beta_table(...).loc["{ticker}", "beta"]')
        expect.close(got.loc[ticker, "beta_se"], ref["beta_se"], kind="numerical", what=f'beta_table(...).loc["{ticker}", "beta_se"]')
        expect.close(got.loc[ticker, "vendor_beta"], vendor[ticker], kind="closed_form", what=f'beta_table(...).loc["{ticker}", "vendor_beta"]')


@check("The 95% intervals and the vendor's betas", concept="stat.coefficient_inference",
       feedback="The interval is beta plus and minus the t quantile at 0.975 on n - 2 degrees of freedom times beta's "
       "standard error. Only about one vendor beta in five lies inside.")
def intervals(s):
    got = table(s)
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    vendor = SECURITIES.set_index("ticker")["beta"]
    inside = 0
    for ticker in got.index:
        ref = reference(closes[ticker].pct_change(), MARKET)
        half = stats.t.ppf(0.975, ref["n"] - 2) * ref["beta_se"]
        low, high = ref["beta"] - half, ref["beta"] + half
        expect.close(got.loc[ticker, "low"], low, kind="numerical", what=f'beta_table(...).loc["{ticker}", "low"]')
        expect.close(got.loc[ticker, "high"], high, kind="numerical", what=f'beta_table(...).loc["{ticker}", "high"]')
        want = bool(low <= vendor[ticker] <= high)
        inside += want
        expect.true(bool(got.loc[ticker, "vendor_inside"]) == want,
                    f'beta_table(...).loc["{ticker}", "vendor_inside"] should be {want}: the vendor\'s {vendor[ticker]} against ({low:.3f}, {high:.3f}).')
    expect.true(inside == 12, "internal: twelve vendor betas should lie inside")


@check("Nothing passed in is changed", category="quality", concept="stat.ols",
       feedback="Align, pivot and compute into new objects; never add columns to the caller's tables or fill their gaps.")
def no_mutation(s):
    s.expect_no_mutation("market_model", HAEF.copy(), MARKET.copy())
    s.expect_no_mutation("beta_table", PRICES.copy(), INDEX.copy(), SECURITIES.copy())
