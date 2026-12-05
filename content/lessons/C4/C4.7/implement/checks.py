import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
HAEF, MWEF = _navs["HAEF"].pct_change(), _navs["MWEF"].pct_change()
MARKET = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_usd = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")]
RF = pd.Series(_usd["yield"].to_numpy() / 252, index=pd.DatetimeIndex(_usd["date"])).sort_index()
KEYS = {"alpha", "alpha_se", "alpha_t", "alpha_p", "beta", "beta_se", "beta_se_classical", "r2", "n"}


def reference(asset, market, rf):
    """Simple-regression closed forms written as sums, and White's variances as squared influence weights."""
    rows = [(d, asset[d], market[d], rf[d]) for d in asset.index
            if d in market.index and d in rf.index and not (pd.isna(asset[d]) or pd.isna(market[d]) or pd.isna(rf[d]))]
    y = np.array([r[1] - r[3] for r in rows])
    x = np.array([r[2] - r[3] for r in rows])
    n = len(y)
    xb, yb = x.mean(), y.mean()
    sxx = ((x - xb) ** 2).sum()
    b = ((x - xb) * (y - yb)).sum() / sxx
    a = yb - b * xb
    e = y - a - b * x
    w_a = 1 / n - xb * (x - xb) / sxx
    w_b = (x - xb) / sxx
    se_a, se_b = math.sqrt((w_a ** 2 * e ** 2).sum()), math.sqrt((w_b ** 2 * e ** 2).sum())
    t = a / se_a
    return {"alpha": 252 * a, "alpha_se": 252 * se_a, "alpha_t": t, "alpha_p": 2 * stats.t.sf(abs(t), n - 2),
            "beta": b, "beta_se": se_b, "beta_se_classical": math.sqrt(e @ e / (n - 2) / sxx),
            "r2": 1 - e @ e / ((y - yb) ** 2).sum(), "n": n}


def result(s, asset, market, rf, label):
    got = s.call("capm", asset, market, rf)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`capm({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def simulated(seed, n=600, beta=1.8, alpha=0.03, rf_level=0.05):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2019-01-02", periods=n)
    rf = pd.Series(rf_level / 252 + rng.normal(0, 0.00002, n), index=dates)
    m = pd.Series(0.0004 + rng.standard_t(5, n) * 0.008, index=dates)
    noise = rng.normal(0, 0.003, n) * (0.4 + 60 * np.abs(m.to_numpy() - 0.0004))
    asset = rf + alpha / 252 + beta * (m - rf) + noise
    return asset, m, rf


@check("daily_risk_free: the USD 3M yield over 252, by date", concept="port.beta_estimation",
       feedback="Keep the rows for the currency and the 3M tenor only, index them by date, and divide the yield by 252.")
def rf_usd(s):
    got = s.call("daily_risk_free", CURVES, "USD")
    expect.true(isinstance(got, pd.Series), f"`daily_risk_free(curves, \"USD\")` should return a Series, but it returned {short(got)}.")
    expect.equal(len(got), len(RF), what='len(daily_risk_free(curves, "USD"))')
    for day in ["2023-11-01", "2025-04-24", "2026-10-30"]:
        expect.close(got.loc[pd.Timestamp(day)], RF.loc[pd.Timestamp(day)], kind="closed_form", what=f'daily_risk_free(curves, "USD")[{day}]')


@check("daily_risk_free: any currency", concept="port.beta_estimation",
       feedback="The currency is an argument: a ZAR portfolio's risk-free rate is the ZAR 3M yield, never the USD one.")
def rf_other(s):
    got = s.call("daily_risk_free", CURVES, "ZAR")
    rows = CURVES[(CURVES["currency"] == "ZAR") & (CURVES["tenor"] == "3M")].set_index("date")["yield"]
    expect.close(got.loc[pd.Timestamp("2024-06-03")], rows.loc[pd.Timestamp("2024-06-03")] / 252, kind="closed_form",
                 what='daily_risk_free(curves, "ZAR")[2024-06-03]')


@check("Halberd: alpha, beta and R-squared from excess returns", concept="port.alpha",
       feedback="Regress Halberd's excess return (its return minus the same day's risk-free return) on the index's "
       "excess return, with an intercept, on the dates all three share. Alpha is the intercept times 252.")
def haef(s):
    got, ref = result(s, HAEF, MARKET, RF, "haef, market, rf"), reference(HAEF, MARKET, RF)
    for key in ("alpha", "beta", "r2"):
        expect.close(got[key], ref[key], kind="numerical", what=f'capm(haef, market, rf)["{key}"]')
    expect.true(isinstance(got["n"], (int, np.integer)) and int(got["n"]) == ref["n"],
                f'`capm(haef, market, rf)["n"]` should be the int {ref["n"]}, but it is {short(got["n"])}.')


@check("White and classical standard errors", category="numerical", concept="stat.heteroscedasticity",
       feedback="White's covariance is inv(X'X) times the sum of e_t^2 x_t x_t' times inv(X'X), with no n/(n - k) "
       "factor. The classical one is RSS / (n - 2) times inv(X'X). Only the intercept and its standard error are "
       "multiplied by 252.")
def standard_errors(s):
    got, ref = result(s, HAEF, MARKET, RF, "haef, market, rf"), reference(HAEF, MARKET, RF)
    for key in ("alpha_se", "beta_se", "beta_se_classical", "alpha_t"):
        expect.close(got[key], ref[key], kind="numerical", what=f'capm(haef, market, rf)["{key}"]')


@check("p-values are two-sided and stay accurate when small", category="numerical", concept="stat.p_values",
       feedback="Two-sided: twice the upper tail of a t distribution with n - 2 degrees of freedom beyond |t|. "
       "Use `stats.t.sf`, which stays accurate where 1 - cdf rounds to zero.")
def p_values(s):
    got, ref = result(s, MWEF, MARKET, RF, "mwef, market, rf"), reference(MWEF, MARKET, RF)
    expect.close(got["alpha_p"], ref["alpha_p"], rel=1e-6, tol=0, what='capm(mwef, market, rf)["alpha_p"]')
    asset, m, rf = simulated(20261205, alpha=0.40)
    got, ref = result(s, asset, m, rf, "a fund with a very large alpha"), reference(asset, m, rf)
    expect.true(ref["alpha_p"] < 1e-12 and got["alpha_p"] > 0,
                f'For an alpha with t = {ref["alpha_t"]:.1f}, `alpha_p` should be a tiny positive number, about '
                f'{ref["alpha_p"]:.1e}, but it is {short(got["alpha_p"])}.')
    expect.close(got["alpha_p"], ref["alpha_p"], rel=1e-6, tol=0, what='capm(...)["alpha_p"] for a very large alpha')


@check("Only the dates all three series share", category="edge", concept="stat.ols",
       feedback="The fund, the market and the risk-free rate may start and end on different days and have gaps. "
       "Join the three on their dates and drop any day on which one of them is missing before computing anything.")
def alignment(s):
    asset, m, rf = simulated(20261206)
    asset = asset.iloc[25:].copy()
    asset.iloc[[3, 50, 51]] = np.nan
    m = m.iloc[:-30].copy()
    m.iloc[100] = np.nan
    rf = rf.drop(rf.index[[200, 201]])
    got, ref = result(s, asset, m, rf, "three series with different dates and gaps"), reference(asset, m, rf)
    expect.true(int(got["n"]) == ref["n"], f'`capm(...)["n"]` should count the {ref["n"]} days all three share, but it is {short(got["n"])}.')
    for key in ("alpha", "beta", "alpha_se"):
        expect.close(got[key], ref[key], kind="numerical", what=f'capm(...)["{key}"] on misaligned series')


@check("Excess returns, not raw returns", concept="port.beta_estimation",
       feedback="A fund with a beta far from 1 shows the difference: a regression of raw returns puts (1 - beta) times "
       "the risk-free rate into the intercept. Subtract each day's risk-free return from both the fund and the market.")
def excess(s):
    asset, m, rf = simulated(20261207, beta=1.8, alpha=0.02, rf_level=0.08)
    got, ref = result(s, asset, m, rf, "a fund with beta 1.8 and an 8% risk-free rate"), reference(asset, m, rf)
    expect.close(got["alpha"], ref["alpha"], kind="numerical", what='capm(...)["alpha"] for a fund with beta 1.8')


@check("R-squared is the systematic share of variance", category="numerical", concept="port.systematic_idiosyncratic",
       feedback="With one regressor, R-squared equals beta squared times the market's excess-return variance over the "
       "fund's: the share of its risk that is market risk. The rest is idiosyncratic.")
def systematic_share(s):
    got = result(s, HAEF, MARKET, RF, "haef, market, rf")
    d = pd.concat([HAEF, MARKET, RF], axis=1).dropna().to_numpy()
    ep, em = d[:, 0] - d[:, 2], d[:, 1] - d[:, 2]
    expect.close(got["r2"], got["beta"] ** 2 * em.var(ddof=1) / ep.var(ddof=1), rel=1e-6,
                 what='capm(haef, market, rf)["r2"] against beta^2 Var(market) / Var(fund)')


@check("White's errors widen where the assumption fails", category="numerical", concept="stat.assumption_checks",
       feedback="When residuals are larger on big market days, the classical formula's assumption of one residual "
       "variance fails, and White's standard error of beta must come out clearly larger than the classical one.")
def assumption(s):
    asset, m, rf = simulated(20261208, beta=1.2, alpha=0.0)
    got, ref = result(s, asset, m, rf, "a fund with residuals that widen on big days"), reference(asset, m, rf)
    expect.true(ref["beta_se"] > 1.3 * ref["beta_se_classical"], "internal: the simulation should separate the two")
    expect.close(got["beta_se"], ref["beta_se"], kind="numerical", what='capm(...)["beta_se"] (White)')
    expect.close(got["beta_se_classical"], ref["beta_se_classical"], kind="numerical", what='capm(...)["beta_se_classical"]')


@check("Nothing passed in is changed", category="quality", concept="stat.ols",
       feedback="Build new Series and arrays; do not subtract the risk-free rate in place or drop rows from the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("capm", HAEF.copy(), MARKET.copy(), RF.copy())
    s.expect_no_mutation("daily_risk_free", CURVES.copy(), "USD")
