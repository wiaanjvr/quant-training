"""The firm's reviewed curve and cash-flow engine (C7.1 and C7.3). Import it; do not change it.

    from vh_curves import cash_flows, accrued_interest, quotes_on, bootstrap_curve, discount_factor

Conventions: payments on the maturity date's day of the month, stepping back 12 / f months; the k-th remaining payment
is (w + k) / f years away; ACT/ACT accrued interest. Curves: 3M and 6M money-market yields (ACT/360 for USD and EUR,
ACT/365 for GBP and ZAR), par yields 1Y to 30Y joined by straight lines and bootstrapped on the coupon grid (f = 2 for
USD, GBP and ZAR, 1 for EUR); log-linear discount factors between points, the last forward extended past 30 years.
"""
from datetime import date

import numpy as np
import pandas as pd

TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQUENCY = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def _months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def _days(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _schedule(per_year, maturity, settle):
    step = 12 // per_year
    dates = [maturity]
    while _months_before(dates[-1], step) > settle:
        dates.append(_months_before(dates[-1], step))
    dates.reverse()
    return dates, _months_before(dates[0], step)


def cash_flows(coupon_rate, coupons_per_year, maturity, settle):
    """Times in years, (w + k) / f, and payments per 100 of face, after `settle` (ISO dates)."""
    dates, previous = _schedule(coupons_per_year, maturity, settle)
    w = _days(settle, dates[0]) / _days(previous, dates[0])
    times = (w + np.arange(len(dates))) / coupons_per_year
    flows = np.full(len(dates), 100 * coupon_rate / coupons_per_year)
    flows[-1] += 100.0
    return times, flows


def accrued_interest(coupon_rate, coupons_per_year, maturity, settle):
    """ACT/ACT accrued interest per 100 of face."""
    dates, previous = _schedule(coupons_per_year, maturity, settle)
    return 100 * coupon_rate / coupons_per_year * _days(previous, settle) / _days(previous, dates[0])


def quotes_on(curves, currency, day):
    """The seven quotes {tenor: yield} for one currency and date from yield_curves.csv as read."""
    rows = curves[(curves["currency"] == currency) & (curves["date"] == day)]
    return dict(zip(rows["tenor"], rows["yield"]))


def bootstrap_curve(quotes, currency):
    """A DataFrame of t, discount_factor and zero_rate (continuously compounded) from the seven quotes."""
    per_year, basis = FREQUENCY[currency], BASIS[currency]
    factors = {t: 1 / (1 + quotes[tenor] * t * 365 / basis) for tenor, t in (("3M", 0.25), ("6M", 0.5))}
    par_times = [TENORS[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    par_yields = [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    grid = [k / per_year for k in range(1, 30 * per_year + 1)]
    for n, t in enumerate(grid, start=1):
        if t < 1:
            continue
        coupon = float(np.interp(t, par_times, par_yields)) / per_year
        factors[t] = (1 - coupon * sum(factors[u] for u in grid[: n - 1])) / (1 + coupon)
    times = np.array(sorted(factors))
    dfs = np.array([factors[t] for t in times])
    return pd.DataFrame({"t": times, "discount_factor": dfs, "zero_rate": -np.log(dfs) / times})


def discount_factor(curve, t):
    """Discount factor at t years (a float or an array)."""
    times = np.concatenate([[0.0], curve["t"].to_numpy()])
    logs = np.concatenate([[0.0], np.log(curve["discount_factor"].to_numpy())])
    t = np.asarray(t, dtype=float)
    last_forward = (logs[-2] - logs[-1]) / (times[-1] - times[-2])
    result = np.exp(np.where(t <= times[-1], np.interp(t, times, logs), logs[-1] - last_forward * (t - times[-1])))
    return float(result) if result.ndim == 0 else result
