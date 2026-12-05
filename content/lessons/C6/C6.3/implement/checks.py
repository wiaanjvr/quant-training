import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
R = LEVELS.pct_change().iloc[1:]
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FUNDS = NAV[["MWEI", "SGBE", "KGLD", "HAEF"]].pct_change().iloc[1:]


def ref_quantile(x, a):
    """Linear interpolation written out: position (n - 1) a in the sorted values."""
    x = np.sort(np.asarray(x, dtype=float))
    h = (len(x) - 1) * a
    lo = int(math.floor(h))
    hi = min(lo + 1, len(x) - 1)
    return x[lo] + (h - lo) * (x[hi] - x[lo])


def z(c):
    """The normal quantile from the error function, not from scipy's ppf."""
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < c:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@check("Historical VaR of the index", concept="risk.historical_var",
       feedback="Minus the (1 - confidence) quantile of the returns, with numpy's linear interpolation: a positive number "
       "for a loss.")
def historical(s):
    for c in (0.95, 0.99, 0.975):
        expect.close(s.call("historical_var", R, c), -ref_quantile(R, 1 - c), rel=1e-12, what=f"historical_var(returns, {c})")


@check("A list works; a series that only rises has a negative VaR", category="edge", concept="risk.var_definition",
       feedback="Accept a plain list. Do not floor VaR at zero: when even the worst days are gains, the quantile is positive "
       "and VaR, its negative, is below zero; the C6 sheet reports it as computed.")
def negative(s):
    rising = [0.004, 0.012, 0.007, 0.009, 0.015, 0.006, 0.010, 0.008, 0.011, 0.005, 0.013]
    expect.close(s.call("historical_var", rising, 0.90), -ref_quantile(rising, 0.10), rel=1e-12,
                 what="historical_var(rising, 0.90)")


@check("Parametric VaR: confidence, horizon and the mean", concept="risk.parametric_var",
       feedback="z at the confidence times the sample standard deviation (ddof=1) times sqrt(horizon); with_mean=True "
       "subtracts horizon x the mean daily return.")
def parametric(s):
    x = R.to_numpy()
    sd, mean = x.std(ddof=1), x.mean()
    expect.close(s.call("parametric_var", R, 0.99), z(0.99) * sd, rel=1e-9, what="parametric_var(returns, 0.99)")
    expect.close(s.call("parametric_var", R, 0.95, 21), z(0.95) * sd * math.sqrt(21), rel=1e-9,
                 what="parametric_var(returns, 0.95, 21)")
    expect.close(s.call("parametric_var", R, 0.95, 21, with_mean=True), z(0.95) * sd * math.sqrt(21) - 21 * mean,
                 rel=1e-9, what="parametric_var(returns, 0.95, 21, with_mean=True)")


@check("A confidence of 99 is a percentage, not a decimal", category="edge", concept="risk.var_definition",
       feedback="Raise ValueError unless 0 < confidence < 1, in both VaR functions, before computing anything.")
def bad_confidence(s):
    for name in ("historical_var", "parametric_var"):
        for c in (99, 1.0, 0.0):
            expect.raises(ValueError, s.fn(name), R.copy(), c, what=f"{name}(returns, {c})")


@check("Overlapping 21-day returns", concept="risk.var_scaling",
       feedback="Compound (1 + r) over each run of horizon consecutive days and subtract one; date each run by its last day; "
       "there are len(returns) - horizon + 1 of them, with no empty values.")
def overlapping(s):
    got = s.call("horizon_returns", R, 21)
    expect.true(isinstance(got, pd.Series) and len(got) == len(R) - 20,
                f"`horizon_returns(returns, 21)` should be a Series of {len(R) - 20} values; it returned {short(got)}.")
    expect.true(got.index[0] == R.index[20] and got.index[-1] == R.index[-1],
                f"`horizon_returns(returns, 21)` should be dated from {R.index[20].date()} (the last day of the first run) "
                f"to {R.index[-1].date()}; it runs from {got.index[0]} to {got.index[-1]}.")
    lv = LEVELS.to_numpy()
    expected = lv[21:] / lv[:-21] - 1
    expect.seq_close(list(np.asarray(got, dtype=float)), list(expected), tol=1e-12, what="horizon_returns(returns, 21)")
    one = s.call("horizon_returns", R, 1)
    expect.seq_close(list(np.asarray(one, dtype=float)), list(R.to_numpy()), tol=1e-15, what="horizon_returns(returns, 1)")


@check("Portfolio returns matched by name", concept="port.portfolio_variance",
       feedback="Multiply each asset's return by its own weight, found by name whatever the order of `weights`; leave out "
       "columns without a weight; keep only dates where every weighted asset has a return.")
def portfolio(s):
    w = pd.Series({"KGLD": 0.10, "MWEI": 0.55, "SGBE": 0.35})
    frame = FUNDS.copy()
    frame.iloc[5, frame.columns.get_loc("SGBE")] = np.nan
    frame.iloc[9, frame.columns.get_loc("HAEF")] = np.nan
    got = s.call("portfolio_returns", frame, w)
    keep = frame[["MWEI", "SGBE", "KGLD"]].dropna()
    expected = 0.55 * keep["MWEI"] + 0.35 * keep["SGBE"] + 0.10 * keep["KGLD"]
    expect.true(isinstance(got, pd.Series) and got.index.equals(keep.index),
                f"`portfolio_returns(fund_returns, weights)` should be a Series on the {len(keep)} dates where MWEI, SGBE and "
                f"KGLD all have returns (a missing HAEF return does not matter: it has no weight); it returned {short(got)}.")
    expect.seq_close(list(np.asarray(got, dtype=float)), list(expected), tol=1e-15, what="portfolio_returns(fund_returns, weights)")
    sd = float(np.asarray(got, dtype=float).std(ddof=1))
    cov = keep.cov().loc[["MWEI", "SGBE", "KGLD"], ["MWEI", "SGBE", "KGLD"]].to_numpy()
    wv = np.array([0.55, 0.35, 0.10])
    expect.close(sd, math.sqrt(wv @ cov @ wv), rel=1e-9, what="the standard deviation of portfolio_returns(...)")


@check("A weight for an asset that is not there", category="edge", concept="port.portfolio_variance",
       feedback="A weight with no matching column must not be ignored silently: raise KeyError.")
def missing_asset(s):
    expect.raises(KeyError, s.fn("portfolio_returns"), FUNDS.copy(), pd.Series({"MWEI": 0.6, "CPIT": 0.4}),
                  what="portfolio_returns(fund_returns, a weight on CPIT)")


@check("Inputs are left as they were", category="quality", concept="risk.historical_var",
       feedback="Sorting, filling or dropping rows in the objects you were given changes the caller's data: work on copies.")
def no_mutation(s):
    s.expect_no_mutation("historical_var", R.copy(), 0.99)
    s.expect_no_mutation("parametric_var", R.copy(), 0.99, 10)
    s.expect_no_mutation("horizon_returns", R.copy(), 5)
    frame = FUNDS.copy()
    frame.iloc[3, 0] = np.nan
    s.expect_no_mutation("portfolio_returns", frame, pd.Series({"SGBE": 0.5, "MWEI": 0.5}))
