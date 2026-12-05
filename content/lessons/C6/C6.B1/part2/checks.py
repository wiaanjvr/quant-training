import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

POS = pd.read_csv("bekker_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"])
BR = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
FIELDS = {k: "number" for k in ("exceedances", "kupiec_p", "independence_p", "mean_exceedance_loss", "clustering",
                                 "month_var_scaled", "month_var_direct", "drawdown_probability")}
DD_TRUTH, DD_SE = 0.252005, math.sqrt(0.252005 * (1 - 0.252005) / 5000)   # c6b/b1_figures.py, 400,000 paths


def trust():
    usd = FX.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    rate = usd.div(usd["ZAR"], axis=0)
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    navs = NAV.pivot(index="date", columns="fund_id", values="nav")
    cols, vals = {}, {}
    for h, k, c, q, cv in POS[["holding", "kind", "currency", "quantity", "custodian_value"]].itertuples(index=False):
        if k == "bond":
            cols[h], vals[h] = BR[h], cv
        else:
            lv = (closes[h] if k == "share" else navs[h]) * rate[c]
            cols[h], vals[h] = lv.pct_change(), q * lv.iloc[-1]
    R = pd.DataFrame(cols).dropna()
    v = pd.Series(vals)
    return R @ (v / v.sum()).reindex(R.columns)


R = trust()


def ll(k, p):
    return k * math.log(p) if k > 0 else 0.0


def ref_backtest(r, c, window):
    x = r.to_numpy()
    f = np.array([-np.quantile(x[t - window:t], 1 - c) for t in range(window, len(x))])
    e = x[window:] < -f
    n, k, p = len(e), int(e.sum()), 1 - c
    lr = -2 * (ll(n - k, 1 - p) + ll(k, p) - ll(n - k, 1 - k / n) - ll(k, k / n))
    t = list(zip(e[:-1], e[1:]))
    n00, n01, n10, n11 = (sum(1 for a, b in t if (a, b) == pair) for pair in ((0, 0), (0, 1), (1, 0), (1, 1)))
    pi, p01 = (n01 + n11) / (n - 1), n01 / (n00 + n01)
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ind = -2 * (ll(n00 + n10, 1 - pi) + ll(n01 + n11, pi) - ll(n00, 1 - p01) - ll(n01, p01) - ll(n10, 1 - p11) - ll(n11, p11))
    return f, k, stats.chi2.sf(lr, 1), stats.chi2.sf(ind, 1), (-x[window:][e].mean() if k else 0.0)


def compare(s, r, c, window, label):
    got = s.call("var_backtest", r, c, window)
    keys = ("forecasts", "exceedances", "kupiec_p", "independence_p", "mean_exceedance_loss")
    expect.true(isinstance(got, dict) and all(k in got for k in keys),
                f"`var_backtest({label})` should return a dict with {', '.join(keys)}; it returned {short(got)}.")
    f, k, kp, ip, ml = ref_backtest(r, c, window)
    expect.seq_close(list(got["forecasts"].iloc[[0, -1]]), list(f[[0, -1]]), tol=1e-12, what=f'var_backtest({label})["forecasts"]')
    expect.equal(int(got["exceedances"]), k, what=f'var_backtest({label})["exceedances"]')
    for key, value in (("kupiec_p", kp), ("independence_p", ip), ("mean_exceedance_loss", ml)):
        expect.close(float(got[key]), float(value), rel=1e-8, tol=1e-12, what=f'var_backtest({label})["{key}"]')


@check("The trust's record at 99%", concept="risk.var_backtesting",
       feedback="Each day's forecast from the 250 returns before it; an exceedance is a return below minus the forecast; "
       "Kupiec and Christoffersen by the C6 sheet's section 9; the mean loss on exceedance days.")
def record(s):
    compare(s, R, 0.99, 250, "trust_returns")


@check("No forecast uses its own day or a later one", category="edge", concept="risk.var_backtesting",
       feedback="Cut the returns short and the forecasts for the days that remain must not change: a forecast for day t "
       "may use only the returns before t (C6 sheet, section 5).")
def no_lookahead(s):
    full = s.call("var_backtest", R, 0.99, 250)["forecasts"]
    cut = s.call("var_backtest", R.iloc[:500], 0.99, 250)["forecasts"]
    expect.seq_close(list(cut.to_numpy()), list(full.loc[cut.index].to_numpy()), tol=1e-15,
                     what="the forecasts on a shortened history against the full one")


@check("Hidden check", hidden=True, category="edge", concept="risk.var_backtesting",
       feedback="A return exactly at its forecast is not an exceedance: the failure test is strict, a return must be below "
       "minus the VaR.")
def boundary(s):
    r = pd.Series(np.zeros(15), index=pd.bdate_range("2026-01-05", periods=15))
    got = s.call("var_backtest", r, 0.99, 10)
    expect.equal(int(got["exceedances"]), 0, what="var_backtest(a return exactly at its forecast)['exceedances']")


@check("Clustering and the monthly figure", concept="risk.volatility_clustering",
       feedback="Clustering is the lag-1 autocorrelation of squared returns (Series.autocorr). The scaled month is the 1-day "
       "95% historical VaR times sqrt(21); the direct one is minus the 5% quantile of overlapping compounded 21-day returns.")
def behaviour(s):
    expect.close(float(s.call("clustering", R)), float((R ** 2).autocorr(1)), rel=1e-9, what="clustering(trust_returns)")
    expect.close(float(s.call("clustering", R, 5)), float((R ** 2).autocorr(5)), rel=1e-9, what="clustering(trust_returns, 5)")
    f = s.findings(FIELDS)
    g = np.cumprod(np.r_[1.0, 1 + R.to_numpy()])
    expect.close(f["month_var_scaled"], float(-np.quantile(R, 0.05) * math.sqrt(21)), rel=1e-9, what='FINDINGS["month_var_scaled"]')
    expect.close(f["month_var_direct"], float(-np.quantile(g[21:] / g[:-21] - 1, 0.05)), rel=1e-9, what='FINDINGS["month_var_direct"]')
    expect.close(f["clustering"], float((R ** 2).autocorr(1)), rel=1e-9, what='FINDINGS["clustering"]')


@check("The bootstrap's probability of a 10% fall", category="numerical", concept="stat.block_bootstrap",
       feedback="Blocks of 21 consecutive days, wrapping round the end, cut to 252; growth from 1; the share of paths whose "
       "worst fall is 10% or more. Your figure is more than four standard errors from the truth: check the blocks, the "
       "starting 1 and the threshold's sign.")
def bootstrap(s):
    steady = s.call("drawdown_probability", pd.Series([-0.011] * 30), -0.10, 10, 5, 50, np.random.default_rng(1))
    expect.close(float(steady), 1.0, tol=1e-12, what="drawdown_probability(30 days of -1.1%, -0.10, 10, 5, 50, rng)")
    got = s.call("drawdown_probability", R, -0.10, 252, 21, 5000, np.random.default_rng(20270107))
    expect.estimate(float(got), DD_TRUTH, DD_SE, what="drawdown_probability(trust, -0.10, 252, 21, 5000, rng)")
    s.expect_reproducible("drawdown_probability", R, -0.10, 252, 21, 2000)
    expect.true(not s.uses_global_random(within="drawdown_probability"), "drawdown_probability draws from global random state.")


@check("FINDINGS: the record", concept="risk.var_scaling",
       feedback="The backtest's figures at 99% with the 250-day window, and the bootstrap with 5,000 paths and a fresh "
       "default_rng(20261201).")
def findings(s):
    f = s.findings(FIELDS)
    _, k, kp, ip, ml = ref_backtest(R, 0.99, 250)
    expect.equal(int(f["exceedances"]), k, what='FINDINGS["exceedances"]')
    for key, value in (("kupiec_p", kp), ("independence_p", ip), ("mean_exceedance_loss", ml)):
        expect.close(f[key], float(value), rel=1e-8, what=f'FINDINGS["{key}"]')
    expect.estimate(f["drawdown_probability"], DD_TRUTH, DD_SE, what='FINDINGS["drawdown_probability"]')


@check("Hidden check", hidden=True, category="correctness", concept="se.reproducibility",
       feedback="A hidden rerun of your own drawdown_probability with the seed the brief names did not reproduce "
       "FINDINGS: every random figure must come from a fresh default_rng(20261201), never typed in or shared with another "
       "calculation.")
def reproduces(s):
    f = s.findings(FIELDS)
    again = s.call("drawdown_probability", R, -0.10, 252, 21, 5000, np.random.default_rng(20261201))
    expect.close(f["drawdown_probability"], float(again), tol=1e-12, what='FINDINGS["drawdown_probability"]')


@check("Hidden check", hidden=True, category="edge", concept="risk.var_backtesting",
       feedback="A hidden backtest on a market that never happened, at another confidence and window: your figures differ "
       "from the reference. Nothing may assume 99%, 250 days or the trust's dates.")
def other_market(s):
    m = pd.read_csv("liquidity_crisis_market.csv", parse_dates=["date"]).set_index("date")["index"].pct_change().iloc[1:]
    compare(s, m, 0.95, 120, "a hidden market, 0.95, 120")


@check("Nothing it is given changes", category="quality", concept="risk.drawdown_distribution",
       feedback="Work on arrays and copies; the returns must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("var_backtest", R.copy(), 0.99, 250)
    s.expect_no_mutation("drawdown_probability", R.copy(), -0.10, 252, 21, 500, np.random.default_rng(1))
