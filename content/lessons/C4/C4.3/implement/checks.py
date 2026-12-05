import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short


def prices(n, seed, start="2025-01-01", columns=("A", "B", "C")):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, periods=n)
    common = rng.normal(0, 0.008, (n, 1))
    moves = 1 + common + rng.normal(0.0003, np.linspace(0.006, 0.014, len(columns)), (n, len(columns)))
    return pd.DataFrame(100 * np.cumprod(moves, axis=0), index=dates, columns=list(columns))


def reference_returns(p, frequency):
    """Pick the last date of each period with a dictionary, then divide consecutive closes."""
    if frequency == "daily":
        keep = list(p.index)
    else:
        last = {}
        for d in p.index:
            key = (d + pd.Timedelta(days=(4 - d.weekday()) % 7)) if frequency == "weekly" else (d.year, d.month)
            last[key] = d
        keep = sorted(last.values())
    closes = p.loc[keep]
    return pd.DataFrame(closes.to_numpy()[1:] / closes.to_numpy()[:-1] - 1, index=keep[1:], columns=p.columns)


def returns_ok(s, p, frequency, label):
    got = s.call("period_returns", p, frequency)
    ref = reference_returns(p, frequency)
    expect.true(isinstance(got, pd.DataFrame), f"`period_returns({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(pd.to_datetime(got.index)) == list(ref.index),
                f"`period_returns({label})` should have {len(ref)} returns dated by the closes they end on, from "
                f"{ref.index[0].date()} to {ref.index[-1].date()}; it has {len(got)}, from "
                f"{short(got.index[0]) if len(got) else 'nothing'} to {short(got.index[-1]) if len(got) else 'nothing'}.")
    for c in ref.columns:
        expect.seq_close(got[c].to_numpy(), list(ref[c]), tol=1e-12, what=f"period_returns({label})['{c}']")


def vol(s, w, cov, label):
    got = s.call("portfolio_volatility", w, cov)
    expect.true(isinstance(got, (float, np.floating)) and not isinstance(got, bool),
                f"`portfolio_volatility({label})` should return a float, but it returned {short(got)}.")
    return float(got)


@check("Daily returns", concept="port.estimation_window",
       feedback="Each daily return is today's close over yesterday's, less one; the first date has none.")
def daily(s):
    returns_ok(s, prices(60, 20261219), "daily", "prices, 'daily'")


@check("Weekly returns from Friday closes", concept="port.estimation_window",
       feedback="Group the dates into weeks ending on a Friday and keep each week's last close. A return runs from one "
       "week's last close to the next's, dated by the later close.")
def weekly(s):
    returns_ok(s, prices(120, 20261220), "weekly", "prices, 'weekly'")


@check("Monthly returns from each month's last close", concept="port.estimation_window",
       feedback="Keep the last close of each calendar month, at its own date (which need not be the calendar month end).")
def monthly(s):
    returns_ok(s, prices(300, 20261221, start="2025-01-15"), "monthly", "prices, 'monthly'")


@check("A final week that stops on a Tuesday", category="edge", concept="port.estimation_window",
       feedback="When the data ends mid-week, the last weekly return ends on the last close there is, and is dated by it, "
       "not by the Friday that has not happened yet.")
def part_week(s):
    p = prices(52, 20261222, start="2026-03-02")          # 52 business days from a Monday: ends on Tuesday 12 May
    returns_ok(s, p, "weekly", "prices ending mid-week, 'weekly'")


@check("Annualised sample covariance", concept="la.covariance_matrix",
       feedback="The sample covariance divides by n - 1 (pandas' `.cov()`, or `np.cov(..., rowvar=False)`); annualise by "
       "multiplying by the periods per year. Keep the asset names on both axes.")
def covariance(s):
    r = reference_returns(prices(200, 20261223), "daily")
    got = s.call("annualised_covariance", r, 252)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(r.columns) and list(got.columns) == list(r.columns),
                f"`annualised_covariance(returns, 252)` should be a DataFrame labelled {list(r.columns)} on both axes, "
                f"but it returned {short(got)}.")
    ref = np.cov(r.to_numpy(), rowvar=False) * 252
    expect.seq_close(got.to_numpy().ravel(), list(ref.ravel()), tol=1e-14, what="annualised_covariance(returns, 252)")


@check("Rows with a gap are left out", category="edge", concept="port.estimation_window",
       feedback="A covariance matrix must come from one common window: use only the rows in which every asset has a "
       "value, so that every entry is estimated from the same dates.")
def gaps(s):
    r = reference_returns(prices(120, 20261224), "daily")
    r.iloc[:15, 2] = np.nan
    r.iloc[40, 0] = np.nan
    got = s.call("annualised_covariance", r, 252)
    ref = np.cov(r.dropna().to_numpy(), rowvar=False) * 252
    expect.seq_close(np.asarray(got, dtype=float).ravel(), list(ref.ravel()), tol=1e-14, what="annualised_covariance(returns_with_gaps, 252)")


@check("Two assets, by hand", concept="port.portfolio_variance",
       feedback="sigma_p = sqrt(w' Sigma w): the weighted variances plus twice the weighted covariance.")
def by_hand(s):
    cov = pd.DataFrame([[0.04, 0.006], [0.006, 0.01]], index=["X", "Y"], columns=["X", "Y"])
    got = vol(s, pd.Series({"X": 0.5, "Y": 0.5}), cov, "{'X': 0.5, 'Y': 0.5}, cov")
    expect.close(got, math.sqrt(0.25 * 0.04 + 0.25 * 0.01 + 2 * 0.25 * 0.006), kind="closed_form", what="portfolio_volatility(...)")


@check("Weights are matched by name; missing ones count as zero", category="edge", concept="la.quadratic_forms",
       feedback="Line the weights up with the covariance's rows by asset name (`reindex`), with zero for an asset that "
       "has no weight, never by position.")
def by_name(s):
    r = reference_returns(prices(200, 20261225, columns=("A", "B", "C", "D")), "daily")
    cov = r.cov() * 252
    w = pd.Series({"C": 0.5, "A": 0.3, "D": 0.2})
    v = np.array([0.3, 0.0, 0.5, 0.2])
    expect.close(vol(s, w, cov, "weights_in_another_order, cov"), float(np.sqrt(v @ cov.to_numpy() @ v)),
                 kind="closed_form", what="portfolio_volatility(weights_in_another_order, cov)")


@check("A weight with no covariance is an error", category="edge", concept="port.portfolio_variance",
       feedback="If a holding has no row in the covariance matrix, its risk is unknown, not zero. Raise ValueError "
       "rather than dropping it silently.")
def unknown(s):
    cov = pd.DataFrame([[0.04, 0.006], [0.006, 0.01]], index=["X", "Y"], columns=["X", "Y"])
    expect.raises(ValueError, s.fn("portfolio_volatility"), pd.Series({"X": 0.6, "Z": 0.4}), cov,
                  what="portfolio_volatility({'X': 0.6, 'Z': 0.4}, cov)")


@check("Inputs are left unchanged", category="quality", concept="port.portfolio_variance",
       feedback="Resample, drop and align into new objects; never write into what you were given.")
def no_mutation(s):
    p = prices(80, 20261226)
    s.expect_no_mutation("period_returns", p.copy(), "weekly")
    r = reference_returns(p, "daily")
    r.iloc[3, 1] = np.nan
    s.expect_no_mutation("annualised_covariance", r.copy(), 252)
    s.expect_no_mutation("portfolio_volatility", pd.Series({"B": 0.5, "A": 0.5}), r.cov() * 252)
