import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
STC = _p[_p["ticker"] == "STC"].set_index("date")["close"]
_c = pd.read_csv("commodities.csv", parse_dates=["date"])
BRENT = _c[_c["commodity"] == "brent"].set_index("date")["price_usd"]
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
N = 3_000


def returns(series):
    v = series.to_numpy(float)
    return v[1:] / v[:-1] - 1


def partial_reference(a, b, m):
    """Correlation of what is left of each asset's returns after a least-squares line on the market's: a route through
    residuals, independent of the three-correlation formula."""
    ra, rb, rm = returns(a), returns(b), returns(m)
    def resid(y):
        slope = ((y - y.mean()) * (rm - rm.mean())).sum() / ((rm - rm.mean()) ** 2).sum()
        return y - y.mean() - slope * (rm - rm.mean())
    ea, eb = resid(ra), resid(rb)
    return (ea * eb).sum() / math.sqrt((ea**2).sum() * (eb**2).sum())


def simulated(link, beta_a, beta_b, drift_a, drift_b, seed):
    """Prices of two assets whose returns are beta x market + their own shocks, which correlate at `link`."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2014-01-01", periods=N + 1)
    m = rng.normal(0.0003, 0.010, N)
    shocks = rng.multivariate_normal([0, 0], [[1, link], [link, 1]], N) * 0.012
    ra = drift_a + beta_a * m + shocks[:, 0]
    rb = drift_b + beta_b * m + shocks[:, 1]
    level = lambda r, start: pd.Series(start * np.cumprod(np.r_[1.0, 1 + r]), index=dates)  # noqa: E731
    return level(ra, 40.0), level(rb, 85.0), level(m, 1000.0)


def value(s, a, b, m, label):
    got = s.call("market_free_correlation", a, b, m)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool) and -1 <= float(got) <= 1,
                f"`market_free_correlation({label})` should return a correlation between -1 and 1, but it returned {short(got)}.")
    return float(got)


def near(s, link, beta_a, beta_b, drift_a, drift_b, seed, label):
    got = value(s, *simulated(link, beta_a, beta_b, drift_a, drift_b, seed), label)
    expect.estimate(math.atanh(got), math.atanh(link), 1 / math.sqrt(N - 4), what=f"artanh of market_free_correlation({label})")


@check("Stanmore, Brent and the index", concept="stat.spurious_correlation",
       feedback="Work from daily simple returns, then remove what both assets share with the market's returns. Every "
       "correct way of holding the market fixed gives the same number here.")
def stanmore(s):
    expect.close(value(s, STC, BRENT, INDEX, "stc, brent, index"), partial_reference(STC, BRENT, INDEX), tol=1e-6,
                 what="market_free_correlation(stc, brent, index)")


@check("Another pair from the universe", concept="stat.spurious_correlation",
       feedback="The same calculation for Eastmere Water and Brightwater Software against the index: daily simple returns, "
       "with the market held fixed.")
def another_pair(s):
    a = _p[_p["ticker"] == "EMW"].set_index("date")["close"]
    b = _p[_p["ticker"] == "BWS"].set_index("date")["close"]
    expect.close(value(s, a, b, INDEX, "emw, bws, index"), partial_reference(a, b, INDEX), tol=1e-6,
                 what="market_free_correlation(emw, bws, index)")


@check("Units and order do not matter", category="edge", concept="stat.pearson_spearman",
       feedback="Returns have no units, and the relationship between two assets is the same whichever is named first.")
def invariance(s):
    base = value(s, STC, BRENT, INDEX, "stc, brent, index")
    expect.close(value(s, BRENT, STC, INDEX, "brent, stc, index"), base, kind="closed_form", what="market_free_correlation(brent, stc, index)")
    expect.close(value(s, STC * 100, BRENT / 7, INDEX * 3, "rescaled series"), base, kind="closed_form",
                 what="market_free_correlation(rescaled series)")
    s.expect_no_mutation("market_free_correlation", STC.copy(), BRENT.copy(), INDEX.copy())


@check("FINDINGS: from the broker's figure to nothing", concept="stat.correlation_inference",
       feedback="The level correlation is the broker's; the return correlation uses daily simple returns, and its "
       "interval comes from Fisher's transformation with n the number of return days. Oil adds information only if "
       "something is left once the market is held fixed.")
def findings(s):
    found = s.findings({"level_correlation": "number", "return_correlation": "number", "return_ci_low": "number",
                        "return_ci_high": "number", "market_free": "number", "oil_adds_information": "bool", "caveat": "text"})
    ra, rb = returns(STC), returns(BRENT)
    r = float(np.corrcoef(ra, rb)[0, 1])
    half = stats.norm.ppf(0.975) / math.sqrt(len(ra) - 3)
    expect.close(found["level_correlation"], float(np.corrcoef(STC, BRENT)[0, 1]), tol=1e-6, what='FINDINGS["level_correlation"]')
    expect.close(found["return_correlation"], r, tol=1e-6, what='FINDINGS["return_correlation"]')
    expect.close(found["return_ci_low"], math.tanh(math.atanh(r) - half), tol=1e-4, what='FINDINGS["return_ci_low"]')
    expect.close(found["return_ci_high"], math.tanh(math.atanh(r) + half), tol=1e-4, what='FINDINGS["return_ci_high"]')
    expect.close(found["market_free"], partial_reference(STC, BRENT, INDEX), tol=1e-6, what='FINDINGS["market_free"]')
    expect.true(not bool(found["oil_adds_information"]),
                "`FINDINGS[\"oil_adds_information\"]`: is anything left of the link once the market is held fixed?")


@check("Hidden check", hidden=True, category="numerical", concept="stat.spurious_correlation",
       feedback="A hidden case has two unrelated assets that trend strongly and both follow the market. Your function "
       "found a link that is not there: either it works on price levels, which share any trend, or it does not remove "
       "the market's influence completely.")
def no_link(s):
    near(s, 0.0, 0.9, 0.6, -0.0006, 0.0008, 20261291, "two trending, unrelated assets")


@check("Hidden check", hidden=True, category="numerical", concept="stat.spurious_correlation",
       feedback="A hidden case has assets with different exposures to the market, neither moving one for one with it. "
       "Subtracting the market's return from each, or ignoring the market altogether, leaves part of the market in the "
       "answer. Hold the market fixed in a way that allows for each asset's own exposure.")
def different_exposures(s):
    near(s, 0.0, 1.4, 0.3, 0.0, 0.0, 20261292, "unrelated assets, unequal market exposure")


@check("Hidden check", hidden=True, category="numerical", concept="stat.correlation_inference",
       feedback="A hidden case plants a genuine link between two assets, beyond the market, of known strength, in one "
       "case positive and in another negative. Your function did not recover it: it must measure the link that remains, "
       "not remove it, and keep its sign.")
def planted(s):
    near(s, 0.5, 0.8, 1.1, 0.0002, -0.0002, 20261293, "a planted link of 0.5")
    near(s, -0.3, 0.7, 0.9, 0.0, 0.0, 20261294, "a planted link of -0.3")
